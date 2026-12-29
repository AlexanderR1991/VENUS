"""Apply the #16 bidirectional check to the frozen Lada North fields."""
import argparse
import json

import cv2 as cv
import numpy as np

from tools.pyramid_north import FOLDER, LOOKS, bounds, mask_seams, metric, new_views, read_json
from tools.pyramid_pairs import direction


PAIRED = FOLDER.parents[1]/'paired'


def catalogue(records):
    return [dict(id=r['id'], window=r['window'], Left=r['sha256'][0], Right=r['sha256'][1])
            for r in records if r['group'] != 'known']


def compare(download=False):
    cv.setNumThreads(1)
    first = {s['id']: s for s in read_json(FOLDER/'run.json')['scenes']}
    for key, group, win, left, right in new_views(download):
        tile = dict(window=win, **bounds(win))
        (a, m1), (b, m2) = [mask_seams(metric(raw, tile)) for raw in (left, right)]
        old = first[key]
        if old['window'] != win or old['masks'] != [m1, m2]:
            raise ValueError(f'Field geometry or mask mismatch at {key}')
        result = dict(id=key, group=group, shared_pixels=int((np.isfinite(a) & np.isfinite(b)).sum()))
        for look, primary, other in zip(LOOKS, (a, b), (b, a)):
            record = direction(primary, other, tile)
            if look == 'Left':
                # Verify the original search before adding the paired diagnostics.
                counts = record['counts'].copy()
                counts.pop('paired')
                if counts != old['counts'] or record['hits'] != old['hits']:
                    raise ValueError(f'First search changed at {key}')
            result[look] = record
        result['shape'] = list(a.shape)
        yield result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    rows = list(compare(parser.parse_args().download))
    first = read_json(FOLDER/'run.json')
    if catalogue(first['scenes']) != read_json(PAIRED/'lada-north.json'):
        raise SystemExit('Catalogue verification failed')
    report = dict(group='lada-north', thresholds=first['thresholds'], records=rows)
    if report != read_json(PAIRED/'lada-north-run.json'):
        raise SystemExit('Pair verification failed')
    print('Verified', len(rows), 'fields in both directions')
