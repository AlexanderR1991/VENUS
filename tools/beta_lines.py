"""Run a frozen detector and a separate controlled fit. No network access."""
import argparse
import hashlib
import json

import numpy as np

from tools import radar_lines as radar
from tools.edge_trial import bounds, load_strip, read_json
from tools.giza_pilot import ROOT, metric_grid

BETA = ROOT / 'research/beta'
REPORT = BETA / 'validation.json'
OVERLAYS = ROOT / 'site/media/radar/beta-lines.json'
IDS = {'north': 'BETA-N', 'east': 'BETA-E', 'far': 'BETA-SE'}
# Numeric suffixes for radar.examples only. They are not PIA identifiers.
OFFSETS = {'BETA-N': 90001, 'BETA-E': 90002, 'BETA-SE': 90003}
FROZEN = '604bc15dc5bdd64767dd875b6a6288d8b474fbb3e6c0c2f5d913bbbf944152e2'


def load():
    if hashlib.sha256(radar.MODEL.read_bytes()).hexdigest() != FROZEN:
        raise ValueError('Baseline model changed')
    model = read_json(radar.MODEL)
    tiles = read_json(BETA / 'windows.json')
    if sorted(r['id'] for r in tiles) != sorted(IDS):
        raise ValueError('Wrong Beta windows')
    grids, hashes = {}, {}
    for tile in tiles:
        name = tile['id']
        key = IDS[name]
        if tile['look'] != 'Left' or any(abs(tile[k]-v) > 1e-8
                                         for k, v in bounds(tile['window']).items()):
            raise ValueError('Wrong georeference for ' + key)
        grid = metric_grid(load_strip(BETA / (name + '.png'), tile), tile)
        if not np.isfinite(grid).all():
            raise ValueError('Gaps in ' + key)
        grids[key] = grid
        hashes[key] = tile['sha256']
    return model, grids, hashes


def scan(grids, model):
    return {k: [radar.output(line, grid.shape) for line in radar.detect(grid, model)]
            for k, grid in grids.items()}


def fit_variant(model):
    """Use the exact original training signals, including coordinates and noise."""
    if model['train'] != list(radar.TRAIN):
        raise ValueError('Training split changed')
    atlas = read_json(ROOT/'atlas/registered.json')
    tiles = {r['id']: r['tile'] for r in atlas}
    samples = []
    for key in radar.TRAIN:
        tile = tiles[key]
        if tile['sha256'] != model['sources'][key]:
            raise ValueError('Changed training data: ' + key)
        pixels = load_strip(ROOT/'atlas/tiles'/(tile['stem']+'.png'), tile)
        samples.append(radar.examples(metric_grid(pixels, tile), key))
    x, y, kind = (np.concatenate([part[j] for part in samples]) for j in range(3))
    # Repetition changes both the normalization and the fit.
    weights = np.where(kind == 'interrupted', 4, 1)
    variant = radar.fit(np.repeat(x, weights, axis=0), np.repeat(y, weights))
    variant.update(train=list(radar.TRAIN), rows=len(y), weighted_rows=int(weights.sum()),
                   interrupted_weight=4, interrupted_rows=int((kind == 'interrupted').sum()))
    return variant


def compare(samples, baseline, variant):
    """Paired evaluation with identical positive and negative challenges."""
    x = np.concatenate([s[0] for s in samples])
    y = np.concatenate([s[1] for s in samples]).astype(bool)
    old, new = (radar.score(x, m) >= m['threshold'] for m in (baseline, variant))
    return dict(baseline=radar.evaluate(samples, baseline),
                variant=radar.evaluate(samples, variant),
                corrected=int(((old != y) & (new == y)).sum()),
                regressed=int(((old == y) & (new != y)).sum()))


def run():
    baseline, grids, hashes = load()
    lines = scan(grids, baseline)
    variant = fit_variant(baseline)
    signals = {k: radar.examples(grid, 'SIM' + str(OFFSETS[k]))
               for k, grid in grids.items()}
    results = dict(baseline_sha256=FROZEN, sources=hashes, variant=variant,
                   seeds={k: radar.SEED + 1 + v for k, v in OFFSETS.items()},
                   total=compare(list(signals.values()), baseline, variant),
                   windows={k: compare([s], baseline, variant) for k, s in signals.items()})
    return lines, results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    lines, results = run()
    for path, obj in ((OVERLAYS, lines), (REPORT, results)):
        if args.write:
            path.write_text(json.dumps(obj, indent=2, allow_nan=False)+'\n', encoding='utf8')
        elif obj != read_json(path):
            raise SystemExit('Mismatch: ' + str(path))
    print({k: len(v) for k, v in lines.items()})
    print(json.dumps(results['total']))


if __name__ == '__main__':
    main()
