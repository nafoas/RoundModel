"""tools/three_maps.py: the strand direction read from a picture, and his colour's smoothing over his surface."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import three_maps as tm  # noqa: E402


def test_strands_running_one_way_are_read_that_way():
    H = W = 160
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    for deg in (0, 30, 75, 120):
        t = np.radians(deg)
        across = -np.sin(t) * xx + np.cos(t) * yy                  # distance across strands running at `deg`
        L = 180 + 25 * np.sin(2 * np.pi * across / 4.0)             # strands 2 px wide, 4 px apart
        rgb = np.repeat(L[..., None], 3, -1)
        theta, coh = tm.grain_in_picture(rgb)
        c = theta[40:120, 40:120]
        got = np.degrees(0.5 * np.angle(np.exp(2j * c).mean())) % 180
        assert min(abs(got - deg), 180 - abs(got - deg)) < 3
        assert np.median(coh[40:120, 40:120]) > 0.8


def test_smoothing_on_his_surface_keeps_an_even_colour_even():
    R, C = 720, 1440
    val = np.full((R, C, 3), 5.0)
    w = np.zeros((R, C)); w[200:500, 100:700] = 1.0
    sm, den = tm._smooth_sphere(np.where(w[..., None] > 0, val, 0.0), w, 8.0)
    inside = den > 0.05
    assert np.allclose(sm[inside], 5.0, atol=1e-6)
