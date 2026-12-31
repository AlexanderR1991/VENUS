"""Build the on-demand, lossless Magellan GTDR v2 layer from atlas/sources.json.

Run python tools/water_native.py [local.tif] with numpy and tifffile.
Each block contains 512 west-to-east rows, little-endian 16-bit deltas,
reset at each row. zlib wraps each block for browser DecompressionStream.
"""
from pathlib import Path
import hashlib
import json
import sys
import urllib.request
import zlib
import io

import numpy as np
import tifffile

ROOT = Path(__file__).resolve().parents[1]
NAME = "Venus_Magellan_Topography_Global_4641m_v02.tif"
META = json.loads((ROOT / "atlas/sources.json").read_text())[NAME]
OUT = ROOT / "site/media/gtdr-v2"


def download():
    for url in (META["url"], "https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/" + NAME):
        try:
            with urllib.request.urlopen(url, timeout=100) as response:
                data = response.read(META["bytes"] + 1)
            if hashlib.sha256(data).hexdigest() == META["sha256"]:
                return data
            print("Unexpected response from", url, len(data))
        except OSError as exc:
            print(url, exc)
    raise RuntimeError("Could not retrieve verified GTDR")


def build(data):
    if len(data) != META["bytes"] or hashlib.sha256(data).hexdigest() != META["sha256"]:
        raise ValueError("GTDR checksum mismatch")
    z = tifffile.imread(io.BytesIO(data))
    assert z.shape == (4096, 8192) and z.dtype == np.int16
    valid = z[z != META["nodata"]]
    assert (valid.min(), valid.max()) == (-2951, 11687)
    OUT.mkdir(exist_ok=True)
    parts = []
    for i, block in enumerate(np.split(z, 8)):
        delta = np.diff(block, axis=1, prepend=np.zeros((512, 1), dtype="<i2"))
        packed = zlib.compress(delta.astype("<i2").tobytes(), 6)
        decoded = np.frombuffer(zlib.decompress(packed), "<i2").reshape(block.shape)
        assert np.array_equal(decoded.cumsum(axis=1, dtype="<i2"), block)
        (OUT / f"{i}.bin").write_bytes(packed)
        parts.append({"bytes": len(packed), "sha256": hashlib.sha256(packed).hexdigest()})
    info = dict(source=META["sha256"], cells=int(valid.size), blocks=parts)
    (OUT / "manifest.json").write_text(json.dumps(info, indent=2) + "\n")
    print("Native GTDR", info["cells"], "cells,", sum(b["bytes"] for b in parts), "bytes")


if __name__ == "__main__":
    build(Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else download())
