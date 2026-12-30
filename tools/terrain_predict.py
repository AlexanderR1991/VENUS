"""Diagnostic measurements on one metric radar view. No classification or area gain."""
from hashlib import sha256

import cv2 as cv
import numpy as np


SCHEMA = 'venus-terrain-predict-v1'
MIN_REFERENCES = 5


def _boxes(edge, good):
    """Count on identical complete support at all four scales."""
    h, w = (n // 16 * 16 for n in edge.shape)
    valid = good[:h, :w].reshape(h//16, 16, w//16, 16).all((1, 3))
    blocks = edge[:h, :w].reshape(h//16, 16, w//16, 16).transpose(0, 2, 1, 3)[valid]
    scales = [2, 4, 8, 16]
    counts = [int(blocks.reshape(len(blocks), 16//s, s, 16//s, s).any((2, 4)).sum())
              for s in scales]
    slope = None
    if counts[-1] >= 4:
        slope = round(float(np.polyfit(-np.log2(scales), np.log2(counts), 1)[0]), 5)
    return dict(pixels=len(blocks)*256, sizes=scales, occupied=counts, slope=slope)


def _spaces(edge, good):
    """Reject open gaps, spill into missing pixels and tiny speckle cavities."""
    kernel = np.ones((3, 3), np.uint8)
    free = good & (cv.dilate(edge.astype('uint8'), kernel) == 0)
    _, labels, stats, _ = cv.connectedComponentsWithStats(free.astype('uint8'), connectivity=4)
    bad = cv.dilate((~good).astype('uint8'), kernel).astype(bool)
    area = stats[:, cv.CC_STAT_AREA]
    use = (area >= 48) & (area >= .35*stats[:, 2]*stats[:, 3])
    use &= np.minimum(stats[:, 2], stats[:, 3]) >= 4
    use[0] = False
    use[labels[bad]] = False
    ids = np.flatnonzero(use)
    best = sorted(ids, key=lambda i: (-area[i], stats[i, 1], stats[i, 0]))[:3]
    return dict(count=len(ids), examples=[dict(box=stats[i, :4].tolist(), pixels=int(area[i]))
                                          for i in best])


def _network(edge, good):
    """Intersect long segments, retain the acute angle and links between distinct nodes."""
    lines = cv.HoughLinesP(edge.astype('uint8'), 1, np.pi/180, 16,
                           minLineLength=17, maxLineGap=2)
    segments = []
    if lines is not None:
        for x, y, u, v in lines[:, 0].tolist():
            if good[min(y, v):max(y, v)+1, min(x, u):max(x, u)+1].all():
                segments.append((-(u-x)**2-(v-y)**2, x, y, u-x, v-y))
    segments = sorted(segments)[:128]
    nodes, connections, on_line = [], set(), {}
    for i, (aa, x, y, dx, dy) in enumerate(segments):
        for j, (bb, u, v, du, dv) in enumerate(segments[:i]):
            det = dx*dv-dy*du
            if 4*det*det < aa*bb:  # skip angles below 30 degrees
                continue
            t = ((u-x)*dv-(v-y)*du)/det
            s = ((u-x)*dy-(v-y)*dx)/det
            if not (0 <= t <= 1 and 0 <= s <= 1):
                continue
            px, py = round(x+t*dx), round(y+t*dy)
            angle = round(float(np.degrees(np.arctan2(abs(det), abs(dx*du+dy*dv)))), 2)
            node = next((k for k, (a, b, _) in enumerate(nodes)
                         if (a-px)**2+(b-py)**2 <= 25), len(nodes))
            if node == len(nodes):
                nodes.append((px, py, angle))
            for line, pos in [(i, t), (j, s)]:
                on_line.setdefault(line, {}).setdefault(node, pos)
    for points in on_line.values():
        order = sorted(points, key=points.get)
        connections.update(tuple(sorted(pair)) for pair in zip(order, order[1:]))
    return dict(segments=len(segments), junctions=len(nodes), links=len(connections),
                rightAngles=sum(d >= 80 for x, y, d in nodes),
                examples=[list(p) for p in sorted(nodes, key=lambda p: -p[2])[:3]])


def _triangles(blur, good):
    """Relative side lengths of disjoint triples of bright peaks."""
    hood = np.ones((11, 11), np.uint8)
    hood[5, 5] = 0
    local = cv.erode(good.astype('uint8'), np.ones_like(hood)).astype(bool)
    contrast = blur-cv.blur(blur, (11, 11))
    y, x = np.where(local & (blur > cv.dilate(blur, hood)) & (contrast >= 8))
    keep = np.argsort(-contrast[y, x], kind='stable')[:160]
    pts = np.column_stack((x[keep], y[keep]))
    dist = np.linalg.norm(pts[:, None]-pts, axis=-1)
    groups = set()
    for i in range(len(pts)):
        neighbours = np.argsort(dist[i], kind='stable')[1:3]
        if len(neighbours) == 2:
            groups.add(tuple(sorted((i, *neighbours))))
    motifs = []
    for i, j, k in sorted(groups):
        a, b, c = sorted([dist[i, j], dist[i, k], dist[j, k]])
        if a < 8 or c > 120 or a+b < 1.1*c:
            continue
        p = pts[[i, j, k]]
        x, y = p.min(axis=0)
        u, v = p.max(axis=0)
        if good[y:v+1, x:u+1].all():
            motifs.append((a/c, b/c, c, p.mean(axis=0), p.tolist()))
    hits, tested = [], 0
    for i, (a, b, c, centre, tri) in enumerate(motifs):
        for d, e, f, other, ref in motifs[:i]:
            if min(c, f)/max(c, f) < .67 or np.linalg.norm(centre-other) < 2*max(c, f):
                continue
            tested += 1
            delta = max(abs(a-d), abs(b-e))
            if delta <= .03:
                hits.append((round(float(delta), 5), tri, ref))
    return dict(peaks=len(pts), groups=len(motifs), pairs=tested, repeats=len(hits),
                examples=[dict(error=t, first=a, second=b) for t, a, b in sorted(hits)[:2]])


def _strips(raw, good):
    """Axis-aligned step candidates, including possible natural boundaries."""
    hints, tested = [], 0
    for axis, z, valid in [('x', raw, good), ('y', raw.T, good.T)]:
        mask = valid[:, 1:] & valid[:, :-1]
        delta = np.diff(z, axis=1)
        n = mask.sum(0)
        ok = (n >= .75*len(z)) & (n >= 32)
        tested += int(ok.sum())
        for sign in (-1, 1):
            count = ((sign*delta >= 8) & mask).sum(0)
            for i in np.flatnonzero(ok & (count >= .65*n)):
                hints.append(dict(axis=axis, index=int(i+1), sign=sign,
                                  fraction=round(float(count[i]/n[i]), 5)))
    return dict(tested=tested, count=len(hints),
                examples=sorted(hints, key=lambda r: -r['fraction'])[:4])


def scan(data):
    """One view on the local metric grid. Coordinates from zero, x right, y down."""
    z = np.asarray(data, dtype=np.float64)
    if z.ndim != 2 or not z.size or np.any((z < 0) | (z > 255)):
        raise ValueError('Expected 2D DN in 0..255 or NaN')
    valid = np.isfinite(z)
    raw = np.where(valid, z, 0).astype('<f4')
    digest = sha256(valid.tobytes()+raw.tobytes()).hexdigest()
    # Gaussian radius 4 + Sobel radius 1 + nonmaximum suppression radius 1.
    good = cv.erode(valid.astype('uint8'), np.ones((13, 13), np.uint8),
                    borderType=cv.BORDER_CONSTANT, borderValue=0).astype(bool)
    n = int(good.sum())
    record = dict(schema=SCHEMA, digest=digest, shape=list(z.shape), eligible=n,
                  background=None, metrics={})
    if n < 256:
        return record
    diffs = np.concatenate([np.abs(np.diff(a, axis=1))[g[:, 1:] & g[:, :-1]]
                            for a, g in [(raw, good), (raw.T, good.T)]])
    if not len(diffs):
        return record
    blur = cv.GaussianBlur(raw, (9, 9), 1.1)
    edge = (cv.Canny(np.rint(blur).astype('uint8'), 40, 40, L2gradient=True) > 0) & good
    boxes, spaces = _boxes(edge, good), _spaces(edge, good)
    graph, triangles, strips = _network(edge, good), _triangles(blur, good), _strips(raw, good)
    record.update(background=dict(median=round(float(np.median(raw[good])), 3),
                                  roughness=round(float(np.median(diffs)), 3)),
                  boxes=boxes, spaces=spaces, network=graph, triangles=triangles, strips=strips)
    record['metrics'] = dict(boxSlope=boxes['slope'],
                             spacesPerMillion=round(spaces['count']*1e6/n, 5),
                             rightAngles=graph['rightAngles'], links=graph['links'],
                             repeatFraction=(round(triangles['repeats']/triangles['pairs'], 6)
                                             if triangles['pairs'] else None),
                             stripFlags=strips['count'] if strips['tested'] else None)
    return record


def compare(result, references):
    """Use distinct, preselected nonoverlapping views in the same look and pixel scale."""
    if result['schema'] != SCHEMA:
        raise ValueError('Different terrain method')
    seen, matched = {result['digest']}, []
    panel = list(references)
    for ref in panel:
        if ref['schema'] != SCHEMA:
            raise ValueError('Different terrain method')
        if ref['digest'] in seen:
            continue
        seen.add(ref['digest'])
        p, q = result['background'], ref['background']
        if not p or not q or not .8 <= ref['eligible']/result['eligible'] <= 1.25:
            continue
        if abs(q['median']-p['median']) <= 25 and .625 <= (q['roughness']+1)/(p['roughness']+1) <= 1.6:
            matched.append(ref)
    counts = {}
    for key, value in result['metrics'].items():
        values = [r['metrics'][key] for r in matched if r['metrics'][key] is not None]
        n = len(values)
        counts[key] = dict(n=n, atLeast=sum(v >= value for v in values)
                           if value is not None and n >= MIN_REFERENCES else None)
    return dict(provided=len(panel), distinctOthers=len(seen)-1, matched=len(matched),
                minimum=MIN_REFERENCES, counts=counts)
