"""Exploratory cross-band trace. Both looks were seen before this measurement.

The vertices follow bright rows on Left. Apply them unchanged to Right and
parallel controls. The measured length is the map path, not an object size.
"""
import json
import math

import cv2 as cv
import numpy as np

from tools import survey_review as review, visual_sheets as vs
from tools.survey_grid import read

JOB = "B245-024"
PATH = [(1080, 585), (1120, 575), (1160, 565), (1200, 558), (1240, 550),
        (1280, 540), (1320, 529), (1360, 518), (1400, 508), (1440, 496),
        (1480, 483), (1500, 468)]
OFFSETS = [0, -96, -48, 48, 96]


def trace(grid, dy, shift=(0, 0)):
    # Seven consecutive 60-column blocks, excluding the last endpoint.
    x = np.arange(PATH[0][0], PATH[-1][0])
    y = np.rint(np.interp(x, *zip(*PATH))).astype(int) + dy

    x += shift[0]
    y += shift[1]

    def strip(delta):
        rows = y[:, None] + np.arange(-3, 4) + delta
        assert x.min() >= 0 and x.max() < grid.shape[1]
        assert rows.min() >= 0 and rows.max() < grid.shape[0]
        pixels = grid[rows, x[:, None]]
        assert np.isfinite(pixels).all()
        return np.mean(pixels, axis=1, dtype=np.float64)

    core, upper, lower = (strip(d) for d in (0, -10, 10))
    contrast = core - (upper + lower) / 2
    return dict(shiftRows=dy, meanDN=round(float(contrast.mean()), 3),
                medianDN=round(float(np.median(contrast)), 3),
                positiveColumns=int((contrast > 0).sum()),
                blockMeanDN=np.round(contrast.reshape(7, 60).mean(axis=1), 3).tolist())


def reference_shift(left, right):
    """Use 112-pixel squares entirely outside the trace and control envelope."""
    samples = []
    for y in (112, 248, 496, 664):
        for x in (840, 960, 1120, 1280, 1440):
            if y > 248 and x > 960:
                continue
            assert y + 80 <= min(p[1] for p in PATH) - 109 - 24 or x + 80 < PATH[0][0]
            a = left[y-56:y+56, x-56:x+56]
            b = right[y-80:y+80, x-80:x+80]
            assert np.isfinite(a).all() and np.isfinite(b).all()
            score = cv.matchTemplate(b, a, cv.TM_CCOEFF_NORMED)
            j, i = np.unravel_index(score.argmax(), score.shape)
            samples.append([x, y, int(i)-24, int(j)-24])
    offsets = np.array(samples)[:, 2:]
    median = np.rint(np.median(offsets, axis=0)).astype(int)
    support = int((np.abs(offsets-median) <= 3).all(axis=1).sum())
    return dict(blocksXYDxDy=samples, median=median.tolist(), support3px=support)


def measure():
    doc = read(review.path_for(JOB, review.method()))
    record = doc["records"][0]
    assert record["id"] == "V245-024" and record["shape"] == [768, 1536]
    cv.setNumThreads(1)
    looks, grids = {}, {}
    for side in ("Left", "Right"):
        grid = grids[side] = vs.grid(record, side)
        looks[side] = [trace(grid, dy) for dy in OFFSETS]
    ref = reference_shift(grids["Left"], grids["Right"])
    looks["RightShifted"] = [trace(grids["Right"], dy, ref["median"]) for dy in OFFSETS]
    return dict(job=JOB, reference=ref, window=record["id"], sha256=record["sha256"],
                postSelection=True, addedAreaKm2=0, verticesXY=PATH, pixelM=75,
                pathKm=round(0.075 * sum(map(math.dist, PATH, PATH[1:])), 3),
                columns=420, halfWidthRows=3, flankShiftRows=10, looks=looks)


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
