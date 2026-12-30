"""Exploratory scale check of the preregistered network selection in B298-016."""
import argparse
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from tools import network_trial as net, survey_grid as g, survey_review as review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B298-016'
TARGET = g.SURVEY / (JOB+'-scale.json')
NETWORK = g.SURVEY / (JOB+'-network.json')
CHANNELS = ('bright', 'dark')


def select(views):
    """Use raster, look and polarity order for ties. No secondary ranking of pairs."""
    choices = [(v, k) for v in views for k in CHANNELS]
    if any(v[k]['pairs'] for v, k in choices):
        return max(choices, key=lambda a: a[0][a[1]]['pairs'])
    return max(choices, key=lambda a: (a[0][a[1]]['cells'], a[0][a[1]]['junctions']))


def reduce2(z, x, y):
    """Strict 2×2 mean. Drop unmatched margins and propagate any NaN."""
    h, w = (z.shape[0]-y)//2, (z.shape[1]-x)//2
    return z[y:y+2*h, x:x+2*w].reshape(h, 2, w, 2).mean(axis=(1, 3), dtype=float)


def interiors(valid, graph):
    """Recover face coordinates from the retained skeleton and check JS cell sizes."""
    free = valid.copy()
    free.flat[graph['pixels']] = False
    labels, _ = ndi.label(free)  # Four-neighbour interiors.
    size = np.bincount(labels.ravel())
    size[0] = 0
    size[np.unique(labels[ndi.binary_dilation(~valid)])] = 0
    cells = np.flatnonzero(size >= 48)
    if size[cells].tolist() != graph['cells']:
        raise ValueError('Different closed cells')
    return labels, size, cells


def inspect(z, channel, phase=(0, 0), original=None):
    traced = net.trace(z)
    valid = ndi.minimum_filter(np.isfinite(z), size=13, mode='constant')
    if traced['total'] != valid.sum():
        raise ValueError('Different filter support')
    channel_stats = {}
    for key in CHANNELS:
        graph = traced[key]
        channel_stats[key] = dict(junctions=len(graph['nodes']), cells=len(graph['cells']),
                                  pairs=graph['pairs'], pixels=len(graph['pixels']),
                                  components=graph['components'], reverse=None)
    pitch = 75 if original is None else 150
    result = dict(phaseXY=list(phase), shape=list(z.shape), pitchM=pitch,
                  valid=int(np.isfinite(z).sum()), eligible=traced['total'],
                  threshold=traced['threshold'], minimumCellM2=48*pitch**2, **channel_stats)
    labels, size, cells = interiors(valid, traced[channel])
    if original is None:
        cell, = cells
        y, x = np.where(labels == cell)
        result['interior'] = dict(pixels=len(x), areaM2=len(x)*pitch**2,
                                  boundsXYXY=[int(x.min()), int(y.min()), int(x.max()), int(y.max())],
                                  centreXY=[round(float(t.mean()), 5) for t in (x, y)])
        return result, np.column_stack((x, y))
    # Retain even closed regions too small for the official 48-pixel cut, without rescoring.
    x, y = np.unique((original-phase)//2, axis=0).T
    if x.min() < 0 or y.min() < 0 or x.max() >= z.shape[1] or y.max() >= z.shape[0]:
        raise ValueError('Phase crops the original cell')
    result['mappedInterior'] = dict(pixels=len(x), eligible=int(valid[y, x].sum()),
                                    closedSizes=[int(size[i]) for i in np.unique(labels[y, x]) if size[i]])
    return result


def evaluate():
    network = dict(method=g.digest(net.MODULE.read_bytes()), addedAreaKm2=0,
                   views=list(net.reviewed(JOB, False)))
    if NETWORK.exists() and network != g.read(NETWORK):
        raise ValueError('Different full-resolution network')
    selected, channel = select(network['views'])
    batch = g.read(review.path_for(JOB, review.method()))
    record, = (r for r in batch['records'] if r['id'] == selected['id'])
    z = visual_sheets.grid(record, selected['look'])
    full, xy = inspect(z, channel)
    if any(selected[k] != full[k] for k in ('shape', 'eligible', 'threshold', *CHANNELS)):
        raise ValueError('Changed full-resolution result')
    phases = [inspect(reduce2(z, x, y), channel, (x, y), xy) for y in (0, 1) for x in (0, 1)]
    return dict(job=JOB, window=selected['id'], look=selected['look'], channel=channel,
                source=selected['source'], network=g.identity(network), method=network['method'],
                plan=g.digest((g.SURVEY/(JOB+'-plan.md')).read_bytes()),
                check=g.digest(Path(__file__).read_bytes()), addedAreaKm2=0, exploratory=True,
                original=full, half=phases,
                limits=['No opposite look. All four phases use the same source.',
                        'Eligible counts refer to fully valid 13 by 13 neighbourhoods.',
                        'Minimum area in square metres quadruples. The filter also spans twice the distance.',
                        'ClosedSizes includes subthreshold interiors touching the projected original footprint.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    result = evaluate()
    if parser.parse_args().write and not TARGET.exists():
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Scale check changed')
    print(JOB, result['window'], result['channel'], g.identity(result))
