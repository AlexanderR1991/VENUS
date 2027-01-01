"""Reproduce the predeclared 65-pixel overlap check on two sealed readings."""
import json
from math import dist

from tools import survey, survey_review as review, visual_review as vr
from tools.survey_grid import ROOT, SURVEY, read, digest

JOB = 'B036-056'


def compare():
    rows = survey.batches(survey.products()[0])[JOB]
    numeric = read(review.path_for(JOB, review.method()))
    review.validate(numeric, JOB, rows, review.method())
    spec = vr.method()
    paths = [vr.path(JOB, spec), SURVEY/(JOB+'-second.json')]
    readings = [read(p) for p in paths]
    for i, doc in enumerate(readings):
        vr.validate(doc, rows, numeric, spec, verify_images=(i == 0))

    results = []
    for row, first, second in zip(rows, *(d['records'] for d in readings), strict=True):
        for side, view in first['views'].items():
            other = second['views'][side]
            code = view['sha256'][:8]
            if 'followUp' in other:
                assert digest((SURVEY/JOB/(code+'.svg')).read_bytes()) == other['imageSHA256']
            a, b = [v['observation'] for v in (view, other)]
            (x,y), (u,v) = [vr.coordinates(row, n)[:2] for n in (a,b)]
            w,h = row['shape'][1], row['shape'][0]
            # Geometric support, including any gaps. Never infer measurement validity from it.
            dx = max(0, min(w,x+33,u+33)-max(0,x-32,u-32))
            dy = max(0, min(h,y+33,v+33)-max(0,y-32,v-32))
            results.append(dict(window=row['id'], look=side, code=code, marks=[[x,y],[u,v]],
                                distanceM=round(75*dist((x,y),(u,v)),2), sharedPixels=dx*dy,
                                statuses=[a['status'],b['status']]))
    both = [r for r in results if r['statuses'] == ['alarm','alarm']]
    return dict(job=JOB, sources={p.relative_to(ROOT).as_posix():digest(p.read_bytes()) for p in paths},
                addedAreaKm2=0, views=len(results), bothAlerts=len(both),
                overlappingAlerts=sum(r['sharedPixels']>0 for r in both), records=results)


if __name__ == '__main__':
    print(json.dumps(compare(), indent=2))
