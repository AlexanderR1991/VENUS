"""Follow-up checks, fixed primary shifts from the first exploratory search."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.signal import fftconvolve
root=Path('research')
rows=json.loads((root/'results.json').read_text())
ref=json.loads(Path('atlas/registered.json').read_text())
step=0.075

def read(t):
    fp=Path('atlas/tiles')/(t['stem']+'.png')
    return np.array(Image.open(fp).resize((1536,768),Image.Resampling.BOX),float)

def coeff(z,angle,dist,mode='standard'):
    sigma=(2,24) if mode=='standard' else (3,18)
    f=gaussian_filter(z,sigma[0])-gaussian_filter(z,sigma[1])
    f-=f.mean()
    c=fftconvolve(f,f[::-1,::-1],mode='full')
    e=fftconvolve(f*f,np.ones_like(f),mode='full')
    c/=np.sqrt(np.maximum(e*e[::-1,::-1],1e-10))
    a=np.deg2rad(angle)
    s=np.array([.5,1,1.5,2])*dist/step
    return map_coordinates(c,[z.shape[0]-1-s*np.cos(a),z.shape[1]-1+s*np.sin(a)],order=1)

def passed(c):
    return bool(c[0]<0 and c[1]>0 and c[2]<0 and c[3]>0)

def check(z,p):
    a,d=p['angle'],p['km']
    r=coeff(z,a,d)
    # 24 km fields inside the original one at 9 slightly different centers.
    crops=[coeff(z[y:y+320,x:x+320],a,d) for y in (0,32,64) for x in (0,32,64)]
    return dict(full=r.round(4).tolist(),subfields=sum(map(passed,crops)),
        subfield_r=np.round(crops,4).tolist(),alternate=coeff(z,a,d,'alt').round(4).tolist(),
        alternate_passed=passed(coeff(z,a,d,'alt')))

records=[]
for s in ref:
    left=read(s['tile'])
    other=read(s['comparison']) if s.get('comparison') else None
    for v in rows:
        if v['region']!=s['name'] or not v.get('primary'):continue
        region=v['id'][-2:]
        y='AB'.index(region[0])*384
        x=(int(region[1])-1)*384
        def part(data):return data[y:y+384,x:x+384]
        record={'id':v['id'],'left':check(part(left),v['primary'])}
        if v.get('secondary'):
            record['second_left']=check(part(left),v['secondary'])
        if v.get('other_available'):
            record['right']=check(part(other),v['primary'])
            if v.get('secondary'):
                record['second_right']=check(part(other),v['secondary'])
        records.append(record)
        if region=='A1' or 'right' in record:
            print('CHECK',v['id'],record['left']['subfields'],record.get('right',{}).get('subfields'))
(root/'stability.json').write_text(json.dumps(records,indent=2)+'\n')
# How often does a displaced contrast on an idealized single boundary suffice?
# This is a geometric control, not a reconstruction of Venus.
y,x=np.indices((384,384))
signals=[]
for a in range(0,180,3):
    for offset in [-64,0,64]:
        edge=100.+60.*((x-192)*np.sin(np.deg2rad(a))-(y-192)*np.cos(np.deg2rad(a))>offset)
        r=coeff(edge,57,5.7)
        if passed(r):signals.append([a,offset,*r.round(4)])
print('CHECK single edge control',len(signals))
(root/'edge-control.json').write_text(json.dumps(dict(trials=180,passes=signals),indent=2)+'\n')

# Descriptive comparison of two fixed shifts. Overlapping subfields are not replicates.
pair_list=[]
for rec in records:
    if 'second_left' not in rec:continue
    v=next(r for r in rows if r['id']==rec['id'])
    shifts=[v['primary'],v['secondary']]
    notes=[rec['left'],rec['second_left']]
    if any(p['km'] in (1.5,6.) or abs((p['angle']+45)%90-45)<=6 for p in shifts):continue
    if not all(q['alternate_passed'] for q in notes):continue
    joint=sum(passed(c) and passed(d) for c,d in zip(*[q['subfield_r'] for q in notes]))
    pair_list.append(dict(id=rec['id'],joint=joint,score=min(p['score'] for p in shifts)))
pair_list.sort(key=lambda t:(t['joint'],t['score']),reverse=True)
print('CHECK pairs',pair_list[:6])
(root/'pairs.json').write_text(json.dumps(pair_list,indent=2)+'\n')
from PIL import ImageDraw, ImageFont
def compare(name):
    v=next(r for r in rows if r['id']==name)
    rec=next(r for r in records if r['id']==name)
    left=read(next(s['tile'] for s in ref if s['name']==v['region']))
    y='AB'.index(name[-2])*384
    x=(int(name[-1])-1)*384
    raw=left[y:y+384,x:x+384]
    panel=Image.new('RGB',(1410,785),'#0c1016')
    draw=ImageDraw.Draw(panel)
    def label(x,y,msg,size=20,color='#d6e0e6'):
        font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',size)
        draw.text((x,y),msg,font=font,fill=color)
    label(45,28,v['region']+'   /   '+name,36,'white')
    label(47,93,('%.4f° %s    %.4f° E     ·     28,8 × 28,8 km     ·     Magellan FMAP    /    NASA · USGS' % (abs(v['lat']),'N' if v['lat']>=0 else 'S',v['lon_e'])).replace('.',','),22,'#acbac7')
    lo,hi=np.percentile(raw,[1,99])
    tile=Image.fromarray(np.clip((raw-lo)*255/(hi-lo),0,255).astype('uint8'))
    panel.paste(tile.resize((576,576)),(47,162))
    draw.line((70,708,170,708),fill='white',width=5)
    label(70,672,'5 km',19,'white')
    label(672,158,'Zwei Richtungen im selben Bild',29,'white')
    for j,key in enumerate(['primary','secondary']):
        p=v[key]
        a=np.deg2rad(p['angle'])
        yy=302+182*j
        color=['#fbc48e','#85dace'][j]
        center=np.array([748,yy])
        u=np.array([np.sin(a),-np.cos(a)])*68
        draw.ellipse([680,yy-68,816,yy+68],outline='#374552',width=2)
        draw.line([tuple(center-u),tuple(center+u)],fill=color,width=5)
        label(742,yy-97,'N',17)
        label(855,yy-50,(str(p['angle'])+'°   ·   '+str(p['km']).replace('.',',')+' km'),30,color)
        label(855,yy+2,'Vorzeichenfolge in '+str(rec[['left','second_left'][j]]['subfields'])+' von 9 Teilfenstern',21)
    label(672,611,'Die Linien zeigen die getestete Verschiebung.',21)
    label(672,649,'Sie markieren keine gemessenen Geländekanten.',21)
    label(672,701,'Die Teilfenster überlappen sich.',19,'#9babb7')
    panel.save(root/(name+'.jpg'),quality=92)
for name in {'PIA00147-B3','PIA00149-B1',pair_list[0]['id']}:compare(name)
