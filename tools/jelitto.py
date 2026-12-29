"""Reproduce three ratios from Hans Jelitto. Sources: research/jelitto/rechnung.md."""

import argparse
from math import isclose, pi
from typing import NamedTuple


class Ratios(NamedTuple):
    sun: float      # Cheops / light-second vs Earth / Sun volume
    venus: float    # Cheops / Chefren volume vs Earth / Venus volume
    mercury: float  # Cheops / Mykerinos side vs Earth / Mercury aphelion


LIGHT_SECOND_M = 299_792_458
EARTH_KM = 6371.0
MERCURY_KM = 2439.7


def pyramid_ratios(cheops_m, chefren_m, mykerinos_side_m):
    c, h_c = cheops_m
    f, h_f = chefren_m
    # The common 1/3 cancels in the ratio of ideal pyramid volumes.
    return Ratios(c / LIGHT_SECOND_M, c**2 * h_c / (f**2 * h_f), c / mykerinos_side_m)


def percent(built, astronomical):
    return 100 * (built / astronomical - 1)


def compare(built, astronomical):
    return Ratios(*(percent(b, a) for b, a in zip(built, astronomical)))


def results():
    # Historical examples from the 2013 slides and the author's website.
    original = pyramid_ratios((230.364, 146.59), (215.262, 143.70), 105.501)
    historical = Ratios(
        1 / 1_301_000,
        1.0832122e12 / (4 * pi / 3 * 6051**3),  # km³
        1.0167 / 0.46669,  # au
    )
    # NASA fact sheets, 2024. The volume ratios use volumetric mean radii.
    nasa = Ratios((EARTH_KM / 695700)**3, (EARTH_KM / 6051.8)**3, 152.100 / 69.818)
    # Case Western Reserve University, Major Pyramid Statistics. Metres.
    cheops = (230.33, 146.59)
    chefren = (215, 143.5)
    x, y, height = 102.2, 104.6, 65
    alternative = pyramid_ratios(cheops, chefren, (x + y) / 2)
    rows = {
        "A · Historische Beispielwerte": compare(original, historical),
        "B · NASA, gleiche Baumaße": compare(original, nasa),
        "C · NASA und andere Baumaße": compare(alternative, nasa),
    }
    checks = {
        "Kante 102,2 m": percent(cheops[0] / x, nasa.mercury),
        "Kante 104,6 m": percent(cheops[0] / y, nasa.mercury),
        "Volumen statt Aphel": percent(
            cheops[0]**2 * cheops[1] / (x * y * height), (EARTH_KM / MERCURY_KM)**3
        ),
    }
    return rows, checks


def check(rows, checks):
    # Reference deviations in percent, tolerance in percentage points.
    expected = [
        -0.029651847, 0.091819016, 0.229071316,
         0.054609851, 0.132011923, 0.229652497,
         0.039842541, 0.486431780, 2.251140004,
         3.451740474, 1.078086772, -37.151359697,
    ]
    values = [v for row in rows.values() for v in row] + list(checks.values())
    if len(values) != len(expected):
        raise SystemExit("Unerwartete Anzahl an Ergebnissen.")
    for i, (actual, target) in enumerate(zip(values, expected), start=1):
        if not isclose(actual, target, rel_tol=0, abs_tol=1e-8):
            raise SystemExit(f"Wert {i} weicht ab: {actual} statt {target}.")


def display(value):
    return f"{value:+.3f} %".replace(".", ",").replace("-", "−")


def main():
    parser = argparse.ArgumentParser(description="Gizeh und die Planeten nach Hans Jelitto")
    parser.add_argument("--check", action="store_true", help="Alle zwölf Vergleichswerte prüfen")
    args = parser.parse_args()
    rows, checks = results()
    if args.check:
        check(rows, checks)
    print(f"{'Reihe':32} {'Sonne':>11} {'Venus':>11} {'Merkur':>11}")
    for label, row in rows.items():
        print(f"{label:32}", " ".join(f"{display(v):>11}" for v in row))
    print("\nMerkur · Gegenproben mit den Daten aus C")
    for label, value in checks.items():
        print(f"{label:32} {display(value):>11}")
    if args.check:
        print("\nAlle zwölf Vergleichswerte stimmen.")


if __name__ == "__main__":
    main()
