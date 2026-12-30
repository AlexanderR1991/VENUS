"""Exactly one browse row per usable, reviewed Magellan look, including quiet scenes."""
import json
from collections import Counter, defaultdict
from tools import view_previews, visual_review
from tools.atlas_priority import ROOT, REVIEW, ATLAS, read, encode, fingerprint, TITLES

OUTPUT = ATLAS / 'gallery.json'
INDEX = REVIEW / 'runs/gallery/index.json'
VERSION = 'venus-browse-v1'


def chronology(history, jobs):
    # The grid is spatial. Once a job has appeared, keep its place when a worker
    # returns a lower grid number or a later review revises its evidence.
    old = history.get('oldestFirst', [])
    if len(set(jobs)) != len(jobs) or len(set(old)) != len(old):
        raise ValueError('Duplicate gallery job')
    return [*old, *(j for j in jobs if j not in old)]


def assignments(context, records):
    looks = {kind+':'+p['id']:p['look'] for kind in ('pyramid','finding','visual')
             for p in context[kind]}
    # The historical scene, line, crossing and direction layers use the left look.
    sites = defaultdict(list)
    by_side = defaultdict(list)
    kinds = ['visual','finding','radar','pair','direction','cross','pyramid']
    for key, entry in records.items():
        name = entry['window']
        side = looks.get(key,'Left')
        sites[name].append(key)
        by_side[name,side].append(key)

    def rank(key):
        return list(TITLES).index(records[key]['grade']), kinds.index(key.split(':')[0]), key
    for keys in [*sites.values(), *by_side.values()]:
        keys.sort(key=rank)
    return sites, by_side


def second_reading(measurements, cells, spec):
    """Attach signed supplementary notes to the same pixels, without a second grade."""
    path = ROOT/'research/survey'/(measurements['job']+'-second.json')
    if not path.is_file():
        return {}
    doc = read(path)
    if doc['method'] != spec:
        # Keep previous readings in the archive when the visual protocol changes.
        return {}
    visual_review.validate(doc, [cells[r['id']] for r in measurements['records']],
                           measurements, spec, verify_images=False)
    secondary = {}
    for rec in doc['records']:
        for view in rec['views'].values():
            note = view['observation']
            extra = dict(note=note['note'], source=path.relative_to(ROOT).as_posix())
            if note['status']=='alarm' and view['check']['centreValid']:
                extra.update(point=[note['x'],note['y']], assessment=view['followUp']['assessment'])
            secondary[view['sha256']] = extra
    return secondary


def files(context, priorities, write=False):
    numeric = read(REVIEW/'status.json')
    visual = read(REVIEW/'visual.json')
    runs = {run['job']:run for run in numeric['runs']}
    sources = {run['job']:run['source'] for run in visual['runs']}
    if runs.keys() != sources.keys():
        raise ValueError('Incomplete gallery review')
    order = chronology(read(INDEX) if INDEX.is_file() else {}, list(runs))
    records = priorities['records']
    sites, by_side = assignments(context, records)
    names = {p['id']:{lang:p['name_'+lang] for lang in ('de','en')}
             for p in read(ATLAS/'ratings.json')['sites']}
    alerts = {p['id']:p['image'] for p in context['visual']}
    cells = {w['id']:w for w in map(json.loads,
             (ROOT/'research/survey/windows.jsonl').read_text(encoding='utf-8').splitlines())}
    batches, rows, previews = [], [], []
    for job in reversed(order):
        if job not in runs:
            continue
        measurements = read(ROOT/runs[job]['source'])
        notes = read(ROOT/sources[job])
        if (notes['job'] != job or measurements['job'] != job or
                notes['surveyDigest'] != measurements['payload_sha256']):
            raise ValueError('Stale gallery inputs for '+job)
        secondary = second_reading(measurements, cells, notes["method"])
        start = len(rows)
        for record, annotation in zip(measurements['records'], notes['records'], strict=True):
            win = record['id']
            if win != annotation['id']:
                raise ValueError('Wrong gallery window '+win)
            previews.append(dict(record, job=job))
            box = cells[win]['boundsDeg']
            centre = [round((box['north']+box['south'])/2,5),
                      round((box['east']+box['west'])/2 % 360,5)]
            for side, view in annotation['views'].items():
                sha = record['sha256'][side]
                if not record['views'][side] or sha != view['sha256']:
                    raise ValueError('Mismatched look '+win+' '+side)
                keys = by_side[win,side]
                note = view['observation']
                alarm = note['status'] == 'alarm' and view['check']['centreValid']
                if alarm != (sha[:8] in alerts) or alarm != ('visual:'+sha[:8] in keys):
                    raise ValueError('Unlinked alert '+win+' '+side)
                # A fallback link belongs to the window only. Its grade must never
                # leak onto the other look, which may have no individual marker.
                link = (keys or sites[win] or [None])[0]
                grade = records[keys[0]]['grade'] if keys else None
                row = dict(id=sha[:16], job=job, window=win, side=side, centre=centre,
                           grade=grade, keys=keys, atlas=link, note=note['note'], shape=record['shape'],
                           image=view_previews.path(sha).relative_to(ROOT/'site').as_posix())
                if sha in secondary:
                    row['second'] = secondary[sha]
                if win in names:
                    row['name'] = names[win]
                if alarm:
                    row.update(detail=alerts[sha[:8]], point=[note['x'],note['y']])
                rows.append(row)
        part = rows[start:]
        batches.append(dict(job=job,source=sources[job], windows=len(notes['records']),
                            views=len(part), alerts=sum('detail' in r for r in part)))
    n = visual['summary']
    if (len(rows)!=n['views'] or len(previews)!=n['windows'] or
            len({r['id'] for r in rows})!=len(rows) or
            sum(b['alerts'] for b in batches)!=n['alerts'] or
            {k for r in rows for k in r['keys']}!=set(records)):
        raise ValueError('Gallery coverage differs from verified reviews or atlas')
    hashes = view_previews.ensure(previews, write=write)
    if {s[:16] for s in hashes}!={r['id'] for r in rows}:
        raise ValueError('Preview inventory mismatch')
    counts = Counter(r['grade'] or 'unrated' for r in rows)
    manifest = dict(schema=VERSION, batches=batches, counts=dict(counts),
                    scale=priorities['scale'], rows=rows)
    receipt = dict(schema=VERSION, oldestFirst=order, gallery=fingerprint(manifest),
                   priorities=fingerprint(priorities), previewHashes=fingerprint(hashes),
                   views=len(rows), addedAreaKm2=0)
    return {OUTPUT:encode(manifest), INDEX: json.dumps(receipt,indent=2)+'\n'}
