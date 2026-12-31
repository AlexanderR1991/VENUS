"""Independent geometric, raster and held-out comparisons for the post-blind scan."""
import json
import unittest
from unittest.mock import patch

import cv2 as cv
import numpy as np

from tools import nested_edges as edges


def pattern(angle, inner=0, cross=True, noisy=False):
    """Two genuinely open outlines, different opening directions. No input annotations."""
    a = np.full((512, 512), 62, 'f')

    def draw(points, degrees):
        r = np.radians(degrees)
        c, s = np.cos(r), np.sin(r)
        pts = np.rint(np.array(points) @ [[c, s], [-s, c]] + 256).astype('int32')
        cv.polylines(a, [pts], False, 180, thickness=5)
    draw([(54, -66), (-66, -66), (-66, 66), (64, 66)], angle)
    draw([(-20, -23), (-20, 23)], angle+inner)
    draw([(20, -23), (20, 23)], angle+inner)
    if cross:
        draw([(-20, 23), (20, 23)], angle+inner)
    if noisy:
        a += np.random.default_rng(907).normal(0, 4, a.shape).astype('f')
    return a


class NestedEdges(unittest.TestCase):
    def test_partial_and_full_evidence(self):
        for cross, kind in ((False, 'parallelOnly'), (True, 'innerU')):
            data = pattern(-17, cross=cross)
            result = edges.scan(data)
            self.assertTrue(result['candidates'])
            top = result['candidates'][0]
            self.assertEqual(top['kind'], kind)
            self.assertEqual(len(top['segments']), 5+int(cross))
            self.assertIsNone(top['opposite'])
            self.assertGreaterEqual(min(top['support']), .60)
            self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)

    def test_held_out_orientation_mirror_and_noise(self):
        for angle in (34, 79, 133):
            with self.subTest(angle=angle):
                a = np.fliplr(pattern(angle, noisy=True)).copy()
                hits = edges.scan(a, 255-a)['candidates']
                self.assertTrue(hits)
                self.assertEqual(hits[0]['kind'], 'innerU')
                self.assertGreaterEqual(min(hits[0]['opposite']), .60)

    def test_no_refit_or_missing_as_negative(self):
        a = pattern(0)
        shifted = np.roll(a, 19, axis=1)
        hit = edges.scan(a, shifted)['candidates'][0]
        self.assertLess(min(hit['opposite']), .60)
        self.assertTrue(any(c['weakest'] == 0 for c in hit['controls']))
        broken = a.copy()
        broken[255:257, 255:257] = np.nan
        self.assertIsNone(edges.scan(a, broken)['candidates'][0]['opposite'])
        self.assertFalse(edges.scan(broken)['candidates'])
        with self.assertRaises(ValueError):
            edges.scan(a, a[:-1])

    def test_counterexamples(self):
        seam = np.full((384, 384), 40, 'f')
        seam[:, 175:] = 145
        band = seam.copy()
        band[:, 209:] = 40
        ridges = np.full_like(seam, 80)
        for x in range(-150, 360, 27):
            cv.line(ridges, (x, 0), (x+152, 383), 150, 5)
        for image in (seam, band, ridges, pattern(-17, inner=31), np.full_like(seam, np.nan)):
            self.assertFalse(edges.scan(image)['candidates'])

    def test_no_imaginary_corner_or_duplicate_edge(self):
        shape = np.array([[[0, 0], [0, 120]], [[0, 0], [60, 0]], [[0, 120], [110, 120]],
                          [[40, 35], [40, 89]], [[70, 35], [70, 89]]], float)
        self.assertEqual(len(list(edges.proposals(shape))), 1)
        for i, change in [(1, [25, 0]), (4, [-26, 0]), (4, [42, 0]), (4, [0, 65])]:
            test = shape.copy()
            test[i] += change
            self.assertFalse(list(edges.proposals(test)))
        # A short crossbar that reaches just one side cannot promote the pair.
        partial = np.concatenate((shape, [[[40, 89], [53, 89]]]))
        self.assertEqual([len(s) for _, _, s in edges.proposals(partial)], [5])

    def test_asymmetric_frame_and_short_companion(self):
        shape = np.array([[[0, 0], [0, 180]], [[0, 0], [82, 0]], [[0, 180], [150, 180]],
                          [[68, 54], [68, 93]], [[69, 111], [69, 131]], [[106, 76], [106, 96]],
                          [[69, 131], [82, 131]]], float)
        self.assertEqual([len(s) for _, _, s in edges.proposals(shape)], [5])
        # A proposed bridge does not replace the independently tested pair.
        full = np.concatenate((shape, [[[68, 93], [106, 96]]]))
        self.assertEqual([len(s) for _, _, s in edges.proposals(full)], [5, 6])

    def test_stale_inputs_and_review_gate(self):
        with self.assertRaises(ValueError):
            edges.report(dict(records=[], payload_sha256='wrong'))
        with patch('tools.visual_review.validate', side_effect=ValueError('unsealed')), \
                patch.object(edges, 'scan', side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, 'unsealed'):
                edges.replay('legacy', pilot=True)

    def test_fixed_injection_on_held_out_terrain(self):
        from tools.edge_trial import load_strip
        from tools.pyramid_survey import metric
        panel = edges.read(edges.ROOT/'atlas/registered.json')
        tile = next(x['tile'] for x in panel if x['id'] == 'PIA00147')
        raw = load_strip(edges.ROOT/'atlas/tiles'/(tile['stem']+'.png'), tile)
        raster = metric(raw, tile)
        y, x = np.array(raster.shape)//2
        background = raster[y-256:y+256, x-256:x+256]
        # Fixed high-contrast positive control, no search for a convenient site.
        trial = .75*pattern(24) + .25*background
        candidates = edges.scan(trial, background)['candidates']
        self.assertTrue(any(c['kind'] == 'innerU' and
                            np.linalg.norm(np.array(c['centre'])-256) <= 12
                            and min(c['opposite']) < .60 for c in candidates))

    def test_registered_comparison(self):
        panel = edges.replay('legacy', pilot=True)
        self.assertEqual(len(panel['views']), 7)
        self.assertEqual(panel['addedAreaKm2'], 0)
        self.assertEqual(panel['digest'], edges.identity(panel['views']))
        self.assertIn('PIA00084', [v['id'] for v in panel['views']])
        for v in panel['views']:
            self.assertLessEqual(len(v['candidates']), edges.LIMIT)
            print('Nested FMAP', v['id'], v['lines'], 'segments,', v['tested'], 'proposals,',
                  v['supported'], 'supported,', [c['kind'] for c in v['candidates']])
