"""Neither repeated scan may release a receipt until both passes agree."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import second_look as audit, survey, survey_review as review
from tools.survey_grid import read


class RecoveryCases:
    key = 'B079-008'

    @classmethod
    def setUpClass(cls):
        cls.batch = {cls.key: survey.batches(survey.products()[0])[cls.key]}
        cls.receipt = read(cls.path(cls.key, cls.stage.method()))

    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(self.stage, 'DIR', Path(folder)))
        self.enterContext(patch.object(review, 'restore'))
        pool = self.enterContext(patch.object(self.stage, 'ProcessPoolExecutor'))
        self.measure = pool.return_value.__enter__.return_value.map
        self.dest = self.path(self.key, self.stage.method())

    def test_interruption_keeps_task_pending_until_retry(self):
        self.measure.side_effect = [self.records, KeyboardInterrupt()]
        with self.assertRaises(KeyboardInterrupt):
            self.stage.replay(self.batch, 1, False, repeat=True)
        self.assertFalse(self.dest.exists())
        task = survey.assignment(self.key, self.batch, survey.version())
        self.assertEqual(task['action'], self.resume)
        if self.stage is audit:
            self.assertIn('--repeat', task['run'])

        self.measure.side_effect = [self.records, deepcopy(self.records)]
        self.stage.replay(self.batch, 1, False, repeat=True)
        self.assertEqual(read(self.dest), self.receipt)

    def test_disagreement_never_creates_or_overwrites_a_receipt(self):
        self.measure.side_effect = [self.records, self.changed]
        with self.assertRaisesRegex(ValueError, 'replay'):
            self.stage.replay(self.batch, 1, False, repeat=True)
        self.assertFalse(self.dest.exists())

        self.measure.side_effect = [self.records]
        self.stage.replay(self.batch, 1, False)
        before = self.dest.read_bytes()
        self.measure.side_effect = [self.changed, self.changed]
        with self.assertRaisesRegex(ValueError, 'replay'):
            self.stage.replay(self.batch, 1, False, repeat=True)
        self.assertEqual(self.dest.read_bytes(), before)

    def test_check_does_not_create_a_missing_receipt(self):
        with self.assertRaises(FileNotFoundError):
            self.stage.replay(self.batch, 1, False, check=True, repeat=True)
        self.measure.assert_not_called()
        self.assertFalse(self.dest.exists())

    def test_check_only_reads_an_existing_receipt(self):
        self.measure.side_effect = [self.records, self.records, self.records]
        self.stage.replay(self.batch, 1, False)
        with patch('tools.survey_worker.publish_local') as publish:
            self.stage.replay(self.batch, 1, False, check=True, repeat=True)
            publish.assert_not_called()
        self.assertEqual(self.measure.call_count, 3)


class SecondLookRecovery(RecoveryCases, unittest.TestCase):
    stage, path, resume = audit, staticmethod(audit.path), 'second-look'

    def setUp(self):
        super().setUp()
        self.records = self.receipt['records']
        self.changed = deepcopy(self.records)
        self.changed[0]['views']['Left']['items'][0]['detail']['score'] += 1


class NumericReviewRecovery(RecoveryCases, unittest.TestCase):
    stage, path, resume = review, staticmethod(review.path_for), 'resume'

    def setUp(self):
        super().setUp()
        self.records = [r['views'] for r in self.receipt['records']]
        self.changed = deepcopy(self.records)
        self.changed[0]['Left']['shapes']['best']['score'] += .01
