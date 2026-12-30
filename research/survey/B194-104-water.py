"""Lesson 082. Compare edge and corner contacts at two fixed steps and the earliest peak."""
import argparse
import json
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g, visual_priority as priority


JOB = 'B194-104'
OUTPUT = Path(__file__).with_suffix('.json')
SOURCE = g.SURVEY/'B151-320-water.py'
baseline = runpy.run_path(str(SOURCE))
previous = baseline['previous']
profile = baseline['profile']
FIXED = [(300, 310), (310, 320)]
DIRECT = ('N', 'E', 'S', 'W')
CONTACTS = ('direct', 'diagonalOnly', 'isolated', 'unknown')


def contacts(heights, level):
    """Lists enumerate wet neighbours. The final categories are mutually exclusive."""
    result = baseline['classify_neighbours'](heights, level)
    direct = [d for d in result['wet'] if d in DIRECT]
    diagonal = [d for d in result['wet'] if d not in DIRECT]
    if result['isolated'] is None:
        contact = 'unknown'
    elif direct:
        contact = 'direct'
    elif diagonal:
        contact = 'diagonalOnly'
    else:
        contact = 'isolated'
    return dict(**result, direct=direct, diagonal=diagonal, contact=contact)


def counts(switches, scope):
    states = [s[scope] for s in switches]
    return dict(missingNeighbours=sum(len(s['missing']) for s in states),
                **{k: sum(s['contact'] == k for s in states) for k in CONTACTS})


def compare(doc, z, levels, curve):
    windows = {c: key for key, win in doc['windows'].items() for c in win['columns']}
    centres, missing = [], []
    for i, row in enumerate(doc['rows']):
        for j, col in enumerate(doc['columns']):
            point = dict(window=windows[col], latDeg=doc['latDeg'][i], lonEastDeg=doc['lonEastDeg'][j])
            h = baseline['grid']['metres'](z[row, col])
            if h is None:
                missing.append(dict(row=row, column=col, **point))
            else:
                centres.append((row, col, h, point))
    peak = curve['intervalsGELm'][0] if curve['intervalsGELm'] else None
    steps = FIXED.copy()
    if peak and tuple(peak) not in steps:
        steps.append(tuple(peak))
    switches, totals = [], {}
    for start, end in steps:
        selected = {str(k): levels[str(k)] for k in (start, end) if k}
        level = levels[str(end)]
        group = []
        for r, c, h, point in centres:
            if h >= level or (start and h < levels[str(start)]):
                continue
            cell = previous['neighbours'](z, r, c, selected, doc)
            inside = {d: v for d, v in cell['adjacentM'].items() if d not in cell['outsideStrip']}
            group.append(dict(fromGELm=start, toGELm=end, **point, **cell,
                              profile=contacts(inside, level), full=contacts(cell['adjacentM'], level)))
        if len(group) != curve['wet'][end//10]-curve['wet'][start//10]:
            raise ValueError('Switch count disagrees with GTDR curve')
        totals[f'{start}-{end}'] = dict(changes=len(group), profile=counts(group, 'profile'),
                                       full=counts(group, 'full'))
        switches.extend(group)
    # Fixed steps precede the peak. A diagonal contact at the peak cannot outrank a fixed switch.
    example = next((i for i, s in enumerate(switches) if (s['fromGELm'], s['toGELm']) in FIXED
                    and s['full']['contact'] == 'diagonalOnly'), 0 if switches else None)
    return dict(missingCells=missing, switches=switches, switchCounts=totals,
                strongestStepGELm=peak, exampleIndex=example)


def run():
    z, anchors = priority.load_terrain()
    all_levels = previous['model'](z)
    if any(abs(all_levels[k]-h) > 1e-5 for k, h in anchors.items()):
        raise ValueError('Fixed water levels disagree')
    sources = g.ROOT/'atlas/sources.json'
    source = g.read(sources)
    transform = source['Left']['transform']
    if transform != source['Right']['transform']:
        raise ValueError('Different FMAP footprints')
    # Determine the earliest peak before choosing which levels to also report per window.
    bounds = profile['strip'](JOB, z, {}, transform)
    curve = previous['series'](z[np.ix_(bounds['rows'], bounds['columns'])], all_levels)
    positions = {100, 300, 310, 320, 500, 700}
    if curve['intervalsGELm']:
        positions.update(curve['intervalsGELm'][0])
    levels = {str(k): anchors.get(k, all_levels[k]) for k in sorted(positions) if k}
    doc = profile['strip'](JOB, z, levels, transform)
    results = compare(doc, z, levels, curve)
    if len(results['missingCells']) != doc['summary']['missing'] or any(
            curve['wet'][int(k)//10] != v['wet'] for k, v in doc['summary']['scenarios'].items()):
        raise ValueError('Inconsistent coverage')
    scale = dict(method='volume-at-distinct-elevations-v1', stepGELm=10, strips={JOB: curve},
                 levelM=[None]+[round(h, 6) for h in all_levels.values()])
    inputs = (priority.TERRAIN, priority.SCENARIOS, sources, profile['PREVIOUS'], previous['PREVIOUS'],
              previous['SCALE'], baseline['SOURCE'], SOURCE, g.SURVEY/(JOB+'-plan.md'))
    doc.update(method='gtdr-cell-centres-v1', group='coast', referenceRadiusKm=profile['RADIUS_KM'],
               inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in inputs},
               levelsM=levels, primaryGELm=310, checkedPositions=len(curve['wet']), scale=scale,
               **results,
               limits=['Zero-based GTDR centres in [west,east) and (south,north]. No radar validity mask.',
                       'Known heights only, without area weighting. Equality is dry. GEL zero has no surface.',
                       'Curve index i represents 10*i metres of equivalent global water, not elapsed time.',
                       'Test the two fixed steps and the earliest positive peak, without duplicating a step.',
                       'Profile uses neighbours in the strip. Full includes the outside rim. Contacts use '
                       'the end level and include neighbours that switched at the same step.',
                       'Direct means N/E/S/W. Diagonal only means at least one wet corner and no wet edge. '
                       'Missing neighbours are listed per switch and leave its classification unknown.',
                       'Example is the first diagonal-only switch in the full grid at a fixed step, '
                       'else the first fixed switch, else the first peak switch. Row-major within a step.',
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
    print(JOB, g.identity(result), result['checkedPositions'], 'positions', result['switchCounts'])
