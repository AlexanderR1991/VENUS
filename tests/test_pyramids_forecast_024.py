"""B079-024. Keep the forecast separate from measurements chosen in this strip."""
import runpy
import unittest
from collections import Counter

import numpy as np

from tools import focus_overlap, survey_controls as sc, survey_grid as g


class Forecast024(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = runpy.run_path(str(g.SURVEY/'B079-024-check.py'))
        cls.record = g.read(g.SURVEY/'B079-024-transfer.json')

    def test_registered_source_and_specification(self):
        r = self.record
        templates, source = self.module['forecast']()
        self.assertEqual(source, r['prediction'])
        self.assertEqual(source['window'], 'V079-021')
        self.assertEqual(source['field'], 'A4')
        self.assertEqual(templates, r['templates'])
        self.assertEqual(templates, {f'117-{a}':dict(angles=[117,a],km=[4.575,5.625])
                                     for a in [69,72,75]})
        self.assertEqual(r['plan'],g.digest(self.module['PLAN'].read_bytes()))
        self.assertEqual(r['addedAreaKm2'],0)
        self.assertNotIn(source['window'], {f['id'] for f in r['fields']})

    def test_mask_requires_both_filters_and_all_nine(self):
        full = dict(full=True,alternate=True,joint=9)
        fields = []
        for mask in range(8):
            row = {}
            for i,angle in enumerate([72,69,75]):
                rejected = [dict(full,full=False),dict(full,alternate=False),dict(full,joint=8)]
                row[f'117-{angle}'] = full if mask & (1<<i) else rejected[i]
            fields.append(dict(views=dict(Left=row,Right=None)))
        self.assertEqual(self.module['joint_outcomes'](fields)['byMask'],[1]*8)

    def test_every_field_has_the_same_three_controls_or_is_missing(self):
        r = self.record
        rows = r['fields']
        keys = {(w['id'],a+str(b)) for w in g.windows('B079-024')
                for a in 'AB' for b in range(1,5)}
        self.assertEqual({(v['id'],v['field']) for v in rows},keys)
        self.assertEqual(len(rows),len(keys))
        for row in rows:
            self.assertEqual(set(row['views']),{'Left','Right'})
            for view in row['views'].values():
                if view is not None:
                    self.assertEqual(set(view),set(r['templates']))
        self.assertEqual(self.module['joint_outcomes'](rows),r['joint'])
        for key in r['templates']:
            summary = sc.summarise(rows,key)
            self.assertEqual(summary,r['summary'][key])
            self.assertEqual(summary['validViews'],sum(r['joint']['byMask']))
            self.assertEqual(summary['validViews']+summary['missingViews'],128)
        self.assertEqual(r['contrasts'],self.module['previous']['contrasts'](rows,{'117-72':['117-69','117-75']}))

    def test_two_separate_edges_and_one_continuous_edge(self):
        exp = self.module['interruption']()
        self.assertEqual(self.record['synthetic'],exp)
        self.assertEqual([e['gapPx'] for e in exp['cases']],[0,2,4,8,16,32])
        for scale in range(3):
            self.assertEqual(exp['cases'][0]['shared'][scale][2],1)
            self.assertEqual(exp['cases'][-1]['shared'][scale][2],0)
        gap = np.ones((384,384),dtype=np.uint8)
        gap[192,192] = 0
        self.assertIsNone(focus_overlap.shared_rims(gap,exp['focus']))

    def test_all_boards_and_unions(self):
        focus_overlap.check('B079-024')
        proof = g.read(g.SURVEY/'B079-024-focus.json')
        positions = self.record['positions']
        self.assertEqual(proof['digest'],self.record['second'])
        self.assertEqual(proof['summary']['boards'],sum(p['boards'] for p in positions))
        self.assertEqual(proof['summary']['distinct'],sum(p['unique'] for p in positions))
        shared = Counter((r['window'],r['look'],r['cells']) for r in proof['overlaps'])
        self.assertEqual(shared,Counter((p['window'],p['look'],r['pixels']) for p in positions for r in p['overlaps']))
        for p in positions:
            mask = np.zeros((768,1536),dtype=bool)
            for record in p['patches']:
                x,y = record['focus']
                mask[y-24:y+24,x-24:x+24]=True
            self.assertEqual(int(mask.sum()),p['unionPixels'])

    def test_trace_fit_excludes_outer_strips_and_detects_a_break(self):
        fit = runpy.run_path(str(g.SURVEY/'B079-024-track.py'))['fit']
        z = np.full((768,1536),80.,dtype=float)
        columns = np.arange(1536)
        dx = columns-768
        ys = 386+np.rint(dx*(-18)/96).astype(int)
        for offset in range(-1,2):
            z[ys+offset,columns]=145
        model = fit(z,768,384)
        self.assertEqual((model['offset'],model['risePer96']), (2,-18))
        self.assertTrue(all(b['exceedsAll'] for b in model['blocks']))
        z[:,864:960] = 80
        z[:,960:1056] = np.nan
        result = fit(z,768,384)
        self.assertEqual((result['offset'],result['risePer96']), (2,-18))
        self.assertFalse(result['blocks'][4]['exceedsAll'])
        self.assertIsNone(result['blocks'][5]['exceedsAll'])
        self.assertEqual(model['medianDn'],result['medianDn'])

    def test_gap_is_not_counted_as_an_observation(self):
        trace = g.read(g.SURVEY/'B079-024-track.json')
        gap = trace['coverage']
        self.assertEqual(trace['addedAreaKm2'],0)
        self.assertEqual(gap['id'],'V079-029')
        self.assertEqual((gap['valid'],gap['missing']), (751167,428481))
        self.assertEqual(gap['valid']+gap['missing'],768*1536)
        self.assertGreater(gap['nearestMissingPx'],32)
        self.assertEqual(gap['local65'],65**2)
