"""Append-only parallel searches. Offline validation uses only the standard library."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import groupby
import json
import math
import re

from tools.survey_grid import ROOT, LOOKS, digest, identity, read, version

DIR = ROOT/'research/review'
STATUS = DIR/'status.json'
FAMILIES = ('arc', 'dark', 'junction')


def method():
    programs = ['survey_measure', 'survey_transfer', 'survey_shapes', 'survey_directions', 'survey_contours',
                'pyramid_sidelook', 'crossings', 'beta_lines']
    return dict(schema='venus-review-v1', survey=version(), modules={
        name: digest((ROOT/f'tools/{name}.py').read_bytes().replace(b'\r\n', b'\n'))
        for name in programs})


def groups(rows):
    batches = {}
    for row in rows:
        batches.setdefault(row['job'] or 'legacy', []).append(row)
    return batches


def inputs(row):
    return dict(id=row['id'], window=row['window'], shape=row['shape'],
                sha256={k: row['views'][k]['sha256'] for k in LOOKS})


def path_for(job, spec):
    return DIR/'runs'/f'{job}-{identity(spec)[:16]}.json'


def report(job, rows, results, spec):
    records = [dict(inputs(row), views=v) for row, v in zip(rows, results, strict=True)]
    return dict(job=job, method=spec, records=records, payload_sha256=identity(records))


def require(ok, label):
    if not ok:
        raise ValueError('Review mismatch · '+label)


def validate(data, job, rows, spec):
    require(data['method'] == spec and data['job'] == job, job)
    records = data['records']
    require(len(rows) == len(records) and identity(records) == data['payload_sha256'], job)
    for row, record in zip(rows, records, strict=True):
        key = row['id']
        require(inputs(row) == {k: record[k] for k in inputs(row)}, key+' inputs')
        views = record['views']
        require(set(views) == set(LOOKS), key+' views')
        h, w = row['shape']
        for i, look in enumerate(LOOKS):
            v, old = views[look], row['views'][look]
            label = key+' '+look
            if old['state'] in ('no_data', 'not_scanned'):
                require(v is None, label+' missing')
                continue
            require(v and 0 < v['valid'] <= h*w and v['valid'] == old.get('valid', v['valid']), label)
            other = views[LOOKS[1-i]]
            s = v['shapes']
            if old['state'] != 'fixed_only':
                for f in ('standardHits', 'refineHits', 'gridHits', 'moduleHits',
                          'gridCandidates', 'moduleTests', 'proposals'):
                    require(old[f] == s['standardTests' if f == 'proposals' else f], label+' '+f)
                if row['shared'] is not None:
                    for f in ('pairedTests', 'pairPass'):
                        require(old[f] == (s[f] or 0), label+' '+f)
            require((s['pairedTests'] is None) == (other is None), label+' paired coverage')
            r = s['reports']
            require([len(r['standard']), len(r['refine'])+len(r['standard']), len(r['grid']),
                     len(r['modules'])] == [s[k] for k in ('standardHits','refineHits','gridHits','moduleHits')],
                    label+' reports')
            d = v['directions']
            require(0 <= len(d['hits']) <= d['eligible'] <= d['valid'] <= d['fields'], label+' fields')
            require(len({x['field'] for x in d['hits']}) == len(d['hits']), label+' duplicate field')
            for hit in d['hits']:
                controls = hit['neighbours']
                require(len(controls) == d['fields']-1 and hit['field'] not in controls and
                        sum(n is not None for n in controls.values()) == d['valid']-1 and
                        all(n is None or 0 <= n['joint'] <= 9 for n in controls.values()), label+' controls')
                o = hit['opposite']
                require(hit['joint'] == 9 and (o is None or 0 <= o['joint'] <= 9), label+' stability')
            require(set(v['contours']) == set(FAMILIES), label+' channels')
            poses = [*d['hits'], *s['sidelook']['hits'], s['sidelook']['best'], s['best'], s['refineBest']]
            for g in v['contours'].values():
                b = g['best']
                require(g['tested'] >= 0 and (b is None or (g['tested'] and 0 <= b['controls'] <= 8)),
                        label+' controls')
                if b:
                    require(b['opposite'] is None or 0 <= b['opposite'] <= 1, label+' contour')
                poses.append(b)
            for hit in filter(None, poses):
                require(0 <= hit['x'] < w and 0 <= hit['y'] < h and math.isfinite(hit['score'])
                        and (other is not None or hit['opposite'] is None), label+' location or missing look')


def restore(rows, download):
    from tools.survey_measure import location, atlas_paths
    from tools.survey_worker import fetch
    missing = [r for r in rows if any(r['views'][k]['sha256'] and
                                      not location(r['id'], k).exists() for k in LOOKS)]
    if not missing:
        return
    if not download:
        raise FileNotFoundError('Restore cached rasters or use --download for '+missing[0]['id'])
    if any((r['id'], 'Left') in atlas_paths() for r in missing):
        raise FileNotFoundError('Restore missing tracked atlas rasters from Git')

    def strip(r):
        x, y, w, h = r['window']
        return y, h, x
    for _, band in groupby(sorted(missing, key=strip), lambda r: strip(r)[:2]):
        batch = []
        for r in band:
            x, _, width, _ = r['window']
            if batch and (x != end or len(batch) == 8):
                fetch(batch)
                batch = []
            batch.append(dict(id=r['id'], window=r['window']))
            end = x+width
        fetch(batch)


def replay(batches, jobs, download, check=False, repeat=False):
    from tools.survey_transfer import scan
    from tools.survey_worker import publish_local
    spec = method()
    with ProcessPoolExecutor(jobs) as pool:
        for key, rows in batches.items():
            target = path_for(key, spec)
            if check and not target.exists():
                raise FileNotFoundError(target)
            restore(rows, download)
            # A receipt advances the queue, so an interrupted repeat must leave no new file.
            first = None
            for _ in range(2 if repeat else 1):
                data = report(key, rows, pool.map(scan, rows), spec)
                validate(data, key, rows, spec)
                require(spec == method(), 'code changed during run')
                if first is None:
                    first = data
                else:
                    require(first == data, key+' numerical replay')
                print('review', key, len(rows), data['payload_sha256'], flush=True)
            if check or target.exists():
                require(read(target) == data, key+' numerical replay')
            else:
                publish_local(data, target)


def summarise(records):
    totals = Counter(dict(windows=len(records), views=0, pairedTests=0, pairPass=0,
                          strictSide=0, strictBoth=0, nine=0, reverseNine=0,
                          reverseMissing=0, localRepeat=0))
    contours = {k: Counter(dict(tested=0, available=0, positive=0)) for k in FAMILIES}
    histogram = [0]*10
    distinct = set()
    for record in records:
        for v in filter(None, record['views'].values()):
            totals['views'] += 1
            s, d = v['shapes'], v['directions']
            for k in ('standardTests', 'standardHits', 'gridHits', 'refineHits', 'moduleTests',
                      'moduleHits', 'localPoses', 'pairedTests', 'pairPass'):
                totals[k] += s[k] or 0
            totals['sideTests'] += s['sidelook']['tested']
            totals['strictSide'] += len(s['sidelook']['hits'])
            totals['strictBoth'] += sum(bool(r['oppositeStrict']) for r in s['sidelook']['hits'])
            for k in ('fields', 'valid', 'eligible'):
                totals[k] += d[k]
            for hit in d['hits']:
                totals['nine'] += 1
                o = hit['opposite']
                if o is None:
                    totals['reverseMissing'] += 1
                else:
                    if o['joint'] == 9:
                        distinct.add((record['id'], hit['field']))
                    histogram[o['joint']] += 1
                    totals['reverseNine'] += int(o['joint'] == 9)
                totals['localRepeat'] += int(any(n and n['joint'] == 9
                                                  for n in hit['neighbours'].values()))
            for k, g in v['contours'].items():
                contours[k]['tested'] += g['tested']
                b = g['best']
                if b and b['opposite'] is not None:
                    contours[k]['available'] += 1
                    contours[k]['positive'] += int(b['opposite'] > 0)
    return dict(totals, reverseJoint0to9=histogram, contours=contours,
                reverseNineFields=len(distinct))


def lessons():
    events = {}
    for p in sorted((DIR/'lessons').glob('*.json')):
        event = read(p)
        key = event['id']
        require(re.fullmatch(r'[a-z0-9-]+', key) and key == p.stem and key not in events, p.name)
        for k in ('note', 'limit', 'nextTest', 'window', 'channel'):
            require(isinstance(event[k], str) and event[k].strip(), key+' '+k)
        src = event['source']
        require(src.startswith('research/review/runs/') and (ROOT/src).resolve().parent ==
                (DIR/'runs').resolve() and (ROOT/src).is_file(), key+' evidence')
        data = read(ROOT/src)
        require(data['payload_sha256'] == identity(data['records']) and
                any(r['id'] == event['window'] for r in data['records']), key+' version')
        require(event.get('supersedes') is None or event['supersedes'] in events, key+' correction')
        events[key] = event
    return list(events.values())


def questions(record, source, epoch):
    """Emit repeatable follow-ups without changing thresholds or ratings."""
    for look, v in record['views'].items():
        if v is None:
            continue
        def ask(channel, hit, outcome, test):
            seed = [epoch, record['id'], look, channel, hit]
            return dict(id=identity(seed)[:20], window=record['id'], look=look,
                        channel=channel, x=hit['x'], y=hit['y'], result=outcome,
                        nextTest=test, source=source)
        for hit in v['directions']['hits']:
            other = hit['opposite']
            if other is None:
                result, test = 'missing', 'seek-coverage'
            elif other['joint'] == 9:
                result, test = 'persistent', 'transfer-outside-window'
            else:
                result, test = 'weaker', 'check-registration-and-seams'
            yield ask('directions', hit, result, test)
        for family, hits in v['shapes']['reports'].items():
            for hit in hits:
                yield ask(family, hit, 'candidate', 'compare-fixed-pose-and-stereo')
        for hit in v['shapes']['sidelook']['hits']:
            yield ask('sidelook', hit, 'candidate', 'check-bright-slopes')
        for kind, values in v['contours'].items():
            b = values['best']
            if b and b['opposite'] and b['score'] > 0 and b['controls'] >= 4 and b['score'] > b['control_max']:
                yield ask(kind, b, 'exploratory', 'match-local-roughness')


def index(batches):
    spec = method()
    runs, all_records, follow = [], [], []
    epoch = identity(spec)
    for job, rows in batches.items():
        path = path_for(job, spec)
        if not path.exists():
            raise ValueError(f'Missing review for {job}. Run python -m tools.survey review --id {job}')
        data = read(path)
        validate(data, job, rows, spec)
        all_records.extend(data['records'])
        for record in data['records']:
            follow.extend(questions(record, path.relative_to(ROOT).as_posix(), epoch))
        runs.append(dict(job=job, source=path.relative_to(ROOT).as_posix(),
                         digest=data['payload_sha256'], summary=summarise(data['records'])))
    active = {r['source'] for r in runs}
    archive = sorted(p.relative_to(ROOT).as_posix() for p in (DIR/'runs').glob('*.json')
                     if p.relative_to(ROOT).as_posix() not in active)
    queue = ''.join(json.dumps(q, separators=(',', ':'))+'\n' for q in follow)
    result = dict(schema=spec['schema'], epoch=epoch, method=spec,
                  questions='research/review/questions.jsonl', questionCount=len(follow),
                  questionsSHA256=digest(queue.encode()),
                  protocol='research/review/protocol.md', examples='research/review/README.md',
                  coverage='research/survey/windows.jsonl', addedAreaKm2=0,
                  summary=summarise(all_records), runs=runs, archive=archive, lessons=lessons())
    from tools import visual_review as visual
    pictures = visual.export(batches)
    content = json.dumps(pictures, ensure_ascii=False, allow_nan=False, separators=(',', ':'))+'\n'
    result['visual'] = dict(epoch=pictures['epoch'], summary=pictures['summary'],
                            index=visual.INDEX.relative_to(ROOT).as_posix(), sha256=digest(content.encode()))
    return {visual.INDEX: content,
            STATUS: json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)+'\n',
            DIR/'questions.jsonl': queue}
