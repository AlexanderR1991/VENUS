"""Publish the nominal surface area processed by the combined FMAP search."""
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'site/media/radar/scan-progress.json'
RADIUS_KM = 6051  # Venus_localRadius in atlas/sources.json
STEP_KM = 0.075   # square_pixels, after latitude correction
THRESHOLDS = {'pyramid': .65, 'grid': .65}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def valid(counts, pixels):
    if (counts['pixels'] != pixels or not 0 <= counts['valid'] <= pixels
            or counts['pyramid']['tested'] < 0 or counts['grid']['proposals'] < 0):
        raise ValueError('Incomplete pyramid/grid scan or invalid pixel counts')
    return counts['valid']


def footprints(path, report):
    """Match paired scans to the original FMAP rectangles, never by list order."""
    if 'scenes' in report:
        for row in report['scenes']:
            if row.get('window') is not None:  # no unregistered photo products
                pixels = math.prod(row['shape'])
                yield tuple(row['window']), pixels, valid(row['counts'], pixels)
        return
    catalogue = read(path.with_name(path.name.removesuffix('-run.json') + '.json'))
    windows = {r['id']: tuple(r['window']) for r in catalogue}
    for row in report['records']:
        pixels = math.prod(row['shape'])
        left, right = (valid(row[look]['counts'], pixels) for look in ('Left', 'Right'))
        shared = row['shared_pixels']
        if not max(0, left + right - pixels) <= shared <= min(left, right):
            raise ValueError('Impossible overlap in ' + row['id'])
        yield windows[row['id']], pixels, left + right - shared


def register(areas, rect, pixels, count):
    x, y, w, h = rect
    if min(x, y) < 0 or min(w, h, pixels) <= 0 or not 0 <= count <= pixels:
        raise ValueError('Invalid FMAP footprint')
    if not count:
        return
    if rect in areas:
        # Without a common mask, only the larger known area is guaranteed.
        size, previous = areas[rect]
        if size != pixels:
            raise ValueError('Different pixel grids for the same footprint')
        areas[rect] = (pixels, max(previous, count))
        return
    for a, b, width, height in areas:
        if x < a + width and a < x + w and y < b + height and b < y + h:
            raise ValueError(f'Partial overlap {rect} with {(a,b,width,height)} needs a joint mask')
    areas[rect] = (pixels, count)


def summary(root=ROOT):
    research = root / 'research'
    areas, reports = {}, []
    # Only the two report families using the combined contour, face and grid filters.
    for path in sorted([*(research/'layers').rglob('run.json'),
                        *(research/'paired').rglob('*-run.json')]):
        report = read(path)
        if report.get('group') == 'nasa':
            continue
        if report.get('thresholds') != THRESHOLDS:
            raise ValueError(f'Review filter compatibility before combining {path}')
        for record in footprints(path, report):
            register(areas, *record)
        reports.append(path.relative_to(root).as_posix())
    pixels = sum(count for _, count in areas.values())
    area = pixels * STEP_KM**2
    total = 4 * math.pi * RADIUS_KM**2
    if not reports or area > total:
        raise ValueError('No scan reports or impossible surface area')
    result = dict(method='pyramid-grid-v1', windows=len(areas), validPixels=pixels,
                areaKm2=round(area), surfaceKm2=round(total),
                percent=round(100 * area / total, 8), reports=reports)
    review = research/'review/status.json'
    if review.exists():
        data = read(review)
        result['review'] = dict(epoch=data['epoch'], **data['summary'])
        if 'visual' in data:
            result['visual'] = data['visual']['summary']
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Refresh both language editions')
    args = parser.parse_args()
    result = summary()
    if args.write:
        OUTPUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    elif read(OUTPUT) != result:
        raise SystemExit('Refresh the scan bar with python tools/scan_progress.py --write')
    print(result)
