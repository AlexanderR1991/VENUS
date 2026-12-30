"""Sampled GTDR heights versus every centre in B153-016. Offline, no new radar area."""
import argparse
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g, visual_priority as priority
from tools.survey_worker import publish_local


JOB = 'B153-016'
SOURCE = g.SURVEY/'B052-016-water.py'
OUTPUT = Path(__file__).with_suffix('.json')
SELECTION = g.SURVEY/(JOB+'-selection.json')
COMPARISONS = ('B166-280', 'B052-016')
prior = runpy.run_path(str(SOURCE))
baseline = prior['control']
model = prior['previous']


def coverage(doc, z, levels, transform, selected):
    """Match the 3 by 3 sampling positions to cells, retaining repeated probes."""
    current, = priority.features([JOB], [], z, levels)
    if any(selected.get(k) != v for k, v in current.items()):
        raise ValueError('Selection indicators changed')
    dx, _, west, _, dy, north = transform[:6]
    f = (np.arange(3)+.5)/3
    cells = []
    for tile in g.windows(JOB):
        x, y, w, h = tile['window']
        east = np.rad2deg((west+dx*(x+w*np.tile(f, 3)))/6051000)
        lat = np.rad2deg((north+dy*(y+h*np.repeat(f, 3)))/6051000)
        col = ((east+180) % 360 * (z.shape[1]/360)).astype(int)
        row = ((90-lat)*(z.shape[0]/180)).astype(int)
        cells.extend(zip(row.tolist(), col.tolist()))
    r, c = np.array(cells).T
    indicators = priority.indicators(z, levels, r, c)
    if len(cells) != current['samples'] or any(round(float(v.mean()), 6) != current[k]
                                                for k, v in indicators.items()):
        raise ValueError('Sampling positions disagree')
    footprint = {(i, j) for i in doc['rows'] for j in doc['columns']}
    unique = set(cells)
    sampled = {point for point, valid in zip(cells, indicators['valid']) if valid}
    unknown = baseline['grid']['MISSING']

    def stats(points):
        heights = [int(z[r, c]) for r, c in points if z[r, c] != unknown]
        return dict(total=len(points), missing=len(points)-len(heights),
                    dry700=sum(h >= levels[700] for h in heights),
                    wet700=sum(h < levels[700] for h in heights),
                    minM=min(heights, default=None), maxM=max(heights, default=None))

    # Supplemental check. The relief and coast indicators also read four surrounding
    # positions per probe. These reads do not enter the direct dry count.
    latitude = np.deg2rad(90-(r+.5)*180/len(z))
    stride = np.rint(1/np.cos(latitude)).astype(int)
    support = set(unique)
    for (row, col), step in zip(cells, stride.tolist(), strict=True):
        support.update(((row-1, col), (row+1, col), (row, (col-step) % z.shape[1]),
                        (row, (col+step) % z.shape[1])))
    check = dict(unique=len(support), inside=stats(support & footprint), outside=stats(support-footprint),
                 unseen=stats(footprint-support))
    return dict(indicators=current, centres=[list(p) for p in cells], unique=len(unique), neighbourCheck=check,
                validSamples=int(indicators['valid'].sum()), drySamples=int(indicators['dry'].sum()),
                external=sorted(map(list, unique-footprint)), covered=stats(footprint & sampled),
                other=stats(footprint-sampled))


def compare(doc, z, levels, cells, offset):
    """Include the global profile minimum even if it is not on the rim."""
    record = prior['compare'](doc, z, levels, cells, offset)
    lowest = min(cells, key=lambda p: p['heightM'])
    thresholds = {k: v-offset for k, v in levels.items()}
    at700 = prior['prior']['contacts'](lowest['adjacentM'], thresholds[700])
    record['lowest'] = dict(**prior['transition'](lowest, thresholds),
                            gap700M=round(lowest['heightM']-thresholds[700], 6),
                            neighbours700={k: at700[k] for k in ('direct', 'diagonal', 'dry', 'missing')})
    record['minimumCells'] = [baseline['xy'](p) for p in cells if p['heightM'] == lowest['heightM']]
    record['isolatedInStrip'] = []
    for c in cells:
        event = prior['transition'](c, thresholds)
        if event['toGELm'] is not None and event['profile']['isolated']:
            record['isolatedInStrip'].append(event)
    return record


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
    fixed = {str(k): levels[k] for k in (10, 50, 100, 300, 310, 320, 500, 640, 700)}
    doc = prior['strip'](JOB, z, fixed, transform)
    cells = baseline['sample'](doc, z)
    result = compare(doc, z, levels, cells, 0)
    curve = result.pop('curve')
    if len(result['missingCells']) != doc['summary']['missing'] or any(
            curve['wet'][int(k)//10] != v['wet'] for k, v in doc['summary']['scenarios'].items()):
        raise ValueError('Inconsistent coverage')
    scale = dict(method='volume-at-distinct-elevations-v1', stepGELm=10, strips={JOB: curve},
                 levelM=[None]+[round(v, 6) for v in levels.values()])
    for other in COMPARISONS:
        ref = prior['strip'](other, z, {}, transform)
        sample = model['series'](z[np.ix_(ref['rows'], ref['columns'])], levels)
        sample['dry'] = [sample['valid']-n for n in sample['wet']]
        scale['strips'][other] = sample
    inputs = (priority.TERRAIN, priority.SCENARIOS, sources, prior['profile']['PREVIOUS'],
              model['PREVIOUS'], model['SCALE'], prior['prior']['baseline']['SOURCE'],
              prior['prior']['SOURCE'], baseline['baseline']['SOURCE'], baseline['SOURCE'],
              prior['SOURCE'], SOURCE, SELECTION, g.SURVEY/(JOB+'-plan.md'))
    doc.update(method='gtdr-cell-centres-v1', group=chosen['group'], referenceRadiusKm=prior['profile']['RADIUS_KM'],
               inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in inputs},
               levelsM=fixed, primaryGELm=310, checkedPositions=len(curve['wet']), scale=scale,
               probes=coverage(doc, z, levels, transform, chosen),
               **result, sensitivity=[compare(doc, z, levels, cells, shift) for shift in (-.5, .5)],
               limits=['Zero-based [row,column] GTDR centres in [west,east) and (south,north]. '
                       'Missing heights excluded. Counts are unweighted and separate from radar coverage.',
                       'Index i denotes 10*i metres of equivalent global water. Zero has no water surface. '
                       'A sample at the model level stays dry. The model establishes no historical coastline.',
                       'Offsets in metres apply to all local heights and neighbours at fixed model levels. '
                       'Recorded heights stay unshifted. Positive gaps are above the model surface.',
                       'The lowest centre is selected in raster order among ties. Full neighbourhoods include '
                       'all eight adjacent centres. Contacts at first wet step include simultaneous switches.',
                       'Probes retain nine positions per FMAP window in raster order. Covered and other '
                       'partition the profile into distinct centres with and without a valid direct sample. '
                       'NeighbourCheck describes the additional height reads by the coastal and relief '
                       'indicators. These do not count as direct dry probes. Selection and control '
                       'share the same height model.'])
    return doc


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    result = run()
    if parser.parse_args().write:
        publish_local(result, OUTPUT)
    if g.read(OUTPUT) != result:
        raise SystemExit('Model comparison differs in '+OUTPUT.name)
    print(JOB, g.identity(result), result['checkedPositions'], 'positions')
