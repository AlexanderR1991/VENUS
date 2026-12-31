"""An explicit manual stage. Only measurements and the evidence trail are automated."""
import argparse
import json
import math
from pathlib import Path
import re

from tools import survey_review as review
from tools.survey_grid import ROOT, LOOKS, digest, identity, read

RUNS = review.DIR/'runs/visual'
INDEX = review.DIR/'visual.json'
PREVIEWS = ROOT/'site/media/radar/visual'
CACHE = ROOT/'cache/visual'
SCHEMA = 'venus-visual-v1'


def method():
    return dict(schema=SCHEMA, review=identity(review.method()),
                features={p: digest((ROOT/p).read_bytes().replace(b'\r\n', b'\n')) for p in
                          ['tools/visual_sheets.py', 'tools/visual_features.py', 'atlas/gtdr.png',
                           'research/water/scenarios.json', 'research/review/runs/legacy-3361b4008074b2fa.json']})


def path(job, spec):
    return RUNS/f'{job}-{identity(spec)[:16]}.json'


def preview_name(code, spec):
    return code+'-'+identity(spec)[:16]+'.svg'


def coordinates(row, note):
    h, w = row['shape']
    b = row['boundsDeg']
    x, y = round(note['x']*(w-1)/1000), round(note['y']*(h-1)/1000)
    lat = b['north']-(y+.5)/h*(b['north']-b['south'])
    lon = b['west']+(x+.5)/w*(b['east']-b['west'])
    return x, y, round(lat, 6), round(lon % 360, 6) % 360


def entries(data):
    items = sorted(((r['sha256'][k][:8], r, k) for r in data['records'] for k in LOOKS if r['views'][k]),
                   key=lambda item: item[0])
    if len({code for code, _, _ in items}) != len(items):
        raise ValueError('Ambiguous image codes')
    return items


def require(ok, label):
    if not ok:
        raise ValueError('Visual review · '+label)


def prose(s, minimum):
    return isinstance(s, str) and minimum <= len(s.strip()) <= 500 and len(set(s.lower())) >= 10


def check_notes(notes, expected):
    require(set(notes) == set(expected), 'missing or unexpected image notes')
    seen = set()
    for code, n in notes.items():
        require(set(n) == {'x','y','status','note'} and n['status'] in ('normal','alarm'), code)
        require(all(type(n[k]) is int and 0 <= n[k] <= 1000 for k in ('x','y')), code+' position')
        require(prose(n['note'], 40) and n['note'].casefold() not in seen, code+' observation')
        seen.add(n['note'].casefold())


def check_focus(notes, cases):
    require(set(cases) == {c for c, n in notes.items() if n['status'] == 'alarm'}, 'follow up every alert')
    for code, c in cases.items():
        require(set(c) == {'status','assessment','next'} and
                c['status'] in ('open','repeat','alternative','missing') and
                prose(c['assessment'], 35) and prose(c['next'], 18), code+' comparison')


def notes_file(file, follow=False):
    out = {}
    for line in file.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        parts = line.split('\t')
        c = parts[0]
        require(c not in out, 'duplicate '+c)
        if follow:
            _, state, assessment, test = parts
            out[c] = dict(status=state, assessment=assessment, next=test)
        else:
            _, x, y, state, note = parts
            out[c] = dict(x=int(x), y=int(y), status=state, note=note)
    return out


def measure(rows, data, notes, folder):
    from tools.visual_features import evaluate
    from tools.visual_sheets import pair
    records = []
    for row, record in zip(rows, data['records'], strict=True):
        result = evaluate(row, record, notes)
        for k, view in result['views'].items():
            code = record['sha256'][k][:8]
            note = notes[code]
            view.update(sha256=record['sha256'][k], observation=note)
            if note['status'] == 'alarm':
                x, y, _, _ = coordinates(row, note)
                image = pair(record, k, x, y)
                image.save(folder/(code+'.png'))
        records.append(result)
    return records


def validate(doc, rows, data, spec, verify_images=True):
    require(doc['method'] == spec and doc['job'] == data['job'] and
            doc['surveyDigest'] == data['payload_sha256'] and
            doc['digest'] == identity(doc['records']), data['job']+' provenance')
    require(prose(doc['reader'], 10) and doc['mode'] == 'unmarked-overview', 'reader')
    notes, cases = {}, {}
    require(len(rows) == len(doc['records']), 'window count')
    for row, original, rec in zip(rows, data['records'], doc['records'], strict=True):
        key = row['id']
        require(rec['id'] == key and set(rec['views']) ==
                {k for k in LOOKS if original['views'][k]}, key+' looks')
        m = rec['footprint']
        require(m['valid'] == row['validUnion'] and m['shared'] == (row['shared'] or 0)
                and 0 <= m['unknown'] <= m['valid'] and set(m['land']) == {'100','310','500'}
                and 0 <= m['land']['500'] <= m['land']['310'] <= m['land']['100'] <= m['valid']-m['unknown'],
                key+' coverage')
        for field in ('mask','paired'):
            require(re.fullmatch('[012]{288}', m[field]), key+' mask')
        require(all(a >= b for a, b in zip(m['mask'], m['paired'])) and
                bool(m['valid']) == bool(set(m['mask'])-{'0'}) and
                bool(m['shared']) == bool(set(m['paired'])-{'0'}), key+' overlap')
        for k, view in rec['views'].items():
            sha = original['sha256'][k]
            code = sha[:8]
            require(view['sha256'] == sha and code not in notes, key+' hash')
            notes[code] = note = view['observation']
            check = view['check']
            other = 'Right' if k == 'Left' else 'Left'
            require(type(check['centreValid']) is bool and
                    (view['heightM'] is None or type(view['heightM']) is int), code+' context')
            require(len(check['controls']) == len(check['offsetOpposite']) == 8, code+' controls')
            opposite = [check['opposite'], *check['offsetOpposite']]
            require(all(v is None or (type(v) in (float, int) and -1 <= v <= 1)
                        for v in [*opposite, *check['controls']]), code+' correlation')
            if not original['views'][other] or not check['centreValid']:
                require(all(s is None for s in opposite), code+' missing reverse')
            feature = view['texture']
            require(isinstance(feature['patches'], int) and feature['patches'] >= 0, code+' patches')
            for name in ['unusual','maxwell']:
                t = feature[name]
                expected = feature['patches'] > 0 and not (key == 'PIA00149' and name == 'maxwell')
                require((isinstance(t, dict) and bool(t)) if expected else t is None, code+' '+name)
                if t:
                    require(0 <= t['x'] <= row['shape'][1]-384 and 0 <= t['y'] <= row['shape'][0]-384
                            and math.isfinite(t['distance']) and t['distance'] >= 0, code+' texture')
            if note['status'] == 'alarm':
                require('followUp' in view, code+' missing alert detail')
                if not check['centreValid']:
                    # Preserve the frozen alarm and its plate, but never score a no-data pixel.
                    require(original['views'][k]['valid'] < math.prod(row['shape']) and
                            all(s is None for s in check['controls']), code+' inconsistent gap')
                cases[code] = case = view['followUp']
                require((case['status'] == 'missing') == (check['opposite'] is None),
                        code+' inconsistent reverse availability')
                if verify_images:
                    image = PREVIEWS/preview_name(code, spec)
                    require(image.is_file() and digest(image.read_bytes()) == view['imageSHA256'], code+' image')
            else:
                require('followUp' not in view and 'imageSHA256' not in view, code+' spurious alert')
    check_notes(notes, [c for c, _, _ in entries(data)])
    check_focus(notes, cases)


def export(groups):
    spec = method()
    runs, alerts, masks = [], [], {}
    views = patches = paired = 0
    seen = set()
    for job, rows in groups.items():
        p = path(job, spec)
        require(p.is_file(), f'Missing {job}. Run python -m tools.visual_review prepare --id {job}')
        data = read(review.path_for(job, review.method()))
        doc = read(p)
        validate(doc, rows, data, spec)
        src = p.relative_to(ROOT).as_posix()
        runs.append(dict(job=job, source=src, sha256=digest(p.read_bytes())))
        for row, record in zip(rows, doc['records'], strict=True):
            if row['counted']:
                masks[row['id']] = record['footprint']
            for side, v in record['views'].items():
                note = v['observation']['note'].casefold()
                require(note not in seen, 'duplicate observation in '+job)
                seen.add(note)
                views += 1
                patches += v['texture']['patches']
                paired += int(v['check']['opposite'] is not None)
                if 'followUp' not in v or not v['check']['centreValid']:
                    continue
                note = v['observation']
                x, y, lat, lon = coordinates(row, note)
                code = v['sha256'][:8]
                alerts.append(dict(id=code, window=row['id'], look=side, lat=lat, lon=lon,
                                   x=x, y=y, note=note['note'], **v['followUp'],
                                   source=src.removeprefix('research/'), heightM=v['heightM'],
                                   image='media/radar/visual/'+preview_name(code, spec),
                                   opposite=v['check']['opposite']))
    require(len({a['id'] for a in alerts}) == len(alerts), 'duplicate alert ID')
    summary = dict(windows=sum(map(len, groups.values())), views=views, comparisons=paired,
                   alerts=len(alerts), alertWindows=len({a['window'] for a in alerts}),
                   patches=patches, addedAreaKm2=0)
    order = ['repeat','open','missing','alternative']
    return dict(schema=SCHEMA, method=spec, epoch=identity(spec), summary=summary, runs=runs,
                alerts=sorted(alerts, key=lambda a: (order.index(a['status']), a['id'])), masks=masks)


def frozen(data, notes, spec):
    return dict(job=data['job'], survey=data['payload_sha256'], epoch=identity(spec), notes=identity(notes))


def template(folder, name, codes, columns):
    file = folder/name
    if not file.exists():
        file.write_text(''.join(c+'\t'*(columns-1)+'\n' for c in codes), encoding='utf-8')
    print(file.relative_to(ROOT), len(codes), flush=True)


def process(action, job, rows, reader, download):
    from tools.survey_worker import publish_local
    from tools.visual_sheets import sheets, plate
    from PIL import Image
    from tempfile import TemporaryDirectory
    spec = method()
    target = path(job, spec)
    numeric = review.method()
    data = read(review.path_for(job, numeric))
    review.validate(data, job, rows, numeric)
    items = entries(data)
    codes = [c for c, _, _ in items]
    folder = CACHE/identity(spec)[:16]/job
    folder.mkdir(parents=True, exist_ok=True)
    review.restore(rows, download)
    if action == 'prepare':
        sheets(items, folder)
        template(folder, 'notes.tsv', codes, 5)
        return
    first = folder/'first.json'
    if action == 'replay':
        doc = read(target)
        validate(doc, rows, data, spec)
        by_code = {v['sha256'][:8]: v for r in doc['records'] for v in r['views'].values()}
        notes = {c: v['observation'] for c, v in by_code.items()}
        cases = {c: v['followUp'] for c, v in by_code.items() if 'followUp' in v}
        reader = doc['reader']
    else:
        notes = notes_file(folder/'notes.tsv')
        check_notes(notes, codes)
        stamp = frozen(data, notes, spec)
        if action == 'focus' and not first.exists():
            publish_local(stamp, first)
        require(first.exists() and read(first) == stamp, 'first observations or inputs changed')
        if action == 'focus':
            # Only expose scored detail plates after the unmarked observations are frozen.
            from tools import second_look
            from tools.second_scan import render
            spec2 = second_look.method()
            extra = read(second_look.path(job, spec2))
            second_look.validate(extra, data, spec2)
            details = folder/'second-look'/identity(spec2)[:16]
            for old, new in zip(data['records'], extra['records'], strict=True):
                render(old, new, details)
            print('Second look boards:', details, flush=True)
            from tools.point_matrix import report as point_report
            matrix = point_report(data)
            (folder/'point-matrix.json').write_text(json.dumps(matrix, indent=2)+'\n', encoding='utf-8')
            print('Point matrix review:', folder/'point-matrix.json', flush=True)
            from tools.predict import report as forecast
            prediction = forecast(data)
            (folder/'prediction.json').write_text(json.dumps(prediction, allow_nan=False,
                                                  indent=2)+'\n', encoding='utf-8')
            print('Predictions:', folder/'prediction.json', prediction['summary'], flush=True)
            from tools.nested_edges import report as nested_report
            nested = nested_report(data)
            (folder/'nested-edges.json').write_text(json.dumps(nested, allow_nan=False,
                                                   indent=2)+'\n', encoding='utf-8')
            print('Nested edges:', folder/'nested-edges.json',
                  sum(len(v['candidates']) for v in nested['views']), 'candidates', flush=True)
            results = measure(rows, data, notes, folder)
            (folder/'diagnostics.json').write_text(json.dumps(results, ensure_ascii=False,
                                                  allow_nan=False, indent=2)+'\n', encoding='utf-8')
            template(folder, 'follow.tsv', [c for c in codes if notes[c]['status'] == 'alarm'], 4)
            return
        require(prose(reader, 10), 'specify the actual reviewer using --reader')
        cases = notes_file(folder/'follow.tsv', True)
        check_focus(notes, cases)
    # Derive everything again from the rasters, not an edited diagnostics file.
    images = {}
    with TemporaryDirectory() as work:
        records = measure(rows, data, notes, Path(work))
        if action == 'seal':
            require(read(folder/'diagnostics.json') == records, 'changed diagnostics')
        for rec in records:
            for v in rec['views'].values():
                code = v['sha256'][:8]
                if code in cases:
                    png = Path(work)/(code+'.png')
                    if action == 'seal':
                        require(png.read_bytes() == (folder/png.name).read_bytes(), 'changed pair '+code)
                    with Image.open(png) as img:
                        svg = plate(img).encode()
                    images[PREVIEWS/preview_name(code, spec)] = svg
                    v.update(followUp=cases[code], imageSHA256=digest(svg))
    result = dict(job=job, method=spec, reader=reader, mode='unmarked-overview',
                  surveyDigest=data['payload_sha256'], records=records, digest=identity(records))
    require(method() == spec, 'version changed')
    validate(result, rows, data, spec, verify_images=False)
    if target.exists():
        require(read(target) == result, job+' changed evidence')
    if action == 'seal':
        PREVIEWS.mkdir(parents=True, exist_ok=True)
        for file, svg in images.items():
            if not file.exists():
                with file.open('xb') as f:
                    f.write(svg)
    validate(result, rows, data, spec)
    if action == 'seal' and not target.exists():
        publish_local(result, target)
    print(action, job, len(codes), 'views', len(images), 'alerts', result['digest'], flush=True)


def main():
    from tools import survey
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'focus', 'seal', 'replay'])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--id')
    group.add_argument('--all', action='store_true', help='replay every registered batch')
    parser.add_argument('--reader')
    parser.add_argument('--download', action='store_true', help='restore missing source strips')
    args = parser.parse_args()
    batches = survey.batches(survey.products()[0])
    if args.all and args.action != 'replay':
        parser.error('--all is for replay only')
    if args.id and args.id not in batches:
        parser.error('No measured batch '+args.id)
    for job, rows in batches.items():
        if args.all or job == args.id:
            process(args.action, job, rows, args.reader, args.download)


if __name__ == '__main__':
    main()
