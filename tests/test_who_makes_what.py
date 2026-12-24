"""tools/who_makes_what.py: one photo per part (owner, 2026-12-24, "One photo per part, no ranks")."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import who_makes_what as w  # noqa: E402


def _two_photos(R=20, C=40):
    """Photo 0 sees the left half most squarely, photo 1 the right half; both see everything, same surface."""
    x = np.linspace(0, 1, C)[None].repeat(R, 0)
    cos = np.stack([1 - x, x]) * 0.8 + 0.1
    r = np.full((2, R, C), 5.0)
    return r, cos, np.ones((2, R, C), bool)


def test_each_spot_goes_to_the_photo_that_sees_it_most_squarely():
    r, cos, sees = _two_photos()
    lab, _ = w.choose(r, cos, sees, np.full(r.shape[1:], -1), price=0.0)
    assert (lab[:, :19] == 0).all() and (lab[:, 21:] == 1).all()


def test_fixed_cells_never_change_and_kept_empty_stays_empty():
    r, cos, sees = _two_photos()
    fixed = np.full(r.shape[1:], -1)
    fixed[5:8, 30:33] = 0                     # e.g. the front photo's own part, inside photo 1's half
    fixed[10, 10] = -2                        # e.g. an ear cell with nothing in it now
    sees[:, 10, 10] = False
    lab, _ = w.choose(r, cos, sees, fixed)
    assert (lab[5:8, 30:33] == 0).all() and lab[10, 10] == -1


def test_a_small_stray_piece_goes_to_the_photo_around_it():
    r, cos, sees = _two_photos()
    lab, _ = w.choose(r, cos, sees, np.full(r.shape[1:], -1))
    lab[3:5, 35:37] = 0                       # a stray speck of photo 0 inside photo 1's part
    area = np.full(lab.shape, 0.01)
    lab, kept = w.absorb(lab, sees, np.full(lab.shape, -1), area, min_cm2=0.5)
    assert (lab[3:5, 35:37] == 1).all() and not kept


def test_where_parts_meet_measures_how_far_apart_their_surfaces_are():
    r, cos, sees = _two_photos()
    r[1] += 0.2                               # photo 1's surface 2 mm further out
    lab, _ = w.choose(r, cos, sees, np.full(r.shape[1:], -1), price=0.0)
    out = w.border_steps(["a", "b"], lab, r, min_cells=1)
    assert abs(out["a & b"]["apart_mm_median"] - 2.0) < 1e-6
