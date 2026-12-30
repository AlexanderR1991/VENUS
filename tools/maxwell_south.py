"""Repeat the fixed Magellan comparison immediately south of the Maxwell reference."""
import hashlib
import json
import math

import numpy as np
from scipy.ndimage import map_coordinates

from tools.correlate import coeff, passed
from tools.pyramid_t13 import ETAG, URL
from tools.pyramids import array_scan, square_pixels
from tools.survey_alpha import read_crop
from tools.survey_grid import ROOT

# Original [260095, 26369, 3634, 768]. No overlap. Two adjacent 384-row bands.
SOUTH = (260095, 27137, 3634, 768)
DIGEST = {
    "Left": (
        "3804f9fbe5c5d6cae6cce67cdb4b807531be19866fa09c87af07bda83fa00173",
        "1cd6042289c176c415a898055f7ae97d0385185bc37ab24d102a2581dc253a49",
    ),
    "Stereo": (
        "6dfb49099d8b9af3ec62fe7e48062b2fb4f5dcd69a9b16ffdb3b4476ebf17d27",
        "036301857c976a7e85c7268d56e561af36cdd0af0509e8410e740075e95e6ec1",
    ),
    "Right": (
        "82d8002eef7ba95c09128b410db0c96751d22ecc6db8f250816c527641becad1",
        "82d8002eef7ba95c09128b410db0c96751d22ecc6db8f250816c527641becad1",
    ),
}
C, S = math.cos(math.pi / 6), math.sin(math.pi / 6)


def fetch(look, band):
    source = json.loads((ROOT / "atlas/sources.json").read_text())
    x, y, w, h = SOUTH
    window = [x, y + band * (h // 2), w, h // 2]
    if look == "Stereo":
        window[1] -= 9764
        raster = read_crop(URL, ETAG, window, 173307, 8138891.6025)
    else:
        meta = source[look]
        raster = read_crop(meta["url"], meta["etag"], window, 230948, 8871191.6025)
    if hashlib.sha256(raster.tobytes()).hexdigest() != DIGEST[look][band]:
        raise ValueError(f"Different source samples for {look}/{band}")
    return raster


def profiles(grid):
    """Match the original A3 profiling phase. Disallow missing interpolation inputs."""
    ny, nx = grid.shape
    limit = math.ceil(math.hypot(ny, nx))
    z, k = np.mgrid[-math.ceil(limit / 3):math.ceil(limit / 3)+1, -limit:limit+1]
    x = 864 + 3*z*S + k*C
    y = 134 + 3*z*C - k*S
    ok = (x >= 10) & (x <= nx-11) & (y >= 10) & (y <= ny-11)
    row = np.full(x.shape, np.nan)
    x, y = x[ok], y[ok]
    profile = np.zeros(x.size)
    for j in range(-7, 8):
        for t in np.arange(-1.5, 2, .5):
            profile += map_coordinates(grid, [y+j*C-t*S, x+j*S+t*C], order=1, output=float)
    row[ok] = profile / 105
    score = np.minimum(np.roll(row, 6, 1), np.roll(row, -6, 1)) - row
    for d in range(1, 5):
        score[(row > np.roll(row, d, 1)) | (row >= np.roll(row, -d, 1))] = np.nan
    trough = score >= 5
    match = np.logical_or.reduce([np.roll(trough, d, 1) for d in range(-2, 3)])
    # Same denominator for all seven trial spacings. All five minima must pass.
    start = np.isfinite(np.roll(row, 8, 1)) & np.isfinite(np.roll(row, -72, 1))
    start[:, :10] = False
    start[:, -90:] = False
    counts = {}
    for step in range(10, 17):
        keep = start.copy()
        for i in range(5):
            keep &= np.roll(match, -i*step, 1)
        counts[step] = int(keep.sum())
        if step == 13:
            seven = keep & np.roll(match, -65, 1) & np.roll(match, -78, 1)
            print("Seven (z,k)", list(zip(z[seven].tolist(), k[seven].tolist())))
    print("Starts", int(start.sum()), "at least five", counts)


def compare(left, stereo, x, y, dx, dy):
    """Fixed nominal slots, relative to the left profile origin. No recentering."""
    for name, grid, u, v in (("Left", left, x, y), ("Stereo", stereo, x+dx, y+dy)):
        t, j, b = np.mgrid[-8:87, -7:8, -1.5:2:.5]
        values = map_coordinates(grid, [v+j*C-(t+b)*S, u+j*S+(t+b)*C], order=1, output=float)
        p = values.mean(axis=(1, 2))
        out = []
        for n in range(7):
            found = []
            for i in range(8+13*n-2, 8+13*n+3):
                if p[i] <= p[i-4:i].min() and p[i] < p[i+1:i+5].min():
                    delta = min(p[i-6], p[i+6]) - p[i]
                    if delta >= 5:
                        found.append((i-8, round(float(delta), 2)))
            out.append(found or None)
        print(name, out)


def main():
    grids = {}
    for look in DIGEST:
        dn = np.vstack([fetch(look, band) for band in (0, 1)])
        print(look, "valid DN", int(np.count_nonzero(dn)), "/", dn.size)
        if not dn.any():
            continue
        # The pyramid search uses local map scale; profile comparisons keep the A3 grid.
        metric = square_pixels(dn, round(dn.shape[1] * math.cos(math.radians(64.455305))))
        hits, counts = array_scan(metric, "radar")
        print("Pyramids", metric.shape, counts, hits[:1])
        grid = grids[look] = square_pixels(dn, 1536)
        profiles(grid)
        for y in (0, 384):
            for x in range(0, 1536, 384):
                tile = grid[y:y+384, x:x+384]
                if np.isfinite(tile).all():
                    print("A3", x, y, [passed(coeff(tile.astype(float), a, d))
                                      for a, d in ((81, 4.95), (168, 4.80))])
    for z, k, dx, dy in ((90, -723, -15, -4), (222, 27, -15, -6)):
        compare(grids["Left"], grids["Stereo"], 864+3*z*S+k*C, 134+3*z*C-k*S, dx, dy)


if __name__ == "__main__":
    main()
