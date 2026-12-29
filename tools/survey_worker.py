"""One reproducible, bounded job. Explicit download only, no publication."""
import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import tempfile

import cv2 as cv
import numpy as np
from PIL import Image

from tools.edge_trial import bounds
from tools.module_rows import scan as rows
from tools.motif_data import header, META
from tools.pyramid_pairs import compare
from tools.pyramid_refine_pairs import compare as refined
from tools.pyramid_survey import CACHE, read_cached
from tools.ranges import subset
from tools.survey_grid import (LOOKS, digest, identity, read, receipt, status, validate,
                               version, windows)


def measure(tile):
    cv.setNumThreads(1)
    raw = compare(tile)
    meta = dict(window=tile['window'], **bounds(tile['window']))
    grids = [read_cached(dict(meta, stem=tile['id']+'-'+view, sha256=tile[view]))
             for view in LOOKS]
    coverage = {k: status(raw[k]['counts']['valid'], math.prod(raw['shape'])) for k in LOOKS}
    return dict(tile=tile, coverage=coverage, standard=raw, refined=refined(grids, meta),
                modules={k: rows(grids[i], grids[1-i]) for i, k in enumerate(LOOKS)})


def fetch(tiles):
    # Raw offsets in contiguous rows work at the meridian, poles and short final band too.
    if not __debug__:
        raise RuntimeError('Source checks require Python without -O')
    x, y, _, h = tiles[0]['window']
    width = sum(t['window'][2] for t in tiles)
    CACHE.mkdir(parents=True, exist_ok=True)
    for k in LOOKS:
        offsets = header(k)
        meta = META[k]

        def get(j):
            data, tag = subset(meta['url'], offsets[j]+x, width, meta['etag'])
            if tag != meta['etag'] or len(data) != width:
                raise ValueError('Different source mosaic')
            return data

        with ThreadPoolExecutor(max_workers=5) as pool:
            block = np.frombuffer(b''.join(pool.map(get, range(y, y+h))), 'u1').reshape(h, width)
        for t in tiles:
            a, _, w, _ = t['window']
            z = block[:, a-x:a-x+w]
            t[k] = digest(z.tobytes())
            target = CACHE/(t['id']+'-'+k+'.png')
            if target.exists():
                with Image.open(target) as img:
                    if not np.array_equal(np.asarray(img), z):
                        raise ValueError('Conflicting cache entry, preserve for review')
            else:
                with target.open('xb') as f:
                    Image.fromarray(z).save(f, format='PNG')
    return tiles


def publish_local(report, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode='w') as f:
        try:
            print(json.dumps(report, separators=(',', ':'), allow_nan=False), file=f)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.link(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def run(job, parallel, download, check, manifest=None):
    ver = version()
    path = receipt(job, ver)
    if not check and path.exists():
        raise FileExistsError('Job already recorded in this epoch')
    if check:
        archived = read(path)
        validate(archived, ver)
    tiles = windows(job)
    if download:
        tiles = fetch(tiles)
    elif check:
        tiles = [r['tile'] for r in archived['records']]
    elif manifest:
        # Cached acquisition from the same pinned source, checked against decoded DN.
        pinned = {v['id']: v for v in read(manifest)}
        tiles = [pinned[t['id']] for t in tiles]
        if [{k: t[k] for k in ('id', 'window')} for t in tiles] != windows(job):
            raise ValueError('Different source geometry')
    else:
        raise ValueError('New jobs need --download or --manifest')
    with ProcessPoolExecutor(max_workers=parallel) as pool:
        records = list(pool.map(measure, tiles))
    result = dict(schema='venus-batch-v1', job=job, version=ver,
                  payload_sha256=identity(records), records=records)
    validate(result, ver)
    if check:
        if result != archived:
            raise ValueError('Results differ from checked-in record')
    else:
        if version() != ver:
            raise ValueError('Version changed during run')
        publish_local(result, path)
    print(job, len(tiles), result['payload_sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--jobs', choices=range(1, 5), type=int, default=1)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--download', action='store_true')
    mode.add_argument('--manifest', type=Path)
    opt = parser.parse_args()
    run(opt.job, opt.jobs, opt.download, opt.check, opt.manifest)
