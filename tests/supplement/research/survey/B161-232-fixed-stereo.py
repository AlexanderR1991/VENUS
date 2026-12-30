"""Stereo coverage at the five archived form positions and the two B161-232 direction fields."""
import argparse
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image
from tools import survey_grid as g, survey_review as review, survey_stereo as stereo
from tools import visual_sheets as vs
from tools.pyramids import square_pixels
from tools.survey_worker import publish_local


JOB = 'B161-232'
TARGET = g.SURVEY/JOB/'fixed-stereo.json'


def audit(download=False, folder=None):
    cv.setNumThreads(1)
    source = g.read(g.SURVEY/(JOB+'-controls.json'))
    numeric = g.read(review.path_for(JOB,review.method()))
    base = g.read(g.receipt(JOB,g.version()))
    g.validate(base,g.version())
    tiles = [r['tile'] for r in base['records']]
    data = stereo.stereolook(JOB,stereo.stereo_extent(tiles),download)
    ref = g.read(g.SURVEY/(JOB+'-stereo-fields.json'))
    if g.digest(data.tobytes()) != ref['sha256'] or source['source'] != numeric['payload_sha256']:
        raise ValueError('Different stereo data or source')
    fields, results = [], {}
    for raw,rec in zip(stereo.stereo_tiles(data,tiles),numeric['records'],strict=True):
        z = square_pixels(raw,rec['shape'][1])
        for look,view in rec['views'].items():
            for field in stereo.fixed_directions(raw,view['directions']['hits'],rec['shape'][1]):
                fields.append(dict(window=rec['id'],look=look,**field))
        for key,row in source['records'].items():
            if row['window'] != rec['id']:
                continue
            u,v = row['origin']
            crop = z[v:v+300,u:u+300]
            results[key] = dict(pose=row['pose'],origin=row['origin'],valid=int(np.isfinite(crop).sum()),
                                stereo=stereo.check(z,row['pose'],0))
            if folder:
                panel = Image.new('L',(600,300))
                own = vs.grid(rec,row['look'])[v:v+300,u:u+300]
                panel.paste(vs.overview(own,1))
                if np.isfinite(crop).any():
                    panel.paste(vs.overview(crop,1),(300,0))
                panel.save(folder/(key+'-fixed.png'))
    if results.keys() != source['records'].keys():
        raise ValueError('Incomplete positions')
    return dict(job=JOB,addedAreaKm2=0,sha256=ref['sha256'],source=g.identity(source),fields=fields,
                results=results,limits='Supplementary, same rounded coordinates. Central scores and '
                '24 offsets per pose are separate. Stereo is not independent of other mosaics.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download',action='store_true')
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--pairs',type=Path)
    opt = parser.parse_args()
    result = audit(opt.download,opt.pairs)
    if opt.write and not TARGET.exists():
        publish_local(result,TARGET)
    if result != g.read(TARGET):
        raise ValueError('Different fixed stereo checks')
    print(JOB,g.identity(result))
