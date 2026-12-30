"""Lessons 085/086. Fixed mask support at all archived maxima and first sight alerts."""
import argparse
import math
import runpy

import cv2 as cv
import numpy as np

from tools import survey, survey_grid as g, survey_review as review, survey_stereo as stereo
from tools import visual_features, visual_review as vr, visual_sheets
from tools.pyramid_layers import verify
from tools.pyramids import prepare, square_pixels
from tools.survey_worker import publish_local

JOB = 'B194-104'
OUTPUT = g.SURVEY/f'{JOB}-stereo-fields.json'
choose = runpy.run_path(str(g.SURVEY/'B079-000-refine.py'))['select']


def support(grid, x, y, radius):
    """Report the full intended support even when part lies outside this tile."""
    left, top = math.floor(x-radius), math.floor(y-radius)
    right, bottom = math.ceil(x+radius)+1, math.ceil(y+radius)+1
    total = (right-left)*(bottom-top)
    if grid is None:
        return dict(total=total, valid=0, state='noLook', complete=False)
    h, w = grid.shape
    sample = grid[max(0, top):min(h, bottom), max(0, left):min(w, right)]
    count = int(np.isfinite(sample).sum())
    state = 'edge' if sample.size < total else 'complete' if total == count else 'gap'
    return dict(total=total, valid=count, state=state, complete=count == total)


def check_pose(pose, targets):
    if not pose:
        return None
    values = {}
    for label, (grid, data) in targets.items():
        x, y, side, deg = (pose[k] for k in ('x', 'y', 'side_px', 'deg'))
        result = support(grid, x, y, .93*side+2)
        metrics = verify(*data, x, y, side, deg) if grid is not None else None
        if result['complete'] != bool(metrics):
            raise ValueError('Mask and verifier disagree')
        values[label] = dict(result, score=metrics and metrics['score'])
    return dict(pose=pose, **values)


def check_mark(grids, x, y, saved):
    checks = {k:support(grid, x, y, 32) for k, grid in grids.items()}
    for label in ('reverse','stereo'):
        values = visual_features.comparisons(grids['own'], grids[label], x, y)
        if label == 'reverse' and values != saved:
            raise ValueError('Different fixed mark')
        checks[label].update(correlation=values['opposite'], offsets=values['offsetOpposite'])
    return dict(x=x, y=y, **checks)


def calculate(download):
    cv.setNumThreads(1)
    version = g.version()
    base = g.read(g.receipt(JOB, version))
    g.validate(base, version)
    rows = survey.batches(survey.products()[0])[JOB]
    numeric = g.read(review.path_for(JOB, review.method()))
    review.validate(numeric, JOB, rows, review.method())
    visual = g.read(vr.path(JOB, vr.method()))
    vr.validate(visual, rows, numeric, vr.method())
    tiles = g.windows(JOB)
    extent = stereo.stereo_extent(tiles)
    data = stereo.stereolook(JOB, extent, download)
    records, marks = [], {}
    for tile, row, r, sight, raw in zip(tiles, rows, numeric['records'], visual['records'],
                                         stereo.stereo_tiles(data, tiles), strict=True):
        if tile['id'] != r['id'] or tile['window'] != r['window']:
            raise ValueError('Unexpected tile')
        z = square_pixels(raw, row['shape'][1])
        grids = {k:visual_sheets.grid(r,k) for k,v in r['views'].items() if v}
        views = {}
        for side, grid in grids.items():
            reverse = 'Right' if side == 'Left' else 'Left'
            sources = dict(own=grid, reverse=grids.get(reverse), stereo=z)
            targets = {k:(a, prepare(a) if a is not None else None) for k,a in sources.items()}
            shapes = r['views'][side]['shapes']
            views[side] = {name:check_pose(shapes[key], targets)
                           for name,key in [('standard','best'), ('fine','refineBest')]}
            note = sight['views'][side]
            if 'followUp' in note:
                x,y = vr.coordinates(row, note['observation'])[:2]
                marks[note['sha256'][:8]] = dict(window=row['id'], look=side,
                                                 **check_mark(sources, x, y, note['check']))
        records.append(dict(id=row['id'], sha256=g.digest(raw.tobytes()),
                            valid=int(np.isfinite(z).sum()), views=views))
    summary = {}
    for kind in ('standard', 'fine', 'marks'):
        values = list(marks.values()) if kind == 'marks' else [
            v[kind] for r in records for v in r['views'].values()]
        valid = [item for item in values if item is not None]
        summary[kind] = dict(total=len(values), present=len(valid),
                             **{label:sum(v[label]['complete'] for v in valid)
                                for label in ('own','reverse','stereo')})
    i, side, best = choose(numeric['records'])
    return dict(job=JOB, survey=base['payload_sha256'], review=numeric['payload_sha256'],
                visual=visual['digest'], plan=g.digest((g.SURVEY/f'{JOB}-plan.md').read_bytes()),
                url=stereo.URL, etag=stereo.ETAG, window=extent, sha256=g.digest(data.tobytes()),
                records=records, marks=marks, summary=summary, addedAreaKm2=0,
                strongest=dict(id=records[i]['id'], side=side, best=best),
                limits='Use archived rounded coordinates for these support counts. The separate '
                       'refinement replay uses the original unrounded pose. Stereo can share passes. '
                       'Full support is necessary but does not guarantee texture or a correlation.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    evidence = calculate(args.download)
    if args.write:
        publish_local(evidence, OUTPUT)
    elif evidence != g.read(OUTPUT):
        raise SystemExit('Changed coverage')
    print(JOB, g.identity(evidence), evidence['summary'])
