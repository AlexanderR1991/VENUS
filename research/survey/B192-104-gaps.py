"""Fixed network thresholds. Test each cell pair with the gap-closing step off."""
import json
import runpy

from tools import network_trial as trial, survey_review, visual_sheets
from tools.survey_grid import ROOT, read, digest

JOB = 'B192-104'
scan = runpy.run_path(str(ROOT / 'research/survey/B186-024-gaps.py'))['scan']


def comparison():
    code = trial.MODULE.read_text(encoding='utf-8')
    data = read(ROOT/'research/survey'/(JOB+'-network.json'))
    assert digest(trial.MODULE.read_bytes()) == data['method']
    batch = read(survey_review.path_for(JOB,survey_review.method()))
    records = {r['id']:r for r in batch['records']}
    rows = []
    for v in data['views']:
        rec = records[v['id']]
        assert rec['sha256'][v['look']] == v['source']
        a = visual_sheets.grid(rec,v['look'])
        assert list(a.shape) == v['shape']
        standard, opened = [scan(a,code,b) for b in (True,False)]
        assert standard['threshold'] == opened['threshold'] == v['threshold']
        for k in ('bright','dark'):
            normal, control = standard[k], opened[k]
            assert normal['cells'] == v[k]['cells'] and len(normal['edges']) == v[k]['pairs']
            shared = [max([0]+[len(set(e)&set(f)) for f in control['edges']]) for e in normal['edges']]
            rows.append(dict(window=v['id'],look=v['look'],mode=k,width=a.shape[1],
                                 standard=normal,openGaps=control,maxSharedPerOriginal=shared))
    return dict(job=JOB,method=data['method'],viewsChecked=len(data['views']),addedAreaKm2=0,
                index='y * width + x', onlyViewsWithPairs=False, records=rows)


if __name__ == '__main__':
    print(json.dumps(comparison(), indent=2))
