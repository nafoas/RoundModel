"""tools/holes_one.py: a hole's surface is carried smoothly across from his surface around it."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import holes_one as ho  # noqa: E402


def test_a_hole_in_an_even_surface_is_closed_evenly_and_a_slope_carried_across():
    R, C = 120, 240
    have = np.ones((R, C), bool); have[40:60, 100:130] = False; have[70:75, 0:3] = False; have[70:75, -3:] = False
    r = np.full((R, C), 7.0)
    out = ho.fill_surface(np.where(have, r, 0.0), have)
    assert np.allclose(out[~have], 7.0, atol=1e-9)
    slope = 5.0 + 0.01 * np.arange(R)[:, None] * np.ones((1, C))      # rising row by row: harmonic, kept exactly
    out = ho.fill_surface(np.where(have, slope, 0.0), have)
    assert np.allclose(out[40:60, 100:130], slope[40:60, 100:130], atol=1e-6)
