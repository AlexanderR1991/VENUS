"""Show both complete dark grids using the same display and controls as B166-280."""
import argparse
import runpy
from pathlib import Path
from PIL import Image
from tools import predict as p, survey_grid as g, lattice_predict as lattice
from tools.survey_worker import publish_local
from tools.visual_sheets import overview

JOB = 'B052-016'
TARGET = p.survey.ATLAS / f'{JOB}-grids.json'
example = runpy.run_path(str(g.SURVEY/'B166-280-grids.py'))['example']


def replay(folder=None):
    receipt = p.read(p.path(JOB,p.method()))
    data = p.read(p.review.path_for(JOB,p.review.method()))
    if receipt['digest'] != g.identity(receipt['views']) or receipt['source'] != g.identity(data['records']):
        raise ValueError('Different source')
    fields = {}
    for view, meta in zip(receipt['views'],data['records'],strict=True):
        if view['id'] != meta['id'] or view['look'] != 'Left':
            raise ValueError('Check registration')
        items = [i for i in view['lattice']['dark']['examples'] if i['matches'] == 9]
        if len(items) != view['lattice']['dark']['complete']:
            raise ValueError('Unrepresented exact group')
        if items:
            z = p.grid(meta, 'Left').astype('f8')
            masks = lattice._masks(255.-z)
            fields[view['id']] = [example(z,masks,item) for item in items]
            if folder:
                for i,rec in enumerate(fields[view['id']]):
                    x,y = rec['origin']
                    overview(z[y:y+32,x:x+32],1).resize((320,320),Image.Resampling.NEAREST).save(
                        folder/f"{view['id']}-grid{i}.png")
    return dict(source=receipt['digest'], fields=fields,
                key='Left look. All dark 9/9 examples. Rounded DN for display. '
                    'Trials: predicted, negative, positive. 0 absent, 1 nearby, 2 exact.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--pairs',type=Path)
    args = parser.parse_args()
    result = replay(args.pairs)
    if args.write and not TARGET.exists():
        publish_local(result,TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Different display samples')
    print(JOB,g.identity(result))
