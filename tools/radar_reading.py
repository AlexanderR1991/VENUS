"""Read the radar response around a fixed subject, separately from the blind survey."""
import argparse
import base64
from collections import Counter, defaultdict
from functools import lru_cache
import json
import math
import re
from hashlib import sha256
import zlib

import cv2 as cv
import numpy as np

from tools.visual_features import terrain
from tools.survey_grid import ROOT, read

SITE = ROOT/'site'
RADAR = SITE/'media/radar'
OUTPUT = RADAR/'reading.json'
SCHEMA = 'venus-echo-1'
KM = .075
# Distances in map km. Don't choose a new angle or a brighter pixel in the second look.
ANGLES = np.arange(0, 180, 10)
ALONG = np.arange(-8, 9)*.225
ACROSS = np.array([0., -.3, .3, -.6, .6, -1.2, 1.2])
OFFSETS = [(0, 0)] + [(x, y) for x in (-7.2, 0, 7.2) for y in (-7.2, 0, 7.2) if x or y]
# Explicit readings of the cited local geology notes. No parsing translated prose at runtime.
SEAMS = {'79cb8111', 'adc914c2', '8015a23c', 'a81aa677', '27d1969f', '47b27a8c'}
FLOWS = {'054574f5', '0b8a6105', '7f2cc45d', 'cf238a89', 'cdf915e8', 'ac59102a', '2ca011f3', '32381c5c'}
GROUPS = ('paired', 'local', 'open', 'terrain', 'flow', 'strip', 'reference', 'background')


def subject(row, request):
    """Return a zero-based original grid centre. Never move a marker to a detection."""
    h, w = row['shape']
    if request:
        if not request['sha256'].startswith(row['id']) or request['look'] != row['side']:
            raise ValueError('Different source or side')
        if request['subject'] in ('quadrilateral', 'diagonal'):
            field = request['subject'] == 'quadrilateral'
            p = np.mean(request['previewCorners' if field else 'previewEndpoints'], axis=0)
            return ('field' if field else 'span'), (p+.5)*[w, h]/request['previewSize']-.5
        if request['subject'] == 'dot-matrix':
            return 'dots', np.mean(request['points'], axis=0)
    if row['id'] == '68c56e152c6399af':  # research/maxwell-scale/README.md
        return 'maxwell', np.array([1010., 231.5])
    if row.get('point'):
        return 'mark', np.rint(np.array(row['point'])*[w-1, h-1]/1000)
    return 'centre', np.array([w-1, h-1])/2


def registration(p, shape, items):
    """Nested footprints. A texture maximum is not a periodicity measurement."""
    h, w = shape
    boxes, details, distances = [], 0, []
    for r in items:
        if not r['angles']:
            continue
        scale = np.array([r['w']/w, r['h']/h])
        pos = (p+.5)*scale
        delta = pos-r['focus']
        distances.append(np.linalg.norm(delta/scale)*KM)
        if all(0 <= z < 384 for z in pos-[r['x'], r['y']]):
            boxes.append(r['reverse'])
            details += int(all(-24 <= z < 24 for z in delta))
    scores = [n for n in boxes if n is not None]
    return dict(fields=len(boxes), details=details, reverse=max(scores, default=None),
                distance=round(float(min(distances)), 1) if distances else None)


@lru_cache(maxsize=1)
def native_heights():
    """Recover the verified GTDR v2 grid without resampling radar pixels as heights."""
    folder = SITE/'media/gtdr-v2'
    info = read(folder/'manifest.json')
    source = read(ROOT/'atlas/sources.json')['Venus_Magellan_Topography_Global_4641m_v02.tif']
    if info['source'] != source['sha256'] or len(info['blocks']) != 8:
        raise ValueError('Different GTDR source')
    result = np.empty((4096, 8192), dtype='<i2')
    for i, block in enumerate(info['blocks']):
        raw = (folder/f'{i}.bin').read_bytes()
        if sha256(raw).hexdigest() != block['sha256']:
            raise ValueError('Changed GTDR block')
        delta = np.frombuffer(zlib.decompress(raw), '<i2').reshape(512, 8192)
        result[i*512:(i+1)*512] = np.cumsum(delta, axis=1, dtype='<i2')
    if np.count_nonzero(result != -32768) != info['cells']:
        raise ValueError('Different GTDR coverage')
    return result


def near_heights(b, xy):
    """3 by 3 aligned neighbourhood. One value per 15 km tile, north first."""
    lon = b['west']+(xy[0]+.5)/b['width']*(b['east']-b['west'])
    lat = b['north']-(xy[1]+.5)/b['height']*(b['north']-b['south'])
    dy = math.degrees(15/6051)
    dx = dy/math.cos(math.radians(lat))
    def edges(v, d):
        return [math.ceil((v+k*d)*(4096/180)-.5) for k in (-1.5, -.5, .5, 1.5)]
    x, y = edges(180+lon, dx), edges(90-lat, dy)
    grid = native_heights()
    heights = []
    for top, bottom in zip(y, y[1:]):
        for left, right in zip(x, x[1:]):
            patch = grid[max(0, top):max(0, bottom), np.arange(left, right) % 8192]
            valid = patch[patch != -32768]
            enough = valid.size*2 >= (bottom-top)*(right-left)
            heights.append(int(np.median(valid)) if enough else None)
    return heights


@lru_cache(maxsize=1)
def archived_heights():
    snapshot = read(ROOT/'research/review/runs/reading/near-1-B062-016.json')
    source = read(ROOT/'atlas/sources.json')['Venus_Magellan_Topography_Global_4641m_v02.tif']
    if snapshot['source'] != source['sha256'] or snapshot['cellKm'] != 15:
        raise ValueError('Different archived GTDR source')
    return snapshot['locations']


def neighbourhood(key, window, point):
    if (SITE/'media/gtdr-v2/manifest.json').exists():
        return near_heights(window, point)
    # Portable checkouts can replay the signed-off pilot. Never borrow a nearby profile.
    old = archived_heights().get(key)
    return old[1] if old and old[0] == point else None


def relief(b):
    """Only cell centres within the geographical window. No upsampling for small features."""
    def indices(a, z):
        return np.arange(math.ceil(a-.5), math.ceil(z-.5))
    i = indices(1024*(.5-b['north']/180), 1024*(.5-b['south']/180))
    j = indices(2048*(1.5+b['west']/360), 2048*(1.5+b['east']/360))
    grid = terrain()[i[:, None], j % 2048]
    vals = grid[grid != -32768]
    return dict(n=int(vals.size), cells=grid.size,
                low=int(vals.min()) if vals.size else None, high=int(vals.max()) if vals.size else None,
                east=[int(np.median(c[c != -32768])) if np.any(c != -32768) else None for c in grid.T])


def smooth_pair(a):
    """Keep the other look out of the smoothing kernel at the join."""
    return np.hstack([cv.GaussianBlur(half, (5, 5), .95) for half in np.hsplit(a, 2)])


@lru_cache(maxsize=6)
def image(path):
    # The envelope (including the separate lossless gap mask) is checked by tools.survey.
    data = re.findall(r'data:image/(?:jpeg|png);base64,([A-Za-z0-9+/=]+)', (SITE/path).read_text())
    layers = [cv.imdecode(np.frombuffer(base64.b64decode(v), 'u1'), cv.IMREAD_GRAYSCALE) for v in data]
    if len(layers) not in (1, 2):
        raise ValueError(path)
    a = layers[0].astype('f')
    if len(layers) == 2:
        # view_previews stores 255 (transparent) on valid pixels, 0 on gaps.
        a[layers[1] == 0] = np.nan
    if '/visual/' in path:
        a[a < 8] = np.nan
        return smooth_pair(a)
    return cv.GaussianBlur(a, (5, 5), .95)


def sample(a, step, origin, xy):
    """Bilinear samples. Screen x east, y south. Off-grid and masked samples remain missing."""
    at = (xy/step+origin).astype('f')
    result = cv.remap(a, at.reshape(-1, at.shape[-2], 2), None, cv.INTER_LINEAR,
                      borderMode=cv.BORDER_CONSTANT, borderValue=float('nan'))
    return result.reshape(at.shape[:-1])


def axes(deg):
    a = np.radians(deg)
    t = np.stack((np.cos(a), np.sin(a)), -1)
    return t, np.stack((-np.sin(a), np.cos(a)), -1)


def probes(a, step, origin, angles, offsets, along=ALONG, across=ACROSS):
    t, n = axes(angles)
    xy = along[None, :, None, None]*t[:, None, None, :]+across[None, None, :, None]*n[:, None, None, :]
    grid = xy[None]+np.array(offsets)[:, None, None, None, :]
    return sample(a, step, origin, grid)


def differences(samples):
    return samples[..., 2::2]-samples[..., 1::2]


def best(a, step, origin):
    # Repeat the complete selection at each control to account for angle and width search.
    samples = probes(a, step, origin, ANGLES, OFFSETS)
    scans = differences(samples)
    strengths = np.abs(np.median(scans, axis=2))
    good = np.isfinite(samples).all(axis=(1, 2, 3))
    if not good[0]:
        return None
    i, j = np.unravel_index(strengths[0].argmax(), strengths[0].shape)
    peak = float(strengths[0, i, j])
    controls = strengths[1:][good[1:]].max(axis=(1, 2))
    return int(ANGLES[i]), int(j), peak, int(controls.size), int((controls < peak).sum())


def response(a, step, origin, angle, j):
    if a is None:
        return None
    cross = np.arange(-8, 9)*.3
    q = probes(a, step, origin, np.array([angle]), [(0, 0)], across=cross)[0, 0]
    k = (1, 2, 4)[j]
    local = q[:, 8+k]-q[:, 8-k]
    if not np.isfinite(q[:, 8-k:9+k]).all():
        return None
    d = float(np.median(local))
    profile = [round(float(z)) if np.isfinite(z) else None for z in np.median(q, axis=0)]
    sign = np.sign(d)
    supported = int(np.sum(sign*local >= 12)) >= 12
    along = np.concatenate((ALONG-3.825, ALONG+3.825))
    v = differences(probes(a, step, origin, np.array([angle]), [(0, 0)], along))[0, 0, :, j]
    tails = [None if not np.isfinite(seg).all() else bool((sign*seg >= 12).sum() >= 12)
             for seg in np.split(v, 2)]
    return dict(profile=profile, sign=int(sign) if supported else 0, tails=tails)


def read_echo(a, peer, step, origin):
    chosen = best(a, step, origin)
    if chosen is None:
        return None
    angle, j, peak, n, wins = chosen
    here = response(a, step, origin, angle, j)
    other = response(peer, step, origin, angle, j)
    relation = 'missing' if other is None else 'weak'
    if here is None:
        return None
    if here['sign'] and other and other['sign']:
        relation = 'swap' if here['sign'] != other['sign'] else 'same'
    return dict(angle=angle, width=(.6, 1.2, 2.4)[j], contrast=round(peak, 1),
                n=n, wins=wins, here=here, other=other, relation=relation)


def perimeter(a, step, corners):
    """Fixed chords, plus the same test translated eight times. A bright ridge needs two flanks."""
    rows = []
    points = np.array(corners)
    for start, end in zip(points, np.roll(points, -1, axis=0)):
        v = (end-start)*step
        length = np.linalg.norm(v)
        degrees = np.degrees(np.arctan2(v[1], v[0]))
        h = np.linspace(.225, length-.225, round(length/.225))
        run = np.r_[np.linspace(-2.4, -.225, 11), h, np.linspace(length+.225, length+2.4, 11)]
        q = probes(a, step, start, np.array([degrees]), OFFSETS, run, np.array([-.6, 0., .6]))[:, 0]
        contrast = q[..., 1]-np.maximum(q[..., 0], q[..., 2])

        def coverage(z):
            return round(float((z >= 12).mean())*100) if np.isfinite(z).all() else None
        values = [coverage(z[11:-11]) for z in contrast]
        controls = [z for z in values[1:] if z is not None]
        rows.append(dict(km=round(float(length), 1), percent=values[0],
                         before=coverage(contrast[0, :11]), after=coverage(contrast[0, -11:]),
                         n=len(controls), wins=sum(z < values[0] for z in controls) if values[0] is not None else None))
    return rows


def fine_signs(row, pos, echo):
    """Same bracket on 1:1 JPEGs. Both plates come from the same observation."""
    if not echo or not row.get('detail'):
        return [None, None]
    _, first = subject(row, None)
    corner = np.clip(first-150, 0, np.array(row['shape'][::-1])-300)
    j = (.6, 1.2, 2.4).index(echo['width'])
    signs = []
    for side, a in zip(('here', 'other'), np.hsplit(image(row['detail']), 2)):
        if echo[side] is None:
            signs.append(None)
            continue
        r = response(a, KM, pos-corner, echo['angle'], j)
        signs.append(None if r is None else r['sign'])
    return signs


def group(source, code, evidence, e, fine):
    """Order the next comparisons. No automatic changes to the grades or original notes."""
    if source == 'centre':
        return 'background'
    if source in ('maxwell', 'dots', 'field', 'span'):
        return 'reference'
    if code in SEAMS:
        return 'strip'
    if code in FLOWS:
        return 'flow'
    if evidence['geology'] == 'against' or evidence['place'] == 'against':
        return 'terrain'
    if not e or not e['here']['sign']:
        return 'open'
    if e['relation'] == 'swap' or any(e['here']['tails']):
        return 'terrain'
    if (e['n'] < 8 or e['wins'] < 8 or fine[0] != e['here']['sign']
            or None in e['here']['tails']):
        return 'open'
    if (e['relation'] == 'same' and fine[1] == fine[0] and evidence['reverse'] == 'support'
            and e['other']['tails'] == [False, False]):
        return 'paired'
    return 'local'


def build():
    cv.setNumThreads(1)
    rows = read(RADAR/'gallery.json')['rows']
    priorities = read(RADAR/'priorities.json')['records']
    windows = {b['id']: b for b in read(RADAR/'footprints.json')['windows']}
    sides = {(r['window'], r['side']): r for r in rows}
    items = defaultdict(list)
    for r in read(RADAR/'second-look.json')['items']:
        items[r['id'], r['look']].append(r)
    region = {key: relief(b) for key, b in windows.items()}
    # A legacy fixed-only look can have a locally registered opposite without a
    # joint survey area. Use it only at its independently validated original mark.
    fixed = {v['id'] for v in read(RADAR/'context.json')['visual'] if v['opposite'] is not None}
    original = Counter()
    result = {}
    for r in rows:
        key, side, code = r['window'], r['side'], r['id'][:8]
        prior = priorities.get('visual:'+code, {})
        request = prior.get('targeted')
        source, pos = subject(r, request)
        fields = items[key, side]
        if r.get('point'):
            _, first = subject(r, None)
            old = registration(first, r['shape'], fields)
            original.update(markers=1, anywhere=int(old['distance'] is not None),
                            inField=int(bool(old['fields'])), inDetail=int(bool(old['details'])),
                            nine=int(old['reverse'] == 9))
        box = registration(pos, r['shape'], fields)
        a = image(r['image'])
        b = windows[key]
        peer = sides.get((key, 'Left' if side == 'Right' else 'Right'))
        paired = (b['sharedPixels'] or 0) > 0
        local = b['sharedPixels'] is None and source == 'mark' and code in fixed
        other = image(peer['image']) if peer and (paired or local) else None
        size = np.array(r['shape'][::-1])
        if list(size) != [b['width'], b['height']] or (other is not None and a.shape != other.shape):
            raise ValueError('Different geometry '+key)
        step = KM*size/np.array(a.shape[::-1])
        origin = (pos+.5)*KM/step-.5
        echo = read_echo(a, other, step, origin)
        fine = fine_signs(r, pos, echo)
        label = group(source, code, prior.get('evidence'), echo, fine)
        item = dict(source=source, point=np.round(pos, 2).tolist(), group=label, box=box, echo=echo, fine=fine)
        if source == 'field':
            if list(a.shape[::-1]) != request['previewSize']:
                raise ValueError('Preview changed')
            item['edges'] = perimeter(a, step, request['previewCorners'])
        item['near'] = neighbourhood(r['id'], b, item['point'])
        result[r['id']] = item
    counts = Counter(v['group'] for v in result.values())
    return dict(schema=SCHEMA, groups={k:counts[k] for k in GROUPS}, original=dict(original),
                regions=region, rows=result)


def encode(doc):
    return json.dumps(doc, separators=(',', ':'), allow_nan=False)+'\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    doc = build()
    if args.write:
        OUTPUT.write_text(encode(doc), encoding='utf-8')
    else:
        print(encode(doc), end='')
