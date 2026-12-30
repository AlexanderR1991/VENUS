"""Exploratory V153-022 transects. Same map coordinates, no registration fit."""
import argparse
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

from tools import survey_grid as g, survey_review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B153-016'
TARGET = g.SURVEY / (JOB+'-chain.json')
START, END = (730, 545), (1250, 280)
SCALE = .075
SLOPE = (END[1]-START[1])/(END[0]-START[0])
STEP = SCALE * np.hypot(1, SLOPE)
OFFSETS = [0, -20, 20, -40, 40, -60, 60]
LEVELS = [10, 15, 20]


def dips(profile, prominence):
    """Minimum spacing is in columns. Report distances along the ideal segment."""
    pos, _ = find_peaks(-gaussian_filter1d(profile.astype(float), 1.25),
                        prominence=prominence, distance=5)
    gaps = np.diff(pos)*STEP
    return dict(count=len(pos), x=(pos+START[0]).tolist(),
                rangeKm=np.round([gaps.min(), gaps.max()], 5).tolist() if len(gaps) else None,
                medianKm=round(float(np.median(gaps)), 5) if len(gaps) else None)


def measure(z, offset):
    x = np.arange(START[0], END[0]+1)
    y = np.rint(START[1] + (x-START[0])*SLOPE).astype(int) + offset
    strip = z[y + np.arange(-4, 5)[:, None], x]
    if not np.isfinite(strip).all():
        return None
    mean = strip.mean(axis=0, dtype=float)
    return {str(level): dips(mean, level) for level in LEVELS}


def coincidences(a, b):
    # Tolerance ±2 columns, smaller than half the 5-column spacing. No reuse.
    if a is None or b is None:
        return None
    return {k: [[x, y] for x in a[k]['x'] for y in b[k]['x'] if abs(x-y) <= 2] for k in a}


def audit():
    src = survey_review.path_for(JOB, survey_review.method())
    doc = g.read(src)
    if doc['job'] != JOB or g.identity(doc['records']) != doc['payload_sha256']:
        raise ValueError('Different source')
    row, = [r for r in doc['records'] if r['id'] == 'V153-022']
    if row['shape'] != [768, 1536] or row['window'] != g.windows(JOB)[6]['window']:
        raise ValueError('Different registration')
    grids = {s: visual_sheets.grid(row, s) for s in ('Left', 'Right')}
    profiles = []
    for dy in OFFSETS:
        a, b = [measure(grids[s], dy) for s in ('Left', 'Right')]
        profiles.append(dict(dy=dy, Left=a, Right=b, pairs=coincidences(a, b)))
    return dict(job=JOB, window=row['id'], addedAreaKm2=0, exploratory=True,
                source=src.relative_to(g.ROOT).as_posix(), digest=doc['payload_sha256'],
                sha256=row['sha256'], method=g.digest(Path(__file__).read_bytes()),
                segmentXY=[list(START), list(END)], lengthKm=round(float(STEP*(END[0]-START[0])), 5),
                resolutionKm=SCALE, meanRows=9, sigmaColumns=1.25, minColumns=5,
                toleranceColumns=2, prominenceDN=LEVELS, profiles=profiles,
                limits=['Segment and settings chosen after viewing the images. Offsets in map rows.',
                        'Dark minima in averaged backscatter, not object centres. No tracking of a curved line.',
                        'Shared pixels across thresholds. Separate looks can differ in illumination and displacement.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    result = audit()
    if parser.parse_args().write and not TARGET.exists():
        publish_local(result, TARGET)
    if result != g.read(TARGET):
        raise ValueError('Changed transect results')
    print(JOB, g.identity(result))
