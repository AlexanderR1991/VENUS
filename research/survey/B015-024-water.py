"""B015-024. Compare wet fractions and whole-window classes at four model levels.

Run from the root with PYTHONPATH=. python research/survey/B015-024-water.py --check.
Omit --check to emit the complete JSON report. All data are local to the repository.
"""
import argparse
import json
import math
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g, visual_priority as planner
from tools.radar_reading import native_heights
from tools.scan_footprints import extent
from tools.survey_stereo import stereo_extent

JOB = 'B015-024'
OUTPUT = Path(__file__).with_suffix('.json')
SELECTION = g.SURVEY / (JOB + '-selection.json')
SOURCE = g.SURVEY / 'B036-056-water.py'
prior = runpy.run_path(str(SOURCE))
GEL, MISSING = prior['GEL'], prior['MISSING']
STAGES = ('probes', 'comparison', 'native', 'interpolated')


def classify(record):
    """Classify the count of valid cell centres strictly below each model level."""
    n = record['valid']
    if not n or any(not 0 <= wet <= n for wet in record['wet']):
        raise ValueError('Invalid count of wet or valid positions')
    record['wetShare'] = [round(wet/n, 8) for wet in record['wet']]
    record['classes'] = ['dry' if wet == 0 else 'wet' if wet == n else 'mixed'
                         for wet in record['wet']]
    return record


def changes(windows, start, end):
    result = []
    for i, gel in enumerate(GEL):
        swaps = {}
        for record in windows:
            before, after = record[start]['classes'][i], record[end]['classes'][i]
            if before != after:
                swaps[record['id']] = [before, after]
        result.append(dict(gelM=gel, count=len(swaps), windows=swaps))
    return result


def boundary(windows, native, levels, levels_v2):
    """Post-hoc control. Swap the levels without resampling the native heights."""
    gel = '700'
    v, = [w for w in windows if w['id'] == 'V015-025']
    raw, rows, cols = prior['cells'](native, v['boundsDeg'])
    dry = np.argwhere((raw != MISSING) & (raw >= levels_v2[gel]))
    dry_cells = [[int(rows[i]), int(cols[j]), int(raw[i, j])] for i, j in dry]
    return dict(postHoc=True, window=v['id'], gelM=int(gel),
                firstRowCol=[int(rows[0]), int(cols[0])], shape=list(raw.shape),
                dryRowColHeightM=dry_cells,
                dryAtComparisonLevel=int(np.count_nonzero((raw != MISSING) & (raw >= levels[gel]))))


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
        lat = (box['north'] + box['south']) / 2
        if round(tile['window'][2] * math.cos(math.radians(lat))) != 1536 or tile['window'][3] != 768:
            raise ValueError('Unexpected metric shape')
        probes, ri, ci = prior['probes'](comparison, box)
        positions.extend((int(i), int(j)) for i in ri for j in ci)
        coarse, _, _ = prior['cells'](comparison, box)
        raw, rows, cols = prior['cells'](native, box)
        dense = prior['interpolate'](native, box)
        r, c = np.unravel_index(np.argmin(np.where(raw == MISSING, np.inf, raw)), raw.shape)
        windows.append(dict(id=tile['id'], boundsDeg=box, probeRows=ri.tolist(), probeCols=ci.tolist(),
                            probeHeightsM=np.where(probes == MISSING, None, probes).tolist(),
                            nativeMinRowCol=[int(rows[r]), int(cols[c])],
                            probes=classify(prior['stats'](probes, levels)),
                            comparison=classify(prior['stats'](coarse, levels)),
                            native=classify(prior['stats'](raw, levels_v2)),
                            interpolated=classify(prior['stats'](dense, levels_v2))))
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
    pairs = [*zip(STAGES, STAGES[1:]), ('probes', 'native')]
    transitions = {a + 'To' + b.title(): changes(windows, a, b) for a, b in pairs}
    paths = [SELECTION, g.SURVEY/(JOB+'-plan.md'), planner.TERRAIN, planner.SCENARIOS,
             prior['SOURCES'], prior['MANIFEST'], g.ROOT/'site/terrain-model.mjs',
             g.ROOT/'site/water-model.js', SOURCE, Path(__file__).resolve()]
    return dict(job=JOB, addedAreaKm2=0, primaryGELm=700, gelM=list(GEL),
                inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in paths},
                nativeSource=g.read(prior['MANIFEST'])['source'], comparisonLevelM=levels,
                nativeLevelM={k: round(v, 6) for k, v in levels_v2.items()},
                probeIndicators=sample, distinctProbes=len(set(positions)), metricShape=[768, 1536],
                stereoExtentXYWH=stereo_extent(tiles), stereoDataChecked=False,
                summary=summary, classChanges=transitions, windows=windows,
                boundary=boundary(windows, native, levels, levels_v2),
                limits=[
                    'Heights are metres relative to a sphere of radius 6051 km. Model water volumes '
                    'use latitude-weighted valid cells on each global grid.',
                    'Arrays follow gelM. Wet means strictly below the level. Classes dry, mixed and '
                    'wet mean none, some or all valid positions below it. Fractions use unweighted '
                    'position counts independent of radar masks. They do not measure area.',
                    'Planner probes and comparison use 2048 × 1024. Native and interpolated use '
                    '8192 × 4096. Comparison to native changes both grid and water level.',
                    'Bounds are [west,east) and (south,north]. Indices are zero-based. Native steps '
                    'here are about 4.64 km north to south and 1.16 km east to west. Bilinear '
                    'interpolation at 75 m reuses observations and may include outside neighbours.',
                    'The model does not establish a historical shoreline. Stereo bounds describe '
                    'geometry only. This height audit does not measure radar coverage.'])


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
