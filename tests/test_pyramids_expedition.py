"""Reconcile both north Tellus reports without downloading large imagery in CI."""
import unittest
from unittest.mock import patch

import numpy as np

from tools import pyramid_north_stereo as stereo
from tools.pyramid_expedition import CATALOGUE, ROOT, check_layout, read_json, summary


class ExpeditionTests(unittest.TestCase):
    def setUp(self):
        self.catalogue = read_json(CATALOGUE)
        self.analysis = read_json(ROOT/'research/structure/north-results.json')
        self.originals = read_json(ROOT/'research/paired/tellus-north-run.json')['records']

    def test_registered_comparison(self):
        check_layout(self.catalogue)
        combined = []
        for tile, raw, extra in zip(self.catalogue, self.originals, self.analysis['records'], strict=True):
            self.assertEqual(tile['id'], raw['id'])
            self.assertEqual(raw['id'], extra['id'])
            valid = sum(raw[k]['counts']['valid'] for k in ('Left', 'Right')) - raw['shared_pixels']
            self.assertEqual(valid, extra['finite_union'])
            combined.append(dict(extra, original=raw))
        self.assertEqual(summary(combined), self.analysis['summary'])
        with self.assertRaises(ValueError):
            summary(combined + [combined[0]])

    def test_seams(self):
        ids = [t['id'] for t in self.catalogue]
        self.assertEqual([s['windows'] for s in self.analysis['seams']],
                         [ids[i:i+2] for i in range(len(ids)-1)])
        self.assertEqual(sum(r['tested'] for r in self.analysis['seams']), 4219)

    def test_stereo_reuses_pose(self):
        archived = read_json(ROOT/'research/structure/stereo.json')
        with patch.object(stereo, 'stereo_window', return_value=np.full((112, 1536), np.nan, 'f')):
            masked = stereo.followup()
        self.assertEqual(masked.keys(), archived.keys())
        for key, r in masked.items():
            ref = archived[key]
            self.assertEqual(r['hit'], ref['hit'])
            self.assertEqual(r['window'], ref['window'])
            self.assertEqual(r['sha256'], ref['sha256'])
            self.assertEqual(ref['central'], ref['scores'][12])
            self.assertEqual(ref['tested'], sum(x is not None for x in ref['scores']))
            self.assertEqual(r['tested'], 0)
            self.assertIsNone(r['central'])

    def test_zero_not_missing(self):
        hit = dict(x=90, y=155, side_px=20, deg=0)
        data = stereo.check(np.full((112, 192), 85, 'f'), hit, 100)
        self.assertEqual((data['central'], data['tested'], data['passed']), (0., 25, 0))


if __name__ == '__main__':
    unittest.main()
