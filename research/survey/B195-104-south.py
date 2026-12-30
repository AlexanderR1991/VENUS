"""Fixed southward transfer of four baseline 9/9 pairs from B194-104."""
import argparse
import numpy as np

from tools import second_scan, survey, survey_directions as direction
from tools import survey_grid as grid, survey_review as review
from tools.survey_worker import publish_local

NORTH, SOUTH = 'B194-104', 'B195-104'
OUTPUT = grid.SURVEY / (SOUTH + '-south.json')
FORECAST = {
    'V194-105.B1': ([24, 120], [5.1, 4.425], 954),
    'V194-106.B2': ([75, 123], [3.375, 5.85], 2867),
    'V194-107.B4': ([162, 54], [3.075, 5.625], 5163),
    'V194-110.A4': ([126, 72], [3.525, 5.4], 9754),
}


def sample(strip, x, y, hit):
    size = direction.N
    if not (0 <= x <= strip.shape[1]-size and 0 <= y <= strip.shape[0]-size):
        return dict(x=x, y=y, reason='outside', result=None)
    patch = strip[y:y+size, x:x+size]
    missing = int(np.count_nonzero(patch == 0))
    reason = None if direction._valid(patch) else ('gaps' if missing else 'low variation')
    return dict(x=x, y=y, missing=missing, reason=reason,
                result=direction.fixed(patch, hit) if reason is None else None)


def calculate():
    groups = survey.batches(survey.products()[0])
    records, strips, origins, widths, hashes = {}, {}, {}, {}, {}
    for job in (NORTH, SOUTH):
        data = grid.read(review.path_for(job, review.method()))
        review.validate(data, job, groups[job], review.method())
        hashes[job] = data['payload_sha256']
        records[job] = data['records']
        origins[job] = records[job][0]['window'][0]
        widths[job] = records[job][0]['window'][2]
        tiles = []
        for i, record in enumerate(records[job]):
            if record['window'][0] != origins[job] + i*widths[job] or record['window'][2] != widths[job]:
                raise ValueError('Different source geometry')
            tile = second_scan.grids(record)['Left']
            if tile.shape != (768, 1536):
                raise ValueError('Different corrected dimensions')
            tiles.append(tile)
        strips[job] = np.hstack(tiles)
    if records[NORTH][0]['window'][1] + 768 != records[SOUTH][0]['window'][1]:
        raise ValueError('The two source strips are not adjacent')
    results = {}
    n = direction.N
    for i, row in enumerate(records[NORTH]):
        for hit in row['views']['Left']['directions']['hits']:
            key = row['id'] + '.' + hit['field']
            x = i*1536 + round(hit['x'] + .5 - n/2)
            y = round(hit['y'] + .5 - n/2)
            source_x = origins[NORTH] + (x + n/2)*widths[NORTH]/1536
            target_x = (source_x - origins[SOUTH])*1536/widths[SOUTH]
            left = round(target_x - n/2)
            if FORECAST[key] != (hit['angles'], hit['km'], left):
                raise ValueError('Different fixed forecast')
            original = sample(strips[NORTH], x, y, hit)
            if original['result'] != dict(joint=9, full=True, alternate=True):
                raise ValueError('Northern control failed')
            positions = dict(projected=left, west=left-n, east=left+n, sameIndex=x)
            south = {label: sample(strips[SOUTH], u, 0, hit) for label, u in positions.items()}
            results[key] = dict(angles=hit['angles'], km=hit['km'], sourceColumn=source_x,
                                targetCentreX=round(target_x, 6), original=original,
                                south=south, distanceKm=(768-y)*.075)
    if results.keys() != FORECAST.keys():
        raise ValueError('Missing reference fields')
    return dict(job=SOUTH, source=hashes, plan=grid.digest((grid.SURVEY/(SOUTH+'-plan.md')).read_bytes()),
                addedAreaKm2=0, look='Left', sizePx=n, sourceStarts=origins, tileWidths=widths,
                records=results, basis='Coordinates refer to the upper left corner of 384 px fields '
                'in concatenated BOX rasters. Centres use pixel-edge coordinates. The sameIndex '
                'comparison keeps the tile and field column. Missing counts use the direction mask.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    evidence = calculate()
    if args.write:
        publish_local(evidence, OUTPUT)
    elif evidence != grid.read(OUTPUT):
        raise SystemExit('Different southern transfer')
    print(SOUTH, grid.identity(evidence))
