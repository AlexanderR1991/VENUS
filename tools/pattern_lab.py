"""Pack a self-contained German inspector from verified elevation and backscatter arrays."""
import argparse
import base64
import json
import math
from pathlib import Path

import numpy as np

from tools.crossings import windows
from tools.earth_blind import DX, DY, landmarks, load_giza
from tools.earth_sites import SITES, read_tile, window
from tools.edge_trial import bounds, load_strip, read_json
from tools.module_rows import assess, inject, prepare
from tools.pyramid_atlas import ROOT
from tools.pyramid_north_stereo import CROPS
from tools.pyramid_survey import read_cached
from tools.pyramid_t13 import stereo, stereo_window
from tools.pyramids import square_pixels


def pack(values):
    grid = np.rint(np.nan_to_num(values, nan=0))
    if grid.min() < 0 or grid.max() > 255 or grid.ndim != 2:
        raise ValueError('Byte grid expected')
    return base64.b64encode(grid.astype(np.uint8).tobytes()).decode('ascii')


def radar():
    catalog = {row['id']: row for name in ('tellus', 'artemis', 'tellus-north')
               for row in read_json(ROOT/f'research/paired/{name}.json')}
    pairs = read_json(ROOT/'research/refine/paired.json')['records']
    north = read_json(ROOT/'research/structure/north-results.json')['records']
    extra = read_json(ROOT/'research/structure/stereo.json')
    result = {}
    for entry in north + pairs:
        key = entry['id']
        record = entry['refined'] if 'refined' in entry else entry['original']
        for view, hits in record['reports'].items():
            for h in hits:
                tile = catalog[key]
                meta = dict(window=tile['window'], **bounds(tile['window']))
                x0, y0 = int(h['x'])-47, int(h['y'])-47
                layers = []

                def add(label, grid, score, dy=0):
                    crop = grid[y0-dy:y0-dy+96, x0:x0+96]
                    if crop.shape != (96, 96):
                        raise ValueError('Unexpected crop in '+key)
                    layers.append(dict(label=label, score=score, z=pack(crop)))

                for k, label in [('Left', 'Linksblick'), ('Right', 'Rechtsblick')]:
                    z = read_cached(dict(meta, stem=key+'-'+k, sha256=tile[k]))
                    add(label, z, h['primary' if k == view else 'opposite'])
                if key in CROPS:
                    win, digest = CROPS[key]
                    if h != extra[key]['hit']:
                        raise ValueError('Stereo pose changed')
                    add('Stereo', stereo_window(win, digest, key+'-stereo.raw'),
                        extra[key]['central'], win[1]+9764-tile['window'][1])
                elif key == 'T13':
                    add('Stereo', stereo(), None, 57)
                result[key] = dict(layers=layers, x=h['x']-x0+.5, y=h['y']-y0+.5,
                                   angle=h['deg'], side=h['side_px'], lat=h['lat'], lon=h['lon_e'],
                                   refined=h['via']=='refine')
    return result


def modules():
    runs = {r['id']: r for r in read_json(ROOT/'research/structure/modules.json')['windows']}
    result = {}
    for name, path, tile, _ in windows():
        rejected = runs[name]['rejected']
        if not rejected:
            continue
        raw = load_strip(path, tile)
        width = round(raw.shape[1]*math.cos(math.radians((tile['north']+tile['south'])/2)))
        z = square_pixels(raw, width)
        for i, r in enumerate(rejected):
            x0 = round(r['x']+1.5*r['dx'])-128
            y0 = round(r['y']+1.5*r['dy'])-128
            x0, y0 = max(0, min(x0, z.shape[1]-256)), max(0, min(y0, z.shape[0]-256))
            cut = z[y0:y0+256, x0:x0+256]
            if cut.shape != (256, 256):
                raise ValueError('Truncated row')
            result[name+(f' · {i+1}' if len(rejected) > 1 else '')] = dict(
                r, x=r['x']-x0, y=r['y']-y0, z=pack(cut), artificial=False)
        if name == 'BETA-N':
            for shifted in (False, True):
                start, step = (55, 128), (48, 0)
                data = inject(z[64:320, 64:320], start, step, shifted=shifted)
                r = assess(prepare(data), *start, *step)
                result['Versetzt' if shifted else 'Testreihe'] = dict(
                    r, z=pack(data), artificial=True, shifted=shifted)
    return result


def earth(cache):
    records = read_json(ROOT/'research/earth-blind/rings.json')
    cfg = SITES['dahshur']
    dem, digest = read_tile(cfg['tile'], cache)
    giza, source = load_giza()
    if digest != records['hgt_sha256'] or source != records['giza_sha256']:
        raise ValueError('Changed elevations')
    result = {}
    for key, name in [('dahshur', 'Dahschur'), ('saqqara', 'Sakkara'), ('giza', 'Gizeh')]:
        run = records[key]
        if key == 'giza':
            z = giza
            marks = [(name, x/DX, y/DY) for name, x, y in landmarks()]
        else:
            area = cfg if key == 'dahshur' else dict(cfg, center=(29.87, 31.22),
                                                   markers={'Djoser': (29.87122, 31.21657)})
            z, lat, lon = window(dem, area, 0)
            marks = [(k, (b-lon)*3600, (lat-a)*3600) for k, (a, b) in area['markers'].items()]
        marks = [({'bent': 'Knickpyramide', 'red': 'Rote Pyramide'}.get(k, k), x, y)
                 for k, x, y in marks]
        result[name] = dict(**run, marks=marks, lo=int(z.min()), hi=int(z.max()),
                            z=pack(z.astype(float)-z.min()))
    return result


def build(cache):
    data = dict(radar=radar(), earth=earth(cache), modules=modules())
    template = Path(__file__).with_suffix('.html').read_text(encoding='utf-8')
    return template.replace('__DATA__', json.dumps(data, ensure_ascii=False, allow_nan=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=Path.home()/'.cache'/'venus-skadi')
    parser.add_argument('--out', type=Path, required=True)
    opt = parser.parse_args()
    html = build(opt.cache)
    with opt.out.open('x', encoding='utf-8') as out:
        out.write(html)
