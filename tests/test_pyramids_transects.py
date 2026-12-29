"""Once on this branch, reproduce the frozen real-data records before offline review."""
import base64
import io
import json
import os
import unittest

from tools.pyramid_comparison import plot
from tools.pyramid_transects import BANDS, FOLDER, read_json, survey


@unittest.skipUnless(os.environ.get('GITHUB_REF') == 'refs/heads/research/venus-equator-north10'
                     and os.environ.get('GITHUB_EVENT_NAME') == 'push', 'Live reproduction')
class LiveReproduction(unittest.TestCase):
    def test_repeat(self):
        mismatches = []
        for group in BANDS:
            for name, result in survey(group, download=True, jobs=3).items():
                if name.endswith('-extra.json'):
                    for row in result['records']:
                        print('VEN_EXTRA', group, json.dumps(row, separators=(',', ':'),
                                                             allow_nan=False), flush=True)
                else:
                    if result != read_json(FOLDER / name):
                        mismatches.append(name)
                        for i, row in enumerate(result['records']):
                            if row != read_json(FOLDER / name)['records'][i]:
                                print('VEN_DIFF', name, i, json.dumps(row, separators=(',', ':'),
                                                                      allow_nan=False), flush=True)
        out = io.BytesIO()
        plot().save(out, 'PNG', optimize=True)
        raw = base64.b64encode(out.getvalue()).decode('ascii')
        for i in range(0, len(raw), 3500):
            print('VEN_PLOT', i, raw[i:i+3500], flush=True)

        print("VEN_COMPARE", mismatches, flush=True)
