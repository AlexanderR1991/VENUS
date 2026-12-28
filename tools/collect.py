"""Fetch public Magellan rasters, register to the 6051 km sphere and save offline layers."""
from pathlib import Path
import math, json, hashlib, concurrent.futures
import numpy as np
from PIL import Image
import requests, rasterio
from rasterio.enums import Resampling
from rasterio.windows import from_bounds, Window
from rasterio.transform import array_bounds

R = 6051000
D = math.pi * R / 180
cache, atlas = Path('cache'), Path('atlas')
cache.mkdir(exist_ok=True)
(atlas/'scenes').mkdir(exist_ok=True)
sites = json.loads((atlas/'locations.json').read_text())
# Reuse a registered left-look tile only after verifying its provenance.
old = {}
if (atlas/'registered.json').exists():
    old={s['id']:s for s in json.loads((atlas/'registered.json').read_text())}

sources = {}
def fetch(url, name):
    file = cache/name
    if not file.exists():
        part = file.with_suffix('.part')
        with requests.get(url, stream=True, timeout=(15,100)) as response:
            response.raise_for_status()
            with part.open('wb') as out:
                for chunk in response.iter_content(2**19):
                    out.write(chunk)
        part.rename(file)
    sources[name] = dict(url=url, bytes=file.stat().st_size,
                         sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    print('FILE',name,sources[name],flush=True)
    return file

def scene(s):
    f = fetch(s['url'],s['id']+'.jpg')
    with Image.open(f) as im:
        sources[f.name]['size'] = im.size
        im.thumbnail((1400,1400),Image.Resampling.LANCZOS)
        im.convert('RGB').save(atlas/'scenes'/f.name,quality=89,optimize=True)
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    list(pool.map(scene,sites))

def mask(name,good):
    Image.fromarray(good).save(atlas/(name+'.png'),optimize=True)

def global_grid(ds,w,how):
    assert ds.crs.to_dict().get('lon_0',0) == 0 and abs(ds.crs.to_dict().get("R",R)-R)<1
    assert ds.transform.a>0 and ds.transform.e<0
    assert np.allclose(ds.bounds,[-180*D,-90*D,180*D,90*D],atol=ds.res[0])
    win=from_bounds(-180*D,-90*D,180*D,90*D,ds.transform)
    return ds.read(1,window=win,boundless=True,out_shape=(w//2,w),resampling=how)

radar='Venus_Magellan_C3-MDIR_Global_Mosaic_2025m.tif'
dem='Venus_Magellan_Topography_Global_4641m_v02.tif'
for f in [radar,dem]:
    with rasterio.open(fetch('https://planetarymaps.usgs.gov/mosaic/'+f,f)) as ds:
        sources[f].update(size=[ds.width,ds.height],bounds=list(ds.bounds),pixel=ds.res[0],
                          crs=ds.crs.to_wkt(),nodata=ds.nodata)
        assert ds.count==1
        if f==radar:
            assert ds.shape==(9388,18775) and ds.nodata==0
            for w,name,q in [(8192,'radar',91),(4096,'surface',88)]:
                # The nearest mask prevents small voids from being painted as valid data.
                g = global_grid(ds,w,Resampling.average)
                good=(global_grid(ds,w,Resampling.nearest)!=0)&(g!=0)
                assert .75<good.mean()<1
                mapped=(np.clip((g.astype('f')-124)*1.85+136,22,255)).astype('uint8')
                mapped[~good]=0
                Image.fromarray(mapped).save(atlas/(name+'.jpg'),quality=q,optimize=True)
                mask(name+'-valid',good)
                print('RESULT',name,good.mean())
        else:
            assert ds.shape==(4096,8192) and ds.nodata==-32768
            z=ds.read(1)
            assert z[z!=-32768].min()==-2951 and z.max()==11687
            for item in sites:
                row,col=ds.index(((item['lon']+180)%360-180)*D,item['lat']*D)
                h=int(z[row,col])
                item['gtdr_m']=h if h!=-32768 else None
                print('RESULT',item['name'],item['gtdr_m'])
            for w in [720,2048]:
                a=ds.read(1,out_shape=(w//2,w),resampling=Resampling.average)
                ok=(a!=-32768)&(ds.read(1,out_shape=a.shape,resampling=Resampling.nearest)!=-32768)
                if w==720:
                    np.where(ok,a,np.nan).astype('<f4').tofile(cache/'heights.f32')
                else:
                    # Lossless 16-bit heights as two bytes, zero reserved for no sample.
                    u=np.where(ok,a.astype('i')+4000,0).astype('uint16')
                    Image.fromarray(np.stack((u>>8,u&255,ok*255),axis=-1).astype('uint8')).save(atlas/'gtdr.png')

# FMAP has one 506928-byte strip per row. Read only the requested columns.
# Standard byte ranges prevent an accidental 117 GB download.
import io, threading, tifffile
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
local=threading.local()
def subset(url,a,n,etag=None):
    if not hasattr(local,'session'):
        local.session=requests.Session()
        local.session.mount('https://', HTTPAdapter(max_retries=Retry(
            total=4,backoff_factor=.6,status_forcelist=(429,500,502,503,504))))
    headers={'Range':f'bytes={a}-{a+n-1}'}
    if etag: headers['If-Match']=etag
    with local.session.get(url, headers=headers,stream=True,timeout=(15,35)) as res:
        assert res.status_code==206 and res.headers['Content-Range'].startswith(f'bytes {a}-{a+n-1}/')
        data=res.content
        assert len(data)==n
        return data,res.headers['ETag']

(atlas/'tiles').mkdir(exist_ok=True)
def tiles(look, targets):
    url='https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/Venus_Magellan_'+look+'Look_mosaic_global_75m.tif'
    head,etag=subset(url,0,8*1024**2)
    with tifffile.TiffFile(io.BytesIO(head)) as t:
        page=t.pages[0]
        assert page.shape==(230948,506928) and page.rowsperstrip==1
        assert page.compression==1 and page.dtype==np.dtype('uint8')
        offsets=page.dataoffsets
        assert len(offsets)==230948 and min(page.databytecounts)==506928
        print('CHECK','strips',offsets[:3],offsets[-1],flush=True)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='40'):
        with rasterio.open('/vsicurl/'+url) as ds, concurrent.futures.ThreadPoolExecutor(6) as pool:
            assert ds.res==(75,75) and ds.nodata==0 and ds.transform.e<0
            sources[look]=dict(url=url,etag=etag,crs=ds.crs.to_wkt(),transform=list(ds.transform))
            for s in targets:
                lat=s['lat']
                lon=(s['lon']+180)%360-180
                y,x=ds.index(lon*D,lat*D)
                height=768
                width=2*round(768/math.cos(math.radians(lat)))
                left=x-width//2
                top=y-height//2
                assert left>=0 and left+width<=ds.width and top>=0 and top+height<=ds.height
                win=Window(left,top,width,height)
                west,south,east,north=np.array(ds.window_bounds(win))/D
                assert west<lon<east and south<lat<north
                if s['id'] in old:
                    tile=old[s['id']].get('tile' if look=='Left' else 'comparison')
                    if tile and (atlas/'sources.json').exists() and json.loads((atlas/'sources.json').read_text())[look]['etag']==etag and tile['look']==look and tile['window']==[left,top,width,height]:
                        path=atlas/'tiles'/(tile['stem']+'.png')
                        if path.exists() and hashlib.sha256(Image.open(path).tobytes()).hexdigest()==tile['sha256']:
                            print('CHECK saved',path)
                            s['tile']=tile
                            continue
                def line(j):
                    return subset(url,offsets[j]+left,width,etag)[0]
                check=ds.read(1,window=Window(left,y,width,1))
                if not check.any() and not any(line(top)) and not any(line(top+height-1)):
                    print('WARN',look,s['id'],'no center or edge coverage',flush=True)
                    continue
                raw=b''.join(pool.map(line,range(top,top+height)))
                arr=np.frombuffer(raw,dtype='uint8').reshape((height,width))
                assert np.array_equal(check[0],arr[height//2])
                if not arr.any(): continue
                stem=s['id']+'-'+look
                # Store raw DN losslessly, including the zero mask.
                Image.fromarray(arr).save(atlas/'tiles'/(stem+'.png'))
                s['tile']=dict(stem=stem,look=look,west=west,south=south,east=east,north=north,
                          window=[left,top,width,height],valid=int(np.count_nonzero(arr)),
                          sha256=hashlib.sha256(raw).hexdigest())
                print('RESULT',stem,s['tile'],flush=True)
tiles('Left',sites)
missing=[s for s in sites if 'tile' not in s]
if missing:
    tiles('Right',missing)
assert all('tile' in s for s in sites)
# Save opposite views independently. Never splice them into the search windows.
reverse=[dict(s) for s in sites if s['tile']['look']=='Left']
for s in reverse:
    s.pop('tile')
tiles('Right',reverse)
for s in reverse:
    if 'tile' in s:
        next(t for t in sites if t['id']==s['id'])['comparison']=s['tile']
(atlas/'registered.json').write_text(json.dumps(sites,ensure_ascii=False,indent=2)+'\n')
(atlas/'sources.json').write_text(json.dumps(sources,sort_keys=True,indent=2)+'\n')
