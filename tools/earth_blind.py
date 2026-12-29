"""Location-free template search in local elevation grids. Uses only NumPy."""
import argparse
import base64
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np


SOURCE = Path(__file__).resolve().parents[1] / "site" / "plateau-data.js"
DX, DY = 96506.43 / 3600, 110852.09 / 3600
WIDTHS = (100, 150, 200, 250, 300, 360, 450, 600, 750, 900)
MIN_R, MIN_HEIGHT, MIN_GAIN = 0.75, 5, 0.02
TOLERANCE = 60.0


def load_giza():
    js = SOURCE.read_text(encoding="utf-8")
    encoded = "".join(re.findall(r"'([A-Za-z0-9+/=]+)'", js.split("atob(", 1)[1]))
    raw = base64.b64decode(encoded, validate=True)
    z = np.frombuffer(raw, dtype=np.uint8).reshape(180, 180).astype(float) - 2
    return z, hashlib.sha256(raw).hexdigest()


def landmarks():
    js = SOURCE.read_text(encoding="utf-8")
    forms = json.loads(js.split("export const forms = ")[1].split("export const elevations")[0])
    x0 = (31.134204 - 31.1) * 96506.43
    y0 = (30 - 29.979180) * 110852.09
    return [(name, x0 + p["x"], y0 + p["z"])
            for name, p in zip(["Cheops", "Chephren", "Mykerinos"], forms, strict=True)]


def templates(x, y, ratio, round_control):
    # x, y are offsets scaled by the long half-side. Compare elongated
    # forms to equally elongated smooth profiles in the same orientations.
    angles = [0] if round_control and ratio == 1 else range(0, 90 if ratio == 1 else 180, 15)
    for angle in angles:
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        u, v = x*c + y*s, ratio*(y*c - x*s)
        if round_control:
            for factor in (.88, 1, 1.13, 1.25, 1.4):
                radius = np.hypot(u, v) / factor
                for cut in (1, .75, .5):
                    yield np.clip((1 - radius) / cut, 0, 1), angle, cut
                yield np.exp(-3 * radius**2), angle, None
        else:
            radius = np.maximum(abs(u), abs(v))
            for cut in (1, .75, .5):
                yield np.clip((1 - radius) / cut, 0, 1), angle, cut


def search(z, dx=DX, dy=DY, widths=WIDTHS, ratio=1):
    """Scan every complete window, without reference coordinates or true sizes."""
    z = np.asarray(z, dtype=float)
    if z.ndim != 2 or not z.size or not np.isfinite(z).all():
        raise ValueError("Expected a complete finite 2D grid in metres")
    if (not all(math.isfinite(v) and v > 0 for v in (dx, dy, ratio, *widths))
            or ratio < 1 or not widths or len(set(widths)) != len(widths)):
        raise ValueError("Expected positive spacing, distinct lengths and aspect ratio >= 1")
    rows, cols = z.shape
    z = z - z.mean()
    fz, f2 = np.fft.rfft2(z), np.fft.rfft2(z*z)
    candidates, coverage = [], np.zeros_like(z, dtype=bool)
    stats = []
    for width in widths:
        ry, rx = int(.8*width/dy), int(.8*width/dx)
        if width/ratio < 3*max(dx, dy) or 2*ry+1 > rows or 2*rx+1 > cols:
            raise ValueError(f"{width} m: window too large or short side below three pixels")
        j, i = np.mgrid[-ry:ry+1, -rx:rx+1]
        x, y = 2*i*dx/width, 2*j*dy/width
        mask = np.hypot(x, y) <= 1.6
        # The central crop makes circular FFT correlation exact for complete
        # windows. All template profiles and the sampling mask are centrosymmetric.
        crop = np.s_[ry:rows-ry, rx:cols-rx]

        def correlate(weights, data=fz):
            h = np.zeros_like(z)
            h[j, i] = weights * mask
            return np.fft.irfft2(data * np.fft.rfft2(h).conj(), s=z.shape, axes=(0, 1))[crop]

        energy = correlate(mask, f2) - correlate(mask)**2 / mask.sum()
        for axis in (x, y):
            energy -= correlate(axis)**2 / np.sum(axis[mask]**2)
        norm = np.sqrt(np.maximum(energy, 0))
        valid = norm > 1e-4
        norm[~valid] = np.inf
        best, height, round_r, angles, cuts = np.zeros((5, *norm.shape))
        for control in (False, True):
            for profile, angle, cut in templates(x, y, ratio, control):
                profile = profile - profile[mask].mean()
                scale = np.linalg.norm(profile[mask])
                projection = correlate(profile / scale)
                r = projection / norm
                if control:
                    np.maximum(round_r, r, out=round_r)
                    continue
                take = r > best
                best[take], height[take] = r[take], projection[take] / scale
                angles[take], cuts[take] = angle, cut
        gain = best**2 - round_r**2
        preliminary = valid & (best >= MIN_R) & (height >= MIN_HEIGHT)
        passed = preliminary & (gain >= MIN_GAIN)
        coverage[crop] = True
        stats.append(dict(length_m=width, centres=int(norm.size),
                          before_control=int(preliminary.sum()), after_control=int(passed.sum())))
        for row, col in zip(*np.where(passed)):
            candidates.append(dict(col=int(col)+rx, row=int(row)+ry, length_m=width,
                                   azimuth_from_east_deg=int(angles[row, col]),
                                   flat_fraction=float(1 - cuts[row, col]),
                                   r=round(float(best[row, col]), 6),
                                   gain=round(float(gain[row, col]), 6)))
    hits = []
    for p in sorted(candidates, key=lambda a: (-a["r"], -a["gain"], a["length_m"])):
        if all(math.hypot((p["col"]-q["col"])*dx, (p["row"]-q["row"])*dy)
               >= max(p["length_m"], q["length_m"])/2 for q in hits):
            hits.append(p)
    return dict(shape=list(z.shape), spacing_m=[dx, dy], aspect=ratio,
                centres_area_km2=round(float(coverage.sum())*dx*dy/1e6, 4),
                thresholds=dict(r=MIN_R, relief_m=MIN_HEIGHT, gain=MIN_GAIN),
                windows=stats, hits=hits)


def compare(report, locations):
    dx, dy = report["spacing_m"]
    pairs = sorted((math.hypot(hit["col"]*dx-x, hit["row"]*dy-y), name, k)
                   for name, x, y in locations for k, hit in enumerate(report["hits"], 1))
    by_name, taken = {}, set()
    for distance, name, rank in pairs:
        if distance <= TOLERANCE and rank not in taken and name not in by_name:
            by_name[name] = dict(rank=rank, offset_m=round(distance, 1))
            taken.add(rank)
    return {name: by_name.get(name) for name, _, _ in locations}


def injections(z, baseline):
    # Same subpixel positions, sizes and rotations for both alternatives.
    gen = np.random.default_rng(763)
    y, x = np.indices(z.shape) * np.array([DY, DX])[:, None, None]
    square, circle = z.copy(), z.copy()
    locations = []
    for row in range(24, 160, 32):
        for col in range(24, 160, 32):
            x0, y0 = (gen.uniform(-.5, .5, 2) + [col, row]) * [DX, DY]
            locations.append((len(locations), x0, y0))
            angle = gen.uniform(0, math.pi/2)
            c, s = math.cos(angle), math.sin(angle)
            half = gen.uniform(95, 140)
            u, v = (x-x0)/half, (y-y0)/half
            dist = np.maximum(abs(u*c+v*s), abs(v*c-u*s))
            square += 20 * np.clip((1 - dist)/.5, 0, 1)
            circle += 20 * np.clip((1 - np.hypot(u, v)*math.sqrt(math.pi)/2)/.5, 0, 1)
    result = dict(seed=763, n=len(locations), height_m=20, side_range_m=[190, 280],
                  flat_fraction=.5)
    prior = set()
    for key, run in [("unmodified", baseline), ("flat_square", search(square)),
                     ("round", search(circle))]:
        matched = {k for k, v in compare(run, locations).items() if v is not None}
        result[key] = len(matched)
        if key == "unmodified":
            prior = matched
        else:
            result[key + "_new"] = len(matched - prior)
    return result


def benchmark():
    z, digest = load_giza()
    report = search(z)
    report["packed_sha256"] = digest
    report["match_radius_m"] = TOLERANCE
    report["landmarks"] = compare(report, landmarks())
    report["unmatched"] = len(report["hits"]) - sum(v is not None for v in report["landmarks"].values())
    report["injections"] = injections(z, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="numeric CSV, north up, elevations in metres")
    parser.add_argument("--dx", type=float, help="east spacing (m)")
    parser.add_argument("--dy", type=float, help="south spacing (m)")
    parser.add_argument("--lengths", type=float, nargs="+", help="long side lengths (m)")
    parser.add_argument("--aspect", type=float, help="long / short side")
    args = parser.parse_args()
    if args.csv:
        if args.dx is None or args.dy is None:
            parser.error("--csv requires --dx and --dy in metres")
        report = search(np.loadtxt(args.csv, delimiter=","), args.dx, args.dy,
                        args.lengths if args.lengths is not None else WIDTHS,
                        args.aspect if args.aspect is not None else 1)
    else:
        if any(v is not None for v in vars(args).values()):
            parser.error("custom parameters require --csv")
        report = benchmark()
    print(json.dumps(report, allow_nan=False, separators=(",", ":")).replace("},{", "},\n{"))


if __name__ == "__main__":
    main()
