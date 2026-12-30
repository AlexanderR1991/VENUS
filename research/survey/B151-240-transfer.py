"""Exploratory sensitivity check around the doubly supported A4 directions."""
import argparse
import base64
import io
from pathlib import Path
import cv2 as cv
from PIL import Image
from tools import second_scan as scan, survey_directions as directions
from tools import survey_grid as g, survey_review as review, visual_sheets
from tools.survey_worker import publish_local


JOB = 'B151-240'
TARGET = Path(__file__).with_suffix('.json')
OUTPUT = g.ROOT/'site'/'media'/'radar'/(JOB+'-A4.svg')


def evaluate(write=False):
    cv.setNumThreads(1)
    source = g.read(review.path_for(JOB,review.method()))
    record, = (r for r in source['records'] if r['id']=='V151-240')
    hit, = (t for t in record['views']['Left']['directions']['hits'] if t['field']=='A4')
    grids = scan.grids(record)
    if g.identity(source['records']) != source['payload_sha256']:
        raise ValueError('Different source')
    # Hold the axis pair fixed. No fitting on the neighbouring fields.
    controls = []
    for r in source['records']:
        if r['id'] == record['id']:
            continue
        other = scan.grids(r)
        for y in (0,384):
            for x in range(0,1536,384):
                test = dict(window=r['id'], x=x, y=y)
                for side in ('Left','Right'):
                    crop = scan.part(other[side], x, y)
                    test[side] = None if crop is None else directions.fixed(crop,hit)
                controls.append(test)
    series = []
    for dx in range(0,193,24):
        for dy in range(0,193,24):
            row = dict(leftPx=dx,downPx=dy)
            for side in ('Left','Right'):
                crop = scan.part(grids[side],1152-dx,dy)
                if crop is None:
                    raise ValueError('Missing field')
                row[side] = directions.fixed(crop,hit)
            row['both'] = all(row[k]['joint']==9 and row[k]['alternate'] and row[k]['full']
                              for k in ('Left','Right'))
            series.append(row)
    if not series[0]['both'] or series[0]['Right'] != hit['opposite']:
        raise ValueError('Different starting result')
    pair = Image.new('L',(768,384))
    for i,side in enumerate(('Left','Right')):
        pair.paste(visual_sheets.overview(scan.part(grids[side],1152,0),1),(384*i,0))
    stream = io.BytesIO()
    pair.save(stream,format='JPEG',quality=90,optimize=True)
    data = base64.b64encode(stream.getvalue()).decode('ascii')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="768" height="384" viewBox="0 0 768 384">'
           '<title>V151-240 A4 · Left / Right · 28.8 km</title>'
           f'<image width="768" height="384" href="data:image/jpeg;base64,{data}"/></svg>\n').encode()
    if write and not OUTPUT.exists():
        OUTPUT.write_bytes(svg)
    if OUTPUT.read_bytes() != svg:
        raise ValueError('Changed A4 comparison')
    return dict(job=JOB,window=record['id'],field=hit,source=source['payload_sha256'],
                image=OUTPUT.relative_to(g.ROOT/'site').as_posix(),sha256=g.digest(svg),
                addedAreaKm2=0,controls=controls,passed=sum(r['both'] for r in series),records=series,
                limits='Post hoc. One selected field. Move the 384-pixel crop in both views '
                       'together, do not refit axes. Overlapping positions are dependent.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    opt = parser.parse_args()
    result = evaluate(opt.write)
    if opt.write and not TARGET.exists():
        publish_local(result,TARGET)
    if result != g.read(TARGET):
        raise ValueError('Changed field check')
    print(JOB,g.identity(result))
