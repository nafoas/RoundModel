"""Bnuy Anatomy Regularizer step 0 (owner, 2026-12-24): one pixel size over all of him (tools/fine_surface.py).
Synthetic checks only: each photo pixel's points average back to that pixel exactly (no made-up colour), slopes
are spread and depth jumps are not, averaging down is a plain average, and the pixel-size measure is right."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import fine_surface as fs  # noqa: E402
import pixel_models as px  # noqa: E402


def _plane(H=6, W=7, step_cm=0.016):
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    return np.dstack([xx * step_cm, yy * step_cm, np.zeros((H, W))])


def test_each_pixel_becomes_k_by_k_points_that_average_back_to_it_exactly():
    X = _plane()
    seen = np.ones(X.shape[:2], bool); seen[0, 0] = False
    for k in (2, 3):
        pts, par = fs.subpixels(X, seen, k)
        assert set(np.bincount(par)[np.unique(par)]) == {k * k}
        col = np.random.default_rng(k).integers(0, 256, (X.shape[0] * X.shape[1], 3)).astype(float)
        for p in np.unique(par):
            assert np.array_equal(col[par][par == p].mean(0), col[p])        # nothing mixed between pixels
        p = pts[par == 2 * X.shape[1] + 3]                                    # an inner pixel: spread over its own
        assert np.allclose(p.mean(0), X[2, 3]) and np.ptp(p[:, 0]) < 0.016   # footprint, not past it


def test_a_slope_is_spread_and_a_depth_jump_is_not():
    H, W = 12, 20
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    z = np.where(xx < 10, 0.0, 1.0) + np.where(yy > 5, (yy - 5) * 0.2, 0.0)  # a 1 cm step, and a steep slope
    X = np.dstack([xx * 0.016, yy * 0.016, z])
    pts, par = fs.subpixels(X, np.ones((H, W), bool), 3)
    ext = lambda y, x: np.ptp(pts[par == y * W + x], axis=0)
    assert ext(2, 9)[2] == 0 and ext(2, 10)[2] == 0                          # never toward the far side of a jump
    assert ext(2, 9)[0] < ext(2, 4)[0]                                        # (only toward its own side)
    assert ext(8, 4)[2] > 0.1                                                 # along the slope: spread


def test_averaging_down_is_a_plain_average_over_his_own_pixels():
    img = np.zeros((40, 40, 3)); img[::2, ::2] = 200; img[1::2, 1::2] = 200
    out = fs.average_down(img, np.ones((40, 40), bool), 2.0)
    assert np.allclose(out, 100.0)


def test_pixel_size_on_him():
    X = _plane(step_cm=0.016)
    X[..., 1] *= 2.0                                                          # 0.16 mm across, 0.32 mm down
    f = fs.footprint_mm(X, np.ones(X.shape[:2], bool))
    assert np.allclose(f, np.sqrt(0.16 * 0.32))


def test_upsampling_a_smooth_field_stays_on_it_and_respects_the_part():
    R, C = px.grid_shape()
    a = np.fromfunction(lambda i, j: i * 0.01 + j * 0.001, (R, C))
    u = fs.upsample(a, np.ones((R, C), bool))
    i = np.arange(1600, 1604)
    exact = ((i[:, None] + 0.5) / fs.F - 0.5) * 0.01 + ((i[None] + 0.5) / fs.F - 0.5) * 0.001
    assert np.abs(u[1600:1604, 1600:1604] - exact).max() < 1e-5
    mask = np.zeros((R, C), bool); mask[100:110, 100:110] = True
    v = fs.upsample(np.where(mask, 5.0, 99.0), mask)
    assert np.nanmax(v) == 5.0 and np.isnan(v[0, 0])                         # nothing from outside the part


def test_fine_cells_are_at_most_his_pixel_size_where_he_is():
    assert np.radians(fs.cell_deg()) * 11.84 * 10 < fs.TARGET_MM             # his farthest point is 11.84 cm out


def test_a_crack_the_build_left_stays_a_crack():
    """Within one photo, a depth jump between two cells is not bridged: every fine cell is on one side or the other
    (no wall made up between them); a gentle slope is followed smoothly."""
    R, C = px.grid_shape()
    rB = np.full((R, C), np.nan)
    rows, cols = slice(350, 370), slice(700, 740)
    rB[rows, cols] = 8.0
    rB[rows, 720:740] = 10.0                                                    # a 2 cm step at column 720
    rB[360:370, 700:720] += np.linspace(0, 0.05, 20)[None]                      # and a gentle slope
    mine = np.isfinite(rB)
    out = fs.surface_between(rB, mine, np.zeros(3))
    f = out[350 * fs.F:370 * fs.F, 700 * fs.F:740 * fs.F]
    assert np.isfinite(f).all()
    near_8, near_10 = np.abs(f - 8.0) < 0.06, np.abs(f - 10.0) < 1e-3
    assert (near_8 | near_10).all()                                             # nothing in between
    slope = out[365 * fs.F, 702 * fs.F:718 * fs.F]
    assert np.all(np.diff(slope) >= -1e-6) and slope[-1] > slope[0]             # follows the slope


def test_surface_facing_points_out_of_him_everywhere_on_a_ball():
    th, ph = np.meshgrid(np.linspace(0.3, 2.8, 40), np.linspace(-3, 3, 80), indexing="ij")
    X = np.stack([np.sin(th) * np.sin(ph), np.cos(th), np.sin(th) * np.cos(ph)], -1) * 5
    n = fs.normals_of(X, np.ones(th.shape, bool), np.zeros(3))
    assert np.sum(n * X / 5, -1).min() > 0.99                               # edges included


def test_a_finer_layer_knows_which_build_it_was_made_from():
    own = np.zeros((4, 5), np.int16); r = np.full((4, 5), 7.0); r[0, 0] = np.nan
    a = fs.fingerprint(own, r)
    assert a == fs.fingerprint(own.copy(), r.copy())
    r2 = r.copy(); r2[2, 2] += 1e-6
    own2 = own.copy(); own2[1, 1] = 3
    assert a != fs.fingerprint(own, r2) and a != fs.fingerprint(own2, r)
