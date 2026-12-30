"""Controls for the pre-registered B233-136 transfer and the angled gap experiment."""
import runpy
import unittest

import numpy as np

from tools import focus_overlap, survey_controls as sc, survey_grid as g


class Forecast136(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = runpy.run_path(str(g.SURVEY/'B233-136-check.py'))
        cls.doc = g.read(g.SURVEY/'B233-136-transfer.json')

    def test_registered_source(self):
        templates, provenance = self.module['references']()
        self.assertEqual(self.doc['references'], provenance)
        self.assertEqual(templates, self.doc['templates'])
        self.assertEqual(self.doc['primary'], 'V079-026-A4-135')
        for a in [135,132,138]:
            self.assertEqual(templates[f'V079-026-A4-{a}'],dict(angles=[99,a],km=[4.35,3.975]))
        self.assertEqual(self.doc['plan'],g.digest((g.SURVEY/'B233-136-plan.md').read_bytes()))
        self.assertEqual(self.doc['addedAreaKm2'],0)
        choice = g.read(g.SURVEY/'B233-136-selection.json')
        self.assertEqual(self.doc['selection'],g.identity(choice))
        self.assertEqual((choice['method'],choice['picks'][0]['job']),('planet-priority-v1','B233-136'))

    def test_complete_domain_and_missing(self):
        rows = self.doc['records']
        domain = {(r['id'],a+str(b)) for r in g.windows('B233-136') for a in 'AB' for b in range(1,5)}
        self.assertEqual(domain,{(r['id'],r['field']) for r in rows})
        self.assertEqual(len(rows),len(domain))
        self.assertNotIn('V079-026',{r['id'] for r in rows})
        for name, summary in self.doc['summary'].items():
            stats = sc.summarise(rows,name)
            self.assertEqual({k:summary[k] for k in stats},stats)
            self.assertEqual(stats['validViews']+stats['missingViews'],2*len(domain))
            for side in g.LOOKS:
                view = [r['views'][side][name] for r in rows if r['views'][side] is not None]
                self.assertEqual(summary['byLook'][side],self.module['counts'](view))
        self.assertEqual(self.doc['masks'],self.module['masks'](rows))

    def test_joint_controls_are_paired_at_the_same_field(self):
        angles = [135,132,138]
        passed = dict(joint=9,full=True,alternate=True)
        for mask in range(8):
            values = {}
            for i,angle in enumerate(angles):
                partial = [dict(passed,joint=8),dict(passed,alternate=False),dict(passed,full=False)][i]
                values[f'V079-026-A4-{angle}'] = passed if mask & (1<<i) else partial
            counts = self.module['masks']([dict(views=dict(Left=values,Right=None))])['byLook']
            self.assertEqual(counts['Left'],[int(j==mask) for j in range(8)])
            self.assertEqual(sum(counts['Right']),0)

    def test_old_horizontal_step_reproduced(self):
        result = self.module['gaps']()
        self.assertEqual(result,self.doc['synthetic'])
        prior = g.read(g.SURVEY/'B079-024-transfer.json')['synthetic']
        self.assertEqual(result['focus'],prior['focus'])
        self.assertEqual([dict(gapPx=r['gapPx'],shared=r['shared'][1:])
                          for r in result['cases'] if r['deg']==0],prior['cases'])

    def test_gap_geometry_and_ungapped_control(self):
        cut = self.module['cut']
        for angle in [0,30,60]:
            np.testing.assert_array_equal(cut(0,angle),cut(0,0))
            field = cut(8,angle)
            self.assertTrue((field[:,:192]==80).all())
            self.assertEqual(field[192,192],80)
            self.assertEqual(field[96,192],150)
            self.assertEqual(field[288,192],150)
        self.assertEqual(np.count_nonzero(cut(4,0)[:,192]==80),4)
        self.assertEqual(np.count_nonzero(cut(4,60)[:,192]==80),8)
        self.assertEqual(len(self.doc['synthetic']['cases']),18)

    def test_only_internal_seams(self):
        tiles = [r['id'] for r in g.windows('B233-136')]
        self.assertEqual([r['windows'] for r in self.doc['seams']['records']],
                         [tiles[i:i+2] for i in range(len(tiles)-1)])

    def test_distinct_detail_boards(self):
        focus_overlap.check('B233-136')
        details = g.read(g.SURVEY/'B233-136-focus.json')
        self.assertEqual(sum(len(r['fields']) for r in details['records']),details['summary']['boards'])
        self.assertEqual(len({(r['window'],r['look'],*r['focus']) for r in details['records']}),
                         details['summary']['distinct'])


class PairedContrast136(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = runpy.run_path(str(g.SURVEY/'B233-136-cross.py'))

    def test_constant_and_missing(self):
        z = np.full((257,257),50.)
        sample = self.module['sample']
        p = sample(dict(Left=z,Right=z),128,128)
        self.assertEqual(p['weaker'],[0]*3)
        self.assertEqual([q['weaker'] for q in p['controls']],[[0]*3]*8)
        self.assertIsNone(sample(dict(Left=z),128,128)['weaker'])
        self.assertIsNone(sample(dict(Left=z,Right=z),31,128)['weaker'])
        z[96,96] = np.nan
        self.assertIsNone(sample(dict(Left=z,Right=z),128,128)['weaker'])

    def test_strong_sector_and_weaker_look(self):
        a,b = (np.full((65,65),45.) for _ in range(2))
        centre = self.module['DISKS'][1]
        a[centre],b[centre] = 90,67
        b[self.module['ARCS'][0]] = 72
        p = self.module['pair'](dict(Left=a,Right=b),32,32)
        self.assertEqual(p['weaker'][1],22)
        self.assertEqual(p['looks']['Right']['minSectorDn'][1],-5)
        self.assertEqual(p['looks']['Left']['minSectorDn'][1],45)

    def test_all_marks_and_disjoint_references(self):
        d = g.read(g.SURVEY/'B233-136-cross.json')
        self.assertEqual(d['addedAreaKm2'],0)
        self.assertEqual(len(d['records']),10)
        cells = d['grid']['cells']
        valid = [q for q in cells if q['weaker'] is not None]
        self.assertEqual(d['grid']['valid'],len(valid))
        self.assertEqual(d['grid']['total'],len(cells))
        self.assertEqual(len(cells),len({(q['window'],q['x'],q['y']) for q in cells}))
        for r in d['records'].values():
            others = [q for q in valid if q['window'] != r['window'] or
                      max(abs(q['x']-r['x']),abs(q['y']-r['y'])) > 64]
            self.assertEqual(r['available'],len(others))
            self.assertEqual(len(r['controls']),8)
            if None in r['looks'].values():
                self.assertIsNone(r['weaker'])
                self.assertIsNone(r['atLeast'])
            else:
                for i in range(len(d['radii'])):
                    lo = min(v['dn'][i] for v in r['looks'].values())
                    self.assertEqual(r['weaker'][i],lo)
                    self.assertEqual(r['atLeast'][i],sum(q['weaker'][i]>=lo for q in others))
