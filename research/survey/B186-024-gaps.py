"""B186-024. Exploratory sensitivity of shared edges to one-pixel gap closing."""
import json
import subprocess
import numpy as np
from tools import network_trial as trial, survey_review, visual_sheets
from tools.survey_grid import ROOT, read, digest

JOB = 'B186-024'


def variant(code, bridge):
    # Preserve the shared border pixels before the detector reduces them to counts.
    assert code.count('filled[i]=1;') == 1
    if not bridge:
        code = code.replace('filled[i]=1;', '/* leave open */')
    old = 'borders.set(key,(borders.get(key)||0)+1);'
    end = 'return {cells,pairs:[...borders.values()].filter(n=>n>=6).length};'
    assert code.count(old) == code.count(end) == 1
    code = code.replace(old, 'if (!borders.has(key)) borders.set(key,[]); borders.get(key).push(i);')
    code = code.replace(end, 'return {cells,edges:[...borders.values()].filter(ids=>ids.length>=6)};')
    return code.replace('export function network(', 'function network(')


def scan(a, code, bridge):
    h,w = a.shape
    driver = variant(code, bridge) + """
import {readFileSync} from "node:fs";
const b=readFileSync(0);
const samples=new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));
const result=network(samples,Number(process.argv[1]),Number(process.argv[2]));
const summary = g => ({cells:g.cells.length,edges:g.edges});
console.log(JSON.stringify({threshold:result.threshold,bright:summary(result.bright),dark:summary(result.dark)}));
"""
    out = subprocess.check_output(['node','--input-type=module','-e',driver,str(w),str(h)],
                                  input=np.asarray(a,dtype='=f4').tobytes(),cwd=ROOT)
    return json.loads(out)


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
            if normal['edges'] or control['edges']:
                rows.append(dict(window=v['id'],look=v['look'],mode=k,width=a.shape[1],
                                 standard=normal,openGaps=control,maxSharedPerOriginal=shared))
    return dict(job=JOB,method=data['method'],viewsChecked=len(data['views']),addedAreaKm2=0,
                index='y * width + x', onlyViewsWithPairs=True, records=rows)


if __name__ == '__main__':
    print(json.dumps(comparison(), indent=2))
