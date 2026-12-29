"""Reproduce the predeclared B078-216 shift control and seven inner seams from cache.

From the project root: PYTHONPATH=. python research/survey/B078-216-check.py
"""
import json
from statistics import median

import cv2 as cv
import numpy as np

from tools import pyramid_strip, survey_grid as grid
from tools.edge_trial import bounds
from tools.pyramid_layers import LIMIT, measure, pyramid_scan, verify
from tools.pyramid_pairs import FixedLook
from tools.pyramid_survey import CACHE, read_cached
from tools.pyramids import complete, prepare

JOB = 'B078-216'


class ExactWinner(FixedLook):
    """Keep the original floating point pose, before the report rounds it."""

    def __call__(self, batch, primary):
        old = self.best
        super().__call__(batch, primary)
        if self.best is not old:
            valid = [i for i, (x, y, d, _, _) in enumerate(batch)
                     if complete(self.mask, x, y, .93*d+2)]
            other = measure(self.data, [batch[i][:4] for i in valid])
            joint = np.minimum(primary[valid, 0], other[:, 0]).round(5)
            self.pose = batch[valid[int(joint.argmax())]][:4]


def grids(tile):
    meta = dict(window=tile['window'], **bounds(tile['window']))
    return {k: read_cached(dict(meta, stem=tile['id']+'-'+k, sha256=tile[k]))
            for k in grid.LOOKS}


def shifted(record):
    raw = record['standard']
    best = {k: raw[k]['counts']['paired']['best'] for k in grid.LOOKS}
    available = [k for k in grid.LOOKS if best[k] is not None]
    if not available:
        return dict(id=raw['id'], centre=None, offsets=[])
    source = max(available, key=lambda k: best[k]['score'])
    opposite = next(k for k in grid.LOOKS if k != source)
    images = grids(record['tile'])
    chosen = ExactWinner(images[opposite])
    pyramid_scan(images[source], observe=chosen)
    if not all(best[source][k] == v for k, v in chosen.best.items()):
        raise ValueError('Centre disagrees with standard receipt')
    x, y, d, angle = chosen.pose
    prepared = {k: prepare(a) for k, a in images.items()}
    offsets = []
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            values = {}
            for k in grid.LOOKS:
                m = verify(*prepared[k], x+dx, y+dy, d, angle)
                values[k] = m['score'] if m is not None else None
            joint = None if None in values.values() else min(values.values())
            offsets.append(dict(dx=dx, dy=dy, **values, joint=joint))
    centre = offsets[12]
    if (centre[source] != chosen.best['primary']['score']
            or centre[opposite] != chosen.best['opposite']['score']
            or centre['joint'] != chosen.best['score']):
        raise ValueError('Zero-shift control failed')
    scores = [p['joint'] for p in offsets if p['joint'] is not None]
    passing = sum(v >= LIMIT for v in scores)
    return dict(id=raw['id'], source=source, centre=best[source], offsets=offsets,
                valid=len(scores), passed=passing, median=median(scores),
                stable=(2*passing >= len(scores)) if len(scores) >= 13 else None)


def calculate():
    cv.setNumThreads(1)
    version = grid.version()
    path = grid.receipt(JOB, version)
    data = grid.read(path)
    grid.validate(data, version)
    tiles = [r['tile'] for r in data['records']]
    return dict(job=JOB, source=path.relative_to(grid.ROOT).as_posix(),
                payload_sha256=data['payload_sha256'], threshold=LIMIT, step_m=75,
                records=[shifted(r) for r in data['records']],
                seams=pyramid_strip.run(tiles, CACHE))


if __name__ == '__main__':
    if calculate() != grid.read(grid.SURVEY/(JOB+'-controls.json')):
        raise SystemExit('Shift or seam result differs')
    print(JOB, 'shift and seam controls match')
