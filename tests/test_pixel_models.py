"""The owner's overlay method (2026-12-04): tools/pixel_models.py (box, pixel models, one master per point) and
tools/seam_optimizer.py (the seam optimizer and its guards). Synthetic checks only: fast, no photos needed."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pixel_models as px  # noqa: E402
import seam_optimizer as so  # noqa: E402


def test_labelled_views_point_the_right_way():
    """Camera frame x right, y down, z forward: right x up = -forward. His left profile (07) shows his face at the
    picture's left, his right profile (03) at its right; from above (09) his head is at the bottom of the picture."""
    for k, cfg in px.PHOTOS.items():
        r, u, f = px.view_axes(**cfg)
        assert np.allclose(np.cross(r, u), -f, atol=1e-9), k
        assert abs(r @ u) < 1e-9 and abs(u @ f) < 1e-9
    r07, _, f07 = px.view_axes(**px.PHOTOS["07"])
    assert np.allclose(f07, [-1, 0, 0]) and np.allclose(r07, [0, 0, -1])       # his front (+Z) at picture left
    r03, _, _ = px.view_axes(**px.PHOTOS["03"])
    assert np.allclose(r03, [0, 0, 1])
    r09, u09, f09 = px.view_axes(**px.PHOTOS["09"])
    assert np.allclose(f09, [0, -1, 0]) and np.allclose(u09, [0, 0, -1])       # head (+Z) toward the picture bottom
    _, _, f10 = px.view_axes(**px.PHOTOS["10"])
    assert np.allclose(f10, [0, 1, 0])


def test_ranks_follow_distance_from_the_front_and_the_anchor_is_first():
    ranks = {k: v["rank"] for k, v in px.PHOTOS.items()}
    assert ranks["anchor"] == 0 and all(v > 0 for k, v in ranks.items() if k != "anchor")
    assert ranks["17"] < ranks["08"] < ranks["03"] == ranks["07"] == ranks["09"] == ranks["10"] < ranks["04"] \
        == ranks["06"] < ranks["05"]
    assert "02" not in px.PHOTOS and "02" in px.HELD_OUT


def test_one_master_per_point():
    """The highest-ranked photo that sees a point governs it; a tie goes to the one seeing it more head-on;
    nobody: a gap (-1)."""
    keys = ["anchor", "08", "03", "07"]
    r = np.full((4, 2, 3), np.nan)
    cos = np.full((4, 2, 3), np.nan)
    r[:, 0, 0] = 5; cos[:, 0, 0] = [0.2, 0.9, 0.9, 0.9]        # all see it: the anchor, however edge-on
    r[1:, 0, 1] = 5; cos[1:, 0, 1] = [0.3, 0.9, 0.9]            # 08 outranks the side photos
    r[2:, 0, 2] = 5; cos[2:, 0, 2] = [0.4, 0.8]                 # 03 and 07 tie: 07 sees it more head-on
    r[2:, 1, 0] = 5; cos[2:, 1, 0] = [0.8, 0.4]                 # ... here 03 does
    own = px.owners(keys, r, cos)
    assert own[0, 0] == 0 and own[0, 1] == 1 and own[0, 2] == 3 and own[1, 0] == 2
    assert own[1, 1] == -1 and own[1, 2] == -1


def test_near_side_of_the_box():
    box = dict(centre_cm=[0, 0, 0], semi_axes_cm=[1, 1, 1])
    t = px.to_near_side(np.array([[0, 0, 5.0], [3, 0, 5.0]]), np.array([0, 0, -1.0]), box)
    assert np.isclose(t[0], 4.0) and np.isnan(t[1])            # lands on z = +1 (facing the camera); a miss


def test_outline_of_a_photo_cut_by_its_frame_still_fits_the_box():
    """Only the uncut part of the outline is known; one scale and a shift put it on the box's outline."""
    box = dict(centre_cm=[0, 5, 0], semi_axes_cm=[4, 5, 6])
    right, up = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    a = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    ab = np.c_[4 * np.cos(a), 5 + 5 * np.sin(a)]
    keep = ab[:, 0] < 2.5                                       # the frame cut off his right-hand side
    own_units = (ab[keep] - [0.3, 1.0]) / 0.25                  # its own units: scale 0.25, shifted
    X = np.c_[own_units, np.zeros(keep.sum())]
    s, a0, b0 = px.fit_outline_to_ellipse(X, right, up, box)
    assert np.isclose(s, 0.25, rtol=1e-3)
    assert np.allclose(s * own_units + [a0, b0], ab[keep], atol=1e-3)


def test_grid_from_a_sphere_has_no_pinholes():
    rad, c = 5.0, np.zeros(3)
    yy, xx = np.mgrid[0:400, 0:400]
    u, v = (xx - 200) / 200 * 0.95 * rad, (yy - 200) / 200 * 0.95 * rad
    ok = u ** 2 + v ** 2 < (0.95 * rad) ** 2
    Xg = np.stack([u, -v, np.sqrt(np.clip(rad ** 2 - u ** 2 - v ** 2, 0, None))], -1)     # his front, seen head-on
    X, (rgb, cos) = px.dense(Xg, ok, np.full(ok.shape + (3,), 200.0), np.ones(ok.shape))
    r, colour, _ = px.splat(X, c, rgb, cos)
    have = np.isfinite(r)
    assert np.allclose(r[have], rad, atol=0.02)
    d = px.cell_dirs()
    inner = (d[..., 2] > np.cos(np.radians(60)))               # well inside what was seen
    assert have[inner].mean() > 0.999


def _textured_sphere(rad=5.0):
    """A sphere's front cap as a photo's pixel model, with a colour pattern (so colour can align it too)."""
    yy, xx = np.mgrid[0:500, 0:500]
    u, v = (xx - 250) / 250 * 0.9 * rad, (yy - 250) / 250 * 0.9 * rad
    ok = u ** 2 + v ** 2 < (0.9 * rad) ** 2
    Xg = np.stack([u, -v, np.sqrt(np.clip(rad ** 2 - u ** 2 - v ** 2, 0, None))], -1)
    g = 160 + 60 * np.sin(u * 1.3) * np.cos(v * 1.1)
    rgb = np.stack([g, g * 0.97, g * 0.93], -1)
    return Xg, ok, rgb


def test_stage_a_finds_a_small_shift_and_pays_for_moving():
    Xg, ok, rgb = _textured_sphere()
    c = np.zeros(3)
    X, (col, cos) = px.dense(Xg, ok, rgb, np.ones(ok.shape))
    r, colour, _ = px.splat(X, c, col, cos)
    ref_lab = so.lab_grid(colour)
    pts, prgb = Xg[ok][::7], rgb[ok][::7]
    moved = pts + [0.25, -0.15, 0.0]                            # the lower-ranked photo, 3 mm off
    q = so.fit_move(moved, prgb, r, ref_lab, c)
    assert np.allclose(so.move(moved, q, c), pts, atol=0.05)    # back to within half a millimetre
    assert np.allclose(q[7:10], 1, atol=0.02)                   # no colour change needed: none made
    q0 = so.fit_move(pts, prgb, r, ref_lab, c)                  # already right: (almost) no move
    assert so.describe(q0)["shift_mm"] < 0.2 and so.describe(q0)["turn_deg"] < 0.1


def test_stage_b_blends_only_the_lower_side_and_guards_his_identity_parts():
    R, C = px.grid_shape()
    d = px.cell_dirs()
    az = np.degrees(np.arctan2(d[..., 0], d[..., 2]))
    el = np.degrees(np.arcsin(d[..., 1]))
    keys = ["anchor", "08"]
    band = np.abs(el) < 40
    r_a = np.where(band & (az < 0), 5.0, np.nan)               # the anchor: his right half
    r_b = np.where(band & (az > -20), 5.5, np.nan)             # 08: his left half and a bit over: 5 mm out
    rgb_a = np.repeat(np.where(np.isfinite(r_a), 200.0, np.nan)[..., None], 3, -1)
    rgb_b = np.repeat(np.where(np.isfinite(r_b), 180.0, np.nan)[..., None], 3, -1)
    spot = band & (az > 1) & (az < 4) & (np.abs(el) < 2)        # a dark mark right by the seam, 08's side
    rgb_b[spot] = 20.0
    cos = lambda r: np.where(np.isfinite(r), 1.0, np.nan)      # noqa: E731
    grids = {"anchor": (r_a, rgb_a, cos(r_a)), "08": (r_b, rgb_b, cos(r_b))}
    own, rB, LB, dR, dL, rep = so.stage_b(keys, grids)
    assert np.all(dR[own == 0] == 0) and np.all(dL[own == 0] == 0)            # the anchor never moves
    seam = (own == 1) & so.shifted_any(own == 0)
    assert np.allclose(dR[seam & (np.abs(el) < 30)], -0.5, atol=0.02)          # the step is gone at the seam
    far = (own == 1) & (az > 30) & (az < 150)
    assert np.all(dR[far] == 0) and np.all(dL[far] == 0)                       # nothing far from the seam
    assert np.all(dL[spot] == 0)                                               # the mark is never recoloured
    assert np.ptp(dR[spot]) < 1e-12                                            # and moves as a whole
    L_spot = LB[spot][:, 0]
    assert np.all(L_spot < 15)                                                 # still dark


def test_stage_b_never_smears_a_mark_and_leaves_big_differences_alone():
    """The first run blended dark marks and background into his fur and pulled his outline out by up to 44 mm: only
    fur against fur is blended, and a leftover beyond the tolerance (his pose, his ears) is flagged, not blended."""
    d = px.cell_dirs()
    az = np.degrees(np.arctan2(d[..., 0], d[..., 2]))
    el = np.degrees(np.arcsin(d[..., 1]))
    keys = ["anchor", "08"]
    band = np.abs(el) < 40
    r_a = np.where(band & (az < 0), 5.0, np.nan)
    r_b = np.where(band & (az > -20), np.where(el > 0, 5.2, 7.0), np.nan)    # above: 2 mm off; below: 20 mm off
    rgb_a = np.repeat(np.where(np.isfinite(r_a), 180.0, np.nan)[..., None], 3, -1)
    rgb_b = np.repeat(np.where(np.isfinite(r_b), 200.0, np.nan)[..., None], 3, -1)
    mark = band & (az > -4) & (az < 0) & (el > 15) & (el < 19)               # a dark mark on the anchor's side
    rgb_a[mark] = 15.0
    cos = lambda r: np.where(np.isfinite(r), 1.0, np.nan)      # noqa: E731
    grids = {"anchor": (r_a, rgb_a, cos(r_a)), "08": (r_b, rgb_b, cos(r_b))}
    own, rB, LB, dR, dL, rep = so.stage_b(keys, grids)
    beside = (own == 1) & (az > 0) & (az < 2) & (el > 15) & (el < 19)
    assert beside.any() and np.all(dL[beside][:, 0] < 0) and np.all(LB[beside][:, 0] > 70)   # a little greyer
    # (toward the anchor's fur, about -8 L*), never toward the mark (L* about 5)
    assert rep["08"]["seam_cells_too_different_flagged"] > 0
    far_below = (own == 1) & (az > 0) & (az < 3) & (el < -20) & (el > -35)
    assert np.abs(dR[far_below]).max() < 0.05                                # the 20 mm difference is not blended
    above = (own == 1) & so.shifted_any(own == 0) & (el > 25) & (el < 35)
    assert np.allclose(dR[above], -0.2, atol=0.02)                           # the 2 mm one is
