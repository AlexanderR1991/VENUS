"""Reconcile evidence, select one repeatable job, or rebuild the portable AI index."""
import argparse
from collections import Counter
import json
import math
import sqlite3
import time
import uuid

from tools import second_look as second
from tools import survey_review as review
from tools import visual_review as visual
from tools.survey_grid import (GRID, GROUP, HEIGHT, LOOKS, METHODS, ROOT, ROW, SURVEY, WIDTH,
                               digest, identity, jobs, read, receipt, status, validate,
                               version, windows)
from tools.scan_progress import THRESHOLDS
from tools.scan_footprints import extent

PAIRED = ROOT/'research/paired'
BASE = 'pyramid-grid-v1'
PREFIX = 'grid-v1'
LEGACY = ('tellus', 'artemis', 'tellus-north')
ATLAS = ROOT/'site/media/radar'
MATRIX = SURVEY/'windows.jsonl'
STATUS = SURVEY/'status.json'
LOCKS = ROOT/'cache/venus-jobs.sqlite3'
START = 'B078-168'


def unique(records):
    out = {r['id']: r for r in records}
    if len(out) != len(records):
        raise ValueError('Duplicate identifier')
    return out


def overlaps(a, b):
    x, y, w, h = a
    u, v, s, t = b
    return x < u+s and u < x+w and y < v+t and v < y+h


def payloads(ver):
    current, earlier = {}, []
    for path in sorted((SURVEY/'runs').glob('*.json')):
        obj = read(path)
        key = obj['job']
        if path != receipt(key, obj['version']):
            raise ValueError('Result in wrong slot')
        if obj['version'] != ver:
            earlier.append(path.relative_to(ROOT).as_posix())
            continue
        validate(obj, ver)
        if key in current:
            raise ValueError('Job completed twice')
        current[key] = obj
    return current, earlier


def next_jobs(done, slot=0, total=1):
    """Stable partitions. Never shard a shrinking backlog by its current row number."""
    if not 0 <= slot < total <= 65536:
        raise ValueError('Expected 0 <= slot < workers <= 65536')
    order = list(jobs())
    pivot = next(i for i, j in enumerate(order) if j[0] == START)
    for i, (key, n) in enumerate(order[pivot:]+order[:pivot]):
        if i % total == slot and key not in done:
            yield key


def task(key, ver):
    return dict(job=key, epoch=identity(ver), windows=windows(key),
                reviewEpoch=identity(review.method()), rules='AGENTS.md',
                secondLookEpoch=identity(second.method()), detailGuide=second.GUIDE,
                visualEpoch=identity(visual.method()), prepare=prepare(key),
                run=f'python -m tools.survey work --id {key} --download --jobs 2',
                check=f'python -m tools.survey review --id {key} --check --jobs 2',
                validate='python -m tools.survey check')


def reserve(keys, epoch, db=LOCKS, ttl=7200):
    """One local writer at a time. Expiry recovers from interrupted workers."""
    db.parent.mkdir(exist_ok=True, parents=True)
    conn = sqlite3.connect(db, timeout=30)
    try:
        conn.execute('CREATE TABLE IF NOT EXISTS leases (slot TEXT PRIMARY KEY, token TEXT, expiry REAL)')
        conn.execute('BEGIN IMMEDIATE')
        now = time.time()
        conn.execute('DELETE FROM leases WHERE expiry <= ?', (now,))
        for key in keys:
            name, token = epoch+'/'+key, uuid.uuid4().hex
            if conn.execute('INSERT OR IGNORE INTO leases VALUES(?,?,?)', (name, token, now+ttl)).rowcount:
                conn.commit()
                return key, token
        conn.commit()
        return None
    finally:
        conn.close()


def release(key, token, epoch, db=LOCKS):
    with sqlite3.connect(db, timeout=30) as conn:
        conn.execute('DELETE FROM leases WHERE slot=? AND token=?', (epoch+'/'+key, token))
    conn.close()


def examine(raw, tile, refined, modules, links, job=None):
    """One record per window. Null scores are missing observations, never zero."""
    counts, key = {}, raw['id']
    paired = 'Left' in raw
    for side in LOOKS:
        if not paired and side == 'Right':
            counts[side] = dict(state='fixed_only' if raw['opposite_sha256'] else 'not_scanned',
                                sha256=raw['opposite_sha256'])
            continue
        c = raw[side]['counts'] if paired else raw['counts']
        m = modules[side]
        hits = refined['reports'][side] if paired else refined['reports']
        counts[side] = dict(state=status(c['valid'], c['pixels']), sha256=tile[side],
                            valid=c['valid'], proposals=c['pyramid']['tested'],
                            gridCandidates=c['grid']['proposals'], gridHits=c['grid']['retained'],
                            standardHits=c['pyramid']['retained'],
                            pairedTests=c.get('paired', {}).get('tested', 0),
                            pairPass=c.get('paired', {}).get('passed', 0),
                            refineHits=len(hits), refineConfirmed=sum(
                                r['joint'] is not None and r['joint'] >= .65 for r in hits),
                            moduleTests=m['pairs'], moduleHits=len(m['hits']),
                            moduleConfirmed=sum(bool(r.get('opposite') and r['opposite']['passed'])
                                                for r in m['hits']))
    shared = raw.get('shared_pixels')
    return dict(id=key, job=job, window=tile['window'], shape=raw['shape'], views=counts,
                shared=shared, validUnion=sum(c.get('valid', 0) for c in counts.values())-(shared or 0),
                localPoses=refined['counts']['poses'], evidence=dict(zip(METHODS, links, strict=True)))


def legacy():
    module_path = 'research/survey/module-replay.json'
    single_path = 'research/survey/single-replay.json'
    first = 'research/structure/modules.json'
    module = unique(read(ROOT/module_path)['records'])
    singles = unique(read(ROOT/single_path)['records'])
    atlas = unique(read(ROOT/first)['windows'])
    local = 'research/refine/paired.json'
    north = 'research/structure/north-results.json'
    refine = unique(read(ROOT/local)['records'] + read(ROOT/north)['records'])
    layer = 'research/layers/run.json'
    for raw in read(ROOT/layer)['scenes']:
        if raw.get('window') is None:
            continue
        key = raw['id']
        s = singles.pop(key)
        if any(s[f] != raw[f] for f in ('shape', 'sha256', 'window', 'opposite_sha256')):
            raise ValueError('Inconsistent primary: '+key)
        m = s['modules'] if s['modules'] is not None else atlas.pop(key)
        if m.get('sha256', s['sha256']) != s['sha256']:
            raise ValueError('Different module input')
        tile = dict(window=s['window'], Left=s['sha256'])
        item = examine(raw, tile, s['refined'], dict(Left=m),
                       [layer, single_path, first if s['modules'] is None else single_path])
        item['evidence']['refine-v1-single'] = item['evidence'].pop('refine-v1-paired')
        yield item
    for name in LEGACY:
        base = f'research/paired/{name}'
        tiles = unique(read(ROOT/(base+'.json')))
        for raw in read(ROOT/(base+'-run.json'))['records']:
            key = raw['id']
            t, m, f = tiles.pop(key), module.pop(key), refine.pop(key)
            if (t['window'] != m['window'] or raw['shape'] != m['shape'] or
                    any(t[v] != m['sha256'][v] or raw[v]['counts']['valid'] != m['valid_pixels'][v]
                        for v in LOOKS)):
                raise ValueError('Inconsistent pair: '+key)
            yield examine(raw, t, f['original'] if 'original' in f else f['refined'], m,
                          [base+'-run.json', north if name == 'tellus-north' else local, module_path])
        if tiles:
            raise ValueError('Missing standard results')
    if any([module, singles, atlas, refine]):
        raise ValueError('Unreferenced supplementary runs')


def total(records):
    views = [v for r in records for v in r['views'].values()]
    valid = sum(r['validUnion'] for r in records)
    shared = sum(r['shared'] or 0 for r in records)
    fields = ('pairedTests', 'pairPass', 'gridHits', 'standardHits', 'refineHits',
              'refineConfirmed', 'moduleTests', 'moduleHits', 'moduleConfirmed')
    return dict(windows=len(records), viewStates=dict(Counter(v['state'] for v in views)),
                pairsWithSharedPixels=sum(bool(r['shared']) for r in records),
                attemptedPairs=sum(r['shared'] is not None for r in records),
                validPixels=valid, areaKm2=round(valid*.075**2), pairedAreaKm2=round(shared*.075**2),
                **{k: sum(v.get(k, 0) for v in views) for k in fields})


def products():
    ver = version()
    current, old = payloads(ver)
    original = list(legacy())
    new, export, catalog, excluded = [], [], [], []
    for job, result in current.items():
        link = receipt(job, ver).relative_to(ROOT).as_posix()
        for row in result['records']:
            t, standard = row['tile'], row['standard']
            item = examine(standard, t, row['refined'], row['modules'], [link]*3, job)
            new.append(item)
            # Canonical jobs never intersect one another. Keep a conservative union
            # with pre-grid imagery. Never add a partial overlap without masks.
            if any(overlaps(t['window'], r['window']) for r in original):
                excluded.append(t['id'])
            elif item['validUnion']:
                export.append(standard)
                catalog.append(t)
    transform = read(ROOT/'atlas/sources.json')['Left']['transform']
    measured = []
    records = original+new
    unique(records)
    for r in records:
        r['boundsDeg'] = extent(r['window'], transform)
        r['epoch'] = identity(ver) if r['job'] else None
        r['followUp'] = {
            'A19': dict(result='not_reproduced', evidence='research/survey/A19.md'),
            'PIA00147-B3-external': dict(result='no_data', evidence='research/survey/alpha.json'),
            'V166-287': dict(result='stereo_below_threshold', evidence='research/survey/B166-280-stereo.json'),
            'TN02': dict(result='stereo_below_threshold', evidence='research/structure/stereo.json'),
            'T13': dict(result='not_reproduced', evidence='research/paired/T13.json')
        }.get(r['id'])
        r['counted'] = bool(r['validUnion'] and r['id'] not in excluded)
        if r['counted']:
            measured.append(r)
    physical = total(measured)
    physical['percent'] = round(100*physical['validPixels']*.075**2/(4*math.pi*6051**2), 8)
    steps = dict(jobs())
    todo = next(next_jobs(current), None)
    proof = {f for r in records for f in r['evidence'].values()}
    proof.update(['research/survey/'+s for s in (
        'history.json', 'A19.md', 'alpha.json', 'band-seams.json', 'B078-200-seams.json')])
    proof.update(p.relative_to(ROOT).as_posix()
                 for suffix in ('-controls.json', '-stereo.json', '-left-stereo.json', '-plan.md', '-transfer.json',
                                '-rotation.json', '-stereo-fields.json', '-context.json',
                                '-second-stereo.json', '-profile.json', '-distance.json', '-readings.json', '-relief-plan.md', '-relief-selection.json',
                                '-third.json', '-selection.json', '-water.json', '-focus.json', '-cross.json',
                                '-arcs.json', '-second.json', '-offsets.md', '-offsets.json', '-refine.json',
                                '-hit.json', '-parallel.json', '-marks.json', '-rims.json', '-landmarks.json', '-track.json', '-dark.json', '-scale.json', '-second-plan.md')
                 for p in SURVEY.glob('B???-???'+suffix))
    proof.update('research/paired/'+s+'.json' for s in LEGACY)
    proof.update(['atlas/sources.json','research/structure/stereo.json','research/paired/T13.json'])
    ledger = ''.join(json.dumps(r, separators=(',', ':'), allow_nan=False)+'\n' for r in records)
    state = dict(schema='venus-survey-v1', grid=GRID, epoch=identity(ver), version=ver,
                 source='atlas/sources.json', shape=[HEIGHT, WIDTH], rowHeight=ROW, batchSize=GROUP,
                 algorithms=[*METHODS,'refine-v1-single'],
                 visual=dict(status='research/review/visual.json', epoch=identity(visual.method()),
                             protocol='research/review/visual.md', required=True),
                 review=dict(status='research/review/status.json', epoch=identity(review.method()),
                             protocol='research/review/protocol.md', examples='research/review/README.md'),
                 secondLook=dict(status='research/review/second-look.json', epoch=identity(second.method()),
                                 protocol=second.GUIDE, required=True),
                 priority=dict(status='site/media/radar/priorities.json',
                               protocol='research/review/colours.md', required=True),
                 commands=dict(stage='python -m tools.survey stage',
                               pending='python -m tools.atlas_priority --pending',
                               replay='python -m tools.survey review --all --check --jobs 2',
                               secondLook='python -m tools.second_look --all --check --jobs 2',
                               status='python -m tools.survey status',
                               view='python -m tools.survey show --id A19',
                               next='python -m tools.survey next',
                               workOne='python -m tools.survey work --download --jobs 2',
                               rebuild='python -m tools.survey build',
                               validate='python -m tools.survey check'),
                 catalogueLayout='[x, y, width, height] in source pixels from upper left, half-open',
                 limits=dict(pyramid=.65, grid=.65, moduleCorrelation=.82, moduleMargin=.18),
                 legacyEpoch=None, legacySemantics='Named method, no backdated build fingerprint',
                 ledger='research/survey/windows.jsonl',
                 history='research/survey/history.json', historicalEntries=len(read(SURVEY/'history.json')['entries']),
                 standardArea=physical, legacy=total(original), canonical=total(new),
                 excludedFromArea=excluded, previousEpochs=old,
                 canonicalPlan=dict(jobs=len(steps), completedJobs=len(current),
                                    pendingJobs=len(steps)-len(current), tiles=sum(steps.values()),
                                    completedTiles=len(new), remainingTiles=sum(steps.values())-len(new),
                                    completed=sorted(current), next=task(todo, ver) if todo else None),
                 evidenceSHA256={f: digest((ROOT/f).read_bytes()) for f in sorted(proof)},
                 ledgerSHA256=digest(ledger.encode()),
                 limitations=['Grid jobs tile the Left/Right FMAP product only. The poles extend beyond it.',
                              'Completion records an attempted input, not full detection at every scale.',
                              'Legacy rectangles do not close canonical jobs. Overlaps await union masks.',
                              'An absent view is not a negative result. Do not sum historical tests or areas.'])
    grouped = dict(group=PREFIX, thresholds=THRESHOLDS, records=export)
    return {MATRIX: ledger, STATUS: json.dumps(state, indent=2)+'\n',
            PAIRED/(PREFIX+'.json'): json.dumps(catalog, indent=2)+'\n',
            PAIRED/(PREFIX+'-run.json'): json.dumps(grouped, separators=(',', ':'))+'\n'}, state


def batches(files):
    return review.groups(map(json.loads, files[MATRIX].splitlines()))


def missing(groups):
    numeric, images = review.method(), visual.method()
    return ([key for key in groups if not review.path_for(key, numeric).is_file()],
            [key for key in groups if not visual.path(key, images).is_file()])


def queue(files, slot, workers):
    """Expose one stage at a time so an explicit --id or busy lease cannot skip a review."""
    done = batches(files)
    assigned = [key for key in next_jobs({}, slot, workers) if key in done]
    if slot == 0 and 'legacy' in done:
        assigned.insert(0, 'legacy')
    numeric, images = missing(assigned)
    yield from numeric or second.pending(assigned) or images or next_jobs(done, slot, workers)


def prepare(key):
    return f'python -m tools.visual_review prepare --id {key}'


def detail_task(key):
    return dict(job=key, action='second-look', secondLookEpoch=identity(second.method()),
                run=second.command(key), guide=second.GUIDE)


def visual_task(key):
    return dict(job=key, action='visual', visualEpoch=identity(visual.method()),
                run=prepare(key)+' --download', prepare=prepare(key))


def assignment(key, groups, ver, slot=0, workers=1):
    if key is None:
        return dict(job=None)
    if key in groups:
        spec = review.method()
        if review.path_for(key, spec).is_file():
            return detail_task(key) if second.pending([key]) else visual_task(key)
        result = dict(job=key, action='resume', reviewEpoch=identity(spec),
                      run=f'python -m tools.survey work --id {key} --download --jobs 2')
    else:
        result = task(key, ver)
    if workers > 1:
        result['run'] += f' --slot {slot} --workers {workers}'
    return result


def progress(key, groups):
    numeric, images = missing(groups)
    details = second.pending(groups)
    result = dict(job=key, remainingReviews=numeric, remainingVisual=images, remainingSecondLook=details,
                  atlasBuilt=False, next='python -m tools.survey next')
    if key in details and key not in numeric:
        result.update(detail_task(key))
        result['next'] = result['run']
    elif key in images and key not in numeric:
        result.update(visual_task(key))
        if not numeric:
            result['next'] = result['run']
    if not numeric and not images and not details:
        refresh(write=True)
        refresh()
        result.update(atlasBuilt=True, next='Check tests and review the diff')
    return result


class ExportPending(ValueError):
    """An incomplete derived product, distinct from invalid evidence."""
    commands = {'stage': 'python -m tools.survey stage',
                'priority': 'python -m tools.atlas_priority --pending',
                'build': 'python -m tools.survey build'}

    def __init__(self, action, reason):
        run = self.commands[action]
        self.task = dict(job=None, action=action, run=run, reason=reason, atlasBuilt=False,
                         guide='research/review/protocol.md#prüfprioritäten-vor-dem-export')
        super().__init__(f'{reason}. Run {run}')


def export_task(files, state, groups):
    # Other worker slots may still be gathering receipts. No global export is possible yet.
    if any(missing(groups)) or second.pending(groups):
        return None
    try:
        refresh(base=(files.copy(), state))
    except ExportPending as exc:
        return exc.task
    return None


def refresh(write=False, stage=False, base=None):
    from tools import atlas_priority, image_catalogue, planet_context, scan_footprints, scan_progress, view_previews
    files, state = base or products()
    groups = batches(files)
    files.update(review.index(groups))
    files.update(second.index(groups))
    for path, content in files.items():
        if write:
            path.write_text(content, encoding='utf-8', newline='\n')
        elif not path.exists() or path.read_text(encoding='utf-8') != content:
            raise ExportPending('stage', f'Stale index {path.relative_to(ROOT)}')
    if stage:
        return state
    summary = scan_progress.summary()
    fp = scan_footprints.build()
    for k in ['windows', 'percent', 'areaKm2', 'validPixels']:
        if state['standardArea'][k] != summary[k]:
            raise ValueError('Surface ledger disagrees with '+k)
    if state['standardArea']['pairedAreaKm2'] != fp['pairedAreaKm2']:
        raise ValueError('Shared area mismatch')
    atlas = {scan_progress.OUTPUT: json.dumps(summary, indent=2)+'\n',
             scan_footprints.OUTPUT: json.dumps(fp, separators=(',', ':'))+'\n',
             planet_context.OUTPUT: planet_context.build()}
    context = json.loads(atlas[planet_context.OUTPUT])
    if atlas_priority.pending(context, read(review.DIR/'geology.json')):
        raise ExportPending('priority', 'Missing or stale geological review')
    atlas.update(atlas_priority.files(context))
    try:
        atlas.update(image_catalogue.files(context, json.loads(atlas[atlas_priority.OUTPUT]), write))
    except view_previews.MissingPreview as exc:
        raise ExportPending('build', str(exc)) from exc
    for path, text in atlas.items():
        if write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8', newline='\n')
        elif not path.is_file() or path.read_text(encoding='utf-8') != text:
            raise ExportPending('build', f'Stale atlas export: {path.relative_to(ROOT)}')
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['status','next','work','review','show','stage','build','check'])
    parser.add_argument('--id', help='Window for show, batch for work/review, or legacy')
    parser.add_argument('--all', action='store_true', help='Explicitly review all registered windows')
    parser.add_argument('--check', action='store_true', help='Review existing receipts without writing')
    parser.add_argument('--slot', type=int, default=0, help='Permanent worker number from zero')
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--jobs', choices=range(1,5), type=int, default=1, help='Local CPU processes')
    parser.add_argument('--download', action='store_true')
    opt = parser.parse_args()
    if (opt.check or opt.all) and opt.action != 'review':
        parser.error('--all and --check apply only to review')
    if opt.action == 'review':
        groups = batches(products()[0])
        if opt.all == bool(opt.id) or (opt.id and opt.id not in groups):
            parser.error('Choose --all or one registered --id JOB')
        review.replay(groups if opt.all else {opt.id: groups[opt.id]}, opt.jobs, opt.download,
                      check=opt.check, repeat=not opt.check)
        return
    if opt.action in ('next', 'work'):
        ver = version()
        files, state = products()
        groups = batches(files)
        pending = list(queue(files, opt.slot, opt.workers))
        if not pending or pending[0] not in groups:
            handoff = export_task(files, state, groups)
            if handoff:
                print(json.dumps(handoff, indent=2))
                return
        if opt.action == 'work' and opt.id:
            if opt.id not in pending:
                parser.error('Job complete, outside worker partition or awaiting an earlier stage')
            pending = [opt.id]
        plan = assignment(pending[0] if pending else None, groups, ver, opt.slot, opt.workers)
        if opt.action == 'next':
            result = plan
        elif plan.get('action') in ('visual', 'second-look'):
            # A visual hand-off needs neither another download nor a numeric lease.
            result = progress(plan['job'], groups)
        else:
            if not opt.download:
                parser.error('One network job requires --download')
            from tools.survey_worker import run
            claim = reserve(pending, identity(ver))
            if not claim:
                print('{"job":null}')
                return
            key, token = claim
            try:
                if key != 'legacy':
                    if key not in groups:
                        run(key, opt.jobs, True, False)
                        groups = batches(products()[0])
                    else:
                        review.restore(groups[key], True)
                    run(key, opt.jobs, False, True)
                review.replay({key: groups[key]}, opt.jobs, True, repeat=True)
                second.replay({key: groups[key]}, opt.jobs, False, repeat=True)
                result = progress(key, groups)
            finally:
                release(key, token, identity(ver))
    elif opt.action == 'show':
        # A newly measured window is available before all visual notes are filed.
        records = [json.loads(line) for line in products()[0][MATRIX].splitlines()]
        result = unique(records).get(opt.id)
        if not result:
            parser.error('Supply a known --id, e.g. A19')
        key = result['job'] or 'legacy'
        path = review.path_for(key, review.method())
        result['visual'] = None
        if path.exists():
            result['review'] = next(r for r in read(path)['records'] if r['id'] == opt.id)
            extra = second.path(key, second.method())
            result['secondLook'] = (next(r for r in read(extra)['records'] if r['id'] == opt.id)
                                    if extra.is_file() else detail_task(key))
            result['lessons'] = [r for r in review.lessons() if r['window'] == opt.id]
            image = visual.path(key, visual.method())
            if image.is_file():
                result['visual'] = next(r for r in read(image)['records'] if r['id'] == opt.id)
            else:
                result['prepare'] = prepare(key)
        grades = ATLAS/'priorities.json'
        if grades.is_file():
            result['lastBuiltPriorities'] = {k:v for k,v in read(grades)['records'].items()
                                             if v['window'] == opt.id}
    elif opt.action == 'status':
        files, state = products()
        groups = batches(files)
        numeric, images = missing(groups)
        result = {k: state[k] for k in ('epoch', 'standardArea', 'canonicalPlan')}
        details = second.pending(groups)
        if numeric or details or images:
            first = next(queue(files, 0, 1))
            result['canonicalPlan']['next'] = assignment(first, groups, version())
            result.update(remainingReviews=numeric, remainingVisual=images, remainingSecondLook=details, visual=None,
                          next='python -m tools.survey next')
        elif handoff := export_task(files, state, groups):
            result['canonicalPlan']['next'] = handoff
            result.update(atlasBuilt=False, next=handoff['run'])
        else:
            result['visual'] = read(review.STATUS)['visual']
            result['secondLook'] = read(second.INDEX)['summary']
            result['priorityCounts'] = read(ATLAS/'priorities.json')['counts']
    else:
        state = refresh(opt.action in ('stage','build'), stage=opt.action == 'stage')
        if opt.action == 'stage':
            # The stored grid plan only tracks coverage. Do not send a reader to new ground yet.
            state['canonicalPlan']['next'] = dict(job=None, action='priority',
                                                 run=ExportPending.commands['priority'])
        result = {k:state[k] for k in ('epoch', 'standardArea', 'canonicalPlan')}
    if opt.action == 'build':
        from tools import radar_reading
        doc = radar_reading.build()
        radar_reading.OUTPUT.write_text(radar_reading.encode(doc), encoding='utf-8', newline='\n')
        result['radarContext'] = doc['groups']
        from tools import echo_fields
        fields = echo_fields.build()
        (echo_fields.RADAR/'echo-fields.json').write_text(
            echo_fields.encode(echo_fields.overlay(fields)), encoding='utf-8', newline='\n')
        result['echoFields'] = fields['summary']['transfer']
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
