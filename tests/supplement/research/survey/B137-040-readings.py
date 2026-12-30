"""Lessons 096, 098 and 101 on two fixed readings. Test all marks and eight exact metric offsets."""
import argparse
import math
import runpy
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from tools import survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.survey_worker import publish_local


JOB = 'B137-040'
TARGET = g.SURVEY/f'{JOB}-readings.json'
PLAN = g.SURVEY/f'{JOB}-plan.md'
SECOND = g.SURVEY/f'{JOB}-second.json'
prior = runpy.run_path(str(g.SURVEY/'B151-320-readings.py'))
LABELS, PIXEL_KM, RADIUS_KM = (prior[k] for k in ('LABELS','PIXEL_KM','RADIUS_KM'))
measure_mark, summary = prior['measure_mark'], prior['summary']


highland = runpy.run_path(str(g.SURVEY/'B161-232-readings.py'))
support, compare_readers = highland['support'], highland['compare_readers']


def distances(mark, poses):
    """Order follows archived poses. Never pick a new point to reduce the distance."""
    if not poses:
        return None
    x, y = mark['x'], mark['y']

    def km(p):
        return math.hypot(x-p[0], y-p[1])*PIXEL_KM

    values = [km(p['pose']) for p in poses['ties']]
    def minimum(point):
        if not point['valid']:
            return None
        # The sample mask uses the rounded location. Distance uses exact metric shifts.
        dx, dy = point['dxKm'], point['dyKm']
        return min(math.hypot((x-p['pose'][0])*PIXEL_KM+dx, (y-p['pose'][1])*PIXEL_KM+dy)
                   for p in poses['ties'])

    return dict(selectedKm=round(km(poses['selected']), 5) if mark['valid'] else None,
                minimumKm=minimum(mark),
                controlMinimaKm=[minimum(p) for p in mark['controls']],
                exactKm=[round(v,5) for v in values] if mark['valid'] else None,
                within1km=[v <= RADIUS_KM for v in values] if mark['valid'] else None)


def compare(rows, numeric):
    refinement = g.read(g.SURVEY/f'{JOB}-refine.json')
    if refinement['source'] != numeric['payload_sha256'] or refinement['job'] != JOB:
        raise ValueError('Different refinement source')
    poses = {(r['window'],r['look']):r for r in refinement['records']}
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
            locations = poses[row['id'],side]
            if locations['registered'] != maximum:
                raise ValueError('Changed selection')
            for mark in marks.values():
                mark['unroundedPoses'] = distances(mark, locations if maximum else None)
            points = [(m['x'], m['y']) for m in marks.values()]
            output[code] = dict(window=row['id'], look=side, best=maximum, marks=marks,
                                overlap65=support(mask,points),
                                separationsKm={'first-second': round(math.dist(*points)*PIXEL_KM, 5)})
    totals = {name: summary([r['marks'][name] for r in output.values()]) for name in LABELS}
    totals['all'] = summary([m for r in output.values() for m in r['marks'].values()])
    return dict(job=JOB, refinement=g.identity(refinement), plan=g.digest(PLAN.read_bytes()), source=numeric['payload_sha256'],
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
