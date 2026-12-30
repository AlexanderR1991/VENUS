"""Lesson 099. At fixed model levels, offset the sampled heights and their immediate rim."""
import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g, visual_priority as priority


JOB = 'B166-280'
OUTPUT = Path(__file__).with_suffix('.json')
SOURCE = g.SURVEY/'B180-048-water.py'
baseline = runpy.run_path(str(SOURCE))
prior = baseline['prior']
previous = baseline['previous']
profile = baseline['profile']
grid = baseline['grid']


def sample(doc, z):
    """Keep row-major order. Missing neighbours are never treated as dry."""
    windows = {c: key for key, win in doc['windows'].items() for c in win['columns']}
    cells = []
    for i, row in enumerate(doc['rows']):
        for j, col in enumerate(doc['columns']):
            if z[row, col] == grid['MISSING']:
                continue
            cell = previous['neighbours'](z, row, col, {}, doc)
            del cell['scenarios']
            cells.append(dict(window=windows[col], latDeg=doc['latDeg'][i],
                              lonEastDeg=doc['lonEastDeg'][j], **cell))
    return cells


def xy(cell):
    return [cell['row'], cell['column']]


def compare(doc, z, levels, cells, offset):
    """Apply h+offset < level as h < level-offset so the integer source stays unchanged."""
    thresholds = {k: v-offset for k, v in levels.items()}
    curve = previous['series'](z[np.ix_(doc['rows'], doc['columns'])], thresholds)
    report = baseline['compare'](doc, z, thresholds, curve)
    curve['dry'] = [curve['valid']-n for n in curve['wet']]
    for p in report['pairs']:
        p['gapAtSwitchM'] = round(p['heightM']+offset-levels[p['toGELm']], 6)
        p['cells'] = [xy(report['switches'][i]) for i in p['indices']]
    ranking = sorted((i for i, p in enumerate(report['pairs']) if p['complete']),
                     key=lambda i: (-report['pairs'][i]['directDifference'],
                                    report['pairs'][i]['toGELm'], report['pairs'][i]['cells']))
    if ranking and report['exampleIndices'] != report['pairs'][ranking[0]]['indices']:
        raise ValueError('Pair order differs from B180-048')
    del report['exampleIndices']

    def details(cell):
        height = cell['heightM']+offset
        step = next((k for k, h in levels.items() if height < h), None)
        counts = prior['contacts'](cell['adjacentM'], thresholds[700])
        # Isolation describes a newly flooded centre only. The example can remain dry.
        nearby = {k: counts[k] for k in ('direct', 'diagonal', 'dry', 'missing')}
        return dict(**cell, gap700M=round(height-levels[700], 6), firstWetGELm=step,
                    neighbours700=nearby)

    # When all centres stay dry, use the lowest one. Equal minima keep raster order.
    low = min(cells, key=lambda cell: cell['heightM'])
    nearest = min(cells, key=lambda cell: abs(cell['heightM']-thresholds[700]))
    wet = next((c for c in cells if c['heightM'] < thresholds[700]), None)
    return dict(**report, ranking=ranking, offsetM=offset, curve=curve,
                neighbourhoods=census(cells, thresholds[700]),
                lowest=details(low), nearest=details(nearest), example=details(wet or low),
                choice='firstWetInRasterOrder' if wet else 'lowestInRasterOrder')


def census(cells, level):
    """Also retain equal heights whose first wet step lies outside the slider range."""
    groups = defaultdict(list)
    incomplete = []
    for c in cells:
        groups[c['heightM']].append(c)
        missing = [d for d, h in c['adjacentM'].items() if h is None]
        if missing:
            incomplete.append(dict(cell=xy(c), missing=missing))
    pairs = []
    for height, group in sorted(groups.items()):
        for pair in combinations(group, 2):
            contacts = [prior['contacts'](c['adjacentM'], level) for c in pair]
            pairs.append(dict(heightM=height, cells=list(map(xy, pair)),
                              gap700M=round(height-level, 6), missing=[c['missing'] for c in contacts],
                              wet700=[[len(c['direct']), len(c['diagonal'])] for c in contacts]))
    return dict(complete=len(cells)-len(incomplete), incomplete=incomplete, equalHeightPairs=pairs)


def run():
    z, anchors = priority.load_terrain()
    all_levels = previous['model'](z)
    if any(abs(all_levels[k]-h) > 1e-5 for k, h in anchors.items()):
        raise ValueError('Fixed water levels disagree')
    all_levels.update(anchors)
    sources = g.ROOT/'atlas/sources.json'
    source = g.read(sources)
    transform = source['Left']['transform']
    if transform != source['Right']['transform']:
        raise ValueError('Different FMAP footprints')
    levels = {str(k): all_levels[k] for k in (100, 300, 310, 320, 500, 700)}
    doc = profile['strip'](JOB, z, levels, transform)
    cells = sample(doc, z)
    result = compare(doc, z, all_levels, cells, 0)
    curve = result.pop('curve')
    if len(result['missingCells']) != doc['summary']['missing'] or any(
            curve['wet'][int(k)//10] != v['wet'] for k, v in doc['summary']['scenarios'].items()):
        raise ValueError('Inconsistent coverage')
    scale = dict(method='volume-at-distinct-elevations-v1', stepGELm=10, strips={JOB: curve},
                 levelM=[None]+[round(h, 6) for h in all_levels.values()])
    tests = [compare(doc, z, all_levels, cells, offset) for offset in (-.5, .5)]
    inputs = (priority.TERRAIN, priority.SCENARIOS, sources, profile['PREVIOUS'], previous['PREVIOUS'],
              previous['SCALE'], prior['baseline']['SOURCE'], prior['SOURCE'], baseline['SOURCE'], SOURCE,
              g.SURVEY/(JOB+'-plan.md'))
    doc.update(method='gtdr-cell-centres-v1', group='dry', referenceRadiusKm=profile['RADIUS_KM'],
               inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in inputs},
               levelsM=levels, primaryGELm=310, checkedPositions=len(curve['wet']), scale=scale,
               **result, sensitivity=tests,
               limits=['GTDR centres in [west,east) and (south,north]. No radar validity mask.',
                       'Known centres only. Counts are not area weighted. Coordinates are zero-based '
                       '[row,column]. Equality is dry and zero water has no model surface.',
                       'Curve index i represents 10*i metres of equivalent global water, not elapsed time.',
                       'Offsets in metres apply to every local centre and its eight neighbours including '
                       'the outer rim. Heights in the records remain unshifted. Gaps include the offset '
                       'and are positive above the fixed model surface. No global recomputation.',
                       'The neighbourhood census retains all equal heights. Wet counts are [edges,corners]. '
                       'Only pairs crossing together appear in pairs. Missing neighbours preclude ranking. '
                       'Ranking indexes pairs by decreasing edge-count difference, then earlier transition '
                       'and raster order. Neighbours are counted at transition and the next step if present.',
                       'The example is the first wet centre in raster order or the first minimum if all '
                       'stay dry. Lowest and nearest refer to the profile, excluding the outside rim.',
                       'The half-metre test is a sensitivity check, not an estimate of height uncertainty. '
                       'The scenarios do not establish historic coastlines or actual water.'])
    return doc


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Create missing output, never replace it')
    args = parser.parse_args()
    result = run()
    body = (json.dumps(result, indent=2, allow_nan=False)+'\n').encode()
    if args.write and not OUTPUT.exists():
        with OUTPUT.open('xb') as handle:
            handle.write(body)
    if OUTPUT.read_bytes() != body:
        raise SystemExit('Model comparison differs in '+OUTPUT.name)
    print(JOB, g.identity(result), result['checkedPositions'], 'positions', result['pairSummary'])
