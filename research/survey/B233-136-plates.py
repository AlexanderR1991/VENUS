"""Additional stereo and second-reader controls at fixed marks, after visual seal."""
import argparse
import runpy
import tempfile
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

from tools import crater_context, survey, survey_grid as g, survey_review as review
from tools import survey_stereo, visual_review as vr, visual_sheets
from tools.edge_trial import load_strip
from tools.pyramid_survey import CACHE
from tools.pyramids import square_pixels
from tools.survey_worker import publish_local

JOB = 'B233-136'
prior = runpy.run_path(str(g.SURVEY/'B078-240-offsets.py'))
registration = prior['registration']
refine = runpy.run_path(str(g.SURVEY/'B079-000-refine.py'))['run']


def stereo(job, download):
    cv.setNumThreads(1)
    spec = g.version()
    base = g.read(g.receipt(job, spec))
    g.validate(base, spec)
    rows = survey.batches(survey.products()[0])[job]
    method = review.method()
    follow = g.read(review.path_for(job, method))
    review.validate(follow, job, rows, method)
    if any(row['shape'][0] != 768 for row in rows):
        raise ValueError('Expected full height')
    tiles = [r['tile'] for r in base['records']]
    extent = survey_stereo.stereo_extent(tiles)
    a = survey_stereo.stereolook(job, extent, download)
    records = []
    for row, source, measured, stereo in zip(rows, base['records'], follow['records'],
                                             survey_stereo.stereo_tiles(a, tiles), strict=True):
        t = source['tile']
        key = t['id']
        if row['id'] != key or row['window'] != t['window'] or row['shape'] != source['standard']['shape']:
            raise ValueError('Mismatched registered geometry')
        raw = load_strip(CACHE/(key+'-Left.png'), dict(window=t['window'], sha256=t['Left']))
        view = measured['views']['Left']
        best = source['standard']['Left']['counts']['pyramid']['best']
        records.append(survey_stereo.compare_tile(raw, stereo, row, best, view['directions']['hits']))
    return dict(job=job, method='fixed-left-stereo-v1', url=survey_stereo.URL, etag=survey_stereo.ETAG, window=extent,
                sha256=g.digest(a.tobytes()), survey=base['payload_sha256'],
                review=follow['payload_sha256'], addedAreaKm2=0, records=records)


def reread(rows, numeric):
    """Recompute all diagnostics using the supplemental observations without adding markers."""
    doc = g.read(g.SURVEY/f'{JOB}-second.json')
    vr.validate(doc, rows, numeric, vr.method(), verify_images=False)
    notes = {v['sha256'][:8]: v['observation'] for r in doc['records'] for v in r['views'].values()}
    with tempfile.TemporaryDirectory() as work:
        computed = vr.measure(rows, numeric, notes, Path(work))
        for rec, saved in zip(computed, doc['records'], strict=True):
            for side, v in rec['views'].items():
                if v['observation']['status'] == 'alarm':
                    with Image.open(Path(work)/(v['sha256'][:8]+'.png')) as im:
                        checksum = g.digest(visual_sheets.plate(im).encode())
                    v.update(imageSHA256=checksum, followUp=saved['views'][side]['followUp'])
        if computed != doc['records']:
            raise ValueError('Different second reading')
    return doc


def marks():
    rows = survey.batches(survey.products()[0])[JOB]
    numeric = g.read(review.path_for(JOB, review.method()))
    review.validate(numeric, JOB, rows, review.method())
    visual = g.read(vr.path(JOB, vr.method()))
    vr.validate(visual, rows, numeric, vr.method())
    second = reread(rows, numeric)
    proof = g.read(g.SURVEY/f'{JOB}-left-stereo.json')
    tiles = g.windows(JOB)
    if (proof['job'] != JOB or proof['review'] != numeric['payload_sha256']
            or proof['window'] != survey_stereo.stereo_extent(tiles)):
        raise ValueError('Different stereo source')
    raw = survey_stereo.stereolook(JOB, proof['window'], False)
    if g.digest(raw.tobytes()) != proof['sha256']:
        raise ValueError('Different stereo strip')
    catalogue = crater_context.catalogue()
    results, images, comparisons = {}, {}, {}
    strips = survey_stereo.stereo_tiles(raw, tiles)
    for row, record, sight, other, strip, tile in zip(rows, numeric['records'], visual['records'],
            second['records'], strips, proof['records'], strict=True):
        if tile['id'] != row['id'] or g.digest(strip.tobytes()) != tile['sha256']:
            raise ValueError('Different stereo window')
        alt = square_pixels(strip, row['shape'][1])
        if row['id'] == 'V233-137':
            # 300 px about the midpoint of the two dark centres. Same pixels in both looks.
            left, right = (visual_sheets.grid(record, look)[78:378,1194:1494] for look in g.LOOKS)
            picture = visual_sheets.plate(visual_sheets.overview(np.hstack((left, right)), 1))
            images[f'media/radar/{JOB}-dark.svg'] = picture.replace(
                'Sichtprüfung / Gegenblick', 'V233-137 · Linksblick / Rechtsblick')
        for look, view in sight['views'].items():
            code = view['sha256'][:8]
            x, y, lat, lon = vr.coordinates(row, view['observation'])
            point = other['views'][look]['observation']
            a, b = vr.coordinates(row, point)[:2]
            comparisons[code] = dict(window=row['id'], look=look, first=[x,y], second=[a,b],
                                     distanceKm=round(.075*np.hypot(a-x, b-y), 4),
                                     statuses=[view['observation']['status'], point['status']])
            if 'followUp' not in view:
                continue
            own = visual_sheets.grid(record, look)
            u, v = registration['region'](x, y, own.shape[1])
            evidence = registration['diagnostic'](own, alt, x, y)
            if evidence['fixed']['controls'] != view['check']['controls']:
                raise ValueError('Original controls differ')
            if evidence['valid']:
                name = f'media/radar/{JOB}-{code}.svg'
                crops = [z[v:v+300, u:u+300] for z in (own, alt)]
                plate = visual_sheets.plate(visual_sheets.overview(np.hstack(crops), 1))
                images[name] = plate.replace('Sichtprüfung / Gegenblick', look+' / Stereo')
                evidence['image'] = name
            results[code] = dict(window=row['id'], look=look, origin=[u, v], lat=lat, lon=lon,
                                craters=crater_context.nearby(lat, lon, catalogue, extent=16),
                                stereo65=prior['centre_coverage'](alt, x, y), **evidence)
    return dict(job=JOB, stereo=proof['sha256'], visual=visual['digest'], second=second['digest'],
                plan=g.digest((g.SURVEY/f'{JOB}-plan.md').read_bytes()),
                addedAreaKm2=0, readings=comparisons, records=results), images


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--download', action='store_true')
    args = parser.parse_args()
    write = args.write
    cv.setNumThreads(1)
    first = stereo(JOB, args.download)
    target = g.SURVEY/f'{JOB}-left-stereo.json'
    if write and not target.exists():
        publish_local(first, target)
    elif first != g.read(target):
        raise SystemExit('Different stereo evidence')
    data, images = marks()
    detail, images[f'media/radar/{JOB}-refine.svg'] = refine(JOB)
    for label, evidence in [('offsets', data), ('refine', detail)]:
        path = g.SURVEY/f'{JOB}-{label}.json'
        if write and not path.exists():
            publish_local(evidence, path)
        elif evidence != g.read(path):
            raise SystemExit('Different evidence for '+label)
        print(label, g.identity(evidence))
    for file, svg in images.items():
        path = g.ROOT/'site'/file
        if write and not path.exists():
            with path.open('x', encoding='utf-8', newline='\n') as stream:
                stream.write(svg)
        elif path.read_text(encoding='utf-8') != svg:
            raise SystemExit('Different preview '+file)
