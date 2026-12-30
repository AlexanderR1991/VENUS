"""Replay the exact local candidates and fixed opposite checks from B180-048."""
import argparse
from pathlib import Path
import runpy

import cv2 as cv

from tools import survey, survey_grid as g, survey_review as review
from tools.survey_worker import publish_local

JOB = 'B166-280'
TARGET = Path(__file__).with_suffix('.json')
check = runpy.run_path(str(g.SURVEY / 'B180-048-refine.py'))['check']


def evaluate():
    cv.setNumThreads(1)
    method = review.method()
    source = g.read(review.path_for(JOB, method))
    review.validate(source, JOB, survey.batches(survey.products()[0])[JOB], method)
    rows = [check(r, k) for r in source['records'] for k in g.LOOKS if r['views'][k] is not None]
    eligible = [r for r in rows if r['registered'] is not None]
    top = max(eligible, key=lambda a:a['registered']['score'], default=None)
    strongest = {k:top[k] for k in ('window','look','selected','fixedOpposite')} if top else None
    return dict(job=JOB, strongest=strongest, lesson='096-tie-232', source=source['payload_sha256'],
                addedAreaKm2=0, columns=['x', 'y', 'side_px', 'degUnfolded', 'rawScore'],
                records=rows, limits='All local poses per look. Exact float equality versus '
                'rounding to 5 decimals. Tied poses may share pixels.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = evaluate()
    if args.write and not TARGET.exists():
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Changed tie comparison')
    print(JOB, g.identity(result))
