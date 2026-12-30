"""Exploratory water sensitivity at every globe setting. No additional image area."""
import argparse
from pathlib import Path
import runpy

import numpy as np
from tools import survey_grid as g
from tools.survey_worker import publish_local

JOB = 'B233-136'
SOURCE = g.SURVEY / (JOB+'-water.py')


def model(z):
    """Integrate the volume at each distinct elevation, then invert linearly."""
    valid = z != -32768
    latitude = 90-(np.arange(len(z))+.5)*180/len(z)
    weight = np.broadcast_to(np.cos(np.deg2rad(latitude))[:, None], z.shape)
    low = int(z[valid].min())
    areas = np.bincount(z[valid].astype(int)-low, weights=weight[valid])
    knots, = np.nonzero(areas)
    area = np.cumsum(areas[knots])
    volume = np.r_[0., np.cumsum(np.diff(knots)*area[:-1])/area[-1]]
    heights = knots+low
    if volume[-1] < 700:
        raise ValueError('Insufficient model range')
    return {i: float(np.interp(i, volume, heights)) for i in range(10, 701, 10)}


def run():
    doc, z = runpy.run_path(str(SOURCE))['terrain']()
    levels = model(z)
    if any(abs(h-levels[int(k)]) > 1e-5 for k,h in doc['levelsM'].items()):
        raise ValueError('Fixed water levels disagree')
    series = {}
    for job, strip in {JOB:doc, **doc['comparisons']}.items():
        h = np.array([v for row in strip['heightsM'] for v in row if v is not None])
        if not len(h):
            raise ValueError('No valid elevations')
        wet = [0]+[int((h < level).sum()) for level in levels.values()]
        for key, counts in strip['summary']['scenarios'].items():
            if wet[int(key)//10] != counts['wet']:
                raise ValueError('Inconsistent comparison')
        change = np.diff(wet)
        peak = int(max(change))
        ranges = [[int(i)*10, int(i+1)*10] for i in np.flatnonzero(change == peak)] if peak else []
        if min(change) < 0:
            raise ValueError('Non-monotone inundation')
        series[job] = dict(valid=len(h), wet=wet, peakChange=peak, intervalsGELm=ranges,
                           firstWetGELm=next((10*i for i,n in enumerate(wet) if n), None),
                           allWetGELm=next((10*i for i,n in enumerate(wet) if n==len(h)), None))
    return dict(job=JOB, method='volume-at-distinct-elevations-v1', addedAreaKm2=0, exploratory=True,
                source=SOURCE.relative_to(g.ROOT).as_posix(), sourceSHA256=g.digest(SOURCE.read_bytes()),
                terrain=doc['inputSHA256']['atlas/gtdr.png'], stepGELm=10, levelM=[None]+[
                    round(h, 6) for h in levels.values()], strips=series,
                limits=['Index i corresponds to 10*i metres of equivalent global water.',
                        'Counts at GTDR centres only. A 10 m step is a slider interval, not a time interval.',
                        'All depressions fill at the same model level, regardless of connectivity.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    result = run()
    path = Path(__file__).with_suffix('.json')
    if parser.parse_args().write:
        publish_local(result, path)
    elif g.read(path) != result:
        raise SystemExit('Different model response')
    for job, r in result['strips'].items():
        print(job, {k:v for k,v in r.items() if k != 'wet'})
