"""Out-of-window prediction from V079-021 A4. Preserve all original fields."""
import argparse
import runpy

import cv2 as cv
import numpy as np

from tools import focus_overlap, second_look as sl, survey, survey_controls as sc
from tools import survey_grid as g, survey_review as review
from tools.survey_worker import publish_local

JOB = 'B079-024'
PLAN = g.SURVEY/(JOB+'-plan.md')
previous = runpy.run_path(str(g.SURVEY/'B079-016-neighbours.py'))
MAIN = '117-72'
CONTROLS = ['117-69', '117-75']


def forecast():
    path = review.path_for('B079-016', review.method())
    source = g.read(path)
    row, = (r for r in source['records'] if r['id'] == 'V079-021')
    candidate, = (h for h in row['views']['Left']['directions']['hits'] if h['field']=='A4')
    if (source['payload_sha256'] != g.identity(source['records']) or candidate['joint'] != 9 or
            candidate['angles'] != [117,72] or candidate['km'] != [4.575,5.625]):
        raise ValueError('Different source field')
    spec = {f'117-{a}':dict(angles=[117,a],km=candidate['km']) for a in [72,69,75]}
    return spec, dict(source=path.relative_to(g.ROOT).as_posix(), window=row['id'], field='A4',
                      look='Left', digest=source['payload_sha256'])


def joint_outcomes(fields):
    """Report how many looks pass each combination, including none."""
    counts = [0]*8
    for field in fields:
        for view in field['views'].values():
            if view is not None:
                mask = sum(1<<k for k,name in enumerate([MAIN,*CONTROLS]) if sc.repeat(view[name]))
                counts[mask] += 1
    return dict(order=[MAIN,*CONTROLS], weights=[1,2,4], byMask=counts)


def interruption():
    """Positive control and two separated edges. Dark background fills the gap."""
    cases = []
    points = [(192,96),(192,288)]
    for gap in [0,2,4,8,16,32]:
        field = np.full((384,384),80,dtype=np.uint8)
        field[:,192:] = 150
        field[192-gap//2:192+gap//2,192:] = 80
        cases.append(dict(gapPx=gap,shared=focus_overlap.shared_rims(field,points)))
    return dict(input='384 × 384, west 80 DN, east 150 DN, horizontal gap 80 DN at mid-height',
                focus=points, medianPx=[3,7,15], percentile=[25,50,75], cases=cases)


def run():
    cv.setNumThreads(1)
    numeric = g.read(review.path_for(JOB, review.method()))
    review.validate(numeric, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    other = g.read(sl.path(JOB, sl.method()))
    sl.validate(other, numeric, sl.method())
    templates, source = forecast()
    records, positions = [], []
    for tile, data, detail in zip(sc.tiles(JOB), numeric['records'], other['records'], strict=True):
        fields = list(sc.fields(tile, templates))
        if data['id'] != tile['id'] or data['id'] != detail['id']:
            raise ValueError('Different window order')
        for side, view in data['views'].items():
            valid = sum(r['views'][side] is not None for r in fields)
            if valid != (view['directions']['valid'] if view else 0):
                raise ValueError('Different eligible fields')
            if view:
                positions.append(dict(window=tile['id'], look=side,
                                      **previous['coverage'](detail['views'][side]['items'])))
        records.extend(fields)
    pairs = list(previous['local_pairs'](numeric['records']))
    return dict(job=JOB, plan=g.digest(PLAN.read_bytes()), source=numeric['payload_sha256'],
                second=other['digest'], addedAreaKm2=0, prediction=source,
                templates=templates, summary={key:sc.summarise(records,key) for key in templates},
                contrasts=previous['contrasts'](records,{MAIN:CONTROLS}), fields=records,
                joint=joint_outcomes(records), local=pairs, positions=positions,
                synthetic=interruption())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    results = run()
    path = g.SURVEY/(JOB+'-transfer.json')
    if write:
        publish_local(results, path)
    elif results != g.read(path):
        raise SystemExit('Changed templates or locations')
    print(JOB, g.identity(results), len(results['fields']), 'fields')
