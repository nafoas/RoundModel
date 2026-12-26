"""Regularizer step 4's blend trial (tools/border_blend.py): the minimum cut, the line's length, the grid shift."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import border_blend as bb  # noqa: E402


def grid_edges(h, w):
    idx = np.arange(h * w).reshape(h, w)
    return np.concatenate([np.stack([idx[:, :-1].ravel(), idx[:, 1:].ravel()], 1),
                           np.stack([idx[:-1].ravel(), idx[1:].ravel()], 1)])


def test_the_cut_runs_where_crossing_is_cheapest():
    # a 6 x 8 strip: left column tied to one photo, right column to the other; crossing between columns 4 and 5 is
    # cheap, everywhere else dear, so every row is cut there
    h, w = 6, 8
    edges = grid_edges(h, w)
    a, b = edges[:, 0], edges[:, 1]
    horiz = (b - a) == 1
    cap = np.where(horiz & (a % w == 4), 1, 50).astype(np.int32)
    src = np.arange(h) * w
    snk = np.arange(h) * w + (w - 1)
    side = bb.min_cut(h * w, edges, cap, src, snk).reshape(h, w)
    assert side[:, :5].all() and not side[:, 5:].any()


def test_tied_cells_keep_their_side():
    h, w = 4, 5
    edges = grid_edges(h, w)
    cap = np.full(len(edges), 10, np.int32)
    side = bb.min_cut(h * w, edges, cap, np.array([0, 5, 10, 15]), np.array([4, 9, 14, 19])).reshape(h, w)
    assert side[:, 0].all() and not side[:, -1].any()


def test_line_length_counts_each_step_by_its_size():
    lab = np.full((4, 6), 1)
    lab[:, 3:] = 2                                          # a straight north-south line, 4 cells long
    rows_mm = np.full(4, 0.1)
    cols_mm = np.full(4, 0.05)
    assert np.isclose(bb.line_length(lab, 1, 2, rows_mm, cols_mm), 4 * 0.1 + 4 * 0.1)   # and where columns wrap
    lab2 = np.full((4, 6), 1)
    lab2[2:] = 2                                            # an east-west line, 6 cells long
    assert np.isclose(bb.line_length(lab2, 1, 2, rows_mm, cols_mm), 6 * 0.05)
    assert bb.line_length(lab2, 1, 3, rows_mm, cols_mm) == 0.0


def test_shifted_wraps_columns_and_fills_rows():
    a = np.arange(12).reshape(3, 4)
    assert (bb.shifted(a, 0, 1, -1)[:, -1] == a[:, 0]).all()
    out = bb.shifted(a, 1, 0, -1)
    assert (out[:-1] == a[1:]).all() and (out[-1] == -1).all()


def test_parameters_are_the_ones_fixed_before_the_first_run():
    assert (bb.CUT_MM, bb.COS_MIN, bb.TENSOR_MM, bb.LENGTH_COST, bb.SHARE, bb.CLEAR_CELLS) == (1.5, 0.35, 0.4, 0.1,
                                                                                               0.5, 6)
    import seam_optimizer as so
    assert bb.FADE_DEG == so.FADE_DEG and bb.SMOOTH_CELLS == so.SMOOTH_SEAM_CELLS["colour"]


def test_fit_spread_reads_back_the_builds_spread():
    """A change spread as the build spreads it (fine_surface.upsample) is read back cell by cell."""
    import fine_surface as fs
    yy, xx = np.mgrid[0:24, 0:32]
    v = np.stack([np.sin(yy / 3.0) * 6, np.cos(xx / 4.0) * 5, (yy - xx) / 4.0], -1)
    mine = np.zeros((24, 32), bool); mine[3:20, 4:28] = True
    ups = np.stack([fs.upsample(v[..., c], mine) for c in range(3)], -1)
    rr, cc = np.nonzero(np.repeat(np.repeat(mine, fs.F, 0), fs.F, 1))  # every fine cell of the photo's cells
    obs = ups[rr, cc].astype(float)
    flat = np.zeros_like(obs)
    for c in range(3):                                            # one value per build cell: the reader's old way
        g = np.zeros((24, 32)); n = np.zeros((24, 32))
        np.add.at(g, (rr // fs.F, cc // fs.F), obs[:, c]); np.add.at(n, (rr // fs.F, cc // fs.F), 1)
        flat[:, c] = (g / np.maximum(n, 1))[rr // fs.F, cc // fs.F]
    _, up = bb.fit_spread(obs, np.ones(len(rr), bool), rr, cc, mine)
    assert np.abs(up - obs).max() < 0.25 * np.abs(flat - obs).max()
    assert np.abs(up - obs).max() < 0.1
