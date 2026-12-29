"""Two registered radar grids at two scales and the fixed +/-2-pixel control."""
import argparse

from tools.edge_trial import load_strip
from tools.pyramid_north_stereo import check
from tools.pyramid_layers import LIMIT
from tools.pyramid_survey import CACHE
from tools.pyramids import square_pixels
from tools.survey_examples import raster
from tools.survey_grid import ROOT, SURVEY, digest, read
from tools.survey_stereo import stereolook

TARGET = ROOT/'site/media/radar/V078-211.svg'


def plate():
    key = 'V078-211'
    info = read(SURVEY/'B078-208-stereo.json')
    index, = (i for i, r in enumerate(info['records']) if r['id'] == key)
    record = info['records'][index]
    pose, left = record['pose'], record['left']
    data = read(SURVEY/'runs/B078-208-8ebeed49bc341d49.json')
    tile, = (r['tile'] for r in data['records'] if r['tile']['id'] == key)
    raw = load_strip(CACHE/(key+'-Left.png'), dict(window=tile['window'], sha256=tile['Left']))
    grid = square_pixels(raw, 1536)
    if check(grid, pose, 0) != left or left['tested'] != 25 or left['central'] != pose['score']:
        raise ValueError('Different test location')
    x, y = (round(pose[k]+.5) for k in ('x', 'y'))
    strip = stereolook(info['job'], info['window'], False)
    w = tile['window'][2]
    region = strip[:, index*w:(index+1)*w]
    other = square_pixels(region, 1536)
    if digest(region.tobytes()) != record['sha256'] or check(other, pose, 0) != record['stereo']:
        raise ValueError('Different stereo comparison')
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1344" viewBox="0 0 1000 1344">',
           '<title>V078-211 · Zwei Radarbilder, zwei Maßstäbe und 25 Positionen</title>',
           '<rect width="1000" height="1344" fill="#101b28"/>',
           '<g fill="#f3f6fa" font-family="DejaVu Sans, sans-serif">']

    def label(x, y, text, size=17, fill='#d7e2ee', anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{fill}" font-size="{size}">{text}</text>')

    label(38, 51, key+'   /   Magellan', 30, '#fff')
    label(962, 49, f'{pose["lat"]:.4f}° N   {pose["lon_e"]:.4f}° E', 19, '#82dfce', 'end')
    label(38, 96, '01    Linksblick  ·  14,4 km', 19)
    label(518, 96, '02    Stereomosaik  ·  14,4 km', 19)
    for x0, view, test in [(38, grid, left), (518, other, record['stereo'])]:
        payload = raster(view[y-96:y+96, x-96:x+96])
        svg.append(f'<defs><image id="dn{x0}" width="192" height="192" href="data:image/png;base64,{payload}"/></defs>')
        for top, width in [(115, 192), (586, 80)]:
            edge = (192-width)//2
            svg.append(f'<svg x="{x0}" y="{top}" width="444" height="444" viewBox="{edge} {edge} {width} {width}" overflow="hidden"><use href="#dn{x0}"/></svg>')
            bar = 444/(width*.075)
            svg.append(f'<path d="M{x0+14} {top+424}h{bar:.3f}" stroke="white" stroke-width="4"/>')
            label(x0+bar+22, top+429, '1 km', 16, 'white')
        d = pose['side_px']*444/80
        svg.append(f'<rect x="{x0+222-d/2}" y="{808-d/2}" width="{d}" height="{d}" '
                   f'transform="rotate({pose["deg"]} {x0+222} 808)" fill="none" stroke="#ffb05c" stroke-width="2.1"/>')
        for i, score in enumerate(test['scores']):
            top, start = 1070+i//5*37, x0+i%5*89
            color = '#ffb05c' if i == 12 else '#344859'
            svg.append(f'<rect x="{start}" y="{top}" width="86" height="32" rx="3" '
                       f'fill="#43bfae" fill-opacity="{.08+.62*score}" stroke="{color}" stroke-width="2"/>')
            label(start+43, top+22, f'{score:.2f}'.replace('.', ','), 18, '#fff', 'middle')
        label(x0, 1057, f'{test["passed"]} von {test["tested"]} Lagen erreichen {LIMIT:.2f}'.replace('.', ','), 18)
    label(38, 579, 'Ausschnitt  ·  6 km', 16)
    label(518, 579, 'Orange   /   Prüfschablone  ·  1,50 km  ·  47,56°', 16, '#ffb05c')
    label(38, 1276, 'Orange Mitte  ·  feste Lage     /     Abstand je Zelle 75 m     /     Formwerte gerundet', 18, '#ffb05c')
    label(38, 1314, 'NASA / JPL · Magellan FMAP · Nord oben · gleiche Grauwertskala in beiden Ansichten', 16, '#abbfcf')
    return '\n'.join([*svg, '</g></svg>'])+'\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    if parser.parse_args().write:
        TARGET.write_text(plate(), encoding='utf-8')
    elif TARGET.read_text(encoding='utf-8') != plate():
        raise SystemExit('Radar plate differs')
