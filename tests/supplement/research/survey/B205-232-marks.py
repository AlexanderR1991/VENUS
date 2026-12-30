"""B205-232: test lesson 081 on primary marks, without moving any template."""
import argparse
from decimal import Decimal
import json
import math
from pathlib import Path

from tools import survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B205-232'
TARGET = Path(__file__).with_suffix('.json')
OFFSETS = [(dx, dy) for dy in (-2, 0, 2) for dx in (-2, 0, 2) if dx or dy]
PITCH_M = 75


def probe(grid, x, y, best, dx=0, dy=0):
    """Keep 2,000 m exactly. Round only to look up the mask of the selected look."""
    h, w = grid.shape
    mx, my = x * PITCH_M + dx * 1000, y * PITCH_M + dy * 1000
    u, v = round(mx / PITCH_M), round(my / PITCH_M)
    inside = 0 <= u < w and 0 <= v < h
    valid = math.isfinite(grid[v, u]) if inside else None
    distance = within = None
    if not inside:
        status = 'edgeLoss'
    elif not valid:
        status = 'invalidCentre'
    elif best is None:
        status = 'missingMaximum'
    else:
        status = 'measured'
        # Compare squared distances before display rounding, using the recorded decimals.
        a = mx - Decimal(str(best['x'])) * PITCH_M
        b = my - Decimal(str(best['y'])) * PITCH_M
        squared = a * a + b * b
        within = squared <= 1000 ** 2
        distance = round(math.sqrt(squared) / 1000, 8)
    return dict(offsetKm=[dx, dy], maskPixel=[u, v], centreValid=valid, status=status,
                distanceKm=distance, within1km=within)


def totals(points):
    counts = {key: sum(p['status'] == key for p in points)
              for key in ('measured', 'edgeLoss', 'invalidCentre', 'missingMaximum')}
    return dict(total=len(points), within1km=sum(p['within1km'] is True for p in points), **counts)


def compare(rows, numeric, reading):
    results = []
    for row, record, sight in zip(rows, numeric['records'], reading['records'], strict=True):
        for side in ('Left', 'Right'):
            if not record['views'][side]:
                raise ValueError(f"{row['id']} {side}: expected a primary reading")
            view = sight['views'][side]
            grid = visual_sheets.grid(record, side)
            best = record['views'][side]['shapes']['refineBest']
            x, y = vr.coordinates(row, view['observation'])[:2]
            mark = probe(grid, x, y, best)
            if mark['centreValid'] != view['check']['centreValid']:
                raise ValueError('Primary mask disagrees with visual receipt')
            controls = [probe(grid, x, y, best, dx, dy) for dx, dy in OFFSETS]
            results.append(dict(window=row['id'], look=side, code=view['sha256'][:8],
                                observation=view['observation']['status'], refineBest=best,
                                mark=mark, controls=controls))
    if len(results) != 16:
        raise ValueError('Expected 16 primary marks')
    candidates = [r for r in results if r['refineBest'] is not None]
    top = min(candidates, key=lambda r: (-r['refineBest']['score'], r['window'], r['look']),
              default=None)
    strongest = None
    if top:
        strongest = {key: top[key] for key in ('window', 'look', 'code', 'refineBest')}
    complete = [r for r in results if all(p['status'] == 'measured'
                                         for p in [r['mark'], *r['controls']])]
    summary = dict(views=len(results),
                   missingMaximum=[r['code'] for r in results if r['refineBest'] is None],
                   missingOpposite=[r['code'] for r in candidates if r['refineBest']['opposite'] is None],
                   marks=totals([r['mark'] for r in results]),
                   controls=totals([p for r in results for p in r['controls']]),
                   completeMarks=totals([r['mark'] for r in complete]),
                   completeControls=totals([p for r in complete for p in r['controls']]))
    return dict(job=JOB, lesson='081-pose-297', source=numeric['payload_sha256'],
                primary=reading['digest'], addedAreaKm2=0, pitchM=PITCH_M, radiusKm=1,
                offsetsKm=[list(p) for p in OFFSETS],
                summary=summary, strongest=strongest, records=results,
                limits='First marks and local maxima share pixels. Controls overlap the same terrain. '
                       'Distances use exact shifts, masks use nearest pixel centres. '
                       'Missing opposite scores exclude absent maxima. Proximity does not confirm shape.')


def save_pair(numeric, top, path):
    if top is None:
        raise ValueError('No local maximum for an image pair')
    record, = (r for r in numeric['records'] if r['id'] == top['window'])
    pose = top['refineBest']
    x, y = round(pose['x']), round(pose['y'])
    h, w = record['shape']
    u, v = max(0, min(w - 300, x - 150)), max(0, min(h - 300, y - 150))
    # Standard lossless display, no annotation. The same crop is used on both sides.
    visual_sheets.pair(record, top['look'], x, y).save(path, format='PNG')
    print('Pair, primary first:', top['window'], top['look'], 'origin:', u, v,
          'template centre per half:', pose['x'] - u, pose['y'] - v)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--pair', type=Path, help='optional unmarked PNG of the highest local score')
    args = parser.parse_args()
    rows = survey.batches(survey.products()[0])[JOB]
    spec, visual_spec = review.method(), vr.method()
    numeric = g.read(review.path_for(JOB, spec))
    review.validate(numeric, JOB, rows, spec)
    reading = g.read(vr.path(JOB, visual_spec))
    vr.validate(reading, rows, numeric, visual_spec)
    result = compare(rows, numeric, reading)
    if args.write and not TARGET.exists():
        publish_local(result, TARGET)
    elif result != g.read(TARGET):
        raise ValueError('Changed primary mark comparison')
    if args.pair:
        save_pair(numeric, result['strongest'], args.pair)
    print(JOB, g.identity(result), json.dumps(result['summary']), json.dumps(result['strongest']))


if __name__ == '__main__':
    main()
