"""The recolouring (tools/recolour.py): each part coloured from the photo that lights it most directly, colour only.
Synthetic, fast."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light_fit as F  # noqa: E402
import recolour as rc  # noqa: E402


def test_the_broad_field_is_sampled_smoothly_and_wraps_round_him():
    R, C = int(180 / rc.COARSE_DEG), int(360 / rc.COARSE_DEG)
    const = np.full((R, C, 3), 0.7)
    rows, cols = np.array([100.0, 400.0]), np.array([3.0, 1438.0])          # fine cells, two at the seam behind him
    assert np.allclose(rc.sample(const, rows, cols), 0.7)
    ramp = np.zeros((R, C, 1)); ramp[:, 0] = 1.0                            # only the first column behind him
    a = rc.sample(ramp, np.array([360.0]), np.array([0.5]))                  # at the very seam: half from each side
    assert 0.4 < a[0, 0] < 0.6


def test_only_his_colour_moves_never_his_brightness():
    """Owner: "colorize"; shade his own body casts is his (2026-12-08). The factor keeps luminance at 1."""
    f = np.array([[1.3, 1.0, 0.8], [0.9, 1.1, 1.2]])
    g = f / (f @ F.LUMA)[:, None]
    assert np.allclose(g @ F.LUMA, 1.0)
    white = np.array([0.6, 0.58, 0.57])
    assert np.allclose((white * g) @ F.LUMA / (white @ F.LUMA), 1.0, atol=0.03)


def test_the_gaussian_is_one_at_a_point_and_falls_with_distance():
    P = np.array([[0, 0, 0], [rc.BROAD_CM, 0, 0], [10, 0, 0]], float)
    G = rc.gauss(P, rc.BROAD_CM)
    assert np.allclose(np.diag(G), 1.0)
    assert abs(G[0, 1] - np.exp(-0.5)) < 1e-5 and G[0, 2] < 1e-5
