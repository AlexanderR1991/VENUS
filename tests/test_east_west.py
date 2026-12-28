"""Cross-check boundaries, exclusions, transforms and recomputation of the public record."""
import json
import unittest
from tools import east_west as ew

def read(path):
    return json.loads((ew.ROOT/path).read_text())

def disjoint(a,b):
    x,y,w,h=a
    i,j,k,l=b
    return x+w<=i or i+k<=x or y+h<=j or j+l<=y

class EastWest(unittest.TestCase):
    def test_locked_priors_and_new_footprints(self):
        old=read('research/holdout.json')
        atlas=read('atlas/registered.json')
        for s in old:
            self.assertEqual(ew.TARGETS[s['target']],tuple((p['angle'],p['km']) for p in s['fixed']))
        areas=[s['tile']['window'] for s in atlas]+[s['window'] for s in old]
        for strip in ew.plan():
            x,y,w,h=strip['window']
            self.assertTrue(all(disjoint(strip['window'],a) for a in areas))
            self.assertTrue(0<=x<x+w<=506928 and 0<=y<y+h<=230948)
            areas.append(strip['window'])

    def test_replay(self):
        measured=json.loads(json.dumps(ew.report(),allow_nan=False))
        self.assertEqual(measured,read('research/east-west/results.json'))
        self.assertEqual(len(measured['strips']),4)
        self.assertEqual([measured[k] for k in ('tested','excluded','primary','alternate','robust','radar_candidates')],[28,4,0,0,0,0])
        for s in measured['strips']:
            self.assertEqual(len(s['panels']),8)
            for p in s['panels']:
                self.assertTrue(s['south']<p['lat']<s['north'])
                self.assertTrue(s['west']<p['lon_e']<s['east'])
                if p['missing']:
                    self.assertNotIn('standard',p)
                    self.assertEqual(p['state'],'missing')
                    continue
                for mode in ('standard','alternate'):
                    outcomes=[max(a,c)<0 and min(b,d)>0
                              for a,b,c,d in p[mode]['correlations']]
                    self.assertEqual(outcomes,p[mode]['ok'])
                    self.assertEqual(all(outcomes),p[mode]['both'])
