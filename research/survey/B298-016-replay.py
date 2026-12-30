"""Replay two northern tests and verify stereo coverage near the south pole."""
import argparse
from pathlib import Path
import runpy

from tools import survey_grid as g, survey_stereo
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


def evaluate(check, write=False, pairs=None):
    if check == 'coverage':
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
    parser.add_argument('--only', choices=['readings', 'refine', 'coverage'])
    opt = parser.parse_args()
    for check in ([opt.only] if opt.only else ['readings', 'refine', 'coverage']):
        evaluate(check, opt.write, opt.pairs)
