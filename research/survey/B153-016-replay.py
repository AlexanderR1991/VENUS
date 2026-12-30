"""Replay three preregistered checks from the north on the equatorial strip."""
import argparse
from pathlib import Path
import runpy

import numpy as np
from tools import survey_grid as g, survey_review as review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B153-016'
PLAN = g.SURVEY / (JOB+'-plan.md')


def previous(check, function, **constants):
    # Load a private copy of each archived routine, leaving its own inputs and code intact.
    fn = runpy.run_path(str(g.SURVEY / ('B052-016-'+check+'.py')))[function]
    fn.__globals__.update(constants)
    return fn


def track():
    data = g.read(review.path_for(JOB, review.method()))
    if data['job'] != JOB or g.identity(data['records']) != data['payload_sha256']:
        raise ValueError('Different source')
    windows = g.windows(JOB)[-4:]
    ids = [w['id'] for w in windows]
    sweep = previous('track', 'sweep', WINDOWS=ids)
    config = sweep.__globals__
    summary = config['summary']
    strips = []
    for row, tile in zip(data['records'][-4:], windows, strict=True):
        if row['id'] != tile['id'] or row['window'] != tile['window'] or row['shape'] != [768, config['WIDTH']]:
            raise ValueError('Different registration')
        left = row['views']['Left']
        z = visual_sheets.grid(row, 'Left') if left else np.full(row['shape'], np.nan)
        if np.isfinite(z).sum() != (left['valid'] if left else 0):
            raise ValueError('Different mask')
        strips.append(z)
    rows = sweep(np.hstack(strips))
    return dict(job=JOB, source=data['payload_sha256'], look='Left', addedAreaKm2=0,
                plan=g.digest(PLAN.read_bytes()), windows=ids,
                reference='research/survey/B052-016-track.json',
                widthPx=config['WIDTH'], originStripX=config['ORIGIN'], stepPx=2*config['HALF'],
                controlPx=config['HALF'], rows=config['ROWS'], sizeXY=[49, 25], ddof=0,
                samples=rows, summary=summary(rows),
                byWindow={k: summary([r for r in rows if r['window'] == k]) for k in ids},
                limits=['Fixed rows and phase from V052-021. No fit to this region.',
                        'Change in grey-level standard deviation, lower minus upper field.',
                        'Adjacent locations share a control. Missing fields are excluded.'])


def evaluate(check, write=False, pairs=None):
    if check == 'track':
        result = track()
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
    parser.add_argument('--only', choices=['readings', 'refine', 'track'])
    opt = parser.parse_args()
    for check in ([opt.only] if opt.only else ['readings', 'refine', 'track']):
        evaluate(check, opt.write, opt.pairs)
