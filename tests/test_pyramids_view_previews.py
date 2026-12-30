"""Browse images stay bound to the reviewed look and do not require a cache in CI."""
from base64 import b64decode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

from tools import view_previews as previews


class PreviewTest(unittest.TestCase):
    def test_registered_views_check_without_numeric_imports_or_cache(self):
        root = Path(__file__).resolve().parents[1]
        status = json.loads((root/'research/review/status.json').read_bytes())
        records = [r for run in status['runs'] for r in json.loads(
            (root/run['source']).read_bytes())['records']]
        with patch.dict('sys.modules', {'tools.visual_sheets': None, 'cv2': None,
                                        'scipy': None, 'numpy': None, 'PIL': None}):
            files = previews.ensure(records)
        visual = json.loads((root/'research/review/visual.json').read_bytes())
        signed = [v['sha256'] for run in visual['runs'] for r in json.loads(
            (root/run['source']).read_bytes())['records'] for v in r['views'].values()]
        self.assertCountEqual(files.keys(), signed)
        for sha, digest in files.items():
            self.assertEqual(previews.path(sha).name, sha[:16]+'.svg')
            self.assertEqual(digest, sha256(previews.path(sha).read_bytes()).hexdigest())

    def fixture(self):
        from PIL import Image
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        source = folder/'strip.png'
        image = Image.new('L', (1600, 400), 32)
        image.paste(0, (400, 0, 800, 400))
        image.paste(220, (800, 0, 1600, 400))
        image.save(source)
        sha = sha256(image.tobytes()).hexdigest()
        record = dict(id='sample', window=[10, 23, 1600, 400], shape=[400, 800],
                      views=dict(Left=None, Right=dict(valid=240000)),
                      sha256=dict(Left='0'*64, Right=sha))
        for target, value in [('tools.view_previews.VIEWS', folder/'views'),
                              ('tools.visual_sheets.location', lambda key, side: source)]:
            obj = patch(target, value)
            obj.start()
            self.addCleanup(obj.stop)
        return source, record, previews.path(sha)

    def test_only_missing_usable_looks_are_rendered_and_gaps_stay_black(self):
        from PIL import Image
        source, r, file = self.fixture()
        r['job'] = 'B079-008'
        with self.assertRaisesRegex(previews.MissingPreview, 'replay --id B079-008 --download'):
            previews.ensure([r])
        self.assertEqual(list(previews.ensure([r], write=True)), [r['sha256']['Right']])
        self.assertFalse(previews.path(r['sha256']['Left']).exists())
        root = ElementTree.fromstring(file.read_bytes())
        self.assertEqual(root.get('data-source-sha256'), r['sha256']['Right'])
        layers = [Image.open(BytesIO(b64decode(elem.get('href').split(',')[1])))
                  for elem in root.findall('{http://www.w3.org/2000/svg}image')]
        jpeg, mask = layers
        self.assertEqual(jpeg.size, (608, 304))
        self.assertEqual(mask.size, jpeg.size)
        self.assertLess(jpeg.getpixel((70, 50)), jpeg.getpixel((500, 50)))
        alpha = mask.convert('RGBA')
        self.assertEqual(alpha.getpixel((210, 50)), (0, 0, 0, 255))
        self.assertEqual(alpha.getpixel((500, 50))[-1], 0)
        source.unlink()
        previews.ensure([r], write=True)

    def test_reject_modified_documents_changed_projection_and_ambiguous_names(self):
        _, r, file = self.fixture()
        previews.ensure([r], write=True)
        for other in (dict(r, shape=[400, 801]), dict(r, window=[11, 23, 1600, 400])):
            with self.assertRaises(ValueError):
                previews.ensure([other])
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            previews.ensure([r, r])
        raw = file.read_bytes()
        for bad in (raw.replace(b'</svg>', b'<script/></svg>'),
                    raw.replace(b'Right', b'Left'), raw.replace(b'base64,', b'base64,X', 1),
                    raw.replace(r['sha256']['Right'].encode(), b'a'*64)):
            file.write_bytes(bad)
            with self.assertRaises(ValueError):
                previews.ensure([r], write=True)
            self.assertEqual(file.read_bytes(), bad)

    def test_missing_and_unverified_sources_never_publish(self):
        source, r, file = self.fixture()
        r['sha256']['Right'] = 'a'*64
        with self.assertRaisesRegex(ValueError, 'checksum'):
            previews.ensure([r], write=True)
        source.unlink()
        r['job'] = 'B079-008'
        with self.assertRaisesRegex(FileNotFoundError, 'sample Right.*replay --id B079-008 --download'):
            previews.ensure([r], write=True)
        self.assertFalse(file.parent.exists())
        for unsafe in ('../bad', 'f'*16, 'x'*64):
            with self.assertRaises(ValueError):
                previews.path(unsafe)
