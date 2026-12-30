"""Lektion 128. Compare every closed bright and dark face with bridging disabled."""
import argparse
from fractions import Fraction
from pathlib import Path
import runpy

import numpy as np
from scipy import ndimage as ndi

from tools import network_trial as net, survey_grid as g, survey_review as review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B151-240'
TARGET = g.SURVEY / (JOB+'-bridge.json')
CHANNELS = ('bright', 'dark')
variant = runpy.run_path(str(g.SURVEY/'B199-128-pair.py'))['variant']
interiors = runpy.run_path(str(g.SURVEY/'B298-016-scale.py'))['interiors']


def regions(valid, graph):
    """Interior and touching boundary pixels as zero-based flat indices in raster order."""
    labels, _, ids = interiors(valid, graph)
    width = labels.shape[1]
    result = []
    for label in ids:
        area = np.flatnonzero(labels == label)
        # JS excludes any face touching invalid support. The four exterior
        # neighbours of every interior pixel therefore exist and are valid.
        outside = np.unique(area[:, None] + [-width, -1, 1, width])
        border = outside[labels.flat[outside] != label]
        result.append((area, border))
    return result


def describe(regions, width):
    records = []
    for area, border in regions:
        y, x = np.divmod(area, width)
        records.append(dict(areaPx=len(area), borderPx=len(border),
                            boundsXYXY=[int(x.min()), int(y.min()), int(x.max()), int(y.max())]))
    return records


def compare(source, target, valid):
    """Assign positive overlaps in descending exact IoU, breaking ties in raster order."""
    matches, candidates = [], []
    for i, (area, border) in enumerate(source):
        if not valid.flat[area].all():
            matches.append(None)
            continue
        matches.append(dict(best=None, assigned=None))
        for j, (other, edge) in enumerate(target):
            shared = len(np.intersect1d(area, other, assume_unique=True))
            if shared:
                union = len(area)+len(other)-shared
                candidates.append((-Fraction(shared, union), i, j, shared, union))
    taken = set()
    for negative, i, j, shared, union in sorted(candidates):
        match = matches[i]
        if match['best'] is None:
            common = len(np.intersect1d(source[i][1], target[j][1], assume_unique=True))
            match['best'] = dict(index=j, intersectionPx=shared, unionPx=union,
                                 iou=round(float(-negative), 8), commonBorderPx=common)
        if 2*shared >= union and j not in taken and match['assigned'] is None:
            match['assigned'] = j
            taken.add(j)
    return dict(eligible=sum(item is not None for item in matches),
                stable=len(taken), matches=matches)


def trace(grid):
    normal = net.trace(grid)
    plain = variant(grid, False, 0)
    valid = ndi.minimum_filter(np.isfinite(grid), size=13, mode='constant')
    if not (normal['total'] == plain['total'] == valid.sum()
            and normal['threshold'] == plain['threshold']):
        raise ValueError('Different threshold or support')
    fields = {k: (regions(valid, normal[k]), regions(valid, plain[k])) for k in CHANNELS}
    return valid, (normal, plain), fields


def stats(graph, other, grid, reference):
    return dict(pixels=len(graph['pixels']), components=graph['components'],
                junctions=len(graph['nodes']), cells=len(graph['cells']), pairs=graph['pairs'],
                reverse=net.compare(graph['nodes'], other, grid, reference))


def views(row):
    grids = {s: visual_sheets.grid(row, s) for s in g.LOOKS if row['views'][s] is not None}
    traces = {s: trace(z) for s, z in grids.items()}
    for side, grid in grids.items():
        opposite = g.LOOKS[1-g.LOOKS.index(side)]
        valid, graphs, faces = traces[side]
        if list(grid.shape) != row['shape'] or np.isfinite(grid).sum() != row['views'][side]['valid']:
            raise ValueError('Different extent or coverage')
        peer = traces.get(opposite)
        normal = dict(id=row['id'], look=side, source=row['sha256'][side], shape=list(grid.shape),
                      eligible=graphs[0]['total'], threshold=graphs[0]['threshold'])
        result = normal.copy()
        for key in CHANNELS:
            channel = dict(bridgeComparison=compare(*faces[key], valid))
            for i, name in enumerate(('standard', 'noBridge')):
                graph = graphs[i][key]
                other = peer[1][i] if peer else None
                counts = stats(graph, other, grid, grids.get(opposite))
                if i == 0:
                    normal[key] = counts
                reverse = compare(faces[key][i], peer[2][key][i], peer[0]) if peer else None
                channel[name] = dict(**counts, faces=describe(faces[key][i], grid.shape[1]),
                                     reverseFaces=reverse)
            result[key] = channel
        yield normal, result


def evaluate():
    network = g.read(g.SURVEY / (JOB+'-network.json'))
    batch = g.read(review.path_for(JOB, review.method()))
    records = [pair for row in batch['records'] for pair in views(row)]
    original = dict(method=g.digest(net.MODULE.read_bytes()), addedAreaKm2=0,
                    views=[normal for normal, _ in records])
    if original != network:
        raise ValueError('Standard network not reproduced')
    return dict(job=JOB, network=g.identity(network), method=network['method'],
                plan=g.digest((g.SURVEY / (JOB+'-plan.md')).read_bytes()),
                check=g.digest(Path(__file__).read_bytes()), addedAreaKm2=0, minimumIoU=0.5,
                views=[result for _, result in records],
                notes=['Face lists and indices are zero-based, in raster order. Boxes include both endpoints.',
                       'Best positive overlap and one-to-one assignment are separate. Stable if 2*intersection >= union.',
                       'Greedy match by descending exact interior IoU, then source and target indices. No shifts.',
                       'Borders use four neighbours. The reference mask requires complete 13 by 13 filter support.',
                       'reverseFaces compares the same polarity at fixed coordinates. Missing look or support is null.',
                       'reverse is the original junction check with both polarities and two offset controls.',
                       'Neither segmentation is an independent observation of the other.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    result = evaluate()
    if write and not TARGET.exists():
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Bridge comparison changed')
    print(JOB, len(result['views']), g.identity(result))
