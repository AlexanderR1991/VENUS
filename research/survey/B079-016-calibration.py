"""Synthetic follow-up to 044-scale-010. No radar inputs, fitting or threshold changes."""
import argparse
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g
from tools.survey_worker import publish_local

HERE = Path(__file__)
SCALE = runpy.run_path(str(HERE.with_name('B079-008-scale.py')))
PROBE = SCALE['probe']
SEED = 79016
CENTRES = [[0, 0], [1, 0], [0, 1], [-1, 0], [0, -1]]
FACTORS = {'full': 1, 'half': .5}
GAPS = [0, 60, 90, 120, 180]
MID = 80


def masks():
    """Horizontal ellipse, polar gap measured clockwise from image right."""
    y, x = np.mgrid[-MID:MID+1, -MID:MID+1]
    theta = (np.degrees(np.arctan2(y, x)) - 17) % 360
    for size, f in FACTORS.items():
        for shape, ratio in [('circle', 1), ('oval', 4/3)]:
            r2 = x*x + (ratio*y)**2
            band = ((7*f)**2 <= r2) & (r2 <= (12*f)**2)
            for gap in GAPS:
                yield f'{shape}-{size}-{gap}', band & (theta >= gap)
    yield 'step', x >= 0
    yield 'flat', np.zeros_like(x, dtype=bool)


def run():
    source = g.read(PROBE['RULE'])
    fixed = dict(radiiPx=dict(coreMax=4, rimInclusive=[7, 12], outerInclusive=[15, 21]),
                 required=9, sectors=12, turns=[0, .5], stepPx=48)
    if any(source[key] != value for key, value in fixed.items()):
        raise ValueError('Different sector rule')
    rules = {name: SCALE['scaled'](fixed, f) for name, f in FACTORS.items()}
    # Pair each noise field across shapes, test sizes, centres and amplitudes.
    rng = np.random.Generator(np.random.PCG64(SEED))
    fields = rng.integers(-8, 9, size=(4, 2*MID+1, 2*MID+1), dtype=np.int16)
    noise = [np.zeros_like(fields[0]), *fields, *(4*fields)]
    results = {}
    for name, mask in masks():
        clean = 100 + 40*mask.astype(np.int16)
        images = [clean+n for n in noise]
        results[name] = {}
        for key, rule in rules.items():
            for statistic in (np.mean, np.median):
                bits = []
                for dx, dy in CENTRES:
                    codes = []
                    for image in images:
                        result = PROBE['compare'](image, MID+dx, MID+dy, rule, statistic)
                        if result['outcome'] not in ('pass', 'fail'):
                            raise ValueError('Missing support on a synthetic input')
                        codes.append('1' if result['outcome'] == 'pass' else '0')
                    bits.append(''.join(codes))
                results[name][key+'_'+statistic.__name__] = bits
    return dict(job='B079-016', method='synthetic-rim-controls-v1', addedAreaKm2=0,
                sourceLesson='044-scale-010', rule=g.identity(source), rules=rules,
                seed=SEED, shape=[161, 161], levels=[100, 140], gapStartDeg=17,
                gapWidthsDeg=GAPS, ovalAxisRatio=[4, 3], centresDxDy=CENTRES,
                columns=['clean', '8a', '8b', '8c', '8d', '32a', '32b', '32c', '32d'],
                decisions=len(results)*len(CENTRES)*len(noise)*len(rules)*2,
                passBitsByCentre=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = run()
    target = HERE.with_suffix('.json')
    if args.write:
        publish_local(result, target)
    elif result != g.read(target):
        raise SystemExit('Synthetic control results differ')
    print(g.identity(result), result['decisions'], 'synthetic comparisons')
