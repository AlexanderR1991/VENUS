"""Lesson 112. Compare all GTDR rows with the immediate rim at fixed water levels."""
import argparse
import json
import math
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g, visual_priority as priority
from tools.survey_worker import publish_local


JOB = 'B052-016'
OUTPUT = Path(__file__).with_suffix('.json')
SOURCE = g.SURVEY/'B166-280-water.py'
COMPARISONS = ('B166-280', 'B180-048', 'B194-104')
control = runpy.run_path(str(SOURCE))
profile = control['profile']
previous = control['previous']
prior = control['prior']


def strip(job, z, levels, transform):
    """Use the half-open FMAP bounds. This band intersects four GTDR rows."""
    boxes = {t['id']: profile['extent'](t['window'], transform) for t in g.windows(job)}
    first, *_, last = boxes.values()
    bounds = dict(first, east=last['east'])
    height, width = z.shape
    lat = 90-(np.arange(height)+.5)*180/height
    lon = ((np.arange(width)+.5)*360/width - 180) % 360
    rows = np.flatnonzero((bounds['south'] < lat) & (lat <= bounds['north']))
    cols = np.flatnonzero((bounds['west'] <= lon) & (lon < bounds['east']))
    if not len(rows) or not len(cols) or not np.all(np.diff(cols) == 1):
        raise ValueError('Need a contiguous strip with GTDR centres')
    windows, grouped = {}, []
    for key, box in boxes.items():
        if (box['north'], box['south']) != (bounds['north'], bounds['south']):
            raise ValueError('Non-horizontal strip')
        inside = cols[(lon[cols] >= box['west']) & (lon[cols] < box['east'])]
        grouped.extend(inside.tolist())
        windows[key] = dict(boundsDeg=box, columns=inside.tolist(),
                            **profile['summary'](z[np.ix_(rows, inside)], levels))
    if grouped != cols.tolist():
        raise ValueError('Ambiguous assignment of GTDR cells')
    mid = (bounds['north']+bounds['south'])/2
    length = math.radians(bounds['east']-bounds['west'])*profile['RADIUS_KM']*math.cos(math.radians(mid))
    values = z[np.ix_(rows, cols)]
    return dict(job=job, addedAreaKm2=0, boundsDeg=bounds, referenceLatitudeDeg=mid,
                lengthKm=round(length, 6), summary=profile['summary'](values, levels), windows=windows,
                rows=rows.tolist(), latDeg=lat[rows].tolist(), columns=cols.tolist(),
                lonEastDeg=lon[cols].tolist(), heightsM=np.where(values == control['grid']['MISSING'],
                                                                 None, values).tolist())


def transition(cell, thresholds):
    """Separate wet neighbours already present from those switching in the same step."""
    h = cell['heightM']
    step = next((k for k, level in thresholds.items() if h < level), None)
    if step is None:
        return dict(**cell, toGELm=None)
    adjacent = cell['adjacentM']
    inside = {d: v for d, v in adjacent.items() if d not in cell['outsideStrip']}
    level = thresholds[step]
    full = prior['contacts'](adjacent, level)
    earlier = [d for d in full['wet'] if step > 10 and adjacent[d] < thresholds[step-10]]
    return dict(**cell, fromGELm=step-10, toGELm=step, gapAtSwitchM=round(h-level, 6),
                profile=prior['contacts'](inside, level), full=full, earlierWet=earlier,
                sameStep=[d for d in full['wet'] if d not in earlier])


def compare(doc, z, levels, cells, offset):
    result = control['compare'](doc, z, levels, cells, offset)
    # The earlier packet retains all equal-height pairs, including dry pairs.
    # Keep one set of pair coordinates and avoid repeating large per-cell tables.
    pairs = result['pairs']
    for pair in pairs:
        del pair['indices']
    thresholds = {k: v-offset for k, v in levels.items()}
    edge = min((c for c in cells if c['outsideStrip']), key=lambda c: c['heightM'])
    changes = [transition(c, thresholds) for c in cells]
    wet = [s for s in changes if s['toGELm'] is not None]
    first = result['curve']['firstWetGELm']
    initial = [s for s in wet if s['toGELm'] == first]
    if len(wet) != result['curve']['wet'][-1] or (first and len(initial) != result['curve']['wet'][first//10]):
        raise ValueError('Transition counts disagree with profile')
    # Check every first transition, including the ones outside the fixed comparison steps.
    resolved = [s for s in wet if s['profile']['isolated'] and s['full']['isolated'] is False]
    return dict(offsetM=offset, curve=result['curve'], lowestRim=transition(edge, thresholds),
                firstChange=initial, missingCells=result['missingCells'],
                neighbourhoods=result['neighbourhoods'], pairs=pairs, ranking=result['ranking'],
                pairSummary=result['pairSummary'], switchCounts=result['switchCounts'],
                contactCounts={scope: prior['counts'](wet, scope) for scope in ('profile', 'full')},
                isolatedOnlyInStrip=resolved)


def run():
    z, anchors = priority.load_terrain()
    levels = previous['model'](z)
    if any(abs(levels[k]-h) > 1e-5 for k, h in anchors.items()):
        raise ValueError('Fixed water levels disagree')
    levels.update(anchors)
    sources = g.ROOT/'atlas/sources.json'
    source = g.read(sources)
    transform = source['Left']['transform']
    if transform != source['Right']['transform']:
        raise ValueError('Different FMAP footprints')
    fixed = {str(k): levels[k] for k in (40, 50, 60, 90, 100, 300, 310, 320, 500, 630, 640, 700)}
    doc = strip(JOB, z, fixed, transform)
    cells = control['sample'](doc, z)
    result = compare(doc, z, levels, cells, 0)
    curve = result.pop('curve')
    if len(result['missingCells']) != doc['summary']['missing'] or any(
            curve['wet'][int(k)//10] != v['wet'] for k, v in doc['summary']['scenarios'].items()):
        raise ValueError('Inconsistent coverage')
    scale = dict(method='volume-at-distinct-elevations-v1', stepGELm=10, strips={JOB: curve},
                 levelM=[None]+[round(h, 6) for h in levels.values()])
    for other in COMPARISONS:
        ref = strip(other, z, {}, transform)
        sample = previous['series'](z[np.ix_(ref['rows'], ref['columns'])], levels)
        sample['dry'] = [sample['valid']-n for n in sample['wet']]
        scale['strips'][other] = sample
    inputs = (priority.TERRAIN, priority.SCENARIOS, sources, profile['PREVIOUS'], previous['PREVIOUS'],
              previous['SCALE'], prior['baseline']['SOURCE'], prior['SOURCE'], control['baseline']['SOURCE'],
              control['SOURCE'], SOURCE, g.SURVEY/(JOB+'-plan.md'))
    doc.update(method='gtdr-cell-centres-v1', group='world', referenceRadiusKm=profile['RADIUS_KM'],
               inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in inputs},
               levelsM=fixed, primaryGELm=310, checkedPositions=len(curve['wet']), scale=scale,
               **result, sensitivity=[compare(doc, z, levels, cells, shift) for shift in (-.5, .5)],
               limits=['Zero-based GTDR centres [row,column] in [west,east) and (south,north]. '
                       'Counts are neither area weighted nor masked for radar validity.',
                       'Index i gives 10*i metres of equivalent global water. Zero has no water surface. '
                       'A known height equal to the model level stays dry. Missing heights remain unknown.',
                       'Offsets in metres affect local centres and all neighbours, including the outside rim. '
                       'Recorded heights stay unshifted. Gaps include the offset. Global levels remain fixed.',
                       'Lowest rim uses the first minimum in raster order along the four profile edges. '
                       'First change includes every centre crossing in the first nonempty step.',
                       'Profile omits external neighbours. Full includes them. At each first wet step, '
                       'earlierWet lists neighbours already wet, sameStep the newly wet neighbours. '
                       'Shared 10 m steps do not imply equal threshold heights or hydraulic connection.',
                       'Contact counts cover all transitions. IsolatedOnlyInStrip requires complete data. '
                       'Equal-height pair counts are [edges,corners]. Ranking favours larger absolute '
                       'edge-count differences at transition, then earlier steps and raster order.',
                       'The scenarios do not establish historic coastlines.'])
    return doc


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Create new evidence, never replace it')
    args = parser.parse_args()
    result = run()
    if args.write:
        publish_local(result, OUTPUT)
    if g.read(OUTPUT) != result:
        raise SystemExit('Model comparison differs in '+OUTPUT.name)
    print(JOB, g.identity(result), result['checkedPositions'], 'positions', result['pairSummary'])
