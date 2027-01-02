"""Test fourth rows using B186-024 probes. Missing views contribute no trials."""
import json
import runpy

from tools import point_matrix, survey_review, visual_sheets
from tools.survey_grid import LOOKS, ROOT, identity, read

JOB = 'B259-160'
SOURCE = ROOT / 'research/review/runs/matrix' / (JOB + '.json')
prior = runpy.run_path(str(ROOT / 'research/survey/B186-024-four.py'))


def primary(rows, look):
    """Count sides with at least two occupied positions on the fourth row."""
    counts = [[s['parallels'][2][1], *(v[1] for v in s['controls'])]
              for r in rows if r['look'] == look and r['result'] for s in r['result']['sides']]
    occupied = [sum(side[j] >= 2 for side in counts) for j in range(3)]
    full = [sum(side[j] == 4 for side in counts) for j in range(3)]
    return dict(sides=len(counts), atLeastTwo=occupied, full=full,
                beatsBoth=occupied[0] > max(occupied[1:]) if counts else None)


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
    summary = {k: prior['summarize'](rows, k) for k in looks}
    tests = {k: primary(rows, k) for k in looks}
    for k in looks:
        assert tests[k]['atLeastTwo'] == summary[k]['allSides']['atLeastTwo']
        assert tests[k]['sides'] == 2*summary[k]['eligible']
    return dict(job=JOB, source=matrix['source'], addedAreaKm2=0, missingViews=missing,
                columns=['exactMean3', 'nearMean3', 'nearAllThree'],
                summaryOrder=['fixed', 'minusHalf', 'plusHalf'],
                summary=summary, primary=tests,
                records=rows, example=prior['example'](rows, scenes))


if __name__ == '__main__':
    print(json.dumps(report(), separators=(',', ':'), allow_nan=False))
