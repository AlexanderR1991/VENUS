"""Recheck B151-320's GTDR curve and test lesson 079 at both fixed water steps."""
import argparse
from itertools import pairwise
import json
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g, visual_priority as priority


JOB = 'B151-320'
OUTPUT = Path(__file__).with_suffix('.json')
BASELINE = g.SURVEY/'B187-296-water.json'
SOURCE = BASELINE.with_suffix('.py')
previous = runpy.run_path(str(SOURCE))
profile = previous['profile233']
grid = previous['grid']
STEPS = (300, 310, 320)


def classify_neighbours(heights, level):
    """The centre has just turned wet. Require complete data for an isolation verdict."""
    result = dict(wet=[], dry=[], missing=[])
    for direction, height in heights.items():
        result[grid['classify'](height, level)].append(direction)
    result['isolated'] = None if not heights or result['missing'] else not result['wet']
    return result


def compare(doc, z, levels):
    """Visit centres in row-major order. Both neighbourhoods use the new level."""
    windows = {c: key for key, win in doc['windows'].items() for c in win['columns']}
    fixed = {str(k): levels[str(k)] for k in STEPS}
    switches = []
    for i, row in enumerate(doc['rows']):
        for j, col in enumerate(doc['columns']):
            h = grid['metres'](z[row, col])
            if h is None or not fixed['300'] <= h < fixed['320']:
                continue
            start, end = (300, 310) if h < fixed['310'] else (310, 320)
            level = fixed[str(end)]
            cell = previous['neighbours'](z, row, col, fixed, doc)
            inside = {d: v for d, v in cell['adjacentM'].items() if d not in cell['outsideStrip']}
            switches.append(dict(window=windows[col], latDeg=doc['latDeg'][i],
                                 lonEastDeg=doc['lonEastDeg'][j], fromGELm=start, toGELm=end,
                                 profile=classify_neighbours(inside, level),
                                 full=classify_neighbours(cell['adjacentM'], level), **cell))
    counts = {}
    for start, end in pairwise(STEPS):
        group = [s for s in switches if s['toGELm'] == end]
        entry = dict(changes=len(group))
        for scope in ('profile', 'full'):
            entry[scope] = dict(isolated=sum(s[scope]['isolated'] is True for s in group),
                                incomplete=sum(s[scope]['isolated'] is None for s in group),
                                missingNeighbours=sum(len(s[scope]['missing']) for s in group))
        counts[f'{start}-{end}'] = entry
    example = next((i for i, s in enumerate(switches)
                    if s['profile']['isolated'] and s['full']['isolated'] is False),
                   0 if switches else None)
    return dict(switches=switches, switchCounts=counts, exampleIndex=example)


def run():
    z, anchors = priority.load_terrain()
    all_levels = previous['model'](z)
    if any(abs(all_levels[k]-h) > 1e-5 for k, h in anchors.items()):
        raise ValueError('Fixed water levels disagree')
    levels = {str(k): anchors.get(k, all_levels[k]) for k in (100, *STEPS, 500, 700)}
    sources = g.ROOT/'atlas/sources.json'
    source = g.read(sources)
    transform = source['Left']['transform']
    if transform != source['Right']['transform']:
        raise ValueError('Different FMAP footprints')
    doc = profile['strip'](JOB, z, levels, transform)
    doc['group'] = 'control'
    old = g.read(BASELINE)
    if levels != old['levelsM'] or any(old['comparisons'][JOB][k] != v for k, v in doc.items()):
        raise ValueError('GTDR profile differs from B187-296')
    values = z[np.ix_(doc['rows'], doc['columns'])]
    curve = previous['series'](values, all_levels)
    scale = dict(method='volume-at-distinct-elevations-v1', stepGELm=10, strips={JOB: curve},
                 levelM=[None]+[round(h, 6) for h in all_levels.values()])
    if scale['levelM'] != old['scale']['levelM'] or curve != old['scale']['strips'][JOB]:
        raise ValueError('GTDR curve differs from B187-296')
    results = compare(doc, z, levels)
    if curve['fixedChanges'] != {k: v['changes'] for k, v in results['switchCounts'].items()}:
        raise ValueError('Switch list disagrees with curve')
    inputs = (priority.TERRAIN, priority.SCENARIOS, sources, profile['PREVIOUS'], previous['PREVIOUS'],
              previous['SCALE'], SOURCE, BASELINE, g.SURVEY/(JOB+'-plan.md'))
    doc.update(method='gtdr-cell-centres-v1', referenceRadiusKm=profile['RADIUS_KM'],
               inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in inputs},
               levelsM=levels, primaryGELm=310, scale=scale, checkedPositions=len(curve['wet']),
               **results,
               limits=['Zero-based GTDR centres in [west,east) and (south,north]. No radar validity mask.',
                       'Counts use known centres without area weighting. Equality is dry. GEL zero has no surface.',
                       'The 71 positions (index × 10 m GEL) were already available in B187-296.',
                       'Switches are ordered by row and column. Compare neighbours at the end of each step.',
                       'Profile uses only directions inside the strip. Full uses all eight. Missing heights '
                       'give null isolation. Missing neighbour counts are per switch.',
                       'Example is the first loss of apparent isolation, otherwise the first switch.',
                       'One hypothetical level on present relief, regardless of connectivity. '
                       'Neither actual water nor a historical shoreline is established.'])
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
    print(JOB, g.identity(result), result['checkedPositions'], 'positions', result['switchCounts'])
