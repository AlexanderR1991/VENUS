"""Exploratory line orientation around the published position, Left FMAP only.

Run PYTHONPATH=. python research/survey/B079-016-arcs.py with the context cache.
A line's tangent is normal to the local brightness gradient. No circle fitting.
"""
import argparse
from pathlib import Path
import runpy

import numpy as np
from scipy.ndimage import gaussian_filter
from tools import survey_grid as g
from tools.motif_data import DEG
from tools.pyramids import square_pixels
from tools.survey_worker import publish_local

HERE = Path(__file__)
SIGMAS = (2, 4)
SECTORS = ('east', 'north', 'west', 'south')


def geometry(doc, n, rows):
    """Great-circle distances, initial sectors and outward directions at each pixel."""
    ref = doc['reference']
    x, y, w, h = doc['window']
    dx, _, x0, _, dy, y0 = doc['transform'][:6]
    phi0 = np.deg2rad(ref['lat'])
    phi = np.deg2rad((y0 + dy*(y + rows[:, None] + .5))/DEG)
    lon = (x0 + dx*(x + (np.arange(n)+.5)*w/n))/DEG
    dl = np.deg2rad(lon - (ref['lon']-360))
    s0, c0, s, c = np.sin(phi0), np.cos(phi0), np.sin(phi), np.cos(phi)
    sd, cd = np.sin(dl), np.cos(dl)
    east, north = c*sd, c0*s - s0*c*cd
    r = doc['radiusKm']*np.arctan2(np.hypot(east, north), s0*s + c0*c*cd)
    # Half-open sectors, counterclockwise from east. East covers [-45,45) degrees.
    sector = (np.floor((np.arctan2(north, east)+np.pi/4)/(np.pi/2)).astype(int) % 4)
    ex, ny = c0*sd, c0*s*cd - s0*c  # arrival bearing, in the local east/north frame
    norm = np.hypot(ex, ny)
    if np.any(norm == 0):
        raise ValueError('Undefined radial direction at a pixel centre')
    return r, sector, ex/norm, ny/norm, dx*w/n*c, -dy


def compare(image, doc, sigma):
    n = len(image)
    z = gaussian_filter(image, sigma=sigma, truncate=4)
    down, right = np.gradient(z)
    margin = 4*sigma+1
    counts = np.zeros(16, dtype=np.int64)
    tangential, radial = np.zeros(16), np.zeros(16)
    for start in range(0, n, 96):
        rows = np.arange(start, min(start+96, n))
        r, sector, ex, ny, mx, my = geometry(doc, n, rows)
        mask = r < 100
        iy, ix = np.nonzero(mask)
        if ((ix < margin) | (ix >= n-margin) |
                (rows[iy] < margin) | (rows[iy] >= n-margin)).any():
            raise ValueError('Truncated Gaussian support')
        key = 4*(r[mask]//25).astype(int) + sector[mask]
        gx, gy = right[rows]/mx, -down[rows]/my
        # A tangential edge has a radial brightness gradient, and vice versa.
        t, a = (gx*ex + gy*ny)**2, (gy*ex - gx*ny)**2
        if not np.allclose(t+a, gx*gx+gy*gy, atol=1e-14, rtol=1e-12):
            raise ValueError('Projection lost gradient energy')
        counts += np.bincount(key, minlength=16)
        tangential += np.bincount(key, weights=t[mask], minlength=16)
        radial += np.bincount(key, weights=a[mask], minlength=16)
    result = []
    for i, (k, t, a) in enumerate(zip(counts, tangential, radial, strict=True)):
        if k == 0 or t+a == 0:
            raise ValueError('Missing support or contrast')
        result.append(dict(ringKm=[25*(i//4), 25*(i//4+1)], sector=SECTORS[i%4],
                           pixels=int(k), tangentialPct=round(100*t/(t+a), 3),
                           radialPct=round(100*a/(t+a), 3)))
    return result


def calculate():
    ctx = runpy.run_path(str(HERE.with_name('B079-016-context.py')))
    raw = ctx['context'](False)
    source = g.SURVEY/'B079-016-context.json'
    doc = g.read(source)
    if ctx['measure'](raw)[0] != doc or [doc['reference'][k] for k in ('lat','lon')] != [40.5,212.3]:
        raise ValueError('Changed context, position or registration')
    if np.any((raw == 0) | (raw == 255)):
        raise ValueError('Missing or saturated DN in context')
    image = square_pixels(raw, len(raw)).astype(np.float64)
    if not np.isfinite(image).all():
        raise ValueError('Invalid projected cells')
    return dict(job=doc['job'], look=doc['look'], exploratory=True, addedAreaKm2=0,
                source=source.relative_to(g.ROOT).as_posix(), rawSHA256=doc['sha256'],
                centreDeg=[40.5, 212.3], radiusKm=doc['radiusKm'], grid=list(image.shape),
                missingOrSaturated=0, focus='east, 50 <= r < 75 km',
                method='Gauß-Glättung bis 4σ im korrigierten Raster, zentrale Differenzen in DN/m. '
                       'Großkreisabstand und Sektoren ±45° ab den Hauptrichtungen. '
                       'Tangentiale Linien erzeugen radiale Gradienten. Angegeben ist die Summe '
                       'der quadrierten Projektionen relativ zur gesamten Gradientenenergie je Feld.',
                limits='Nach Sichtung gewählt. Helle Kanten wiegen stärker. Beide Skalen und alle '
                       'Sektoren nutzen dieselbe Aufnahme. Orientierung allein belegt weder '
                       'durchgehende Ringe noch deren Ursache.',
                scales=[dict(sigmaPx=s, records=compare(image, doc, s)) for s in SIGMAS])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = calculate()
    path = HERE.with_suffix('.json')
    if args.write:
        publish_local(result, path)
    elif result != g.read(path):
        raise SystemExit('Different arc comparison')
    print(g.identity(result))
