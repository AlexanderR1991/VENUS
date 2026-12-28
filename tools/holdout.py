"""Spatial holdout, preselected sites and shifts, no fitting on new areas."""
from pathlib import Path
import numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
import json, hashlib, io, tifffile, math
from ranges import subset
from correlate import check,passed
root=Path('research')
sites=json.loads(Path('atlas/registered.json').read_text())
meta=json.loads(Path('atlas/sources.json').read_text())['Left']
data=json.loads((root/'results.json').read_text())
url=meta['url']
etag=meta['etag']
header,_=subset(url,0,8388608,etag)
with tifffile.TiffFile(io.BytesIO(header)) as tif:
    strips=tif.pages[0].dataoffsets
    assert tif.pages[0].rowsperstrip==1 and len(strips)==230948
D=6051000*math.pi/180
records=[]
for target,north in [('PIA00149-A3',True),('PIA00147-B3',False)]:
    s=next(row for row in sites if row['id']==target[:8])
    ref=next(r for r in data if r['id']==target)
    left,top,w,h=s['tile']['window']
    # One row of four disjoint windows, 4.8 km clear of the original footprint.
    y0=top-384-64 if north else top+h+64
    latitude=(meta['transform'][5]-(y0+192)*75)/D
    width=4*round(384/math.cos(math.radians(latitude)))
    x0=left+w//2-width//2
    assert x0>0 and x0+width<506928 and (y0+384<top or y0>=top+h)
    def line(j):
        return subset(url,strips[j]+x0,width,etag)[0]
    with ThreadPoolExecutor(5) as pool:
        raw=b''.join(pool.map(line,range(y0,y0+384)))
    img=Image.frombytes('L',(width,384),raw)
    img.save(root/(target+'-external.png'))
    panels=[]
    for i in range(4):
        part=img.crop((i*(width//4),0,(i+1)*(width//4),384))
        sample=np.array(part.resize((384,384),Image.Resampling.BOX),float)
        info=dict(column=i+1,lat=latitude,lon_e=((meta['transform'][2]+75*(x0+(i+.5)*width/4))/D)%360,
                  missing=int(np.count_nonzero(np.array(part)==0)))
        if info['missing']==0:
            checks=[check(sample,ref[q]) for q in ('primary','secondary')]
            info['checks']=checks
            info['ok']=[passed(r['full']) for r in checks]
            info['both']=all(info['ok'])
            info['both_alt']=all(r['alternate_passed'] for r in checks)
        print('CHECK holdout',target,info['column'],info['missing'],info.get('ok'),info.get('both_alt'))
        panels.append(info)
    records.append(dict(target=target,window=[x0,y0,width,384],sha256=hashlib.sha256(raw).hexdigest(),
                       fixed=[ref[p] for p in ('primary','secondary')],panels=panels))
(root/'holdout.json').write_text(json.dumps(records,indent=2)+'\n')
