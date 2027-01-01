"""B036-056. Compare planner samples, two GTDR grids and terrain-viewer interpolation.

Run offline from the repository root with PYTHONPATH=. python
research/survey/B036-056-water.py --check. Without --check, print the JSON report.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from tools import survey_grid as g, visual_priority as planner
from tools.radar_reading import native_heights
from tools.scan_footprints import extent
from tools.survey_stereo import stereo_extent

JOB = 'B036-056'
GEL = (100, 310, 500, 700)
MISSING = -32768
OUTPUT = Path(__file__).with_suffix('.json')
SELECTION = g.SURVEY / (JOB + '-selection.json')
SOURCES = g.ROOT / 'atlas/sources.json'
MANIFEST = g.ROOT / 'site/media/gtdr-v2/manifest.json'


def model(z):
    """Integrate only measured, latitude-weighted cells, as in site/water-model.js."""
    area = np.zeros(20000)
    for i, row in enumerate(z):
        bins = row[row != MISSING].astype('i4') + 4000
        area += np.bincount(bins, minlength=area.size) * math.sin(math.pi * (i + .5) / len(z))
    heights = np.flatnonzero(area) - 4000
    share = np.cumsum(area[area > 0]) / area.sum()
    volume = np.r_[0., np.cumsum(share[:-1] * np.diff(heights))]
    if volume[-1] < max(GEL):
        raise ValueError('Water levels outside the height distribution')
    levels = {str(d): float(np.interp(d, volume, heights)) for d in GEL}
    return levels, lambda h: float(np.interp(h, heights, volume))


def coordinates(box, shape):
    """Continuous GTDR centre indices for an FMAP footprint, as in terrain-model.mjs."""
    h, w = shape
    x = (box['west'] + 180) * w / 360 - .5
    y = (90 - box['north']) * h / 180 - .5
    dx = (box['east'] - box['west'] + 360) % 360 * w / 360
    dy = (box['north'] - box['south']) * h / 180
    return x, y, dx, dy


def cells(z, box):
    x, y, dx, dy = coordinates(box, z.shape)
    cols = np.arange(math.ceil(x), math.ceil(x + dx)) % z.shape[1]
    rows = np.arange(math.ceil(y), math.ceil(y + dy))
    return z[np.ix_(rows, cols)], rows, cols


def probes(z, box):
    """Nearest GTDR cell for each of the nine planner positions, north first."""
    x, y, dx, dy = coordinates(box, z.shape)
    f = (np.arange(3) + .5) / 3
    rows = np.floor(y + dy * f + .5).astype(int)
    cols = np.floor(x + dx * f + .5).astype(int) % z.shape[1]
    return z[np.ix_(rows, cols)], rows, cols


def interpolate(z, box, width=1536, height=768):
    """Bilinear interpolation at corrected pixel centres. No gap filling."""
    x, y, dx, dy = coordinates(box, z.shape)
    a = x + dx * ((np.arange(width) + .5) / width)
    b = y + dy * ((np.arange(height) + .5) / height)
    i, j = np.floor(a).astype(int), np.floor(b).astype(int)
    if j[0] < 0 or j[-1] + 1 >= len(z):
        raise ValueError('Interpolation outside GTDR latitudes')

    def at(u, v):
        m = z[np.ix_(v, u % z.shape[1])]
        return np.where(m == MISSING, np.nan, m)

    def mix(left, right, t):
        return np.where(t == 0, left, left + (right-left)*t)

    upper = mix(at(i, j), at(i+1, j), a-i)
    lower = mix(at(i, j+1), at(i+1, j+1), a-i)
    return mix(upper, lower, (b-j)[:, None])


def stats(values, levels):
    valid = np.isfinite(values) & (values != MISSING)
    heights = values[valid]
    if not heights.size:
        raise ValueError('No valid elevations in window')
    return dict(valid=int(heights.size), missing=int(values.size-heights.size),
                minM=round(float(heights.min()), 6), maxM=round(float(heights.max()), 6),
                wet=[int(np.count_nonzero(heights < h)) for h in levels.values()])


def total(records, key, levels, volume):
    rows = [r[key] for r in records]
    index = min(range(len(rows)), key=lambda i: rows[i]['minM'])
    low = rows[index]['minM']
    return dict(valid=sum(r['valid'] for r in rows), missing=sum(r['missing'] for r in rows),
                wet=[sum(col) for col in zip(*(r['wet'] for r in rows), strict=True)],
                minM=low, minWindow=records[index]['id'], maxM=max(r['maxM'] for r in rows),
                marginM=[round(low-h, 6) for h in levels.values()],
                reachesMinimumGELm=round(volume(low), 6))


def run():
    selection = g.read(SELECTION)
    chosen, = selection['picks']
    comparison, anchors = planner.load_terrain()
    native = native_heights()
    levels, volume = model(comparison)
    levels_v2, volume_v2 = model(native)
    if (selection['gtdrSha256'] != g.digest(planner.TERRAIN.read_bytes()) or
            selection['scenariosSha256'] != g.digest(planner.SCENARIOS.read_bytes()) or
            any(abs(levels[str(d)] - anchors[d]) > 1e-5 for d in GEL) or
            any(anchors[d] != selection['levelsM'][str(d)] for d in GEL)):
        raise ValueError('Planner inputs or water levels changed')
    levels = {str(d): anchors[d] for d in GEL}
    tiles = g.windows(JOB)
    meta = g.read(SOURCES)
    transform = meta['Left']['transform']
    if transform != meta['Right']['transform'] or len(tiles) != 8:
        raise ValueError('Different source geometry')

    records, positions = [], []
    for tile in tiles:
        box = extent(tile['window'], transform)
        if round(tile['window'][2] * math.cos(math.radians((box['north']+box['south'])/2))) != 1536:
            raise ValueError('Unexpected metric width')
        p, ri, ci = probes(comparison, box)
        positions.extend((int(i), int(j)) for i in ri for j in ci)
        coarse, _, _ = cells(comparison, box)
        raw, rows, cols = cells(native, box)
        dense = interpolate(native, box)
        row, col = np.unravel_index(np.argmin(np.where(raw == MISSING, np.inf, raw)), raw.shape)
        records.append(dict(id=tile['id'], boundsDeg=box, probeRows=ri.tolist(), probeCols=ci.tolist(),
                            probeHeightsM=np.where(p == MISSING, None, p).tolist(),
                            probes=stats(p, levels), comparison=stats(coarse, levels),
                            native=stats(raw, levels_v2), nativeMinRowCol=[int(rows[row]), int(cols[col])],
                            interpolated=stats(dense, levels_v2)))
    indices = np.array(positions).T
    indicators = planner.indicators(comparison, anchors, *indices)
    sample, = planner.features([JOB], [], comparison, anchors)
    if (any(sample[k] != chosen[k] for k in sample) or len(positions) != sample['samples'] or
            any(round(float(v.mean()), 6) != sample[k] for k, v in indicators.items())):
        raise ValueError('Planner probes differ from the frozen selection')
    summary = {k: total(records, k, levels, volume) for k in ('probes', 'comparison')}
    summary.update({k: total(records, k, levels_v2, volume_v2) for k in ('native', 'interpolated')})
    low = min(records, key=lambda r: r['native']['minM'])
    r, c = low['nativeMinRowCol']
    _, rows, _ = cells(native, low['boundsDeg'])
    # Follow the lowest point one native row north only as a boundary check.
    outside = native[rows[0]-1, c-3:c+4]
    paths = [SELECTION, g.SURVEY/(JOB+'-plan.md'), planner.TERRAIN, planner.SCENARIOS,
             SOURCES, MANIFEST, g.ROOT/'site/terrain-model.mjs', g.ROOT/'site/water-model.js',
             Path(__file__).resolve()]
    return dict(job=JOB, addedAreaKm2=0, primaryGELm=700, gelM=list(GEL),
                inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in paths},
                nativeSource=g.read(MANIFEST)['source'], comparisonLevelM=levels,
                nativeLevelM={k: round(v, 6) for k, v in levels_v2.items()},
                probeIndicators=sample, distinctProbes=len(set(positions)), metricShape=[768, 1536],
                stereoExtentXYWH=stereo_extent(tiles), stereoDataChecked=False,
                summary=summary, windows=records,
                northBoundary=dict(exploratory=True, minOnNorthEdge=bool(r == rows[0]),
                                   row=int(rows[0]-1), firstColumn=c-3,
                                   heightsM=np.where(outside == MISSING, None, outside).tolist()),
                limits=[
                    'Heights are metres relative to the 6051 km sphere. Water layers are global '
                    'equivalents on valid GTDR cells, not historical seas.',
                    'Wet counts and minimum margins follow gelM. Equality stays dry. The positive '
                    'margin is the level rise needed to reach the minimum. reachesMinimumGELm '
                    'uses the corresponding grid and is a sensitivity test beyond the four scenarios.',
                    'Probes and comparison use 2048 × 1024. Native and interpolated use 8192 × 4096. '
                    'Counts are unweighted, independent of radar masks. Geographic bounds are '
                    '[west,east) and (south,north]. Indices are zero-based.',
                    'The native grid samples about every 4.64 km north to south and 2.03 km east to '
                    'west here. Footprints are broader. Interpolation at 75 m produces dependent '
                    'estimates, not additional measurements. Edge estimates use outside neighbours.',
                    'The northern row is outside the strip and excluded. Stereo extent checks only '
                    'geometric bounds, not pixel availability.'])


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
