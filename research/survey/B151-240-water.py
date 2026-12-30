"""GTDR sampling errors and an extended north-south profile across B151-240."""
import argparse
import math
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g, visual_priority as priority
from tools.survey_worker import publish_local


JOB = 'B151-240'
OUTPUT = Path(__file__).with_suffix('.json')
SOURCE = g.SURVEY/'B298-016-water.py'
polar = runpy.run_path(str(SOURCE))
# Isolated instance of the equatorial calculation, with this job's own selection.
equator = polar['prior']
profile = equator['run']
profile.__globals__.update(JOB=JOB, SELECTION=g.SURVEY/(JOB+'-selection.json'), COMPARISONS=())
MISSING = equator['baseline']['grid']['MISSING']


def outside(doc, z):
    """Check all columns, extending by one row beyond each latitude boundary."""
    rows = [doc['rows'][0]-1, *doc['rows'], doc['rows'][-1]+1]
    cols = doc['columns']
    values = z[np.ix_(rows, cols)]
    valid = values != MISSING
    complete = valid.all(axis=0)
    inside, outer = values[1:-1], values[[0, -1]]
    level = doc['levelsM']['700']
    width = math.pi*doc['referenceRadiusKm']/len(z)

    def mark(label, at):
        r, c = at
        return dict(label=label, cell=at, heightM=int(z[r, c]), gap700M=round(int(z[r, c])-level, 6),
                    steps=[dict(row=i, outside=i not in doc['rows'],
                                distanceKm=round(width*abs(i-r), 6),
                                heightM=int(z[i, c]) if z[i, c] != MISSING else None,
                                differenceM=int(z[i, c]-z[r, c]) if z[i, c] != MISSING else None,
                                gap700M=round(int(z[i, c])-level, 6) if z[i, c] != MISSING else None)
                           for i in rows])

    def where(mask):
        return np.asarray(cols)[mask].tolist()

    lo, hi = doc['extremes']['minimum'], doc['extremes']['maximum']
    return dict(addedAreaKm2=0, exploratory=True, rows=rows, columns=cols,
                heightsM=np.where(valid, values, None).tolist(),
                latDeg=[90-(i+.5)*180/len(z) for i in rows],
                outsideRows=[rows[0], rows[-1]], validOutside=int((outer != MISSING).sum()),
                dryOutside700=int(((outer != MISSING) & (outer >= level)).sum()),
                incomplete=where(~complete),
                lower=where(complete & (outer.min(axis=0) < inside.min(axis=0))),
                higher=where(complete & (outer.max(axis=0) > inside.max(axis=0))),
                profiles=[mark('minimum', lo['cells'][0]['cell']),
                          mark('probeMaximum', hi['probeCells'][0]),
                          mark('maximum', hi['cells'][0]['cell'])])


def run():
    doc = profile()
    z, anchors = priority.load_terrain()
    cells = equator['baseline']['sample'](doc, z)
    points = {(c['row'], c['column']): c for c in cells}
    probes = [points[tuple(p)] for p in doc['probes']['centres'] if tuple(p) in points]
    if len(probes) != doc['probes']['validSamples'] or len(probes) != doc['probes']['unique']:
        raise ValueError('Direct samples are missing, repeated or outside the strip')
    doc['extremes'] = {key: polar['extreme'](cells, probes, fn)
                       for key, fn in [('minimum', min), ('maximum', max)]}
    doc['extended'] = outside(doc, z)
    # Reuse the full-precision water levels for counts near the rounding boundary.
    levels = polar['model']['model'](z)
    levels.update(anchors)
    outer = [int(z[r, c]) for r in doc['extended']['outsideRows'] for c in doc['columns']
             if z[r, c] != MISSING]
    for result in [doc, *doc['sensitivity']]:
        offset = result['offsetM']
        curve = result.get('curve', doc['scale']['strips'][JOB])
        result['probeCurve'] = polar['curve'](probes, {k: v-offset for k, v in levels.items()})
        result['wet700'] = [[r, c] for (r, c), p in points.items() if p['heightM']+offset < levels[700]]
        result['dry700'] = len(points)-len(result['wet700'])
        if result['dry700'] != curve['dry'][-1]:
            raise ValueError('Inconsistent coverage')
        result['outerMinimumGap700M'] = round(min(outer)+offset-levels[700], 6) if outer else None
    for path in (SOURCE, polar['SOURCE'], Path(__file__).resolve()):
        doc['inputSHA256'][path.relative_to(g.ROOT).as_posix()] = g.digest(path.read_bytes())
    doc['limits'].extend([
        'Errors are probe minus full-strip extreme. Nearest probes use great-circle distances.',
        'Extended compares all complete columns with the next row north and south. Lower and higher '
        'refer to strictly new column extrema. A column can appear in both lists.',
        'The three illustrative profiles use the first occurrence of each extremum in raster order. '
        'Distances are measured along a meridian. Extra cells add no area or direct probes.'])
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
