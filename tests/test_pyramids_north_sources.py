"""Repeat the full public-data experiment on the isolated research branch."""
import json
import os
import unittest

from tools.pyramid_north import FOLDER, read_json, new_views, survey
from tools.pyramid_north_detail import diagnose, extract, find_hit


@unittest.skipUnless(os.environ.get('GITHUB_EVENT_NAME') == 'push' and
                     os.environ.get('GITHUB_REF') == 'refs/heads/research/venus-lada-north-03',
                     'External FMAP verification only for the Lada North experiment')
class TestNorthSources(unittest.TestCase):
    def test_dual_fmap(self):
        result = survey(download=True)
        self.assertEqual(result, read_json(FOLDER/'run.json'))
        field, hit = find_hit()
        record, = [r for r in new_views(False) if r[0] == field['id']]
        crops = extract(field, record[3:])
        print('NORTH_VERIFIED', json.dumps(result['summary']), flush=True)
        print('LN04_DIAG', json.dumps(diagnose(crops), allow_nan=False), flush=True)
        for k, values in crops.items():
            for i, line in enumerate(values):
                print('LN04_DN', k, i, line.tobytes().hex())
