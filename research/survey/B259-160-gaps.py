"""Keep thresholds fixed and test every view with and without closing pixel gaps."""
import json
import runpy

import numpy as np
from scipy.ndimage import minimum_filter

from tools import network_trial as trial, survey_review, visual_sheets
from tools.survey_grid import LOOKS, ROOT, digest, read, identity

JOB = 'B259-160'
scan = runpy.run_path(str(ROOT / 'research/survey/B186-024-gaps.py'))['scan']


def comparison():
    code = trial.MODULE.read_text(encoding='utf-8')
    data = read(ROOT / 'research/survey' / (JOB + '-network.json'))
    assert digest(trial.MODULE.read_bytes()) == data['method']
    batch = read(survey_review.path_for(JOB, survey_review.method()))
    assert batch['job'] == JOB and batch['payload_sha256'] == identity(batch['records'])
    records = {r['id']: r for r in batch['records']}
    available, missing = [], []
    for window, record in records.items():
        for look in LOOKS:
            target = missing if record['views'][look] is None else available
            target.append([window, look])
    assert available == [[v['id'], v['look']] for v in data['views']]
    rows = []
    for v in data['views']:
        rec = records[v['id']]
        assert rec['sha256'][v['look']] == v['source']
        a = visual_sheets.grid(rec, v['look'])
        assert list(a.shape) == v['shape']
        finite = np.isfinite(a)
        assert int(finite.sum()) == rec['views'][v['look']]['valid']
        # The network requires a six-pixel margin of measured data at every edge.
        eligible = minimum_filter(finite, size=13, mode='constant', cval=0)
        assert int(eligible.sum()) == v['eligible']
        standard, opened = [scan(a, code, b) for b in (True, False)]
        assert standard['threshold'] == opened['threshold'] == v['threshold']
        for k in ('bright', 'dark'):
            normal, control = standard[k], opened[k]
            assert normal['cells'] == v[k]['cells'] and len(normal['edges']) == v[k]['pairs']
            for edge in normal['edges'] + control['edges']:
                assert len(edge) >= 6 and eligible.ravel()[edge].all()
            shared = [max([0] + [len(set(e) & set(f)) for f in control['edges']]) for e in normal['edges']]
            rows.append(dict(window=v['id'], look=v['look'], mode=k, width=a.shape[1],
                             standard=normal, openGaps=control, maxSharedPerOriginal=shared))
    return dict(job=JOB, method=data['method'], viewsChecked=len(data['views']), addedAreaKm2=0,
                missingViews=missing, index='y * width + x', onlyViewsWithPairs=False, records=rows)


if __name__ == '__main__':
    print(json.dumps(comparison(), indent=2))
