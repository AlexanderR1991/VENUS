"""Measure F20–F21 on one planar, lens-corrected image. See research/earth-blind/field-notes.md."""
import argparse
import json
import sys

import numpy as np


def example():
    """Invented oblique view, deliberately unrelated to the published distances."""
    def pixel(x, y):
        return [(200 + 400*x + 20*y)/(1 + .2*y), (120 + 350*y)/(1 + .2*y)]

    def control(x, y):
        return pixel(x, y) + [x, y]

    return dict(origin="synthetic", limit_mm=5,
                fit=[control(0, 0), control(2, 0), control(2, 3), control(0, 3)],
                holdout=[control(.7, 1.8), control(1.3, .7)],
                F20={"W": pixel(.25, 1), "E": pixel(1.75, .9)},
                F21={"W": pixel(.25, 2.4), "E": pixel(1.75, 2.1)})


def _normalize(p):
    center = p.mean(axis=0)
    scale = np.linalg.norm(p - center, axis=1).mean() / np.sqrt(2)
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Degenerate coordinates")
    return (p - center) / scale, center, scale


def _rectify(fit, pixels):
    """Normalized direct linear transform. No outlier removal or holdout refit."""
    uv, center, scale = _normalize(fit[:, :2])
    xy, offset, unit = _normalize(fit[:, 2:])
    p = np.column_stack((uv, np.ones(len(fit))))
    z = np.zeros_like(p)
    a = np.vstack((np.c_[p, z, -xy[:, :1]*p], np.c_[z, p, -xy[:, 1:]*p]))
    # Four pairs give an 8x9 matrix. We need the ninth right singular vector.
    _, s, vh = np.linalg.svd(a, full_matrices=len(fit) == 4)
    h = vh[-1].reshape(3, 3)
    if s[7] <= s[0]*1e-8 or np.linalg.cond(h) > 1e8:
        raise ValueError("Ill-conditioned control geometry")
    query = (pixels - center) / scale
    # A point outside the convex hull sees the fit points in an open semicircle.
    for q in query[len(fit):]:
        dx, dy = (uv - q).T
        angles = np.sort(np.arctan2(dy, dx))
        if np.diff(np.r_[angles, angles[0] + 2*np.pi]).max() > np.pi + 1e-10:
            raise ValueError("Point outside the calibration area")
    xyz = np.c_[query, np.ones(len(query))] @ h.T
    w = xyz[:, 2]
    if not (np.all(w > 1e-10) or np.all(w < -1e-10)):
        raise ValueError("Projection crosses the horizon")
    return xyz[:, :2] / w[:, None] * unit + offset


def measure(data):
    """x increases eastward, y down the inclined floor, both in metres."""
    def rows(values, minimum, width):
        a = np.asarray(values)
        if (a.ndim != 2 or len(a) < minimum or a.shape[1] != width or
                a.dtype.kind not in 'iuf' or not np.isfinite(a).all()):
            raise ValueError(f"Expected at least {minimum} rows of {width} finite numbers")
        return a.astype(float)

    if data["origin"] not in ("synthetic", "unverified"):
        raise ValueError("Specify synthetic or unverified input")
    limit = data["limit_mm"]
    if type(limit) not in (int, float) or not np.isfinite(limit) or limit <= 0:
        raise ValueError("Set a positive error limit in mm before fitting")
    fit = rows(data["fit"], 4, 4)
    controls = np.vstack((fit, rows(data["holdout"], 1, 4)))
    marks = rows([data[f][side] for f in ("F20", "F21") for side in ("W", "E")], 4, 2)
    pixels = np.vstack((controls[:, :2], marks))
    for points in (pixels, controls[:, 2:]):
        if len(np.unique(points, axis=0)) != len(points):
            raise ValueError("Repeated mark or control")
    xy = _rectify(fit, pixels)
    errors = 1000*np.linalg.norm(xy[:-4] - controls[:, 2:], axis=1)
    if not np.isfinite(xy).all() or errors.max() > limit:
        raise ValueError(f"Check failed, max fit {errors[:len(fit)].max():.3f} mm, "
                         f"max holdout {errors[len(fit):].max():.3f} mm")
    first, last = xy[-4:].reshape(2, 2, 2)
    if any(pair[0, 0] >= pair[1, 0] for pair in (first, last)):
        raise ValueError("Expected west before east")
    lateral, lengths = (1000*(last - first)).T
    if np.max(abs(lateral)) > limit or np.min(lengths) <= 0:
        raise ValueError("Check edge alignment and F20/F21 order")
    return dict(origin=data["origin"], limit_mm=limit, fit_errors_mm=errors[:len(fit)].tolist(),
                holdout_errors_mm=errors[len(fit):].tolist(), lateral_mm_WE=lateral.tolist(),
                west_mm=float(lengths[0]), east_mm=float(lengths[1]),
                west_minus_east_mm=float(lengths[0] - lengths[1]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="measure synthetic marks")
    mode.add_argument("--example", action="store_true", help="print synthetic input JSON")
    args = parser.parse_args()
    try:
        data = example() if args.demo or args.example else json.load(sys.stdin)
        print(json.dumps(data if args.example else measure(data), indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, OverflowError, np.linalg.LinAlgError) as exc:
        parser.error(str(exc))
