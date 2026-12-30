"""Download two fixed bands south of PIA00149, retaining unaltered Magellan samples."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from tools.survey_alpha import read_crop
from tools.pyramid_t13 import ETAG, URL
from tools.survey_grid import ROOT

# Original [260095, 26369, 3634, 768]. No overlap. Two adjacent 384-row bands.
SOUTH = (260095, 27137, 3634, 768)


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
    print("SOUTH", look, band, window, "valid", np.count_nonzero(raster),
          "sha256", hashlib.sha256(raster.tobytes()).hexdigest())
    return raster


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("look", choices=["Left", "Right", "Stereo"])
    parser.add_argument("band", type=int, choices=[0, 1])
    parser.add_argument("--out", type=Path, default=Path("."))
    parser.add_argument("--print-png", action="store_true", help="Include lossless public FMAP strip in log")
    args = parser.parse_args()
    raster = fetch(args.look, args.band)
    buf = io.BytesIO()
    Image.fromarray(raster).save(buf, "PNG")
    png = buf.getvalue()
    if not np.array_equal(np.asarray(Image.open(io.BytesIO(png))), raster):
        raise ValueError("Lossy sample export")
    path = args.out / f"maxwell-south-{args.look}-{args.band}.png"
    if path.exists() and path.read_bytes() != png:
        raise FileExistsError(path)
    path.write_bytes(png)
    if args.print_png:
        data = base64.b64encode(png).decode("ascii")
        for i in range(0, len(data), 8192):
            print("FMAP-PNG", i, data[i:i+8192])


if __name__ == "__main__":
    main()
