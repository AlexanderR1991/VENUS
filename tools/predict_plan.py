"""Plan new FMAP windows and follow-ups without mixing them into blind controls."""
import math

from tools import survey

VERSION = 'planet-predict-v1'
CYCLE = ('world', 'coast', 'world', 'follow', 'world',
         'control', 'world', 'dry', 'world', 'follow')
LIMIT_KM = 600


def targets(done):
    """Use published review priorities only. Duplicate marks never add extra votes."""
    ratings = survey.read(survey.ATLAS/'priorities.json')['records']
    wanted = {r['window'] for r in ratings.values() if r['grade'] in ('orange', 'violet', 'blue')}
    points = {}
    for batch in done.values():
        for r in batch:
            if r['id'] in wanted:
                b = r['boundsDeg']
                points[r['id']] = [(b['north']+b['south'])/2, (b['west']+b['east'])/2]
    return points


def distance(a, b):
    """Great-circle kilometres between centres, also across the date line."""
    lat, lon, phi, theta = map(math.radians, (*a, *b))
    h = math.sin((lat-phi)/2)**2 + math.cos(lat)*math.cos(phi)*math.sin((lon-theta)/2)**2
    return 12102*math.asin(math.sqrt(min(1., h)))


def candidates(row, points):
    yield 'world', 0, row
    if not row['legacyOverlap']:
        yield 'control', 0, row
    for group in ('coast', 'dry'):
        if row[group] > 0:
            yield group, -row[group]*row['samples'], row
    if points:
        km, key = min((distance(row['centreDeg'], p), k) for k, p in points.items())
        if km <= LIMIT_KM:
            yield 'follow', km, dict(row, reference=key, distanceKm=round(km, 2))
