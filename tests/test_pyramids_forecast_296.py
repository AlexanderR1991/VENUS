"""Controls for the pre-registered B187-296 transfer and the fixed ring experiment."""
import runpy
import unittest

import numpy as np

from tools import focus_overlap, survey_controls as sc, survey_grid as g


class Forecast296(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = runpy.run_path(str(g.SURVEY/'B187-296-check.py'))
        cls.doc = g.read(g.SURVEY/'B187-296-transfer.json')

    def test_registered_source(self):
        templates, provenance = self.module['references']()
        self.assertEqual(self.doc['references'], provenance)
        self.assertEqual(templates, self.doc['templates'])
        self.assertEqual(self.doc['primary'], 'V233-138-A2-75')
        for a in [75,72,78]:
            self.assertEqual(templates[f'V233-138-A2-{a}'],dict(angles=[144,a],km=[5.925,4.95]))
        self.assertEqual(self.doc['plan'],g.digest((g.SURVEY/'B187-296-plan.md').read_bytes()))
        self.assertEqual(self.doc['addedAreaKm2'],0)
        choice = g.read(g.SURVEY/'B187-296-selection.json')
        self.assertEqual(self.doc['selection'],g.identity(choice))
        self.assertEqual((choice['method'],choice['picks'][0]['job']),('planet-priority-v1','B187-296'))

    def test_complete_domain_and_missing(self):
        rows = self.doc['records']
        domain = {(r['id'],a+str(b)) for r in g.windows('B187-296') for a in 'AB' for b in range(1,5)}
        self.assertEqual(domain,{(r['id'],r['field']) for r in rows})
        self.assertEqual(len(rows),len(domain))
        self.assertNotIn('V233-138',{r['id'] for r in rows})
        for name, summary in self.doc['summary'].items():
            stats = sc.summarise(rows,name)
            self.assertEqual({k:summary[k] for k in stats},stats)
            self.assertEqual(stats['validViews']+stats['missingViews'],2*len(domain))
            for side in g.LOOKS:
                view = [r['views'][side][name] for r in rows if r['views'][side] is not None]
                self.assertEqual(summary['byLook'][side],self.module['counts'](view))
        self.assertEqual(self.doc['masks'],self.module['masks'](rows))

    def test_joint_controls_are_paired_at_the_same_field(self):
        angles = [75,72,78]
        passed = dict(joint=9,full=True,alternate=True)
        for mask in range(8):
            values = {}
            for i,angle in enumerate(angles):
                partial = [dict(passed,joint=8),dict(passed,alternate=False),dict(passed,full=False)][i]
                values[f'V233-138-A2-{angle}'] = passed if mask & (1<<i) else partial
            counts = self.module['masks']([dict(views=dict(Left=values,Right=None))])['byLook']
            self.assertEqual(counts['Left'],[int(j==mask) for j in range(8)])
            self.assertEqual(sum(counts['Right']),0)

    def test_only_internal_seams(self):
        tiles = [r['id'] for r in g.windows('B187-296')]
        self.assertEqual([r['windows'] for r in self.doc['seams']['records']],
                         [tiles[i:i+2] for i in range(len(tiles)-1)])

    def test_distinct_detail_boards(self):
        focus_overlap.check('B187-296')
        details = g.read(g.SURVEY/'B187-296-focus.json')
        self.assertEqual(sum(len(r['fields']) for r in details['records']),details['summary']['boards'])
        self.assertEqual(len({(r['window'],r['look'],*r['focus']) for r in details['records']}),
                         details['summary']['distinct'])


class PairedContrast296(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = runpy.run_path(str(g.SURVEY/'B187-296-cross.py'))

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

    def test_limits_and_precedence(self):
        passes = self.module['passes']
        self.assertTrue(passes(dict(dn=[18],minSectorDn=[1]),0))
        self.assertFalse(passes(dict(dn=[18],minSectorDn=[0]),0))
        self.assertFalse(passes(dict(dn=[17.99],minSectorDn=[3]),0))
        self.assertFalse(passes(None,0))
        winner = self.module['winner']
        a = dict(window='A',x=32,y=32,looks=dict(Left=dict(dn=[0,24,0]),Right=None),weaker=None)
        b = dict(window='B',x=32,y=32,looks=dict(Left=dict(dn=[0,20,0]),Right=dict(dn=[0,3,0])),
                 weaker=[0,3,0])
        self.assertEqual(winner([a])['score'],24)
        self.assertFalse(winner([a])['paired'])
        self.assertEqual(winner([a,b,dict(b,x=97)])['x'],32)
        self.assertEqual(winner([a,b])['score'],3)
        self.assertIsNone(winner([]))

    def test_archive_and_grid(self):
        d = g.read(g.SURVEY/'B187-296-cross.json')
        self.assertEqual(d['addedAreaKm2'],0)
        self.assertEqual(d['plan'],g.digest((g.SURVEY/'B187-296-plan.md').read_bytes()))
        self.assertEqual(d['control']['visual'],g.read(g.SURVEY/'B233-136-third.json')['digest'])
        self.assertEqual([d['thresholdDn'],d['primaryRadius'],d['ring'],d['radii']],[18,12,[24,32],[8,12,16]])
        for key in ('target','control'):
            doc = d[key]
            self.assertEqual(doc['exploratory'],key == 'control')
            cells = doc['grid']['cells']
            source = g.read(g.receipt(doc['job'],g.version()))
            expected = []
            for r in source['records']:
                h,w = r['standard']['shape']
                expected.extend([r['tile']['id'],x,y] for y in range(32,h-32,65) for x in range(32,w-32,65))
            self.assertEqual(expected,[q[:3] for q in cells])
            self.assertEqual(doc['grid']['total'],len(cells))
            both = [q for q in cells if q[3] is not None and q[4] is not None]
            counts = doc['grid']['both']
            self.assertEqual(counts['valid'],len(both))
            for i in range(3):
                high = [q for q in both if min(q[3][0][i],q[4][0][i])>=18]
                self.assertEqual(counts['above'][i],len(high))
                self.assertEqual(counts['strict'][i],sum(min(q[3][1][i],q[4][1][i])>0 for q in high))
            for m in doc['records'].values():
                outside = [q for q in both if q[0]!=m['window'] or max(abs(q[1]-m['x']),abs(q[2]-m['y']))>=65]
                self.assertEqual(len(outside),m['available'])
                if m['weaker'] is None:
                    self.assertIsNone(m['atLeast'])
                else:
                    for i,value in enumerate(m['weaker']):
                        self.assertEqual(m['atLeast'][i],sum(min(q[3][0][i],q[4][0][i])>=value for q in outside))
        for code in ('860b8906','73ccc429'):
            mark = d['control']['records'][code]
            self.assertEqual(mark['available'],562)
            self.assertEqual(mark['atLeast'],[0]*3)


class MissingRectangle296(unittest.TestCase):
    def test_only_connected_missing_pixels(self):
        describe = runpy.run_path(str(g.SURVEY/'B187-296-marks.py'))['describe']
        a = np.zeros((10,12),dtype=float)
        b = a.copy()
        a[1:4,3:9] = np.nan
        a[4,9] = np.nan
        b[1,3] = np.nan
        d = describe(a,b,(4,2))
        self.assertEqual(d['box'],[3,1,6,3])
        self.assertEqual(d['missing'],18)
        self.assertEqual(d['totalMissing'],19)
        self.assertEqual(d['measuredOpposite'],17)
        with self.assertRaises(ValueError):
            describe(a,b,(1,1))
        with self.assertRaises(ValueError):
            describe(a,b[:5],(4,2))


class LooseSide296(unittest.TestCase):
    def test_registered_diagonal_and_joint_rule(self):
        proof = g.read(g.SURVEY/'B187-296-rotation.json')
        source = g.read(g.ROOT/'research/review/runs/B187-296-3361b4008074b2fa.json')
        self.assertEqual(proof['review'],source['payload_sha256'])
        row, = (r for r in source['records'] if r['id']==proof['window'])
        hit = row['views'][proof['look']]['shapes']['sidelook']['best']
        self.assertAlmostEqual(round(proof['pose'][3]+135,3)%180,hit['split_deg'])
        self.assertEqual(len(proof['trials']),27)
        self.assertEqual(len({(q['dx'],q['dy'],q['turn']) for q in proof['trials']}),27)
        centre, = (q for q in proof['trials'] if q['dx']==q['dy']==q['turn']==0)
        first = centre['looks'][proof['look']]
        self.assertEqual(first['score'],hit['score'])
        self.assertEqual(first['seams'],hit['side_seams'])
        self.assertTrue(first['loose'])
        self.assertFalse(first['strict'])
        self.assertEqual(proof['addedAreaKm2'],0)


class StereoPose296(unittest.TestCase):
    def test_only_one_step_with_identical_measurements(self):
        module = runpy.run_path(str(g.SURVEY/'B187-296-stereo.py'))
        repeat = module['repeat_pose']
        data = np.full((100,100),70,dtype=np.uint8)
        row = g.read(g.SURVEY/'B187-296-left-stereo.json')['records'][6]
        self.assertEqual(row['id'],'V187-302')
        original = dict(row['evaluatedPose'],x=50,y=50)
        fixed = module['stereo'].check(module['square_pixels'](data,100),original,0)
        saved = dict(id=row['id'],evaluatedPose=original,left=fixed,stereo=fixed)
        angle = np.float32(original['deg'])
        shift = float(np.nextafter(angle,np.float32(90)))
        new = dict(saved,evaluatedPose=dict(original,deg=shift))
        for bad in [dict(new,evaluatedPose=dict(original,deg=float(angle+2*np.spacing(angle)))),
                    dict(new,evaluatedPose=dict(original,x=51,deg=shift)),
                    dict(new,stereo=dict(fixed,central=-1))]:
            with self.assertRaises(ValueError):
                repeat(bad,saved,data,data,100)
        repeat(new,saved,data,data,100)
        self.assertEqual(new,saved)
