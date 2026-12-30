"""Synthetic two-look relief experiment. No survey data, area or colour changes."""
import argparse
import json
import math

import numpy as np
from scipy import ndimage as ndi

from tools.giza_geometry import AB, BC, B_RATIO, C_RATIO
from tools.pyramid_layers import LIMIT, pyramid_scan, verify
from tools.pyramids import prepare

STEP = 25.  # metres per DEM cell, then pool 3 x 3 to the 75 m output grid
N = 192
KINDS = ('giza', 'giza8', 'pyramid', 'compound', 'cone', 'crater', 'ridge')
STATES = ('fresh', 'worn', 'buried')
SIDE = 9068.8 * .0254
HEIGHT = 5776 * .0254


def terrain(kind, state='fresh'):
    """Synthetic relief in metres. x east, y south. See research/predict/virtual.md."""
    if kind not in KINDS or state not in STATES:
        raise ValueError('Unknown shape or surface state')
    axis = (np.arange(3*N) - (3*N-1)/2) * STEP
    x, y = axis[None, :], axis[:, None]
    radius, height = 4*SIDE, 8*HEIGHT

    def square(cx, cy, width, peak):
        return peak * np.maximum(0., 1 - 2*np.maximum(abs(x-cx), abs(y-cy))/width)

    if kind in ('giza', 'giza8'):
        # GIZA data/scales.v1.json, plateau. Same axes and relative centres as giza_geometry.
        factor = 1 if kind == 'giza' else 8
        centres = (0j, AB, AB+BC)
        z = np.zeros((3*N, 3*N))
        for point, ratio, inches in zip(centres, (1, B_RATIO, C_RATIO), (5776, 5664, 2564)):
            centre = (point - centres[-1]/2) * SIDE * factor
            z = np.maximum(z, square(centre.real, centre.imag, SIDE*factor*ratio,
                                     inches*.0254*factor))
    elif kind == 'pyramid':
        z = square(0, 0, 2*radius, height)
    elif kind == 'compound':
        wall = np.maximum(abs(x)/1200, abs(y)/800)
        z = np.where((wall < 1) & (wall > .78), 105., 0.)
        z[(abs(x) < 400) & (abs(y) < 290)] = 180.
        z[(x > 500) & (abs(y) < 130)] = 0.
    elif kind == 'cone':
        z = height * np.maximum(0., 1 - np.hypot(x, y)/radius)
    elif kind == 'crater':
        d = np.hypot(x, y)/radius
        z = 140*np.exp(-((d-1)/.18)**2) - 330*np.maximum(0., 1-d*d)
    else:
        z = 440*np.exp(-((x-.3*y)/520)**2 - (y/1900)**2)

    if state == 'worn':
        return .75 * ndi.gaussian_filter(z, 125/STEP)
    if state == 'buried':
        return np.maximum(z - .4*z.max(), 0) + np.clip(z, .6*z.min(), 0)
    return z


def project(z, look, angle, rng=None):
    """Incoherent 2.5-D projection. Return synthetic DN and terrain diagnostics."""
    if look not in ('Left', 'Right') or not 15 <= angle <= 46:
        raise ValueError('Expected Left/Right and 15..46 degrees from vertical')
    z = np.asarray(z, dtype=float)
    if z.ndim != 2 or min(z.shape) < 3 or any(n % 3 for n in z.shape) or not np.isfinite(z).all():
        raise ValueError('Expected finite DEM, dimensions divisible by 3')
    # Work in the direction of increasing distance from the antenna.
    if look == 'Right':
        z = z[:, ::-1]
    h, w = z.shape
    x = np.arange(w)
    tangent = math.tan(math.radians(angle))
    horizon = z + x * STEP/tangent
    visible = horizon >= np.maximum.accumulate(horizon, axis=1)
    ground = x - z/(STEP*tangent)
    reversed_order = np.diff(ground, axis=1) < 0
    dy, dx = np.gradient(z, STEP)
    incidence = (1 + tangent*dx)/np.sqrt(1 + dx*dx + dy*dy)
    energy = visible * np.maximum(0., incidence)**2

    # Conserve energy under range compression and add echoes in the same bin.
    low = np.floor(ground).astype(np.int64)
    frac = ground-low
    acc = np.zeros(h*w)
    for col, weight in ((low, 1-frac), (low+1, frac)):
        keep = (col >= 0) & (col < w)
        idx = (np.arange(h)[:, None]*w + col)[keep]
        acc += np.bincount(idx, (energy*weight)[keep], minlength=h*w)
    # Illustrative response widths (FWHM along track, across track), then spatial averaging.
    signal = ndi.gaussian_filter(acc.reshape(h, w), (120/(2.355*STEP), 180/(2.355*STEP)))
    signal = signal.reshape(h//3, 3, w//3, 3).mean(axis=(1, 3))
    if rng is not None:
        signal *= rng.gamma(8, 1/8, signal.shape)
    dn = np.clip(128 + 32*np.log2(np.maximum(.001, signal)), 1, 255).astype('f')
    info = dict(shadowCells=int((~visible).sum()), reversedSteps=int(reversed_order.sum()))
    return (dn if look == 'Left' else dn[:, ::-1].copy()), info


def _unit(a):
    field = a.astype(float) - a.mean(dtype=float)
    return field / max(1e-12, np.sqrt(np.sum(field*field)))


def _search(a, b):
    """Recheck each retained standard hit in the other look, without refitting."""
    other, holes = prepare(b)
    hits, stats = pyramid_scan(a)
    passed = 0
    for hit in hits:
        result = verify(other, holes, hit['x'], hit['y'], hit['side_px'], hit['deg'])
        passed += int(result is not None and result['score'] >= LIMIT)
    return dict(tested=stats['tested'], hits=len(hits), fixedPass=passed)


def compare(left, right, templates):
    """Choose and rank once, then compare the same two hypotheses in the other look."""
    a, b = _unit(left), _unit(right)
    scores = {name: float(np.sum(model[0]*a)) for name, model in templates.items()}
    choice, alternative = sorted(scores, key=scores.get, reverse=True)[:2]
    fixed = float(np.sum(templates[choice][1]*b))
    control = float(np.sum(templates[alternative][1]*b))
    return dict(leftChoice=choice, leftRunnerUp=alternative, leftCorrelation=round(scores[choice], 5),
                leftMargin=round(scores[choice]-scores[alternative], 5),
                rightAtChoice=round(fixed, 5), rightMargin=round(fixed-control, 5))


def observations(kind, state, looks, seed):
    """Same 25 m offset and speckle streams for the benchmark and public viewer."""
    z = ndi.shift(terrain(kind, state), (1, 1), order=0)
    images, meta = [], []
    for j, look in enumerate(looks):
        rng = np.random.default_rng([seed, KINDS.index(kind), j])
        image, diagnostics = project(z, *look, rng)
        images.append(image)
        meta.append(diagnostics)
    return images, meta


def benchmark(left_angle=35., right_angle=25., seed=42):
    """Choose one fresh model from Left. Transfer it unchanged to Right."""
    if not isinstance(seed, int) or seed < 0:
        raise ValueError('Seed must be a nonnegative integer')
    looks = [('Left', left_angle), ('Right', right_angle)]
    templates = {}
    for kind in KINDS:
        z = terrain(kind)
        templates[kind] = [_unit(project(z, *look)[0]) for look in looks]

    cases = []
    for kind in KINDS:
        for state in STATES:
            images, meta = observations(kind, state, looks, seed)
            cases.append(dict(scene=kind, state=state, **compare(*images, templates), geometry=meta,
                              standardLeft=_search(*images), standardRight=_search(*images[::-1])))
    summary = dict(cases=len(cases), firstCorrect=sum(c['scene'] == c['leftChoice'] for c in cases),
                   positiveRightMargin=sum(c['rightMargin'] > 0 for c in cases),
                   standardHits=sum(c[s]['hits'] for c in cases for s in ('standardLeft', 'standardRight')),
                   fixedPass=sum(c[s]['fixedPass'] for c in cases for s in ('standardLeft', 'standardRight')))
    return dict(schema='venus-virtual-magellan-v1', synthetic=True, addedAreaKm2=0, seed=seed,
                anglesDeg=dict(looks), pixelMetres=3*STEP, summary=summary, cases=cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--left-angle', type=float, default=35.)
    parser.add_argument('--right-angle', type=float, default=25.)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    try:
        result = benchmark(args.left_angle, args.right_angle, args.seed)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
