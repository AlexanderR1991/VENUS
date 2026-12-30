"""Fixed block spacing, partial data and shared controls in B052-016."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as g, survey_review as review


class Track016(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = runpy.run_path(str(g.SURVEY/'B052-016-track.py'))
        cls.doc = g.read(g.SURVEY/'B052-016-track.json')

    def test_population_sd_gap_and_edge(self):
        sample = self.module['sample']
        z = np.full((50,49),70.)
        z[25:] = np.arange(49)
        r = sample(z,24,[12,37])
        self.assertEqual(r['sdDN'],[0.,round(200**.5,5)])
        self.assertEqual(r['deltaDN'],r['sdDN'][1])
        z[49,48] = np.nan
        gap = sample(z,24,[12,37])
        self.assertEqual(gap['valid'],[1225,1224])
        self.assertEqual(gap['sdDN'],[0.,None])
        self.assertIsNone(gap['deltaDN'])
        self.assertIsNone(sample(z,23,[12,37])['deltaDN'])

    def test_synthetic_fixed_phase_and_missing_control(self):
        z = np.full((768,4*1536),90.,dtype=np.float32)
        z[717:742,1536-24:1536+25] += np.arange(49)
        rows = self.module['sweep'](z)
        self.assertEqual([r['stripX'] for r in rows],list(range(87,6144,161)))
        self.assertEqual([r['stripX'] for r in rows if r.get('exceedsBoth')],[1536])
        z[729,1536-161] = np.nan
        rows = {r['stripX']:r for r in self.module['sweep'](z)}
        self.assertTrue(rows[1536]['crossesWindow'])
        self.assertIsNone(rows[1536]['exceedsBoth'])
        self.assertIsNone(rows[1536-322]['exceedsBoth'])
        self.assertFalse(rows[1536+322]['exceedsBoth'])

    def test_archived_windows_and_comparisons(self):
        d = self.doc
        self.assertEqual(d['source'],g.read(review.path_for(d['job'],review.method()))['payload_sha256'])
        self.assertEqual(d['second'],g.read(g.SURVEY/'B052-016-second.json')['digest'])
        self.assertEqual(d['addedAreaKm2'],0)
        self.assertIsNone(d['opposite'])
        self.assertEqual(d['rows'],[663,729])
        self.assertEqual(d['stepPx'],322)
        self.assertEqual(d['controlPx'],161)
        samples = {r['stripX']:r for r in d['samples']}
        self.assertEqual(len(samples),38)
        self.assertEqual([r['point'] for r in d['marks']],[[966,701],[1047,686],[491,718]])
        for u,r in samples.items():
            self.assertEqual(d['windows'].index(r['window'])*1536+r['x'],u)
            self.assertEqual(r['control'],(u-2502)%322!=0)
            self.assertEqual(r['deltaDN'] is None,min(r['valid'])<1225)
            if not r['control']:
                side = [samples.get(u+dx,{}).get('deltaDN') for dx in [-161,161]]
                expected = None if None in [*side,r['deltaDN']] else r['deltaDN']>max(side)
                self.assertEqual(r['exceedsBoth'],expected)
        summary = self.module['summary'](d['samples'])
        self.assertEqual(summary,d['summary'])
        self.assertEqual((summary['blocks']['valid'],summary['controls']['valid']),(13,17))
        self.assertEqual((summary['exceedsBoth'],summary['comparable']),(10,12))
        self.assertEqual([(r['window'],r['x']) for r in d['samples'] if r.get('exceedsBoth') is False],
                         [('V052-020',248),('V052-020',570)])
