"""Form-independent local diagnostics for a full 384-pixel direction field.

The primary look selects one 48-pixel square. Its top-left coordinates stay
fixed in the opposite look. Scores compare with the respective field and are
neither probabilities nor evidence for the origin of the radar pattern.
"""
import numpy as np
from PIL import Image, ImageDraw

N, SIZE, STEP = 384, 48, 24
OFFSETS = [(dx, dy) for dy in (-SIZE, 0, SIZE) for dx in (-SIZE, 0, SIZE) if dx or dy]


def _field(field):
    a = np.asarray(field, dtype=np.float64)
    if a.shape != (N, N) or not ((a >= 1) & (a <= 255)).all():
        raise ValueError('Expected a complete 384 x 384 FMAP field in [1, 255]')
    return a


def _scores(field):
    # 225 half-overlapping windows, including all four corners. Differences
    # are computed only within each window, without padding across seams.
    patches = np.lib.stride_tricks.sliding_window_view(_field(field), (SIZE, SIZE))[::STEP, ::STEP]
    axes = (-2, -1)
    roughness = sum(np.abs(np.diff(patches, axis=k)).mean(axis=axes) for k in axes) / 2
    features = np.stack((patches.mean(axis=axes), patches.std(axis=axes), roughness))
    dev = np.abs(features - np.median(features, axis=(1, 2), keepdims=True))
    mad = np.median(dev, axis=(1, 2), keepdims=True)
    # A one-DN floor prevents division by zero for uniform backgrounds.
    z = dev / np.maximum(1., 1.4826 * mad)
    return np.sqrt(np.sum(z*z, axis=0)).round(5)


def detail(field, other=None):
    """Report one maximum and eight adjacent non-overlapping controls per view.

    x,y are zero-based, relative to the field's upper left corner. Ties use
    row-major order. Missing neighbourhoods are null, measured zeros are 0.
    """
    own = _scores(field)
    j, i = np.unravel_index(own.argmax(), own.shape)
    x, y = int(i)*STEP, int(j)*STEP
    reverse = None if other is None else _scores(other)

    def value(scores, u, v):
        if scores is None or min(u, v) < 0 or max(u, v) > N-SIZE:
            return None
        return float(scores[v//STEP, u//STEP])

    def controls(scores):
        return [value(scores, x+dx, y+dy) for dx, dy in OFFSETS]

    return dict(x=x, y=y, size=SIZE, score=value(own, x, y), opposite=value(reverse, x, y),
                controls=controls(own), offsetOpposite=controls(reverse))


def board(field, other, result):
    """Render an unmodified 1:1 view followed by marked, stretched 1:1 copies.

    Only the marked panels are contrast-stretched (1st–99th percentiles per
    view). An absent reverse panel means no complete registered second field.
    """
    a = _field(field)
    panels = [a] if other is None else [a, _field(other)]
    image = Image.new('RGB', ((1+len(panels))*N, N))
    image.paste(Image.fromarray(a.round().astype('uint8')))
    x, y = result['x'], result['y']
    if (result['size'] != SIZE or x % STEP or y % STEP or min(x, y) < 0 or
            max(x, y) > N-SIZE or (other is None) != (result['opposite'] is None)):
        raise ValueError('Inconsistent detail coordinates or view count')
    for index, z in enumerate(panels, 1):
        lo, hi = np.percentile(z, [1, 99])
        grey = np.clip(18 + (z-lo)*(230/max(hi-lo, 1)), 18, 248)
        panel = Image.fromarray(grey.astype('uint8')).convert('RGB')
        draw = ImageDraw.Draw(panel)
        box = (x, y, x+SIZE-1, y+SIZE-1)
        draw.rectangle(box, outline='#101720', width=3)
        draw.rectangle(box, outline='#ffcd51', width=2)
        image.paste(panel, (index*N, 0))
    return image
