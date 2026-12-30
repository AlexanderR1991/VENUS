"""Replay local maxima and retain fixed-location comparisons for B052-016."""
import argparse
from pathlib import Path
import runpy

import cv2 as cv
from tools import pyramid_refine, survey_grid as g, survey_review as review, visual_sheets
from tools.pyramid_layers import verify
from tools.survey_worker import publish_local

JOB = 'B052-016'
TARGET = Path(__file__).with_suffix('.json')
CHECK = runpy.run_path(str(g.SURVEY/'B180-048-refine.py'))['check']


def audit(write=False, pairs=None):
    cv.setNumThreads(1)
    source = g.read(review.path_for(JOB, review.method()))
    base = g.read(g.receipt(JOB, g.version()))
    g.validate(base, g.version())
    records = {r['id']: r for r in source['records']}
    rows = [CHECK(r, side) for r in records.values() for side in g.LOOKS if r['views'][side]]
    top = max((r for r in rows if r['registered']), key=lambda r:r['selected'][4], default=None)
    cases = {}
    for r in rows:
        key, side = r['window'], r['look']
        record = records[key]
        shapes = record['views'][side]['shapes']
        tasks = {kind+str(i):p for kind in ('standard', 'refine')
                 for i,p in enumerate(shapes['reports'][kind])}
        best = shapes['refineBest']
        if best and (r is top or best['score'] >= pyramid_refine.LIMIT) and best not in tasks.values():
            tasks['peak' if r is top else 'unstable'] = best
        if not tasks:
            continue
        other = 'Right' if side == 'Left' else 'Left'
        primary = pyramid_refine.prepare(visual_sheets.grid(record,side))
        opposite = pyramid_refine.prepare(visual_sheets.grid(record,other)) if record['views'][other] else None
        for kind, pose in tasks.items():
            name = f'{key}-{side}-{kind}'
            x,y,d,a = [pose[k] for k in ('x','y','side_px','deg')]
            tile = visual_sheets.pair(record, side, round(x), round(y))
            origin = [max(0,min(w-300,round(p)-150)) for p,w in zip((x,y),record['shape'][::-1])]
            image = g.ROOT/'site/media/radar'/(name+'.svg')
            raw = visual_sheets.plate(tile).encode()
            if write and not image.exists():
                with image.open('xb') as f:
                    f.write(raw)
            if raw != image.read_bytes():
                raise ValueError('Different image')
            if pairs:
                tile.save(pairs/(name+'.png'))
            cases[name] = dict(origin=origin, pose=pose, sha256=g.digest(raw),
                image=image.relative_to(g.ROOT/'site').as_posix(),
                primary=verify(*primary,x,y,d,a),
                opposite=verify(*opposite,x,y,d,a) if opposite else None)
    return dict(job=JOB, source=source['payload_sha256'], base=base['payload_sha256'],
                plan=g.digest((g.SURVEY/(JOB+'-plan.md')).read_bytes()), addedAreaKm2=0,
                records=rows, strongest=[top['window'],top['look']] if top else None, cases=cases,
                limits=['One fixed reverse per registered local maximum at unrounded pose.',
                        'Cases show 300 x 300 pixels per side. Scores in cases use archived rounded poses.',
                        'Missing or invalid target values are not negative results.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--pairs',type=Path)
    opt = parser.parse_args()
    result = audit(opt.write,opt.pairs)
    if opt.write and not TARGET.exists():
        publish_local(result,TARGET)
    if result != g.read(TARGET):
        raise ValueError('Changed measurement')
    print(JOB,g.identity(result))
