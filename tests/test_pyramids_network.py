import json
import unittest

import numpy as np
from tools.network_trial import compare, controls, measure
from tools.radar_lines import TEST, TRAIN


class NetworkTrial(unittest.TestCase):
    def test_registered_comparisons(self):
        results = list(controls())
        self.assertEqual([r['id'] for r in results if r['look'] == 'Left'], list(TEST + TRAIN))
        paired = {'PIA00083', 'PIA00106'}
        self.assertEqual({r['id'] for r in results if r['look'] == 'Right'}, paired)
        for r in results:
            print('NETWORK_CONTROL', json.dumps(r), flush=True)
            self.assertGreater(r['eligible'], 0)
            for channel in ('bright', 'dark'):
                other = r[channel]['reverse']
                if r['id'] not in paired:
                    self.assertIsNone(other)
                elif other:
                    for key in ('fixed', 'minus16', 'plus16'):
                        self.assertLessEqual(other[key], other['eligible'])
                self.assertGreaterEqual(r[channel]['pixels'], r[channel]['junctions'])

    def test_reverse_missing_and_shift(self):
        a = np.full((96, 96), 90, dtype='f')
        a[16:81, 46:50] = 180
        a[46:50, 16:81] = 180
        report = list(measure('test', {'Left': a, 'Right': 255-a}, {'Left': 'a', 'Right': 'b'}))
        hit = dict(eligible=1, fixed=1, minus16=0, plus16=0)
        self.assertEqual(report[0]['bright']['reverse'], hit)
        self.assertEqual(report[1]['dark']['reverse'], hit)
        i = 48*96+48
        peer = dict(bright=dict(nodes=[]), dark=dict(nodes=[i+16]))
        self.assertEqual(compare([i], peer, a, a), dict(eligible=1, fixed=0, minus16=0, plus16=1))
        peer['dark']['nodes'] = []
        self.assertEqual(compare([i], peer, a, a)['fixed'], 0)
        a[48, 48-16] = np.nan
        self.assertIsNone(compare([i], peer, a, a))
        self.assertIsNone(compare([i], None, a, None))
