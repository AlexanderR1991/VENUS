"""Reapply the archived controls for grid forecasts, refinements and image readings."""
import argparse
from pathlib import Path
import runpy

from tools import survey_grid as g
from tools.survey_worker import publish_local

JOB = 'B151-240'
PLAN = g.SURVEY / (JOB+'-plan.md')
CHECKS = ('refine', 'controls', 'readings')


def archived(script, name, **options):
    # Each call uses a separate copy of the archived module and its constants.
    fn = runpy.run_path(str(g.SURVEY / (script+'.py')))[name]
    fn.__globals__.update(JOB=JOB, **options)
    return fn


def evaluate(check, write, pairs):
    if check == 'refine':
        result = archived('B052-016-refine', 'audit')(write, pairs)
    elif check == 'controls':
        result = archived('B298-016-controls', 'evaluate', PLAN=PLAN)()
    else:
        result = archived('B052-016-readings', 'evaluate', SECOND=g.SURVEY/(JOB+'-second.json'))()
    target = PLAN.with_name(JOB+'-'+check+'.json')
    if write and not target.exists():
        publish_local(result, target)
    if result != g.read(target):
        raise ValueError('Different '+check)
    print(JOB, check, g.identity(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--pairs', type=Path)
    parser.add_argument('--only', choices=CHECKS)
    opt = parser.parse_args()
    for check in ([opt.only] if opt.only else CHECKS):
        evaluate(check, opt.write, opt.pairs)
