from pathlib import Path
import json
import numpy as np
from PIL import Image
from correlate import read,coeff,passed
import ranges

def load(path):
    return json.loads(Path(path).read_text())

sites=load('atlas/registered.json')
rows=load('research/results.json')
for case in load('research/holdout.json'):
    tag=case['target']
    s=next(z for z in sites if z['id']==tag[:8])
    a=read(s['tile'])
    x,y=(int(tag[-1])-1)*384,'AB'.index(tag[-2])*384
    for z in case['fixed']:
        actual=coeff(a[y:y+384,x:x+384],z['angle'],z['km'])
        assert np.allclose(actual,z['r'],atol=0.00006)
    img=Image.open('research/'+tag+'-external.png')
    for p in case['panels']:
        i=p['column']-1
        w=img.width//4
        tile=img.crop((i*w,0,(i+1)*w,384))
        if p['missing']:continue
        tile=np.array(tile.resize((384,384),Image.Resampling.BOX),float)
        flags=[passed(coeff(tile,d['angle'],d['km'])) for d in case['fixed']]
        assert flags==p['ok'] and all(flags)==p['both']
print('VALID local and external fixed shifts')
