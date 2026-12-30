"""One fixed opposite comparison per set of supporting peaks, before display limits."""
import runpy
import unittest

import numpy as np
from scipy.ndimage import maximum_filter

from tools import predict as p, survey_grid as g

probe = runpy.run_path(str(g.SURVEY/'B298-016-controls.py'))


def masks(points, holes=()):
    peaks = np.zeros((48, 48), bool)
    valid = np.ones_like(peaks)
    for x, y in points:
        peaks[y, x] = True
    for x, y in holes:
        valid[y, x] = False
    return peaks, maximum_filter(peaks, size=3, mode='constant'), valid


class GridGroups(unittest.TestCase):
    def setUp(self):
        self.target = {(x, y) for x in (10, 16, 22) for y in (10, 16, 22)}
        self.shifted = {(x+1, y) for x, y in self.target}

    def test_exact_support_set_and_strongest_pose(self):
        t = self.target
        extra = (t-{(10, 10)}) | {(9, 10), (11, 10)}
        cases = [dict(score=9, peaks=t, targets=self.shifted),
                 dict(score=8, peaks=t, targets=t),
                 dict(score=9, peaks=extra, targets=t),
                 dict(score=9, peaks=t, targets=t)]
        peer = dict(bright=masks(self.shifted), dark=masks(t))
        rows = probe['groups'](cases, peer, 'bright')
        self.assertEqual(probe['totals'](rows),
                         dict(poses=3, groups=2, missing=0, sameEight=2, invertedEight=2))
        self.assertEqual([m['exact'] for m in rows[0]['poses']], [9, 0])
        self.assertEqual(rows[0]['opposite'], dict(same=9, inverted=9, exactSame=0, exactInverted=9))
        self.assertEqual(len(rows[1]['peaks']), 10)
        self.assertEqual(probe['totals']([])['groups'], 0)

    def test_missing_for_chosen_pose_never_replaced(self):
        a = self.target
        b = self.shifted
        cases = [dict(score=9, peaks=a, targets=b), dict(score=9, peaks=a, targets=a)]
        peer = {k: masks(b, [(10, 16)]) for k in p.POLARITIES}
        self.assertEqual(probe['fixed'](list(b), peer, 'dark')['same'], 9)
        for other in (peer, None):
            groups = probe['groups'](cases, other, 'dark')
            self.assertEqual(len(groups), 1)
            self.assertIsNone(groups[0]['opposite'])
            self.assertEqual(probe['totals'](groups)['missing'], 1)

    def test_shifted_rows_ties_and_inversion(self):
        previous = probe['previous']
        for sign in (-1, 0, 1):
            item = dict(start=[10, 10], step=[6, 0], row=[0, 6], shift=[3, 0])
            t = probe['overlap']['coordinates'](item['start'], item['step'], item['row'], item['shift'], sign)
            common = {(x+(y == 16), y) for x, y in t}
            alt = {(x+(y != 22), y) for x, y in t}
            cases = [dict(score=9, peaks=common, targets=pts) for pts in (t, alt)]
            peer = dict(bright=masks([]), dark=masks(t))
            group, = probe['groups'](cases, peer, 'bright')
            self.assertEqual(group['poses'][0]['targets'], [list(x) for x in sorted(t)])
            self.assertEqual(group['opposite']['exactInverted'], 9)
            self.assertEqual(previous['recheck'](item, sign, peer, 'bright'),
                             {k: group['opposite'][k] for k in ('same', 'inverted')})

    def test_registered_counts(self):
        doc = g.read(probe['TARGET'])
        src = g.read(p.path(doc['job'], p.method()))
        self.assertEqual(doc['forecast'], g.identity(src['views']))
        self.assertEqual(doc['source'], src['source'])
        self.assertEqual(doc['addedAreaKm2'], 0)
        for name, digest in doc['inputs'].items():
            self.assertEqual(digest, g.digest((g.SURVEY/name).read_bytes().replace(b'\r\n', b'\n')))
        for key in p.POLARITIES:
            for v, ref in zip(doc['views'], src['views'], strict=True):
                self.assertEqual((v['id'], v['look']), (ref['id'], ref['look']))
                probe['previous']['verify'](v[key], ref['lattice'][key], ref['opposite'][key])
                for arm, entries in v['groups'][key].items():
                    self.assertEqual(sum(len(e['poses']) for e in entries), v[key][arm]['complete'])
                    self.assertEqual(len(entries), len({tuple(map(tuple, e['peaks'])) for e in entries}))
                    for e in entries:
                        for pose in e['poses']:
                            self.assertEqual(len(pose['targets']), 9)
                            self.assertEqual(pose['exact'], sum(q in e['peaks'] for q in pose['targets']))
                            self.assertLessEqual(pose['exact'], e['poses'][0]['exact'])
            for arm in probe['ARMS']:
                entries = [e for v in doc['views'] for e in v['groups'][key][arm]]
                self.assertEqual(probe['totals'](entries), doc['grouped'][key][arm])
                self.assertEqual(doc['grouped'][key][arm]['poses'], doc['summary'][key][arm]['complete'])
