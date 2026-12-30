"""Supplementary StereoLook coverage at fixed B205-232 positions. No new area."""
import argparse
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image

from tools import survey_grid as g, survey_review as review, survey_stereo as stereo
from tools import visual_features, visual_sheets, visual_review
from tools.pyramids import square_pixels
from tools.survey_worker import publish_local

JOB = 'B205-232'
TARGET = Path(__file__).with_suffix('.json')
FIG = g.ROOT / 'site/media/radar/B205-232-grid.svg'


def check(download=False):
    cv.setNumThreads(1)
    version = g.version()
    base = g.read(g.receipt(JOB, version))
    g.validate(base, version)
    numeric = g.read(review.path_for(JOB, review.method()))
    tiles = [r['tile'] for r in base['records']]
    extent = stereo.stereo_extent(tiles)
    data = stereo.stereolook(JOB, extent, download)
    checks, mesh, pair = [], None, None
    for tile, record, raw in zip(tiles, numeric['records'], stereo.stereo_tiles(data, tiles), strict=True):
        assert record['id'] == tile['id'] and record['window'] == tile['window']
        h, w = record['shape']
        z = square_pixels(raw, w)
        for side, view in record['views'].items():
            if not view:
                continue
            best = view['shapes']['refineBest']
            if best and best['opposite'] is None:
                fixed = stereo.check(z, best, 0)
                checks.append(dict(window=record['id'], look=side, pose=best,
                                   validPixels=int(np.isfinite(z).sum()), stereo=fixed))
        if record['id'] == 'V205-233':
            # Exploratory visual follow-up, deliberately separate from the refined maximum.
            assert record['sha256']['Right'].startswith('32713f84')
            x, y = round(.261*(w-1)), round(.328*(h-1))
            right = visual_sheets.grid(record,'Right')
            left = visual_sheets.grid(record,'Left')
            pair = Image.new('L', (600,300))
            counts = []
            for i, block in enumerate((right, z, left)):
                part = block[y-150:y+150,x-150:x+150]
                counts.append(int(np.isfinite(part).sum()))
                if i < 2 and counts[-1]:
                    pair.paste(visual_sheets.overview(part,1), (300*i,0))
            mesh = dict(code='32713f84', pixel=[x,y], rightStereoLeftValid300=counts,
                        fixed=visual_features.comparisons(right,z,x,y), exploratory=True)
    return dict(job=JOB, mosaic=stereo.URL, etag=stereo.ETAG, extent=extent,
                sha256=g.digest(data.tobytes()), source=numeric['payload_sha256'],
                checks=checks, mesh=mesh, addedAreaKm2=0,
                limit='Archived rounded poses. Only central counts. Stereo can overlap earlier passes.'), pair


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--pair', type=Path)
    opt = parser.parse_args()
    result, pair = check(opt.download)
    if opt.pair:
        pair.save(opt.pair)
    if opt.write and not TARGET.exists():
        publish_local(result, TARGET)
        if FIG.exists():
            raise FileExistsError(FIG)
        FIG.write_text(visual_sheets.plate(pair).replace('Sichtprüfung / Gegenblick','V205-233 Right / StereoLook'), encoding='utf-8')
    if g.read(TARGET) != result:
        raise ValueError('Different stereo results')
    print(JOB, g.identity(result))
