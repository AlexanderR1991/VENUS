"""Post-selection follow-up of the retained V166-287 standard hit. No new area."""
from pathlib import Path
import argparse

import cv2 as cv
import numpy as np
from PIL import Image

from tools import pyramid_refine as ref, survey_grid as g, survey_review as review
from tools import survey_stereo as stereo, visual_sheets as vs, predict, lattice_predict
from tools.pyramid_layers import verify
from tools.survey_worker import publish_local

JOB = 'B166-280'
KEY = 'V166-287'
TARGET = Path(__file__).with_suffix('.json')
MEDIA = g.ROOT / 'site/media/radar'


def display(a,b,x,y,width):
    result = Image.new('L',(600,300))
    for i,arr in enumerate((a,b)):
        u,v = int(x+.5)-width//2, int(y+.5)-width//2
        crop = arr[v:v+width,u:u+width]
        result.paste(vs.overview(crop,1).resize((300,300),Image.Resampling.NEAREST),(300*i,0))
    return result


def check(write, folder):
    cv.setNumThreads(1)
    source = g.read(g.receipt(JOB,g.version()))
    g.validate(source,g.version())
    records = g.read(review.path_for(JOB,review.method()))
    fixed = g.read(g.SURVEY/f'{JOB}-stereo.json')
    forecast = g.read(predict.path(JOB,predict.method()))
    if fixed['review'] != records['payload_sha256'] or forecast['source'] != fixed['review']:
        raise ValueError('Different source')
    tiles = [r['tile'] for r in source['records']]
    a = stereo.stereolook(JOB,stereo.stereo_extent(tiles),False)
    if g.digest(a.tobytes())!=fixed['sha256']:
        raise ValueError('Different stereo mosaic')
    grids = {}
    for raw, view, meta in zip(stereo.stereo_tiles(a,tiles), forecast['views'],records['records'],strict=True):
        if view['id']!=meta['id'] or view['look']!='Left':
            raise ValueError('Different registration')
        z = stereo.square_pixels(raw,meta['shape'][1])
        paired = lattice_predict.recheck(z,view['lattice'])
        if paired['dark']:
            grids[view['id']] = paired['dark']
        if view['id'] == KEY:
            left,right = vs.grid(meta,'Left'),z
        if folder:
            for i, ex in enumerate(view['lattice']['dark']['examples']):
                x,y = np.add(ex['start'],ex['step']) + ex['row']
                cut = Image.new('L',(600,300))
                for j,img in enumerate([vs.grid(meta,'Left'), z]):
                    region = img[y-30:y+30,x-30:x+30]
                    if np.isfinite(region).any():
                        cut.paste(vs.overview(region,1).resize((300,300), Image.Resampling.NEAREST),(j*300,0))
                cut.save(folder/f"grid-{view['id']}-{i}.png")
    stored, = [r for r in fixed['records'] if r['id']==KEY]
    best = stored['pose']
    pose = stereo.recover_pose(left,best)
    primary,control = ref.prepare(left),ref.prepare(right)
    poses = list(ref.nearby(*(pose[k] for k in ('x','y','side_px','deg')),primary[1]))
    scores = ref.measure(primary[0],poses)[:,0]
    trials = [dict(pose=list(p),score=float(v),stereo=verify(*control,*p))
              for p,v in zip(poses,scores,strict=True)]
    if round(trials[0]['score'],5)!=best['score']:
        raise ValueError('Wrong registered hit')
    passing = [r for r in trials if r['score']>=ref.LIMIT]
    images = {}
    for name,w in [('context',240),('detail',60)]:
        tile = display(left,right,best['x'],best['y'],w)
        path = MEDIA/f'{KEY}-{name}.svg'
        svg = vs.plate(tile).encode()
        if write and not path.exists():
            path.write_bytes(svg)
        if path.read_bytes()!=svg:
            raise ValueError('Changed radar crop')
        if folder:
            tile.save(folder/(name+'.png'))
        images[name] = dict(width=w,source=path.relative_to(g.ROOT).as_posix(),sha256=g.digest(svg))
    return dict(job=JOB,window=KEY,addedAreaKm2=0,stereo=g.identity(fixed),forecast=forecast['digest'],
                pose=pose,images=images,passed=len(passing),centres=len({tuple(t['pose'][:2]) for t in passing}),
                trials=trials,darkStereo=grids,
                limits='Post hoc. The standard hit was excluded as a new refinement seed. '
                       'The extra local trials never change its original result. Stereo may share sources. '
                       'All displayed dark examples are sampled at the fixed positions. Null means missing coverage.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--pairs',type=Path)
    opt = parser.parse_args()
    result = check(opt.write,opt.pairs)
    if opt.write and not TARGET.exists():
        publish_local(result,TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Different supplementary checks')
    print(JOB,g.identity(result))
