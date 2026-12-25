"""tools/meet_parts.py: each part bent to meet its neighbours; the front photo never moves (owner, 2026-12-24)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import meet_parts as mp  # noqa: E402


def _three(R=40, C=80):
    """Columns 0-19: the front photo (0) at 5.0 cm; 20-49: photo 1 at 5.4; 50-79: photo 2 at 5.0."""
    lab = np.zeros((R, C), int); lab[:, 20:50] = 1; lab[:, 50:] = 2
    r = np.full((3, R, C), np.nan)
    r[0][:, :20] = 5.0; r[1][:, 10:60] = 5.4; r[2][:, 40:] = 5.0
    return lab, r


def test_a_part_meets_the_front_photo_all_the_way_and_another_part_halfway():
    lab, r = _three()
    e, w = mp.targets(lab, r, 1, weights=True)
    assert np.allclose(e[:, 20:22], -0.4)        # onto the front photo at the join: all the way
    assert np.allclose(e[:, 10:20], -0.4)        # and under the front photo's side of the join, over the band
    assert np.allclose(e[:, 40:60], -0.2)        # to photo 2: halfway, on both sides of the join
    assert np.isnan(e[:, 22:40]).all()           # nothing asked away from its joins
    assert np.isnan(e[:, :10]).all()             # nor where photo 1 has no surface
    assert np.allclose(w[:, 49], 1.0) and np.allclose(w[:, 40], 1 - 9 / mp.BAND)   # firmest at the join, fading


def test_the_front_photo_is_met_only_where_it_saw_him_squarely():
    lab, r = _three()
    cos0 = np.where(lab == 0, 0.2, np.nan)       # the front photo saw that strip edge-on
    e = mp.targets(lab, r, 1, cos0)
    assert np.isnan(e[:, 10:22]).all() and np.allclose(e[:, 48:50], -0.2)


def test_the_bend_meets_the_borders_smoothly_and_leaves_pinned_cells_alone():
    R, C = 720, 80                                   # the whole height, tested round his middle (near his top and
    e = np.full((R, C), np.nan); e[300:420, 20:22] = -0.4   # bottom the grid's columns crowd together and rightly
    pin = np.zeros((R, C), bool); pin[330:390, 60:72] = True  # move together)
    d = mp.at_cells(mp.solve(e, pin, np.ones((R, C), bool), 5.0), (R, C))
    assert abs(np.median(d[300:420, 20:22]) + 0.4) < 0.03   # met
    assert np.abs(d[pin]).max() < 0.02                      # pinned: not bent
    assert np.abs(np.diff(d[200:520], axis=1)).max() < 0.1  # smooth: no step between neighbouring cells


def test_two_parts_meeting_at_different_slopes_share_the_turn_instead_of_folding():
    R, C = 80, 40
    lab = np.ones((R, C), int); lab[40:] = 2
    y = np.arange(R)[:, None] * np.ones((1, C))
    r = np.full((3, R, C), np.nan)
    r[1][:60] = (5.0 + 0.01 * (y - 40))[:60]     # rising toward the join ...
    r[2][20:] = (5.0 - 0.01 * (y - 40))[20:]     # ... and falling away from it: a ridge (a fold) where they meet
    out = np.full((R, C), np.nan)
    for k in (1, 2):
        e, w = mp.targets(lab, r, k, weights=True)
        d = mp.at_cells(mp.solve(e, np.zeros((R, C), bool), np.isfinite(r[k]), 5.0, w), (R, C))
        out[lab == k] = (r[k] + d)[lab == k]
    col = out[:, 20]
    slope = lambda a, b: np.polyfit(np.arange(a, b), col[a:b], 1)[0]
    assert abs(slope(34, 40) - slope(40, 46)) < 0.25 * 0.02     # the turn at the join: under a quarter of before
    assert abs(col[39] - col[40]) < 0.01                        # and they still meet
    assert np.abs(np.diff(col, 2)).max() < 0.01                 # no crease anywhere along the way


def test_three_parts_solved_together_meet_where_all_three_join_and_the_front_photo_never_moves():
    R, C = 720, 120                                  # round his middle, as above
    lab = np.full((R, C), -1); lab[200:520, :40] = 1; lab[200:360, 40:] = 2; lab[360:520, 40:] = 3
    lab[200:520, 100:] = 0                           # the front photo's part
    r = np.full((4, R, C), np.nan)
    r[0][lab == 0] = 5.0
    r[1][150:570, :70] = 5.2; r[2][150:400, 10:] = 4.9; r[3][320:570, 10:] = 5.1   # each photo a bit beyond its part
    pins = {k: np.zeros((R, C), bool) for k in range(4)}
    pins[1][420:470, 5:20] = True                    # e.g. an ear: held exactly
    b = mp.solve_joint(lab, r, pins)
    assert 0 not in b                                # the front photo: never bent
    rb = r.copy()
    for k, dn in b.items():
        rb[k] = r[k] + mp.at_cells(dn, (R, C))
    assert np.abs(mp.at_cells(b[1], (R, C))[pins[1]]).max() == 0.0          # pinned cells: exactly 0
    for k, dn in b.items():                                                 # each part keeps its photo's size
        el = np.radians(90 - (np.arange(dn.shape[0]) + 0.5) * mp.NODE * mp.px.CELL_DEG)
        wgt = np.where(np.isfinite(dn), np.cos(el)[:, None], 0.0)
        assert abs((np.nan_to_num(dn) * wgt).sum() / wgt.sum()) < 1e-6
    ho = mp.hand_over(lab, rb, np.zeros((R, C), bool))
    fin = np.full((R, C), np.nan)
    for k in (0, 1, 2, 3):
        m = lab == k; fin[m] = (rb[k] + ho[k])[m]
    assert np.array_equal(fin[lab == 0], r[0][lab == 0])                    # the front photo: exactly as it was
    for a, b_ in ((1, 2), (1, 3), (2, 3)):                                  # every join between the three: met
        for x, y in ((lab[:, :-1], lab[:, 1:]), (lab[:-1], lab[1:])):
            fa, fb = (fin[:, :-1], fin[:, 1:]) if x.shape[1] == C - 1 else (fin[:-1], fin[1:])
            sel = ((x == a) & (y == b_)) | ((x == b_) & (y == a))
            if sel.any():
                assert np.abs(fa - fb)[sel].max() < 0.01, (a, b_)
    assert np.abs(np.diff(fin[230:500, 5:95], axis=1)).max() < 0.02          # no step anywhere between them
    assert np.abs(np.diff(fin[230:500, 5:95], axis=0)).max() < 0.02
