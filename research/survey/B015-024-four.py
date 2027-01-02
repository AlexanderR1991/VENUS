"""Test fourth rows using B186-024 probes. Missing views contribute no trials."""
import json
import runpy

from tools import point_matrix, survey_review, visual_sheets
from tools.survey_grid import LOOKS, ROOT, identity, read

JOB = 'B015-024'
SOURCE = ROOT / 'research/review/runs/matrix' / (JOB + '.json')
prior = runpy.run_path(str(ROOT / 'research/survey/B186-024-four.py'))


def report():
    matrix = read(SOURCE)
    batch = read(survey_review.path_for(JOB, survey_review.method()))
    assert matrix['source'] == batch['payload_sha256'] == identity(batch['records'])
    assert matrix['job'] == batch['job'] == JOB
    scenes = {r['id']: r for r in batch['records']}
    available, missing = [], []
    for window, record in scenes.items():
        for look in LOOKS:
            target = missing if record['views'][look] is None else available
            target.append([window, look])
    assert available == [[v['window'], v['look']] for v in matrix['views']]
    rows = []
    for view in matrix['views']:
        record, look = scenes[view['window']], view['look']
        assert view['sha256'] == record['sha256'][look]
        z = visual_sheets.grid(record, look)
        masks, inside = point_matrix.maxima(z)
        assert int(inside.sum()) == view['eligibleCentres']
        for anchor in view['anchors']:
            rows.append(dict(window=view['window'], look=look, start=anchor['start'],
                             step=anchor['step'], result=prior['probe'](anchor, masks, inside)))
    looks = sorted({v['look'] for v in matrix['views']})
    return dict(job=JOB, source=matrix['source'], addedAreaKm2=0, missingViews=missing,
                columns=['exactMean3', 'nearMean3', 'nearAllThree'],
                summaryOrder=['fixed', 'minusHalf', 'plusHalf'],
                summary={k: prior['summarize'](rows, k) for k in looks},
                records=rows, example=prior['example'](rows, scenes))


if __name__ == '__main__':
    print(json.dumps(report(), separators=(',', ':'), allow_nan=False))
