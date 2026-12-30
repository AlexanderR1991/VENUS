"""One FMAP image, two independent readings. Only the second point is in a gap."""
from contextlib import contextmanager
from copy import deepcopy
import json
import math
import unittest
from unittest.mock import patch

from tools import image_catalogue as gallery, survey_review as review, visual_review as visual
from tools.survey_grid import ROOT, SURVEY, digest, identity, read


JOB = 'B187-296'
CODE, RIGHT = 'bf952718', '791b908e'
WINDOW = 'V187-297'
SECOND = SURVEY/(JOB+'-second.json')
PLATES = SURVEY/JOB


def view(doc, side='Left'):
    return next(r for r in doc['records'] if r['id'] == WINDOW)['views'][side]


@contextmanager
def second_plates():
    """Run the standard plate verifier on the separately archived SVGs."""
    with patch.object(visual, 'PREVIEWS', PLATES), \
            patch.object(visual, 'preview_name', side_effect=lambda code, spec: code+'.svg'):
        yield


class Gap187Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = visual.method()
        cls.numeric = read(review.path_for(JOB, review.method()))
        cls.first = read(visual.path(JOB, cls.spec))
        cls.second = read(SECOND)
        ledger = (SURVEY/'windows.jsonl').read_text(encoding='utf-8')
        cls.rows = [row for row in map(json.loads, ledger.splitlines()) if row['job'] == JOB]

    def test_two_distinct_points_and_all_ten_archived_plates(self):
        first, gap = view(self.first), view(self.second)
        self.assertEqual(first['sha256'], gap['sha256'])
        self.assertEqual(gap['sha256'][:8], CODE)
        self.assertTrue(first['check']['centreValid'])
        self.assertEqual([first['observation'][k] for k in ('x', 'y')], [273, 200])
        self.assertEqual([gap['observation'][k] for k in ('x', 'y')], [76, 579])
        shape = next(r['shape'] for r in self.rows if r['id'] == WINDOW)
        self.assertLess(view(self.numeric)['valid'], math.prod(shape))
        self.assertEqual(gap['observation']['status'], 'alarm')
        self.assertEqual(gap['followUp']['status'], 'missing')
        self.assertEqual(gap['check'], dict(centreValid=False, opposite=None,
                                            controls=[None]*8, offsetOpposite=[None]*8))
        visual.validate(self.first, self.rows, self.numeric, self.spec)
        plates = [v for r in self.second['records'] for v in r['views'].values() if 'followUp' in v]
        self.assertEqual(len(plates), 10)
        for v in plates:
            self.assertEqual(digest((PLATES/(v['sha256'][:8]+'.svg')).read_bytes()), v['imageSHA256'])
        with second_plates():
            visual.validate(self.second, self.rows, self.numeric, self.spec)
            def missing(c, spec):
                return 'missing.svg' if c == CODE else c+'.svg'

            with patch.object(visual, 'preview_name', side_effect=missing):
                with self.assertRaisesRegex(ValueError, CODE+' image'):
                    visual.validate(self.second, self.rows, self.numeric, self.spec)

    def rejected(self, doc, error):
        # Recompute the digest so each failure exercises the specific review rule.
        doc['digest'] = identity(doc['records'])
        with second_plates(), self.assertRaisesRegex(ValueError, error):
            visual.validate(doc, self.rows, self.numeric, self.spec)

    def test_no_scores_or_other_outcomes_in_gap(self):
        for status in ('repeat', 'open', 'alternative'):
            with self.subTest(status=status):
                doc = deepcopy(self.second)
                view(doc)['followUp']['status'] = status
                self.rejected(doc, CODE+' inconsistent reverse availability')
        edits = {
            'missing alert detail': lambda v: v.pop('followUp'),
            'image': lambda v: v.update(imageSHA256='0'*64),
            'inconsistent gap': lambda v: v['check'].update(controls=[None]*7+[0]),
            'missing reverse': lambda v: v['check'].update(offsetOpposite=[0]+[None]*7),
        }
        for error, edit in edits.items():
            with self.subTest(error=error):
                doc = deepcopy(self.second)
                edit(view(doc))
                self.rejected(doc, CODE+' '+error)
        doc = deepcopy(self.second)
        view(doc)['check']['opposite'] = 0
        view(doc)['followUp']['status'] = 'repeat'
        self.rejected(doc, CODE+' missing reverse')

    def test_full_opposite_look_cannot_claim_a_gap(self):
        doc = deepcopy(self.second)
        right = view(doc, 'Right')
        self.assertEqual(right['sha256'][:8], RIGHT)
        shape = next(r['shape'] for r in self.rows if r['id'] == WINDOW)
        self.assertEqual(view(self.numeric, 'Right')['valid'], math.prod(shape))
        right['check'] = deepcopy(view(doc)['check'])
        right['followUp']['status'] = 'missing'
        self.rejected(doc, RIGHT+' inconsistent gap')

    def test_second_reading_as_primary_in_memory_only(self):
        # Supply the supplementary receipt as primary without changing the signed register or files.
        with second_plates(), patch.object(visual, 'path', return_value=SECOND):
            alternate = visual.export({JOB: self.rows})
        self.assertEqual(alternate['summary']['views'], 16)
        self.assertEqual(alternate['summary']['alerts'], 9)
        alerts = alternate['alerts']
        self.assertEqual([a['id'] for a in alerts if a['window'] == WINDOW], [RIGHT])
        context = dict(visual=list(alerts), pyramid=[], finding=[])
        priorities = dict(scale=[], records={'visual:'+a['id']: dict(window=a['window'], grade='white')
                                             for a in alerts})
        numeric = dict(runs=[r for r in read(review.STATUS)['runs'] if r['job'] == JOB])
        sources = {review.STATUS: numeric, visual.INDEX: alternate}
        with patch.object(gallery, 'read', side_effect=lambda p: sources[p] if p in sources else read(p)), \
                patch.object(gallery, 'second_reading', return_value={}):
            files = gallery.files(context, priorities, write=False)
            rows = json.loads(files[gallery.OUTPUT])['rows']
            key = 'visual:'+CODE
            self.assertFalse(any(key in row['keys'] or key == row['atlas'] for row in rows))
            gap, = [r for r in rows if r['id'] == view(self.second)['sha256'][:16]]
            self.assertEqual(gap['note'], view(self.second)['observation']['note'])
            self.assertNotIn('detail', gap)
            self.assertNotIn('point', gap)
            self.assertIsNone(gap['grade'])
            context['visual'].append(dict(id=CODE, window=WINDOW, look='Left', image='unused.svg'))
            priorities['records'][key] = dict(window=WINDOW, grade='white')
            with self.assertRaisesRegex(ValueError, 'Unlinked alert '+WINDOW+' Left'):
                gallery.files(context, priorities, write=False)

    def test_official_position_and_grade_survive_supplement(self):
        export = visual.export({JOB: self.rows})
        self.assertEqual(export['summary']['alerts'], 7)
        first = view(self.first)
        alert, = [a for a in export['alerts'] if a['id'] == CODE]
        registered, = [a for a in read(visual.INDEX)['alerts'] if a['id'] == CODE]
        self.assertEqual(registered, alert)
        self.assertEqual(alert['note'], first['observation']['note'])
        key = 'visual:'+CODE
        priorities = read(gallery.ATLAS/'priorities.json')
        self.assertEqual(priorities['records'][key]['grade'], 'white')
        context = read(gallery.ATLAS/'context.json')
        files = gallery.files(context, priorities, write=False)
        row, = [r for r in json.loads(files[gallery.OUTPUT])['rows'] if r['id'] == first['sha256'][:16]]
        self.assertEqual((row['window'], row['side']), (WINDOW, 'Left'))
        self.assertEqual((row['point'], row['detail']), ([273, 200], alert['image']))
        self.assertEqual((row['atlas'], row['grade']), (key, 'white'))
        self.assertIn(key, row['keys'])
        self.assertEqual(row['second']['note'], view(self.second)['observation']['note'])
        self.assertEqual(row['second']['source'], SECOND.relative_to(ROOT).as_posix())
        self.assertNotIn('point', row['second'])
        self.assertNotIn('grade', row['second'])
        published, = [r for r in read(gallery.OUTPUT)['rows'] if r['id'] == row['id']]
        for field in ('point', 'grade', 'atlas', 'note', 'detail'):
            self.assertEqual(row[field], published[field])
