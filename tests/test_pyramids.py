"""Known geometry and counterexamples. Run from the repository root."""
import unittest
import numpy as np
from tools.pyramids import array_scan, face_score, prepare, square_pixels

Y, X = np.mgrid[-128:128,-128:128].astype('f')


def scene(angle, radius, kind, noise=0, seed=103):
    t = np.deg2rad(angle)
    u = (X*np.cos(t)+Y*np.sin(t))/radius
    v = (Y*np.cos(t)-X*np.sin(t))/radius
    d = np.maximum(abs(u), abs(v))
    if kind == 'radar':
        tones = np.select([u>abs(v), v>=abs(u), -u>abs(v)], [185,95,160], default=115)
        z = np.where(d<=1, tones, 40.)
    else:
        z = 1200 + .04*X - .03*Y + 100*np.maximum(0, 1-d)
    return (z + np.random.default_rng(seed).normal(0, noise, z.shape)).astype('f')


class TestShapes(unittest.TestCase):
    def test_positive(self):
        for kind in ('radar','dem'):
            for angle in (0,17,44,70):
                for radius in (16,28,48):
                    with self.subTest(kind=kind, angle=angle, radius=radius):
                        grid = scene(angle, radius, kind, 2.5 if kind=='radar' else .5)
                        rows, _ = array_scan(grid, kind, tile=128)
                        self.assertEqual(len(rows), 1, rows)
                        p = rows[0]
                        self.assertLess(np.hypot(p['x']-128,p['y']-128), 3.2)
                        self.assertLess(abs(p['side_px']/(2*radius)-1), .15)
                        self.assertLess(abs((p['deg']-angle+45)%90-45), 7)
                        self.assertEqual('relief' in p, kind=='dem')

    def test_tiling_and_single_invalid_pixel(self):
        for kind in ('radar','dem'):
            image = np.pad(scene(17, 28, kind), 256, mode="edge")
            tiled, counts = array_scan(image,kind,tile=384,max_side=80)
            whole, _ = array_scan(image,kind,tile=768,max_side=80)
            self.assertEqual(len(tiled),1)
            self.assertEqual(counts['pixels'],image.size)
            self.assertEqual(len(whole),1)
            for key, value in tiled[0].items():
                self.assertAlmostEqual(value, whole[0][key], delta=.002)
            image[384,385] = np.nan
            self.assertFalse(array_scan(image,kind)[0])

    def test_cone_mesa_crater_slope(self):
        d = np.hypot(X,Y)/36
        r = np.maximum(abs(X),abs(Y))/32
        for z in [1.5*X-Y, np.maximum(0,1-d), np.exp(-2*d*d),
                  np.clip(1-r,0,.4), -np.maximum(0,1-r), np.exp(-40*(d-1)**2)]:
            self.assertFalse(array_scan(z.astype('f'),'dem')[0])

    def test_artifacts(self):
        strip = np.full(X.shape,100,dtype='f')
        strip[60:158,125:132] = np.nan
        strip[182:188,129:135] = np.nan
        for a in [strip, X>0, (X%40==0)|(Y%40==0), abs(X)==abs(Y),
                  np.maximum(abs(X),abs(Y))<30, np.hypot(X,Y)<30,
                  np.random.default_rng(42).normal(110,20,X.shape)]:
            if a.dtype == bool:
                a = np.where(a,185,40)
            self.assertFalse(array_scan(a.astype('f'),'radar')[0])

    def test_fixed_opposite(self):
        z = scene(17,28,'radar')
        for img in (z,255-z):
            self.assertGreater(face_score(*prepare(img),128,128,56,17),.8)
        self.assertEqual(face_score(*prepare(z),50,50,40,17),0)

    def test_metric_void(self):
        a = np.ones((768,3634),dtype='uint8')
        a[:,401] = 0
        out = square_pixels(a,1536)
        self.assertEqual(out.shape,(768,1536))
        self.assertTrue(np.isnan(out).any(axis=1).all())


if __name__ == '__main__':
    unittest.main()
