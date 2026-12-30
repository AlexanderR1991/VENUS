"""Regression, held-out comparisons, missing coverage and deterministic hand-off."""
from copy import deepcopy
import unittest
from unittest.mock import patch

import numpy as np

from tools import second_look as audit, second_scan as scan, survey, survey_directions as old
from tools.survey_grid import identity, read
from tools.survey_review import method, path_for


class SecondLook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior = read(path_for('legacy', method()))
        cls.docs = read(audit.path('legacy', audit.method()))
        cls.original = {r['id']: r for r in cls.prior['records']}
        cls.maxwell = scan.grids(cls.original['PIA00149'])['Left']

    def test_one_pixel_axis_competitor(self):
        for dx in (0, -1, -8, 1):
            field = self.maxwell[:384, 768+dx:1152+dx]
            if dx < 0:
                self.assertIsNone(old.pair(field))
            hit = scan.candidate(field)
            self.assertEqual((hit['angles'], hit['km'], hit['joint']), ([81, 168], [4.95, 4.8], 9))
            self.assertEqual(old.fixed(field, hit), dict(joint=9, full=True, alternate=True))
        self.assertIsNone(scan.candidate(self.maxwell[:384, 776:1160]))

    def test_complete_replay_of_maxwell_and_comparison_locations(self):
        stored = {r['id']:deepcopy(r) for r in self.docs['records']}
        for key in ('PIA00149', 'PIA00242', 'PIA00218', 'PIA00205', 'PIA00201'):
            result = scan.measure(self.original[key])
            # Different OpenCV builds may round texture distances differently.
            for view in (stored[key], result):
                for v in view['views'].values():
                    for hit in v['items']:
                        if hit['kind'] == 'unusual':
                            hit.pop('distance', None)
            self.assertEqual(result, stored[key])
        hits = stored['PIA00149']['views']['Left']['items']
        self.assertEqual([(i['x'], i['y'], i['kind']) for i in hits
                          if i['kind'] in ('baseline', 'recovered')],
                         [(768, 0, 'baseline'), (1152, 384, 'recovered')])

    def test_gaps_and_valid_terminal_column(self):
        grid = np.ones((768, 1724))
        grid[:, -1] = 0
        starts = list(scan.windows(grid))
        self.assertEqual(len(set(starts)), len(starts))
        self.assertIn((1339, 192), starts)
        self.assertIn((192, 384), starts)
        self.assertIsNone(scan.part(grid, 1340, 0))
        self.assertEqual(list(scan.windows(grid[:383])), [])
        self.assertIsNone(scan.part(grid, 0, 0))  # zero contrast
        v = scan.inspect_view('example', grid[:383], None, {'hits':[], 'valid':0})
        self.assertEqual(v['items'], [])
        self.assertEqual(v['valid'], 0)

    def test_bad_evidence_even_with_new_digest(self):
        def a3(d):
            rec = next(r for r in d['records'] if r['id']=='PIA00149')
            return next(t for t in rec['views']['Left']['items'] if t['kind']=='baseline')
        for change in (lambda d: a3(d).update(kind='offset'),
                       lambda d: a3(d).update(opposite=dict(joint=0, full=False, alternate=False)),
                       lambda d: a3(d)['detail']['controls'].pop(),
                       lambda d: a3(d).update(x=1),
                       lambda d: d.update(source='stale')):
            bad = deepcopy(self.docs)
            change(bad)
            bad['digest'] = identity(bad['records'])
            with self.assertRaises(ValueError):
                audit.validate(bad, self.prior, audit.method())

    def test_version_reopens_job_and_preserves_area(self):
        files, state = survey.products()
        groups = survey.batches(files)
        self.assertEqual(state['secondLook']['epoch'], identity(audit.method()))
        summary = read(audit.INDEX)['summary']
        self.assertEqual(summary['addedAreaKm2'], 0)
        self.assertEqual(summary['stable'], summary['baseline']+summary['extra'])
        self.assertEqual(summary['baseline'], read(audit.review.STATUS)['summary']['nine'])
        self.assertEqual(summary['views'], read(audit.review.STATUS)['summary']['views'])
        self.assertEqual(read(audit.GALLERY)['summary'], summary)
        changed = dict(audit.method(), schema='alternate-test')
        with patch.object(audit, 'method', return_value=changed):
            key = next(survey.queue(files, 0, 1))
            self.assertEqual(key, 'legacy')
            self.assertEqual(survey.assignment(key, groups, survey.version())['action'], 'second-look')
            with self.assertRaisesRegex(ValueError, 'Missing second look'):
                audit.index(groups)
