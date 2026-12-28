"""Create one self-contained offline atlas."""
from pathlib import Path
import base64, json, hashlib, io
from PIL import Image

root=Path('atlas')
sites=json.loads((root/'registered.json').read_text())
def uri(file):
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
    return 'data:image/'+mime+';base64,'+base64.b64encode(blob).decode('ascii')

def radar(file, meta):
    with Image.open(file) as im:
        assert im.mode=='L' and list(im.size)==meta['window'][2:], file
        assert hashlib.sha256(im.tobytes()).hexdigest()==meta['sha256'], file
    return uri(file)

stable={r['id']:r for r in json.loads(Path('research/stability.json').read_text())}
results=json.loads(Path('research/results.json').read_text())
assets={f:uri(root/f) for f in ['surface.jpg','surface-valid.png','gtdr.png']}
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
assert len({s['id'] for s in sites})==len(sites)

ratings=json.loads((media/'ratings.json').read_text())
assert [r['key'] for r in ratings['scale']]==['orange','violet','blue','white','gray']
lines=json.loads((media/'lines.json').read_text())
by_id={s['id']:s for s in sites}
assert set(lines)==set(by_id)
assert len(by_id)==len(ratings['sites'])
assert set(by_id)=={r['id'] for r in ratings['sites']}
for pos,r in enumerate(ratings['sites']):
    s=by_id[r['id']]
    assert (s['lat'],s['lon'],s['source'])==(r['lat'],r['lon'],r['source'])
    s['lines']=lines[s['id']]
    for segment in s['lines']:
        assert all(0<=segment[k]<=1 for k in ('x1','y1','x2','y2','score'))
        assert 0<=segment['deg']<180 and segment['km']>0
    s['rank']=pos
    s['grade']=next(i for i,g in enumerate(ratings['scale']) if g['key']==r['grade'])
    s['why']=r['why_de']
page=Path('viewer/template.html').read_text()
page=page.replace('/*ENGINE*/',Path('viewer/globe.js').read_text())
page=page.replace('/*PAYLOAD*/',json.dumps(dict(assets=assets,sites=sites,scale=ratings['scale']),ensure_ascii=False).replace('</','<\\/'))
out=Path('VENUS-01.html')
out.write_text(page)
print('VALID packed',out.stat().st_size)
