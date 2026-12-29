"""Reproduce the two image-pattern trials and controls on seven registered tiles."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path

import cv2 as cv
import numpy as np
import PIL

from tools.pyramid_atlas import ATLAS, ROOT, read_tile
from tools.pyramid_injection import inject
from tools.pyramid_layers import pyramid_scan
from tools.pyramid_recovery import matches
from tools.pyramid_sidelook import (
    FOUR_FACE_MIN, LIMIT, PEAK, combine, sidelook_scan, strict_hits,
)

OUTPUT = ROOT / 'research' / 'sidelook' / 'results.json'
PILOT = 749021
HOLDOUT = 483019
FACES = {'A': (1., -.66, .73, -1.), 'B': (1., .73, -.66, -1.)}
CONTROLS = ('flat', 'split_disk', 'split_rectangle', 'two_tone')
CHANNELS = ('v1', 'sidelook', 'combined', 'combined_strict')


def fresh_positions(index):
    """Separate columns from the pilot, no overlap among new targets."""
    rng = np.random.default_rng(HOLDOUT+index)
    return [(cx+int(rng.integers(-24, 25)), cy+int(rng.integers(-8, 9)),
             2*int(rng.integers(16, 53)), rng.uniform(0, 90))
            for cy in (125, 297, 469, 641) for cx in (355, 730, 1125)]


def render(base, positions, amplitude, kind):
    """One local copy. Preserve the same texture under all patterns."""
    z = base.copy()
    dy, dx = np.mgrid[-81:82, -81:82]
    for x, y, d, angle in positions:
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        u, v = dx*c + dy*s, dy*c - dx*s
        square = np.maximum(abs(u), abs(v)) <= d/2
        if kind in FACES:
            vals = FACES[kind]
            face = np.select((u > abs(v), v >= abs(u), -u > abs(v)),
                             vals[:3], default=vals[3])
            target = face*square
        elif kind == 'flat':
            target = square
        elif kind == 'split_disk':
            target = np.sign(u+v)*(u*u+v*v <= (d/2)**2)
        elif kind == 'split_rectangle':
            target = np.sign(u+2*v)*square*(abs(v) <= d/4)
        elif kind == 'two_tone':
            target = np.where(u+v >= 0, 1., -1.)*square
        else:
            raise ValueError(f'Unknown test: {kind}')
        z[y-81:y+82, x-81:x+82] += amplitude * target
    return np.clip(z, 1, 255)


def evaluate(grid, positions):
    """Run both detectors before comparing to the answer key."""
    baseline, _ = pyramid_scan(grid)
    extra, _ = sidelook_scan(grid)
    combined = combine(baseline, extra)
    strict = strict_hits(combined)
    stats = Counter(inserted=len(positions))
    for channel, rows in zip(CHANNELS, (baseline, extra, combined, strict), strict=True):
        found = len(matches(positions, rows))
        stats[channel] = found
        stats[channel+'_unmatched'] = len(rows)-found
    return stats


def run_tile(pair):
    cv.setNumThreads(1)
    i, site = pair
    g = read_tile(site['tile'])
    counts = {'unaltered': evaluate(g, [])}
    fresh = fresh_positions(i)
    for amplitude in (20, 40, 80):
        control = g.copy()
        pilot = inject(control, np.random.default_rng(PILOT+i), amplitude)
        for group, positions in (('pilot', pilot), ('fresh', fresh)):
            for kind in FACES:
                z = render(g, positions, amplitude, kind)
                if group == 'pilot' and kind == 'A':
                    np.testing.assert_array_equal(z, control)
                counts[f'{group}_{kind}_{amplitude}'] = evaluate(z, positions)
    for kind in CONTROLS:
        counts[kind] = evaluate(render(g, fresh, 40, kind), fresh)
    return dict(id=site['id'], sha256=site['tile']['sha256'], counts=counts)


def report(jobs):
    sites = json.loads((ATLAS/'registered.json').read_text(encoding='utf-8'))
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        records = list(pool.map(run_tile, enumerate(sites)))
    totals = {}
    for rec in records:
        for name, row in rec['counts'].items():
            totals.setdefault(name, Counter()).update(row)
    return dict(method='sidelook-v1', peak=PEAK, limit=LIMIT, four_face_min=FOUR_FACE_MIN,
                numpy=np.__version__, opencv=cv.__version__, pillow=PIL.__version__,
                seed_bases=dict(pilot=PILOT, fresh=HOLDOUT), faces=FACES,
                control_amplitude=40, totals=totals, tiles=records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=1, choices=range(1, 8))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--out', type=Path, help='Create a new report')
    mode.add_argument('--check', action='store_true', help='Compare counts to the published run')
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error('Choose a new output file')
    result = report(args.jobs)
    if args.check:
        ref = json.loads(OUTPUT.read_text(encoding='utf-8'))
        for key in ('tiles', 'totals'):
            if result[key] != ref[key]:
                raise SystemExit('Mismatch: '+key)
        print('All tile counts and totals agree.')
    elif args.out:
        with args.out.open('x', encoding='utf-8') as out:
            print(json.dumps(result, indent=2, allow_nan=False), file=out)
    print(json.dumps(result['totals'], indent=2))
