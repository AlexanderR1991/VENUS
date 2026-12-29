"""Use the frozen arc labels, including two new points along the rim."""
import argparse
from pathlib import Path
import runpy

import cv2 as cv
import numpy as np

from tools import crater_context, survey_grid as g, survey_stereo, visual_review, visual_sheets
from tools.pyramids import square_pixels
from tools.survey_review import method, path_for
from tools.survey_worker import publish_local

JOB = 'B078-240'
previous = runpy.run_path(str(Path(__file__).with_name('B078-232-offsets.py')))
registration = previous['registration']


def arc_checks(left, stereo, origin, mark, forecast):
    points = mark['points']
    if (len(points) != 6 or len({tuple(p) for p in points}) != 6
            or any(not 3 <= coord <= 296 for p in points for coord in p)):
        raise ValueError('Need two tips, one rim point, two intermediate points and an interior patch')
    short = dict(mark, points=points[:3]+[points[-1]])
    compare = previous['compare']
    return dict(three=compare(left, stereo, origin, short, forecast),
                five=compare(left, stereo, origin, mark, forecast))


def centre_coverage(stereo, x, y):
    """Report the original 65-pixel sample support without recentering or infilling."""
    h, w = stereo.shape
    if not (32 <= x < w-32 and 32 <= y < h-32):
        return None
    good = np.isfinite(stereo[y-32:y+33, x-32:x+33])
    missing = int(good.size - good.sum())
    # Store sparse gaps explicitly, without enumerating whole missing looks.
    gaps = [[x-32+int(i), y-32+int(j)] for j, i in np.argwhere(~good)] if missing <= 8 else None
    return dict(valid=int(good.sum()), missing=missing, gaps=gaps)


def run():
    cv.setNumThreads(1)
    plan = g.read(g.SURVEY/(JOB+'-arcs.json'))
    proof = g.read(g.SURVEY/(JOB+'-stereo.json'))
    raw = survey_stereo.stereolook(JOB, proof['window'], False)
    numeric = g.read(path_for(JOB, method()))
    source = visual_review.path(JOB, visual_review.method())
    visual = g.read(source)
    if (g.digest(raw.tobytes()) != proof['sha256'] or
            not proof['review'] == numeric['payload_sha256'] == g.identity(numeric['records'])):
        raise ValueError('Different source data')
    catalogue = crater_context.catalogue()
    alerts = {r['id']:r for r in g.read(g.ROOT/'research/review/visual.json')['alerts']
              if r['source'].endswith('/'+source.name)}
    if alerts.keys() != plan['marks'].keys() | plan['excluded'].keys():
        raise ValueError('Review coverage differs from plan')
    results, images = {}, {}
    strips = survey_stereo.stereo_tiles(raw, g.windows(JOB))
    for record, strip, tile in zip(numeric['records'], strips, proof['records'], strict=True):
        if tile['id'] != record['id'] or g.digest(strip.tobytes()) != tile['sha256']:
            raise ValueError('Window mismatch')
        code = record['sha256']['Left'][:8]
        if code not in alerts:
            continue
        alert = alerts[code]
        if alert['window'] != record['id'] or alert['look'] != 'Left':
            raise ValueError('Mismatched look')
        left = visual_sheets.grid(record, 'Left')
        alt = square_pixels(strip, left.shape[1])
        x, y = alert['x'], alert['y']
        u, v = registration['region'](x, y, left.shape[1])
        result = registration['diagnostic'](left, alt, x, y)
        result['stereo65'] = centre_coverage(alt, x, y)
        if code in plan['marks']:
            result['arc'] = arc_checks(left, alt, (u, v), plan['marks'][code], result['prediction'])
        if result['valid'] > 0:
            filename = f"media/radar/{JOB}-{record['id'][-3:]}.svg"
            crops = [a[v:v+300, u:u+300] for a in (left, alt)]
            image = visual_sheets.overview(np.hstack(crops), 1)
            images[filename] = visual_sheets.plate(image).replace('Sichtprüfung / Gegenblick', 'Linksblick / Stereo')
            result['image'] = filename
        results[code] = dict(window=record['id'], origin=[u, v],
                             craters=crater_context.nearby(alert['lat'], alert['lon'], catalogue, extent=16),
                             **result)
    if results.keys() != alerts.keys():
        raise ValueError('Incomplete controls')
    return dict(job=JOB, stereo=proof['sha256'], visual=visual['digest'], plan=g.identity(plan),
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
