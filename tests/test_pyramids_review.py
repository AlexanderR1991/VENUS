"""Cross-system hand-off, replay, evidence and recovery safeguards."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import survey, survey_review as review
from tools.survey_grid import ROOT, identity, read
from tools.survey_transfer import scan


class HandOff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = review.method()
        cls.files = survey.products()[0]
        cls.groups = survey.batches(cls.files)
        cls.legacy = read(review.path_for('legacy', cls.spec))

    def test_status_matches_provenance(self):
        state = read(review.STATUS)
        self.assertEqual(state, json.loads(review.index(self.groups)[review.STATUS]))
        self.assertEqual(state['addedAreaKm2'], 0)
        self.assertEqual(state['summary'], {k: v for k, v in read(survey.ATLAS/'scan-progress.json')['review'].items()
                                           if k != 'epoch'})
        total = state['summary']
        self.assertEqual(sum(total['reverseJoint0to9'])+total['reverseMissing'], total['nine'])
        self.assertLessEqual(total['reverseNineFields'], total['reverseNine'])
        self.assertEqual(total['windows'], sum(map(len, self.groups.values())))
        self.assertTrue(all((ROOT/state[k]).is_file() for k in ('protocol','examples','coverage')))
        self.assertEqual(state['epoch'], identity(self.spec))

    def test_maxwell_raw_replay_and_missing_look(self):
        row = next(r for r in self.groups['legacy'] if r['id'] == 'PIA00149')
        got = scan(row)
        self.assertIsNone(got['Right'])
        a3, = got['Left']['directions']['hits']
        self.assertEqual((a3['field'], a3['joint'], a3['opposite']), ('A3', 9, None))
        self.assertEqual([x['joint'] for x in a3['neighbours'].values()], [0]*7)
        saved = next(r for r in self.legacy['records'] if r['id'] == row['id'])
        self.assertEqual(got['Left']['directions'], saved['views']['Left']['directions'])

    def test_provenance_and_missing_look_cannot_be_forged_by_rehashing(self):
        for edit in [lambda r: r['sha256'].update(Left='0'*64),
                     lambda r: r['views']['Left']['directions']['hits'][0].update(
                         opposite=dict(joint=0, full=False, alternate=False)),
                     lambda r: r['views']['Left']['shapes'].update(standardTests=0),
                     lambda r: r['views']['Left']['directions']['hits'][0]['neighbours'].pop('B1')]:
            data = deepcopy(self.legacy)
            edit(next(r for r in data['records'] if r['id'] == 'PIA00149'))
            data['payload_sha256'] = identity(data['records'])
            with self.assertRaises(ValueError):
                review.validate(data, 'legacy', self.groups['legacy'], self.spec)

    def test_old_channel_version_reopens_review_without_recounting_area(self):
        changed = dict(self.spec, modules=dict(self.spec['modules'], survey_contours='new'))
        self.assertNotEqual(review.path_for('legacy', changed), review.path_for('legacy', self.spec))
        with patch.object(review, 'method', return_value=changed):
            self.assertEqual(next(survey.queue(self.files, 0, 1)), 'legacy')
            with self.assertRaisesRegex(ValueError, 'Missing review'):
                review.index(self.groups)

    def test_resume_before_new_and_worker_partition(self):
        key = 'B078-200'
        original = review.path_for
        with tempfile.TemporaryDirectory() as d:
            def path(k, v):
                return Path(d)/'missing' if k == key else original(k, v)
            with patch.object(review, 'path_for', side_effect=path):
                self.assertEqual(next(survey.queue(self.files, 0, 1)), key)
                self.assertEqual(sum(next(survey.queue(self.files, i, 3)) == key for i in range(3)), 1)
        plan = survey.task(key, survey.version())
        self.assertIn('survey work --id '+key, plan['run'])
        self.assertIn('review --id '+key, plan['check'])
        self.assertEqual(plan['reviewEpoch'], identity(self.spec))
