"""Recheck the recorded template maximum of each view on both looks.

Offset controls are a registration diagnostic. They never replace the central
score. The exact proposal is recovered only from the source image.
"""
import json

import cv2 as cv

from tools import survey_review, visual_sheets as vs
from tools.pyramid_north_stereo import check
from tools.survey_grid import LOOKS, identity, read, receipt, version
from tools.survey_stereo import recover_pose

JOB = 'B259-160'


def report():
    cv.setNumThreads(1)
    scan = read(receipt(JOB, version()))
    views = read(survey_review.path_for(JOB, survey_review.method()))
    assert scan['payload_sha256'] == identity(scan['records'])
    assert views['payload_sha256'] == identity(views['records'])
    records = []
    for row, view in zip(scan['records'], views['records'], strict=True):
        tile = row['tile']
        assert tile['id'] == view['id'] and tile['window'] == view['window']
        for side in LOOKS:
            assert tile[side] == view['sha256'][side]
        grids = {s: vs.grid(view, s) for s in LOOKS}
        for side, other in (LOOKS, LOOKS[::-1]):
            best = row['standard'][side]['counts']['pyramid']['best']
            if best is None:
                continue
            pose = recover_pose(grids[side], best)
            a, b = [check(grids[s], pose, 0) for s in (side, other)]
            assert a['central'] == best['score']
            rounded_opposite = check(grids[other], best, 0)['central']
            assert rounded_opposite == best['opposite_score']
            records.append(dict(window=tile['id'], look=side, best=best,
                                exactPose=pose, source=a, opposite=b))
    return dict(job=JOB, survey=scan['payload_sha256'], addedAreaKm2=0,
                offsetsXY=[[x, y] for y in range(-2, 3) for x in range(-2, 3)],
                records=records)


if __name__ == '__main__':
    print(json.dumps(report(), indent=2, allow_nan=False))
