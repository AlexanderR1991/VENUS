"""Verify that read-only planning keeps unfinished exports ahead of new ground."""
from contextlib import redirect_stdout
from io import StringIO
import json
import sys
import unittest
from unittest.mock import patch

from tools import atlas_priority, image_catalogue, survey, view_previews, visual_priority


class HandoffTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, cls.state = survey.products()
        cls.groups = survey.batches(cls.files)

    def cli(self, *args):
        output = StringIO()
        with patch.object(sys, 'argv', ['survey', *args]), redirect_stdout(output):
            survey.main()
        return json.loads(output.getvalue())

    def test_unstaged_index_blocks_even_explicit_work_and_recommendations(self):
        files = dict(self.files)
        files[survey.STATUS] += ' '
        job = next(survey.next_jobs(self.groups))
        with patch.object(survey, 'products', return_value=(files, self.state)), \
                patch.object(survey, 'reserve', side_effect=AssertionError), \
                patch.object(survey.review, 'index', return_value={}), \
                patch.object(survey.second, 'index', return_value={}):
            task = self.cli('next')
            self.assertEqual((task['action'], task['job']), ('stage', None))
            self.assertEqual(task['run'], 'python -m tools.survey stage')
            self.assertEqual(self.cli('work', '--id', job, '--download'), task)
            self.assertEqual(self.cli('status')['canonicalPlan']['next'], task)
            plan = visual_priority.recommend()
            self.assertEqual((plan['action'], plan['picks']), ('stage', []))
            with self.assertRaisesRegex(ValueError, 'Stale index'):
                self.cli('check')

    def test_missing_geological_review_precedes_gallery(self):
        with patch.object(atlas_priority, 'pending', return_value={'visual:example': 'input'}), \
                patch.object(image_catalogue, 'files', side_effect=AssertionError):
            task = survey.export_task(self.files, self.state, self.groups)
        self.assertEqual(task['action'], 'priority')
        self.assertEqual(task['run'], 'python -m tools.atlas_priority --pending')

    def test_missing_preview_or_outdated_gallery_needs_build(self):
        with patch.object(view_previews, 'ensure', side_effect=view_previews.MissingPreview('preview')):
            task = survey.export_task(self.files, self.state, self.groups)
        self.assertEqual(task['run'], 'python -m tools.survey build')
        with patch.object(image_catalogue, 'files', return_value={image_catalogue.OUTPUT: 'outdated'}):
            task = survey.export_task(self.files, self.state, self.groups)
        self.assertFalse(task['atlasBuilt'])
        self.assertIn('gallery.json', task['reason'])

    def test_corrupt_evidence_is_an_error_not_an_export_instruction(self):
        for error in (ValueError('bad checksum'), FileNotFoundError('source')):
            with patch.object(survey.review, 'index', side_effect=error):
                with self.assertRaises(type(error)):
                    survey.export_task(self.files, self.state, self.groups)

    def test_parallel_slot_does_not_export_other_unfinished_work(self):
        with patch.object(survey, 'missing', return_value=([], ['legacy'])), \
                patch.object(survey, 'refresh', side_effect=AssertionError):
            self.assertIsNone(survey.export_task(self.files, self.state, self.groups))

    def test_resume_visual_without_local_cache(self):
        task = survey.visual_task('legacy')
        self.assertEqual(task['prepare'], 'python -m tools.visual_review prepare --id legacy')
        self.assertEqual(task['run'], task['prepare']+' --download')
