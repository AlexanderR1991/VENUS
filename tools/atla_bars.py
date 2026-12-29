"""One manually selected example in Atla. This is not a detection or a blind trial."""
import math
import numpy as np

# Pixel centres on the unresampled 778 x 512 PIA00201 PNG, origin at upper left.
BARS = ((505+216j, 541+211j), (507+234j, 529+231j))


def contrast(pixels, a, b, offset=0):
    """Average of three parallel traces minus their two flanks, 5 px either side."""
    normal = 1j*(b-a)/abs(b-a)
    core = a + np.linspace(.2, .8, 19)[:, None]*(b-a)
    line = core + normal*(offset + np.arange(-1, 2))

    def mean(z):
        x, y = np.floor(z.real).astype(int), np.floor(z.imag).astype(int)
        if x.min() < 0 or y.min() < 0 or x.max()+1 >= pixels.shape[1] or y.max()+1 >= pixels.shape[0]:
            raise ValueError('Atla samples outside image')
        fx, fy = z.real-x, z.imag-y
        result = 0.
        for u, wx in [(0, 1-fx), (1, fx)]:
            for v, wy in [(0, 1-fy), (1, fy)]:
                samples = pixels[y+v, x+u]
                if not samples.all():
                    raise ValueError('Gap on Atla profile')
                result += (wx*wy*samples).mean()
        return result

    return float(mean(line) - (mean(line-5*normal)+mean(line+5*normal))/2)


def measure(pixels, tile, shape):
    """Correct east-west distance at the same local scale used by the line scanner."""
    from tools.giza_pilot import location
    if pixels.shape != (512, 778) or tile['id'] != 'PIA00201':
        raise ValueError('Wrong source for hand-picked profiles')
    h, w = pixels.shape
    scale = shape[1]/w
    mid = sum(a+b for a, b in BARS)/4
    lat, lon = location(mid, tile, pixels.shape)
    bars = []
    for a, b in BARS:
        delta = (b-a).real*scale + 1j*(b-a).imag
        bars.append(dict(x1=(a.real+.5)/w, y1=(a.imag+.5)/h, x2=(b.real+.5)/w, y2=(b.imag+.5)/h,
                         km=round(abs(delta)*.075, 3), deg=round(math.degrees(math.atan2(delta.real, -delta.imag)) % 180, 2),
                         contrast=round(contrast(pixels, a, b), 2),
                         shifted=[round(contrast(pixels, a, b, k), 2) for k in (-2, 2)]))
    # Keep both the relative position and the directions. No recentering.
    control = [round(min(contrast(pixels, a+d, b+d) for a, b in BARS), 2)
               for x in (-48, -24, 0, 24, 48) for y in (-48, -24, 0, 24, 48)
               if (d := complex(x, y))]
    item = dict(id='ATLA-2', name_de='Atla · zwei kurze Querlinien', name_en='Atla · two short crossbars',
                grade='green', lat=float(lat), lon=float(lon), width=shape[1], height=shape[0],
                x=(mid.real+.5)/w, y=(mid.imag+.5)/h, bars=bars, image='media/radar/PIA00201.png')
    return item, dict(id=item['id'], source='PIA00201', selected='manual', shifts=control, bars=bars)
