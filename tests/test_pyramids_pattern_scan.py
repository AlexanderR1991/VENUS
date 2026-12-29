"""Use temporary, synthetic GeoTIFFs to check registration and gap handling."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import rasterio
from rasterio.transform import from_origin

from tools.module_rows import inject
from tools.pattern_scan import scan


class GeoTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.base = np.full((256, 320), 90, dtype='f')
        self.image = inject(self.base, (88, 128), (48, 0))

    def tile(self, z, name='test', x=300000, y=4000000, dx=25, dy=25):
        path = self.root/(name+'.tif')
        with rasterio.open(path, 'w', driver='GTiff', width=z.shape[1], height=z.shape[0],
                           count=1, dtype='float32', crs='EPSG:32636', nodata=-9999.,
                           transform=from_origin(x, y, dx, dy)) as tif:
            tif.write(z, 1)
        return path

    def test_control_and_projection(self):
        data = scan(self.tile(self.image), 'radar', self.tile(self.base, 'other'))
        json.dumps(data, allow_nan=False)
        row, = data['modules']['hits']
        self.assertEqual(len(row['xy_m']), 4)
        self.assertEqual(row['xy_m'][0],
                         [300000+25*(row['x']+.5), 4000000-25*(row['y']+.5)])
        self.assertFalse(row['opposite']['passed'])

    def test_missing_and_duplicate(self):
        path = self.tile(self.image)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            scan(path, 'radar', path)
        self.base[:, 75:100] = -9999
        row, = scan(path, 'radar', self.tile(self.base, 'other'))['modules']['hits']
        self.assertIsNone(row['opposite'])

    def test_invalid_registration(self):
        with self.assertRaisesRegex(ValueError, 'registered'):
            scan(self.tile(self.image), 'radar', self.tile(self.base, 'other', x=300025))
        with self.assertRaisesRegex(ValueError, 'square'):
            scan(self.tile(self.image, dy=30), 'radar')

    def test_elevation(self):
        y, x = np.indices(self.base.shape)
        z = 60*np.exp(-((x-120)**2+(y-100)**2)/20)
        data = scan(self.tile(z), 'relief')
        peak, = data['rings']['hits']
        self.assertEqual(peak['xy_m'], [303012.5, 3997487.5])
        z[10, 10] = -9999
        with self.assertRaisesRegex(ValueError, 'complete'):
            scan(self.tile(z), 'relief')
