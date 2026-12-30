"""Create one self-contained offline atlas."""
from pathlib import Path
import base64, json, hashlib, io
from PIL import Image

root=Path('atlas')
sites=json.loads((root/'registered.json').read_text())
def uri(file, packed=False):
    """Encode measurement grids losslessly. Compress only the display previews with loss."""
    if file.name=='surface-valid.png':
        mime='png'
        blob=file.read_bytes()
    else:
        mime='webp'
        out=io.BytesIO()
        with Image.open(file) as im:
            if file.suffix=='.png':
                im.save(out,format='WEBP',lossless=True,method=4)
                with Image.open(io.BytesIO(out.getvalue())) as check:
                    assert check.convert('RGB').tobytes()==im.convert('RGB').tobytes(), file
            elif file.name=='surface.jpg':
                im.save(out,format='WEBP',quality=35)
            else:
                im.thumbnail((600,600),Image.Resampling.LANCZOS)
                im.save(out,format='WEBP',quality=65)
        blob=out.getvalue()
    if packed:
        # RFC 1924 Base85 for the large rasters. Avoid markup inside <script>.
        encoded=base64.b85encode(blob,pad=True).translate(bytes.maketrans(b'<>&',b'.,:'))
        return [mime,len(blob),encoded.decode('ascii')]
    return 'data:image/'+mime+';base64,'+base64.b64encode(blob).decode('ascii')

def radar(file, meta):
    with Image.open(file) as im:
        assert im.mode=='L' and list(im.size)==meta['window'][2:], file
        assert hashlib.sha256(im.tobytes()).hexdigest()==meta['sha256'], file
    return uri(file,packed=True)

stable={r['id']:r for r in json.loads(Path('research/stability.json').read_text())}
results=json.loads(Path('research/results.json').read_text())
assets={f:uri(root/f,packed=True) for f in ['surface.jpg','surface-valid.png','gtdr.png']}
for s in sites:
    t=s['tile']
    s['pixels']=radar(root/'tiles'/(t['stem']+'.png'),t)
    if 'comparison' in s:
        other=s['comparison']
        s['other']=radar(root/'tiles'/(other['stem']+'.png'),other)
    s['fields']=[v for v in results if v['region']==s['name']]
    s['image']=uri(root/'scenes'/(s['id']+'.jpg'))
    for field in s['fields']:
        field['stability']=stable.get(field['id'])

# These windows are independent of the original seven regions and 56 field tests.
media=Path('site/media/radar')
for s in json.loads(Path('research/compass/windows.json').read_text()):
    t={k:s.pop(k) for k in ('north','south','west','east','window','sha256','look','valid')}
    assert t['west']<(s['lon']+180)%360-180<t['east'] and t['south']<s['lat']<t['north'], s['id']
    s['tile']=t
    s['pixels']=radar(media/(s['id']+'.png'),t)
    preview=media/(s['id']+'.jpg')
    assert hashlib.sha256(preview.read_bytes()).hexdigest()==s['preview_sha256'], preview
    s['image']=uri(preview)
    s['fields']=[]
    sites.append(s)
ratings=json.loads((media/'ratings.json').read_text())
assert [r['key'] for r in ratings['scale']]==['orange','violet','blue','green','white','gray']
beta=Path('research/beta')
context=next(s for s in sites if s['id']=='PIA00205')
names={'north':'BETA-N','east':'BETA-E','far':'BETA-SE'}
for t in json.loads((beta/'windows.json').read_text()):
    key=t.pop('id')
    r=next(r for r in ratings['sites'] if r['id']==names[key])
    assert r['context']==context['id'] and r['source']==context['source']
    lat,lon=t.pop('lat'),t.pop('lon')
    assert abs(lat-(t['north']+t['south'])/2)<1e-6 and abs(lon-360-(t['west']+t['east'])/2)<1e-6
    sites.append(dict(id=r['id'],name=r['name_de'],lat=lat,lon=lon,gtdr_m=r['gtdr_m'],
                      tile=t,pixels=radar(beta/(key+'.png'),t),fields=[],context=r['context'],
                      source=context['source'],url=context['url'],kind='Magellan · Nachbarfenster',
                      anchor='Fenstermitte',note='Die JPL-Übersicht zeigt die Region des Ausgangsbilds. Das Messfenster ist ein anderer Ausschnitt aus dem USGS-Mosaik.'))
assert len({s['id'] for s in sites})==len(sites)
lines=json.loads((media/'lines.json').read_text())
lines.update(json.loads((media/'beta-lines.json').read_text()))
traces=json.loads((media/'beta-trace.json').read_text())
measurements=json.loads((beta/'results.json').read_text())['windows']
for key,code in dict(names,seed='PIA00205').items():
    raw=measurements[key]
    assert all(traces[code][k]==raw[k] for k in ('projection','observed'))
    assert all(raw['fixed'][k]==v for k,v in traces[code]['fixed'].items())
by_id={s['id']:s for s in sites}
assert set(lines)==set(by_id)
assert len(by_id)==len(ratings['sites'])
assert set(by_id)=={r['id'] for r in ratings['sites']}
for pos,r in enumerate(ratings['sites']):
    s=by_id[r['id']]
    assert (s['lat'],s['lon'],s['source'])==(r['lat'],r['lon'],r['source'])
    s['lines']=lines[s['id']]
    if s['id'] in traces:
        s['trace']=traces[s['id']]
    for segment in s['lines']:
        assert all(0<=segment[k]<=1 for k in ('x1','y1','x2','y2','score'))
        assert 0<=segment['deg']<180 and segment['km']>0
    s['rank']=pos
    s['grade']=next(i for i,g in enumerate(ratings['scale']) if g['key']==r['grade'])
    s['why']=r['why_de']
assert [by_id[r['id']]['grade'] for r in ratings['sites']]==sorted(s['grade'] for s in sites)
page=Path('viewer/template.html').read_text()
page=page.replace('/*MAXWELL_CSS*/',Path('site/maxwell.css').read_text())
page=page.replace('/*MAXWELL_JS*/',Path('site/maxwell.js').read_text())
page=page.replace('/*ENGINE*/',Path('viewer/globe.js').read_text())
page=page.replace('/*PAYLOAD*/',json.dumps(dict(assets=assets,sites=sites,scale=ratings['scale']),ensure_ascii=False).replace('</','<\\/'))
out=Path('VENUS-01.html')
out.write_text(page)
Path("site/VENUS-01.html").write_bytes(out.read_bytes())
print('VALID packed',out.stat().st_size)
