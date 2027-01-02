"""Restrict the atlas echo check and its shifted comparison to the new strip."""
import json
from collections import Counter

import cv2 as cv
import numpy as np

from tools import echo_fields as ef

JOB = 'B259-160'


def part(d, selection):
    return dict(use=d['use'][:, selection], valid=d['valid'][:, selection],
                fields=d['fields'][:, :, selection])


def report():
    cv.setNumThreads(1)
    gallery = ef.read(ef.RADAR/'gallery.json')
    batch, = [b for b in gallery['batches'] if b['job'] == JOB]
    stored = ef.read(ef.RADAR/'echo-fields.json')
    records = []
    fixed, shifted, common, control = Counter(), Counter(), Counter(), Counter()
    for rec in ef.read(ef.ROOT/batch['source'])['records']:
        name = rec['id']
        fields = {}
        for row in gallery['rows']:
            if row['job'] != JOB or row['window'] != name:
                continue
            side = row['side']
            raw, _ = ef.load_view(row, rec['views'][side])
            fields[side] = ef.describe(raw, row['shape'])
        a, b = fields['Left'], fields['Right']
        same = ef.score(a, b)[0]
        assert ef.rows_of(same) == stored[name]['grid']
        east = ef.score(part(a, slice(None, -3)), part(b, slice(3, None)))[0]
        here = same[:, :-3]
        valid = np.isin(here, list('+-~.')) & np.isin(east, list('+-~.'))
        fixed.update(same.ravel().tolist())
        shifted.update(east.ravel().tolist())
        common.update(here[valid].tolist())
        control.update(east[valid].tolist())
        records.append(dict(window=name, fixed=ef.rows_of(same), east3=ef.rows_of(east),
                            shared=int(valid.sum())))
    return dict(job=JOB, addedAreaKm2=0, stepKm=7.2, fixed=fixed, east3=shifted,
                bothEligible=dict(fixed=common, east3=control), records=records)


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
