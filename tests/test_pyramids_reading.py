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

    def test_pair_boundary(self):
        pair = np.full((20, 40), 200., dtype="f")
        pair[:, 20:] = np.nan
        a, b = np.hsplit(rr.smooth_pair(pair), 2)
        np.testing.assert_allclose(a, 200., atol=.001)
        self.assertTrue(np.all(np.isnan(b)))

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
        bow = doc['rows']['d69b1071141008e5']
        self.assertEqual((bow['echo']['relation'], bow['fine']), ('swap', [-1, 1]))
        self.assertEqual(bow['echo']['width'], 1.2)
        self.assertEqual([bow['echo'][s]['profile'][6:11:4] for s in ('here', 'other')],
                         [[235, 120], [80, 146]])
        # Fixed comparison cases outside the three manually blue subjects.
        self.assertEqual(doc['rows']['96635d1dee262e09']['group'], 'background')
        self.assertEqual(doc['rows']['56ebe929add78935']['box']['reverse'], 0)
        self.assertIsNotNone(doc['rows']['bd9a5b1896ae34ff']['echo']['other'])
        self.assertIsNotNone(doc['rows']['ac59102a5c270979']['echo']['other'])
        self.assertEqual(doc['rows']['32381c5ca4589565']['group'], 'flow')
        self.assertEqual(doc['rows']['7c262083c1af71c7']['near'],
                         [2041,1846,1674,1958,1663,1586,1626,1539,1513])
        self.assertEqual(doc['rows']['bcbb4743750d10fc']['source'], 'span')
        self.assertEqual(doc, rr.read(rr.OUTPUT),
                         'Update radar context with python -m tools.radar_reading --write')

    def test_diagonal_and_brightness_shift(self):
        y, x = np.indices((301, 301), dtype='f')-150
        a = 125+48*np.tanh((y*.8660254-x*.5)/2)
        e = rr.read_echo(a, 236-a, self.step, self.origin)
        self.assertEqual(e['relation'], 'swap')
        self.assertTrue(all(e['here']['tails']))
        b = rr.read_echo(a, a+14, self.step, self.origin)
        self.assertEqual(b['relation'], 'same')

    def test_open_frame(self):
        a = np.full((301,301), 75, dtype='f')
        a[99:102,100:201] = 190
        a[100:201,199:202] = 190
        a[199:202,100:201] = 190
        sides = rr.perimeter(a, self.step, [[100,100],[200,100],[200,200],[100,200]])
        self.assertEqual(sides[3]['percent'], 0)
        self.assertTrue(all(s['percent'] > 95 for s in sides[:3]))
