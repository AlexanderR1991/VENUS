"""Reapply the B194-104 direction transfers to its southern neighbour."""
import argparse
import json
import runpy

from tools import second_look, survey, survey_grid as grid, survey_review as review
from tools.survey_directions import SUB
from tools.survey_worker import publish_local

JOB = 'B195-104'
OUTPUT = grid.SURVEY / (JOB + '-cross.json')
REFERENCE = runpy.run_path(str(grid.SURVEY / 'B194-104-cross.py'))


def calculate(layout_only=False):
    numeric = grid.read(review.path_for(JOB, review.method()))
    review.validate(numeric, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    details = grid.read(second_look.path(JOB, second_look.method()))
    second_look.validate(details, numeric, second_look.method())
    layout = REFERENCE['layout'](details['records'])
    plan = grid.SURVEY / (JOB + '-plan.md')
    result = dict(job=JOB, plan=grid.digest(plan.read_bytes()), source=numeric['payload_sha256'],
                  second=details['digest'], geometry=layout, geometrySHA256=grid.identity(layout))
    if layout_only:
        return result
    transfers = REFERENCE['transfers'](numeric['records'], layout)
    return dict(**result, cropOriginsXY=[list(p) for p in REFERENCE['DISTANCE']['CROPS']],
                cropSize=SUB, results=transfers, summary=REFERENCE['summary'](layout['pairs'], transfers),
                addedAreaKm2=0, basis='Each result corresponds to the pair at the same index. '
                'Coordinates are upper left corners. aInB tests on B, bInA on A. '
                'Crops and overlapping fields share pixels.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--layout', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    evidence = calculate(args.layout)
    if args.layout:
        print(json.dumps(evidence))
    else:
        if args.write:
            publish_local(evidence, OUTPUT)
        elif evidence != grid.read(OUTPUT):
            raise SystemExit('Different geometry or transfers')
        print(JOB, evidence['geometrySHA256'], grid.identity(evidence))
