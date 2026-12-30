"""Lesson 091. Compare every equal-height pair at its first wet step and the next step."""
import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g, visual_priority as priority


JOB = 'B180-048'
OUTPUT = Path(__file__).with_suffix('.json')
SOURCE = g.SURVEY/'B194-104-water.py'
prior = runpy.run_path(str(SOURCE))
previous = prior['previous']
profile = prior['profile']
grid = previous['grid']


def compare(doc, z, levels, curve):
    """Retain single copies of paired cells and the fixed and peak transitions."""
    windows = {c: key for key, win in doc['windows'].items() for c in win['columns']}
    missing, groups = [], defaultdict(list)
    for i, row in enumerate(doc['rows']):
        for j, col in enumerate(doc['columns']):
            point = dict(row=row, column=col, window=windows[col], latDeg=doc['latDeg'][i],
                         lonEastDeg=doc['lonEastDeg'][j])
            height = grid['metres'](z[row, col])
            if height is None:
                missing.append(point)
                continue
            step = next((k for k, level in levels.items() if height < level), None)
            if step is not None:
                groups[step, height].append(point)

    peak = curve['intervalsGELm']
    report = sorted({end for _, end in peak + prior['FIXED']})
    switches, pairs = [], []
    for (step, height), points in sorted(groups.items()):
        if len(points) < 2 and step not in report:
            continue
        indices = []
        for point in points:
            row, col = point['row'], point['column']
            cell = previous['neighbours'](z, row, col, {}, doc)
            adjacent = cell['adjacentM']
            inside = {d: h for d, h in adjacent.items() if d not in cell['outsideStrip']}
            indices.append(len(switches))
            switches.append(dict(**point, heightM=height, fromGELm=step-10, toGELm=step,
                                 adjacentM=adjacent, outsideStrip=cell['outsideStrip'],
                                 profile=prior['contacts'](inside, levels[step]),
                                 full=prior['contacts'](adjacent, levels[step]),
                                 nextFull=prior['contacts'](adjacent, levels[step+10])
                                 if step+10 in levels else None))
        for a, b in combinations(indices, 2):
            pair = [switches[a], switches[b]]
            complete = all(not cell['full']['missing'] for cell in pair)
            counts = {scope: [[len(cell[scope][k]) for k in ('direct', 'diagonal')] for cell in pair]
                      if pair[0][scope] is not None else None for scope in ('full', 'nextFull')}
            delta = abs(counts['full'][0][0]-counts['full'][1][0]) if complete else None
            pairs.append(dict(indices=[a, b], heightM=height, toGELm=step, complete=complete,
                              directDifference=delta, **counts))

    counts_by_step = {}
    for step in report:
        selected = [s for s in switches if s['toGELm'] == step]
        if len(selected) != curve['wet'][step//10]-curve['wet'][step//10-1]:
            raise ValueError('Switch count disagrees with GTDR curve')
        counts_by_step[f'{step-10}-{step}'] = dict(changes=len(selected),
                                                  profile=prior['counts'](selected, 'profile'),
                                                  full=prior['counts'](selected, 'full'))

    def position(i):
        return switches[i]['row'], switches[i]['column']

    eligible = [pair for pair in pairs if pair['complete']]
    if eligible:
        winner = min(eligible, key=lambda p: (-p['directDifference'], p['toGELm'],
                                              *map(position, p['indices'])))
        examples = winner['indices']
    elif peak:
        examples = [min((i for i, s in enumerate(switches) if s['toGELm'] == peak[0][1]),
                        key=position)]
    else:
        examples = []
    summary = dict(groups=sum(len(points) > 1 for points in groups.values()), total=len(pairs),
                   complete=len(eligible), distinctDirect=sum(p['directDifference'] > 0 for p in eligible))
    return dict(missingCells=missing, switches=switches, switchCounts=counts_by_step, pairs=pairs,
                pairSummary=summary, strongestStepGELm=peak[0] if peak else None, exampleIndices=examples)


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
    bounds = profile['strip'](JOB, z, {}, transform)
    curve = previous['series'](z[np.ix_(bounds['rows'], bounds['columns'])], all_levels)
    results = compare(bounds, z, all_levels, curve)
    positions = {100, 300, 310, 320, 500, 700}
    for interval in curve['intervalsGELm']:
        positions.update(interval)
    for index in results['exampleIndices']:
        step = results['switches'][index]['toGELm']
        positions.update((step-10, step, step+10, step+20))
    levels = {str(k): all_levels[k] for k in sorted(positions) if k in all_levels}
    doc = profile['strip'](JOB, z, levels, transform)
    if len(results['missingCells']) != doc['summary']['missing'] or any(
            curve['wet'][int(k)//10] != v['wet'] for k, v in doc['summary']['scenarios'].items()):
        raise ValueError('Inconsistent coverage')
    scale = dict(method='volume-at-distinct-elevations-v1', stepGELm=10, strips={JOB: curve},
                 levelM=[None]+[round(h, 6) for h in all_levels.values()])
    inputs = (priority.TERRAIN, priority.SCENARIOS, sources, profile['PREVIOUS'], previous['PREVIOUS'],
              previous['SCALE'], prior['baseline']['SOURCE'], prior['SOURCE'], SOURCE,
              g.SURVEY/(JOB+'-plan.md'))
    doc.update(method='gtdr-cell-centres-v1', group='control', referenceRadiusKm=profile['RADIUS_KM'],
               inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in inputs},
               levelsM=levels, primaryGELm=310, checkedPositions=len(curve['wet']), scale=scale,
               **results,
               limits=['Zero-based GTDR centres in [west,east) and (south,north]. No radar validity mask.',
                       'Known heights only, without area weighting. Equality is dry. GEL zero has no surface.',
                       'Curve index i represents 10*i metres of equivalent global water, not elapsed time.',
                       'Switches include all cells in equal-height pairs, all peak steps and the fixed '
                       'steps ending at 310 and 320 m. Pairs and exampleIndices refer to this array.',
                       'Full uses the eight surrounding cells including the outer rim. Profile uses the '
                       'strip alone. Both include neighbours changing in the same step.',
                       'Pairs give observed wet [edge,corner] counts for each cell at the new level and '
                       'one step later. Missing heights prevent ranking. No step follows 700 m.',
                       'Example maximizes absolute edge count difference at transition with complete data. '
                       'Ties use earliest step then row-major positions. Without a complete pair use '
                       'the first cell of the earliest positive peak. Pairs can share cells.',
                       'One hypothetical level on present relief. Adjacent wet centres establish neither '
                       'hydraulic connectivity nor a historical shoreline.'])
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
