"""Directional autocorrelation of disjoint sections of the FMAP radar images."""
import json,csv,math,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.signal import fftconvolve
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
out=Path('research')
out.mkdir(exist_ok=True)
sites=json.loads(Path('atlas/registered.json').read_text())
N=384
km=.075
azimuths=np.arange(0,180,3)
distances=np.arange(20,81,1)
a,d=np.meshgrid(np.deg2rad(azimuths),distances,indexing='ij')
row,col=-d*np.cos(a),d*np.sin(a)
offsets=np.stack([np.stack([f*row,f*col]) for f in (.5,1,1.5,2)],axis=1)
def correlations(raw,low=2,high=24):
    z=gaussian_filter(raw,low)-gaussian_filter(raw,high)
    z-=z.mean()
    full=fftconvolve(z,z[::-1,::-1],mode='full')
    E=fftconvolve(z*z,np.ones_like(z),mode='full')
    return full/np.sqrt(np.maximum(E*E[::-1,::-1],1e-10))
def measure(raw,low=2,high=24):
    c=map_coordinates(correlations(raw,low,high),offsets+N-1,order=1)
    score=np.minimum(c[1],c[3])-np.maximum(c[0],c[2])
    return score,c
def best(result):
    score,c=result
    return np.where((c[1]>0)&(c[3]>0)&(c[0]<0)&(c[2]<0),score,-1.)
def at(result,i,j):
    score,c=result
    return dict(angle=int(azimuths[i]),km=round(float(distances[j])*km,3),
        score=round(float(score[i,j]),4),r=[round(float(v),4) for v in c[:,i,j]],
        passes=bool(best(result)[i,j]>0))
def separation(x,y):
    return abs((x-y+90)%180-90)
def winner(res,other=None):
    S=best(res)
    if other is not None:S[separation(azimuths,other)<35,:]=-1
    if S.max()<=0:return None
    i,j=np.unravel_index(np.argmax(S),S.shape)
    return at(res,i,j)
def sample(record,res):
    return at(res,record['angle']//3,round(record['km']/km)-20)
def tile(t):
    image=Image.open(Path('atlas/tiles')/(t['stem']+'.png'))
    assert hashlib.sha256(image.tobytes()).hexdigest()==t['sha256']
    a=np.array(image.resize((4*N,2*N),Image.Resampling.BOX),dtype=float)
    a[np.array(image.resize((4*N,2*N),Image.Resampling.NEAREST))==0]=0
    return a
def center(t,y,x):
    return (t['north']-(y+.5)*(t['north']-t['south'])/2,(t['west']+(x+.5)*(t['east']-t['west'])/4)%360)
def window(a,i,j):
    if a is None:return None
    z=a[N*i:N*(i+1),N*j:N*(j+1)]
    if not z.all() or z.std()<1:return None
    return z
def cross_check():
    y,x=np.indices((N,N))
    q=128+55*np.cos(2*np.pi*(x*math.sin(math.radians(54))-y*math.cos(math.radians(54)))/44)
    assert at(measure(q),18,24)['score']>1.8
    assert np.abs(correlations(q)[N-1,N-1]-1)<.00001
    assert window(np.zeros_like(q),0,0) is None
    print('CHECK known cosine, zero lag and void rejection')
cross_check()
rows=[]
fields={}
for s in sites:
    t=s['tile']
    a1=tile(t)
    a2=None
    if 'comparison' in s:
        assert s['comparison']['window']==t['window']
        a2=tile(s['comparison'])
    for y in range(2):
        for x in range(4):
            k=s['id']+'-'+('AB'[y])+str(x+1)
            lat,lon=center(t,y,x)
            base=window(a1,y,x)
            opposite=window(a2,y,x)
            item=dict(id=k,region=s['name'],lat=round(lat,5),lon_e=round(lon,5),other_available=opposite is not None)
            rows.append(item)
            if base is None:continue
            fields[k]=(base,opposite)
            res=measure(base)
            primary=winner(res)
            if not primary: continue
            item['primary']=primary
            item['secondary']=winner(res,primary['angle'])
            item['axis_warning']=bool(min(separation(primary['angle'],0),separation(primary['angle'],90))<=6)
            item['boundary']=primary['km'] in (1.5,6)
            alt=measure(base,3,18)
            item['filter_fixed']=sample(primary,alt)
            item['filter_best']=winner(alt)
            if opposite is not None:
                other=measure(opposite)
                item['opposite_fixed']=sample(primary,other)
                item['opposite_best']=winner(other)
                if item['secondary']:item['secondary_opposite']=sample(item['secondary'],other)
def key(v):
    return v.get('primary',{}).get('score',-1)
rows.sort(key=key,reverse=True)
pool={k:measure(z) for k,(z,_) in fields.items()}
for item in rows:
    if 'primary' not in item:continue
    scores=[sample(item['primary'],res)['score'] for k,res in pool.items() if k!=item['id']]
    item['controls']=dict(n=len(scores),median=round(float(np.median(scores)),4),
                          maximum=max(scores),at_least=sum(z>=key(item) for z in scores))
ranked=[v for v in rows if 'primary' in v]
usable=[v for v in ranked if not v['axis_warning'] and not v['boundary'] and v['filter_fixed']['passes']]
pairs=[v for v in usable if v.get('opposite_fixed',{}).get('passes')]
pairs.sort(key=lambda v:min(key(v),v['opposite_fixed']['score']),reverse=True)
print('RESULT',len(rows),len(fields),len(ranked),len(usable),sum(v['other_available'] for v in rows),len(pairs))
for v in ranked[:5]+pairs[:2]:print('RESULT',v)
(out/'results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
with (out/'results.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['id','region','lat','lon_e','normal_deg','lag_km','score','axis_warning','boundary','filter_fixed','opposite_fixed','opposite_passes'])
    for v in rows:
        p=v.get('primary',{})
        w.writerow([v['id'],v['region'],v['lat'],v['lon_e'],p.get('angle'),p.get('km'),p.get('score'),v.get('axis_warning'),v.get('boundary'),v.get('filter_fixed',{}).get('score'),v.get('opposite_fixed',{}).get('score'),v.get('opposite_fixed',{}).get('passes')])

def plot(v,path):
    base,other=fields[v['id']]
    p=v['primary'];a=np.deg2rad(p['angle'])
    plt.rcParams.update({'text.color':'#e7ebee','axes.labelcolor':'#ccd3d9','xtick.color':'#b0b9c3','ytick.color':'#b0b9c3','font.size':10})
    fig=plt.figure(figsize=(14,6.6),facecolor='#0b1017')
    fig.text(.044,.917,v['region']+'   /   '+v['id'],fontsize=22,weight=550)
    fig.text(.044,.855,('%.4f° %s    %.4f° E     ·     28,8 × 28,8 km     ·     Magellan FMAP     /     NASA · USGS' % (abs(v['lat']),'N' if v['lat']>=0 else 'S',v['lon_e'])).replace('.',','),color='#9aadb9',fontsize=12)
    ax=fig.add_axes([.045,.16,.29,.60]);ax2=fig.add_axes([.355,.16,.29,.60]);ax3=fig.add_axes([.706,.206,.255,.535])
    for panel,img,title in [(ax,base,'Radar · erster Blick'),(ax2,other if other is not None else correlations(base)[N-161:N+160,N-161:N+160],'Radar · Gegenblick' if other is not None else 'Autokorrelation · ±12 km')]:
        panel.imshow(img,cmap='gray' if panel==ax or other is not None else 'magma',vmin=np.percentile(img,1),vmax=np.percentile(img,99))
        panel.set_title(title,loc='left',pad=10)
        panel.axis('off')
    ax.plot([15,15+5/km],[N-19,N-19],color='white',linewidth=3)
    ax.text(15,N-28,'5 km',backgroundcolor='#0b1017')
    if other is None:
        for u in (-2,-1,1,2):
            ax2.scatter([160+u*p['km']/km*np.sin(a)],[160-u*p['km']/km*np.cos(a)],s=85,facecolors='none',edgecolors='#a7f9ff')
    ax3.set_facecolor('#101925')
    ds=np.linspace(0,12,321)
    for img,col,label in [(base,'#ffb96e','Erster Blick'),(other,'#72d5e0','Gegenblick')]:
        if img is None: continue
        ac=correlations(img)
        cs=map_coordinates(ac,[N-1-ds/km*np.cos(a),N-1+ds/km*np.sin(a)],order=1)
        ax3.plot(ds,cs,color=col,label=label,lw=2)
    for f in [1,2]:ax3.axvline(p['km']*f,color='#dee3e9',alpha=.6,ls='--')
    ax3.set_xlim(0,12);ax3.set_ylim(-.72,1.06);ax3.axhline(0,color='#89949e',lw=.8)
    ax3.set_xlabel('Verschiebung in km');ax3.grid(alpha=.12);ax3.set_title('Autokorrelation  /  '+str(p['angle'])+'° ab Nord',loc='left',pad=12)
    ax3.legend(frameon=False,loc='upper right')
    for sp in ax3.spines.values():sp.set_visible(False)
    fig.text(.045,.054,'Prüfabstand  '+str(p['km']).replace('.',',')+' km     ·     Gestrichelt sind der einfache und doppelte Abstand.     ·     Bildmuster, keine Höhenmessung.',fontsize=12,color='#e5c4a6')
    fig.savefig(out/path,dpi=116,facecolor=fig.get_facecolor(),pil_kwargs={'quality':90})
    plt.close(fig)
plot((pairs or usable or ranked)[0],'focus.jpg')
plot(ranked[0],'strongest.jpg')
plot(next(x for x in ranked if x['region']=='Alpha Regio'),'alpha.jpg')
