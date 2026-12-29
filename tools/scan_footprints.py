"""Publish the geographic extent and size-dependent edge limits of FMAP scans."""
import argparse
import json
import math
from pathlib import Path

if __package__:
    from .scan_progress import ROOT, STEP_KM, RADIUS_KM, footprints, read, summary
else:
    from scan_progress import ROOT, STEP_KM, RADIUS_KM, footprints, read, summary

OUTPUT = ROOT / "site/media/radar/footprints.json"
SIDES_PX = (20, 40, 80, 160)


def extent(rect, transform):
    """Outer source-pixel edges in degrees, east remains continuous across zero."""
    x, y, w, h = rect
    dx, skew_x, x0, skew_y, dy, y0 = transform[:6]
    if (skew_x, skew_y, dx, dy) != (0, 0, STEP_KM * 1000, -STEP_KM * 1000):
        raise ValueError("Unexpected FMAP pixel transform")
    per_degree = math.radians(RADIUS_KM * 1000)
    west = (x0 + x * dx) / per_degree % 360
    east = west + w * dx / per_degree
    north = (y0 + y * dy) / per_degree
    south = north + h * dy / per_degree
    if not -90 <= south < north <= 90 or not west < east <= west + 360:
        raise ValueError("Invalid geographic bounds")
    return dict(west=round(west, 8), east=round(east, 8),
                north=round(north, 8), south=round(south, 8))


def size_limit(windows, side_px):
    """Upper bound for integer centre cells, without masks inside a window."""
    # Same neighbourhood as pyramid_layers.pyramid_scan and pyramids.complete.
    border = math.ceil(.93 * side_px + 2)
    total = shared = 0
    for row in windows:
        interior = (max(0, row["width"] - 2*border)
                    * max(0, row["height"] - 2*border))
        total += min(interior, row["validPixels"])
        if row["paired"]:
            shared += min(interior, row["sharedPixels"])
    return dict(side=side_px * STEP_KM, border=border,
                areaKm2=round(total * STEP_KM**2),
                pairedAreaKm2=round(shared * STEP_KM**2))


def build(root=ROOT):
    # Reuse the progress bar's inclusion, registration and overlap checks.
    progress = summary(root)
    sources = read(root / "atlas/sources.json")
    transform = sources["Left"]["transform"]
    if transform != sources["Right"]["transform"]:
        raise ValueError("The two looks require a common FMAP grid")
    windows = []
    for path in progress["reports"]:
        report = read(root / path)
        paired = "records" in report
        rows = (report["records"] if paired else
                [s for s in report["scenes"] if s.get("window") is not None])
        for row, (rect, pixels, count) in zip(rows, footprints(root / path, report), strict=True):
            if not count:
                continue
            h, w = row["shape"]
            if not w > 0 or not h > 0 or w*h != pixels:
                raise ValueError("Invalid corrected pixel dimensions")
            windows.append(dict(id=row["id"], width=w, height=h,
                                paired=paired, validPixels=count,
                                sharedPixels=row["shared_pixels"] if paired else None,
                                **extent(rect, transform)))
    if (len(windows) != progress["windows"]
            or len({w["id"] for w in windows}) != len(windows)
            or sum(w["validPixels"] for w in windows) != progress["validPixels"]):
        raise ValueError("Resolve repeated footprints or window IDs before mapping")
    masks = read(root / "research/review/visual.json")["masks"]
    if set(masks) != {w["id"] for w in windows}:
        raise ValueError("Visual masks must cover exactly the counted FMAP windows")
    for window in windows:
        key = window["id"]
        row = masks[key]
        mask, both = row.get("mask"), row.get("paired")
        if not all(isinstance(s, str) and len(s) == 24*12 and set(s) <= set("012")
                   for s in (mask, both)):
            raise ValueError(f"Invalid FMAP mask for {key}")
        if (any(b > a for a, b in zip(mask, both)) or mask == "0"*288
                or bool(window["sharedPixels"]) != (both != "0"*288)):
            raise ValueError(f"Inconsistent FMAP overlap for {key}")
        window.update(mask=mask, both=both)
    shared = sum(w["sharedPixels"] or 0 for w in windows)
    return dict(windows=windows, sizes=[size_limit(windows, s) for s in SIDES_PX],
                areaKm2=progress["areaKm2"], pairedAreaKm2=round(shared * STEP_KM**2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = json.dumps(build(), separators=(",", ":"), allow_nan=False) + "\n"
    if args.write:
        OUTPUT.write_text(data, encoding="utf-8")
    elif not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != data:
        raise SystemExit("Refresh with python tools/scan_footprints.py --write")
