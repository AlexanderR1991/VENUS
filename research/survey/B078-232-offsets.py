"""Test the four frozen outlines with B078-224 registration outside the target."""
import argparse
from pathlib import Path
import runpy

import cv2 as cv
import numpy as np

from tools import crater_context, survey_grid as g, survey_stereo, visual_review, visual_sheets
from tools.pyramids import square_pixels
from tools.survey_review import method, path_for
from tools.survey_worker import publish_local

JOB = 'B078-232'
registration = runpy.run_path(str(Path(__file__).with_name('B078-224-offsets.py')))


def contrast(image, points, dx, dy):
    means = []
    for x, y in points:
        u, v = x + dx, y + dy
        if not (3 <= u < image.shape[1]-3 and 3 <= v < image.shape[0]-3):
            return None
        patch = image[v-3:v+4, u-3:u+4]
        if not np.isfinite(patch).all():
            return None
        means.append(round(float(patch.mean()), 4))
    return dict(means=means, minimum=round(min(means[:-1]) - means[-1], 4))


def compare(left, alt, origin, mark, forecast):
    x, y = origin
    points = [(x+u, y+v) for u, v in mark['points']]
    original = contrast(left, points, 0, 0)
    fixed = contrast(alt, points, 0, 0)
    predicted, controls = None, []
    if forecast:
        predicted = contrast(alt, points, forecast['dx'], forecast['dy'])
        controls = [contrast(alt, points, c['dx'], c['dy']) for c in forecast['controls']]
    if original is None or predicted is None or None in controls:
        outcome = 'missing'
    elif (forecast['coherent'] and original['minimum'] > 0 and
          predicted['minimum'] > max([0] + [c['minimum'] for c in controls])):
        outcome = 'pass'
    else:
        outcome = 'fail'
    return dict(opening=mark['open'], left=original, fixed=fixed, predicted=predicted,
                controls=controls, outcome=outcome)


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
    for record, strip, tile in zip(numeric['records'], np.hsplit(raw, 8), proof['records'], strict=True):
        if tile['id'] != record['id'] or g.digest(strip.tobytes()) != tile['sha256']:
            raise ValueError('Window mismatch')
        code = record['sha256']['Left'][:8]
        if code not in alerts:
            continue
        alert = alerts[code]
        if alert['window'] != record['id'] or alert['look'] != 'Left':
            raise ValueError('Mismatched look')
        left = visual_sheets.grid(record, 'Left')
        alt = square_pixels(strip, 1536)
        x, y = alert['x'], alert['y']
        u, v = registration['region'](x, y)
        result = registration['diagnostic'](left, alt, x, y)
        if code in plan['marks']:
            result['arc'] = compare(left, alt, (u, v), plan['marks'][code], result['prediction'])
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
