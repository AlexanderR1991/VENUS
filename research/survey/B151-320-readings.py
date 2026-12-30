"""Lesson 081 on two fixed readings. Test all marks and eight exact metric offsets."""
import argparse
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from tools import survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.survey_worker import publish_local


JOB = 'B151-320'
TARGET = g.SURVEY/f'{JOB}-readings.json'
PLAN = g.SURVEY/f'{JOB}-plan.md'
SECOND = g.SURVEY/f'{JOB}-second.json'
LABELS = ('first', 'second')
PIXEL_KM = .075
RADIUS_KM = 1
OFFSETS = [(dx, dy) for dy in (-2, 0, 2) for dx in (-2, 0, 2) if dx or dy]


def sample(mask, best, x, y, dx=0, dy=0):
    """Only sample the mask at a rounded pixel. Measure with exact offsets in km."""
    u, v = round(x+dx/PIXEL_KM), round(y+dy/PIXEL_KM)
    h, w = mask.shape
    inside = 0 <= u < w and 0 <= v < h
    valid = inside and bool(mask[v, u])
    reason = None
    if not inside:
        reason = 'edge'
    elif not valid:
        reason = 'missingCentre'
    elif best is None:
        reason = 'missingMaximum'
    distance = None
    if reason is None:
        distance = math.hypot((x-best['x'])*PIXEL_KM+dx, (y-best['y'])*PIXEL_KM+dy)
    return dict(x=u, y=v, dxKm=dx, dyKm=dy, valid=valid, reason=reason,
                distanceKm=round(distance, 5) if distance is not None else None,
                within1km=distance <= RADIUS_KM if distance is not None else None)


def measure_mark(mask, best, row, view):
    x, y = vr.coordinates(row, view['observation'])[:2]
    mark = sample(mask, best, x, y)
    if mark['valid'] != view['check']['centreValid']:
        raise ValueError('Different centre validity at '+row['id'])
    mark['status'] = view['observation']['status']
    mark['controls'] = [sample(mask, best, x, y, dx, dy) for dx, dy in OFFSETS]
    return mark


def counts(points):
    return dict(total=len(points), measured=sum(p['reason'] is None for p in points),
                within1km=sum(p['within1km'] is True for p in points),
                **{reason: sum(p['reason'] == reason for p in points)
                   for reason in ('edge', 'missingCentre', 'missingMaximum')})


def summary(marks):
    """Report unfiltered results, valid pairs and complete groups of nine separately."""
    controls = [p for m in marks for p in m['controls']]
    pairs = [(m, p) for m in marks for p in m['controls'] if m['reason'] is None and p['reason'] is None]
    complete = [m for m in marks if m['reason'] is None and all(p['reason'] is None for p in m['controls'])]
    return dict(normal=sum(m['status'] == 'normal' for m in marks),
                alarm=sum(m['status'] == 'alarm' for m in marks),
                original=counts(marks), controls=counts(controls),
                paired=dict(total=len(pairs), originalWithin1km=sum(m['within1km'] for m, _ in pairs),
                            controlWithin1km=sum(p['within1km'] for _, p in pairs)),
                complete=dict(original=counts(complete),
                              controls=counts([p for m in complete for p in m['controls']])))


def compare(rows, numeric):
    spec = vr.method()
    paths = [vr.path(JOB, spec), SECOND]
    readings = [g.read(p) for p in paths]
    for i, doc in enumerate(readings):
        vr.validate(doc, rows, numeric, spec, verify_images=(i == 0))
    output = {}
    for row, record, *looks in zip(rows, numeric['records'], *(d['records'] for d in readings), strict=True):
        for side, data in record['views'].items():
            if data is None:
                continue
            code = record['sha256'][side][:8]
            maximum = data['shapes']['refineBest']
            mask = np.isfinite(visual_sheets.grid(record, side))
            if list(mask.shape) != row['shape'] or mask.sum() != data['valid']:
                raise ValueError('Different mask for '+code)
            marks = {}
            for name, look in zip(LABELS, looks, strict=True):
                view = look['views'][side]
                marks[name] = measure_mark(mask, maximum, row, view)
                if name == 'second' and 'followUp' in view:
                    path = g.SURVEY/JOB/(code+'.svg')
                    if g.digest(path.read_bytes()) != view['imageSHA256']:
                        raise ValueError('Different detail '+code)
                    marks[name]['detail'] = path.relative_to(g.ROOT).as_posix()
            points = [(m['x'], m['y']) for m in marks.values()]
            output[code] = dict(window=row['id'], look=side, best=maximum, marks=marks,
                                separationsKm={'first-second': round(math.dist(*points)*PIXEL_KM, 5)})
    totals = {name: summary([r['marks'][name] for r in output.values()]) for name in LABELS}
    totals['all'] = summary([m for r in output.values() for m in r['marks'].values()])
    return dict(job=JOB, plan=g.digest(PLAN.read_bytes()), source=numeric['payload_sha256'],
                readings={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in paths},
                addedAreaKm2=0, radiusKm=RADIUS_KM, pixelKm=PIXEL_KM, records=output, summary=totals,
                viewsWithoutMaximum=[k for k, v in output.items() if v['best'] is None],
                limits=['Both readings use the same pixels. Only the first sets grades. All statuses enter.',
                        'x,y are rounded mask pixels. Add dxKm,dyKm to the original position in km for '
                        'distance, positive right and down. Test the unrounded distance against 1 km.',
                        'valid refers to the mask. Exclude edge, missing centre, then missing maximum. '
                        'Mark separations are geometric even at gaps.',
                        'Raw controls are assessed individually even for a missing original. Paired counts '
                        'repeat the original once per measurable pair. Complete requires all nine positions.',
                        'Positions are dependent. Proximity does not confirm a shape.'])


def replay_second(rows, numeric):
    """Regenerate the second reading's measurements and detail checksums without publishing images."""
    doc = g.read(SECOND)
    notes = {v['sha256'][:8]: v['observation'] for r in doc['records'] for v in r['views'].values()}
    with TemporaryDirectory() as work:
        computed = vr.measure(rows, numeric, notes, Path(work))
        for rec, saved in zip(computed, doc['records'], strict=True):
            for side, view in rec['views'].items():
                if view['observation']['status'] == 'alarm':
                    with Image.open(Path(work)/(view['sha256'][:8]+'.png')) as im:
                        checksum = g.digest(visual_sheets.plate(im).encode())
                    view.update(imageSHA256=checksum, followUp=saved['views'][side]['followUp'])
        if computed != doc['records']:
            raise ValueError('Different supplementary reading')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Create new evidence, never replace it')
    parser.add_argument('--pixels', action='store_true', help='Also replay the second reading from pixels')
    args = parser.parse_args()
    rows = survey.batches(survey.products()[0])[JOB]
    spec = review.method()
    numeric = g.read(review.path_for(JOB, spec))
    review.validate(numeric, JOB, rows, spec)
    evidence = compare(rows, numeric)
    if args.pixels:
        replay_second(rows, numeric)
    if args.write:
        publish_local(evidence, TARGET)
    elif evidence != g.read(TARGET):
        raise SystemExit('Changed reading comparison')
    print(JOB, g.identity(evidence), evidence['summary'])
