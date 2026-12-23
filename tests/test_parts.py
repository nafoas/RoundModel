"""The plan's way (docs/MORE_PHOTOS.md section 3; owner 2026-12-22: "Build the plan's way"): an ear turned about its
own base, and the body's gentle bend. Synthetic, fast."""
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import parts  # noqa: E402
import pixel_models as px  # noqa: E402
import seam_optimizer as so  # noqa: E402

CENTRE = np.array([0.5, 8.3, -3.4])


def test_the_smallest_turn_takes_one_direction_to_the_other():
    rng = np.random.default_rng(3)
    for _ in range(20):
        a, b = rng.normal(size=3), rng.normal(size=3)
        q = parts.turn_between(a, b)
        got = Rotation.from_rotvec(q).apply(a / np.linalg.norm(a))
        assert np.allclose(got, b / np.linalg.norm(b), atol=1e-9)
        assert np.linalg.norm(q) <= np.pi + 1e-9


def test_an_ear_turns_about_its_base_keeps_its_shape_and_stays_joined_to_his_head():
    base, tip = np.array([1.0, 15.0, -2.0]), np.array([1.0, 17.0, -4.0])        # leaning back 45 deg
    s = np.linspace(-0.2, 1.0, 61)
    X = base + s[:, None] * (tip - base)                                       # along the ear, from his head up
    sel = np.ones(len(X), bool)
    q = parts.turn_between(tip - base, np.array([0.0, 1.0, 0.0]))             # stand it upright
    d = parts.ear_bend(X, sel, base, tip, q)
    Y = X + d
    assert np.allclose(d[s <= 0], 0)                                           # his head and the base: not moved
    top = s >= parts.RAMP
    up = (Y[top] - base) / np.linalg.norm(Y[top] - base, axis=1, keepdims=True)
    assert np.allclose(up, [0, 1, 0], atol=1e-9)                               # the ear upright
    assert np.allclose(np.linalg.norm(Y[top] - base, axis=1), np.linalg.norm(X[top] - base, axis=1))   # no stretch
    step = np.linalg.norm(np.diff(Y, axis=0), axis=1)
    assert step.max() < 2.5 * np.median(step)                                  # no tear where the turn starts


def _photo(n=80, r=5.0):
    """A synthetic photo: a cap of a ball of radius r around CENTRE, seen head-on."""
    u, v = np.meshgrid(np.linspace(-0.6, 0.6, n), np.linspace(-0.6, 0.6, n))
    d = np.dstack([u, v, np.ones_like(u)])
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    X = CENTRE + r * d
    m = dict(seen=np.ones((n, n), bool), cos=np.full((n, n), 0.95), sticking_out=np.zeros((n, n), bool))
    return X, m


def test_the_bend_makes_the_photo_agree_where_compared_and_carries_on_smoothly_elsewhere():
    X, m = _photo()
    R, C = px.grid_shape()
    ref_r = np.full((R, C), np.nan); ref_cos = np.full((R, C), 0.9)
    r, row, col = px.to_cells(X, CENTRE)
    half = X[..., 0] < CENTRE[0]                                               # the photos before see only one half
    ref_r[np.round(row[half]).astype(int), np.round(col[half]).astype(int)] = 5.4
    d, rep = so.bend_body(X, m, ref_r, ref_cos, CENTRE)
    assert np.all(np.isfinite(d))
    assert np.abs(d[half] - 0.4).max() < 0.02                                  # agrees where compared
    assert np.abs(d[~half] - 0.4).max() < 0.05                                 # and the rest follows, no step
    Y = so.bent(X, d, CENTRE)
    assert np.allclose(np.linalg.norm(Y - CENTRE, axis=-1), 5.0 + d)          # in or out along his direction only


def test_no_bend_leaves_a_photo_where_it_was():
    X, _ = _photo()
    assert so.bent(X, None, CENTRE) is X


def test_a_bent_photo_s_outline_test_is_bent_with_it():
    R, C = px.grid_shape()
    inside = lambda X: np.linalg.norm(X - CENTRE, axis=1) <= 5.0                  # noqa: E731  his outline, unbent
    t = so.unbent_test(inside, np.full((R, C), 0.4), CENTRE)
    u = np.array([[0.6, 0.0, 0.8], [0.0, -1.0, 0.0], [-1.0, 0.0, 0.0]])
    assert t(CENTRE + 5.39 * u).all() and not t(CENTRE + 5.41 * u).any()       # the outline moved out 4 mm with him


def test_the_bend_grid_carries_the_bend_past_the_photo_s_edge():
    X, m = _photo()
    d = np.full(X.shape[:2], 0.3)
    g = so.bend_grid(X, m, d, CENTRE)
    assert g.shape == px.grid_shape() and np.allclose(g, 0.3)


def test_each_ear_comes_from_the_front_photo_and_one_side_photo_only():
    """Owner, 2026-12-23: "Sensitive Bnuy Areas should have as few masters as possible"."""
    assert so.EAR_SOURCES == {"ear_right": ("anchor", "03"), "ear_left": ("anchor", "07")}


def test_a_photo_s_ear_left_out_supplies_nothing_and_a_kept_one_is_kept(monkeypatch):
    H = W = 6
    seen = np.ones((H, W), bool)
    ear = np.zeros((H, W), bool); ear[:2, :2] = True
    models = {"anchor": dict(seen=seen.copy()), "03": dict(seen=seen.copy()), "08": dict(seen=seen.copy())}
    monkeypatch.setattr(so, "ear_pixels", lambda k, m, pl, c: {"ear_right": ear})
    kept, rep = so.fewest_for_ears(["anchor", "03", "08"], models, {k: None for k in models}, CENTRE)
    assert set(kept) == {"03"} and kept["03"]["ear_right"] is ear
    assert models["03"]["seen"].all()                                           # the source keeps its ear
    assert not models["08"]["seen"][ear].any() and models["08"]["seen"][~ear].all()   # the other: only its ear goes
    assert models["anchor"]["seen"].all()                                       # the front photo: untouched
