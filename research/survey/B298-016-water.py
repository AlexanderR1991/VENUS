"""GTDR dry fractions, extreme heights and the last dry boundary in B298-016."""
import argparse
import math
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g, visual_priority as priority
from tools.survey_worker import publish_local


JOB = 'B298-016'
SOURCE = g.SURVEY/'B153-016-water.py'
OUTPUT = Path(__file__).with_suffix('.json')
SELECTION = g.SURVEY/(JOB+'-selection.json')
prior = runpy.run_path(str(SOURCE))
# Use an isolated copy of the archived planner check with the new strip ID.
coverage = prior['coverage']
coverage.__globals__['JOB'] = JOB
profile = prior['prior']
model = prior['model']
RADIUS = profile['profile']['RADIUS_KM']


def distance(a, b):
    """Great-circle distance between two GTDR cell centres in km."""
    lat, other = (math.radians(p['latDeg']) for p in (a, b))
    dl = math.radians(a['lonEastDeg'] - b['lonEastDeg'])
    h = math.sin((lat-other)/2)**2 + math.cos(lat)*math.cos(other)*math.sin(dl/2)**2
    return 2*RADIUS*math.asin(math.sqrt(min(1., h)))


def extreme(cells, probes, pick):
    """Report all ties in raster order and the nearest direct sample to each."""
    height = pick(p['heightM'] for p in cells)
    sample = pick(p['heightM'] for p in probes)
    def point(p):
        return [p['row'], p['column']]
    marks = []
    for p in cells:
        if p['heightM'] == height:
            nearby = min(probes, key=lambda q: (distance(p, q), point(q)))
            marks.append(dict(cell=point(p), nearestProbe=point(nearby),
                              nearestHeightM=nearby['heightM'], distanceKm=round(distance(p, nearby), 6)))
    return dict(heightM=height, cells=marks, probeHeightM=sample, errorM=sample-height,
                probeCells=[point(p) for p in probes if p['heightM'] == sample])


def curve(cells, thresholds):
    series = model['series']([c['heightM'] for c in cells], thresholds)
    series['dry'] = [series['valid']-n for n in series['wet']]
    series['dryFraction'] = [round(n/series['valid'], 8) for n in series['dry']]
    return series


def compare(cells, probes, levels, offset):
    """Keep global levels fixed, including for all eight neighbours at the rim."""
    thresholds = {k: v-offset for k, v in levels.items()}
    full, sample = (curve(points, thresholds) for points in (cells, probes))
    difference = [s/sample['valid']-f/full['valid']
                  for s, f in zip(sample['dry'], full['dry'], strict=True)]
    peak = max(range(len(difference)), key=lambda i: abs(difference[i]))
    before = max(i*10 for i, count in enumerate(full['dry']) if count)
    after = full['allWetGELm']
    if after is not None and after != before+10:
        raise ValueError('Non-consecutive final transition')

    def describe(cell, step):
        def dry(h):
            return step == 0 or h >= thresholds[step]
        sides = cell['adjacentM']
        return dict(gapM=round(cell['heightM']-thresholds[step], 6) if step else None,
                    dryInside=[d for d, h in sides.items() if h is not None and dry(h)
                               and d not in cell['outsideStrip']],
                    dryOutside=[d for d, h in sides.items() if h is not None and dry(h)
                                and d in cell['outsideStrip']],
                    missing=[d for d, h in sides.items() if h is None])

    last = [dict(**c, before=describe(c, before), after=describe(c, after) if after else None)
            for c in cells if before == 0 or c['heightM'] >= thresholds[before]]
    dry700 = [dict(row=c['row'], column=c['column'], gapM=round(c['heightM']-thresholds[700], 6))
              for c in cells if c['heightM'] >= thresholds[700]]
    if len(last) != full['dry'][before//10] or len(dry700) != full['dry'][-1]:
        raise ValueError('Inconsistent dry set')
    return dict(offsetM=offset, curve=full, probeCurve=sample,
                largestFractionError=dict(gelM=peak*10, percentagePoints=round(100*difference[peak], 6)),
                lastDry=dict(fromGELm=before, toGELm=after, cells=last), dry700=dry700,
                highestGap700M=round(max(c['heightM'] for c in cells)-thresholds[700], 6))


def rim(doc, z, levels):
    """Illustration chosen after the census. Extend the dry run at GEL 310 south by one row."""
    edge = doc['rows'][-1]
    cols = [c for c in doc['columns'] if z[edge, c] >= levels[310]]
    if not cols or np.any(np.diff(cols) != 1):
        raise ValueError('Expected one continuous dry run at the southern edge')
    rows = doc['rows']+[edge+1]
    values = z[np.ix_(rows, cols)]
    missing = values == prior['baseline']['grid']['MISSING']
    outside = model['series'](values[-1], levels)
    lon = dict(zip(doc['columns'], doc['lonEastDeg'], strict=True))
    return dict(exploratory=True, addedAreaKm2=0, selectedGELm=310,
                rows=rows, columns=cols, outsideRow=edge+1,
                latDeg=[90-(r+.5)*180/len(z) for r in rows], lonEastDeg=[lon[c] for c in cols],
                heightsM=np.where(missing, None, values).tolist(), validOutside=outside['valid'],
                dryOutside=[outside['valid']-n for n in outside['wet']])


def run():
    z, anchors = priority.load_terrain()
    selection = g.read(SELECTION)
    chosen, = [p for p in selection['picks'] if p['job'] == JOB]
    if (selection['gtdrSha256'] != g.digest(priority.TERRAIN.read_bytes()) or
            selection['scenariosSha256'] != g.digest(priority.SCENARIOS.read_bytes())):
        raise ValueError('Selection input changed')
    levels = model['model'](z)
    if any(abs(levels[k]-v) > 1e-5 for k, v in anchors.items()):
        raise ValueError('Inconsistent levels')
    levels.update(anchors)
    sources = g.ROOT/'atlas/sources.json'
    source = g.read(sources)
    transform = source['Left']['transform']
    if transform != source['Right']['transform']:
        raise ValueError('Different FMAP footprints')
    fixed = {str(k): levels[k] for k in (10, 30, 40, 80, 100, 300, 310, 320, 330, 340, 360, 370, 380, 500, 700)}
    doc = profile['strip'](JOB, z, fixed, transform)
    cells = prior['baseline']['sample'](doc, z)
    missing = [[r, c] for r in doc['rows'] for c in doc['columns'] if z[r, c] == prior['baseline']['grid']['MISSING']]
    samples = coverage(doc, z, levels, transform, chosen)
    by_cell = {(p['row'], p['column']): p for p in cells}
    probes = [by_cell[tuple(p)] for p in samples['centres'] if tuple(p) in by_cell]
    if len(probes) != samples['validSamples'] or len(probes) != samples['unique'] or samples['external']:
        raise ValueError('Need distinct, valid probes inside this strip')
    result = compare(cells, probes, levels, 0)
    full = result.pop('curve')
    if (result['probeCurve']['dry'][-1] != samples['drySamples'] or
            len(missing) != doc['summary']['missing'] or
            any(full['wet'][int(k)//10] != v['wet'] for k, v in doc['summary']['scenarios'].items())):
        raise ValueError('Inconsistent coverage')
    scale = dict(method='volume-at-distinct-elevations-v1', stepGELm=10, strips={JOB: full},
                 levelM=[None]+[round(v, 6) for v in levels.values()])
    inputs = (priority.TERRAIN, priority.SCENARIOS, sources, profile['profile']['PREVIOUS'],
              model['PREVIOUS'], model['SCALE'], profile['prior']['baseline']['SOURCE'],
              profile['prior']['SOURCE'], prior['baseline']['baseline']['SOURCE'],
              prior['baseline']['SOURCE'], profile['SOURCE'], prior['SOURCE'], SOURCE,
              SELECTION, g.SURVEY/(JOB+'-plan.md'), Path(__file__).resolve())
    doc.update(method='gtdr-cell-centres-v1', group=chosen['group'], referenceRadiusKm=RADIUS,
               inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in inputs},
               levelsM=fixed, primaryGELm=310, checkedPositions=len(full['wet']), scale=scale,
               missingCells=missing, probes=samples, southRim=rim(doc, z, levels),
               extremes=dict(minimum=extreme(cells, probes, min), maximum=extreme(cells, probes, max)),
               **result, sensitivity=[compare(cells, probes, levels, shift) for shift in (-.5, .5)],
               limits=['Zero-based GTDR centres [row,column] within [west,east) and (south,north]. '
                       'Counts are unweighted and separate from radar coverage. Missing heights are excluded.',
                       'Index i denotes 10*i metres of equivalent global water. At zero all known centres '
                       'are dry. Equality with the level stays dry. The model establishes no historical shore.',
                       'Errors are probe minus full strip. Largest absolute fraction error uses the earliest '
                       'tie. Distances join cell centres on a sphere, with nearest ties in raster order.',
                       'Direct probes and the surrounding indicators come from the same grid. The planner '
                       'uses latitude-adjusted east-west steps. The rim test uses immediate neighbours.',
                       'LastDry covers every centre dry at the last nonempty setting. Directions are relative '
                       'to the centre. Exterior neighbours are not counted as strip samples.',
                       'SouthRim is a post hoc illustration at nominal heights. The extra row is excluded '
                       'from the strip counts at all levels.',
                       'Offsets in metres apply to all local heights and neighbours at fixed model levels. '
                       'Reported heights stay unshifted. Gaps include offsets and are positive above water. '
                       'The half-metre test is a rounding sensitivity check, not a measure of uncertainty.'])
    return doc


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    result = run()
    if parser.parse_args().write and not OUTPUT.exists():
        publish_local(result, OUTPUT)
    if g.read(OUTPUT) != result:
        raise SystemExit('Model comparison differs in '+OUTPUT.name)
    print(JOB, g.identity(result), result['checkedPositions'], 'positions')
