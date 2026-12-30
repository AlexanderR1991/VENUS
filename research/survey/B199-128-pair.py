"""Localize the single bright pair in V199-130. Exploratory, after the eight-window run.

PYTHONPATH=. python research/survey/B199-128-pair.py [--write] [--detail FILE.png]
No changes to the production detector. Alternative settings run in memory only.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy import ndimage

from tools import network_trial as nt, survey_review as review, visual_sheets
from tools.survey_grid import read, digest

JOB, WINDOW = 'B199-128', 'V199-130'


def variant(data, bridge, delta):
    code = nt.MODULE.read_text(encoding='utf-8')
    if not bridge:
        assert code.count('filled[i]=1;') == 1
        code = code.replace('filled[i]=1;', '/* leave the gap open */')
    if delta:
        assert code.count('threshold:Math.max(9,noise*1.7)') == 1
        code = code.replace('threshold:Math.max(9,noise*1.7)', f'threshold:Math.max(9,noise*1.7) + ({delta})')
    run = nt.DRIVER.replace('import {network} from "./site/radar-network.mjs";', code)
    h, w = data.shape
    proc = subprocess.run(['node', '--input-type=module', '-e', run, str(w), str(h)],
                          check=True, input=np.asarray(data, dtype='=f4').tobytes(),
                          stdout=subprocess.PIPE, timeout=90)
    return json.loads(proc.stdout)


def locate(result, shape):
    # This independent four-connected labelling is only valid for a hole-free grid.
    h, w = shape
    assert result['total'] == (h-12)*(w-12)
    graph = result['bright']
    mask = np.ones(shape, bool)
    mask.flat[graph['pixels']] = False
    labels, _ = ndimage.label(mask)
    sizes = np.bincount(labels.ravel())
    keep = (sizes >= 48)
    keep[[0, labels[0, 0]]] = False
    labels[~keep[labels]] = 0
    assert sizes[keep].tolist() == graph['cells']
    borders = defaultdict(list)
    for i in graph['pixels']:
        y, x = divmod(i, w)
        ids = sorted(set(map(int, labels[y-1:y+2,x-1:x+2].ravel())) - {0})
        if len(ids) == 2:
            borders[tuple(ids)].append([x, y])
    pairs = []
    for ids, border in borders.items():
        if len(border) >= 6:
            pairs.append(dict(interiorPx=[int(sizes[k]) for k in ids], borderXY=sorted(border)))
    assert len(pairs) == graph['pairs']
    return dict(threshold=result['threshold'], cells=graph['cells'], pairs=pairs)


def run(detail):
    batch = read(review.path_for(JOB, review.method()))
    record = next(r for r in batch['records'] if r['id'] == WINDOW)
    data = visual_sheets.grid(record, 'Left')
    assert np.isfinite(data).all()
    base = nt.trace(data)
    assert base == variant(data, True, 0)
    cases = []
    for bridge in (True, False):
        for delta in (0, -1, 1):
            trial = base if bridge and not delta else variant(data, bridge, delta)
            cases.append(dict(bridge=bridge, delta=delta, **locate(trial, data.shape)))
    pair, = cases[0]['pairs']
    x, y = np.rint(np.mean(pair['borderXY'], axis=0)).astype(int).tolist()
    if detail:
        visual_sheets.pair(record, 'Left', x, y).save(detail)
    return dict(window=WINDOW, source=record['sha256']['Left'], method=digest(nt.MODULE.read_bytes()),
                centreXY=[x,y], cases=cases)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write', action='store_true')
    p.add_argument('--detail')
    args = p.parse_args()
    path = Path(__file__).with_suffix('.json')
    result = run(args.detail)
    if args.write:
        with path.open('x', encoding='utf-8') as f:
            f.write(json.dumps(result, indent=2, allow_nan=False)+'\n')
    if read(path) != result:
        raise ValueError('Pair could not be reproduced')
    print('Verified', path.name)
