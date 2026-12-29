"""Offline geometry check for consecutive Mercury apsides, not an archaeological date."""
import argparse
from math import ceil, cos, dist, floor, hypot, radians, remainder, sin, sqrt
from typing import NamedTuple

# NASA/JPL, https://ssd.jpl.nasa.gov/planets/approx_pos.html, table 2a.
# a (au), e, I, L, longitude of perihelion, node (degrees), then rates / century.
MERCURY = ((.38709843, .20563661, 7.00559432, 252.25166724, 77.45771895, 48.33961819),
           (.0, .00002123, -.00590158, 149472.67486623, .15940013, -.12214182))
VENUS = ((.72332102, .00676399, 3.39777545, 181.97970850, 131.76755713, 76.67261496),
         (-.00000026, -.00005107, .00043494, 58517.81560260, .05679648, -.27274174))
EARTH_MOON = ((1.00000018, .01673163, -.00054346, 100.46691572, 102.93005885, -5.11260389),
              (-.00000003, -.00003661, -.01337178, 35999.37306329, .31795260, -.24123856))

# Jelitto P5 (March 2025), tables 3–4. Relative coordinates in metres.
CHAMBERS = ((0, 0, 0), (5.46, 0, 51.99), (-5.59, 0, 74.40))
PLATEAU = ((0, 0, 0), (385.33, -240.04, 17.07), (739.19, -574.45, 7.683))


def position(orbit, t):
    """Heliocentric vector in the J2000 ecliptic, t in Julian centuries from J2000."""
    if not -49.99 <= t <= 10:
        raise ValueError("Outside JPL table 2a time span")
    a, e, inc, mean, peri, node = (v+t*r for v, r in zip(*orbit))
    m = radians(remainder(mean-peri, 360))
    anomaly = m
    for _ in range(6):
        anomaly -= (anomaly-e*sin(anomaly)-m)/(1-e*cos(anomaly))
    x, y = a*(cos(anomaly)-e), a*sqrt(1-e*e)*sin(anomaly)
    w, i, n = map(radians, (peri-node, inc, node))
    u, v = x*cos(w)-y*sin(w), x*sin(w)+y*cos(w)
    return u*cos(n)-v*cos(i)*sin(n), u*sin(n)+v*cos(i)*cos(n), v*sin(i)


def shape(points):
    """Along-axis and transverse distances with first and last points fixed at 0 and 1."""
    m, v, e = points
    axis = dist(m, e)
    left, right = dist(m, v)/axis, dist(v, e)/axis
    along = (1+left*left-right*right)/2
    return along, sqrt(max(0, left*left-along*along))


def sky(t):
    return shape([position(planet, t) for planet in (MERCURY, VENUS, EARTH_MOON)])


M0, RATE = (row[3]-row[4] for row in MERCURY)


def epoch(turns):
    return (360*turns-M0)/RATE


class Pair(NamedTuple):
    orbit: int
    aphelion_year: float
    inside_m: float
    plateau_m: float
    worst_fraction: float


def scan():
    """Enumerate exactly those pairs with model aphelion in [-2699, -2399)."""
    inside, outside = shape(CHAMBERS), shape(PLATEAU)
    first, end = [ceil((M0+RATE*(year-2000)/100)/360-.5) for year in (-2699, -2399)]
    for k in range(first, end):
        t = epoch(k+.5)
        i = dist(inside, sky(epoch(k)))
        o = dist(outside, sky(t))
        yield Pair(k, 2000+100*t, i*dist(CHAMBERS[0], CHAMBERS[2]),
                   o*dist(PLATEAU[0], PLATEAU[2]), max(i, o))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify the published rounded values')
    args = parser.parse_args()
    pairs = list(scan())
    joint = min(pairs, key=lambda p: p.worst_fraction)
    plateau = min(pairs, key=lambda p: p.plateau_m)
    print(f'{len(pairs)} Mercury pairs | approximate model, aphelion in [-2699, -2399)')
    for label, p in [('Joint minimum', joint), ('Plateau minimum', plateau)]:
        print(f'{label} | ~{1-floor(p.aphelion_year)} BCE | chambers {p.inside_m:.2f} m | '
              f'plateau {p.plateau_m:.2f} m | larger relative gap {100*p.worst_fraction:.2f}%')
    if args.check and (len(pairs), round(joint.inside_m, 2), round(joint.plateau_m, 2),
                       round(plateau.plateau_m, 2)) != (1246, .83, 26.27, 20.97):
        raise SystemExit('Check the model inputs and interval')


if __name__ == '__main__':
    main()
