"""Secondary, post-blind forecasts. Never update areas, priorities or the work queue."""
import argparse
import json

import cv2 as cv
import numpy as np

from tools import lattice_predict as lattice, terrain_predict as terrain
from tools import survey, survey_review as review, visual_review as visual
from tools.survey_grid import ROOT, LOOKS, digest, identity, read
from tools.visual_sheets import grid

RUNS = review.DIR/'runs/predict'
PILOT = 'atlas-seven'
POLARITIES = ('bright', 'dark')


def method():
    modules = ('predict', 'lattice_predict', 'terrain_predict', 'point_matrix',
               'visual_sheets', 'pyramids', 'edge_trial')
    return dict(schema='venus-predict-v1', inputs={
        key: digest((ROOT/f'tools/{key}.py').read_bytes().replace(b'\r\n', b'\n'))
        for key in modules}, dependencies=digest((ROOT/'requirements-scan.txt').read_bytes() +
                                                (ROOT/'requirements.txt').read_bytes()))


def path(name, spec):
    return RUNS/f'{name}-{identity(spec)[:16]}.json'


def summary(views):
    stats = {}
    for key in POLARITIES:
        cases = [v['lattice'][key] for v in views]
        n = {k: sum(c[k] for c in cases) for k in ('predictions', 'eight', 'complete')}
        n['controls'] = [sum(c['controls'][i] for c in cases) for i in (0, 1)]
        other = [b for v in views for b in v['opposite'][key]]
        n.update(examples=len(other), missing=sum(b is None for b in other),
                 sameEight=sum(b is not None and b['same'] >= 8 for b in other),
                 invertedEight=sum(b is not None and b['inverted'] >= 8 for b in other))
        stats[key] = n
    return dict(views=len(views), **stats)


def controls(views):
    """Same look only. No shared source pixels inside a comparison panel."""
    for target in views:
        boxes = [target['window']]
        panel = []
        for v in views:
            if v['look'] != target['look'] or any(survey.overlaps(v['window'], b) for b in boxes):
                continue
            boxes.append(v['window'])
            panel.append(v)
        match = terrain.compare(target['terrain'], [r['terrain'] for r in panel])
        target['comparison'] = dict(match, panel=[r['id'] for r in panel])


def report(batch, pilot=False):
    """Caller checks original measurements and either a frozen reading or its seal."""
    spec = method()
    if batch['payload_sha256'] != identity(batch['records']):
        raise ValueError('Changed measurement source')
    registered = {s['id'] for s in read(ROOT/'atlas/registered.json')} if pilot else None
    views = []
    cv.setNumThreads(1)
    for row in batch['records']:
        if pilot and row['id'] not in registered:
            continue
        grids = {k: grid(row, k) for k in LOOKS if row['views'][k] is not None}
        for index, look in enumerate(LOOKS):
            if look not in grids or (pilot and look != 'Left'):
                continue
            z = grids[look]
            if list(z.shape) != row['shape'] or int(np.isfinite(z).sum()) != row['views'][look]['valid']:
                raise ValueError('Different extent or coverage')
            l = lattice.scan(z)
            opposite = LOOKS[1-index]
            b = lattice.recheck(grids.get(opposite), l)
            views.append(dict(id=row['id'], window=row['window'], look=look,
                              sha256=row['sha256'][look], otherSha256=row['sha256'][opposite],
                              lattice=l, opposite=b, terrain=terrain.scan(z)))
    if pilot and (batch['job'] != 'legacy' or {v['id'] for v in views} != registered):
        raise ValueError('Incomplete registered panel')
    controls(views)
    if method() != spec:
        raise ValueError('Method changed during scan')
    return dict(method=spec, job=PILOT if pilot else batch['job'], source=batch['payload_sha256'],
                addedAreaKm2=0, summary=summary(views), views=views, digest=identity(views))


def run(job, pilot=False, download=False, save=False, check=False):
    from tools.survey_worker import publish_local
    groups = survey.batches(survey.products()[0])
    rows = groups[job]
    numeric = review.method()
    batch = read(review.path_for(job, numeric))
    review.validate(batch, job, rows, numeric)
    # Direct CLI runs are limited to already sealed views, including the historic pilot.
    spec = visual.method()
    visual.validate(read(visual.path(job, spec)), rows, batch, spec)
    if not pilot:
        review.restore(rows, download)
    result = report(batch, pilot)
    target = path(result['job'], result['method'])
    if save:
        preview = visual.CACHE/identity(spec)[:16]/job/'prediction.json'
        if not pilot and preview.exists() and read(preview) != result:
            raise ValueError('Preview changed. Repeat focus and inspect the new prediction first.')
        publish_local(result, target)
    if check or save:
        if read(target) != result:
            raise ValueError('Prediction replay changed')
        print(target.relative_to(ROOT), json.dumps(result['summary']))
    else:
        print(json.dumps(result, indent=2, allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--pilot', action='store_true', help='Seven tracked Left windows, offline')
    source.add_argument('--id', help='A sealed FMAP batch')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--save', action='store_true', help='Write a new immutable measurement')
    mode.add_argument('--check', action='store_true', help='Recompute and compare with the saved run')
    parser.add_argument('--download', action='store_true', help='Restore absent source rasters')
    args = parser.parse_args()
    if args.id:
        survey.windows(args.id)
    run(args.id or 'legacy', args.pilot, args.download, args.save, args.check)


if __name__ == '__main__':
    main()
