"""The line-up (tools/lineup.py; owner 2026-12-16: "Line them up"): each photo turned and shifted by its marks, kept
only if his body agrees too. Synthetic, fast."""
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lineup as L  # noqa: E402
import pixel_models as px  # noqa: E402
import seam_optimizer as so  # noqa: E402

CENTRE = np.array([0.5, 8.3, -3.4])


def test_a_lined_up_placement_puts_every_pixel_where_the_move_does():
    """pixel_models.moved (what every tool reads) and the seam optimizer's move are the same rigid move."""
    rng = np.random.default_rng(1)
    pl = dict(M=rng.normal(size=(3, 3)), shift=rng.normal(size=3))
    P = rng.normal(size=(50, 3))
    q = np.r_[0.3, -0.5, 0.2, 1.0, -2.0, 0.5]
    a = px.room(dict(P=P), px.moved(pl, q, CENTRE))
    b = so.move(px.room(dict(P=P), pl), np.r_[q, 0.0], CENTRE)
    assert np.allclose(a, b)


def test_his_size_never_changes_in_the_line_up():
    rng = np.random.default_rng(2)
    pl = dict(M=np.eye(3) * 1.7, shift=np.zeros(3))
    P = rng.normal(size=(40, 3))
    q = np.r_[0.4, 0.1, -0.3, 2.0, 0.0, 1.0]
    X0, X1 = px.room(dict(P=P), pl), px.room(dict(P=P), px.moved(pl, q, CENTRE))
    d0 = np.linalg.norm(X0[:, None] - X0[None], axis=-1)
    d1 = np.linalg.norm(X1[:, None] - X1[None], axis=-1)
    assert np.allclose(d0, d1)


def test_marks_turned_45_degrees_are_lined_up_again():
    """A face (nose, mouth, two eyes) turned 45 deg about his centre and shifted 5 mm: the fit finds it."""
    Q = np.array([[0.25, 9.7, 5.7], [0.3, 8.3, 5.0], [2.65, 13.6, 1.2], [-3.1, 13.2, 0.9]])
    R = Rotation.from_rotvec([np.radians(45), 0, 0]).as_matrix()
    P = CENTRE + (Q - CENTRE) @ R.T + np.array([0.0, 0.3, -0.4])
    q = L.fit(P, Q, np.ones(4), CENTRE)
    back = so.move(P, np.r_[q, 0.0], CENTRE)
    assert np.linalg.norm(back - Q, axis=1).max() < 0.3          # only the move's own small cost keeps it off


def test_one_mark_does_not_turn_him_further_than_it_asks():
    """With one mark, many turns fit; the cost of moving picks the smallest, never a wild one."""
    Q = np.array([[0.25, 9.7, 5.7]])
    P = Q + np.array([[1.0, 0.0, 0.0]])
    q = L.fit(P, Q, np.ones(1), CENTRE)
    assert np.degrees(np.linalg.norm(q[:3])) < 15
    assert np.linalg.norm(q[3:6]) < 0.6


def test_the_body_check_compares_only_where_both_see_him_head_on():
    R, C = 40, 80
    ref_r = np.full((R, C), 7.0); ref_c = np.full((R, C), 0.9)
    r = np.full((R, C), 7.2); c = np.full((R, C), 0.9)
    c[:, :40] = 0.2                                                 # seen edge-on here: not compared
    r[:, :40] = 50.0
    d, n = L.gap((r, c), [(ref_r, ref_c)])
    assert n == R * 40 and abs(d - 0.2) < 1e-9


def test_the_body_check_takes_each_spot_from_the_first_photo_placed_that_sees_it():
    R, C = 30, 30
    a_r = np.full((R, C), np.nan); a_c = np.full((R, C), np.nan)
    a_r[:, :15] = 6.0; a_c[:, :15] = 0.9                            # the front photo sees the left half
    b_r = np.full((R, C), 9.0); b_c = np.full((R, C), 0.9)          # the next one everything
    r = np.full((R, C), 6.0); c = np.full((R, C), 0.9)
    d, n = L.gap((r, c), [(a_r, a_c), (b_r, b_c)])
    assert n == R * C and d == 0.0 + np.median(np.r_[np.zeros(R * 15), np.full(R * 15, 3.0)])


def test_too_little_overlap_is_nothing_to_check_against():
    r = np.full((10, 10), 7.0); c = np.full((10, 10), 0.9)
    d, n = L.gap((r, c), [(r.copy(), c.copy())])
    assert n == 100 and d is None                                  # fewer than MIN_CELLS


def test_only_the_photos_the_owner_chose_are_lined_up(tmp_path, monkeypatch):
    """Owner, 2026-12-22: "Line those four up" (08, 09, 03, 07): a photo's move is used only if it is in "applied_to"
    and its body agreed ("kept"); every other photo keeps the place its body gives it."""
    move = [0.1, 0.0, 0.0, 0.5, 0.0, 0.0]
    doc = dict(applied=True, applied_to=["08", "03"],
               photos={"08": dict(kept=True, move=move), "03": dict(kept=False, move=move),
                       "10": dict(kept=True, move=move)})
    path = tmp_path / "lineup.json"
    path.write_text(__import__("json").dumps(doc))
    monkeypatch.setattr(px, "LINEUP", path)
    assert list(px.lineup_moves()) == ["08"]
    doc["applied"] = False
    path.write_text(__import__("json").dumps(doc))
    assert px.lineup_moves() == {}
    assert set(L.USE) == {"08", "09", "03", "07"}
