"""Publication guards. These tests never contact GitHub."""
import unittest
from unittest.mock import patch, call
from tools import survey_pages as pages


class SurveyRelease(unittest.TestCase):
    def test_require_exact_merged_pr_and_latest_success(self):
        pr = dict(merged_at='date', merge_commit_sha='merge',
                  base=dict(ref='main', repo=dict(full_name=pages.REPO)))
        runs = [dict(id=i, run_attempt=1, event='pull_request', name=name, conclusion='success')
                for i, name in enumerate(sorted(pages.REQUIRED))]
        pages.gate('merge', [pr], runs)
        for sha, p, checks in [('later', pr, runs), ('merge', dict(pr, merged_at=None), runs),
                               ('merge', pr, runs[:-1]),
                               ('merge', pr, runs+[dict(runs[0], run_attempt=2, conclusion=None)]),
                               ('merge', pr, runs+[dict(runs[0], id=100, conclusion='failure')])]:
            with self.assertRaises(ValueError):
                pages.gate(sha, [p], checks)

    @patch.object(pages, 'api')
    def test_fail_closed_and_never_force(self, api):
        main = dict(sha='merged')
        old = dict(sha='old', commit=dict(tree=dict(sha='site0')))
        api.side_effect = [main, old]
        self.assertEqual(pages.update('merged', 'site1', 'site0', False), 'ready')
        self.assertEqual(api.call_count, 2)
        api.side_effect = [main, old]
        with self.assertRaisesRegex(ValueError, 'diverged'):
            pages.update('merged', 'site1', 'different', True)
        api.side_effect = [main, old]
        self.assertEqual(pages.update('merged', 'site0', 'different', True), 'already current')
        api.side_effect = [main, old, dict(sha='new'), dict(sha='other')]
        with self.assertRaisesRegex(ValueError, 'Newer main'):
            pages.update('merged', 'site1', 'site0', True)
        api.side_effect = [main, old, dict(sha='new'), main, {}]
        self.assertEqual(pages.update('merged', 'site1', 'site0', True), 'published')
        self.assertEqual(api.call_args, call('git/refs/heads/gh-pages',
                                             dict(sha='new', force=False), 'PATCH'))

