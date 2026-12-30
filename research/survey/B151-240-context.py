"""Revisit the top refinement and compare a separate dark patch at matched granularity."""
import argparse
from pathlib import Path

import numpy as np
from tools import pyramid_refine, pyramids, survey_contours as c
from tools import survey_grid as g, survey_review as review, visual_sheets
from tools.survey_worker import publish_local


JOB = 'B151-240'
TARGET = Path(__file__).with_suffix('.json')


def examine(doc):
    records = {r['id']: r for r in doc['records']}
    r = records['V151-242']
    audit = g.read(g.SURVEY / (JOB+'-refine.json'))
    peak, = (v for v in audit['records'] if v['window'] == r['id'] and v['look'] == 'Right')
    seed, = peak['ties']
    x, y, d, a, value = seed['seed']
    grid = visual_sheets.grid(r, 'Right')
    result = pyramid_refine.refine_seed(dict(pose=(x, y, d, a), score=value), *pyramids.prepare(grid))
    if any(result[key] != peak['registered'][key] for key in ('x', 'y', 'score', 'side_px', 'deg')):
        raise ValueError('Different peak')
    return dict(window=r['id'], look='Right', result=result)


def compare(doc):
    r, = (row for row in doc['records'] if row['id'] == 'V151-245')
    best = r['views']['Right']['contours']['dark']['best']
    if (best['x'], best['y'], best['radius_px']) != (530.5, 704.5, 16):
        raise ValueError('Different location')
    grids = [c._reduce(c._check(visual_sheets.grid(r, look)), 2) for look in ('Right', 'Left')]

    def read_at(x, y):
        if not all(valid[y, x] for _, valid in grids):
            return None
        values = []
        for image, _ in grids:
            family, contrast, _ = next(c._responses(image, np.array([x]), np.array([y])))
            if family != 'dark':
                raise ValueError('Changed response order')
            values.append(c._score(float(contrast[0])))
        # Input-look fluctuation only. The control centres cannot overlap the target.
        raw = grids[0][0][y-13:y+14, x-13:x+14].astype(float)
        rough = np.mean([np.abs(np.diff(raw, axis=i)).mean() for i in (0, 1)])
        return dict(x=2*x+.5, y=2*y+.5, roughDN=round(float(rough), 6),
                    right=values[0], left=values[1])

    mark = read_at(265, 352)
    if (mark['right'], mark['left']) != (best['score'], best['opposite']):
        raise ValueError('Different contour comparison')
    h, w = grids[0][0].shape
    candidates = []
    for y in range(13, h-13, 27):
        for x in range(13, w-13, 27):
            if abs(x-265) < 27 and abs(y-352) < 27:
                continue
            field = read_at(x, y)
            if field is not None:
                candidates.append(field)
    candidates.sort(key=lambda t: abs(t['roughDN']-mark['roughDN']))
    return dict(window=r['id'], radiusPx=16, mark=mark, eligible=len(candidates),
                nearest=candidates[:16], method='Disjoint 54 px squares on a fixed grid from the upper left. '
                'Match mean absolute horizontal and vertical neighbour differences of 2x2 means in Right. '
                'Break ties in row order. Require both looks throughout. Compare the Left score at fixed centres.')


def evaluate():
    doc = g.read(review.path_for(JOB, review.method()))
    if doc['job'] != JOB or g.identity(doc['records']) != doc['payload_sha256']:
        raise ValueError('Changed batch')
    return dict(job=JOB, source=doc['payload_sha256'], addedAreaKm2=0, exploratory=True,
                peak=examine(doc), dark=compare(doc),
                limit='Selected peaks, unmatched terrain and correlated samples. No significance test.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    data = evaluate()
    if write and not TARGET.exists():
        publish_local(data, TARGET)
    if g.read(TARGET) != data:
        raise ValueError('Different measurements')
    print(JOB, g.identity(data))
