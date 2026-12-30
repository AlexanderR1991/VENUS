"""Fixed visual probes in StereoLook, with explicit mask support for each mark."""
import argparse
from pathlib import Path
import runpy

import cv2 as cv
import numpy as np

from tools import crater_context, survey_grid as g, survey_stereo, visual_review, visual_sheets
from tools.pyramids import square_pixels
from tools.survey_review import method, path_for
from tools.survey_worker import publish_local

JOB = 'B079-000'
prior = runpy.run_path(str(Path(__file__).with_name('B078-240-offsets.py')))


def sectors(img, x, y, plan, statistic=np.mean):
    """Fixed integer sample centres. Clockwise from image right, intervals [a,b)."""
    radii = plan['radiiPx']
    inner, outer = radii['outerInclusive']
    lo, hi = radii['rimInclusive']
    n = plan['sectors']
    limit = int(np.ceil(outer))
    if min(x, y, img.shape[0]-1-y, img.shape[1]-1-x) < limit:
        return None
    patch = img[y-limit:y+limit+1, x-limit:x+limit+1].astype(float)
    if not np.isfinite(patch).all():
        return None
    v, u = np.mgrid[-limit:limit+1, -limit:limit+1]
    d = u*u + v*v
    core = statistic(patch[d <= radii['coreMax']**2])
    rim = (lo**2 <= d) & (d <= hi**2)
    background = (inner**2 <= d) & (d <= outer**2)
    phase = np.arctan2(v, u) * n / (2*np.pi)
    rotations = []
    for turn in plan['turns']:
        # Snap exact diagonal/radial boundaries before taking the half-open bin.
        index = np.floor(np.round(phase-turn, 12)).astype(int) % n
        parts = []
        for k in range(n):
            bright = patch[rim & (index == k)]
            ref = patch[background & (index == k)]
            if not len(bright) or not len(ref):
                raise ValueError('Empty sector')
            a, b = statistic(bright), statistic(ref)
            parts.append(dict(rim=round(float(a), 5), outer=round(float(b), 5),
                              above=bool(a > max(core, b))))
        rotations.append(dict(turn=turn, count=sum(a['above'] for a in parts), sectors=parts))
    return dict(x=x, y=y, core=round(float(core), 5), rotations=rotations,
                minimum=min(r['count'] for r in rotations))


def compare(img, x, y, plan, statistic=np.mean):
    main = sectors(img, x, y, plan, statistic)
    step = plan['stepPx']
    checks = [sectors(img, x+dx, y+dy, plan, statistic)
              for dy in (-step, 0, step) for dx in (-step, 0, step) if dx or dy]
    if main is None or None in checks:
        result = 'missing'
    elif main['minimum'] >= plan['required'] and all(main['minimum'] > c['minimum'] for c in checks):
        result = 'pass'
    else:
        result = 'fail'
    return dict(centre=main, controls=checks, outcome=result)


def run(job=JOB):
    cv.setNumThreads(1)
    plan = g.read(g.SURVEY/(job+'-arcs.json'))
    numeric = g.read(path_for(job, method()))
    source = visual_review.path(job, visual_review.method())
    visual = g.read(source)
    proof = g.read(g.SURVEY/(job+'-stereo.json'))
    tiles = g.windows(job)
    if (not proof['job'] == plan['job'] == visual['job'] == numeric['job'] == job or
            not proof['review'] == numeric['payload_sha256'] == visual['surveyDigest'] == g.identity(numeric['records']) or
            proof['window'] != survey_stereo.stereo_extent(tiles)):
        raise ValueError('Different source data')
    raw = survey_stereo.stereolook(job, proof['window'], False)
    if g.digest(raw.tobytes()) != proof['sha256']:
        raise ValueError('Different stereo download')
    catalogue = crater_context.catalogue()
    alerts = {r['id']: r for r in g.read(g.ROOT/'research/review/visual.json')['alerts']
              if r['source'].endswith('/'+source.name)}
    if (alerts.keys() != plan['marks'].keys() | plan['excluded'].keys() or
            plan['marks'].keys() & plan['excluded'].keys()):
        raise ValueError('Review coverage differs from plan')
    results, images = {}, {}
    strips = survey_stereo.stereo_tiles(raw, tiles)
    for record, strip, tile in zip(numeric['records'], strips, proof['records'], strict=True):
        if tile['id'] != record['id'] or g.digest(strip.tobytes()) != tile['sha256']:
            raise ValueError('Window mismatch')
        alt = square_pixels(strip, record['shape'][1])
        for look, view in record['views'].items():
            code = record['sha256'][look][:8]
            if not view or code not in alerts:
                continue
            alert = alerts[code]
            if alert['window'] != record['id'] or alert['look'] != look:
                raise ValueError('Mismatched look')
            own = visual_sheets.grid(record, look)
            x, y = alert['x'], alert['y']
            reg = prior['registration']
            u, v = reg['region'](x, y, own.shape[1])
            evidence = reg['diagnostic'](own, alt, x, y)
            evidence['stereo65'] = prior['centre_coverage'](alt, x, y)
            if code in plan['marks']:
                i, j = plan['marks'][code]['centre']
                if not (0 <= i < 300 and 0 <= j < 300):
                    raise ValueError('Mark outside detail')
                evidence['ring'] = dict(left=compare(own, u+i, v+j, plan),
                                        stereo=compare(alt, u+i, v+j, plan))
            if evidence['valid']:
                name = f'media/radar/{job}-{code}.svg'
                crops = [a[v:v+300, u:u+300] for a in (own, alt)]
                plate = visual_sheets.plate(visual_sheets.overview(np.hstack(crops), 1))
                images[name] = plate.replace('Sichtprüfung / Gegenblick', look+' / Stereo')
                evidence['image'] = name
            results[code] = dict(window=record['id'], look=look, origin=[u, v],
                                 craters=crater_context.nearby(alert['lat'], alert['lon'], catalogue, extent=16),
                                 **evidence)
    if results.keys() != alerts.keys():
        raise ValueError('Incomplete controls')
    return dict(job=job, stereo=proof['sha256'], visual=visual['digest'], plan=g.identity(plan),
                addedAreaKm2=0, records=results), images


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    results, images = run()
    output = g.SURVEY/(JOB+'-offsets.json')
    if write:
        publish_local(results, output)
    elif results != g.read(output):
        raise SystemExit('Offset evidence differs')
    for file, svg in images.items():
        path = g.ROOT/'site'/file
        if write:
            with path.open('x') as stream:
                stream.write(svg)
        elif path.read_text() != svg:
            raise SystemExit('Different preview '+file)
    print(JOB, g.identity(results), len(images), 'stereo comparisons')
