"""Spatial screening against Herrick et al. release 3. No network use in builds."""
import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT/'research/review/craters.json'
SOURCE = 'https://www.lpi.usra.edu/venus/craters/rel3main.txt'
SHA256 = '0c73b4441c393b047f3b2307f8baf8a83e8bdca87d57d42998817b62726faf4d'
RADIUS = 6051
# Conservative allowance for catalogue centres quoted to a tenth of a degree.
MARGIN = RADIUS * math.radians(.05) * math.sqrt(2)


def compile_table(raw):
    """Retain numerical fields, not free text. Back-reference by LPI number."""
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError('Check the new release and coordinate conventions before import')
    rows = []
    for line in raw.decode('latin-1').splitlines()[3:]:
        num, _, lat, lon, diameter, confidence = line.split('\t')[:6]
        rows.append([int(num), float(lat), float(lon), float(diameter)/2, int(confidence)])
    return dict(source=SOURCE, sha256=SHA256, release=3, columns=['lpi','lat','east','radiusKm','confidence'],
                rows=sorted(rows))


def catalogue():
    data = json.loads(TABLE.read_bytes())
    rows = data['rows']
    if (data['sha256'] != SHA256 or data['source'] != SOURCE or len(rows) != 942 or
            len({r[0] for r in rows}) != len(rows) or
            not all(-90 <= y <= 90 and 0 <= x < 360 and radius > 0 and quality in (1, 2, 3)
                    for _, y, x, radius, quality in rows)):
        raise ValueError('Invalid LPI crater table')
    return rows


def km(lat, lon, y, x):
    a, b = math.radians(lat), math.radians(y)
    q = math.sin((a-b)/2)**2 + math.cos(a)*math.cos(b)*math.sin(math.radians(lon-x)/2)**2
    return 2*RADIUS*math.asin(math.sqrt(min(1., q)))


def square_gap(lat, lon, y, x, half_side):
    """Approximate nearest distance to an axis-aligned local search square in km."""
    north = RADIUS * math.radians(abs(lat-y))
    east = RADIUS * math.radians(abs(math.remainder(lon-x,360))) * math.cos(math.radians(lat))
    return math.hypot(max(0, north-half_side), max(0, east-half_side))


def nearby(lat, lon, rows, extent=0, half_side=None):
    """Keep every plausible overlap. A nominal disc does not identify a feature."""
    matches = []
    for num, y, x, radius, confidence in rows:
        maximum = radius+MARGIN+extent
        if abs(y-lat)*math.pi/180*RADIUS > maximum:
            continue
        distance = km(lat, lon, y, x)
        if distance <= maximum:
            zone = ('inside' if distance+MARGIN < radius else
                    'edge' if abs(distance-radius) <= MARGIN else 'field')
            if (zone == 'field' and half_side is not None and
                    square_gap(lat,lon,y,x,half_side) > radius+MARGIN):
                continue
            matches.append(dict(lpi=num, confidence=confidence, km=round(distance, 2),
                                radiusKm=radius, zone=zone, nominal=distance <= radius))
    return sorted(matches, key=lambda a: (a['confidence'], not a['nominal'], a['km']))


def rim_angles(bounds, lines, rows):
    """Compare segment bearings to nominal rim tangents without fitting a centre."""
    out = []
    centres = {number:(y,x) for number,y,x,_,_ in rows}
    for i, line in enumerate(lines, 1):
        cy = (line['y1']+line['y2'])/2
        cx = (line['x1']+line['x2'])/2
        lat = bounds['north'] + cy*(bounds['south']-bounds['north'])
        lon = bounds['west'] + cx*(bounds['east']-bounds['west'])
        for hit in nearby(lat,lon,rows,line['km']/2):
            radius = hit['radiusKm']
            if abs(hit['km']-radius) > MARGIN+line['km']/2 or hit['km'] == 0:
                continue
            y, x = centres[hit['lpi']]
            east = math.remainder(lon-x,360)*math.cos(math.radians(y))
            tangent = (math.degrees(math.atan2(east,lat-y))+90)%180
            delta = abs(math.remainder(tangent-line['deg'],180))
            out.append(dict(hit, line=i, angle=line['deg'], tangent=round(tangent,2),
                            delta=round(delta,2)))
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help=SOURCE)
    opts = parser.parse_args()
    table = compile_table(opts.source.read_bytes())
    TABLE.write_text(json.dumps(table, separators=(',', ':'))+'\n', encoding='utf-8')
    catalogue()
