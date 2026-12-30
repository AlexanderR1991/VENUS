"""B260-160: keep the original sampling grid when comparing closed regions.

Run after network_trial and visual seal with PYTHONPATH=. and the FMAP cache.
Only read in-memory copies of the site's network detector. Check its reference
counts and cell sizes before measuring overlap. No classifier or grade changes.
"""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.ndimage import maximum_filter

from tools import network_trial as nt, survey_review as review, visual_priority, visual_sheets
from tools.edge_trial import bounds
from tools.survey_grid import LOOKS, digest, read

JOB = 'B260-160'
SIGNS = ('bright', 'dark')
HERE = Path(__file__).parent


def instrument(grid, bridge):
    code = nt.MODULE.read_text(encoding='utf-8')
    # Preserve the production flood fill and the six-pixel common border rule.
    changes = [
        ('const borders=new Map()', 'const interiors=cells.map(()=>[]);\n'
         '  for(let i=0;i<labels.length;i++) if(labels[i]>0) interiors[labels[i]-1].push(i);\n'
         '  const borders=new Map()'),
        ('return {cells,pairs:', 'return {cells,interiors,links:[...borders].filter(a=>a[1]>=6)'
         '.map(a=>a[0].split("/").map(s=>Number(s)-1)),pairs:')]
    if not bridge:
        changes.append(('filled[i]=1;', '/* No one-pixel bridging. */'))
    for before, after in changes:
        if code.count(before) != 1:
            raise ValueError('Detector changed')
        code = code.replace(before, after)
    script = nt.DRIVER.replace('import {network} from "./site/radar-network.mjs";', code)
    h, w = grid.shape
    proc = subprocess.run(['node', '--input-type=module', '-e', script, str(w), str(h)],
                          check=True, input=np.asarray(grid, dtype='=f4').tobytes(),
                          stdout=subprocess.PIPE, timeout=90)
    result = json.loads(proc.stdout)
    for sign in SIGNS:
        g = result[sign]
        assert list(map(len, g['interiors'])) == g['cells']
        assert len(g['links']) == g['pairs']
    return result


def candidates(result, signs):
    return [(s, k, set(cell)) for s in signs for k, cell in enumerate(result[s]['interiors'])]


def compare(area, others):
    fractions = [(len(area & other)/len(area | other), sign, k) for sign, k, other in others]
    score, sign, k = max(fractions, default=(0, None, None))
    return dict(iou=round(score, 6), match=[sign, k] if score >= .5 else None)


def adjacent(a, b, result):
    if a is None or b is None:
        return None
    i, j = a['match'], b['match']
    return bool(i and j and i[0] == j[0] and sorted([i[1], j[1]]) in result[i[0]]['links'])


def water(record, z, levels):
    b = bounds(record['window'])
    lon = (np.arange(z.shape[1])+.5)*360/z.shape[1]-180
    lat = 90-(np.arange(z.shape[0])+.5)*180/z.shape[0]
    ys, xs = np.where(((lat < b['north']) & (lat >= b['south']))[:, None] &
                      ((lon >= b['west']) & (lon < b['east']))[None, :])
    # Match the spacing and land-side rule in visual_priority.indicators.
    step = np.rint(1/np.cos(np.deg2rad(lat[ys]))).astype(int)
    a = z[ys, xs]
    lo = np.minimum.reduce([a, z[ys-1,xs], z[ys+1,xs], z[ys,xs-step], z[ys,xs+step]])
    valid = lo != -32768
    rows = []
    for gel in (100, 310, 500):
        h = levels[gel]
        rows.append(dict(gel=gel, levelM=h, valid=int(valid.sum()),
                         land=int(((a >= h) & valid).sum()),
                         margin=int(((lo < h) & (a >= h) & valid).sum())))
    return rows


def examine(record, reference):
    grids = {s: visual_sheets.grid(record, s) for s in LOOKS if record['views'][s]}
    standard = {s: instrument(a, True) for s, a in grids.items()}
    loose = {s: instrument(a, False) for s, a in grids.items()}
    views = {}
    for side, data in standard.items():
        ref = reference[record['id'], side]
        assert ref['source'] == record['sha256'][side]
        other = LOOKS[1-LOOKS.index(side)]
        w = grids[side].shape[1]
        reverse = standard.get(other)
        if reverse:
            missing = maximum_filter(~np.isfinite(grids[other]), size=13, mode='constant', cval=1)
            assert int((~missing).sum()) == reverse['total']
            options = candidates(reverse, SIGNS)
        details = {}
        for sign in SIGNS:
            g = data[sign]
            assert (len(g['cells']), g['pairs'], len(g['nodes'])) == tuple(
                ref[sign][key] for key in ('cells','pairs','junctions'))
            no_gap = candidates(loose[side], [sign])
            areas = []
            for cells in g['interiors']:
                area = set(cells)
                y,x = np.divmod(cells, w)
                # Full interior plus a one-pixel rim has to be in valid detector support.
                covered = reverse and all(not missing[y+dy,x+dx].any()
                                          for dx in (-1,0,1) for dy in (-1,0,1))
                areas.append(dict(size=len(area), xy=[round(float(x.mean())),round(float(y.mean()))],
                                  unbridged=compare(area, no_gap),
                                  reverse=compare(area, options) if covered else None))
            links = []
            for i,j in g['links']:
                links.append(dict(ids=[i,j],
                                  unbridged=adjacent(areas[i]['unbridged'], areas[j]['unbridged'], loose[side]),
                                  reverse=adjacent(areas[i]['reverse'], areas[j]['reverse'], reverse)))
            details[sign] = dict(areas=areas, pairs=links, unbridgedCount=len(no_gap))
        views[side] = details
    return views


def run():
    batch = read(review.path_for(JOB, review.method()))
    reference = read(HERE/(JOB+'-network.json'))
    assert reference['method'] == digest(nt.MODULE.read_bytes())
    index = {(r['id'], r['look']):r for r in reference['views']}
    z, levels = visual_priority.load_terrain()
    rows = [dict(window=r['id'], water=water(r,z,levels), views=examine(r,index))
            for r in batch['records']]
    return dict(job=JOB, method=reference['method'], minIoU=.5, addedAreaKm2=0, rows=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    path = Path(__file__).with_suffix('.json')
    assert compare({1,2}, [('dark',0,{1})])['match'] == ['dark',0]
    assert compare({1,2,3}, [('bright',1,{1})])['match'] is None
    assert adjacent(None, None, None) is None
    args = parser.parse_args()
    result = run()
    if args.write:
        with path.open('x', encoding='utf-8') as f:
            f.write(json.dumps(result, indent=2, allow_nan=False)+'\n')
    if read(path) != result:
        raise ValueError('Transfer changed')
    print('Verified', path.name)
