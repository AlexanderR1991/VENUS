"""Include the browser's terrain-grid math in the project's pyramid checks."""
from pathlib import Path
import subprocess
import unittest


class GizaScaleTests(unittest.TestCase):
    def test_srtm_grid(self):
        subprocess.run(["node", "tests/test_giza_scale.mjs"],
                       cwd=Path(__file__).resolve().parents[1], check=True, timeout=30)
