"""Check the exploratory one-edge count in the 56 original atlas subfields."""
import argparse
import json

from tools.edge_trial import (
    ROOT, RESEARCH, load_strip, metric_grid, observe, panels, read_json, sources,
)


def isolated(window, others):
    x, y, w, h = window
    return all(x+w <= a or a+c <= x or y+h <= b or b+d <= y
               for a, b, c, d in others)


def outcomes(fit):
    if fit is None:
        return None
    c, mirror = fit['c'], fit['mirror']
    return dict(ab=fit['pair'], anchor=fit['pair_pass'],
                c=c['edges'], mirror=mirror['edges'],
                count=[c['supported'], mirror['supported']],
                strict=[c['strict'], mirror['strict']],
                open3=[c['open3'], mirror['open3']])


def atlas_report():
    previous = [s['window'] for _, _, s in sources()]
    for site in read_json(ROOT/'atlas/registered.json'):
        tile = site['tile']
        if not isolated(tile['window'], previous):
            raise ValueError('Overlap with previously counted footprints')
        previous.append(tile['window'])
        dn = load_strip(ROOT/'atlas/tiles'/(tile['stem']+'.png'), tile)
        fields = []
        for field, part, sub in panels(dn, tile):
            rec = dict(field=field, missing=int((part == 0).sum()))
            if not rec['missing']:
                result = observe(metric_grid(part, sub), sub)
                rec.update(pairs=result['pairs'], additional=result['additional'],
                           coarse=outcomes(result['coarse']), refined=outcomes(result['refined']))
            fields.append(rec)
        yield dict(id=site['id'], name=site['name'], sha256=tile['sha256'], fields=fields)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    opt = parser.parse_args()
    records = list(atlas_report())
    for site in records:
        print('ATLAS_FIELD_SET', json.dumps(site, separators=(',', ':'), allow_nan=False))
    if len(records) != 7 or sum(len(s['fields']) for s in records) != 56:
        raise SystemExit('Expected seven sets of eight fields')
    if opt.check and records != read_json(RESEARCH/'giza-edges'/'atlas.json'):
        raise SystemExit('Atlas follow-up differs from report')
