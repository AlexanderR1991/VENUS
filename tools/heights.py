"""Create one self-contained offline atlas and the Blender height input."""
from pathlib import Path
import base64, json, hashlib
import numpy as np
from PIL import Image

root=Path('atlas')
sites=json.loads((root/'registered.json').read_text())
cache=Path('cache')
cache.mkdir(exist_ok=True)
src=Image.open(root/'gtdr.png').resize((720,360),Image.Resampling.NEAREST)
pix=np.array(src).astype('int32')
z=pix[:,:,0]*256+pix[:,:,1]-4000
np.where(pix[:,:,2]!=0,z,np.nan).astype('<f4').tofile(cache/'heights.f32')

print("VALID elevation",np.nanmin(np.where(pix[:,:,2]!=0,z,np.nan)),np.nanmax(np.where(pix[:,:,2]!=0,z,np.nan)))
