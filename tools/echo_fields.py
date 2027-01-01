"""Fixed-field, two-scale transfer of contrast across Magellan looks after blind review."""
import argparse
from base64 import b64decode
from collections import Counter, defaultdict
from hashlib import sha256
import json
import re

import cv2 as cv
import numpy as np

from tools.survey_grid import ROOT, read

RADAR = ROOT / 'site/media/radar'
CELL = 32
SCHEMA = 'venus-echo-fields-1'
# Locked exploratory cuts, not significance levels. Distance in corrected grid cells.
FLOORS = (.45, .18)
OFFSETS = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy]


def load_view(row, record):
    """Match the signed-off view, including its independent, lossless gap mask."""
    if row['id'] != record['sha256'][:16] or row['image'] != 'media/radar/views/'+row['id']+'.svg':
        raise ValueError('Different source or view path')
    raw = (ROOT/'site'/row['image']).read_bytes()
    if b'data-source-sha256="'+record['sha256'].encode()+b'"' not in raw:
        raise ValueError('Mismatched FMAP image')
    data = re.findall(rb'data:image/(jpeg|png);base64,([A-Za-z0-9+/=]+)', raw)
    if [t for t, _ in data] not in ([b'jpeg'], [b'jpeg', b'png']):
        raise ValueError('Unexpected layers')
    layers = [cv.imdecode(np.frombuffer(b64decode(b, validate=True), 'u1'), cv.IMREAD_GRAYSCALE)
              for _, b in data]
    h, w = row['shape']
    size = min(w, 608)
    if any(v is None or v.shape != (round(h/(w/size)), size) for v in layers):
        raise ValueError('Different preview geometry')
    a = layers[0].astype('f')
    if len(layers) == 2:
        a[layers[1] == 0] = np.nan
    return a, sha256(raw).hexdigest()


def blocks(a):
    h, w = a.shape
    return a.reshape(h//CELL, CELL, w//CELL, CELL).transpose(0, 2, 1, 3)


def describe(a, shape):
    """Cover the complete extent with equal-sized fields close to 7.2 km."""
    ny, nx = (max(1, round(n/96)) for n in shape)
    size = (nx*CELL, ny*CELL)
    scale = cv.INTER_AREA if a.shape[1] >= size[0] else cv.INTER_LINEAR
    src = cv.resize(np.nan_to_num(a).astype('f'), size, interpolation=scale)
    bad = cv.resize((~np.isfinite(a)).astype('f'), size, interpolation=scale) > 0
    # Guard the complete blur support. No inpainting across missing returns.
    bad = cv.dilate(bad.astype('uint8'), np.ones((19, 19), 'uint8'))
    valid = ~blocks(bad).any(axis=(2, 3))
    fine = cv.GaussianBlur(src, (7, 7), 1.1)
    coarse = cv.GaussianBlur(src, (19, 19), 3.)
    y, x = np.gradient(coarse)
    mean = lambda z: blocks(z).mean(axis=(2, 3), dtype=float)
    xx, yy, xy = mean(x*x), mean(y*y), mean(x*y)
    coherence = np.hypot(xx-yy, 2*xy)/np.maximum(xx+yy, 1.e-9)
    # Dominant line in map coordinates, 0 = E-W, 90 = N-S. No inferred look angle.
    angle = (90+.5*np.degrees(np.arctan2(2*xy, xx-yy))) % 180
    fields = np.stack([blocks(coarse), blocks(fine-coarse)])
    fields -= fields.mean(axis=(-2, -1), keepdims=True)
    spread = fields.std(axis=(-2, -1))
    # Code describes one view only. Light/dark are relative to its own distribution.
    level = mean(coarse)
    classes = np.full((ny, nx), '.', dtype='U1')
    if valid.any():
        ref = level[valid]
        mid, delta = np.median(ref), max(8., float(np.std(ref)))
        classes[level < mid-delta] = 'd'
        classes[level > mid+delta] = 'b'
        linear = (coherence >= .60) & (spread[0] >= 5)
        classes[linear] = np.array(list('-\\|/'))[((angle[linear]+22.5)//45).astype(int) % 4]
    classes[~valid] = '?'
    use = valid & (spread[0] >= 5) & (spread[1] >= 2)
    return dict(valid=valid, use=use, fields=fields, classes=classes, spread=spread)


def unit(x):
    x = x.astype(float)
    x -= x.mean(axis=(-2, -1), keepdims=True)
    return x/np.maximum(np.sqrt((x*x).sum(axis=(-2, -1), keepdims=True)), 1.e-12)


def score(a, b):
    """One position. Test either polarity, against the same competition both ways."""
    if a['use'].shape != b['use'].shape:
        raise ValueError('Unmatched grids')
    valid = a['valid'] & b['valid']
    usable = a['use'] & b['use']
    left, right = unit(a['fields']), unit(b['fields'])
    dot = lambda p, q: np.sum(p*q, axis=(-2, -1))
    fixed = dot(left, right)
    maximum = np.zeros_like(fixed)
    count = np.zeros_like(usable, dtype=int)
    iy, ix = np.indices(usable.shape)
    for dy, dx in OFFSETS:
        y, x = iy+dy, ix+dx
        ok = (y >= 0) & (y < usable.shape[0]) & (x >= 0) & (x < usable.shape[1])
        y, x = np.where(ok, y, 0), np.where(ok, x, 0)
        ok &= usable[y, x]
        count += ok
        crosses = np.maximum(abs(dot(left, right[:, y, x])), abs(dot(right, left[:, y, x])))
        maximum = np.maximum(maximum, np.where(ok, crosses, 0.))
    # Misregistration sensitivity. Never select a better position.
    sign = np.sign(fixed[0])
    robust = np.ones_like(valid)
    for dy, dx in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
        p = left[..., 1:-1, 1:-1]
        q = right[..., 1+dy:CELL-1+dy, 1+dx:CELL-1+dx]
        robust &= (sign * dot(unit(p), unit(q)) > 0).all(axis=0)
    # A complete comparison requires all eight distinct neighbours on both sides.
    eligible = usable & (count == 8)
    strong = ((abs(fixed) >= np.array(FLOORS)[:, None, None]) &
              (abs(fixed) > maximum) & (sign*fixed > 0)).all(axis=0)
    flags = np.full(valid.shape, '.', dtype='U1')
    flags[~eligible] = ':'
    flags[~valid] = '?'
    flags[eligible & strong & ~robust] = '~'
    for polarity, symbol in [(1, '+'), (-1, '-')]:
        flags[eligible & strong & robust & (sign == polarity)] = symbol
    return flags, fixed, maximum, count


def native(check):
    """The pre-existing 65 x 65 raw-grid assay is local and can exist outside a full pair."""
    r = check['opposite']
    controls = check['offsetOpposite'] + check['controls']
    if r is None or not check['centreValid']:
        return ['?', None, None]
    if len(controls) != 16 or None in controls:
        return [':', r, None]
    limit = max(map(abs, controls))
    return [('+' if r > 0 else '-') if abs(r) > limit else '.', r, limit]


def rows_of(grid):
    return [''.join(row) for row in grid]


def strongest(flags, fixed, maximum, symbol):
    """Descriptive example only. Selection on both looks precludes a discovery claim."""
    y, x = np.where(flags == symbol)
    if not len(x):
        return None
    margin = abs(fixed[:, y, x])-maximum[:, y, x]
    k = margin.min(axis=0).argmax()
    i, j = int(y[k]), int(x[k])
    return [j, i, *np.round(fixed[:, i, j], 4).tolist(), *np.round(maximum[:, i, j], 4).tolist()]


def pairing(views, shared):
    if set(views) != {'Left', 'Right'}:
        return 'single'
    return 'joint' if shared and shared > 0 else 'noJointFootprint'


def build(*, decoys=False):
    cv.setNumThreads(1)
    gallery = read(RADAR/'gallery.json')
    bounds = {b['id']: b for b in read(RADAR/'footprints.json')['windows']}
    signed = {r['id']: r for batch in gallery['batches']
              for r in read(ROOT/batch['source'])['records']}
    groups = defaultdict(dict)
    for row in gallery['rows']:
        sides = groups[row['window']]
        if row['side'] in sides or row['side'] not in ('Left', 'Right'):
            raise ValueError('Duplicate or unknown side')
        sides[row['side']] = row
    if groups.keys() != bounds.keys() or groups.keys() != signed.keys():
        raise ValueError('Inconsistent coverage')
    counts, single, pairs, markers = Counter(), Counter(), Counter(), Counter()
    output, ids, shifted = {}, set(), Counter()
    for key in sorted(groups):
        sides, box = groups[key], bounds[key]
        kind = pairing(sides, box['sharedPixels'])
        counts[kind] += 1
        view, fields = {}, {}
        for side, row in sorted(sides.items()):
            v = signed[key]['views'][side]
            if row['shape'] != [box['height'], box['width']] or row['id'] in ids:
                raise ValueError('Inconsistent footprint or duplicate image')
            ids.add(row['id'])
            a, digest = load_view(row, v)
            d = fields[side] = describe(a, row['shape'])
            ny, nx = d['valid'].shape
            mark = native(v['check'])
            markers[mark[0]] += 1
            single.update(d['classes'].ravel().tolist())
            view[side] = dict(id=row['id'], preview=digest, grid=rows_of(d['classes']), anchor=mark)
        result = dict(kind=kind, km=[round(box['width']*.075/nx, 4), round(box['height']*.075/ny, 4)],
                      views=view)
        if kind == 'joint':
            flags, fixed, maximum, _ = score(fields['Left'], fields['Right'])
            pairs.update(flags.ravel().tolist())
            if decoys and nx >= 6:
                # Right look three fields further east, without wrapping at the border.
                a, b = fields['Left'], fields['Right']
                decoy, *_ = score(
                    dict(use=a['use'][:, :-3], valid=a['valid'][:, :-3], fields=a['fields'][:, :, :-3]),
                    dict(use=b['use'][:, 3:], valid=b['valid'][:, 3:], fields=b['fields'][:, :, 3:]))
                shifted.update(decoy.ravel().tolist())
            result.update(transfer=rows_of(flags),
                          examples={k: strongest(flags, fixed, maximum, k) for k in '+-'})
        output[key] = result
    summary = dict(views=len(ids), windows=len(groups), coverage=dict(counts), morphology=dict(single),
                   transfer=dict(pairs), anchors=dict(markers))
    if decoys:
        summary['east3'] = dict(shifted)
    return dict(schema=SCHEMA, summary=summary, windows=output)


def overlay(doc):
    return {key: dict(views=[w['views'][side]['id'] for side in ('Left', 'Right')], grid=w['transfer'])
            for key, w in doc['windows'].items() if 'transfer' in w}


def encode(doc):
    return json.dumps(doc, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':'))+'\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--window', help='Print one window, keeping the complete inventory check')
    parser.add_argument('--summary', action='store_true')
    parser.add_argument('--write-overlay', action='store_true', help='Refresh only the optional lab layer')
    args = parser.parse_args()
    doc = build(decoys=True)
    if args.write_overlay:
        (RADAR/'echo-fields.json').write_text(encode(overlay(doc)), encoding='utf-8')
    print(encode(doc['summary'] if args.summary else doc['windows'][args.window] if args.window else doc),
          end='')
