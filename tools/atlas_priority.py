"""Join local evidence without counting related algorithms as independent observations."""
from collections import Counter
import json
import math
from pathlib import Path
from hashlib import sha256

if __package__:
    from . import crater_context as craters
else:
    import crater_context as craters

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT/'research/review'
ATLAS = ROOT/'site/media/radar'
OUTPUT = ATLAS/'priorities.json'
VERSION = 'venus-priority-v1'
DIMS = ('vision','math','place','geology','reverse')
YES, MIX, NO, NA = 'support', 'mixed', 'against', 'missing'
TITLES = {
    'orange': ('Unabhängig bestätigt', 'Independently confirmed'),
    'violet': ('Außergewöhnlich', 'Exceptional'),
    'blue': ('Gezielt nachprüfen', 'Targeted review'),
    'green': ('Lehrreicher Vergleich', 'Instructive comparison'),
    'white': ('Prüfung offen', 'Open question'),
    'gray': ('Vergleichswert', 'Baseline'),
}
CRATER_NAMES = {7:'Cleopatra', 92:'Khatun', 154:'Mu Guiying', 195:'Adivar', 340:'Jeanne', 511:'Kylli'}
# The named exception applies only to the whole research scene.
REFERENCE = 'radar:PIA00149'


def read(path):
    return json.loads(path.read_bytes())


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'), allow_nan=False)+'\n'


def fingerprint(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def both(de, en):
    return dict(de=de, en=en)


def add(line, more):
    return {k: line[k]+' '+more[k] for k in ('de','en')}


def evidence(vision=NA, math=NA, place=NA, geology=NA, reverse=NA):
    return dict(zip(DIMS, (vision, math, place, geology, reverse)))


def grade(e, *, trigger=True, reference=False, control=False, training=False,
          blocked=False, independent=False):
    """Ordinal research priorities. No summed votes, missing values or learned cut-offs."""
    if set(e) != set(DIMS) or not set(e.values()) <= {YES,MIX,NO,NA}:
        raise ValueError('Incomplete evidence')
    v, m, p, g, r = (e[k] for k in DIMS)
    if training:
        return 'green'
    if not trigger:
        return 'gray'
    if blocked or NO in (v, p, g, r, m):
        return 'green'
    if g == NA or p == NA:
        return 'white'
    if v == m == p == g == r == YES:
        return 'orange' if independent else 'violet'
    if reference and v == m == YES and p in (MIX, YES) and g in (MIX, YES) and r == NA:
        return 'violet'
    if m == p == YES and control and YES in (v, r):
        return 'blue'
    return 'white'


def nearby_note(row):
    name = CRATER_NAMES.get(row['lpi'], f"LPI {row['lpi']}")
    d, radius = round(row['km'], 1), round(row['radiusKm'], 1)
    de = f'{name} liegt mit seinem Zentrum rund {d} km vom Prüfpunkt entfernt (Radius etwa {radius} km).'
    en = f'The centre of {name} is about {d} km from the marker (radius about {radius} km).'
    if row['zone'] == 'field':
        return both(de.replace('.', ',', 2)+' Nur das Prüffeld reicht in die Nähe.',
                    en+' Only the wider test area reaches the vicinity.')
    return both(de.replace('.', ',', 2)+' Die Katalogposition ist gerundet.',
                en+' The catalogue position is rounded.')


def named(context):
    return {kind+':'+p['id']:p for kind in ('finding','visual') for p in context[kind]}


def pending(context, reviews):
    return {key:fingerprint(row) for key,row in named(context).items()
            if (reviews.get(key, {}).get('input') != fingerprint(row) or
                (key.startswith('finding:') and 'vision' not in reviews[key]))}


def point(row, note):
    # The first reading is in normalized corrected image coordinates.
    box = row['boundsDeg']
    h, w = row['shape']
    x = (round(note['x']*(w-1)/1000)+.5)/w
    y = (round(note['y']*(h-1)/1000)+.5)/h
    return (box['north']-y*(box['north']-box['south']),
            (box['west']+x*(box['east']-box['west'])) % 360)


def location(p, window, visual, look, extent, half_side=None):
    """A nearby first note describes context only. It cannot certify the template."""
    view = visual['views'].get(look)
    if not view:
        return NA, None
    y, x = point(window, view['observation'])
    distance = craters.km(p['lat'], p['lon'], y, x)
    within = distance <= extent
    if half_side is not None:
        within = craters.square_gap(p['lat'], p['lon'], y, x, half_side) == 0
    return (MIX if within else NA), round(distance, 3)


def baseline(kind, row):
    vision, gap = row
    if gap is None:
        return both('Für diesen Punkt fehlt ein zugeordneter Bildvergleich.',
                    'No image comparison is available at this point.')
    if vision == MIX:
        return both('Die erste Bildnotiz liegt im Prüfumkreis. Ob sie dieselbe Form beschreibt, ist offen.',
                    'The first image note is nearby. A match to this shape remains open.')
    return both('Die erste Bildnotiz liegt außerhalb des Prüfumkreises.',
                'The first image note lies outside the test radius.')


def fixed_controls(check):
    r = check['opposite']
    values = [abs(c) for c in check['offsetOpposite'] if c is not None]
    if r is None:
        return NA, 0, None
    beaten = sum(abs(r) > v for v in values)
    return (YES if r > 0 and len(values) == 8 and beaten == 8 else MIX), len(values), beaten


def visual_entry(p, view, assessment):
    m, count, beaten = fixed_controls(view['check'])
    verdict = p['status']
    reverse = {'missing':NA,'repeat':YES,'open':MIX,'alternative':MIX}[verdict]
    if m == NA:
        reason = both('Die Bildform fällt auf. Am markierten Punkt fehlt ein auswertbarer Gegenblick.',
                      'The shape stands out. There is no usable opposite look at the marker.')
    else:
        de, en = {
            'repeat': ('Die Form erscheint in beiden Blicken.', 'The shape appears in both looks.'),
            'open': ('Die Form bleibt im Gegenblick unklar.', 'The shape remains unclear in the opposite look.'),
            'alternative': ('Das Relief bietet eine natürliche Erklärung.', 'The terrain offers a natural explanation.')
        }[verdict]
        if count:
            de += f' Die Korrelation ist dem Betrag nach stärker als bei {beaten} von {count} versetzten Vergleichen.'
            en += f' Absolute correlation exceeds {beaten} of {count} offset comparisons.'
        else:
            de += ' Es fehlen Versatzkontrollen.'
            en += ' Offset controls are unavailable.'
        if p['opposite'] < 0:
            de += ' Die Helligkeiten sind gegenläufig.'
            en += ' The intensity correlation is negative.'
        reason = both(de, en)
    return (evidence(YES,m,assessment['place'],assessment['geology'],reverse),
            reason, dict(control=m==YES, blocked=verdict=='alternative'))


def finding_entry(p, assessment):
    family = p['family']
    status = p['status']
    reverse = {'reference':NA, 'missing':NA, 'both':YES, 'opposite_failed':NO,
               'exploratory':MIX, 'comparison':YES}[status]
    if family == 'direction':
        control = (p['neighbours'] == 7 and p['neighbourMax'] < p['primary'])
        a, b = p['angles']
        desc = both(f'Die Richtungen {a}° und {b}° halten gemeinsam in {p["primary"]}/9 überlappenden Ausschnitten.',
                    f'The {a}° and {b}° shifts persist together in {p["primary"]}/9 overlapping crops.')
        if p['opposite'] is None:
            desc = add(desc, both('Der vollständige Gegenblick fehlt.', 'The full opposite look is missing.'))
        else:
            desc = add(desc, both(f'Im Gegenblick sind es {p["opposite"]}/9.',
                                  f'The opposite look gives {p["opposite"]}/9.'))
    elif status == 'exploratory':
        control = p['controls'] >= 4 and p['primary'] > p['controlMax']
        desc = both('Der feste Kontrasttest übertrifft seine Versatzkontrollen. Der Gegenwert ist positiv.',
                    'The fixed contrast test exceeds its offset controls. The opposite value is positive.')
    else:
        control = status == 'both'
        desc = {
            'missing':both('Die Schablone schlägt in einem Blick an. Der Gegenwert fehlt.',
                           'One look passes the template test. The opposite value is missing.'),
            'both':both('Beide Blicke bestehen dieselbe Schablone an derselben Stelle.',
                        'Both looks pass the same template at the same position.'),
            'opposite_failed':both('Die Schablone schlägt nur in einem Blick an. Im Gegenblick scheitert sie an derselben Stelle.',
                                   'Only one look passes the template. The same test fails here in the opposite look.')
        }[status]
    secondary = (p.get('followUp') or {}).get('result')
    if secondary == 'stereo_below_threshold':
        desc = add(desc, both('Auch die Stereoprüfung bleibt unter der Schwelle.',
                              'The stereo test also stays below threshold.'))
    e = evidence(assessment['vision'], YES, assessment['place'], assessment['geology'], reverse)
    return e, desc, dict(control=control, blocked=secondary in ('not_reproduced','stereo_below_threshold'))


def scan_entry(kind, p, note, hit, limit, exact, prior=None):
    """Reuse an assessment only for the identical point, look, family and scale."""
    v = note[0]
    common = baseline(kind, note)
    generic = both('Für diese einzelne Markierung fehlt eine geologische Zuordnung.',
                   'There is no site-specific geological interpretation for this marker.')
    if kind == 'pair' and p['id'] == 'ATLA-2':
        return (evidence(YES,MIX,YES,MIX), both('Das manuell markierte Linienpaar lieferte die Schablone.',
                'This hand-marked pair defined the template.'),
                both('Kurze Rippen können ähnliche Querlinien bilden.', 'Short ridges can produce similar crossbars.'),
                both('An anderen Orten mit der Spiegelung vergleichen.', 'Compare with mirrored controls elsewhere.'),
                dict(training=True))
    if kind in ('cross','pair'):
        passed = p['score'] >= limit
        reverse = NA if p.get('rightScore') is None else YES if p['rightScore'] >= limit else NO
        stable = p['exceed'] == 0
        test = both('Prüfe, ob die Linien über den Schnittpunkt hinaus weiterlaufen.',
                    'Check whether the lines continue beyond the crossing.')
        if kind == 'pair':
            n = sum(q >= limit for q in p['onePixel'].values())
            stable = stable and p['mirror'] < limit and n > 0
            test = both('Die Lage an einer weiteren Aufnahme und an benachbarten Rippen prüfen.',
                        'Test the position in another image and on neighbouring ridges.')
            desc = both(f'Das Querlinienpaar besteht bei {n} von 4 Verschiebungen um ein Pixel.',
                        f'The crossbars pass at {n} out of 4 one-pixel offsets.')
            if p['mirror'] >= limit:
                desc = add(desc, both('Auch die Spiegelung besteht.', 'The mirror also passes.'))
        else:
            desc = both(f'Bei {p["exceed"]} von 24 Versatzkontrollen ist der Kontrast mindestens so hoch.',
                        f'{p["exceed"]} of 24 offset controls have at least as much contrast.')
        desc = add(both('Die Kontrastschwelle wird erreicht.', 'Contrast reaches the threshold.') if passed
                   else both('Der Kontrast bleibt unter der Schwelle.', 'Contrast stays below threshold.'), desc)
        return (evidence(v,YES if passed and stable else MIX if passed else NO,v,NA,reverse),
                desc, add(generic, common), test, dict(trigger=passed, control=stable, blocked=not stable))
    if kind == 'direction':
        axes = int(bool(p['primary'])) + int(bool(p['secondary']))
        desc = both(f'Erster Test bestanden für {axes} von 2 Richtungen.',
                    f'{axes} of two possible directions pass the first test in the field.')
        if hit:
            desc = add(desc, both(f'Das Paar hält in {hit["joint"]}/9 überlappenden Ausschnitten.',
                                  f'The pair recurs in {hit["joint"]}/9 overlapping crops.'))
        opposite = hit and hit['opposite']
        reverse = NA if not opposite else YES if (opposite['joint'] >= 6 and
                        opposite['full'] and opposite['alternate']) else NO
        if not opposite and prior:
            # Historical fixed full-field tests are distinct from the 9 shifted crops.
            fixed = [row['passes'] for axis, key in [('primary','opposite_fixed'),
                                                     ('secondary','secondary_opposite')]
                     if (row := prior.get(key)) and [row['angle'],row['km']] == p[axis]]
            if fixed:
                n, k = sum(fixed), len(fixed)
                reverse = NO if n < k else MIX
                desc = add(desc, both(f'Frühere Gegenprobe bestanden für {n} von {k} fest geprüften Richtungen.',
                                      f'The earlier opposite look passes {n} of {k} fixed directions.'))
        strong = bool(hit and hit['joint'] == 9)
        result = evidence(v,YES if strong else MIX if axes==2 else NO,v,NA,reverse)
        test = both('Die Verschiebungen unverändert in angrenzenden Feldern prüfen.',
                    'Test the same shifts in adjacent fields.')
        opts = dict(trigger=axes==2, control=strong)
    else:
        passed = p['score'] >= limit
        opposite = p['opposite']
        reverse = NA if opposite is None else YES if opposite >= limit else NO
        result = evidence(v,YES if passed else NO,v,NA,reverse)
        desc = (both('Die stärkste Einzellage bleibt unter der Formschwelle.',
                     'The strongest single pose stays below the shape threshold.') if not passed else
                both('Die Form ist im Gegenblick nicht messbar.', 'The opposite comparison is unavailable.')
                if reverse==NA else
                both('Die Form besteht in beiden Blicken.', 'Both looks pass the shape test.')
                if reverse==YES else both('Die Form besteht nur in einem Blick.', 'Only one look passes the shape test.'))
        test = both('Eine weitere Aufnahme an dieser Lage und mit derselben Kantenlänge prüfen.',
                    'Examine another acquisition at this position with the same side length.')
        opts = dict(trigger=passed, control=reverse==YES)
    if exact:
        result.update(vision=exact['vision'], geology=exact['geology'], place=exact['place'])
        if exact.get('negative'):
            opts['blocked'] = True
        return result, desc, exact['geo'], exact['test'], opts
    return result, desc, add(generic, common), test, opts


def same_test(p, f, kind, win):
    # Direction centres are published at five and six decimals respectively.
    tolerance = .0000055 if kind == 'direction' else 0
    if (f['window'] != win or abs(p['lat'] - f['lat']) > tolerance or
            abs(math.remainder(p['lon'] - f['lon'], 360)) > tolerance):
        return False
    if kind == 'direction' and f['family'] == 'direction':
        return (f['look'] == 'Left' and p['id'] == win+'-'+f['field'] and
                [p['primary'],p['secondary']] == [list(t) for t in zip(f['angles'],f['km'])])
    return (kind == 'pyramid' and f['family'] == 'pyramid' and f['look'] == p['look'] and
            p.get('deg') is not None and p['deg'] == f.get('deg') and
            p['score'] == f['primary'] and p['side'] == f['side'] and f['opposite'] == p['opposite'])


def field_radius(kind, p):
    if kind == 'direction' or p.get('family') == 'direction':
        return math.sqrt(2)*192*.075
    if kind == 'visual':
        return math.sqrt(2)*32*.075
    if kind in ('cross', 'pair'):
        return 2.2
    if p.get('family') == 'row':
        return 0  # pin is the first point, not the footprint of the row
    return p.get('radius', p.get('side',0)/math.sqrt(2))


def source_window(kind, p, windows):
    key = p.get('window',p['id'])
    if kind == 'direction':
        return key.rsplit('-', 1)[0]
    if kind == 'pair':
        return 'PIA00201' if key == 'ATLA-2' else key.removeprefix('PAIR-')
    if kind == 'pyramid' and key not in windows:
        return key.rsplit('-', 1)[0]
    return key


def validated(entry):
    for field in ('reason','geo','test'):
        if not all(isinstance(entry[field][k], str) and entry[field][k].strip() for k in ('de','en')):
            raise ValueError('Missing explanation for '+field)
    return entry


def targeted_review(records, requests, visual, findings=()):
    """Bind each manual priority to one verified look and one original result."""
    finding_looks = {'finding:' + p['id']: p['look'] for p in findings}
    for key, request in requests.items():
        row = records.get(key)
        view = visual.get(request['window'], {}).get('views', {}).get(request['look'])
        if not view or request['sha256'] != view['sha256']:
            raise ValueError('Stale or invalid targeted review: ' + key)
        is_visual = key == 'visual:' + view['sha256'][:8]
        transition = request['type'], request['automaticGrade'], request['grade']
        review = (is_visual and transition in (('manual-review', 'white', 'blue'),
                                              ('manual-review', 'green', 'blue')))
        comparison = transition == ('manual-comparison', 'blue', 'green')
        # A later survey can displace a finding from the shortlist. Never transfer its colour.
        if comparison and key.startswith('finding:') and key not in finding_looks and row is None:
            continue
        same_look = is_visual or finding_looks.get(key) == request['look']
        if (not row or not (review or (comparison and same_look)) or
                request['automaticGrade'] != row['grade'] or row['input'] != request['input'] or
                row['window'] != request['window']):
            raise ValueError('Stale or invalid targeted review: ' + key)
        row.update(automaticGrade=row['grade'], automaticReason=row['reason'],
                   grade=request['grade'], reason=request['reason'], targeted=request)
        validated(row)


def evaluate(context):
    radar = read(ATLAS/'ratings.json')
    crossing = read(ATLAS/'crossings.json')
    pairs = read(ATLAS/'atla-pairs.json')
    from tools.visual_context import REFERENCES
    catalog = craters.catalogue()
    examples = [[i,ref['lat'],ref['lonEast'],ref['diameterKm']/2,1]
                for i,name in CRATER_NAMES.items() if (ref := REFERENCES.get(name))]
    lines = read(ATLAS/'lines.json') | read(ATLAS/'beta-lines.json')
    scenes = read(REVIEW/'scenes.json')
    assessments = read(REVIEW/'geology.json')
    if pending(context, assessments):
        raise ValueError('Missing or stale geological review. Run python -m tools.atlas_priority --pending')
    if set(scenes) != {p['id'] for p in radar['sites']}:
        raise ValueError('Radar scene review missing')
    scale = [dict(g,title_de=TITLES[g['key']][0],title_en=TITLES[g['key']][1]) for g in radar['scale']]
    if [g['key'] for g in scale] != list(TITLES):
        raise ValueError('Unexpected colour order')
    windows = {w['id']:w for w in map(json.loads,(ROOT/'research/survey/windows.jsonl').read_text().splitlines())}

    def records(index):
        return {r['id']:r for run in read(REVIEW/index)['runs']
                for r in read(ROOT/run['source'])['records']}
    visual, numeric = records('visual.json'), records('status.json')
    if set(windows) != set(visual) or set(windows) != set(numeric):
        raise ValueError('Missing review sources')
    layers = dict(radar=radar['sites'], cross=crossing['sites'], pair=pairs['sites']+[crossing['example']],
                  **{k:context[k] for k in ('finding','pyramid','direction','visual')})
    limits = dict(cross=crossing['threshold'], pair=pairs['threshold'],
                  pyramid=read(ROOT/'research/survey/status.json')['limits']['pyramid'])
    prior = {r['id']:r for r in read(ROOT/'research/results.json')}
    out = {}
    for kind, rows in layers.items():
        for p in rows:
            key = kind+':'+p['id']
            if key in out:
                raise ValueError('Duplicate '+key)
            win = source_window(kind, p, windows)
            look = p.get('look','Left')
            radius = field_radius(kind, p)
            half_side = 192*.075 if kind == 'direction' or p.get('family') == 'direction' else None
            local = location(p, windows[win], visual[win], look, radius, half_side)
            hits = numeric[win]['views'].get(look)
            directions = hits['directions']['hits'] if hits else []
            contact = craters.nearby(p['lat'], p['lon'], catalog, radius, half_side)
            extra = {}
            if kind == 'radar':
                scene = scenes[win]
                e, reason, geo, test = (scene[k] for k in ('evidence','reason','geo','test'))
                rims = craters.rim_angles(windows[win]['boundsDeg'], lines[win], catalog)
                extra['rimAngles'] = rims
                if rims:
                    offsets = ' / '.join(str(round(r['delta']))+'°' for r in rims)
                    geo = add(geo, both(f'Die Linien weichen um {offsets} von den Tangenten am LPI-Modellkreis ab.',
                                        f'The lines deviate by {offsets} from the LPI model rim tangents.'))
                    alt = craters.rim_angles(windows[win]['boundsDeg'], lines[win], examples)
                    if [(r['line'], r['lpi']) for r in alt] == [(r['line'], r['lpi']) for r in rims]:
                        extra['usgsAngles'] = alt
                        delta = ' / '.join(str(round(r['delta']))+'°' for r in alt)
                        geo = add(geo, both(f'Mit dem USGS-Zentrum sind es {delta}.',
                                            f'Using the USGS centre gives {delta}.'))
                a3 = next((h for h in directions if h['field']=='A3'), None)
                opts = dict(trigger=e['vision'] != NO, reference=bool(key == REFERENCE and a3 and
                            a3['joint'] == 9 and a3['angles'] == [81,168] and a3['km'] == [4.95,4.8] and
                            len(a3['neighbours']) == 7 and all(n and n['joint'] == 0 for n in a3['neighbours'].values())),
                            control=e['math']==YES)
                if opts['reference']:
                    reason = add(both('Lila gilt der gesamten Referenzszene.', 'Purple applies to the whole reference scene.'), reason)
            elif kind in ('visual','finding'):
                review = assessments[key]
                geo, test = review['geo'], review['test']
                if kind == 'visual':
                    view = visual[win]['views'][look]
                    if p['id'] != view['sha256'][:8] or p['opposite'] != view['check']['opposite']:
                        raise ValueError('Changed visual source '+key)
                    e, reason, opts = visual_entry(p, view, review)
                else:
                    e, reason, opts = finding_entry(p, review)
            else:
                hit = next((h for h in directions if kind == 'direction' and
                            p['id'] == win+'-'+h['field'] and
                            [p['primary'],p['secondary']] == [list(t) for t in zip(h['angles'],h['km'])]), None)
                exact = next((dict(assessments['finding:'+f['id']], negative=(f.get('followUp') or {}).get(
                    'result') in ('stereo_below_threshold','not_reproduced'))
                    for f in context['finding'] if same_test(p, f, kind, win)), None)
                e, reason, geo, test, opts = scan_entry(kind, p, local, hit, limits.get(kind), exact, prior.get(p['id']))
            if contact:
                geo = add(geo, nearby_note(contact[0]))
                # A plausible crater overlap calls for an explicit local countertest.
                # A large field merely touching a disc is not a classification.
                if kind != 'radar' and any(r['confidence']==1 and r['zone']!='field' for r in contact):
                    opts['blocked'] = True
            out[key] = validated(dict(grade=grade(e, **opts), evidence=e, reason=reason, geo=geo,
                                      test=test, window=win, input=fingerprint(p),
                                      firstNoteKm=local[1] if kind!='radar' else None,
                                      testRadiusKm=round(radius,3), craters=contact, rules=opts, **extra))
    targeted_review(out, read(REVIEW/'targeted.json'), visual, context['finding'])
    return dict(schema=VERSION, scale=scale, records=out)


def files(context):
    doc = evaluate(context)
    rows = doc['records']
    counts = Counter(v['grade'] for v in rows.values())
    doc['counts'] = {k:counts[k] for k in TITLES}
    tracked = [REVIEW/x for x in ['visual.json','scenes.json','geology.json','craters.json','targeted.json']]
    tracked.extend([Path(__file__),Path(craters.__file__),ROOT/'research/results.json',
                    ROOT/'research/survey/windows.jsonl',REVIEW/'ridge-bearing.json',
                    ROOT/'tools/visual_context.py',ROOT/'tools/ridge_bearing.py',
                    ATLAS/'lines.json',ATLAS/'beta-lines.json'])
    inputs = {p.resolve().relative_to(ROOT).as_posix():
              sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in tracked}
    receipt = dict(schema=VERSION, inputs=inputs, runs=fingerprint(read(REVIEW/'status.json')['runs']), counts=doc['counts'], atlas=fingerprint(doc),
                   grades={k:v['grade'] for k,v in sorted(rows.items())}, addedAreaKm2=0)
    name = 'priority-'+fingerprint(receipt)[:16]+'.json'
    target = REVIEW/'runs/priorities'/name
    if target.exists() and read(target) != receipt:
        raise ValueError('Preserve the previous priority receipt')
    return {OUTPUT: encode(doc), target:json.dumps(receipt, ensure_ascii=False, indent=2)+'\n'}


if __name__ == '__main__':
    import argparse
    from tools import planet_context
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pending', action='store_true', required=True)
    parser.parse_args()
    print(json.dumps(pending(json.loads(planet_context.build()),read(REVIEW/'geology.json')),indent=2))
