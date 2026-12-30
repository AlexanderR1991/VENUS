"""Exploratory test for a thin trace. Estimate only on the middle 192 columns."""
import argparse
import base64
import io
import numpy as np
from tools import survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B079-024'
STEP = 96
SHIFTS = [-72,-54,-36,-18,0,18,36,54,72]
TRACE = '7d9c12c4'
GAP = '27d1969f'
IMAGE = f'media/radar/{JOB}-track.svg'


def profile(z, x, y, rise, dx):
    """Mean of the three middle rows, minus two five-row flanks, per column."""
    yy = y+np.rint(dx*rise/STEP).astype(int)
    xx = x+dx
    if (xx.min()<0 or xx.max()>=z.shape[1] or yy.min()<10 or yy.max()+10>=z.shape[0]):
        raise ValueError('Profile crosses image edge')
    def avg(offsets):
        return z[yy[None,:]+np.array(offsets)[:,None],xx[None,:]].astype('float64').mean(axis=0)
    return avg([-1,0,1]) - (avg(range(-10,-5))+avg(range(6,11)))/2


def fit(z, x, y):
    dx = np.arange(-STEP,STEP)
    trials = []
    for rise in range(-36,1):
        for offset in range(-8,9):
            c = profile(z,x,y+offset,rise,dx)
            if np.isfinite(c).all():
                trials.append((float(np.median(c)),offset,rise))
    if not trials:
        raise ValueError('Missing centre')
    value, offset, rise = max(trials,key=lambda item:item[0])
    blocks = []
    for block in [-5,-4,-3,-2,1,2,3,4]:
        dx = np.arange(STEP*block,STEP*(block+1))
        values = []
        for delta in SHIFTS:
            c = profile(z,x,y+offset+delta,rise,dx)
            values.append(round(float(np.median(c)),5) if np.isfinite(c).all() else None)
        comparable = None not in values
        wins = values[4] > max(values[:4]+values[5:]) if comparable else None
        blocks.append(dict(dx=[int(dx[0]),int(dx[-1])+1], medianDn=values, exceedsAll=wins))
    return dict(column=x, row=y, offset=offset, risePer96=rise, shiftRows=SHIFTS,
                fitColumns=[-96,96], trials=len(trials), medianDn=round(value,5), blocks=blocks)


def overview(z):
    panel = visual_sheets.overview(z,1)
    if panel.size != (1024,384):
        raise ValueError('Unexpected crop')
    buf = io.BytesIO()
    panel.save(buf, format='JPEG', quality=89, optimize=True)
    data = base64.b64encode(buf.getvalue()).decode()
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="384" viewBox="0 0 1024 384">'
            '<title>Magellan · 76,8 × 28,8 km</title>'
            '<image width="1024" height="384" href="data:image/jpeg;base64,'+data+'"/></svg>\n')

def run():
    import runpy
    numeric = g.read(review.path_for(JOB,review.method()))
    sight = g.read(vr.path(JOB,vr.method()))
    rows = survey.batches(survey.products()[0])[JOB]
    review.validate(numeric,JOB,rows,review.method())
    vr.validate(sight,rows,numeric,vr.method())

    def marked(code):
        i, = (i for i,rec in enumerate(numeric['records']) if rec['sha256']['Left'].startswith(code))
        note = sight['records'][i]['views']['Left']['observation']
        if note['status'] != 'alarm':
            raise ValueError('Missing fixed point')
        x,y,lat,lon = vr.coordinates(rows[i],note)
        return numeric['records'][i], x,y

    trace,x,y = marked(TRACE)
    z = visual_sheets.grid(trace,'Left')
    model = fit(z,x,y)
    crop = z[y-192:y+192,x-512:x+512]
    streak = runpy.run_path(str(g.SURVEY/'B079-016-strip.py'))['strip_control']
    after = streak(trace,676)
    gap,gx,gy = marked(GAP)
    image = visual_sheets.grid(gap,'Left')
    valid = np.isfinite(image)
    if int(valid.sum()) != gap['views']['Left']['valid']:
        raise ValueError('Different support')
    best = gap['views']['Left']['shapes']['refineBest']
    bx,by = round(best['x']),round(best['y'])
    my,mx = np.nonzero(~valid)
    if len(mx)==0:
        raise ValueError('Gap no longer present')
    minimum = np.hypot(mx-best['x'],my-best['y']).min()
    entirely = np.flatnonzero(~valid.any(axis=0))
    stripes = np.split(entirely, np.where(np.diff(entirely)!=1)[0]+1)
    runs = [[int(v[0]),int(v[-1])+1] for v in stripes if len(v)]
    coverage = dict(id=gap['id'], mark=[gx,gy], valid=int(valid.sum()),missing=int((~valid).sum()),
                    emptyColumns=runs, nearestMissingPx=round(float(minimum),5), best=best,
                    local65=int(valid[by-32:by+33,bx-32:bx+33].sum()))
    result = dict(job=JOB,exploratory=True,addedAreaKm2=0,review=numeric['payload_sha256'],
                  visual=sight['digest'],trace=trace['id'],origin=[x-512,y-192], image=IMAGE,
                  model=model, coverage=coverage, laterPick=dict(x=676, rawColumns=after))
    return result, overview(crop)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    write = parser.parse_args().write
    results, svg = run()
    output = g.SURVEY/(JOB+'-track.json')
    image = g.ROOT/'site'/IMAGE
    if write:
        publish_local(results,output)
        with image.open('x',encoding='utf-8') as stream:
            stream.write(svg)
    elif results != g.read(output) or svg != image.read_text(encoding='utf-8'):
        raise SystemExit('Changed line control or preview')
    print(JOB,g.identity(results))
