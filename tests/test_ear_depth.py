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


def test_the_smooth_step_rises_from_nothing_to_whole():
    assert ed.smoothstep(np.array([0.0]))[0] == 0.0
    assert ed.smoothstep(np.array([1.0]))[0] == 1.0
    w = ed.smoothstep(np.linspace(0, 1, 50))
    assert (np.diff(w) >= 0).all()


def test_a_side_photo_s_ear_slides_along_its_own_sight_to_the_front_photo_s_ear():
    rng = np.random.default_rng(3)
    C = np.array([-30.0, 16.0, -1.0])                             # a camera on his right side
    P = np.c_[rng.uniform(-6, -1, 100), rng.uniform(15, 18.5, 100), rng.uniform(-3, -1, 100)]
    t0 = np.linalg.norm(P - C, axis=1)
    U = (P - C) / t0[:, None]
    ya = np.arange(15.0, 18.6, 0.1)
    xa = -2.2 - 0.2 * (ya - 15.0)                                 # how far out the front photo's ear reaches
    t, ok = ed.slide(C, U, t0, lambda Q: Q[:, 0] - np.interp(Q[:, 1], ya, xa))
    assert ok.all()
    X = C + t[:, None] * U
    assert np.abs(X[:, 0] - np.interp(X[:, 1], ya, xa)).max() < 1e-6
    d0, d1 = U, (X - C) / np.linalg.norm(X - C, axis=1)[:, None]
    assert np.abs(d0 - d1).max() < 1e-9                           # the same pixel from its own camera


def test_the_ear_shell_runs_from_the_front_rim_round_the_inner_edge_to_the_back_rim():
    # his right ear (outer edge -X): at every height outer edge X -3, inner edge X -1, front edge Z 0, back edge Z -2
    y = np.linspace(15.0, 18.0, 31)
    zf, zk = np.zeros_like(y), np.full_like(y, -2.0)
    xo, xi = np.full_like(y, -3.0), np.full_like(y, -1.0)
    z_of, x_of = ed.shell("ear_right", y, zf, zk, y, xo, xi, 0.5)      # moved 0.5 cm forward
    Y = np.full(3, 16.0)
    assert np.allclose(z_of(Y, np.array([-3.0, -1.0, -2.0])), [0.5, -0.5, -0.5 + np.sqrt(0.75)])
    assert np.allclose(x_of(Y, np.array([0.5, -0.5, -1.5])), [-3.0, -1.0, -3.0])


def test_the_ear_shell_s_front_half_is_flat_where_it_does_not_grow_and_whole_where_it_does():
    y = np.linspace(15.0, 18.0, 31)
    zf, zk = np.zeros_like(y), np.full_like(y, -2.0)
    xo, xi = np.full_like(y, -3.0), np.full_like(y, -1.0)
    grow = lambda Y: np.where(Y < 16.5, 0.0, 1.0)
    z_of, _ = ed.shell("ear_right", y, zf, zk, y, xo, xi, 0.0, grow)
    X = np.array([-3.0, -2.0, -1.0])
    assert np.allclose(z_of(np.full(3, 16.0), X), 0.0)                                  # flat at the front edge
    assert np.allclose(z_of(np.full(3, 17.0), X), [0.0, -1.0 + np.sqrt(0.75), -1.0])     # the whole curve

