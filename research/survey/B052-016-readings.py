"""Two blind readings. Treat agreement about an image separately from pixel overlap."""
import argparse
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from tools import survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B052-016'
TARGET = Path(__file__).with_suffix('.json')
SECOND = g.SURVEY/f'{JOB}-second.json'


def measure(grid, x, y):
    h,w = grid.shape
    if min(x,y,w-1-x,h-1-y) < 32:
        return 'edge'
    field = grid[y-32:y+33,x-32:x+33]
    if not np.isfinite(field).all():
        return 'gap'
    return 'flat' if field.std() < .001 else 'valid'


def compare(z, pair):
    a,b = pair
    dx,dy = abs(b[0]-a[0]),abs(b[1]-a[1])
    area = max(0,65-dx)*max(0,65-dy)
    states = [measure(z,*p) for p in pair]
    return dict(pixels=pair, states=states, distanceKm=round(.075*math.hypot(dx,dy),6),
                shared=area if states == ['valid','valid'] else None)


def evaluate():
    numeric = g.read(review.path_for(JOB,review.method()))
    rows = survey.batches(survey.products()[0])[JOB]
    spec = vr.method()
    paths = [vr.path(JOB,spec),SECOND]
    docs = list(map(g.read,paths))
    for doc in docs:
        vr.validate(doc,rows,numeric,spec,verify_images=doc is docs[0])
    secondary = docs[1]
    notes = {v['sha256'][:8]:v['observation'] for r in secondary['records'] for v in r['views'].values()}
    with TemporaryDirectory() as work:
        computed = vr.measure(rows,numeric,notes,Path(work))
        for rec,saved in zip(computed,secondary['records'],strict=True):
            for side,v in rec['views'].items():
                if v['observation']['status'] != 'alarm':
                    continue
                code = v['sha256'][:8]
                with Image.open(Path(work)/(code+'.png')) as im:
                    raw = visual_sheets.plate(im).encode()
                if raw != (g.SURVEY/JOB/(code+'.svg')).read_bytes():
                    raise ValueError('Different second crop')
                v.update(imageSHA256=g.digest(raw),followUp=saved['views'][side]['followUp'])
        if computed != secondary['records']:
            raise ValueError('Different second reading')
    records = []
    for row,r,*views in zip(rows,numeric['records'],*(d['records'] for d in docs),strict=True):
        for side in views[0]['views']:
            marks = [v['views'][side]['observation'] for v in views]
            pair = [list(vr.coordinates(row,m)[:2]) for m in marks]
            records.append(dict(window=row['id'],look=side,code=r['sha256'][side][:8],
                                alarms=[m['status']=='alarm' for m in marks],
                                **compare(visual_sheets.grid(r,side),pair)))
    joint = [r for r in records if all(r['alarms'])]
    return dict(job=JOB,addedAreaKm2=0,source=numeric['payload_sha256'],
                plan=g.digest((g.SURVEY/f'{JOB}-plan.md').read_bytes()),
                readings={p.relative_to(g.ROOT).as_posix():g.digest(p.read_bytes()) for p in paths},
                summary=dict(views=len(records),alerts=[sum(r['alarms'][i] for r in records) for i in range(2)],
                             both=len(joint),bothValid=sum(r['shared'] is not None for r in joint),
                             bothOverlap=sum((r['shared'] or 0)>0 for r in joint)),
                records=records, limits='Same image. Missing support stays null. No independent confirmation.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    result = evaluate()
    if parser.parse_args().write and not TARGET.exists():
        publish_local(result,TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Different readings')
    print(JOB,result['summary'])
