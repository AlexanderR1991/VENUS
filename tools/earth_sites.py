"""Fixed Mapzen Skadi windows. No network access without --download."""
import argparse
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import tempfile
from urllib.request import urlopen

import numpy as np

if __package__:
    from .earth_blind import search, WIDTHS
else:
    from earth_blind import search, WIDTHS


SITES = {
    "dahshur": dict(tile="N29E031", center=(29.80, 31.21), widths=WIDTHS, ratio=1,
                    radius=60, markers={"bent": (29.7902357, 31.20946815),
                                        "red": (29.8085513, 31.20624445)}),
    "aguada_fenix": dict(tile="N17W092", center=(17.81, -91.14),
                         widths=(1000, 1200, 1400, 1600), ratio=3.5,
                         radius=250, markers={"approximate_site": (17.80532, -91.14111)})
}
DIGESTS = {
    "N29E031": "5e2d265021687ec4eb108230219b4de2ed03f393da57dd7bf61e5a7773f07fd0",
    "N17W092": "f1c77bea06f363051fea560c183f40ef2a7deb5cfc914e86c06b40a1b7e0306c"
}
SIZE = 3601
RAW_BYTES = SIZE*SIZE*2
WINDOW = 180
SHIFT = 216  # +/- 0.06 degrees in longitude
BASE = "https://s3.amazonaws.com/elevation-tiles-prod/skadi"


def source(tile):
    if tile not in {site["tile"] for site in SITES.values()}:
        raise ValueError("Unexpected tile")
    return f"{BASE}/{tile[:3]}/{tile}.hgt.gz"


def decode(data, expected):
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
        raw = stream.read(RAW_BYTES+1)
    if len(raw) != RAW_BYTES:
        raise ValueError("Expected 3601 x 3601 signed Int16 elevations")
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected:
        raise ValueError(f"Unexpected HGT SHA-256: {digest}")
    return np.frombuffer(raw, dtype=">i2").reshape(SIZE, SIZE), digest


def read_tile(tile, cache, download=False):
    url = source(tile)
    path = cache / f"{tile}.hgt.gz"
    if path.exists():
        return decode(path.read_bytes(), DIGESTS[tile])
    if not download:
        raise FileNotFoundError(f"{path} missing. Supply --download to fill the cache.")
    with urlopen(url, timeout=90) as response:
        data = response.read(32*1024**2 + 1)
    if len(data) > 32*1024**2:
        raise ValueError("Unexpected compressed file size")
    result = decode(data, DIGESTS[tile])
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as tmp:
        tmp.write(data)
    Path(tmp.name).replace(path)
    return result


def spacing(lat):
    # WGS84 radii of curvature at window centre.
    phi = math.radians(lat)
    step = math.radians(1/3600)
    e2 = 0.0066943799901413165
    k = 1 - e2*math.sin(phi)**2
    return (6378137*math.cos(phi)*step/math.sqrt(k), 6378137*(1-e2)*step/k**1.5)


def window(grid, cfg, shift):
    tile = cfg["tile"]
    north = int(tile[1:3]) + 1
    west = int(tile[4:]) * (-1 if tile[3] == "W" else 1)
    lat, lon = cfg["center"]
    i = round((lon-west)*3600) + shift - WINDOW//2
    j = round((north-lat)*3600) - WINDOW//2
    if grid.shape != (SIZE, SIZE) or min(i, j) < 0 or max(i, j)+WINDOW > SIZE:
        raise ValueError("Window outside expected 1-degree tile")
    z = grid[j:j+WINDOW, i:i+WINDOW]
    if np.any((z < -500) | (z > 9000)):
        raise ValueError("Void or implausible land elevation in search window")
    return z, north-j/3600, west+i/3600


def evaluate(grid, cfg, shift):
    z, north, west = window(grid, cfg, shift)
    dx, dy = spacing(cfg["center"][0])
    report = search(z, dx, dy, cfg["widths"], cfg["ratio"])
    hits = report["hits"]
    location = {}
    for key, (lat, lon) in cfg["markers"].items():
        lon += shift/3600
        row, col = (north-lat)*3600, (lon-west)*3600
        margin = .8*max(cfg["widths"]) + cfg["radius"]
        if min(col*dx, row*dy, (WINDOW-1-col)*dx, (WINDOW-1-row)*dy) < margin:
            raise ValueError("Reference neighbourhood lacks complete windows")
        choices = [(math.hypot((p["col"]-col)*dx, (p["row"]-row)*dy), rank, p)
                   for rank, p in enumerate(hits, 1)]
        nearest, matched = None, False
        if choices:
            dist, rank, point = min(choices)
            matched = dist <= cfg["radius"]
            nearest = dict(rank=rank, offset_m=round(dist, 1), length_m=point["length_m"],
                           r=point["r"], angle_deg=point["azimuth_from_east_deg"])
        location[key] = dict(lat=lat, lon=round(lon, 8), within_radius=matched, nearest=nearest)
    area = report["centres_area_km2"]
    return dict(northwest_sample=[round(north, 8), round(west, 8)], centres_km2=area,
                marks=len(hits), marks_per_km2=round(len(hits)/area, 4),
                windows=sum(w["centres"] for w in report["windows"]), locations=location)


def run(cfg, cache, download=False):
    tile = cfg["tile"]
    grid, digest = read_tile(tile, cache, download)
    windows = {key: evaluate(grid, cfg, shift)
               for key, shift in [("target", 0), ("west", -SHIFT), ("east", SHIFT)]}
    return dict(url=source(tile), hgt_sha256=digest, arcseconds=1, window_pixels=WINDOW,
                lengths_m=cfg["widths"], aspect=cfg["ratio"], radius_m=cfg["radius"],
                comparison=windows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="fetch missing Skadi tiles")
    parser.add_argument("--cache", type=Path, default=Path.home()/".cache"/"venus-skadi")
    args = parser.parse_args()
    output = {key: run(cfg, args.cache, args.download) for key, cfg in SITES.items()}
    print(json.dumps(output, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
