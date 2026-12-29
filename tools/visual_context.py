"""Offline context for visual alerts. No new detections, area or origin claims."""
import argparse
import json
from math import asin, cos, hypot, radians, sin

from tools.survey_grid import ROOT, digest, read

SCENARIOS = 'research/water/scenarios.json'
RADIUS_KM = 6051.8
SOURCE = 'https://pubs.usgs.gov/of/1998/0104/report.pdf#page=14'
# Schaber, Kirk & Strom (1998), USGS OFR 98-104, table 1. Selected examples only.
REFERENCES = {
    'Mu Guiying': dict(lat=41.181, lonEast=81.035, diameterKm=32.3, page=17),
    'Kylli': dict(lat=41.1, lonEast=67., diameterKm=13.2, page=17),
    'Khatun': dict(lat=40.317, lonEast=87.196, diameterKm=44.1, page=17),
    'Jeanne': dict(lat=40.082, lonEast=331.527, diameterKm=19.4, page=17),
    'Adivar': dict(lat=8.905, lonEast=76.201, diameterKm=30.3, page=20),
}


def distance(alert, ref):
    a, b = radians(alert['lat']), radians(ref['lat'])
    dl = radians(alert['lon'] - ref['lonEast'])
    h = hypot(sin((a-b)/2), (cos(a)*cos(b))**.5 * sin(dl/2))
    return 2 * RADIUS_KM * asin(min(1., h))


def compare(visual, levels, window=None):
    """Condition on each mark's window. Repeated looks can mark the same feature."""
    masks = visual['masks']
    alerts = [a for a in visual['alerts'] if window is None or a['window'] == window]
    if window is not None and window not in masks and not alerts:
        raise ValueError('Unknown visual window: '+window)
    water = {gel: dict(levelM=z, observedLand=0, expectedLand=0.) for gel, z in levels.items()}
    matches, nearest = [], []
    known, no_mask = 0, []
    for a in alerts:
        distances = []
        for name, ref in REFERENCES.items():
            km = distance(a, ref)
            item = dict(id=a['id'], window=a['window'], name=name, distanceKm=round(km, 3))
            if km <= ref['diameterKm']/2:
                matches.append(item)
            distances.append((km, item))
        if window is not None:
            nearest.append(min(distances, key=lambda pair: pair[0])[1])

        if a['heightM'] is None:
            continue
        known += 1
        # Uncounted overlaps can have a visual alert but no footprint in the export.
        if a['window'] not in masks:
            no_mask.append(a['id'])
            continue
        mask = masks[a['window']]
        pixels = mask['valid'] - mask['unknown']
        for gel, row in water.items():
            land = mask['land'][gel]
            if not (pixels > 0 and 0 <= land <= pixels):
                raise ValueError('Inconsistent coverage: '+a['window'])
            row['observedLand'] += a['heightM'] >= row['levelM']
            row['expectedLand'] += land / pixels
    for row in water.values():
        row['expectedLand'] = round(row['expectedLand'], 3)
    result = dict(window=window, alerts=len(alerts), alertWindows=len({a['window'] for a in alerts}),
                  knownHeights=known, waterEligible=known-len(no_mask), missingMasks=no_mask,
                  water=water, references=REFERENCES, source=SOURCE,
                  planetRadiusKm=RADIUS_KM, matches=matches,
                  limits='Model land per mark using the window union, not look-specific. '
                         'Marks are dependent and do not establish past water. '
                         'Only five selected nominal crater radii. No match cannot exclude a crater.')
    if window is not None:
        result['nearestOfFive'] = nearest
    return result


def report(window=None):
    visual = read(ROOT/'research/review/visual.json')
    raw = (ROOT/SCENARIOS).read_bytes().replace(b'\r\n', b'\n')
    if digest(raw) != visual['method']['features'][SCENARIOS]:
        raise ValueError('Water model differs from visual masks')
    levels = {str(s['gel']): s['level'] for s in json.loads(raw)['scenarios']
              if s['gel'] in (100, 310, 500)}
    return compare(visual, levels, window)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--id', metavar='WINDOW')
    try:
        print(json.dumps(report(parser.parse_args().id), indent=2, allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))
