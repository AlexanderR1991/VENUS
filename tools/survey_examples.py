"""Plot two registered teaching examples from decoded FMAP measurements."""
import argparse
from base64 import b64encode
import struct
import zlib

import numpy as np

from tools.edge_trial import bounds, load_strip
from tools.pyramid_survey import metric
from tools.survey_grid import ROOT, LOOKS, read
from tools.survey_measure import location

SOURCE = ROOT/'research/review/runs/legacy-3361b4008074b2fa.json'
OUT = ROOT/'site/media/radar/field-comparison.svg'


def raster(dn):
    # One sample per 2x2 cell for A27, one per cell for Lada. Same scale within a pair.
    if len(dn) == 384:
        dn = dn.reshape(192, 2, 192, 2).mean((1, 3))
    if dn.shape not in ((192, 192), (160, 160)) or not np.isfinite(dn).all():
        raise ValueError('Teaching plates require complete registration')
    sample = np.clip(np.rint((dn-60)*3.2), 0, 255).astype('u1')

    def chunk(name, body):
        return struct.pack('>I', len(body))+name+body+struct.pack('>I', zlib.crc32(name+body))
    header = struct.pack('>IIBBBBB', len(dn), len(dn), 8, 0, 0, 0, 0)
    lines = b''.join(b'\0'+row.tobytes() for row in sample)
    png = b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', header)+chunk(b'IDAT', zlib.compress(lines, 9))+chunk(b'IEND', b'')
    return b64encode(png).decode()


def plate():
    records = {r['id']: r for r in read(SOURCE)['records']}
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="866" viewBox="0 0 1000 866">',
           '<title>Zwei feste Gegenproben auf der Venus</title>',
           '<rect width="1000" height="866" fill="#101b28"/>',
           '<g fill="#f3f6fa" font-family="DejaVu Sans, sans-serif">',
           '<text x="34" y="46" font-size="26" font-weight="bold">Dieselbe Stelle aus zwei Richtungen</text>',
           '<text x="34" y="86" font-size="16">LINKSBLICK</text><text x="358" y="86" font-size="16">RECHTSBLICK</text>']
    a = records['A27']['views']['Right']['directions']['hits'][0]
    b = records['LADA-7']['views']['Left']['contours']['dark']['best']
    if (a['field'], a['joint'], a['opposite']['joint'], b['radius_px']) != ('B3', 9, 9, 32):
        raise ValueError('Teaching examples changed')
    for j, (name, hit, size) in enumerate([('A27', a, 384), ('LADA-7', b, 160)]):
        r = records[name]
        y = 100+j*365
        for i, look in enumerate(LOOKS):
            x = 34+324*i
            meta = dict(window=r['window'], sha256=r['sha256'][look], **bounds(r['window']))
            dn = metric(load_strip(location(name, look), meta), meta)
            top, left = (round(hit[k]+.5)-size//2 for k in ('y', 'x'))
            encoded = raster(dn[top:top+size, left:left+size])
            out.append(f'<image x="{x}" y="{y}" width="302" height="302" href="data:image/png;base64,{encoded}"/>')
            bar = 5/(size*.075)*302
            out.append(f'<path d="M{x} {y+20+302}h{bar:.3f}" stroke="white" stroke-width="3"/>')
            out.append(f'<text x="{x+bar+10:.1f}" y="{y+327}" font-size="15">5 km</text>')
    def line(y, text, size=17, color='#d7e2ee'):
        out.append(f'<text x="688" y="{y}" font-size="{size}" fill="{color}">{text}</text>')
    line(129, 'ARTEMIS · A27 / B3', 19, '#c7afff')
    line(177, '9 / 9   ·   9 / 9', 31, 'white')
    line(215, 'Dasselbe Richtungspaar hält')
    line(240, 'in allen neun Ausschnitten.')
    line(286, '168°   ·   5,925 km')
    line(312, '42°     ·   5,625 km')
    line(358, 'In sieben Nachbarfeldern')
    line(383, 'rechts höchstens 2 / 9.')
    line(495, 'LADA · FENSTER 7', 19, '#82dfce')
    line(543, '0,299   ·   0,268', 29, 'white')
    line(581, 'Beide Suchen wählen dieselbe')
    line(606, 'dunkle Mitte im Bild.')
    line(652, 'Suchradius   ·   2,4 km')
    line(698, 'Der Wert beschreibt Kontrast')
    line(723, 'und Gleichmäßigkeit. Die')
    line(748, 'Ursache ist offen.')
    out.append('<text x="34" y="836" font-size="15" fill="#a5b7cb">NASA / JPL · Magellan FMAP · Nord oben · gleiche Grauwertskala · unterschiedliche Bildbreiten</text>')
    return '\n'.join([*out, '</g></svg>'])+'\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    if parser.parse_args().write:
        OUT.write_text(plate(), encoding='utf-8')
    elif OUT.read_text(encoding='utf-8') != plate():
        raise SystemExit('Example plate differs')
