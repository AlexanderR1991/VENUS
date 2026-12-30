"""Replay two northern tests and verify stereo coverage near the south pole."""
import argparse
from pathlib import Path
import runpy

import numpy as np
from tools import survey_grid as g, survey_stereo, survey_review as review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B298-016'
PLAN = g.SURVEY / (JOB+'-plan.md')


def previous(check, function, **constants):
    # Load a private copy of each archived routine, leaving its own inputs and code intact.
    fn = runpy.run_path(str(g.SURVEY / ('B052-016-'+check+'.py')))[function]
    fn.__globals__.update(constants)
    return fn


def stereo():
    tiles = g.windows(JOB)
    try:
        survey_stereo.stereo_extent(tiles)
    except ValueError as exc:
        if str(exc) != 'Outside the stereo product':
            raise
    else:
        raise ValueError('Recheck stereo coverage')
    starts = {t['window'][1] - 9764 for t in tiles}
    if starts != {219100} or len(tiles) != 8:
        raise ValueError('Check row registration')
    return dict(job=JOB, windows=[t['id'] for t in tiles], firstStereoRow=219100,
                productRows=173307, covered=0, addedAreaKm2=0)


def mask():
    readings = g.read(g.SURVEY / (JOB+'-readings.json'))
    batch = g.read(review.path_for(JOB, review.method()))
    if g.identity(batch['records']) != readings['source']:
        raise ValueError('Different pixel source')
    fields = []
    for row, pair in zip(batch['records'], readings['records'], strict=True):
        if row['id'] != pair['window']:
            raise ValueError('Window mismatch')
        valid = np.isfinite(visual_sheets.grid(row, pair['look']))
        coords = np.array(pair['pixels'])
        h, w = valid.shape
        if np.any(coords < 32) or np.any(coords >= [w-32, h-32]):
            raise ValueError('Truncated field')
        points = []
        for x, y in pair['pixels']:
            region = valid[y-32:y+33, x-32:x+33]
            points.append(dict(x=x, y=y, valid=bool(valid[y, x]), missing=int((~region).sum())))
        left, top = coords.max(axis=0)-32
        right, bottom = coords.min(axis=0)+33
        overlap = valid[top:bottom, left:right]
        fields.append(dict(window=row['id'], look=pair['look'], points=points,
                           overlapPx=int(overlap.size), validOverlapPx=int(overlap.sum())))
    return dict(job=JOB, readings=g.identity(readings), sizePx=65, addedAreaKm2=0,
                exploratory=True, records=fields,
                limit='Partial overlaps do not replace the complete-field comparison.')


def evaluate(check, write=False, pairs=None):
    if check == 'mask':
        result = mask()
    elif check == 'coverage':
        result = stereo()
    elif check == 'refine':
        result = previous(check, 'audit', JOB=JOB)(write, pairs)
    else:
        result = previous(check, 'evaluate', JOB=JOB, SECOND=g.SURVEY/(JOB+'-second.json'))()
    target = PLAN.with_name(JOB+'-'+check+'.json')
    if write and not target.exists():
        publish_local(result, target)
    if result != g.read(target):
        raise ValueError('Changed '+check)
    print(JOB, check, g.identity(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--pairs', type=Path)
    parser.add_argument('--only', choices=['readings', 'refine', 'coverage', 'mask'])
    opt = parser.parse_args()
    for check in ([opt.only] if opt.only else ['readings', 'refine', 'coverage', 'mask']):
        evaluate(check, opt.write, opt.pairs)
