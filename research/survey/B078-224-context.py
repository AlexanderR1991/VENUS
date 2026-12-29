"""Exploratory controls only. Use local, verified B078-224 data. No alignment search."""
import argparse

import numpy as np

from tools import crater_context, ridge_bearing, survey_directions as directions
from tools import survey_grid as g, survey_stereo as stereo
from tools.edge_trial import load_strip
from tools.pyramids import square_pixels
from tools.survey_controls import repeat
from tools.survey_measure import location
from tools.survey_worker import publish_local
from tools.visual_features import comparisons
from tools.visual_sheets import grid, overview, plate

JOB = 'B078-224'


def stripe_model(trials, sign):
    # Same unit-period equations as ridge_bearing.stripe. Freeze this image for all trials.
    base = trials[0]
    angles = np.deg2rad(base['angles'])
    lags = np.column_stack((np.sin(angles), np.cos(angles))) * np.array(base['km'])[:, None]
    east, north = np.linalg.solve(lags, [1, sign])
    y, x = np.indices((directions.N, directions.N))
    field = 128 + 10*np.sin(2*np.pi*.075*(east*x - north*y))
    template = ridge_bearing.stripe(base, sign)
    results = [dict(delta=t['delta'], **directions.fixed(field, t)) for t in trials]
    if results[0] != dict(delta=0, **template.pop('fixed')):
        raise ValueError('Stripe baseline differs')
    return dict(sign=sign, **template, trials=results, stable=all(map(repeat, results)))


def stripes(pair, record):
    look, name = pair['look'], pair['field']
    raw = load_strip(location(pair['id'], look),
                     dict(window=record['window'], sha256=record['sha256'][look]))
    data = directions._resize(raw, record['shape'][1])
    n = directions.N
    x, y = (int(name[1:])-1)*n, (ord(name[0])-65)*n
    field = data[y:y+n, x:x+n]
    tangents = []
    for s in (1, 2, 4, 8):
        b, a = ridge_bearing.bearing(field, s)
        tangents.append(dict(sigma=s, bearing=b, strength=a))
    return dict(id=pair['id'], field=name, look=look, tangents=tangents,
                models=[stripe_model(pair['trials'], sign) for sign in (-1, 1)])


def compare(alert, record, other, catalogue, images):
    own = grid(record, alert['look'])
    x, y = alert['x'], alert['y']
    local = comparisons(own, other, x, y)
    u = min(max(0, x-150), own.shape[1]-300)
    v = min(max(0, y-150), own.shape[0]-300)
    area = np.s_[v:v+300, u:u+300]
    preview = None
    if np.isfinite(other[area]).all() and np.isfinite(own[area]).all():
        preview = f"media/radar/{JOB}-{alert['window'][-3:]}.svg"
        display = overview(np.hstack([own[area], other[area]]), 1)
        images[preview] = plate(display).replace('Sichtprüfung / Gegenblick', 'Linksblick / Stereo')
    return dict(id=alert['id'], window=alert['window'], xy=[x, y], cropOrigin=[u, v],
                stereoPixels=int(np.isfinite(other[area]).sum()), preview=preview,
                fixedStereo=local['opposite'], offsetStereo=local['offsetOpposite'],
                lpi=crater_context.nearby(alert['lat'], alert['lon'], catalogue, extent=16))


def calculate():
    transfer = g.read(g.SURVEY/f'{JOB}-transfer.json')
    review = g.read(g.ROOT/transfer['source'])
    rows = {r['id']: r for r in review['records']}
    proof = g.read(g.SURVEY/f'{JOB}-stereo.json')
    if not (proof['review'] == transfer['payload_sha256'] == g.identity(review['records'])):
        raise ValueError('Mismatched review')
    array = stereo.stereolook(JOB, proof['window'], False)
    if g.digest(array.tobytes()) != proof['sha256']:
        raise ValueError('Mismatched stereo mosaic')
    catalogue = crater_context.catalogue()
    alerts = g.read(g.ROOT/'research/review/visual.json')['alerts']
    checks, images = [], {}
    for raw, tile in zip(np.hsplit(array, len(rows)), proof['records'], strict=True):
        if g.digest(raw.tobytes()) != tile['sha256']:
            raise ValueError('Mismatched stereo tile')
        record = rows[tile['id']]
        for alert in alerts:
            if alert['window'] == tile['id']:
                other = square_pixels(raw, record['shape'][1])
                checks.append(compare(alert, record, other, catalogue, images))
    if len(checks) != 4:
        raise ValueError('Unexpected alert count')
    models = [stripes(p, rows[p['id']]) for p in transfer['pairs']]
    return dict(job=JOB, exploratory=True, addedAreaKm2=0, transfer=g.identity(transfer),
                stereo=proof['sha256'], stripes=models, alerts=checks), images


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    output = g.SURVEY/f'{JOB}-context.json'
    evidence, previews = calculate()
    if write:
        publish_local(evidence, output)
    elif g.read(output) != evidence:
        raise SystemExit('Context differs from the saved evidence')
    for name, svg in previews.items():
        path = g.ROOT/'site'/name
        if write:
            with path.open('x') as stream:
                stream.write(svg)
        elif path.read_text() != svg:
            raise SystemExit('Preview differs at '+name)
    print(JOB, g.identity(evidence))
