"""Calibrated overview plates for independent, unmarked image reading."""

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from tools.edge_trial import load_strip
from tools.pyramids import square_pixels
from tools.survey_measure import location


def grid(record, side):
    raw = load_strip(location(record['id'], side),
                     dict(window=record['window'], sha256=record['sha256'][side]))
    return square_pixels(raw, record['shape'][1])


def overview(data, scale=2):
    # Average only measured cells. Black indicates a hole, not low backscatter.
    h, w = data.shape
    valid = np.isfinite(data)
    shape = (round(w/scale), round(h/scale))
    grey = cv.resize(np.nan_to_num(data), shape, interpolation=cv.INTER_AREA)
    weights = cv.resize(valid.astype('f'), shape, interpolation=cv.INTER_AREA)
    grey /= np.maximum(weights, .00001)
    lo, hi = np.percentile(grey[weights > 0], [1, 99])
    display = np.clip(18 + (grey-lo)*(230/max(hi-lo, 1)), 18, 248)
    return Image.fromarray(np.where(weights > 0, display, 0).astype('uint8'))


def sheets(entries, folder):
    cv.setNumThreads(1)
    folder.mkdir(parents=True, exist_ok=True)
    font = ImageFont.load_default(size=20)
    for n in range(0, len(entries), 6):
        group = entries[n:n+6]
        # Merged east-edge strips may be wider than ordinary 1,536-pixel windows.
        stride = max(780, max(round(r['shape'][1]/2) for _, r, _ in group)+12)
        sheet = Image.new('L', (2*stride, 420*((len(group)+1)//2)), 0)
        draw = ImageDraw.Draw(sheet)
        for i, (code, record, side) in enumerate(group):
            image = overview(grid(record, side))
            x, y = stride*(i % 2), 420*(i//2)
            draw.text((x+6, y+1), code, 255, font=font)
            sheet.paste(image, (x+6, y+27))
        sheet.save(folder/f'{1+n//6:03}.png')



def pair(record, side, x, y):
    """Same 300×300 support in both looks. Never shift the second to improve fit."""
    h, w = record['shape']
    u, v = max(0, min(w-300, x-150)), max(0, min(h-300, y-150))
    a = Image.new('L', (600, 300))
    for j, k in enumerate([side, 'Left' if side == 'Right' else 'Right']):
        if record['views'][k] is None:
            continue
        z = grid(record, k)[v:v+300, u:u+300]
        if np.isfinite(z).any():
            a.paste(overview(z, 1), (300*j, 0))
    return a


def plate(a):
    import base64
    import io
    # Public preview only. Computation and close review use lossless inputs.
    buf = io.BytesIO()
    a.save(buf, format='JPEG', quality=89, optimize=True)
    data = base64.b64encode(buf.getvalue()).decode()
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="600" height="300" viewBox="0 0 600 300">'
            '<title>Magellan FMAP · Sichtprüfung / Gegenblick · 22,5 km je Bild</title>'
            '<image width="600" height="300" href="data:image/jpeg;base64,'+data+'"/></svg>\n')
