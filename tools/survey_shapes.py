"""One local, directional replay. Every coordinate refers to the corrected grid.

Only the original pyramid proposals count towards pairedTests and pairPass.
refineHits includes the original hits. reports.refine contains additions only.
The adjacent-bright-face search is independent. Its diagnostic maximum can
fail the secondary seam test. Never add detections as if they were objects.
"""
import numpy as np

from tools import module_rows, pyramid_grid, pyramid_refine as refine
from tools import pyramid_sidelook as side
from tools.pyramid_layers import MAX_SIDE, LIMIT, pyramid_scan, verify
from tools.pyramid_pairs import FixedLook
from tools.pyramids import complete, prepare, suppress


def _grid(z):
    z = np.asarray(z, dtype='f')
    if z.ndim != 2 or min(z.shape) <= 2*module_rows.BORDER or np.any((z < 0) | (z > 255)):
        raise ValueError('Expected a 2-D DN array with room for module controls, 0..255 or NaN')
    return z


def _pose(r):
    return {k: r[k] for k in ('x', 'y', 'side_px', 'deg', 'score')}


def _fixed(r, paired):
    if r is None:
        return None
    item = _pose(r)
    other = None if paired is None else verify(
        paired.data, paired.mask, r['x'], r['y'], r['side_px'], r['deg'])
    return dict(item, via=r['via'], opposite=None if other is None else other['score'])


def _strict(values):
    return bool(values[0] >= side.LIMIT and values[-1] >= side.FOUR_FACE_MIN)


def _adjacent(data, mask, paired):
    """Use the sidelook-v1 proposal, refinement, scoring and suppression order.

    Keep the unfolded orientation through the fixed check. Folding by 90 degrees
    before sampling would exchange the main and secondary diagonals.
    """
    proposals = list(side.proposals(data))
    valid = [p for p in proposals if complete(mask, p[0], p[1], .93*p[2]+2)]
    tested, rows, best = 0, [], None

    def record(pose, values):
        x, y, d, t = pose
        return dict(x=round(x, 3), y=round(y, 3), side_px=round(d, 3),
                    deg=round(t, 3) % 90, split_deg=round(t+135, 3) % 180,
                    via='sidelook', score=round(float(values[0]), 5),
                    side_seams=round(float(values[-1]), 5),
                    four_face=bool(values[-1] >= side.FOUR_FACE_MIN),
                    strict=_strict(values), pose=pose)

    def fixed(r):
        if r is None:
            return None
        r = r.copy()
        p = r.pop('pose')
        r.update(opposite=None, oppositeStrict=None, oppositeSeams=None)
        if paired is not None and complete(paired.mask, p[0], p[1], .93*p[2]+2):
            v = side.measure(paired.data, [p])[0]
            r.update(opposite=round(float(v[0]), 5),
                     oppositeSeams=round(float(v[-1]), 5), oppositeStrict=_strict(v))
        return r

    for start in range(0, len(valid), 128):
        batch = side.refine(data, valid[start:start+128])
        batch = [p for p in batch if complete(mask, p[0], p[1], .93*p[2]+2)]
        if not batch:
            continue
        tested += len(batch)
        values = side.measure(data, batch)
        i = int(values[:, 0].argmax())
        if best is None or values[i, 0] > best[0]:
            best = (values[i, 0], record(batch[i], values[i]))
        rows.extend(record(batch[i], values[i])
                    for i in np.flatnonzero(values[:, 0] >= side.LIMIT))
    kept = suppress(rows, MAX_SIDE)
    return dict(proposed=len(proposals), tested=tested,
                loose=len(kept), hits=[fixed(r) for r in side.strict_hits(kept)],
                best=None if best is None else fixed(best[1]))


def scan(grid, other=None):
    """Run all five searches on one view. Provide the other view only as a control."""
    z = _grid(grid)
    if other is not None:
        other = _grid(other)
        if other.shape != z.shape:
            raise ValueError('Opposite look must use the same local grid')
    paired = None if other is None else FixedLook(other)
    seeds = []

    def observe(poses, values):
        if paired is not None:
            paired(poses, values)
        # Same seed selection as pyramid_refine.scan. Reuse this pyramid pass.
        keep = (values[:, 0] >= refine.SEED_MIN) & (values[:, 0] < LIMIT)
        for i in np.flatnonzero(keep):
            x, y, d, t, _ = poses[i]
            seeds.append(dict(x=x, y=y, side_px=d, score=float(values[i, 0]),
                              pose=(x, y, d, t)))

    baseline, counts = pyramid_scan(z, observe=observe)
    data, mask = prepare(z)
    selected = suppress([s for s in seeds if refine.distinct(s, baseline)], MAX_SIDE)
    checked = [refine.refine_seed(s, data, mask) for s in selected]
    checked = [r for r in checked if r is not None]
    additions = suppress([r for r in checked if r['stable'] and refine.distinct(r, baseline)],
                         MAX_SIDE)
    grids, g = pyramid_grid.grid_scan(z)
    modules = module_rows.scan(z, other)
    grid_rows = [dict(_pose(r), width_px=r['width_px'], height_px=r['height_px'],
                      opposite=None if other is None else pyramid_grid.grid_score(other, r))
                 for r in grids]
    pair_best = paired.best if paired is not None else None
    grid_best = grids[0] if grids else g['best']
    best = baseline[0] if baseline else counts['best']
    local = max(checked, key=lambda r: r['score'], default=None)
    return dict(standardHits=len(baseline), gridHits=len(grids),
                refineHits=len(baseline)+len(additions), moduleHits=len(modules['hits']),
                standardTests=counts['tested'], gridCandidates=g['proposals'],
                localPoses=sum(r['tested'] for r in checked), moduleTests=modules['pairs'],
                pairedTests=None if paired is None else paired.tested,
                pairPass=None if paired is None else paired.passed,
                best=_fixed(best, paired), refineBest=_fixed(local, paired),
                bestPair=None if pair_best is None else _pose(pair_best),
                gridBest=None if grid_best is None else _pose(grid_best),
                reports=dict(standard=[_fixed(r, paired) for r in baseline],
                             refine=[_fixed(r, paired) for r in additions],
                             grid=grid_rows, modules=modules['hits']),
                sidelook=_adjacent(data, mask, paired))
