"""Fixed-seed notch diagnostics, including a complete but unsuitable reverse view."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as g


dark = runpy.run_path(str(g.SURVEY/'B153-016-dark.py'))


class Dark153Test(unittest.TestCase):
    def test_seed_equality_holes_diagonals_and_edge(self):
        image = np.full((300, 300), 100, 'f')
        image[149:152, 149:152] = 90
        image[150, 151] = 100
        image[152, 152] = 90
        image[151, 154] = 90
        self.assertIsNone(dark['component'](image, 90))
        obj = dark['component'](image, 100)
        self.assertEqual(obj['xywh'], [149, 149, 4, 4])
        self.assertEqual((obj['pixels'], obj['inFirstField'], obj['beyondRing']), (9, 9, 0))
        self.assertFalse(obj['clipped'])
        image[150, :149] = 90
        obj = dark['component'](image, 100)
        self.assertTrue(obj['clipped'])
        self.assertEqual((obj['pixels'], obj['inFirstField'], obj['beyondRing']), (158, 40, 56))

    def test_validity_and_contrast_at_fixed_position(self):
        image = np.full((300, 300), 150, 'f')
        self.assertEqual(dark['probe'](image, (0, 0))['status'], 'noCentralDarkening')
        y, x = np.ogrid[-150:150, -150:150]
        image[x*x+y*y < 35**2] = 140
        view = dark['probe'](image, (0, 0))
        self.assertEqual((view['coreDN'], view['ringDN']), (140, 150))
        self.assertEqual([t['thresholdDN'] for t in view['trials']], [143.5, 145, 146.5]*3)
        for t in view['trials']:
            self.assertEqual(t['component']['centroidXY'], [150, 150])
            self.assertEqual(t['component']['beyondRing'], 0)
        image[299, 0] = np.nan
        self.assertEqual(dark['probe'](image, (0, 0)),
                         dict(status='incomplete', validCrop=89999, trials=[]))

    def test_registered_applicability(self):
        doc = g.read(dark['TARGET'])
        evidence = g.read(g.ROOT/doc['source'])
        self.assertEqual(g.identity(evidence['records']), doc['digest'])
        row, = [v for v in evidence['records'] if v['id'] == 'V153-019']
        self.assertEqual(row['sha256'], doc['sha256'])
        self.assertTrue(doc['sha256']['Left'].startswith(doc['code']))
        self.assertEqual(doc['plan'], g.digest(dark['PLAN'].read_bytes()))
        self.assertEqual(doc['method'], g.digest(dark['METHOD'].read_bytes()))
        self.assertEqual(doc['pixels'], [[1090, 567], [1094, 568]])
        self.assertEqual(doc['cropOriginXY'], [940, 417])
        self.assertEqual(doc['seedXY'], [150, 150])
        left, right = doc['views']['Left'], doc['views']['Right']
        self.assertEqual([v['validCrop'] for v in (left, right)], [90000, 90000])
        self.assertEqual((left['coreDN'], left['ringDN']), (151, 157))
        self.assertEqual((right['coreDN'], right['ringDN']), (152, 145))
        self.assertEqual(right['status'], 'noCentralDarkening')
        self.assertEqual(right['trials'], [])
        self.assertEqual([(t['sigmaPx'], t['fraction']) for t in left['trials']],
                         [(s, f) for s in (2, 4, 6) for f in (.35, .50, .65)])
        self.assertEqual([t['thresholdDN'] for t in left['trials']], [153.1, 154, 154.9]*3)
        parts = [t['component'] for t in left['trials']]
        self.assertEqual(sum(p['clipped'] for p in parts), 4)
        self.assertTrue(all(p['centroidXY'][0] < 118 and p['beyondRing'] > 0 for p in parts))
        self.assertTrue(all(0 < p['inFirstField'] < p['pixels'] for p in parts))
        self.assertEqual([parts[4][k] for k in ('pixels', 'inFirstField', 'beyondRing')],
                         [15625, 2298, 5233])
        self.assertFalse(doc['modelsCompared'])
        self.assertEqual(doc['addedAreaKm2'], 0)


if __name__ == '__main__':
    unittest.main()
