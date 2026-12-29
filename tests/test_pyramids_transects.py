"""One-off acquisition on the dedicated research branch, before the offline fixture exists."""
import json
import os
import unittest

from tools.pyramid_transects import BANDS, survey


def report(group, key, data):
    raw = json.dumps(data, separators=(',', ':'), allow_nan=False)
    for i in range(0, len(raw), 4500):
        print('VEN_PAIR', group, key, i, raw[i:i+4500], flush=True)


@unittest.skipUnless(os.environ.get('GITHUB_REF') == 'refs/heads/research/venus-equator-north10'
                     and os.environ.get('GITHUB_EVENT_NAME') == 'push', 'New strip acquisition')
class LiveTransects(unittest.TestCase):
    def test_extract(self):
        for group in BANDS:
            with self.subTest(group=group):
                result = survey(group, download=True, jobs=3, report=report)
                self.assertEqual(len(result[group+'-run.json']['records']), 16)
