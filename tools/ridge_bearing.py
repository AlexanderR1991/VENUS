"""Compare a single-family stripe explanation with bearings in the real field."""
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from tools.edge_trial import load_strip
from tools.survey_directions import fixed, _resize, N
from tools.survey_measure import location

ROOT = Path(__file__).resolve().parents[1]


def bearing(field, sigma):
    """Dominant tangent, degrees clockwise from north, and global anisotropy."""
    if not np.isfinite(field).all():
        raise ValueError('Missing field values')
    dy, dx = np.gradient(gaussian_filter(field.astype(float), sigma))
    # Gradient (dx, -dy) in map coordinates, tangent (dy, dx).
    power = (dx*dx + dy*dy).sum()
    if not power:
        return None, 0
    z = ((dx + 1j*dy)**2).sum()/power
    return round(float(np.degrees(np.angle(z))/2 % 180), 2), round(float(abs(z)), 4)


def stripe(hit, sign):
    angle = np.deg2rad(hit['angles'])
    lags = np.column_stack((np.sin(angle), np.cos(angle)))*np.array(hit['km'])[:, None]
    east, north = np.linalg.solve(lags, [1,sign])
    y,x = np.indices((N,N))
    field = 128+10*np.sin(2*np.pi*.075*(east*x-north*y))
    return dict(bearing=round(float(np.degrees(np.arctan2(-north,east))%180),2),
                spacing=round(float(1/np.hypot(east,north)),3), fixed=fixed(field, hit))


def report():
    windows = {w['id']:w for w in map(json.loads,(ROOT/'research/survey/windows.jsonl').read_text().splitlines())}
    checks = {}
    for key, field, look in [('PIA00149','A3','Left'), ('A27','B3','Right')]:
        w = windows[key]
        x, y = N*(int(field[1])-1), N*(ord(field[0])-65)
        views = {}
        for side, v in w['views'].items():
            if not v['sha256']:
                continue
            raw = load_strip(location(key,side), dict(window=w['window'], sha256=v['sha256']))
            patch = _resize(raw,1536)[y:y+N,x:x+N]
            if patch.shape != (N,N) or not patch.all():
                continue
            views[side] = {str(s): bearing(patch,s) for s in (1,2,4,8)}
        run = json.loads((ROOT/'research/review/status.json').read_bytes())
        src = next(r['source'] for r in run['runs'] if r['job']=='legacy')
        rec = next(r for r in json.loads((ROOT/src).read_bytes())['records'] if r['id']==key)
        hit = next(h for h in rec['views'][look]['directions']['hits'] if h['field']==field)
        checks[key+'-'+field] = dict(look=look, angles=hit['angles'], km=hit['km'],
                                    synthetic=[stripe(hit,s) for s in (-1,1)], observed=views)
    return checks


if __name__ == '__main__':
    print(json.dumps(report(),ensure_ascii=False,indent=2))
