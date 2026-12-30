"""Fixed stereo comparisons of left-look maxima, preserving any right looks in the register.

The normal two-look check remains in the review receipt. A separate stereo
mosaic can share observations with it, so do not count it as a third vote.
"""
import argparse

import cv2 as cv
import numpy as np

from tools import survey, survey_grid as g, survey_review as review, survey_stereo as stereo
from tools.edge_trial import load_strip
from tools.pyramid_survey import CACHE
from tools.pyramids import square_pixels
from tools.survey_worker import publish_local

JOB = 'B187-296'


def repeat_pose(rec, saved, raw, strip, width):
    """Check a recovered float32 angle, then use the exact archived pose for both grids."""
    pose = rec.get('evaluatedPose')
    original = saved.get('evaluatedPose')
    if pose == original:
        return
    if not pose or not original or rec['id'] != saved['id']:
        raise ValueError('Different stereo proposal')
    # A recovered OpenCV angle may differ by one representable float32 step.
    a,b = (p['deg'] for p in (pose,original))
    if (dict(pose,deg=b) != original or float(np.float32(b)) != b
            or float(np.nextafter(np.float32(b),np.float32(a))) != a
            or round(a,3) % 90 != round(b,3) % 90):
        raise ValueError('Different stereo pose')
    for key, image in [('left',raw),('stereo',strip)]:
        fixed = stereo.check(square_pixels(image,width),original,0)
        if fixed != rec[key] or fixed != saved[key]:
            raise ValueError('Different diagnostics at archived pose')
    print('Recovered angle',rec['id'],a,'rechecked at',b)
    rec['evaluatedPose'] = original


def run(download=False, saved=None):
    cv.setNumThreads(1)
    version = g.version()
    base = g.read(g.receipt(JOB, version))
    g.validate(base, version)
    rows = survey.batches(survey.products()[0])[JOB]
    method = review.method()
    follow = g.read(review.path_for(JOB, method))
    review.validate(follow, JOB, rows, method)
    tiles = [r['tile'] for r in base['records']]
    extent = stereo.stereo_extent(tiles)
    data = stereo.stereolook(JOB, extent, download)
    records = []
    for row, source, measured, strip in zip(rows,base['records'],follow['records'],
                                            stereo.stereo_tiles(data,tiles),strict=True):
        tile = source['tile']
        if row['id'] != tile['id'] or row['window'] != tile['window'] or row['shape'] != source['standard']['shape']:
            raise ValueError('Mismatched geometry')
        view = measured['views']['Left']
        best = view and source['standard']['Left']['counts']['pyramid']['best']
        if best:
            raw = load_strip(CACHE/(tile['id']+'-Left.png'),dict(window=tile['window'],sha256=tile['Left']))
            rec = stereo.compare_tile(raw,strip,row,best,view['directions']['hits'])
        else:
            valid = int(np.isfinite(square_pixels(strip,row['shape'][1])).sum())
            rec = dict(id=tile['id'],valid=valid,sha256=g.digest(strip.tobytes()),pose=None)
        if best and saved is not None:
            repeat_pose(rec,saved['records'][len(records)],raw,strip,row['shape'][1])
        records.append(rec)
    return dict(job=JOB, method='fixed-left-stereo-v1', url=stereo.URL, etag=stereo.ETAG,
                window=extent, sha256=g.digest(data.tobytes()), survey=base['payload_sha256'],
                review=follow['payload_sha256'], addedAreaKm2=0, records=records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    target = g.SURVEY/f'{JOB}-left-stereo.json'
    saved = None if args.write else g.read(target)
    evidence = run(args.download,saved)
    if args.write:
        publish_local(evidence,target)
    elif evidence != saved:
        raise SystemExit('Stereo diagnostics changed')
    print(JOB,g.identity(evidence))
