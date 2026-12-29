"""Offline diagnostic: can one family of stripes pass a stored pair of shifts?"""
import argparse
import json

import numpy as np

from tools import survey_directions as directions
from tools.survey_grid import ROOT, identity, read

DX = .075  # km per pixel on the direction grid


def stripe(hit):
    """Fit one cycle along both lags, reversing the second for an obtuse angle."""
    angles, km = hit['angles'], hit['km']
    if (len(angles) != 2 or len(km) != 2 or angles[0] == angles[1] or
            any(type(a) is not int or a not in directions.ANGLES for a in angles) or
            any(not np.isfinite(d) or round(d/DX) not in directions.STEPS or
                abs(round(d/DX)*DX-d) > 1e-9 for d in km)):
        raise ValueError('Expected two distinct directions and valid raster lags')
    a = np.radians(angles)
    lags = np.array(km)[:, None] * np.column_stack((-np.cos(a), np.sin(a)))
    if lags[0] @ lags[1] < 0:
        lags[1] *= -1
    q = np.linalg.solve(lags, [1., 1.])
    y, x = np.indices((directions.N, directions.N))
    field = 128 + 10*np.sin(2*np.pi*DX*(q[0]*y + q[1]*x))
    return field, float(1/np.linalg.norm(q))


def passed(result):
    return result['joint'] == 9 and result['full'] and result['alternate']


def diagnose(hit):
    """A missing opposite look, a measured failure and an invalid lag are distinct."""
    if hit['opposite'] is None:
        return dict(status='missing_opposite', synthetic=None)
    if not passed(hit['opposite']):
        return dict(status='opposite_failed', synthetic=None)
    try:
        field, spacing = stripe(hit)
    except ValueError as exc:
        return dict(status='not_evaluable', reason=str(exc), synthetic=None)
    result = directions.fixed(field, hit)
    return dict(status='tested', spacingKm=spacing, synthetic=result, passed=passed(result))


def report(window_id=None):
    status = read(ROOT/'research/review/status.json')
    windows, pairs = set(), []
    for run in status['runs']:
        data = read(ROOT/run['source'])
        if data['method'] != status['method'] or identity(data['records']) != run['digest']:
            raise ValueError('Unexpected review receipt: '+run['source'])
        for record in data['records']:
            key = record['id']
            if window_id is not None and key != window_id:
                continue
            windows.add(key)
            for look, view in record['views'].items():
                if view is None:
                    continue
                for hit in view['directions']['hits']:
                    if hit['joint'] == 9:
                        pairs.append(dict(id=key, field=hit['field'], look=look,
                                          angles=hit['angles'], km=hit['km'], opposite=hit['opposite'],
                                          source=run['source'], **diagnose(hit)))
    if window_id is not None and not windows:
        raise ValueError('Unknown reviewed window: '+window_id)
    selected = [p for p in pairs if p['status'] in ('tested', 'not_evaluable')]
    missing = sum(p['status'] == 'missing_opposite' for p in pairs)
    tested = sum(p['status'] == 'tested' for p in selected)
    summary = dict(windows=len(windows), preselected=len(pairs), oppositeAvailable=len(pairs)-missing,
                   oppositeMissing=missing, notSelected=len(pairs)-missing-len(selected),
                   selected=len(selected), fields=len({(p['id'], p['field']) for p in selected}),
                   untestable=len(selected)-tested, tested=tested,
                   passed=sum(p.get('passed', False) for p in selected))
    return dict(epoch=status['epoch'], summary=summary, pairs=pairs,
                selection='Stored 9/9 pairs with 9/9 and both full-field filters in the opposite look.',
                limit='One tailored sinusoid per fixed pair. Crops overlap. No terrain inference or false-positive rate.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--id', help='Reviewed window, e.g. A27')
    try:
        print(json.dumps(report(parser.parse_args().id), indent=2, allow_nan=False))
    except ValueError as error:
        parser.error(str(error))
