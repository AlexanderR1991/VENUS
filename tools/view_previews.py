"""Static browse images for signed-off FMAP views. Offline checks use only the stdlib."""
from base64 import b64decode, b64encode
from hashlib import sha256
from html import escape
from pathlib import Path
import re
from struct import pack

VIEWS = Path(__file__).resolve().parents[1] / 'site/media/radar/views'
WIDTH = 608


class MissingPreview(FileNotFoundError):
    """A derived browse image can be created by the atlas builder."""


def path(sha):
    if not isinstance(sha, str) or not re.fullmatch('[a-f0-9]{64}', sha):
        raise ValueError('Expected full lowercase FMAP SHA-256')
    return VIEWS / (sha[:16] + '.svg')


def _size(record):
    h, w = record['shape']
    if min(h, w) <= 0 or h != record['window'][3]:
        raise ValueError('Invalid corrected geometry for ' + record['id'])
    width = min(w, WIDTH)
    return width, round(h / (w / width))


def _svg(record, side, jpeg, mask=b''):
    """One canonical envelope binds the raw pixel hash, projection and browse payload."""
    w, h = _size(record)
    sha = record['sha256'][side]
    if not (jpeg.startswith(b'\xff\xd8') and jpeg.endswith(b'\xff\xd9') and
            b'\xff\xc0\x00\x0b\x08' + pack('>HH', h, w) in jpeg[:512]):
        raise ValueError('Wrong JPEG dimensions or format')
    if mask and not mask.startswith(b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR' + pack('>II', w, h)):
        raise ValueError('Wrong gap mask dimensions or format')
    geometry = ' '.join(map(str, (*record['window'], *record['shape'])))
    size = f'width="{w}" height="{h}"'
    layers = [('jpeg', jpeg)] + ([('png', mask)] if mask else [])
    images = ''.join(f'<image {size} href="data:image/{fmt};base64,{b64encode(raw).decode()}"/>'
                     for fmt, raw in layers)
    title = f'Magellan FMAP · {escape(record["id"])} · {side}'
    checksum = sha256(f'{sha} {geometry} {title} {images}'.encode()).hexdigest()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" {size} viewBox="0 0 {w} {h}" '
            f'data-source-sha256="{sha}" data-geometry="{geometry}" data-checksum="{checksum}">'
            f'<title>{title}</title>{images}</svg>\n').encode()


def _restore_hint(record):
    return 'python -m tools.visual_review replay --id '+record.get('job', 'JOB')+' --download'


def _render(record, side):
    from io import BytesIO
    try:
        from tools.visual_sheets import grid, overview
    except ImportError as exc:
        raise RuntimeError('Install requirements-scan.txt to create missing previews') from exc
    try:
        pixels = grid(record, side)  # load_strip checks source dimensions and the raw DN hash.
    except FileNotFoundError as exc:
        raise FileNotFoundError(f'Restore the verified FMAP strip for {record["id"]} {side} '
                                f'({exc.filename}) before rebuilding previews. Run {_restore_hint(record)}') from exc
    if tuple(record['shape']) != pixels.shape:
        raise ValueError('Unexpected FMAP grid for ' + record['id'])
    image = overview(pixels, pixels.shape[1] / _size(record)[0])
    jpeg, mask = BytesIO(), BytesIO()
    image.save(jpeg, format='JPEG', quality=22, optimize=True)
    if image.getextrema()[0] == 0:
        # overview reserves zero for gaps. Keep these exactly black despite JPEG ringing.
        image.point([0] + [255]*255).save(mask, format='PNG', transparency=255, optimize=True)
    return _svg(record, side, jpeg.getvalue(), mask.getvalue())


def ensure(records, write=False):
    """Check all usable looks, returning source SHA-256 -> SVG SHA-256. Never replace a file."""
    hashes, seen = {}, set()
    for record in records:
        for side in ('Left', 'Right'):
            if record['views'][side] is None:
                continue
            sha = record['sha256'][side]
            target = path(sha)
            if target in seen:
                raise ValueError(f'Ambiguous preview key {target.name}')
            seen.add(target)
            if not target.exists():
                if not write:
                    raise MissingPreview(f'Missing {target.name} for {record["id"]} {side}. '
                                         f'If the FMAP cache is missing, run {_restore_hint(record)}')
                raw = _render(record, side)
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as f:
                    f.write(raw)
            raw = target.read_bytes()
            # Reconstruct the entire document. Reject extra attributes, scripts and external URLs.
            layers = re.findall(rb'href="data:image/(?:jpeg|png);base64,([A-Za-z0-9+/=]+)"', raw)
            try:
                if len(layers) not in (1, 2) or raw != _svg(
                        record, side, *(b64decode(layer, validate=True) for layer in layers)):
                    raise ValueError('Noncanonical SVG or stale checksum')
            except ValueError as exc:
                raise ValueError(f'Invalid preview {target.name}: {exc}') from exc
            hashes[sha] = sha256(raw).hexdigest()
    return hashes
