"""Run the actual scanner on projected rasters including a four-tile junction."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import rasterio
from rasterio.transform import from_origin

from tools.pyramid_scan import giza_profile, measure


def write(path, data, crs='EPSG:32633', nodata=None):
    with rasterio.open(path,'w',driver='GTiff',width=data.shape[1],height=data.shape[0],
                       count=1,dtype=data.dtype,crs=crs,nodata=nodata,
                       transform=from_origin(500000,6000000,25,25)) as dst:
        dst.write(data,1)


class TestWindows(unittest.TestCase):
    def test_one_independent_ratio(self):
        profile = giza_profile(5776*.0254, 9068.8*.0254)
        self.assertAlmostEqual(profile['delta']['Cheops'], 0)
        self.assertAlmostEqual(profile['slope_deg'], 51.86661, places=4)
        self.assertLess(profile['delta']['Chephren'], 0)
        self.assertGreater(profile['delta']['Mykerinos'], 0)

    def test_geo(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            y,x = np.mgrid[-512:512,-512:512]
            d = np.maximum(abs(x),abs(y))
            dem = (300 + 220*np.maximum(0,1-d/26)).astype('f')
            a,b = folder/'base.tif',folder/'missing.tif'
            write(a,dem)
            dem[511,512] = -9999
            write(b,dem,nodata=-9999)
            out = folder/'results.jsonl'
            cmd = [sys.executable,'-m','tools.pyramid_scan',str(a),str(b),'--kind','dem',
                   '--jobs','2','--tile','256','--max-side','80','--out',str(out)]
            subprocess.run(cmd,check=True)
            data,masked = map(json.loads,out.read_text().splitlines())
            self.assertEqual(len(data['hits']),1)
            p = data['hits'][0]
            self.assertAlmostEqual(p['easting_m'],512812.5,delta=30)
            self.assertAlmostEqual(p['northing_m'],5987187.5,delta=30)
            self.assertAlmostEqual(p['side_m'],1300,delta=100)
            self.assertAlmostEqual(p['relief'],220,delta=12)
            self.assertEqual(data['counts']['pixels'],1024**2)
            self.assertEqual(data['counts']['tiles'],16)
            self.assertFalse(masked['hits'])
            self.assertEqual(masked['counts']['valid'],1024**2-1)

    def test_calibration(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'scaled.tif'
            y,x = np.mgrid[-128:128,-128:128]
            raw = 500 - 200*np.maximum(0,1-np.maximum(abs(x),abs(y))/16)
            write(path,raw.astype('f'))
            with rasterio.open(path,'r+') as dst:
                dst.scales, dst.offsets = (-.5,), (800.,)
            rows = measure(path,'dem')['hits']
            self.assertEqual(len(rows),1)
            self.assertAlmostEqual(rows[0]['relief'],100,delta=2)
            self.assertNotIn('giza_profile', rows[0])
            with rasterio.open(path, 'r+') as dst:
                dst.set_band_unit(1, 'm')
            hit = measure(path, 'dem')['hits'][0]
            self.assertAlmostEqual(hit['giza_profile']['height_over_side'],
                                   hit['relief']/hit['side_m'])
            with rasterio.open(path, 'r+') as dst:
                dst.set_band_unit(1, 'ft')
            self.assertNotIn('giza_profile', measure(path, 'dem')['hits'][0])

    def test_sar_and_crs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'test.tif'
            y,x = np.mgrid[-256:256,-256:256]
            a = np.where(np.maximum(abs(x),abs(y))<=28,
                         np.where(abs(x)>abs(y),160+25*np.sign(x),105-10*np.sign(y)),40)
            a = a.astype('uint8')
            write(path,a)
            out = measure(path,'radar',tile=256,max_side=80)
            self.assertEqual(len(out['hits']),1)
            self.assertNotIn('relief',out['hits'][0])
            self.assertNotIn('giza_profile',out['hits'][0])
            a[256,256] = 0
            write(path,a)
            self.assertFalse(measure(path,'radar',nodata=0)['hits'])
            write(path,a,crs='EPSG:4326')
            with self.assertRaises(ValueError):
                measure(path,'radar')

    def test_giza_scene(self):
        from tools.giza_pilot import plant
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'layout.tif'
            raw = np.full((480, 540), 125., dtype='f')
            picture, truth = plant(raw, 64, 30)
            write(path, picture.astype('uint8'))
            output = Path(tmp)/'results.jsonl'
            subprocess.run([sys.executable, '-m', 'tools.pyramid_scan', str(path),
                            '--kind', 'giza', '--out', str(output)], check=True)
            data = json.loads(output.read_text())
            self.assertGreater(data['counts']['pairs'], 0)
            fit = data['giza']['refined']
            self.assertTrue(fit['layout'])
            self.assertFalse(fit['reflected'])
            self.assertEqual(len(data['hits']), int(data['giza']['coarse']['layout']))
            c = fit['points']['C']
            self.assertAlmostEqual(c['easting_m'], 500000 + (truth[2].real+.5)*25, delta=60)
            self.assertAlmostEqual(c['northing_m'], 6000000 - (truth[2].imag+.5)*25, delta=60)
            with self.assertRaises(ValueError):
                measure(path, 'giza', tile=256)
            write(path, raw)
            with self.assertRaises(ValueError):
                measure(path, 'giza')
