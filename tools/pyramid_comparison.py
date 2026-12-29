"""Plot the strongest fixed v1 pairs or show single-view evidence when no pair exists."""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from tools.edge_trial import bounds, read_json
from tools.pyramid_pairs import FOLDER
from tools.pyramid_survey import read_cached
from tools.pyramid_transects import BANDS, LOOKS, strongest


def plot(groups=BANDS, folder=FOLDER):
    if len(groups) != 2:
        raise ValueError('Select two strips')
    # One original corrected pixel per 5 x 5 display pixels. DN 0..255, fixed mapping.
    image = Image.new('RGB', (1140, 1150), '#0b1118')
    pen = ImageDraw.Draw(image)
    light, tint, mute = '#f2f5f6', '#ffbe82', '#afbfcb'

    def label(x, y, value, size=20, color=light, bold=False):
        font = ImageFont.truetype('DejaVuSans' + ('-Bold' if bold else '') + '.ttf', size)
        pen.text((x, y), value, font=font, fill=color, anchor='lt')

    label(38, 30, 'VENUS   /   MAGELLAN     +     FMAP', 17, tint, True)
    headline = 'Einzelbild und Gegenprobe' if 'north20' in groups else 'Die stärkste Übereinstimmung je Streifen'
    label(38, 68, headline, 37, light, True)
    for idx, group in enumerate(groups):
        top = 192 + 447*idx
        tiles = read_json(folder / (group+'.json'))
        rows = read_json(folder / (group+'-run.json'))['records']
        pair = strongest(rows)
        if pair:
            key, primary, p = pair
            looks = LOOKS
            titles = ('Linksblick', 'Rechtsblick', 'Paarwert')
        else:
            key, primary, p = max(((r['id'], look, h) for r in rows for look in LOOKS
                                   for h in r[look]['hits'] if h['kind'] == 'pyramid'),
                                  key=lambda item: item[2]['score'])
            looks = (primary, primary)
            title = 'Linksblick' if primary == 'Left' else 'Rechtsblick'
            titles = (title, title+' mit Schablone', 'Einzelwert')
        for x, title in zip((38, 458, 884), titles):
            label(x, top-36, title, 21, light, True)
        tile = next(t for t in tiles if t['id'] == key)
        meta = dict(window=tile['window'], **bounds(tile['window']))
        x0 = min(1536-80, max(0, round(p['x']-39.5)))
        y0 = min(768-80, max(0, round(p['y']-39.5)))
        for i, look in enumerate(looks):
            grid = read_cached(dict(meta, stem=key+'-'+look, sha256=tile[look]))
            clip = grid[y0:y0+80, x0:x0+80]
            if clip.shape != (80, 80):
                raise ValueError('Need a complete 6 km field')
            left = 38 + 420*i
            values = np.nan_to_num(clip).round().astype('uint8')
            rgb = np.repeat(values[:, :, None], 3, 2)
            rgb[~np.isfinite(clip)] = [32, 74, 113]
            pixels = rgb.repeat(5, 0).repeat(5, 1)
            image.paste(Image.fromarray(pixels), (left, top))
            if not pair and i == 0:
                continue
            mid = complex(left+(p['x']-x0+.5)*5, top+(p['y']-y0+.5)*5)
            t = math.radians(p['deg'])
            arm = 2.5*p['side_px']*complex(math.cos(t), math.sin(t))
            for k in range(4):
                unit = arm*1j**k
                corner = mid + unit*(1+1j)
                pts = [corner-.31*unit, corner, corner-.31j*unit]
                xy = [(round(z.real), round(z.imag)) for z in pts]
                pen.line(xy, fill='#1a1713', width=5)
                pen.line(xy, fill=tint, width=3)
            if pair:
                value = p['primary' if look == primary else 'opposite']['score']
                label(left+278, top-36, f'{value:.5f}'.replace('.', ','), 22, mute)
        label(884, top+9, key, 25, light, True)
        label(882, top+69, f"{p['score']:.5f}".replace('.', ','), 39, tint, True)
        label(884, top+129, 'Schwelle  0,65', 21, mute)
        if not pair:
            label(884, top+161, 'Gegenblick fehlt', 18, tint)
        label(884, top+198, 'Seitenlänge', 18, mute)
        label(884, top+228, f"{p['side_km']:.3f} km".replace('.', ','), 24, light, True)
        lat, lon = p['lat'], p['lon_e']
        label(884, top+308, f"{abs(lat):.5f}° ".replace('.', ',') + ('N' if lat >= 0 else 'S'), 20, mute)
        label(884, top+342, f"{lon:.5f}° O".replace('.', ','), 20, mute)
    pen.line((38, 1067, 1102, 1067), fill='#425464', width=1)
    label(38, 1092, '6 × 6 km je Bild   /   75 m je Zelle   /   Prüfecken in Orange, Lücken in Blau', 18, mute)
    label(860, 1092, 'NASA/JPL · USGS', 18, mute)
    return image


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--pair', choices=['initial', 'followup'], default='initial')
    args = parser.parse_args()
    pairs = dict(initial=BANDS, followup=('north20', 'south45'))
    with args.out.open('xb') as target:
        plot(pairs[args.pair]).save(target, 'PNG', optimize=True)
