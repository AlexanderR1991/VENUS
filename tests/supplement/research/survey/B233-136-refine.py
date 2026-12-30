"""Reproduce the strongest refinement with the stencil used in B079-000."""
import runpy
from pathlib import Path


if __name__ == '__main__':
    replay = runpy.run_path(str(Path(__file__).with_name('B079-000-refine.py')))
    replay['main']('B233-136')
