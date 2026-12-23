"""His ears' depth in the front photo from the side photos (tools/ear_depth.py): each front-photo ear pixel only
slides along its own line of sight, so from the front camera nothing changes."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ear_depth as ed  # noqa: E402


def _rays(n=200, seed=0):
    rng = np.random.default_rng(seed)
    C = np.array([0.3, 15.0, 30.0])
    P = np.c_[rng.uniform(-1, 1, n), rng.uniform(16, 18.5, n), rng.uniform(-5, -1, n)]   # a streak along the sight
    t0 = np.linalg.norm(P - C, axis=1)
    return C, (P - C) / t0[:, None], t0


def test_each_point_lands_on_the_ear_s_front_edge_relative_to_its_base():
    C, U, t0 = _rays()
    y = np.arange(14.0, 19.0, 0.1)
    zf = -2.0 - 0.15 * (y - 14.0)                                 # a front edge leaning back
    yb, zb = 16.0, -1.4
    t, ok = ed.solve(C, U, t0, (yb, zb), y, zf)
    assert ok.all()
    X = C + t[:, None] * U
    want = zb + np.interp(X[:, 1], y, zf) - np.interp(yb, y, zf)
    assert np.abs(X[:, 2] - want).max() < 1e-6


def test_points_only_slide_along_their_own_line_of_sight():
    C, U, t0 = _rays(seed=1)
    y = np.arange(14.0, 19.0, 0.1)
    t, _ = ed.solve(C, U, t0, (16.0, -1.0), y, np.full(y.shape, -2.0))
    X0, X1 = C + t0[:, None] * U, C + t[:, None] * U
    d0 = (X0 - C) / np.linalg.norm(X0 - C, axis=1)[:, None]
    d1 = (X1 - C) / np.linalg.norm(X1 - C, axis=1)[:, None]
    assert np.abs(d0 - d1).max() < 1e-9                           # the same pixel from the front camera


def test_a_ray_that_cannot_reach_the_edge_keeps_its_depth():
    C, U, t0 = _rays(n=5, seed=2)
    y = np.arange(14.0, 19.0, 0.1)
    t, ok = ed.solve(C, U, t0, (16.0, -1.0), y, np.full(y.shape, -2.0), lo=-1e-3, hi=1e-3)
    assert np.array_equal(t[~ok], t0[~ok])


def test_the_change_is_nothing_at_the_base_and_whole_up_the_ear():
    assert ed.smoothstep(np.array([0.0]))[0] == 0.0
    assert ed.smoothstep(np.array([1.0 / ed.RAMP * ed.RAMP]))[0] == 1.0
    w = ed.smoothstep(np.linspace(0, 1, 50))
    assert (np.diff(w) >= 0).all()
