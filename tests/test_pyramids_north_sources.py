"""LN04 field verification for the three archived single-look proposals."""
import json
import os
import unittest

from tools.motif_data import block, header
from tools.pyramid_north_detail import diagnose, extract, find_hit, ORIGINS, LOOKS


@unittest.skipUnless(os.environ.get('GITHUB_EVENT_NAME') == 'push' and
                     os.environ.get('GITHUB_REF') == 'refs/heads/research/venus-lada-north-03',
                     'Verify two source rectangles once for this experiment')
class TestNorthSources(unittest.TestCase):
    def test_ln04(self):
        field, _ = find_hit('L')
        x, y, w, h = field['window']
        raws = [block(k, header(k), x, y, w) for k in LOOKS]
        for label in ORIGINS:
            crops = extract(field, raws, label)
            print('THREE_TEST', json.dumps(diagnose(crops, label), allow_nan=False), flush=True)
            if label != 'L':
                for look, values in crops.items():
                    for i, line in enumerate(values):
                        print('THREE_DN', label, look, i, line.tobytes().hex())
