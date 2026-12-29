"""Visual evidence must gate registration and stay separate from numeric hits."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import scan_footprints, survey, survey_review as review, visual_review as visual
from tools.survey_grid import ROOT, identity, read


class VisualTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = visual.method()
        cls.files = survey.products()[0]
        cls.groups = survey.batches(cls.files)
        cls.numeric = read(review.path_for('legacy', review.method()))
        cls.receipt = read(visual.path('legacy', cls.spec))

    def test_every_registered_view_has_evidence_and_counted_mask(self):
        state = visual.export(self.groups)
        self.assertEqual(state, read(visual.INDEX))
        self.assertEqual(state['summary']['addedAreaKm2'], 0)
        self.assertEqual(state['summary']['views'], read(review.STATUS)['summary']['views'])
        self.assertEqual(state['summary'], read(survey.ATLAS/'scan-progress.json')['visual'])
        self.assertEqual(state['alerts'], read(survey.ATLAS/'context.json')['visual'])
        footprint = scan_footprints.build()
        self.assertEqual(set(state['masks']), {row['id'] for row in footprint['windows']})
        for row in footprint['windows']:
            m = state['masks'][row['id']]
            self.assertEqual((row['mask'], row['both']), (m['mask'], m['paired']))
            self.assertEqual(row['validPixels'], m['valid'])
            self.assertEqual(row['sharedPixels'] or 0, m['shared'])

    def test_missing_receipt_blocks_export_and_resumes_before_new_work(self):
        with patch.object(visual, 'method', return_value=dict(self.spec, schema='changed')):
            key = next(survey.queue(self.files, 0, 1))
            self.assertEqual(key, 'legacy')
            result = survey.progress(key, self.groups)
            self.assertEqual(result['action'], 'visual')
            self.assertFalse(result['atlasBuilt'])
            self.assertIn('prepare --id legacy', result['next'])
            with self.assertRaisesRegex(ValueError, 'Missing legacy'):
                review.index(self.groups)

    def test_rehashed_missing_or_inconsistent_evidence_fails(self):
        def first(doc, missing=False):
            return next(v for r in doc['records'] for v in r['views'].values()
                        if 'followUp' in v and (v['check']['opposite'] is None) == missing)
        edits = [
            lambda d: d.update(surveyDigest='stale'),
            lambda d: d['records'][0]['views'].clear(),
            lambda d: d['records'][0]['footprint'].update(mask='0'*288),
            lambda d: first(d).update(imageSHA256='changed'),
            lambda d: first(d)['observation'].update(note='ok'),
            lambda d: first(d).pop('followUp'),
            lambda d: first(d, True)['followUp'].update(status='repeat'),
            lambda d: first(d)['check']['controls'].pop(),
            lambda d: first(d)['followUp'].update(next=''),
            lambda d: first(d)['observation'].update(x=1001),
            lambda d: first(d)['texture'].update(patches=-1),
        ]
        for edit in edits:
            doc = deepcopy(self.receipt)
            edit(doc)
            doc['digest'] = identity(doc['records'])
            with self.assertRaises(ValueError):
                visual.validate(doc, self.groups['legacy'], self.numeric, self.spec)

    def test_reference_corner_count_does_not_saturate_or_dominate(self):
        import numpy as np
        from tools.visual_features import reference
        _, bank, scale, _ = reference()
        self.assertTrue(np.isfinite(scale).all())
        self.assertGreater(scale[6], 1)
        self.assertGreater(np.max(bank[:, 6]*scale[6]), 500)
        self.assertAlmostEqual(bank[:, 6].std(), 1)

    def test_unmarked_sheet_and_controls_from_tracked_image(self):
        from tools.visual_sheets import sheets
        from tools.visual_features import evaluate
        from PIL import Image
        row = next(r for r in self.groups['legacy'] if r['id'] == 'PIA00149')
        item = next(t for t in visual.entries(self.numeric) if t[1]['id'] == row['id'])
        code, source, side = item
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            sheets([item], folder)
            with Image.open(folder/'001.png') as im:
                self.assertGreater(im.size[0], source['shape'][1]//2)
                self.assertIsNotNone(im.crop((6, 27, 774, 411)).getbbox())
            p = folder/'notes.tsv'
            p.write_text((code+'\t500\t500\tnormal\tduplicate\n')*2)
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                visual.notes_file(p)
        result = evaluate(row, source, {code: dict(x=500, y=500)})
        view = result['views'][side]
        self.assertIsNone(view['texture']['maxwell'])
        self.assertIsNone(view['check']['opposite'])
        self.assertEqual(view['check']['offsetOpposite'], [None]*8)
        self.assertGreater(view['texture']['patches'], 0)
        self.assertEqual(result['footprint']['shared'], 0)

    def test_missing_or_changed_display_mask_fails(self):
        def bad(path):
            original = read(path)
            if path == visual.INDEX:
                original['masks'].pop('A22')
            return original
        with patch.object(scan_footprints, 'read', side_effect=bad):
            with self.assertRaisesRegex(ValueError, 'Visual masks'):
                scan_footprints.build(ROOT)


if __name__ == '__main__':
    unittest.main()
