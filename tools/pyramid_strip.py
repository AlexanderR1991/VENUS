"""Supplement a paired pyramid run at internal FMAP seams, using the local cache."""
import argparse
import json
import math
from pathlib import Path

import cv2 as cv
import numpy as np

from tools.edge_trial import bounds, load_strip, read_json
from tools.pyramid_atlas import ROOT, point
from tools.pyramid_layers import LIMIT, MAX_SIDE, measure, metrics, pyramid_scan
from tools.pyramids import complete, prepare, square_pixels, suppress


# Two maximum support radii plus context for the downsampled proposal filters.
# Keep the sampling origin aligned with the largest 16-pixel decimation.
HALO = 384


def seam(left, right):
    """Compare only poses whose verification box crosses the internal seam."""
    if (left.shape != right.shape or left.ndim != 2 or left.shape[1] != 2*HALO
            or left.shape[0] < 2*math.ceil(.93*MAX_SIDE+2)+1):
        raise ValueError("Expected matched, complete seam strips")
    if any(np.any(np.isinf(a) | (a < 0) | (a > 255)) for a in (left, right)):
        raise ValueError("Expected radar intensities or NaN")
    seen = set()
    rows = []
    missing = 0

    def scan(grid, opposite, look):
        other, mask = prepare(opposite)

        def observe(batch, primary):
            nonlocal missing
            chosen = []
            for i, (x, y, d, angle, _) in enumerate(batch):
                radius = .93*d+2
                if math.floor(x-radius) >= HALO or math.ceil(x+radius) < HALO:
                    continue
                key = (x, y, d, angle % 90)
                if key in seen:
                    continue
                seen.add(key)
                if not complete(mask, x, y, radius):
                    missing += 1
                    continue
                chosen.append(i)
            if not chosen:
                return
            scores = measure(other, [batch[i][:4] for i in chosen])
            for i, secondary in zip(chosen, scores):
                x, y, d, angle, _ = batch[i]
                a, b = metrics(primary[i])["score"], metrics(secondary)["score"]
                if look == "Right":
                    a, b = b, a
                rows.append(dict(x=round(x, 3), y=round(y, 3), side_px=round(d, 3),
                                 deg=round(angle, 3) % 90, left=a, right=b,
                                 look=look, score=min(a, b)))

        # The observer sees every valid proposal before thresholding and NMS.
        pyramid_scan(grid, observe=observe)

    scan(left, right, "Left")
    scan(right, left, "Right")
    passing = [p for p in rows if p["score"] >= LIMIT]
    hits = suppress(passing, MAX_SIDE)
    return dict(tested=len(rows), missing=missing, before_nms=len(passing), hits=hits,
                best=max(rows, key=lambda p: p["score"], default=None))


def check_layout(tiles, *, variable_width=False):
    if len(tiles) < 2 or len({t["id"] for t in tiles}) != len(tiles):
        raise ValueError("Expected at least two unique adjacent windows")
    x, y, w, h = tiles[0]["window"]
    for tile in tiles:
        width = tile["window"][2]
        if (min(x, y) < 0 or min(width, h) <= 0 or (not variable_width and width != w)
                or tile["window"] != [x, y, width, h]):
            raise ValueError("Expected adjacent FMAP windows in row order and matching geometry")
        x += width


def corrected_width(rect):
    geo = bounds(rect)
    return round(rect[2]*math.cos(math.radians((geo["north"]+geo["south"])/2)))


def run(tiles, cache, *, variable_width=False):
    check_layout(tiles, variable_width=variable_width)
    widths = [corrected_width(tile["window"]) for tile in tiles]
    # Only a window with a following seam must end on a 16-pixel boundary.
    # The final window contributes its western halo from column zero.
    if min(widths) < HALO or any(w % 16 for w in widths[:-1]):
        raise ValueError("Expected corrected widths of at least one aligned halo")
    previous = None
    records = []
    for idx, tile in enumerate(tiles):
        pair = []
        for look in ("Left", "Right"):
            raw = load_strip(cache / (tile["id"]+"-"+look+".png"),
                             dict(window=tile["window"], sha256=tile[look]))
            pair.append(square_pixels(raw, widths[idx]))
        if previous is not None:
            result = seam(*(np.hstack((a[:, -HALO:], b[:, :HALO]))
                            for a, b in zip(previous, pair)))
            ids = [tiles[idx-1]["id"], tile["id"]]
            for p in result["hits"] + ([result["best"]] if result["best"] else []):
                # Pixel centres are integers. The seam lies at HALO - 0.5.
                side = int(p["x"] >= HALO-.5)
                owner = idx-1+side
                rect, width = tiles[owner]["window"], widths[owner]
                local = dict(p, x=p["x"]-HALO+(0 if side else width))
                p["owner"] = ids[side]
                p.update(point(local, bounds(rect), (rect[3], width)))
            records.append(dict(windows=ids, **result))
        previous = pair
    return dict(method="pyramid-paired-seams-v1", halo=HALO, threshold=LIMIT,
                sourceWindows=tiles, records=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=["artemis", "tellus"])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new output file")
    cv.setNumThreads(1)
    result = run(read_json(ROOT / "research/paired" / (args.group+".json")),
                 ROOT / "cache/layers")
    with args.out.open("x", encoding="utf-8") as target:
        json.dump(result, target, indent=2, allow_nan=False)
        target.write("\n")
