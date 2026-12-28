"""Cross-check the archived report against locally reproducible inputs."""
import json
from pathlib import Path
import unittest

from tools.pyramid_global import META

BASE = Path(__file__).resolve().parents[1]
RUN = json.loads((BASE/'research/pyramid-run.json').read_text(encoding='utf8'))


class TestProvenance(unittest.TestCase):
    def test_metadata(self):
        self.assertEqual(META['sha256'],RUN['global']['sha256'])
        self.assertEqual(RUN['global']['source_pixels'],META['size'][0]*META['size'][1])
        left, right = RUN['niobe']
        self.assertEqual(left['window'],right['window'])
        self.assertEqual([left['look'],right['look']],['Left','Right'])
        sources = json.loads((BASE/'atlas/sources.json').read_text(encoding='utf8'))
        for region in [left,right]:
            self.assertEqual(region['etag'],sources[region['look']]['etag'])
            self.assertEqual(len(region['hits']),region['counts']['retained'])
            for gap in region['gaps']:
                self.assertLessEqual(gap['other_valid'],gap['missing_px'])


if __name__ == '__main__':
    from tools.pyramid_injection import recover

    if json.loads(Path('pilot.json').read_text(encoding='utf8')) != RUN['atlas']:
        raise SystemExit('Atlas pilot differs from the archived result')
    result = recover()
    # Raster library SIMD implementations may move a threshold by one pixel.
    for actual, ref in zip(result, RUN['injections'], strict=True):
        if (actual['amplitude'] != ref['amplitude'] or actual['trials'] != ref['trials']
                or abs(actual['recovered']-ref['recovered']) > 2
                or actual['unmatched'] > ref['unmatched']+2):
            raise SystemExit('Review changed sensitivity before publishing')
    print('VALID pilot and injection controls')
