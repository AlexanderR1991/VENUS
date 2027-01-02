"""Follow up the two detected cell pairs at their fixed map coordinates.

Measure separation of the shared edge centroids on the local metric grid.
Use B260-160's interior overlap test with both polarities in the opposite look.
"""
import json
import math
import runpy

from tools import network_trial, survey_review
from tools.edge_trial import bounds
from tools.survey_grid import LOOKS, ROOT, SURVEY, digest, identity, read

JOB = 'B259-160'
REFERENCE = SURVEY / 'B260-160-transfer.py'
examine = runpy.run_path(str(REFERENCE))['examine']


def centroid(edge, width):
    assert len(set(edge)) == len(edge) >= 6
    return [sum(i % width for i in edge) / len(edge),
            sum(i // width for i in edge) / len(edge)]


def report():
    batch = read(survey_review.path_for(JOB, survey_review.method()))
    network_file = SURVEY / (JOB + '-network.json')
    gaps_file = SURVEY / (JOB + '-gaps.json')
    network, gaps = read(network_file), read(gaps_file)
    assert batch['job'] == gaps['job'] == JOB
    assert batch['payload_sha256'] == identity(batch['records'])
    assert gaps['method'] == network['method'] == digest(network_trial.MODULE.read_bytes())
    views = {(r['id'], r['look']): r for r in network['views']}
    selected = [r for r in gaps['records'] if r['standard']['edges']]
    assert len(selected) == sum(v[k]['pairs'] for v in views.values() for k in ('bright', 'dark')) == 2
    assert [r['look'] for r in selected] == list(LOOKS)
    assert selected[0]['window'] == selected[1]['window']
    row = next(r for r in batch['records'] if r['id'] == selected[0]['window'])
    h, w = row['shape']
    b = bounds(row['window'])
    # Rebuild cell interiors. Only a fully covered interior and rim count as measurable.
    comparison = examine(row, views)
    pairs, centres = [], []
    for r in selected:
        look, mode = r['look'], r['mode']
        assert r['width'] == w and views[row['id'], look]['shape'] == [h, w]
        data = comparison[look][mode]
        assert len(data['areas']) == r['standard']['cells']
        assert data['unbridgedCount'] == r['openGaps']['cells']
        (pair,) = data['pairs']
        (edge,) = r['standard']['edges']
        cells = [data['areas'][i] for i in pair['ids']]
        assert all(cell['reverse'] is not None for cell in cells)
        x, y = centroid(edge, w)
        centres.append([x, y])
        lat = b['north'] - (y+.5)/h * (b['north']-b['south'])
        lon = b['west'] + (x+.5)/w * (b['east']-b['west'])
        same = any(set(edge) == set(test) for test in r['openGaps']['edges'])
        pairs.append(dict(look=look, mode=mode, edgePixels=len(edge),
                          centreXY=[round(x, 6), round(y, 6)], lat=round(lat, 6), lonE=round(lon, 6),
                          identicalEdgeWithoutClosing=same, pair=pair, cells=cells))
    paths = (REFERENCE, network_file, gaps_file)
    return dict(job=JOB, window=row['id'], addedAreaKm2=0, source=batch['payload_sha256'],
                inputs={p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in paths},
                sha256=row['sha256'], method=network['method'], minIoU=.5,
                origin='Zero-based pixel centres, east right, south down',
                scope='All original cell pairs. Fixed opposite look, no registration adjustment.',
                sampleM=75, separationM=round(75*math.dist(*centres), 2), records=pairs)


if __name__ == '__main__':
    print(json.dumps(report(), indent=2, allow_nan=False))
