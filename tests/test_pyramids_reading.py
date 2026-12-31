"""Independent geometric controls and replay against archived images."""
import unittest
import numpy as np
from tools import radar_reading as rr


class ReadRadar(unittest.TestCase):
    def setUp(self):
        y, x = np.indices((301, 301), dtype='f')-150
        self.step = .1
        self.origin = np.array([150., 150.])
        self.ramp = 128+65*np.tanh(y/3)
        self.local = 128+(self.ramp-128)*(np.abs(x) < 20)

    def test_change_view_without_recentering(self):
        for other, expected in [(self.ramp, 'same'), (255-self.ramp, 'swap'),
                                (self.ramp*0+80, 'weak'), (None, 'missing')]:
            e = rr.read_echo(self.ramp, other, self.step, self.origin)
            self.assertEqual(e['relation'], expected)
            self.assertEqual(e['here']['tails'], [True, True])
        e = rr.read_echo(self.local, self.local, self.step, self.origin)
        self.assertEqual(e['here']['tails'], [False, False])
        self.assertEqual((e['wins'], e['n']), (8, 8))
        shifted = np.roll(self.local, 40, axis=0)
        self.assertEqual(rr.read_echo(self.local, shifted, self.step, self.origin)['relation'], 'weak')

    def test_invalid_is_not_dark(self):
        gap = self.local.copy()
        gap[135:165] = np.nan
        self.assertIsNone(rr.read_echo(gap, self.local, self.step, self.origin))
        self.assertEqual(rr.read_echo(self.local, gap, self.step, self.origin)['relation'], 'missing')
        self.assertIsNone(rr.read_echo(self.local, None, self.step, [1, 150]))

    def test_real_partial_coverage(self):
        # The western third is blank. The original upper-right mark has measurements.
        a = rr.image('media/radar/views/bd9a5b1896ae34ff.svg')
        self.assertTrue(np.isnan(a[129,20]))
        self.assertTrue(np.isfinite(a[129,497]))

    def test_spatial_gate(self):
        hit = dict(w=1536, h=768, x=192, y=384, angles=[78,114], focus=[504,720], reverse=9)
        def check(x, y):
            return rr.registration(np.array([x, y]), [768,1536], [hit])
        self.assertEqual(check(249,215)['fields'], 0)
        self.assertIsNone(check(249,215)['reverse'])
        self.assertEqual(check(192,384)['reverse'], 9)
        self.assertEqual(check(576,384)['fields'], 0)
        self.assertEqual(check(528,720)['details'], 0)
        self.assertEqual(check(480,720)['details'], 1)

    def test_geology_and_controls_first(self):
        e = rr.read_echo(self.local, self.local, self.step, self.origin)
        evidence = dict(geology='mixed', place='support', reverse='support')
        def label():
            return rr.group('mark', 'test', evidence, e, [1, 1])
        self.assertEqual(label(), 'paired')
        evidence['geology'] = 'against'
        self.assertEqual(label(), 'terrain')
        evidence['geology'] = 'mixed'
        e['n'] = 7
        self.assertEqual(label(), 'open')

    def test_replay(self):
        doc = rr.build()
        print('Radar reading', doc['original'], doc['groups'])
        self.assertEqual(len(doc['rows']), sum(doc['groups'].values()))
        self.assertEqual(doc['rows']['68c56e152c6399af']['point'], [1010.,231.5])
        self.assertEqual(doc['rows']['7c262083c1af71c7']['box']['fields'], 0)
        self.assertEqual(doc['rows']['27d6549eb82efebe']['source'], 'dots')
        # Fixed comparison cases outside the three manually blue subjects.
        self.assertEqual(doc['rows']['96635d1dee262e09']['group'], 'background')
        self.assertEqual(doc['rows']['56ebe929add78935']['box']['reverse'], 0)
        self.assertIsNotNone(doc['rows']['bd9a5b1896ae34ff']['echo']['other'])
        self.assertIsNotNone(doc['rows']['ac59102a5c270979']['echo']['other'])
        self.assertEqual(doc['rows']['32381c5ca4589565']['group'], 'flow')
        import json
        for key in ('schema','groups','original'):
            print('READING', key, json.dumps(doc[key], separators=(',',':')))
        for key in ('regions','rows'):
            for identifier, item in doc[key].items():
                print('READING', key, identifier, json.dumps(item, separators=(',',':'), allow_nan=False))
