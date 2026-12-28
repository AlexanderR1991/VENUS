"""Create one self-contained offline atlas ."""
from pathlib import Path
import base64, json, hashlib
import numpy as np
from PIL import Image

root=Path('atlas')
sites=json.loads((root/'registered.json').read_text())
def uri(file):
    mime='jpeg' if file.suffix=='.jpg' else 'png'
    return 'data:image/'+mime+';base64,'+base64.b64encode(file.read_bytes()).decode('ascii')

stable={r['id']:r for r in json.loads(Path('research/stability.json').read_text())}
assets={f:uri(root/f) for f in ['surface.jpg','surface-valid.png','gtdr.png']}
for s in sites:
    t=s['tile']
    tile=root/'tiles'/(t['stem']+'.png')
    with Image.open(tile) as im:
        assert list(im.size)==t['window'][2:]
        assert hashlib.sha256(im.tobytes()).hexdigest()==t['sha256']
    s['pixels']=uri(tile)
    if 'comparison' in s:
        backup=root/'tiles'/(s['comparison']['stem']+'.png')
        with Image.open(backup) as im:
            assert hashlib.sha256(im.tobytes()).hexdigest()==s['comparison']['sha256']
        s['other']=uri(backup)
    s['fields']=[v for v in json.loads(Path('research/results.json').read_text()) if v['region']==s['name']]
    s['image']=uri(root/'scenes'/(s['id']+'.jpg'))
    for field in s['fields']:
        field['stability']=stable.get(field['id'])
page=Path('viewer/template.html').read_text()
page=page.replace('/*ENGINE*/',Path('viewer/globe.js').read_text())
page=page.replace('/*PAYLOAD*/',json.dumps(dict(assets=assets,sites=sites),ensure_ascii=False).replace('</','<\\/'))
out=Path('VENUS-01.html')
out.write_text(page)
print('VALID packed',out.stat().st_size)
