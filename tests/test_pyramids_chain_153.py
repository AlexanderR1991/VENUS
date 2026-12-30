"""The fixed transect must never chase shifted dark points or bridge missing pixels."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as g


chain = runpy.run_path(str(g.SURVEY/'B153-016-chain.py'))


class Chain153Test(unittest.TestCase):
    def test_constant_contrast_and_missing_row(self):
        image = np.full((768, 1536), 140, dtype=float)
        self.assertEqual(chain['measure'](image, 0)['15']['count'], 0)
        image[:, 830:835] = 100
        image[:, 930:935] = 100
        dips = chain['measure'](image, 0)['15']
        self.assertEqual(dips['x'], [832, 932])
        self.assertAlmostEqual(dips['medianKm'], 7.5*np.hypot(1, 265/520), places=5)
        image[545+4, 730] = np.nan
        self.assertIsNone(chain['measure'](image, 0))
        self.assertEqual(chain['measure'](image, -20)['15'], dips)

    def test_no_shift_search(self):
        a = {'15': {'x': [760, 800, 900]}}
        b = {'15': {'x': [758, 803, 902]}}
        self.assertEqual(chain['coincidences'](a, b), {'15': [[760, 758], [900, 902]]})
        self.assertIsNone(chain['coincidences'](None, b))

    def test_evidence(self):
        d = g.read(chain['TARGET'])
        src = g.read(g.ROOT/d['source'])
        self.assertEqual(d['digest'], g.identity(src['records']))
        row, = [r for r in src['records'] if r['id'] == 'V153-022']
        self.assertEqual(d['sha256'], row['sha256'])
        self.assertEqual(d['method'], g.digest((g.SURVEY/'B153-016-chain.py').read_bytes()))
        self.assertEqual([p['dy'] for p in d['profiles']], [0, -20, 20, -40, 40, -60, 60])
        for p in d['profiles']:
            self.assertEqual(p['pairs'], chain['coincidences'](p['Left'], p['Right']))
        base = d['profiles'][0]
        self.assertEqual(base['pairs'], {'10': [], '15': [], '20': []})
        self.assertEqual([base[k]['15']['count'] for k in ('Left', 'Right')], [11, 5])
