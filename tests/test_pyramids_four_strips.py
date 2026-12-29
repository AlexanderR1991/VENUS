"""Verify the additional four strips and keep offset controls out of the survey totals."""
import os
import unittest

import numpy as np

from tools.edge_trial import read_json
from tools.pyramid_transects import FOLLOWUP, FOLDER, LOOKS, offset_scores, strongest

REPORTS = FOLDER / 'four-strips'


class FourStrips(unittest.TestCase):
    def test_all_targets_both_looks(self):
        for group in FOLLOWUP:
            rows = read_json(FOLDER / (group+'-run.json'))['records']
            targets = read_json(REPORTS / (group+'-offsets.json'))
            peak = strongest(rows)
            expected = [('pair', *peak)] if peak else []
            expected.extend(('single', r['id'], k, p) for r in rows for k in LOOKS
                            for p in r[k]['hits'] if p['kind'] == 'pyramid')
            self.assertEqual([(t['selection'], t['id'], t['look'], t['pose']) for t in targets],
                             expected)
            for t in targets:
                self.assertEqual([(p['dx'], p['dy']) for p in t['local']],
                                 [(x, y) for y in range(-2, 3) for x in range(-2, 3)])
                self.assertEqual(len(t['surroundings']), 16)
                self.assertEqual({(p['dx'], p['dy']) for p in t['surroundings']},
                                 {(a*d, b*d) for d in (80, 160) for a in range(-1, 2)
                                  for b in range(-1, 2) if a or b})
                for p in t['local'] + t['surroundings']:
                    values = (p['left'], p['right'])
                    self.assertEqual(p['score'], None if None in values else min(values))

    def test_mask_is_not_zero(self):
        left = np.full((256, 256), 100, dtype='f')
        right = left.copy()
        right[128, 128] = np.nan
        result = offset_scores([left, right], dict(x=128, y=128, side_px=20, deg=17))
        centre = result['local'][12]
        self.assertEqual(centre['left'], 0)
        self.assertIsNone(centre['right'])
        self.assertIsNone(centre['score'])
        self.assertEqual(sum(p['score'] == 0 for p in result['surroundings']), 8)



@unittest.skipUnless(os.environ.get('GITHUB_REF') == 'refs/heads/research/venus-equator-north10'
                     and os.environ.get('GITHUB_EVENT_NAME') == 'push', 'Selected windows')
class RepeatSelected(unittest.TestCase):
    def test_followup(self):
        import base64
        import io
        import json
        from tools.pyramid_comparison import plot
        from tools.pyramid_n20 import check_stereo
        from tools.pyramid_pairs import compare
        from tools.pyramid_survey import CACHE, fetch_band
        from tools.pyramid_transects import compare_result, neighbourhoods
        CACHE.mkdir(parents=True, exist_ok=True)

        def emit(key, data):
            for i in range(0, len(data), 4000):
                print('VENUS_FIELD', key, i, data[i:i+4000], flush=True)

        with self.subTest(stage='stereo'):
            emit('four-strips/N20-03-stereo.json', json.dumps(check_stereo(True), separators=(',', ':'), allow_nan=False))
        for group, key in [('north20', 'N20-03'), ('south45', 'S45-09')]:
            with self.subTest(stage=key):
                tile = next(t for t in read_json(FOLDER / (group+'.json')) if t['id'] == key)
                for k in LOOKS:
                    fetch_band(k, [tile])
                row = compare(tile)
                reference = next(r for r in read_json(FOLDER / (group+'-run.json'))['records'] if r['id'] == key)
                compare_result(row, reference, key)
                around = neighbourhoods([tile], [row])
                compare_result(around, read_json(REPORTS / (group+'-offsets.json')), key+' shifts')
        target = io.BytesIO()
        plot(('north20', 'south45')).save(target, 'PNG', optimize=True)
        emit('comparison.png', base64.b64encode(target.getvalue()).decode('ascii'))
