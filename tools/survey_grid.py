"""Stable raw FMAP jobs and content identities. The jobs partition this product only."""
import hashlib
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SURVEY = ROOT/'research/survey'
GRID = 'fmap75-band-v1'
WIDTH, HEIGHT, ROW, GROUP = 506928, 230948, 768, 8
LOOKS = ('Left', 'Right')
METHODS = {
    'pyramid-grid-v1': ['pyramid_layers', 'pyramid_grid', 'pyramid_pairs'],
    'refine-v1-paired': ['pyramid_layers', 'pyramid_refine', 'pyramid_refine_pairs'],
    'module-rows-3': ['module_rows'],
}
SHARED = ['pyramids', 'edge_trial', 'pyramid_survey', 'pyramid_atlas', 'survey_worker']


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(obj):
    return digest(json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def version():
    """Only measuring code, projection, dependencies and the two raster versions set the epoch."""
    meta = read(ROOT/'atlas/sources.json')
    source = identity({look: meta[look] for look in LOOKS})
    code = {}
    for key, programs in METHODS.items():
        paths = ['tools/'+s+'.py' for s in SHARED + programs] + ['requirements.txt', 'requirements-scan.txt']
        code[key] = identity({p: digest((ROOT/p).read_bytes().replace(b'\r\n', b'\n')) for p in paths})
    return dict(grid=GRID, source=source, algorithms=code)


def band(row):
    """Use latitude-dependent window widths. Merge a short tail into its neighbour."""
    y = row*ROW
    if not 0 <= y < HEIGHT:
        raise ValueError('Row outside FMAP')
    h = min(ROW, HEIGHT-y)
    phi = (8871191.6025 - 75*(y+h/2))/6051000
    width = round(1536/math.cos(phi))
    full, tail = divmod(WIDTH, width)
    n = full + int(tail >= width/2)
    return y, h, width, n


def jobs():
    for row in range(math.ceil(HEIGHT/ROW)):
        n = band(row)[3]
        for col in range(0, n, GROUP):
            yield f'B{row:03d}-{col:03d}', min(GROUP, n-col)


def windows(key):
    if not re.fullmatch(r'B[0-9]{3}-[0-9]{3}', key):
        raise ValueError('Expected job like B078-168')
    row, col = map(int, key[1:].split('-'))
    y, h, w, n = band(row)
    if col % GROUP or col >= n:
        raise ValueError('Unknown batch')
    return [dict(id=f'V{row:03d}-{i:03d}',
                 window=[i*w, y, w if i < n-1 else WIDTH-i*w, h])
            for i in range(col, min(n, col+GROUP))]


def receipt(key, ver):
    windows(key)
    return SURVEY/'runs'/f'{key}-{identity(ver)[:16]}.json'


def active(ver):
    return sorted((SURVEY/'runs').glob('*-'+identity(ver)[:16]+'.json'))


def status(valid, pixels):
    if not 0 <= valid <= pixels or pixels <= 0:
        raise ValueError('Impossible sample counts')
    return 'no_data' if not valid else 'complete' if valid == pixels else 'partial'


def validate(report, ver):
    if report['schema'] != 'venus-batch-v1' or report['version'] != ver:
        raise ValueError('Wrong method or source epoch')
    plan = windows(report['job'])
    if len(plan) != len(report['records']):
        raise ValueError('Partial batch')
    for row, expected in zip(report['records'], plan, strict=True):
        tile = row['tile']
        if {k: tile[k] for k in expected} != expected:
            raise ValueError('Tile claims an unassigned location')
        raw = row['standard']
        x, y, w, h = tile['window']
        shape = [h, round(w*math.cos((8871191.6025-75*(y+h/2))/6051000))]
        if raw['id'] != tile['id'] or raw['shape'] != shape:
            raise ValueError('Misregistered report')
        pixels = math.prod(shape)
        counts = []
        for side in LOOKS:
            if not re.fullmatch('[a-f0-9]{64}', tile[side]):
                raise ValueError('Missing source digest')
            c = raw[side]['counts']
            v = c['valid']
            if (c['pixels'] != pixels or row['coverage'][side] != status(v, pixels)
                    or min(c['paired']['tested'], c['pyramid']['tested'], c['grid']['proposals']) < 0
                    or c['paired']['tested'] + c['paired']['missing'] != c['pyramid']['tested']
                    or row['modules'][side]['triples'] < row['modules'][side]['incomplete']):
                raise ValueError('Inconsistent counters')
            counts.append(v)
        if not max(0, sum(counts)-pixels) <= raw['shared_pixels'] <= min(counts):
            raise ValueError('Impossible common mask')
        if (row['refined']['counts']['refined_reports'] !=
                sum(len(row['refined']['reports'][k]) for k in LOOKS)):
            raise ValueError('Inconsistent refinement')
    if report['payload_sha256'] != identity(report['records']):
        raise ValueError('Measurement payload changed')
