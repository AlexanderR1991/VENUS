"""Fit and scan a bright/dark radar ridge model. No network access.

python -m tools.radar_lines --write   # regenerate model and local overlays
python -m tools.radar_lines --check   # repeat the entire experiment in memory
"""
import argparse
import json

import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import minimize
from scipy.special import expit

from tools.edge_trial import bounds, load_strip
from tools.giza_pilot import ROOT, metric_grid

MODEL = ROOT / 'research/lines/model.json'
LINES = ROOT / 'site/media/radar/lines.json'
TRAIN = ('PIA00149', 'PIA00249', 'PIA00084', 'PIA00472', 'PIA00083', 'PIA00106', 'PIA00147')
TEST = ('PIA00242', 'PIA00218', 'PIA00205', 'PIA00201')
LENGTHS = (60, 96, 144, 192)
SEED = 260129
COUNT = 384
L2 = .02
CUT = .70
FEATURES = ('contrast', 'coherence', 'support', 'weakest_block',
            'weaker_flank', 'centred', 'crest')
NEGATIVE = ('background', 'interrupted', 'step', 'bend', 'blobs', 'edge')
T = np.linspace(-.5, .5, 48)
N = np.arange(-6, 7)
STEP = .075


def load():
    """Use only the primary original PNGs, never the JPEG illustrations."""
    atlas = json.loads((ROOT/'atlas/registered.json').read_text(encoding='utf8'))
    extra = json.loads((ROOT/'research/compass/windows.json').read_text(encoding='utf8'))
    rows = {r['id']: (r['tile'], ROOT/'atlas/tiles'/(r['tile']['stem']+'.png')) for r in atlas}
    rows.update({r['id']: (r, ROOT/'site/media/radar'/(r['id']+'.png')) for r in extra})
    if set(rows) != set(TRAIN + TEST) or set(TRAIN) & set(TEST):
        raise ValueError('Unexpected FMAP regions')
    grids, hashes = {}, {}
    for key in TRAIN + TEST:
        tile, path = rows[key]
        if tile['look'] != 'Left' or any(abs(tile[k]-v) > 1e-8
                                         for k, v in bounds(tile['window']).items()):
            raise ValueError('Unexpected FMAP coordinates or look: ' + key)
        grids[key] = metric_grid(load_strip(path, tile), tile)
        if not np.isfinite(grids[key]).all():
            raise ValueError('Requires complete FMAP windows: ' + key)
        hashes[key] = tile['sha256']
    return grids, hashes


def strips(grid, mid, unit, length):
    """Metric pixel centres, complex east + i*south. Do not extrapolate."""
    pos = mid[:, None, None] + unit[:, None, None] * (
        length[:, None, None]*T[:, None] + 1j*N)
    return ndi.map_coordinates(grid, (pos.imag, pos.real), order=1, cval=np.nan)


def features(samples):
    """Eight blocks of six local transverse profiles each, invariant to polarity."""
    z = ndi.gaussian_filter(samples, (0, 1, 1), mode='nearest')
    centre = z[:, :, 6]
    left = centre - z[:, :, :3].mean(2)
    right = centre - z[:, :, -3:].mean(2)
    delta = (left + right) / 2
    sign = np.where(delta.mean(1) >= 0, 1., -1.)[:, None]
    d = sign * delta
    contrast = d.mean(1)
    flank = np.minimum((left*sign).mean(1), (right*sign).mean(1))
    near = sign * (centre - (z[:, :, 4]+z[:, :, 8])/2)
    best = np.maximum(sign*z[:, :, 4], sign*z[:, :, 8])
    return np.column_stack((
        contrast, contrast / np.sqrt((d*d).mean(1)+100), (d > 8).mean(1),
        d.reshape(-1, 8, 6).mean(2).min(1), flank, (sign*centre >= best-2).mean(1),
        near.mean(1)))


def examples(grid, key):
    """Add signals in locally sampled real radar strips. No modification of images."""
    rng = np.random.default_rng((SEED if key in TRAIN else SEED+1) + int(key[3:]))
    h, w = grid.shape
    mid = rng.uniform(110, w-110, COUNT) + 1j*rng.uniform(110, h-110, COUNT)
    unit = np.exp(1j*rng.uniform(0, np.pi, COUNT))
    length = rng.choice(LENGTHS, COUNT)
    z = strips(grid, mid, unit, length)
    labels = np.repeat([1, 0], COUNT//2)
    kind = np.array(['straight']*(COUNT//2) + list(NEGATIVE)*(COUNT//2//len(NEGATIVE)))
    amplitude = rng.uniform(22, 78, COUNT) * rng.choice([-1, 1], COUNT)
    width = rng.uniform(.8, 2.2, COUNT)
    for i, pattern in enumerate(kind):
        # Slight subpixel jitter and contrast variations even for the true line.
        drift = rng.uniform(-.65, .65) + T*rng.uniform(-1.6, 1.6)
        gain = rng.uniform(.78, 1.22, len(T))
        offset = rng.choice([-1, 1]) * rng.uniform(3.5, 8)
        if pattern == 'background':
            continue
        if pattern == 'interrupted':
            gain[abs(T-rng.uniform(-.2, .2)) < rng.uniform(.08, .20)] = 0
        if pattern == 'step':
            drift += (T > rng.uniform(-.16, .16))*offset
        if pattern == 'bend':
            drift += (2*T)**2 * offset
        if pattern == 'blobs':
            gain *= np.maximum(0, np.cos(T*rng.uniform(22, 42)))**2
        if pattern == 'edge':
            shape = (N >= drift[:, None]).astype(float)
        else:
            shape = np.exp(-.5*((N-drift[:, None])/width[i])**2)
        z[i] = np.clip(z[i] + amplitude[i]*gain[:, None]*shape, 1, 255)
    return features(z), labels, kind, amplitude > 0


def fit(x, y):
    """Regularized logistic regression. Compute normalization on training data only."""
    mean, std = x.mean(0), x.std(0)
    design = np.column_stack((np.ones(len(y)), (x-mean)/std))

    def objective(b):
        pred = design @ b
        loss = np.mean(np.logaddexp(0, pred)-y*pred) + L2/2 * (b[1:] @ b[1:])
        grad = design.T @ (expit(pred)-y)/len(y)
        grad[1:] += L2*b[1:]
        return loss, grad

    result = minimize(objective, np.zeros(design.shape[1]), jac=True, method='BFGS',
                      options={'gtol': 1e-8})
    if not result.success:
        raise RuntimeError(result.message)
    rounded = lambda a: np.round(a, 10).tolist()
    return dict(features=list(FEATURES), mean=rounded(mean), std=rounded(std),
                intercept=round(float(result.x[0]), 10), weights=rounded(result.x[1:]),
                l2=L2, threshold=CUT, iterations=int(result.nit))


def score(x, model):
    return expit((x-model['mean']) / model['std'] @ model['weights'] + model['intercept'])


def evaluate(data, model):
    x, y, kind, bright = (np.concatenate(parts) for parts in zip(*data))
    keep = score(x, model) >= model['threshold']
    tp = int(keep @ y)
    fp = int(keep @ (1-y))
    fn = int(y.sum())-tp
    tn = len(y)-tp-fp-fn
    groups = {k: kind == k for k in NEGATIVE}
    groups.update(bright=(y == 1) & bright, dark=(y == 1) & ~bright)
    return dict(n=len(y), tp=tp, fp=fp, fn=fn, tn=tn,
                precision=round(tp/max(tp+fp, 1), 5), recall=round(tp/(tp+fn), 5),
                by_pattern={k: dict(accepted=int((keep & m).sum()), n=int(m.sum()))
                            for k, m in groups.items()})


def propose(grid):
    """Straight ridge candidates at 3 degree spacing on a 3-pixel lattice."""
    coarse = (ndi.gaussian_filter(grid, 1.25)-ndi.gaussian_filter(grid, 4))[::3, ::3]
    centre = (coarse.shape[1]-1 + 1j*(coarse.shape[0]-1))/2
    proposals = []
    for deg in range(0, 180, 3):
        unit = np.exp(1j*np.deg2rad(deg))
        view = ndi.rotate(coarse, deg, order=1, prefilter=False)
        h, w = view.shape
        origin = centre - unit*(w-1+1j*(h-1))/2
        for length in LENGTHS:
            value = abs(ndi.uniform_filter1d(view, length//3 + 1, axis=1, mode='constant'))
            # One strongest proposal per block, followed by the top six per direction.
            by, bx = (h+14)//15, (w+20)//21
            padded = np.pad(value, ((0, by*15-h), (0, bx*21-w)))
            blocks = padded.reshape(by, 15, bx, 21).transpose(
                0, 2, 1, 3).reshape(-1, 315)
            peaks = blocks.max(1)
            for block in np.argsort(-peaks, kind='stable')[:6]:
                if peaks[block] < 5:
                    break
                j, i = divmod(int(block), bx)
                dy, dx = divmod(int(blocks[block].argmax()), 21)
                point = 3*(origin + unit*(i*21+dx + 1j*(j*15+dy)))
                proposals.append((point, unit, length))
    return proposals


def refine(grid, model, candidates):
    """Resample centres and angles at native metric resolution."""
    offset = np.repeat([-1.5, 0., 1.5], 3)
    turns = np.tile(np.exp(1j*np.deg2rad([-1., 0., 1.])), 3)
    h, w = grid.shape
    found = []
    for start in range(0, len(candidates), 96):
        batch = candidates[start:start+96]
        p, u, size = (np.asarray(a)[:, None] for a in zip(*batch))
        m = (p + 1j*u*offset).ravel()
        axis = (u*turns).ravel()
        length = np.repeat(size, len(turns))
        a, b = m-axis*length/2, m+axis*length/2
        valid = ((a.real >= 7) & (b.real >= 7) & (a.imag >= 7) & (b.imag >= 7)
                 & (a.real < w-8) & (b.real < w-8) & (a.imag < h-8) & (b.imag < h-8))
        if not valid.any():
            continue
        m, axis, length = m[valid], axis[valid], length[valid]
        x = features(strips(grid, m, axis, length))
        s = score(x, model)
        # Additional visibility guards for the overlay, independent of the fit.
        visible = (s >= model['threshold']) & (x[:, 0] >= 22) & (x[:, 2] >= .8) & (x[:, 3] >= 4)
        for i in np.flatnonzero(visible):
            found.append((m[i], axis[i], int(length[i]), float(s[i])))
    return found


def separated(candidate, earlier):
    p, u, length, _ = candidate
    for q, v, size, _ in earlier:
        if abs(p-q) < .75*max(size, length):
            return False
        delta = (p-q)/v
        if (abs((u/v).imag) < .14 and abs(delta.imag) < 20
                and abs(delta.real) < (length+size)/2 + 60):
            return False
    return True


def detect(grid, model):
    """Prefer a long segment to a similarly scored short fragment, cap at seven."""
    ranked = refine(grid, model, propose(grid))
    ranked.sort(key=lambda c: c[3]*(1+c[2]/320), reverse=True)
    chosen = []
    for line in ranked:
        if separated(line, chosen):
            chosen.append(line)
            if len(chosen) == 7:
                break
    return sorted(chosen, key=lambda c: -c[3])


def output(line, shape):
    """Area averaging preserves the left/right boundaries of the source image."""
    p, u, length, value = line
    h, w = shape
    a, b = p-u*length/2, p+u*length/2
    return dict(x1=round(float(a.real+.5)/w, 8), y1=round(float(a.imag+.5)/h, 8),
                x2=round(float(b.real+.5)/w, 8), y2=round(float(b.imag+.5)/h, 8),
                km=round(length*STEP, 3), deg=round(float(np.angle(u, deg=True))+90, 3) % 180,
                score=round(value, 6))


def matched(lines, point, unit):
    """Check that the detected segment covers the injected midpoint within tolerance."""
    for p, u, size, _ in lines:
        # Along and across the detected segment, whose endpoints bound the match.
        offset = (point-p)/u
        if (abs((u/unit).imag) <= np.sin(np.deg2rad(3)) + 1e-10
                and abs(offset.imag) <= 3 and abs(offset.real) <= size/2 and size >= 72):
            return True
    return False


def injection(grid, original, model):
    """Search the whole modified image once. Do not give positions to detect()."""
    work = grid.copy()
    targets = ((168+130j, 27, 85), (606+366j, 122, -85))
    for p, angle, change in targets:
        row, col = int(p.imag), int(p.real)
        patch = work[row-80:row+81, col-80:col+81]
        y, x = np.mgrid[-80:81, -80:81]
        z = (x + 1j*y) / np.exp(1j*np.deg2rad(angle))
        patch += change * np.exp(-.5*(z.imag/1.5)**2) * (abs(z.real) <= 72)
    updated = detect(np.clip(work, 1, 255), model)
    trials = []
    for p, angle, change in targets:
        u = np.exp(1j*np.deg2rad(angle))
        trials.append(dict(x=p.real, y=p.imag, angle_from_east=angle, amplitude=change,
                           before=matched(original, p, u), after=matched(updated, p, u)))
    return trials


def run():
    grids, hashes = load()
    data = {k: examples(grids[k], k) for k in TRAIN + TEST}
    model = fit(*(np.concatenate([data[k][i] for k in TRAIN]) for i in (0, 1)))
    model.update(train_seed_base=SEED, test_seed_base=SEED+1, per_window=COUNT,
                 train=list(TRAIN), test=list(TEST), lengths_px=list(LENGTHS),
                 sources=hashes, train_metrics=evaluate([data[k] for k in TRAIN], model),
                 test_metrics=evaluate([data[k] for k in TEST], model),
                 per_test_window={k: evaluate([data[k]], model) for k in TEST},
                 injection_trials={})
    lines = {}
    for key, grid in grids.items():
        selected = detect(grid, model)
        lines[key] = [output(line, grid.shape) for line in selected]
        if key in TEST:
            model['injection_trials'][key] = injection(grid, selected, model)
        print(key, len(lines[key]), flush=True)
    return model, lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    model, lines = run()
    for path, obj in ((MODEL, model), (LINES, lines)):
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(obj, indent=2, allow_nan=False)+'\n', encoding='utf8')
        elif obj != json.loads(path.read_text(encoding='utf8')):
            raise SystemExit('Mismatch: '+str(path))
    print(json.dumps(model['test_metrics']))


if __name__ == '__main__':
    main()
