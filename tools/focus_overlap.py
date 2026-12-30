"""Count repeated and intersecting second-look squares after blind review."""
import argparse
from collections import defaultdict
from itertools import combinations
import json

import numpy as np

from tools import second_look, survey_review
from tools.direction_details import SIZE, detail
from tools.survey_grid import ROOT, SURVEY, read, windows


def group(records):
    """Compare half-open squares within the same corrected window and look."""
    squares, overlap = [], []
    boards = pairs = 0
    for row in records:
        for side, view in row['views'].items():
            groups = defaultdict(list)
            for item in view['items']:
                d = item['detail']
                if d['size'] != SIZE:
                    raise ValueError('Different detail size')
                xy = tuple(item[k]+d[k]+SIZE//2 for k in ('x', 'y'))
                groups[xy].append([item['kind'], item['x'], item['y']])
                boards += 1
            for xy in sorted(groups):
                squares.append(dict(window=row['id'], look=side, focus=list(xy), fields=groups[xy]))
            for a, b in combinations(sorted(groups), 2):
                pairs += 1
                area = max(0, SIZE-abs(a[0]-b[0])) * max(0, SIZE-abs(a[1]-b[1]))
                if area:
                    overlap.append(dict(window=row['id'], look=side, a=list(a), b=list(b), cells=area))
    summary = dict(boards=boards, distinct=len(squares), repeated=boards-len(squares),
                   pairs=pairs, intersecting=len(overlap), disjoint=pairs-len(overlap))
    return dict(summary=summary, overlaps=overlap, records=squares)


def control():
    # One vertical intensity step. Ties resolve to the first row in each field.
    field = np.full((768, 384), 80, dtype=np.uint8)
    field[:, 192:] = 150
    items = [dict(kind='control', x=0, y=y, detail=detail(field[y:y+384])) for y in (0, 192, 384)]
    test = group([dict(id='step', views=dict(synthetic=dict(items=items)))])
    return dict(input='384 × 768, x < 192: DN 80, x ≥ 192: DN 150',
                originsY=[i['y'] for i in items], focus=[s['focus'] for s in test['records']],
                summary=test['summary'])


def report(job):
    expected = [w['id'] for w in windows(job)]
    spec = second_look.method()
    path = second_look.path(job, spec)
    data = read(path)
    second_look.validate(data, read(survey_review.path_for(job, survey_review.method())), spec)
    if data['job'] != job or [r['id'] for r in data['records']] != expected:
        raise ValueError('Different source windows')
    return dict(job=job, source=path.relative_to(ROOT).as_posix(), digest=data['digest'],
                basis='Je Fenster und Blick. focus ist die Mitte in Rasterkantenkoordinaten, '
                      'fields nennt Art und Ursprung der 384er-Felder. Paare nach Zusammenlegung '
                      'identischer Quadrate. Getrennte Quadrate können dieselbe Flanke zeigen.',
                addedAreaKm2=0, size=SIZE, control=control(), **group(data['records']))


def shared_rims(source, points):
    """Test connectivity of dark-side boundary pixels within a fixed crop."""
    import cv2 as cv
    cross = cv.getStructuringElement(cv.MORPH_CROSS, (3, 3))
    if not np.array_equal(source, source.astype('uint8')) or not source.all():
        return None  # Neither fill missing values nor connect boundaries across them.
    result = []
    for size in (3, 7, 15):
        image = cv.medianBlur(source.astype('uint8'), size)
        row = []
        for threshold in np.percentile(image, [25, 50, 75]):
            dark = (image < threshold).astype('uint8')
            rim = dark - cv.erode(dark, cross)
            _, labels = cv.connectedComponents(rim, connectivity=8)
            ids = [set(np.unique(labels[y-24:y+24, x-24:x+24])) for x, y in points]
            row.append(len((ids[0] & ids[1]) - {0}))
        result.append(row)
    return result


def boundaries(doc, pixels=True):
    """Exploratory follow-up for all distinct pairs, after looking at V079-020."""
    if pixels:
        from tools.second_scan import grids
        data = read(survey_review.path_for(doc['job'], survey_review.method()))
    else:
        data = read(ROOT/doc['source'])
    rows = []
    for record in data['records']:
        images = grids(record) if pixels else dict.fromkeys(record['views'])
        for look, grid in images.items():
            points = [s for s in doc['records'] if (s['window'], s['look']) == (record['id'], look)]
            for a, b in combinations(points, 2):
                fields = a['fields'] + b['fields']
                x, y = [min(f[i] for f in fields) for i in (1, 2)]
                right, bottom = [max(f[i] for f in fields)+384 for i in (1, 2)]
                local = [(u-x, v-y) for u, v in (a['focus'], b['focus'])]
                pair = dict(window=record['id'], look=look, a=a['focus'], b=b['focus'],
                            box=[x, y, right, bottom])
                if pixels:
                    pair['shared'] = shared_rims(grid[y:bottom, x:right], local)
                rows.append(pair)
    return dict(exploratory=True, filterPx=[3, 7, 15], percentile=[25, 50, 75],
                method='Nach Sichtung gewählt. box umfasst alle zugehörigen Felder, rechts und unten '
                       'exklusiv. Zeilen nach Medianfilter, Spalten nach Perzentil der gefilterten Werte. '
                       'Eine Zelle unter der Schwelle gehört zum Saum, wenn mindestens einer ihrer '
                       'vier direkten Nachbarn die Schwelle erreicht oder übersteigt. shared zählt die über Kante oder '
                       'Ecke verbundenen Säume, die beide Quadrate treffen. null bei Datenlücken. '
                       'Auch Rauschen und Verzweigungen können Säume verbinden.',
                pairs=rows)


def check(job, pixels=False):
    expected = report(job)
    saved = read(SURVEY/(job+'-focus.json'))
    if not saved.pop('reader').strip():
        raise ValueError('Missing board reader')
    rims = saved.pop('boundaries')
    if not pixels:
        for pair in rims['pairs']:
            values = pair.pop('shared')
            if values is not None and (len(values) != 3 or any(len(row) != 3 or
                    any(type(v) is not int or v < 0 for v in row) for row in values)):
                raise ValueError('Invalid shared boundary counts')
    if rims != boundaries(expected, pixels):
        raise ValueError('Different boundary connections')
    for record in saved['records']:
        if not record.pop('note').strip():
            raise ValueError('Missing board note')
    if saved != expected:
        raise ValueError('Different second-look squares, overlaps or control')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--id', required=True)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--pixels', action='store_true', help='also test boundaries with cached FMAP strips')
    args = parser.parse_args()
    if args.check:
        check(args.id, args.pixels)
    else:
        data = report(args.id)
        if args.pixels:
            data['boundaries'] = boundaries(data)
        print(json.dumps(data, ensure_ascii=False, indent=2))
