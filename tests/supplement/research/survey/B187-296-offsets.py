"""Compare all original sight marks against StereoLook and the crater catalogue."""
import runpy
from pathlib import Path


if __name__ == '__main__':
    replay = runpy.run_path(str(Path(__file__).with_name('B079-008-offsets.py')))
    replay['main']('B187-296', stereo_suffix='left-stereo')
