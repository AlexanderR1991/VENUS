"""Append-only detail passes. Reading the checked index needs only the standard library."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import math

from tools import survey_review as review
from tools.survey_grid import LOOKS, ROOT, digest, identity, read

DIR = review.DIR/'runs/second'
INDEX = review.DIR/'second-look.json'
GALLERY = ROOT/'site/media/radar/second-look.json'
GUIDE = 'research/review/second-look.md'


def method():
    return dict(schema='venus-second-look-v1', review=identity(review.method()),
                inputs={p: digest((ROOT/p).read_bytes().replace(b'\r\n', b'\n')) for p in
                        ('tools/second_scan.py', 'tools/direction_details.py',
                         'tools/visual_features.py', 'atlas/registered.json')})


def path(job, spec):
    return DIR/f'{job}-{identity(spec)[:16]}.json'


def pending(keys):
    spec = method()
    return [job for job in keys if not path(job, spec).is_file()]


def command(key):
    return f'python -m tools.second_look --id {key} --jobs 2 --download --repeat'


def report(job, spec, original, records):
    return dict(job=job, method=spec, source=original['payload_sha256'],
                records=records, digest=identity(records))


def require(ok, label):
    if not ok:
        raise ValueError('Second look mismatch: '+label)


def score(v):
    return type(v) in (float, int) and math.isfinite(v) and v >= 0


def validate_view(view, prior, other, w, h, label):
    old = prior['directions']
    require(0 <= old['valid'] == view['originalValid'] <= view['valid'] <= view['tested']
            and view['tested'] >= old['fields'], label+' coverage')
    baseline = {hit['field']: hit for hit in old['hits']}
    seen = set()
    for hit in view['items']:
        x, y, kind = hit['x'], hit['y'], hit['kind']
        rare = kind == 'unusual'
        key = (x, y, rare)
        require(key not in seen and type(x) is int and type(y) is int and
                0 <= x <= w-384 and 0 <= y <= h-384, label+' field')
        seen.add(key)
        local = hit['detail']
        require(local['size'] == 48 and all(type(local[k]) is int and local[k] in range(0, 337, 24)
                for k in ('x', 'y')) and score(local['score']), label+' focus')
        back = local['opposite'] is not None
        require(not back or (other is not None and score(local['opposite'])), label+' coverage')
        offsets = [(u, v) for v in (-48, 0, 48) for u in (-48, 0, 48) if u or v]
        for name in ('controls', 'offsetOpposite'):
            require(len(local[name]) == 8, label+' controls')
            for (dx, dy), value in zip(offsets, local[name]):
                possible = ((name == 'controls' or back) and 0 <= local['x']+dx <= 336
                            and 0 <= local['y']+dy <= 336)
                require(score(value) if possible else value is None, label+' control offset')
        if rare:
            require(score(hit['distance']) and 'joint' not in hit, label+' texture')
            continue
        a, b = hit['angles']
        require(hit['joint'] == 9 and all(k in range(0, 180, 3) and abs((k+45)%90-45) > 6 for k in (a, b))
                and 35 <= abs(a-b) <= 145 and len(hit['km']) == 2 and
                all(1.5 < d < 6 and math.isclose(d, .075*round(d/.075)) for d in hit['km'])
                and score(hit['score']), label+' geometry')
        opposite = hit['opposite']
        require(back == (opposite is not None) and (not back or
                (type(opposite['joint']) is int and 0 <= opposite['joint'] <= 9 and
                 all(type(opposite[k]) is bool for k in ('full', 'alternate')))), label+' opposite')
        if x % 384 or y % 384:
            require(kind == 'offset', label+' offset')
        else:
            field = chr(65+y//384)+str(1+x//384)
            if field in baseline:
                saved = baseline.pop(field)
                require(kind == 'baseline' and all(hit[k] == saved[k] for k in
                        ('angles', 'km', 'joint', 'score', 'opposite')), label+' baseline')
            else:
                require(kind == 'recovered', label+' recovered')
    require(not baseline and sum(k[2] for k in seen) == int(view['valid'] > 0) and
            sum(not k[2] for k in seen) <= view['valid'], label+' missing or extra fields')


def validate(doc, data, spec):
    job = data['job']
    require(doc['method'] == spec and doc['job'] == job and doc['source'] == data['payload_sha256']
            and identity(doc['records']) == doc['digest'], job+' provenance')
    for prior, record in zip(data['records'], doc['records'], strict=True):
        require(prior['id'] == record['id'] and
                {k for k in LOOKS if prior['views'][k]} == set(record['views']), job+' views')
        h, w = prior['shape']
        for k, view in record['views'].items():
            validate_view(view, prior['views'][k], prior['views'][LOOKS[1-LOOKS.index(k)]],
                          1536 if abs(w-1536) <= 1 else w, h, record['id']+' '+k)


def replay(batches, jobs, download, check=False, repeat=False, boards=False):
    from tools.second_scan import measure, render
    from tools.survey_worker import publish_local
    spec = method()
    with ProcessPoolExecutor(jobs) as pool:
        for key, rows in batches.items():
            dest = path(key, spec)
            if check and not dest.exists():
                raise FileNotFoundError(dest)
            data = read(review.path_for(key, review.method()))
            review.validate(data, key, rows, review.method())
            review.restore(rows, download)
            first = None
            for _ in range(2 if repeat else 1):
                doc = report(key, spec, data, list(pool.map(measure, data['records'])))
                validate(doc, data, spec)
                require(spec == method(), 'method changed during run')
                if first is None:
                    first = doc
                else:
                    require(first == doc, key+' replay')
                print('second', key, len(rows), doc['digest'], flush=True)
            # The queue treats a receipt as complete. Keep it private until all passes agree.
            if check or dest.exists():
                require(read(dest) == doc, key+' replay')
            else:
                publish_local(doc, dest)
            if boards:
                folder = ROOT/'cache/second-look'/dest.stem
                for old, new in zip(data['records'], doc['records'], strict=True):
                    render(old, new, folder)
                print(folder, flush=True)


def index(batches):
    spec = method()
    items, runs = [], []
    counts = Counter()
    for job in batches:
        p = path(job, spec)
        if not p.is_file():
            raise ValueError('Missing second look. Run '+command(job))
        doc = read(p)
        original = read(review.path_for(job, review.method()))
        validate(doc, original, spec)
        runs.append(dict(job=job, source=p.relative_to(ROOT).as_posix(), digest=doc['digest']))
        for rec, prev in zip(doc['records'], original['records'], strict=True):
            counts['windows'] += 1
            h, w = prev['shape']
            for side, v in rec['views'].items():
                counts['views'] += 1
                counts.update({k:v[k] for k in ('tested', 'valid', 'originalValid')})
                for item in v['items']:
                    kind = item['kind']
                    counts[kind] += 1
                    reverse = item.get('opposite')
                    if kind != 'unusual':
                        counts['stable'] += 1
                        if reverse is None:
                            counts['missing'] += 1
                        elif reverse['joint'] == 9:
                            counts['bothNine'] += 1
                            if reverse['full'] and reverse['alternate']:
                                counts['bothFilters'] += 1
                    focus = [item[k]+item['detail'][k]+24 for k in ('x', 'y')]
                    items.append(dict(id=rec['id'], look=side, x=item['x'], y=item['y'],
                                      w=1536 if abs(w-1536)<=1 else w, h=h, kind=kind,
                                      angles=item.get('angles'), km=item.get('km'),
                                      reverse=reverse['joint'] if reverse else None,
                                      focus=focus, distance=item.get('distance')))
    summary = {k:counts[k] for k in ('windows', 'views', 'tested', 'valid', 'originalValid', 'stable',
                                    'baseline', 'recovered', 'offset', 'missing', 'bothNine', 'bothFilters', 'unusual')}
    summary.update(extra=counts['recovered']+counts['offset'], addedAreaKm2=0)
    gallery = dict(epoch=identity(spec), summary=summary, items=items)
    status = dict(method=spec, epoch=identity(spec), protocol=GUIDE, summary=summary,
                  gallery=GALLERY.relative_to(ROOT).as_posix(), runs=runs)
    return {INDEX: json.dumps(status, indent=2)+'\n',
            GALLERY: json.dumps(gallery, separators=(',', ':'), allow_nan=False)+'\n'}


def main():
    from tools import survey
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--all', action='store_true')
    target.add_argument('--id')
    parser.add_argument('--jobs', type=int, default=2, choices=range(1, 5))
    for flag in ('download', 'check', 'repeat', 'boards'):
        parser.add_argument('--'+flag, action='store_true')
    args = parser.parse_args()
    groups = survey.batches(survey.products()[0])
    if not args.all and args.id not in groups:
        parser.error('Unknown job')
    replay(groups if args.all else {args.id:groups[args.id]}, args.jobs, args.download,
           args.check, args.repeat or not args.check, args.boards)


if __name__ == '__main__':
    main()
