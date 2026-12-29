"""The diagnostic distinguishes fixed points, exploratory peaks and missing evidence."""
import unittest
from unittest.mock import patch

import numpy as np

from tools import ring_control as ring


class RingControlTests(unittest.TestCase):
    def test_inverted_contrast_shared_peak_and_fixed_point(self):
        y, x = np.indices((201, 231))
        z = np.cos(np.hypot(x-114, y-97)/3.7)
        fields = [ring.gradients(img) for img in (z, -z)]
        peak = ring.measure(fields)
        self.assertEqual((peak['x'], peak['y']), (114, 97))
        self.assertEqual(peak['centers'], 41*71)
        self.assertEqual(peak['positiveBoth'], 12)
        self.assertGreater(min(peak['sectors'].values()), .99)
        fixed = ring.measure(fields, (85, 90))
        self.assertEqual((fixed['x'], fixed['y'], fixed['centers']), (85, 90, 1))
        self.assertLess(fixed['left'], peak['left'])
        self.assertAlmostEqual(fixed['left'], ring.scores(fields[0])[10, 5], places=5)

    def test_smooth_radial_ramp_can_score_perfectly_without_a_ring_edge(self):
        y, x = np.indices((321, 321))
        g = ring.gradients(np.hypot(x-160, y-160))
        result = ring.measure([g, g], (160, 160))
        self.assertEqual(result['positiveBoth'], 12)
        self.assertAlmostEqual(result['sectors']['12'], 1., places=5)

    def test_stripes_in_opposite_look_do_not_confirm_a_circle(self):
        y, x = np.indices((181, 181))
        g = ring.gradients(np.hypot(x-90, y-90))
        lines = ring.gradients(np.cos(x/2.5))
        result = ring.measure([g, lines], (90, 90))
        self.assertGreater(result['left'], .99)
        self.assertLess(result['sectors']['12'], .1)
        self.assertLess(result['positiveBoth'], 9)

    def test_flat_holes_and_edges_are_missing(self):
        one = np.ones((161, 161), complex)
        self.assertIsNone(ring.measure([one, one], (79, 80)))
        self.assertIsNone(ring.measure([one, one*0]))
        side = one.copy()
        side[:80] = 0
        self.assertIsNone(ring.measure([one, side])['positiveBoth'])
        side[0, 0] = np.nan
        self.assertIsNone(ring.measure([one, side]))
        self.assertIsNone(ring.measure([one, side], (80, 80)))
        with self.assertRaises(ValueError):
            ring.measure([one, side[:-1]])

    def test_missing_look_file_and_bad_digest_are_distinct(self):
        record = dict(views=dict(Left={}, Right=None))
        self.assertEqual(ring.compare(record, None)['status'], 'missing_look')
        record['views']['Right'] = {}
        with patch.object(ring, 'grid', side_effect=FileNotFoundError):
            self.assertEqual(ring.compare(record, None)['status'], 'missing_cache')
        with patch.object(ring, 'grid', side_effect=ValueError('bad checksum')):
            with self.assertRaisesRegex(ValueError, 'checksum'):
                ring.compare(record, None)
        with self.assertRaises(ValueError):
            ring.report('unregistered', None)

    def test_frozen_point_on_two_committed_looks(self):
        result = ring.report('PIA00106', (988, 482))
        self.assertEqual(result['mode'], 'fixed')
        item = result['windows']['PIA00106']
        self.assertEqual((item['status'], item['positiveBoth']), ('measured', 9))
        self.assertAlmostEqual(item['sectors']['12'], .122315, places=4)
