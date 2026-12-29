"""One-off verification of the full two-direction experiment."""
import json
import os
import unittest

from tools.pyramid_north_pairs import compare
from tools.pyramid_north_detail import diagnose, extract, find_hit
from tools.pyramid_north import new_views


@unittest.skipUnless(os.environ.get('GITHUB_EVENT_NAME') == 'push' and
                     os.environ.get('GITHUB_REF') == 'refs/heads/research/venus-lada-north-03',
                     'External FMAP verification only for the Lada North experiment')
class TestNorthSources(unittest.TestCase):
    def test_dual_fmap(self):
        for row in compare(download=True):
            print('PAIR_FIELD', json.dumps(row, separators=(',', ':'), allow_nan=False), flush=True)
        field, hit = find_hit()
        record, = [r for r in new_views(False) if r[0] == field['id']]
        print('PAIR_DIAG', json.dumps(diagnose(extract(field, record[3:])), allow_nan=False), flush=True)
