"""Look up single-view north Tellus alerts in registered Magellan StereoLook strips."""
import argparse
import json

from tools.pyramid_expedition import CATALOGUE, ROOT, read_json
from tools.pyramid_layers import LIMIT, verify
from tools.pyramid_t13 import stereo_window
from tools.pyramids import prepare

CROPS = {
    'TN01': ([369359, 51296, 2021, 112], '6c17582f049479bd7459364574c207a99a2964c321f6ce029376779bb3376c88'),
    'TN02': ([371380, 51460, 2021, 112], '80fea98dc544730832da8efea8a60d1903f17b0b0dd097e4b793fe56dae3ffbf'),
    'TN06': ([379464, 51580, 2021, 112], '5e0d25d0a6dbae07a1bd75fe33401546cffd64f78a9cd784018b48e3299ef4a8'),
}


def check(grid, hit, offset):
    """Only the fixed pose counts. Neighbours are a registration diagnostic."""
    data = prepare(grid)
    x, y = hit['x'], hit['y']-offset
    scores = []
    for j in range(-2, 3):
        for i in range(-2, 3):
            result = verify(*data, x+i, y+j, hit['side_px'], hit['deg'])
            scores.append(None if result is None else result['score'])
    valid = [s for s in scores if s is not None]
    return dict(central=scores[12], scores=scores, tested=len(valid),
                passed=sum(s >= LIMIT for s in valid))


def followup(download=False):
    catalogue = {t['id']: t for t in read_json(CATALOGUE)}
    records = read_json(ROOT/'research/structure/north-results.json')['records']
    findings = {}
    for entry in records:
        key = entry['id']
        for view, hits in entry['refined']['reports'].items():
            for hit in hits:
                if key not in CROPS or key in findings:
                    raise ValueError('Review new candidate before replay')
                window, digest = CROPS[key]
                x, y, w, h = catalogue[key]['window']
                offset = int(hit['y'])-55
                if window != [x, y-9764+offset, w, 112] or not 0 <= offset <= h-112:
                    raise ValueError('Candidate changed position')
                z = stereo_window(window, digest, key+'-stereo.raw', download)
                findings[key] = dict(window=window, sha256=digest, look=view, hit=hit,
                                     **check(z, hit, offset))
    if findings.keys() != CROPS.keys():
        raise ValueError('Candidate set changed')
    return findings


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    print(json.dumps(followup(parser.parse_args().download), indent=2, allow_nan=False))
