"""Post hoc check. Vary local elevations, hold the model water level fixed."""
import argparse
from pathlib import Path
from tools import survey_grid as g
from tools.survey_worker import publish_local

JOB = 'B180-048'
TARGET = Path(__file__).with_suffix('.json')


def counts(values, level):
    if level is None:
        return [0, 0, 0]
    return [sum(h+shift < level for h in values if h is not None) for shift in (-.5, 0, .5)]


def run():
    data = g.read(g.SURVEY / f'{JOB}-water.json')
    values = [v for row in data['heightsM'] for v in row]
    curve = [counts(values, h) for h in data['scale']['levelM']]
    if [v[1] for v in curve] != data['scale']['strips'][JOB]['wet']:
        raise ValueError('Different baseline')
    affected = [i*10 for i, row in enumerate(curve) if row[0] != row[2]]
    return dict(job=JOB, water=g.identity(data), addedAreaKm2=0, stepGELm=10, offsetsM=[-.5, 0, .5],
                centreCounts=curve, affectedGELm=affected,
                limits='Exploratory half-metre shifts of local cell heights at fixed model levels. '
                       'Excluded missing cells. No error model, global volume recalculation or past shoreline.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    result = run()
    if parser.parse_args().write:
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Different sensitivity result')
    print(JOB, result['affectedGELm'], result['centreCounts'][10])
