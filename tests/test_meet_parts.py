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
    e = mp.targets(lab, r, 1)
    assert np.allclose(e[:, 20:22], -0.4)        # onto the front photo: all the way
    assert np.allclose(e[:, 48:50], -0.2)        # to photo 2: halfway
    assert np.isnan(e[:, 25:45]).all()           # nothing asked away from its borders


def test_the_front_photo_is_met_only_where_it_saw_him_squarely():
    lab, r = _three()
    cos0 = np.where(lab == 0, 0.2, np.nan)       # the front photo saw that strip edge-on
    e = mp.targets(lab, r, 1, cos0)
    assert np.isnan(e[:, 20:22]).all() and np.allclose(e[:, 48:50], -0.2)


def test_the_bend_meets_the_borders_smoothly_and_leaves_pinned_cells_alone():
    R, C = 40, 80
    e = np.full((R, C), np.nan); e[:, 20:22] = -0.4
    pin = np.zeros((R, C), bool); pin[:8, 60:72] = True
    d = mp.at_cells(mp.solve(e, pin, np.ones((R, C), bool), 5.0), (R, C))
    assert abs(np.median(d[:, 20:22]) + 0.4) < 0.03  # met
    assert np.abs(d[pin]).max() < 0.02               # pinned: not bent
    assert np.abs(np.diff(d, axis=1)).max() < 0.1    # smooth: no step between neighbouring cells
