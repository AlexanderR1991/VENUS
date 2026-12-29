import json
import unittest

import numpy as np

from tools.radar_lines import (
    COUNT, FEATURES, LENGTHS, LINES, MODEL, STEP, TEST, TRAIN, detect, evaluate, examples,
    fit, injection, load, matched, output, score, separated,
)


class RadarLinesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads(MODEL.read_text(encoding='utf8'))
        cls.lines = json.loads(LINES.read_text(encoding='utf8'))
        cls.grids, cls.hashes = load()

    def test_regions_and_fit(self):
        self.assertFalse(set(TRAIN) & set(TEST))
        self.assertEqual(self.model['train'], list(TRAIN))
        self.assertEqual(self.model['test'], list(TEST))
        self.assertTrue({'PIA00242', 'PIA00218'} <= set(TEST))
        self.assertEqual(self.model['sources'], self.hashes)
        train = [examples(self.grids[k], k) for k in TRAIN]
        fitted = fit(*(np.concatenate([d[i] for d in train]) for i in (0, 1)))
        self.assertEqual(fitted['features'], list(FEATURES))
        np.testing.assert_allclose(fitted['weights'], self.model['weights'], atol=1e-7)
        self.assertEqual(evaluate(train, fitted), self.model['train_metrics'])
        test = [examples(self.grids[k], k) for k in TEST]
        self.assertEqual(evaluate(test, fitted), self.model['test_metrics'])
        self.assertEqual(self.model['test_metrics']['n'], COUNT * len(TEST))

    def test_registered_line_coordinates(self):
        self.assertEqual(set(self.lines), set(self.grids))
        for key, rows in self.lines.items():
            h, w = self.grids[key].shape
            self.assertLessEqual(len(rows), 7)
            previous = 1.
            for line in rows:
                self.assertEqual(set(line), {'x1', 'x2', 'y1', 'y2', 'km', 'deg', 'score'})
                self.assertTrue(self.model['threshold'] <= line['score'] <= previous)
                previous = line['score']
                for field in ('x1', 'y1', 'x2', 'y2'):
                    self.assertTrue(0 < line[field] < 1)
                east = (line['x2']-line['x1'])*w
                north = (line['y1']-line['y2'])*h
                self.assertAlmostEqual(line['km'], STEP*np.hypot(east, north), places=4)
                az = np.degrees(np.arctan2(east, north))
                self.assertAlmostEqual((az-line['deg']+90) % 180-90, 0, places=4)
                self.assertTrue(0 <= line['deg'] < 180)
                self.assertIn(round(line['km']/STEP), LENGTHS)

    def test_metric_projection_and_separation(self):
        base = (200+150j, 1j, 60, .9)
        line = output(base, (512, 768))
        self.assertAlmostEqual(line['x1'], 200.5/768)
        self.assertAlmostEqual(line['y1'], 120.5/512)
        self.assertEqual(line['deg'], 0)
        self.assertEqual(output((200+150j, 1, 60, .9), (512, 768))['deg'], 90)
        self.assertFalse(separated((207+200j, -1j, 60, .9), [base]))
        self.assertTrue(separated((400+150j, 1j, 60, .9), [base]))

    def test_no_forced_lines(self):
        self.assertEqual(detect(np.full((256, 384), 110., dtype='f'), self.model), [])
        self.assertTrue(np.all(score(np.zeros((3, len(FEATURES))), self.model) < .7))

    def test_match_geometry(self):
        self.assertTrue(matched([(100+100j, 1, 144, .9)], 100+100j, 1))
        self.assertFalse(matched([(100+104j, 1, 144, .9)], 100+100j, 1))
        self.assertFalse(matched([(100+100j, 1j, 144, .9)], 100+100j, 1))
        self.assertTrue(matched([(36+3j, -1, 72, .9)], 0j, 1))
        self.assertFalse(matched([(36.01+0j, 1, 72, .9)], 0j, 1))
        self.assertFalse(matched([(0j, 1, 71, .9)], 0j, 1))
        self.assertFalse(matched([(0j, np.exp(1j*np.deg2rad(3.01)), 144, .9)], 0j, 1))

    def test_match_projects_injection_centre_onto_detected_segment(self):
        u = np.exp(1j*np.deg2rad(3))
        # The detected centre is just 2 px off the injection axis, but the
        # injection centre is 5.14 px from the detected line.
        self.assertFalse(matched([(60-2j, u, 144, .9)], 0j, 1))
        # Conversely, a tilted segment can pass through the injection centre
        # even when its own midpoint is more than 3 px from the injection axis.
        for axis in (u, -u):
            self.assertTrue(matched([(60*u, axis, 144, .9)], 0j, 1))

    def test_injected_lines_and_controls(self):
        stored = self.model['injection_trials']
        self.assertEqual(set(stored), set(TEST))
        for key in TEST:
            with self.subTest(window=key):
                grid = self.grids[key]
                original = detect(grid, self.model)
                trials = injection(grid, original, self.model)
                self.assertEqual(trials, stored[key])
                self.assertEqual([t['amplitude'] for t in trials], [85, -85])
                self.assertEqual([(t['before'], t['after']) for t in trials],
                                 [(False, True), (False, True)])


if __name__ == '__main__':
    unittest.main()
