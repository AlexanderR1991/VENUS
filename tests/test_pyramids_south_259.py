"""B259-160 controls that can be replayed offline."""
import json
from pathlib import Path
import runpy
import unittest

from tools import focus_overlap

JOB = 'B259-160'
SURVEY = Path(__file__).resolve().parents[1] / 'research' / 'survey'


def saved(name):
    return json.loads((SURVEY / f'{JOB}-{name}.json').read_text(encoding='utf-8'))


class SouthStrip(unittest.TestCase):
    def test_common_longitudes(self):
        data = saved('water')
        self.assertEqual(data['gelM'], [100, 310, 500, 700])
        self.assertEqual([data['summary'][k]['valid'] for k in ('probes', 'comparison', 'native')],
                         [72, 279, 4440])
        self.assertEqual(data['summary']['native']['wet'], [4250, 4440, 4440, 4440])
        sub = data['commonLongitude']
        self.assertEqual(sub['columns'], 256)
        north, south = sub['strips']
        self.assertEqual(north['firstRow']+north['rows'], south['firstRow'])
        self.assertEqual(north['boundsDeg']['south'], south['boundsDeg']['north'])
        for key in ('west', 'east'):
            self.assertEqual(north['boundsDeg'][key], south['boundsDeg'][key])
        for record, number in zip(sub['strips'], (190, 510), strict=True):
            self.assertEqual(record['valid'], record['rows']*sub['columns'])
            self.assertEqual(record['dry'], [number, 0, 0, 0])
            for i, mask in enumerate(('mask100', 'mask310')):
                values = ''.join(record[mask])
                self.assertEqual(len(values), record['valid'])
                self.assertNotIn('?', values)
                self.assertEqual(values.count('+'), record['dry'][i])
        self.assertEqual(data['addedAreaKm2'], 0)

    def test_template_centres_are_not_optimised_on_reverse(self):
        doc = saved('poses')
        self.assertEqual(doc['offsetsXY'][12], [0, 0])
        for item in doc['records']:
            self.assertEqual(item['source']['central'], item['best']['score'])
            for key in ('source', 'opposite'):
                check = item[key]
                valid = [s for s in check['scores'] if s is not None]
                self.assertEqual(check['central'], check['scores'][12])
                self.assertEqual(len(valid), check['tested'])
                self.assertEqual(sum(s >= .65 for s in valid), check['passed'])
        self.assertEqual(doc['addedAreaKm2'], 0)

    def test_southern_direction_pair(self):
        result = saved('direction')
        self.assertEqual(result['shifts'], dict(angles=[111, 75], km=[2.85, 2.625]))
        self.assertEqual(len(result['records']), 16)
        self.assertEqual(len({(v['window'], v['look']) for v in result['records']}), 16)
        for view in result['records']:
            self.assertEqual(set(view['fields']), {y+str(x) for y in 'AB' for x in range(1, 5)})
            for field in view['fields'].values():
                if field is not None:
                    self.assertIn(field['joint'], range(10))
        self.assertEqual(result['addedAreaKm2'], 0)

    def test_blind_marks_do_not_multiply_area(self):
        compare = runpy.run_path(str(SURVEY / f'{JOB}-readings.py'))['compare']
        readings = saved('readings')
        self.assertEqual(compare(), readings)
        self.assertEqual((readings['views'], readings['bothAlerts'], readings['overlappingAlerts']),
                         (16, 11, 6))
        focus_overlap.check(JOB)
        stats = saved('focus')['summary']
        self.assertEqual((stats['boards'], stats['distinct'], stats['intersecting']), (32, 30, 0))
        self.assertEqual(readings['addedAreaKm2'], 0)

    def test_rim_and_missing_intervals(self):
        import numpy as np
        helpers = runpy.run_path(str(SURVEY / f'{JOB}-seam.py'))
        mask = np.zeros((25, 9), dtype=bool)
        mask[:9, 0] = mask[9:19, 1] = True
        self.assertEqual(helpers['gaps'](mask, 768)['large'],
                         [dict(x=[1, 1], y=[777, 786], missing=10)])
        y, x = np.mgrid[-80:81, -80:81]
        radius = np.hypot(x/36, y/25)
        band = ((radius >= .8) & (radius < 1.2)).astype(float)
        self.assertEqual(helpers['rim'](band, 80, 80, 36, 25), [1.0]*12)
        d = saved('seam')
        self.assertEqual(d['intervals']['fmap'], d['intervals']['square'])
        self.assertEqual(d['intervals']['fmap']['fullStartSteps'], [467, 466])
        self.assertEqual([r['Right']['square']['missing'] for r in d['masks']], [4062, 0, 2120])
        for r in d['masks']:
            for key in ('fmap', 'square'):
                self.assertEqual(r['Left'][key]['missing'], 0)
        for record in d['arc']['sectors']:
            joint = [i for i in range(12) if min(record['left'][i], record['right'][i]) > 0]
            self.assertEqual(joint, record['positiveBoth'])
            self.assertLess(len(joint), 12)
        self.assertEqual(d['addedAreaKm2'], 0)

    def test_preregistered_sides(self):
        fourth = saved('four')
        for side, expected in [('Left', [20, 20, 21]), ('Right', [23, 23, 25])]:
            result = fourth['primary'][side]
            self.assertEqual(result['sides'], 2*fourth['summary'][side]['eligible'])
            self.assertEqual(result['atLeastTwo'], expected)
            self.assertEqual(result['full'][0], 0)
            self.assertEqual(result['beatsBoth'], expected[0] > max(expected[1:]))
            matched = saved('alignment')['matchedSides'][side]
            self.assertEqual(matched['fixed']['sides'], matched['adjusted']['sides'])
            self.assertFalse(matched['fixed']['beatsBoth'])

    def test_opposite_cell_pairs_are_in_different_places(self):
        import math
        doc = saved('transfer')
        a, b = doc['records']
        metres = doc['sampleM']*math.dist(a['centreXY'], b['centreXY'])
        self.assertAlmostEqual(metres, doc['separationM'], delta=.01)
        self.assertGreater(metres, 54000)
        for r, keep in ((a, False), (b, True)):
            self.assertEqual(r['pair']['unbridged'], keep)
            self.assertEqual(r['identicalEdgeWithoutClosing'], keep)
            self.assertFalse(r['pair']['reverse'])
            self.assertTrue(all(c['reverse']['iou'] == 0 for c in r['cells']))
        self.assertEqual(doc['addedAreaKm2'], 0)

    def test_compare_echo_on_the_same_eligible_fields(self):
        report = runpy.run_path(str(SURVEY / f'{JOB}-echo.py'))['report']
        data = saved('echo')
        self.assertEqual(report(), data)
        eligible = sum(v['shared'] for v in data['records'])
        self.assertEqual(eligible, 279)
        for key in ('fixed', 'east3'):
            self.assertEqual(sum(data['bothEligible'][key].values()), eligible)
        self.assertEqual(data['addedAreaKm2'], 0)
