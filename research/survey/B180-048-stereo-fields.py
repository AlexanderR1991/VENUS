"""B180-048: supplemental StereoLook at frozen marks and local shape maxima."""
import argparse
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image

from tools import survey_grid as g, survey_review as review, survey_stereo as stereo
from tools import visual_features, visual_sheets, visual_review
from tools.pyramids import square_pixels
from tools.survey_worker import publish_local

JOB = 'B180-048'
TARGET = Path(__file__).with_suffix('.json')


def check(download=False, folder=None):
    cv.setNumThreads(1)
    version = g.version()
    base = g.read(g.receipt(JOB, version))
    g.validate(base, version)
    numeric = g.read(review.path_for(JOB, review.method()))
    sight = g.read(visual_review.path(JOB, visual_review.method()))
    if sight['surveyDigest'] != numeric['payload_sha256']:
        raise ValueError('Different source')
    tiles = [r['tile'] for r in base['records']]
    extent = stereo.stereo_extent(tiles)
    data = stereo.stereolook(JOB, extent, download)
    controls = g.read(g.SURVEY/f'{JOB}-controls.json')
    if controls['source'] != numeric['payload_sha256']:
        raise ValueError('Different source of control positions')
    positions = {}
    checks = []
    for tile, record, notes, raw in zip(tiles, numeric['records'], sight['records'],
                                        stereo.stereo_tiles(data, tiles), strict=True):
        if not (notes['id'] == record['id'] == tile['id'] and record['window'] == tile['window']):
            raise ValueError('Different source tile')
        h, w = record['shape']
        z = square_pixels(raw, w)
        for key, row in controls['records'].items():
            if row['window'] == record['id']:
                positions[key] = stereo.check(z, row['pose'], 0)
        for side, view in record['views'].items():
            if not view:
                continue
            best = view['shapes']['refineBest']
            ann = notes['views'][side]
            code = ann['sha256'][:8]
            mark = ann['observation']
            x, y = round(mark['x']*(w-1)/1000), round(mark['y']*(h-1)/1000)
            primary = visual_sheets.grid(record,side)
            support = [slice(max(0,y-32),y+33), slice(max(0,x-32),x+33)]
            counts = [int(np.isfinite(a[tuple(support)]).sum()) for a in (primary,z)]
            fixed = visual_features.comparisons(primary,z,x,y)
            test = stereo.check(z, best, 0) if best is not None else None
            checks.append(dict(window=record['id'], look=side, code=code, pose=best,
                               validStereo=int(np.isfinite(z).sum()), stereo=test,
                               pixel=[x,y], valid65=counts, comparison=fixed))
            if folder and mark['status']=='alarm':
                pair = Image.new('L',(600,300))
                u, v = max(0,min(w-300,x-150)), max(0,min(h-300,y-150))
                for i, block in enumerate((primary, z)):
                    part = block[v:v+300,u:u+300]
                    if np.isfinite(part).any():
                        pair.paste(visual_sheets.overview(part,1), (300*i,0))
                pair.save(folder/(code+'-stereo.png'))
    if positions.keys() != controls['records'].keys():
        raise ValueError('Missing position')
    return dict(job=JOB, fixed=positions, controls=g.identity(controls), mosaic=stereo.URL, etag=stereo.ETAG, extent=extent,
                sha256=g.digest(data.tobytes()), source=numeric['payload_sha256'],
                reading=sight['digest'], checks=checks, addedAreaKm2=0, exploratory=True,
                limit='Archived rounded poses. No shift. Stereo may share source data. '
                      'The counts in valid65 describe primary and stereo support respectively.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--pairs', type=Path)
    opt = parser.parse_args()
    result = check(opt.download, opt.pairs)
    if opt.write and not TARGET.exists():
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Different stereo results')
    print(JOB, g.identity(result))
