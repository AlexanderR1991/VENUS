"""Audit the strongest refinement, one paired maximum and all positive form scores in B166-280 at fixed locations."""
import argparse
from pathlib import Path
import cv2 as cv
from tools import pyramid_refine as refine, survey_grid as g, survey_review as review
from tools import visual_sheets as vs
from tools.pyramid_layers import verify
from tools.survey_worker import publish_local


JOB = 'B166-280'
TARGET = Path(__file__).with_suffix('.json')
OUTPUT = g.ROOT/'site'/'media'/'radar'


def evaluate(write=False, folder=None):
    cv.setNumThreads(1)
    numeric = g.read(review.path_for(JOB, review.method()))
    base = g.read(g.receipt(JOB, g.version()))
    g.validate(base, g.version())
    fine = g.read(g.SURVEY/f'{JOB}-refine.json')
    if fine['source'] != numeric['payload_sha256']:
        raise ValueError('Different refinement source')
    strongest = fine['strongest']
    pairs = [(v['shapes']['bestPair']['score'], r['id'], side)
             for r in numeric['records'] for side,v in r['views'].items()
             if v and v['shapes']['bestPair'] is not None]
    top = max(pairs, default=None, key=lambda a:a[0])
    results = {}
    for rec, source in zip(numeric['records'],base['records'],strict=True):
        if rec['id'] != source['tile']['id']:
            raise ValueError('Different source')
        for side,view in rec['views'].items():
            if not view:
                continue
            s = view['shapes']
            tasks = {}
            if top and (rec['id'], side) == top[1:]:
                tasks['joint'] = source['standard'][side]['counts']['paired']['best']
                if tasks['joint']['score'] != top[0]:
                    raise ValueError('Changed pair')
            for k in ('standard','refine'):
                for i, pose in enumerate(s['reports'][k]):
                    tasks[k+str(i)] = pose
            best = s['refineBest']
            if best and best['score'] >= refine.LIMIT and best not in tasks.values():
                tasks['unstable'] = best
            if (strongest and (rec['id'],side)==(strongest['window'],strongest['look'])
                    and best not in tasks.values()):
                tasks['strongest'] = best
            if not tasks:
                continue
            other = 'Left' if side == 'Right' else 'Right'
            grid = vs.grid(rec, side)
            a = refine.prepare(grid)
            b = refine.prepare(vs.grid(rec,other)) if rec["views"][other] else None
            local = refine.scan(grid)[2]['best']
            for name, pose in tasks.items():
                key = rec['id']+'-'+side+'-'+name
                x,y,d,t = [pose[k] for k in ('x','y','side_px','deg')]
                u,v = [max(0,min(w-300,round(p)-150)) for p,w in zip((x,y),rec['shape'][::-1])]
                at_best = local and all(local[k]==pose[k] for k in ('x','y','side_px','deg'))
                tile = vs.pair(rec,side,round(x),round(y))
                path = OUTPUT/(key+'.svg')
                svg = vs.plate(tile).encode()
                if write and not path.exists():
                    path.write_bytes(svg)
                if path.read_bytes() != svg:
                    raise ValueError('Changed crop')
                if folder:
                    tile.save(folder/(key+'.png'))
                results[key] = dict(window=rec['id'],look=side,case=name,pose=pose,origin=[u,v],
                    image=path.relative_to(g.ROOT/'site').as_posix(),sha256=g.digest(svg),
                    local=local if at_best else None,
                    roundedPrimary=verify(*a,x,y,d,t),roundedOpposite=verify(*b,x,y,d,t) if b else None)
    return dict(job=JOB, source=numeric['payload_sha256'], addedAreaKm2=0, records=results,
                limits='Post hoc audit. Fixed scores at archived rounded poses. The original pair '
                       'uses full precision. Local pass counts refer to the unrounded search.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--pairs',type=Path)
    opt = parser.parse_args()
    result = evaluate(opt.write,opt.pairs)
    if opt.write and not TARGET.exists():
        publish_local(result,TARGET)
    if result != g.read(TARGET):
        raise ValueError('Changed pose audit')
    print(JOB,g.identity(result))
