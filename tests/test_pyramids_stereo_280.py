"""The fixed stereo target must be the same marker the reader sees."""
import unittest
from unittest.mock import patch

from tools import planet_context as planet, survey_grid as g, survey_stereo as stereo
from tools import pyramid_layers


class StereoMarker(unittest.TestCase):
    def test_registered_hit_instead_of_best_miss(self):
        job = 'B166-280'
        key = 'V166-287'
        raw = g.read(g.receipt(job,g.version()))['records'][-1]['standard']['Left']
        self.assertEqual(raw['counts']['pyramid']['best']['score'], .57694)
        (marker, look, pose), = planet.template_poses(key, {'Left':raw})
        self.assertEqual((marker,look,pose['score']), (key,'Left',.65517))
        row = g.read(g.SURVEY/f'{job}-stereo.json')['records'][-1]
        self.assertEqual(row['pose'],pose)
        self.assertEqual(row['left']['central'],pose['score'])
        self.assertEqual(row['stereo']['central'],.13037)
        self.assertEqual((row['stereo']['tested'],row['stereo']['passed']),(25,0))
        data = g.read(g.SURVEY/f'{job}-hit.json')
        self.assertEqual((len(data['trials']),data['passed'],data['centres']),(54,1,1))
        origin = data['trials'][0]
        self.assertEqual(round(origin['score'],5), pose['score'])
        self.assertEqual(origin['stereo']['score'],.13045)
        for ref in data['images'].values():
            self.assertEqual(g.digest((g.ROOT/ref['source']).read_bytes()),ref['sha256'])

    def test_multiple_hits_and_nulls(self):
        a,b = (dict(kind='pyramid',score=x) for x in (.7,.8))
        miss = dict(score=.6)
        view = dict(hits=[dict(kind='grid')],counts=dict(pyramid=dict(best=miss)))
        poses = lambda: list(planet.template_poses('test',{'Left':view}))
        self.assertEqual(poses(),[('test','Left',miss)])
        view['counts']['pyramid']['best'] = None
        self.assertEqual(poses(),[])
        view['hits'].extend((a,b))
        self.assertEqual(poses(),[('test-L1','Left',a),('test-L2','Left',b)])

    def test_only_retained_exact_proposals_can_be_recovered(self):
        angles = [14.1304931640625]
        pose = dict(x=55.5,y=50.5,side_px=20,deg=14.13,via='interior',
                    **pyramid_layers.metrics([.7,.8,.9,.95,26]))
        def scan(left,observe):
            observe([(55.5,50.5,20,a,'interior') for a in angles], [[.7,.8,.9,.95,26]]*len(angles))
            return kept, dict(best=None)
        hit = dict(pose,kind='pyramid')
        with patch.object(stereo,'pyramid_scan',side_effect=scan):
            kept = [pose]
            self.assertEqual(stereo.recover_pose(None,hit)['deg'],angles[0])
            angles.append(angles[0])
            with self.assertRaises(ValueError):
                stereo.recover_pose(None,hit)
            angles.pop()
            kept.clear()
            with self.assertRaises(ValueError):
                stereo.recover_pose(None,hit)

    def test_grid_examples_and_all_three_positions(self):
        grids = g.read(g.ROOT/'site/media/radar/B166-280-grids.json')
        data = g.read(g.ROOT/'research/review/runs/predict/B166-280-cbab2038eba78373.json')
        self.assertEqual(grids['source'], data['digest'])
        for view in data['views']:
            fields = grids['fields'].get(view['id'],[])
            for sample, item in zip(fields,view['lattice']['dark']['examples'],strict=True):
                counts = [sum(bool(point[2]) for point in trial) for trial in sample['trials']]
                self.assertEqual(counts,[item['matches'],*(sum(item['rows'][:2])+c for c in item['controls'])])
                self.assertEqual(sum(p[2]==2 for p in sample['trials'][0]),item['exact'])
                self.assertEqual(sample['trials'][0][:6],sample['trials'][1][:6])
                self.assertEqual(sample['trials'][0][:6],sample['trials'][2][:6])
