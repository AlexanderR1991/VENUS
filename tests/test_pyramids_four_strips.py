"""Initial extraction of the four new strips on the research branch."""
import base64
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

from tools.pyramid_comparison import plot
from tools.pyramid_transects import FOLLOWUP, survey


def emit(name, data):
    for i in range(0, len(data), 4000):
        print('VENUS_FIELD', name, i, data[i:i+4000], flush=True)


@unittest.skipUnless(os.environ.get('GITHUB_REF') == 'refs/heads/research/venus-equator-north10'
                     and os.environ.get('GITHUB_EVENT_NAME') == 'push', 'First measurement')
class FourStrips(unittest.TestCase):
    def test_measure(self):
        with tempfile.TemporaryDirectory() as output:
            folder = Path(output)
            for group in FOLLOWUP:
                with self.subTest(group=group):
                    result = survey(group, download=True, jobs=3)
                    for name, value in result.items():
                        data = json.dumps(value, separators=(',', ':'), allow_nan=False)
                        emit(name, data)
                        if '/' not in name:
                            (folder / name).write_text(data, encoding='utf8')
                    self.assertEqual(len(result[group+'-run.json']['records']), 16)
            for key, groups in [('low', list(FOLLOWUP)[:2]), ('high', list(FOLLOWUP)[2:])]:
                with self.subTest(figure=key):
                    target = io.BytesIO()
                    plot(groups, folder).save(target, 'PNG', optimize=True)
                    emit(key+'.png', base64.b64encode(target.getvalue()).decode('ascii'))
