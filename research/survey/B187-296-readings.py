"""Cross-check three dated observations against one FMAP grid. No new scores."""
import argparse
from copy import deepcopy
import math
from pathlib import Path
import tempfile

from PIL import Image

from tools import second_look, survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B187-296'
TARGET = g.SURVEY/f'{JOB}-readings.json'
PLAN = g.SURVEY/f'{JOB}-relief-plan.md'


def details(numeric):
    # Keep both independently observed, complete digests. Never loosen the main replay.
    spec = second_look.method()
    archive = g.read(second_look.path(JOB,spec))
    second_look.validate(archive,numeric,spec)
    observed = deepcopy(archive['records'])
    row, = (r for r in observed if r['id']=='V187-297')
    item, = (r for r in row['views']['Right']['items'] if r['kind']=='unusual')
    if (item['x'],item['y'],item['distance']) != (192,0,3.70854):
        raise ValueError('Different archived texture')
    item['distance'] = 3.70855
    digest = g.identity(observed)
    if digest != '303bee032d1d1c42f20feb91e4b5b1b43d5ad39eb5ec7fc5b026016501c4968b':
        raise ValueError('Different local detail evidence')
    return dict(archive=archive['digest'], local=digest, window=row['id'], look='Right',
                kind=item['kind'], x=item['x'], y=item['y'], values=[3.70854,3.70855])


def compare(rows, numeric):
    spec = vr.method()
    paths = [vr.path(JOB, spec), g.SURVEY/f'{JOB}-second.json', g.SURVEY/f'{JOB}-third.json']
    readings = [g.read(p) for p in paths]
    for i, doc in enumerate(readings):
        vr.validate(doc, rows, numeric, spec, verify_images=(i == 0))
    labels = ('first', 'second', 'third')
    output = {}
    for row, record, *looks in zip(rows, numeric['records'], *(d['records'] for d in readings), strict=True):
        for side, data in record['views'].items():
            if not data:
                continue
            code = record['sha256'][side][:8]
            maximum = data['shapes']['refineBest']
            views = [r['views'][side] for r in looks]
            pts = [vr.coordinates(row, v['observation'])[:2] for v in views]
            marks = {}
            for name, point, view in zip(labels,pts,views,strict=True):
                valid = view['check']['centreValid']
                distance = math.dist(point,(maximum['x'],maximum['y']))*.075 if maximum and valid else None
                marks[name] = dict(x=point[0], y=point[1], valid=valid, status=view['observation']['status'],
                                   distanceKm=round(distance,5) if distance is not None else None,
                                   within1km=distance <= 1 if distance is not None else None)
                if name == 'second' and 'followUp' in view:
                    path = g.SURVEY/JOB/(code+'.svg')
                    if g.digest(path.read_bytes()) != view['imageSHA256']:
                        raise ValueError('Different detail '+code)
                    marks[name]['detail'] = path.relative_to(g.ROOT).as_posix()
            pairs = {labels[i]+'-'+labels[j]: round(.075*math.dist(pts[i],pts[j]),5)
                     for i,j in ((0,1),(0,2),(1,2))}
            output[code] = dict(window=row['id'], look=side, best=maximum, marks=marks, separationsKm=pairs)
    return dict(job=JOB, plan=g.digest(PLAN.read_bytes()), source=numeric['payload_sha256'],
                readings={p.relative_to(g.ROOT).as_posix():g.digest(p.read_bytes()) for p in paths},
                addedAreaKm2=0, radiusKm=1, detailComparison=details(numeric), records=output,
                limits='Three readings share pixels. Separations include gap coordinates. '
                       'Invalid marks have no comparison to a shape. Only the first reading sets grades.')


def stereo(rows,numeric):
    """Fixed 65 px checks only, on the second reading's originally frozen coordinates."""
    from tools import survey_stereo, visual_features
    from tools.pyramids import square_pixels
    proof = g.read(g.SURVEY/f'{JOB}-left-stereo.json')
    tiles = g.windows(JOB)
    if proof['review'] != numeric['payload_sha256'] or proof['window'] != survey_stereo.stereo_extent(tiles):
        raise ValueError('Different stereo source')
    raw = survey_stereo.stereolook(JOB,proof['window'],False)
    if g.digest(raw.tobytes()) != proof['sha256']:
        raise ValueError('Different stereo pixels')
    second = g.read(g.SURVEY/f'{JOB}-second.json')
    out = {}
    for row,r,s,tile,strip in zip(rows,numeric['records'],second['records'],proof['records'],
                                   survey_stereo.stereo_tiles(raw,tiles),strict=True):
        if tile['id'] != r['id'] or g.digest(strip.tobytes()) != tile['sha256']:
            raise ValueError('Mismatched stereo tile')
        alt = square_pixels(strip,row['shape'][1])
        for look,v in s['views'].items():
            if 'followUp' not in v or not v['check']['centreValid']:
                continue
            x,y = vr.coordinates(row,v['observation'])[:2]
            result = visual_features.comparisons(visual_sheets.grid(r,look),alt,x,y)
            if result['controls'] != v['check']['controls']:
                raise ValueError('Different local controls')
            out[v['sha256'][:8]] = result
    return dict(job=JOB,addedAreaKm2=0,stereo=proof['sha256'],second=second['digest'],fixed=out)


def replay(doc, rows, numeric):
    notes = {v['sha256'][:8]: v['observation'] for r in doc['records'] for v in r['views'].values()}
    with tempfile.TemporaryDirectory() as work:
        computed = vr.measure(rows, numeric, notes, Path(work))
        for rec, saved in zip(computed,doc['records'],strict=True):
            for side, v in rec['views'].items():
                if v['observation']['status'] == 'alarm':
                    with Image.open(Path(work)/(v['sha256'][:8]+'.png')) as im:
                        checksum = g.digest(visual_sheets.plate(im).encode())
                    v.update(imageSHA256=checksum, followUp=saved['views'][side]['followUp'])
        if computed != doc['records']:
            raise ValueError('Different supplementary reading. Check the CPU settings in B187-296-relief.md.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--pixels',action='store_true')
    args = parser.parse_args()
    rows = survey.batches(survey.products()[0])[JOB]
    numeric = g.read(review.path_for(JOB, review.method()))
    review.validate(numeric,JOB,rows,review.method())
    evidence = compare(rows,numeric)
    if args.pixels:
        result = stereo(rows,numeric)
        proof = g.SURVEY/f'{JOB}-second-stereo.json'
        if args.write:
            publish_local(result,proof)
        elif result != g.read(proof):
            raise ValueError('Different supplemental stereo values')
        for label in ('second','third'):
            replay(g.read(g.SURVEY/f'{JOB}-{label}.json'), rows,numeric)
        from tools.second_scan import measure
        diagnostic = evidence['detailComparison']
        result = g.identity([measure(row) for row in numeric['records']])
        if result not in (diagnostic['archive'], diagnostic['local']):
            raise ValueError('New detail discrepancy '+result)
        print('Second look',result,'matches archive' if result==diagnostic['archive']
              else 'differs from archive at V187-297 Right (192,0) only: 3.70855 vs 3.70854')
    if args.write:
        publish_local(evidence,TARGET)
    elif evidence != g.read(TARGET):
        raise SystemExit('Changed reading comparison')
    print(JOB,g.identity(evidence))
