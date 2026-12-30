"""Lessons 081 and 092 on two fixed readings. Test all marks and eight exact metric offsets."""
import argparse
import math
import runpy
from statistics import median
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from tools import survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.survey_worker import publish_local


JOB = 'B161-232'
TARGET = g.SURVEY/f'{JOB}-readings.json'
PLAN = g.SURVEY/f'{JOB}-plan.md'
SECOND = g.SURVEY/f'{JOB}-second.json'
prior = runpy.run_path(str(g.SURVEY/'B151-320-readings.py'))
LABELS, PIXEL_KM, RADIUS_KM = (prior[k] for k in ('LABELS','PIXEL_KM','RADIUS_KM'))
measure_mark, summary = prior['measure_mark'], prior['summary']


def support(mask, points):
    """65 pixel windows centred on integer image pixels. Both readings use one mask."""
    (x,y),(u,v) = points
    geometric = max(0,65-abs(x-u))*max(0,65-abs(y-v))
    h,w = mask.shape
    x0, x1 = max(0,max(x,u)-32), min(w,min(x,u)+33)
    y0, y1 = max(0,max(y,v)-32), min(h,min(y,v)+33)
    extent = max(0,x1-x0)*max(0,y1-y0)
    valid = int(mask[y0:y1,x0:x1].sum()) if extent else 0
    return dict(geometricPx=geometric, insidePx=extent, validPx=valid,
                validKm2=round(valid*PIXEL_KM**2,6))


def compare_readers(records):
    """Use unrounded centre distances. Missing maxima do not invalidate sight marks."""
    groups = {name: [] for name in ('normal', 'alarm', 'different')}
    for code, record in records.items():
        a, b = [record['marks'][k] for k in LABELS]
        group = a['status'] if a['status'] == b['status'] else 'different'
        distance = math.hypot(a['x']-b['x'], a['y']-b['y'])*PIXEL_KM
        groups[group].append((code, distance if a['valid'] and b['valid'] else None))
    result = {}
    for group, rows in groups.items():
        distances = [d for _, d in rows if d is not None]
        areas = [records[c]['overlap65'] for c, _ in rows]
        result[group] = dict(validOverlapCount=sum(a['validPx']>0 for a in areas),
                             validAreasPx=[a['validPx'] for a in areas],
                             geometricAreasPx=[a['geometricPx'] for a in areas],
                             codes=[code for code, _ in rows], valid=len(distances),
                             missing=[code for code, d in rows if d is None],
                             medianKm=round(median(distances), 5) if distances else None,
                             within1km=sum(d <= 1 for d in distances))
    return result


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
                                overlap65=support(mask,points),
                                separationsKm={'first-second': round(math.dist(*points)*PIXEL_KM, 5)})
    totals = {name: summary([r['marks'][name] for r in output.values()]) for name in LABELS}
    totals['all'] = summary([m for r in output.values() for m in r['marks'].values()])
    return dict(job=JOB, plan=g.digest(PLAN.read_bytes()), source=numeric['payload_sha256'],
                readings={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in paths},
                addedAreaKm2=0, radiusKm=RADIUS_KM, pixelKm=PIXEL_KM, records=output, summary=totals,
                byStatus=compare_readers(output),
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
    print(JOB, g.identity(evidence), evidence['byStatus'], evidence['summary']['all']['original'])
