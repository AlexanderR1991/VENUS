"""Run the browser's network detector on verified metric FMAP grids, after visual review."""
import argparse
import json
import subprocess

import numpy as np
from scipy.ndimage import maximum_filter

from tools.survey_grid import ROOT, LOOKS, digest, read
from tools import radar_lines

MODULE = ROOT / 'site/radar-network.mjs'
DRIVER = """
import {readFileSync} from "node:fs";
import {network} from "./site/radar-network.mjs";
const bytes=readFileSync(0);
const samples=new Float32Array(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength));
const {bright,dark,total,threshold}=network(samples,Number(process.argv[1]),Number(process.argv[2]));
console.log(JSON.stringify({bright,dark,total,threshold}));
"""


def trace(grid):
    h, w = grid.shape
    proc = subprocess.run(['node', '--input-type=module', '-e', DRIVER, str(w), str(h)],
                          cwd=ROOT, input=np.asarray(grid, dtype='=f4').tobytes(),
                          stdout=subprocess.PIPE, check=True, timeout=90)
    return json.loads(proc.stdout)


def compare(nodes, other, grid, reference):
    """Fixed position plus two horizontal controls. Use the same valid centres in all three."""
    if other is None or not nodes:
        return None
    h, w = grid.shape
    if reference.shape != grid.shape:
        raise ValueError('Different look geometry')
    y, x = np.divmod(nodes, w)
    # Node tolerance of two pixels, plus six pixels of filter support on every side.
    invalid = maximum_filter(~np.isfinite(reference), size=17, mode='constant', cval=1)
    dx = np.array([0, -16, 16])[:, None]
    inside = (x >= 24) & (x < w-24) & (y >= 8) & (y < h-8)
    x, y = x[inside], y[inside]
    covered = ~invalid[y, x+dx].any(axis=0)
    if not covered.any():
        return None
    mask = np.zeros(grid.shape, dtype=bool)
    mask.flat[other['bright']['nodes']+other['dark']['nodes']] = True
    near = maximum_filter(mask, size=5, mode='constant')
    counts = near[y[covered], x[covered]+dx].sum(axis=1).tolist()
    return dict(eligible=int(covered.sum()), fixed=counts[0], minus16=counts[1], plus16=counts[2])


def measure(name, grids, hashes):
    results = {side: trace(grid) for side, grid in grids.items()}
    for side, result in results.items():
        opposite = LOOKS[1-LOOKS.index(side)]
        grid = grids[side]
        stats = {}
        for key in ('bright', 'dark'):
            g = result[key]
            stats[key] = dict(pixels=len(g['pixels']), components=g['components'],
                              junctions=len(g['nodes']), cells=len(g['cells']), pairs=g['pairs'],
                              reverse=compare(g['nodes'], results.get(opposite), grid, grids.get(opposite)))
        yield dict(id=name, look=side, source=hashes[side], shape=list(grid.shape),
                   eligible=result['total'], threshold=result['threshold'], **stats)


def controls():
    from tools.edge_trial import load_strip
    from tools.giza_pilot import metric_grid
    registered = {r['id']: r for r in read(ROOT/'atlas/registered.json')}
    grids, hashes = radar_lines.load()
    # The four TEST scenes were seen in the first network trial. Keep the seven
    # historical line TRAIN scenes separate to evaluate the revised detector.
    for name in radar_lines.TEST + radar_lines.TRAIN:
        images, sources = {'Left': grids[name]}, {'Left': hashes[name]}
        entry = registered.get(name, {})
        right = entry.get('comparison')
        if right:
            if right['look'] != 'Right' or any(right[k] != entry['tile'][k] for k in
                                               ('window', 'west', 'east', 'north', 'south')):
                raise ValueError('Different reverse geometry: ' + name)
            raw = load_strip(ROOT/'atlas/tiles'/(right['stem']+'.png'), right)
            images['Right'] = metric_grid(raw, right)
            sources['Right'] = right['sha256']
        yield from measure(name, images, sources)


def reviewed(job, download):
    from tools import survey, survey_review as review, visual_review as visual
    from tools.visual_sheets import grid
    survey.windows(job)
    rows = survey.batches(survey.products()[0])[job]
    method = review.method()
    batch = read(review.path_for(job, method))
    review.validate(batch, job, rows, method)
    spec = visual.method()
    visual.validate(read(visual.path(job, spec)), rows, batch, spec)
    if job != 'legacy':
        review.restore(rows, download)
    for row in batch['records']:
        grids = {s: grid(row, s) for s in LOOKS if row['views'][s] is not None}
        for side, a in grids.items():
            if list(a.shape) != row['shape'] or np.isfinite(a).sum() != row['views'][side]['valid']:
                raise ValueError('Different extent or coverage')
        yield from measure(row['id'], grids, row['sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--controls', action='store_true', help='Four pilot and seven comparison windows plus two reverse looks')
    source.add_argument('--id', help='Sealed survey job')
    parser.add_argument('--download', action='store_true', help='Restore missing inputs for a sealed job')
    args = parser.parse_args()
    views = controls() if args.controls else reviewed(args.id, args.download)
    print(json.dumps(dict(method=digest(MODULE.read_bytes()), addedAreaKm2=0, views=list(views)),
                     indent=2, allow_nan=False))
