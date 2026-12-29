"""B078-224: vary only the second lag angle. No refit or new detector."""
from tools import survey_directions as direction
from tools import survey_grid as grid
from tools.edge_trial import load_strip
from tools.pyramid_survey import CACHE
from tools.survey_controls import repeat
from tools.survey_review import method, path_for

JOB = 'B078-224'
OUTPUT = grid.SURVEY/(JOB+'-transfer.json')


def calculate():
    path = path_for(JOB, method())
    data = grid.read(path)
    if data['job'] != JOB or grid.identity(data['records']) != data['payload_sha256']:
        raise ValueError('Different review')
    tests = []
    for row in data['records']:
        if row['shape'] != [768, 1536]:
            raise ValueError('Unexpected field layout')
        images = {}
        for look in grid.LOOKS:
            raw = load_strip(CACHE/(row['id']+'-'+look+'.png'),
                             dict(window=row['window'], sha256=row['sha256'][look]))
            images[look] = direction._resize(raw, 1536)
        for source in grid.LOOKS:
            view = row['views'][source]
            if view is None:
                continue
            other = 'Right' if source == 'Left' else 'Left'
            for hit in view['directions']['hits']:
                name = hit['field']
                x, y = (int(name[1])-1)*384, (ord(name[0])-65)*384
                results = {}
                for look, image in images.items():
                    field = image[y:y+384, x:x+384]
                    values = []
                    if direction._valid(field):
                        for delta in (-3, 0, 3):
                            a, b = hit['angles']
                            shift = dict(angles=[a, (b+delta) % 180], km=hit['km'])
                            values.append(direction.fixed(field, shift))
                    results[look] = (dict(tests=values, stable=all(map(repeat, values)))
                                     if values else None)
                if hit['joint'] != 9 or results[source]['tests'][1]['joint'] != 9:
                    raise ValueError('Original measurement not recovered')
                reverse = results[other]
                if (reverse['tests'][1] if reverse else None) != hit['opposite']:
                    raise ValueError('Opposite measurement changed')
                tests.append(dict(window=row['id'], field=name, source=source,
                                  angles=hit['angles'], km=hit['km'], views=results))
    return dict(job=JOB, review=path.relative_to(grid.ROOT).as_posix(),
                payload_sha256=data['payload_sha256'], secondAngleDeltaDeg=[-3, 0, 3],
                addedAreaKm2=0, records=tests)


if __name__ == '__main__':
    result = calculate()
    if grid.read(OUTPUT) != result:
        raise SystemExit('Angular control differs')
    print(JOB, len(result['records']), 'fixed angular comparisons reproduced')
