"""Paired-axis FMAP search. Run python -m tools.crossings --check or --write."""
import argparse
import json
import math
from pathlib import Path
import shutil

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / 'site/media/radar'
REPORT = ROOT / 'research/crossings/run.json'
LIMIT = 12
STEP, BORDER = 3, 33
AXES = range(0, 180, 6)
# Only one orientation order per pair, including in the displaced controls.
PAIRS = [(i, j) for i in AXES for j in AXES if 78 <= j-i <= 102]
OFFSETS = [(dy, dx) for dy in (-48, -24, 0, 24, 48)
           for dx in (-48, -24, 0, 24, 48) if dy or dx]
ORDER = ('blue', 'green', 'white', 'gray')


def prepare(grid):
    """Integer DN after binomial smoothing. Reject incomplete 67 × 67 windows."""
    if min(grid.shape) <= 2*BORDER:
        raise ValueError('Grid smaller than the measurement area')
    valid = np.isfinite(grid)
    mask = np.pad((~valid).astype('i4'), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    n = 2*BORDER + 1
    count = mask[n:, n:] - mask[:-n, n:] - mask[n:, :-n] + mask[:-n, :-n]
    ok = count[::STEP, ::STEP] == 0
    if not ok.any():
        raise ValueError('No complete measurement area')
    # The border excludes all padding. Quantise once, not once per direction.
    a = np.where(valid, grid, 0).astype('f8')
    for axis in (0, 1):
        a = sum(weight*np.roll(a, offset, axis=axis)
                for weight, offset in zip((1, 4, 6, 4, 1), range(-2, 3)))
    return np.rint(a / 256).astype('i2'), ok


def response(image, bearing, pooled=False):
    """Signed contrast in quarter-DN units. A step edge cannot pass on one flank."""
    u = -1j * np.exp(1j*math.radians(bearing))
    h, w = image.shape

    def taps(arm, side):
        total = 0
        for distance in arm:
            point = u * complex(distance, side)
            y, x = round(point.imag), round(point.real)
            total = total + image[BORDER+y:h-BORDER+y:STEP, BORDER+x:w-BORDER+x:STEP]
        return total

    channels = []
    for sign in (-1, 1):
        for start in (8, 20):
            arm = range(sign*start, sign*(start+12), sign*3)
            core = taps(arm, 0)
            for side in (-5, 5):
                channels.append(core - taps(arm, side))
    if pooled:
        # Sensitivity experiment only. Pool by flank and by half-arm.
        groups = []
        for k in (0, 4):
            a, b, d, e = channels[k:k+4]
            groups.extend([(a+b)/2, (d+e)/2, (a+d)/2, (b+e)/2])
        channels = groups
    low, high = np.minimum.reduce(channels), np.maximum.reduce(channels)
    return np.maximum(low, 0) + np.minimum(high, 0)


def search(grid, pooled=False):
    """Return one maximum, never one per angle. Compare maxima on the same lattice."""
    image, ok = prepare(grid)
    signed = {deg: response(image, deg, pooled) for deg in AXES}
    power = {deg: np.where(ok, abs(a), -1) for deg, a in signed.items()}
    best = -1
    controls = np.zeros(len(OFFSETS))
    # For each first axis, only the best permitted partner can change a maximum.
    # This avoids scanning all pairs again for each translation.
    for i in AXES:
        partners = [j for k, j in PAIRS if k == i]
        if not partners:
            continue
        other = np.maximum.reduce([power[j] for j in partners])
        joint = np.minimum(power[i], other)
        val = float(joint.max())
        if val > best:
            best = val
            y, x = np.unravel_index(joint.argmax(), joint.shape)
            j = max(partners, key=lambda a: power[a][y, x])
            pos = complex(BORDER + STEP*x, BORDER + STEP*y)
            axes = [i, j]
            contrasts = [float(signed[a][y, x])/4 for a in axes]
        # Shift complete response maps, never put a seam through a source strip.
        # Samples below the running floor cannot increase any control maximum.
        yy, xx = np.where(power[i] > controls.min())
        if yy.size:
            first = power[i][yy, xx]
            for k, (dy, dx) in enumerate(OFFSETS):
                second = other[(yy+dy) % ok.shape[0], (xx+dx) % ok.shape[1]]
                controls[k] = max(controls[k], np.minimum(first, second).max())
    return pos, dict(axes=axes, angle=min(axes[1]-axes[0], 180-axes[1]+axes[0]),
                     score=best/4, contrasts=contrasts, exceed=int((controls >= best).sum()),
                     shifts=(controls/4).tolist(), centres=int(ok.sum()))


def opposite(grid, point, axes):
    """No new search or recentering in the other look."""
    y, x = int(point.imag), int(point.real)
    patch = grid[y-BORDER:y+BORDER+1, x-BORDER:x+BORDER+1]
    if patch.shape != (2*BORDER+1,)*2 or not np.isfinite(patch).all():
        return None
    image, _ = prepare(patch)
    return min(abs(int(response(image, a)[0, 0])) for a in axes)/4


def grade(score, exceed):
    if score >= LIMIT:
        return 'blue' if exceed == 0 else 'green'
    return 'white' if exceed == 0 else 'gray'


def windows():
    from tools.edge_trial import read_json, sources, bounds
    from tools.beta_lines import IDS
    for r in read_json(ROOT/'atlas/registered.json'):
        yield r['id'], ROOT/'atlas/tiles'/(r['tile']['stem']+'.png'), r['tile'], r.get('comparison')
    for r in read_json(ROOT/'research/compass/windows.json'):
        yield r['id'], MEDIA/(r['id']+'.png'), r, None
    for r in read_json(ROOT/'research/beta/windows.json'):
        yield IDS[r['id']], ROOT/'research/beta'/(r['id']+'.png'), r, None
    for name, path, r in sources():
        yield name, path, {**r, **bounds(r['window']), 'look': 'Left'}, None


def region(key, catalog):
    if key in catalog:
        return {k: catalog[key][k] for k in ('name_de', 'name_en')}
    base, _, side = key.split('-')
    if side == 'external':
        side = 'N' if base == 'PIA00149' else 'S'
    de, en = {'N': ('Nord', 'north'), 'S': ('Süd', 'south'),
              'W': ('West', 'west'), 'E': ('Ost', 'east')}[side]
    return dict(name_de=catalog[base]['name_de']+' · '+de,
                name_en=catalog[base]['name_en']+' · '+en)


def image_path(path, write):
    """Keep the original pixels for detail inspection on Pages. Git reuses identical blobs."""
    if path.parent == MEDIA or path == ROOT/'atlas/tiles/PIA00149-Left.png':
        target = path if path.parent == MEDIA else MEDIA.parent/'maxwell-montes.png'
    else:
        target = MEDIA/'crossings'/path.name
        if write:
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(path, target)
    if path != target and path.read_bytes() != target.read_bytes():
        raise ValueError('Public PNG mismatch: '+str(path))
    return target.relative_to(ROOT/'site').as_posix()


def challenges(grid, pooled=False):
    """Whole 384 px crop search, no supplied centre. Use only its peak."""
    counts = dict(background=0, single=0, tee=0, oblique=0, weak=0, bright=0, dark=0, mixed=0)
    if grid.shape[0] < 440 or grid.shape[1] < 660:
        raise ValueError('Test background too small')
    y, x = np.indices((384, 384))
    for k, bearing in enumerate((0, 14, 33, 47, 62, 74, 81, 87)):
        cx, cy = 192+(k % 3)-1, 192+((k//3) % 3)-1
        point = complex(cx, cy)
        patch = grid[16+64*(k//4):400+64*(k//4), 12+86*(k%4):396+86*(k%4)]
        other = bearing + (87 if k % 2 else 93)

        def stripe(deg, half=False):
            z = (x + 1j*y - point) / (-1j*np.exp(1j*math.radians(deg)))
            return np.exp(-.5*(z.imag/1.5)**2) * (abs(z.real) <= 36) * (z.real >= (0 if half else -36))

        a, b = stripe(bearing), stripe(other)
        shapes = dict(background=0, single=64*a, tee=64*(a + stripe(other, True)),
                      oblique=64*(a + stripe(bearing+48)), weak=22*(a+b),
                      bright=64*(a+b), dark=-64*(a+b), mixed=64*(a-b))
        for label, change in shapes.items():
            trial = np.rint(np.clip(patch + change, 1, 255))
            found, hit = search(trial, pooled)
            if hit['score'] < LIMIT:
                continue
            if label in ('background', 'single', 'tee', 'oblique'):
                counts[label] += 1  # Any mark in a negative crop counts.
            elif abs(found - point) <= 3 and all(
                    min(abs((u-v+90) % 180-90) for v in hit['axes']) <= 6
                    for u in (bearing, other)):
                counts[label] += 1
    return counts


def run(write=False):
    from tools.edge_trial import read_json, load_strip, bounds
    from tools.giza_pilot import metric_grid, location
    from tools.atla_bars import measure
    catalog = {r['id']: r for r in read_json(MEDIA/'ratings.json')['sites']}
    results, details, trials, variant = [], {}, {}, {}
    for key, path, tile, right in windows():
        if tile['look'] != 'Left' or any(abs(tile[k]-v) > 1e-8
                                         for k, v in bounds(tile['window']).items()):
            raise ValueError('Unexpected FMAP registration: '+key)
        pixels = load_strip(path, tile)
        grid = metric_grid(pixels, tile)
        if key == 'PIA00201':
            example, manual = measure(pixels, tile, grid.shape)
        if key in ('PIA00201', 'PIA00205', 'PIA00218', 'PIA00242'):
            trials[key] = challenges(grid)
            variant[key] = challenges(grid, pooled=True)
        h, w = grid.shape
        pos, hit = search(grid)
        lat, lon = location(pos, tile, grid.shape)
        item = dict(id=key, **region(key, catalog), grade=grade(hit['score'], hit['exceed']),
                    lat=float(lat), lon=float(lon), x=round((pos.real+.5)/w, 9),
                    y=round((pos.imag+.5)/h, 9), width=w, height=h,
                    image=image_path(path, write))
        for field in ('axes', 'angle', 'score', 'exceed'):
            item[field] = hit[field]
        record = dict(source=path.relative_to(ROOT).as_posix(), sha256=tile['sha256'],
                      window=tile['window'], centre=[int(pos.real), int(pos.imag)], **hit)
        if right:
            if right['look'] != 'Right' or any(right[k] != tile[k] for k in
                    ('window', 'west', 'east', 'north', 'south')):
                raise ValueError('Unregistered second look')
            other = path.with_name(right['stem']+'.png')
            item['rightImage'] = image_path(other, write)
            item['rightScore'] = opposite(metric_grid(load_strip(other, right), right), pos, hit['axes'])
            record.update(rightSHA256=right['sha256'], rightScore=item['rightScore'])
        details[key] = record
        results.append(item)
        print(key, item['grade'], item['score'], item['exceed'], item.get('rightScore', ''), flush=True)
    results.sort(key=lambda r: (ORDER.index(r['grade']), -r['score'], r['id']))
    return (dict(threshold=LIMIT, controls=len(OFFSETS), sites=results, example=example),
            dict(step=STEP, border=BORDER, threshold=LIMIT, pairs=len(PAIRS),
                 shifts_yx=OFFSETS, windows=details, challenges=trials, pooled=variant, manual=manual))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for path, obj in zip((MEDIA/'crossings.json', REPORT), run(args.write)):
        encoded = json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)+'\n'
        if args.write:
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(encoded, encoding='utf8')
        elif path.read_text(encoding='utf8') != encoded:
            raise SystemExit('Mismatch: '+str(path))
