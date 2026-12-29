"""Verify the frozen B078-208 control experiment without downloading its images."""
import unittest

from tools import survey_controls as controls
from tools import survey_stereo as stereo
from tools.survey_grid import ROOT, SURVEY, read


class FixedComparisons(unittest.TestCase):
    def test_exact_frozen_parameters(self):
        patterns = controls.patterns()
        self.assertEqual(patterns['PIA00149-A3'],
                         dict(look='Left', angles=[81, 168], km=[4.95, 4.8]))
        self.assertEqual(patterns['A27-B3'],
                         dict(look='Right', angles=[168, 42], km=[5.925, 5.625]))

    def test_both_requires_same_field_and_filters(self):
        good = {'pair': dict(joint=9, full=True, alternate=True)}
        weak = {'pair': dict(joint=9, full=True, alternate=False)}
        rows = [dict(views=dict(Left=a, Right=b)) for a, b in
                [(good, None), (None, good), (weak, good), (good, good)]]
        total = controls.summarise(rows, 'pair')
        self.assertEqual((total['strictViews'], total['validViews'], total['missingViews']), (5, 6, 2))
        self.assertEqual((total['strictBoth'], total['comparableFields']), (1, 2))

    def test_controls_match_both_input_receipts(self):
        data = read(SURVEY/'B078-208-controls.json')
        source = data['seams']['sourceWindows']
        expected = [read(SURVEY/'runs'/f'B078-{i}-8ebeed49bc341d49.json') for i in (200, 208)]
        self.assertEqual(source, [expected[0]['records'][-1]['tile']] +
                         [r['tile'] for r in expected[1]['records']])
        self.assertEqual([r['windows'] for r in data['seams']['records']],
                         [[a['id'], b['id']] for a, b in zip(source, source[1:])])
        self.assertEqual([(r['id'], r['field']) for r in data['records']],
                         [(tile['id'], letter+str(i)) for tile in source[1:]
                          for letter in 'AB' for i in range(1, 5)])
        self.assertEqual(data['templates'], controls.patterns())
        for key in data['templates']:
            s = controls.summarise(data['records'], key)
            self.assertEqual(s, data['summary'][key])
            self.assertEqual((s['validViews'], s['missingViews'], s['comparableFields']), (64, 64, 0))
        self.assertEqual(data['summary']['PIA00149-A3']['joint0to9'], [63, 1]+[0]*8)
        self.assertEqual(data['summary']['A27-B3']['joint0to9'], [60, 1, 1, 0, 0, 1, 1, 0, 0, 0])

    def test_stereo_rechecks_only_registered_poses(self):
        reference = read(SURVEY/'runs/B078-208-8ebeed49bc341d49.json')
        review = read(ROOT/'research/review/runs/B078-208-3361b4008074b2fa.json')
        extra = read(SURVEY/'B078-208-stereo.json')
        self.assertEqual(extra['survey'], reference['payload_sha256'])
        self.assertEqual(extra['review'], review['payload_sha256'])
        self.assertEqual(extra['addedAreaKm2'], 0)
        tiles = [r['tile'] for r in reference['records']]
        self.assertEqual(extra['window'], stereo.stereo_extent(tiles))
        self.assertEqual(extra['window'], [424528, 50140, 16328, 768])
        for r, old, measured in zip(extra['records'], reference['records'], review['records'], strict=True):
            self.assertEqual(r['id'], old['tile']['id'])
            self.assertEqual(r['pose'], old['standard']['Left']['counts']['pyramid']['best'])
            self.assertEqual(r['pose']['score'], r['left']['central'])
            self.assertEqual(r['left']['tested'], 25)
            self.assertEqual(r['left']['passed'], 0)
            self.assertEqual(r['stereo']['central'], r['stereo']['scores'][12])
            if not r['valid']:
                self.assertEqual(r['stereo']['scores'], [None]*25)
            hits = measured['views']['Left']['directions']['hits']
            self.assertEqual([(d['angles'], d['km'], d['field']) for d in r['directions']],
                             [(d['angles'], d['km'], d['field']) for d in hits])

    def test_atlas_retains_missing_vs_zero(self):
        points = {p["id"]: p for p in read(ROOT/'site/media/radar/context.json')["pyramid"]}
        for number in range(208, 216):
            p = points[f'V078-{number}']
            self.assertIsNone(p['opposite'])
            self.assertIsNone(p['pair'])
            s = p['stereo']
            self.assertEqual(s['source'], 'survey/B078-208-stereo.json')
            if number in (208, 209, 215):
                self.assertEqual((s['central'], s['tested'], s['maximum']), (None, 0, None))
            else:
                self.assertEqual((s['central'], s['tested']), (0.0, 25))
                self.assertLess(s['maximum'], 0.65)
        self.assertEqual(points['V078-211']['stereo']['maximum'], 0.08995)
