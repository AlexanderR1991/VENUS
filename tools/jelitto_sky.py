"""Hamburg, evening sky. For sources and reproduction see research/jelitto."""
import hashlib
import json
from math import cos, degrees, radians, sin
from pathlib import Path
import re
import sys
import ephem

ROOT = Path(__file__).resolve().parents[1]
# Hand-picked HR numbers for the connecting lines.
LINES = [
    [4301,4295,4554,4660,4301], [4660,4905,5054,5191],
    [424,6789,6322,5903,5563,5735,5430,5903],
    [21,168,264,403,542], [1790,1879,2061,1948,2004,1713,1852,1790],
    [1852,1903,1948], [2890,2473,2286,2216], [2890,2990,2777,2650,2421],
    [3873,3905,4031,4057,3975,3982,4359,4534,4357,4057], [4357,4359],
    [1791,1409,1373,1346,1412,1457,1910], [1791,1577,1708,2088,2095,1791],
    [2845,2943], [2294,2491,2653,2693,2618], [2693,2827],
    [15,165,337,603], [915,1017,1122,1220,1203], [1017,936],
    [8162,8238,8974,8694,8465,8162],
]


def position(az, alt, radius=318):
    # Looking up: east on the left. Equidistant in zenith angle.
    r = radius * (1 - degrees(alt) / 90)
    return 360 - r * sin(az), 360 - r * cos(az)


def angles(value):
    return ':'.join(re.findall(r'-?[0-9.]+', value))


def chart(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != '94b0581379ef9ea49f1ce664734a06d2fbbff2d7487f926acad3e9ef0960e0d8':
        raise ValueError('Expected bsc5-short.json at abffb3b (see research/jelitto)')
    hamburg = ephem.Observer()
    hamburg.lat, hamburg.lon = '53.55', '10.00'
    hamburg.date = '2026/03/19 18:30:00'  # 19:30 CET, illustrative time
    hamburg.pressure = 0
    stars = {}
    groups = [[] for _ in range(6)]
    for s in json.loads(raw):
        mag = float(s['V'])
        if mag > 5.7:
            continue
        star = ephem.FixedBody()
        star._ra = ephem.hours(angles(s['RA']))
        star._dec = ephem.degrees(angles(s['Dec']))
        star._epoch = ephem.J2000
        star.compute(hamburg)
        if star.alt <= 0:
            continue
        x, y = position(star.az, star.alt)
        stars[int(s['HR'])] = (x, y)
        bucket = sum(mag < threshold for threshold in (5, 4.1, 3.3, 2.4, 1.4))
        groups[bucket].append(f'M{x:.1f} {y:.1f}h0')
    print(len(stars), 'stars')
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 720" width="1440" height="1440">
<title>Hamburg · 19.03.2026 · 18:30 UTC</title>
<desc>VENUS · Yale Bright Star Catalogue, BSC5 via Bretton Wade · PyEphem · 53.55° N, 10° E · V ≤ 5.7</desc>
<defs>
<radialGradient id="sky" cx=".62" cy=".62" r=".65">
 <stop stop-color="#142d3c"/><stop offset=".74" stop-color="#09141e"/><stop offset="1" stop-color="#080f17"/>
</radialGradient>
<radialGradient id="halo">
 <stop stop-color="#fff5c3"/><stop offset=".11" stop-color="#ffd999" stop-opacity=".85"/>
 <stop offset=".42" stop-color="#f8ab60" stop-opacity=".22"/><stop offset="1" stop-color="#ee9443" stop-opacity="0"/>
</radialGradient>
</defs>
<circle cx="360" cy="360" r="318" fill="url(#sky)" stroke="#d7bb93" stroke-width="1.2"/>
<g fill="none" stroke="#90b1c9" stroke-width=".8" opacity=".34">
<circle cx="360" cy="360" r="106"/><circle cx="360" cy="360" r="212"/>''']
    for i in range(0, 360, 30):
        x, y = position(radians(i), 0)
        svg.append(f'<path d="M360 360L{x:.1f} {y:.1f}" stroke-dasharray="2 6"/>')
    svg.append('</g><g stroke="#d7bb93" stroke-width="1">')
    for i in range(0, 360, 2):
        x, y = position(radians(i), 0, 323)
        u, v = position(radians(i), 0, 332 if i % 10 == 0 else 326)
        svg.append(f'<path d="M{x:.1f} {y:.1f}L{u:.1f} {v:.1f}" opacity="{.85 if i % 10 == 0 else .45}"/>')
    svg.append('</g><g fill="none" stroke="#a1cbe4" stroke-width="1.12" opacity=".59">')
    for line in LINES:
        points = ' '.join('%.1f,%.1f' % stars[i] for i in line)
        svg.append(f'<polyline points="{points}"/>')
    svg.append('</g><g stroke="#f4fbff" stroke-linecap="round">')
    for group, width, opacity in zip(groups, (1.45,1.95,2.6,3.8,5,7), (.63,.78,.85,.93,1,1)):
        svg.append(f'<path d="{"".join(group)}" stroke-width="{width}" opacity="{opacity}"/>')
    svg.append('</g><g fill="#e2e8eb" font-size="18" font-family="monospace" text-anchor="middle">')
    for i, label in enumerate('NESW'):
        x, y = position(radians(i*90), 0, 347)
        svg.append(f'<text x="{x:.0f}" y="{y+6:.0f}">{label}</text>')
    svg.append('</g><g font-family="Georgia,serif" font-size="21" font-style="italic" fill="#ffdaaa">')
    for planet, dx, dy, size in [(ephem.Venus, -28, 27, 38), (ephem.Jupiter, 16, -13, 23)]:
        body = planet(hamburg)
        x, y = position(body.az, body.alt)
        print(body.name, degrees(body.az), degrees(body.alt), x, y)
        anchor = 'end' if dx < 0 else 'start'
        svg.append(f'''<circle cx="{x:.1f}" cy="{y:.1f}" r="{size}" fill="url(#halo)"/>
<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#fff9dc"/>
<text x="{x+dx:.1f}" y="{y+dy:.1f}" text-anchor="{anchor}" stroke="#09141e" stroke-width="4" paint-order="stroke">{body.name}</text>''')
    svg.append('</g></svg>')
    return '\n'.join(svg) + '\n'


if __name__ == '__main__':
    dest = ROOT / 'site/media/hamburg.svg'
    dest.write_text(chart(Path(sys.argv[1])), encoding='utf-8')
