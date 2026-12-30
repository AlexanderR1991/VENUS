"""Exploratory block contrast across four adjacent left looks. No phase fitting."""
import argparse
from pathlib import Path
from statistics import median

import numpy as np

from tools import survey_grid as g, survey_review as review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B052-016'
TARGET = Path(__file__).with_suffix('.json')
WINDOWS = [f'V052-{n:03}' for n in range(20,24)]
MARKS = {'V052-021':(966,701), 'V052-022':(1047,686), 'V052-023':(491,718)}
WIDTH, HALF = 1536, 161
ORIGIN = WIDTH + MARKS['V052-021'][0]
ROWS = [663,729]


def sample(z, x, ys):
    """The difference is defined only for two complete 49 × 25 supports."""
    counts, values = [], []
    for y in ys:
        a = z[max(y-12,0):y+13,max(x-24,0):x+25]
        n = int(np.isfinite(a).sum())
        counts.append(n)
        values.append(float(a.std(dtype=np.float64)) if n == 49*25 else None)
    delta = None if None in values else round(values[1]-values[0],5)
    return dict(valid=counts,sdDN=[round(v,5) if v is not None else None for v in values],
                deltaDN=delta)


def sweep(z):
    """Keep half steps once, including controls shared by adjacent comparisons."""
    samples = {}
    for u in range(ORIGIN % HALF,z.shape[1],HALF):
        i,x = divmod(u,WIDTH)
        samples[u] = dict(window=WINDOWS[i],x=x,stripX=u,control=(u-ORIGIN)%(2*HALF)!=0,
                          crossesWindow=x<24 or x+24>=WIDTH,**sample(z,u,ROWS))
    for u,r in samples.items():
        if not r['control']:
            neighbours = [samples.get(u+d,{}).get('deltaDN') for d in (-HALF,HALF)]
            r['exceedsBoth'] = (None if None in [r['deltaDN'],*neighbours]
                                else r['deltaDN'] > max(neighbours))
    return list(samples.values())


def summary(rows):
    out = {}
    for control,key in [(False,'blocks'),(True,'controls')]:
        cases = [r for r in rows if r['control']==control]
        valid = [r['deltaDN'] for r in cases if r['deltaDN'] is not None]
        out[key] = dict(total=len(cases),valid=len(valid),medianDeltaDN=round(median(valid),5) if valid else None)
    paired = [r['exceedsBoth'] for r in rows if r.get('exceedsBoth') is not None]
    return dict(**out,comparable=len(paired),exceedsBoth=sum(paired))


def evaluate():
    data = g.read(review.path_for(JOB,review.method()))
    second = g.read(g.SURVEY/f'{JOB}-second.json')
    if (data['job']!=JOB or g.identity(data['records'])!=data['payload_sha256'] or
            second['surveyDigest']!=data['payload_sha256'] or g.identity(second['records'])!=second['digest']):
        raise ValueError('Changed inputs')
    records = {r['id']:r for r in data['records']}
    views = {r['id']:r['views']['Left'] for r in second['records']}
    start,top,w,h = records[WINDOWS[0]]['window']
    strips, marks = [], []
    for i,key in enumerate(WINDOWS):
        row, v = records[key], views[key]
        if (row['window'] != [start+i*w,top,w,h] or row['shape'] != [768,WIDTH]
                or v['sha256'] != row['sha256']['Left'] or row['views']['Right'] is not None):
            raise ValueError('Changed geometry or look')
        z = visual_sheets.grid(row,'Left')
        if np.isfinite(z).sum() != row['views']['Left']['valid']:
            raise ValueError('Changed mask')
        strips.append(z)
        if key in MARKS:
            x,y = MARKS[key]
            note = v['observation']
            if (note['status']!='alarm' or (round(note['x']*(WIDTH-1)/1000),round(note['y']*(h-1)/1000))!=(x,y)):
                raise ValueError('Changed second mark')
            ys = [y-38,y+28]
            marks.append(dict(window=key,point=[x,y],rows=ys,**sample(z,x,ys)))
    rows = sweep(np.hstack(strips))
    return dict(job=JOB,source=data['payload_sha256'],second=second['digest'],look='Left',opposite=None,
                addedAreaKm2=0,windows=WINDOWS,widthPx=WIDTH,originStripX=ORIGIN,stepPx=2*HALF,
                controlPx=HALF,rows=ROWS,sizeXY=[49,25],ddof=0,marks=marks,samples=rows,
                summary=summary(rows),byWindow={k:summary([r for r in rows if r['window']==k]) for k in WINDOWS},
                method='Standardabweichung im korrigierten 75-m-Raster, unteres Feld minus oberes in DN. '
                       'Spalten ab null über alle vier Fenster. Jede zweite Probe liegt zwischen zwei '
                       'Blockmitten. Vergleich mit beiden Nachbarn bei vollständiger Abdeckung. '
                       'Die drei Einzelmarken der zweiten Lesung sind separat ausgewertet.',
                limits='Explorativ. Lage und Abstand nach Bildsichtung in V052-021 gewählt. '
                       'Die Kontrollen werden teils mehrfach verwendet. Kein Gegenblick. '
                       'Ein Wechsel der Körnung allein klärt die Ursache nicht.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    result = evaluate()
    if parser.parse_args().write and not TARGET.exists():
        publish_local(result,TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Changed block test')
    print(JOB,result['summary'])
