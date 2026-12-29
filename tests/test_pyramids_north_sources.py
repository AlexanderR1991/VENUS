"""One-off verification of the preregistered NASA/USGS inputs on the research branch."""
import json
import os
import unittest

from tools.pyramid_north import survey


@unittest.skipUnless(os.environ.get('GITHUB_EVENT_NAME') == 'push' and
                     os.environ.get('GITHUB_REF') == 'refs/heads/research/venus-lada-north-03',
                     'External FMAP acquisition only for the Lada North experiment')
class TestNorthSources(unittest.TestCase):
    def test_dual_fmap(self):
        def report(r):
            print('NORTH_FIELD', json.dumps(r, separators=(',', ':'), allow_nan=False), flush=True)
        result = survey(download=True, progress=report)
        self.assertEqual(len(result['scenes']), 18)
        print('NORTH_SUMMARY', json.dumps(result['summary']), flush=True)
