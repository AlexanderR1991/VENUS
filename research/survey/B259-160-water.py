"""B259-160. Compare wet fractions and whole-window classes at four model levels.

Run from the root with PYTHONPATH=. python research/survey/B259-160-water.py --check.
Omit --check to emit the complete JSON report. All data are local to the repository.
"""
import argparse
import json
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g, visual_priority as planner
from tools.radar_reading import native_heights
from tools.scan_footprints import extent

JOB, SOUTH = 'B259-160', 'B260-160'
OUTPUT = Path(__file__).with_suffix('.json')
SELECTION = g.SURVEY / (JOB + '-selection.json')
SOURCE = g.SURVEY / 'B036-056-water.py'
prior = runpy.run_path(str(SOURCE))
GEL, MISSING = prior['GEL'], prior['MISSING']
STAGES = ('probes', 'comparison', 'native')
METHOD = g.SURVEY / 'B015-024-water.py'
audit = runpy.run_path(str(METHOD))
classify, changes = audit['classify'], audit['changes']


def bounds(job, transform):
    boxes = [extent(tile['window'], transform) for tile in g.windows(job)]
    if (len(boxes) != 8 or not 0 < boxes[0]['west'] < boxes[-1]['east'] < 180 or
            any(a['east'] != b['west'] or a['north'] != b['north'] or a['south'] != b['south']
                for a, b in zip(boxes, boxes[1:]))):
        raise ValueError('Expected eight adjacent windows between Greenwich and 180° E')
    return dict(boxes[0], east=boxes[-1]['east'])


def shared(native, levels, strips):
    # Intersect the actual footprints before testing centres. Match zero-based indices too.
    west = max(b['west'] for b in strips)
    east = min(b['east'] for b in strips)
    if west >= east or strips[0]['south'] != strips[1]['north']:
        raise ValueError('Expected a shared stretch of latitude')
    all_cols = [prior['cells'](native, b)[2] for b in strips]
    common = np.intersect1d(*all_cols)
    data = []
    for job, b in zip((JOB, SOUTH), strips, strict=True):
        box = dict(b, west=west, east=east)
        raw, rows, cols = prior['cells'](native, box)
        if not len(common) or not np.array_equal(cols, common):
            raise ValueError('Mismatched GTDR columns')
        sample = classify(prior['stats'](raw, levels))
        dry = [sample['valid'] - n for n in sample['wet']]
        sample.update(job=job, boundsDeg=box, firstRow=int(rows[0]), rows=len(rows), dry=dry,
                      dryShare=[round(n/sample['valid'], 8) for n in dry])
        # Keep the original N-S sampling in the two map comparisons.
        for gel in (100, 310):
            mask = [''.join('?' if h == MISSING else '+' if h >= levels[str(gel)] else '.'
                            for h in row) for row in raw]
            cells = ''.join(mask)
            if cells.count('+') != dry[GEL.index(gel)] or cells.count('?') != sample['missing']:
                raise ValueError('Mask and counts differ')
            sample['mask'+str(gel)] = mask
        sample['columnMaxM'] = [int(col.max()) if col.max() != MISSING else None for col in raw.T]
        data.append(sample)
    north, south = data
    if north['firstRow'] + north['rows'] != south['firstRow']:
        raise ValueError('Expected adjacent row intervals')
    differences = [round(100*(a/north['valid'] - b/south['valid']), 6)
                   for a, b in zip(north['dry'], south['dry'], strict=True)]
    return dict(primaryGELm=310, westDeg=west, eastDeg=east, firstCol=int(common[0]),
                columns=len(common), strips=data, northMinusSouthDryPercentagePoints=differences)


def run():
    selection = g.read(SELECTION)
    chosen, = selection['picks']
    comparison, anchors = planner.load_terrain()
    native = native_heights()
    levels, volume = prior['model'](comparison)
    levels_v2, volume_v2 = prior['model'](native)
    if (selection['job'] != JOB or selection['gtdrSha256'] != g.digest(planner.TERRAIN.read_bytes())
            or selection['scenariosSha256'] != g.digest(planner.SCENARIOS.read_bytes())
            or any(abs(levels[str(d)] - anchors[d]) > 1e-5 for d in GEL)
            or any(anchors[d] != selection['levelsM'][str(d)] for d in GEL)):
        raise ValueError('Planner inputs or water levels changed')
    levels = {str(d): anchors[d] for d in GEL}
    tiles = g.windows(JOB)
    meta = g.read(prior['SOURCES'])
    transform = meta['Left']['transform']
    if transform != meta['Right']['transform'] or len(tiles) != 8:
        raise ValueError('Different source geometry')

    windows, positions = [], []
    for tile in tiles:
        box = extent(tile['window'], transform)
        probes, ri, ci = prior['probes'](comparison, box)
        positions.extend((int(i), int(j)) for i in ri for j in ci)
        coarse, _, _ = prior['cells'](comparison, box)
        raw, rows, cols = prior['cells'](native, box)
        r, c = np.unravel_index(np.argmax(np.where(raw == MISSING, -np.inf, raw)), raw.shape)
        windows.append(dict(id=tile['id'], boundsDeg=box, probeRows=ri.tolist(), probeCols=ci.tolist(),
                            probeHeightsM=np.where(probes == MISSING, None, probes).tolist(),
                            nativeMaxRowCol=[int(rows[r]), int(cols[c])],
                            probes=classify(prior['stats'](probes, levels)),
                            comparison=classify(prior['stats'](coarse, levels)),
                            native=classify(prior['stats'](raw, levels_v2))))
    indices = np.array(positions).T
    indicators = planner.indicators(comparison, anchors, *indices)
    sample, = planner.features([JOB], [], comparison, anchors)
    if (any(sample[k] != chosen[k] for k in sample) or len(positions) != sample['samples']
            or any(round(float(v.mean()), 6) != sample[k] for k, v in indicators.items())):
        raise ValueError('Planner probes differ from the frozen selection')
    summary = {}
    for stage in STAGES:
        params = (levels, volume) if stage in ('probes', 'comparison') else (levels_v2, volume_v2)
        summary[stage] = classify(prior['total'](windows, stage, *params))
    strip, neighbour = [bounds(key, transform) for key in (JOB, SOUTH)]
    for stage, z, h in [('comparison', comparison, levels), ('native', native, levels_v2)]:
        check = classify(prior['stats'](prior['cells'](z, strip)[0], h))
        if any(summary[stage][k] != v for k, v in check.items()):
            raise ValueError('Per-window and whole-strip counts differ')
    native_stats = summary['native']
    native_stats['dry700'] = native_stats['valid'] - native_stats['wet'][GEL.index(700)]
    native_stats['maxMinusLevel700M'] = round(native_stats['maxM'] - levels_v2['700'], 6)
    pairs = [*zip(STAGES, STAGES[1:]), ('probes', 'native')]
    transitions = {a + 'To' + b.title(): changes(windows, a, b) for a, b in pairs}
    paths = [SELECTION, g.SURVEY/(JOB+'-plan.md'), planner.TERRAIN, planner.SCENARIOS,
             prior['SOURCES'], prior['MANIFEST'], METHOD,
             g.ROOT/'site/water-model.js', SOURCE, Path(__file__).resolve()]
    return dict(job=JOB, addedAreaKm2=0, primaryGELm=700, gelM=list(GEL),
                inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in paths},
                nativeSource=g.read(prior['MANIFEST'])['source'], comparisonLevelM=levels,
                nativeLevelM={k: round(v, 6) for k, v in levels_v2.items()},
                probeIndicators=sample, distinctProbes=len(set(positions)),
                boundsDeg={JOB: strip, SOUTH: neighbour},
                summary=summary, classChanges=transitions, windows=windows,
                commonLongitude=shared(native, levels_v2, (strip, neighbour)),
                limits=[
                    'Heights are metres relative to a sphere of radius 6051 km. Model water volumes '
                    'use latitude-weighted valid cells on each global grid.',
                    'Arrays follow gelM. Wet means strictly below the level. Classes dry, mixed and '
                    'wet mean none, some or all valid positions below it. Fractions use unweighted '
                    'position counts independent of radar masks. They do not measure area.',
                    'Probes and comparison use 2048 × 1024. Native and the shared interval use '
                    '8192 × 4096. Bounds are [west,east) and (south,north]. Indices are zero-based.',
                    'The primary comparison uses the same longitudes in both strips. In mask100 and mask310, '
                    '+ is at or above the model level, . below it, ? missing. Rows start in the north.',
                    'The model does not establish a historical shoreline.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    result = run()
    if parser.parse_args().check:
        if result != g.read(OUTPUT):
            raise SystemExit('Height comparison differs')
        print(JOB, g.identity(result))
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
