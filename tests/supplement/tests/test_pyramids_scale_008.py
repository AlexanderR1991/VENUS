"""Check both centre choices and preserve the original scale and control counts."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as g, visual_review as vr, survey, survey_review as sr


class TestScale008(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scale = runpy.run_path(str(g.SURVEY/'B079-008-scale.py'))
        cls.probe = cls.scale['probe']
        cls.rule = g.read(cls.probe['RULE'])
        cls.evidence = g.read(cls.scale['OUTPUT'])

    def test_isolated_pixel_and_missing_data(self):
        image = np.zeros((161, 161))
        image[80, 89] = 100
        sample = self.probe['sample']
        self.assertEqual(sample(image, 80, 80, self.rule, np.mean)['minimum'], 1)
        self.assertEqual(sample(image, 80, 80, self.rule, np.median)['minimum'], 0)
        self.assertIsNone(sample(image, 20, 80, self.rule, np.mean))
        image[80, 89] = np.nan
        self.assertIsNone(sample(image, 80, 80, self.rule, np.median))

    def test_small_and_large_ideal_rims_and_open_arcs(self):
        y, x = np.mgrid[-100:101, -100:101]
        d2 = x*x+y*y
        for factor in (1, .5):
            ring = ((d2 >= (7*factor)**2) & (d2 <= (12*factor)**2)).astype(float)
            for image, full in [(ring, True), (ring*(x > 0), False)]:
                tests = self.scale['measure'](image, [100, 100], self.rule)
                for test in tests:
                    expected = 'pass' if full and test['factor'] == factor else 'fail'
                    for key in ('mean', 'median'):
                        self.assertEqual(test[key]['outcome'], expected)
                        self.assertEqual(len(test[key]['controls']), 8)
        self.assertEqual(self.rule['radiiPx']['rimInclusive'], [7, 12])

    def test_a_sixty_degree_gap_can_still_pass(self):
        y, x = np.mgrid[-100:101, -100:101]
        d2 = x*x+y*y
        keep = (np.degrees(np.arctan2(y, x)) % 360) >= 60
        for factor in (1, .5):
            arc = (keep & (d2 >= (7*factor)**2) & (d2 <= (12*factor)**2)).astype(float)
            rule = self.scale['scaled'](self.rule, factor)
            for statistic in (np.mean, np.median):
                result = self.probe['compare'](arc, 100, 100, rule, statistic)
                self.assertEqual(result['outcome'], 'pass')
                self.assertLess(result['centre']['minimum'], 12)

    def test_two_centres_and_six_open_controls(self):
        groups = self.evidence['readings']
        for name, x in [('atlas', 409), ('second', 408)]:
            records = groups[name]
            self.assertEqual(records['2ba380e8']['centre'], [x, 366])
            controls = [r for key, r in records.items()
                        if key != '2ba380e8' and int(r['window'][-3:]) >= 8]
            self.assertEqual(len(controls), 3)
            for rec in controls+[records['2ba380e8']]:
                self.assertEqual([r['factor'] for r in rec['tests']], [1, .5, 2])
                for test in rec['tests']:
                    for key in ('mean', 'median'):
                        passes = rec is records['2ba380e8'] and test['factor'] == .5
                        self.assertEqual(test[key]['outcome'], 'pass' if passes else 'fail')
                        if rec is records['2ba380e8']:
                            self.assertEqual(test[key]['bits'], [('1' if passes else '0')*12]*2)

    def test_bounding_box_is_not_the_radius(self):
        rule = self.scale['scaled'](self.rule, .5)
        image = np.zeros((23, 23))
        image[11, 22] = 99
        sample = self.probe['sample']
        # The 11th pixel is outside the 10.5 px limit.
        result = sample(image, 11, 11, rule, np.mean)
        self.assertEqual(result['rotations'][0]['sectors'][0]['outer'], 0)
        self.assertIsNone(sample(image, 10, 11, rule, np.mean))

    def test_second_reading_separate_from_index(self):
        doc = g.read(g.SURVEY/'B079-008-second.json')
        job = doc['job']
        rows = survey.batches(survey.products()[0])[job]
        data = g.read(sr.path_for(job, sr.method()))
        vr.validate(doc, rows, data, vr.method(), verify_images=False)
        self.assertNotEqual(doc['digest'], g.read(vr.path(job, vr.method()))['digest'])
        self.assertEqual(self.evidence['second'], doc['digest'])
        self.assertEqual(self.evidence['addedAreaKm2'], 0)
        self.assertEqual(self.evidence['plan'], g.identity(g.read(g.SURVEY/'B079-008-arcs.json')))
        for record in doc['records']:
            for view in record['views'].values():
                code = view['sha256'][:8]
                if view['observation']['status'] == 'alarm':
                    path = g.ROOT/'site'/self.evidence['marks'][code]['image']
                    self.assertEqual(g.digest(path.read_bytes()), view['imageSHA256'])

    def test_baseline_and_distance_pairs(self):
        original = g.read(self.probe['OUTPUT'])
        self.assertEqual(self.evidence['baseline'], g.identity(original))
        for code, rec in original['records'].items():
            group = self.evidence['readings']['atlas'][code]
            self.assertEqual(group['centre'], rec['centre'])
            for name in ('mean', 'median'):
                self.assertEqual(group['tests'][0][name], self.scale['brief'](rec[name]))
        comparisons = self.evidence['distances']
        self.assertTrue(comparisons['exploratory'])
        self.assertEqual([[r['values'][k]['joint'] for k in ('0-0','1-0','0-1','1-1')]
                          for r in comparisons['records']], [[9,8,0,0],[0,0,9,9]])
