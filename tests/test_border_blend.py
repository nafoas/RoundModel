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
