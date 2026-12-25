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


# ---------------------------------------------------------------------------------------------- the master rule
def test_conform_pulls_in_a_little_and_leaves_out_a_lot():
    """Owner, 2026-12-07: a lower photo conforms to the one above it; it never changes it."""
    limit = np.array([5.0, 5.0, 5.0, 5.0, 5.0])
    r = np.array([4.0, 5.0, 5.0 + px.TOLERANCE_CM / 2, 5.0 + 2 * px.TOLERANCE_CM, np.nan])
    out, pull, drop = px.conform(r, limit)
    assert out[0] == 4.0 and out[1] == 5.0                     # inside: untouched
    assert pull[2] and out[2] == 5.0                           # a little beyond: pulled in onto the limit
    assert drop[3] and np.isnan(out[3])                        # far beyond (another pose): left out
    assert np.isnan(out[4]) and not pull[4] and not drop[4]


def test_nothing_floats():
    """'any anatomy must connect to any other anatomy' (owner, 2026-12-07): a piece joined to the master's part of him
    only through a jump bigger than JOIN_CM, or not at all, floats; one joined smoothly does not."""
    R, C = 40, 80
    own = np.full((R, C), -1); rr = np.full((R, C), np.nan)
    own[10:30, 10:30] = 0; rr[10:30, 10:30] = 5.0              # the master's part
    own[10:30, 30:40] = 1; rr[10:30, 30:40] = 5.5              # joined to it smoothly (5 mm step)
    own[10:30, 40:45] = 1; rr[10:30, 40:45] = 5.5 + 2 * px.JOIN_CM   # beyond a big step: a flap in the air
    own[2:5, 60:70] = 2; rr[2:5, 60:70] = 5.0                  # an island
    fl = px.floating(own, rr)
    assert not fl[:, :40].any()
    assert fl[10:30, 40:45].all() and fl[2:5, 60:70].all()
    own = np.full((R, C), -1); rr = np.full((R, C), np.nan)     # the grid wraps around him: column 79 meets 0
    own[10:30, 0:5] = 0; rr[10:30, 0:5] = 5.0
    own[10:30, 75:80] = 3; rr[10:30, 75:80] = 5.0               # touches the master only across the wrap
    assert not px.floating(own, rr).any()


def _pinhole(f=400.0, cx=200.0, cy=200.0):
    def proj(X):
        z = X[:, 2] - (-30.0)                                   # camera at z = -30 looking along +z
        return cx + f * X[:, 0] / z, cy - f * X[:, 1] / z, z
    return proj


def test_from_the_masters_camera_the_model_is_the_photo():
    """Its own pixels drawn from its own camera are the photo, every pixel; what lies behind his surface cannot be seen;
    anything in front of it or outside his outline is caught."""
    proj = _pinhole()
    H = W = 400
    yy, xx = np.mgrid[0:H, 0:W]
    rad = 5.0
    # the front of a sphere at the origin, one point per pixel on that pixel's own line of sight
    d = np.stack([(xx + 0.5 - 200) / 400, -(yy + 0.5 - 200) / 400, np.ones((H, W))], -1)
    o = np.array([0, 0, -30.0])
    b = (d * o).sum(-1); a = (d * d).sum(-1); cc = (o * o).sum() - rad ** 2
    disc = b * b - a * cc
    mask = disc > 0
    t = (-b - np.sqrt(np.clip(disc, 0, None))) / a
    Xm = (o + d * t[..., None])[mask]
    rgb = np.zeros((H, W, 3), np.uint8)
    rgb[mask] = np.stack([150 + (xx[mask] % 50), 120 + (yy[mask] % 70), np.full(mask.sum(), 200)], -1)
    anchor = dict(mask=mask, rgb=rgb, seen=mask)
    u, v, _ = proj(Xm)
    assert np.array_equal(np.floor(u).astype(int), xx[mask]) and np.array_equal(np.floor(v).astype(int), yy[mask])
    back = np.array([[x, y, np.sqrt(rad ** 2 - x * x - y * y) * 0.99] for x in np.linspace(-3, 3, 30)
                     for y in np.linspace(-3, 3, 30)])            # his back half (camera looks from -z): hidden
    img, chk = px.master_check(anchor, proj, back, np.full((len(back), 3), 30.0), master_X=Xm)
    assert chk["differing_pixels"] == 0 and chk["identical_pixels"] == chk["his_pixels"] == mask.sum()
    assert chk["model_showing_outside_his_outline"] == 0 and chk["his_pixels_left_empty"] == 0
    tie = Xm[:50]                                               # exactly on his surface: the master stays on top
    _, chk = px.master_check(anchor, proj, tie, np.full((50, 3), 30.0), master_X=Xm)
    assert chk["differing_pixels"] == 0
    front = np.array([[0.0, 0.0, -rad - 0.5], [rad + 2.0, 0.0, 0.0]])   # in front of his face; beside his outline
    _, chk = px.master_check(anchor, proj, front, np.full((2, 3), 30.0), master_X=Xm)
    assert chk["differing_pixels"] == 1 and chk["model_showing_outside_his_outline"] == 1


def test_a_lower_photo_stays_inside_every_higher_photos_outline():
    """Seen from a higher photo's camera (with its own lens K), a lower photo's point must fall inside his outline
    there or outside that picture altogether, and never below the floor."""
    K = np.array([[100.0, 0, 50], [0, 100.0, 50], [0, 0, 1]])
    mask = np.zeros((100, 100), bool); mask[30:70, 30:70] = True
    model = dict(key="x", mask=mask, K=K)
    placement = dict(M=np.eye(3), shift=np.array([0.0, 0.0, 0.0]))   # its camera frame = the room (y down there)
    proj = px.camera_of(model, placement)
    test = px.inside_test(model, proj, behind_surface=False)
    X = np.array([[0.0, 0.0, 10.0],          # straight ahead: inside the outline
                  [0.15, 0.0, 10.0],         # u = 51.5: inside
                  [1.5, 0.0, 10.0],          # u = 65: inside
                  [2.5, 0.0, 10.0],          # u = 75: in the picture, outside his outline: not allowed
                  [9.0, 0.0, 10.0],          # u = 140: outside the picture: no say
                  [0.0, -0.5, 10.0]])        # below the floor (y < 0)
    assert test(X).tolist() == [True, True, True, False, True, False]


def test_every_final_point_is_checked_exactly():
    """The limits are traced in 0.5 mm steps; a point between two steps can still fail (first run: one pixel of 08
    showed in front of the master). The exact check moves such a point in along its own line (up to 2 mm) or leaves
    it out."""
    d = px.cell_dirs()
    keys = ["anchor", "08"]
    own = np.full(d.shape[:2], -1)
    front = d[..., 2] > 0.999                                  # a few cells straight ahead (+z)
    own[front] = 1
    rr = np.where(front, 5.0, np.nan)
    i, j = np.argwhere(front)[0]
    rr[i, j] = 8.0                                             # far out: cannot be fixed by 2 mm
    tests = {"anchor": lambda X: X[:, 2] < 4.95}               # the master: nothing beyond z = 4.95 may show
    out, rep = so.guard(keys, own, rr, tests, np.zeros(3))
    ok = front.copy(); ok[i, j] = False
    assert np.all((out[ok] * d[ok][:, 2]) < 4.95) and np.all(out[ok] > 4.9)   # moved in, only as far as needed
    assert np.isnan(out[i, j])
    assert rep["08"]["left_out"] == 1 and rep["08"]["moved_in"] == ok.sum()


def test_nothing_floats_in_3d():
    """A lower photo's piece that touches the master's (through anything) stays; a speck touching nothing goes."""
    g = np.linspace(0, 5, 101)
    xx, yy = np.meshgrid(g, g)
    master = np.c_[xx.ravel(), yy.ravel(), np.zeros(xx.size)]            # a patch of the master, 0.5 mm spacing
    touching = np.c_[xx.ravel() + 5.04, yy.ravel(), np.zeros(xx.size)]   # a lower photo, carrying on from it
    beyond = touching + [5.04, 0, 0]                                      # ... and on from that one
    speck = np.array([[2.5, 2.5, 1.0], [2.52, 2.5, 1.0]])                 # 1 cm off his surface
    fl = px.floating_points(master, np.concatenate([touching, beyond, speck]))
    assert not fl[:2 * len(touching)].any() and fl[-2:].all()


def _edge_photo(n=240, rad=80.0, ramp=6.0):
    """A round 'him' of grey-blue fur with a little texture, his outer `ramp` px fading into a pure white background
    (as the cut-out's edge does), every part the head (region 1) and his fur (element FUR)."""
    import light
    yy, xx = np.mgrid[0:n, 0:n]
    r = np.hypot(xx + 0.5 - n / 2, yy + 0.5 - n / 2)
    mask = r <= rad
    true_cover = np.clip((rad - r) / ramp, 0, 1)
    fur = np.stack([150 + 6 * np.sin(xx / 3.0), 152 + 6 * np.sin(xx / 3.0), 165 + 6 * np.sin(xx / 3.0)], -1)
    lin = true_cover[..., None] * light.to_linear(fur) + (1 - true_cover[..., None])
    rgb = np.where(mask[..., None], np.rint(light.to_srgb(lin)), 255).astype(np.uint8)
    el = np.where(mask, light.FUR, 0); reg = np.where(mask, 1, 0)
    return rgb, mask, el, reg, true_cover, fur


def test_his_edge_is_separated_from_the_white_exactly():
    """The pale rim (2026-12-15): his outer pixels are part fur, part the cut-out's white. Separated, the hair is his
    fur's colour, how much of each pixel is him comes out right, and laid back over the white it is the photo,
    every pixel."""
    import light
    rgb, mask, el, reg, true_cover, fur = _edge_photo()
    cover, hair = px.edge_cover(rgb, mask, el, reg)
    back = light.to_srgb(cover[..., None] * light.to_linear(hair) + (1 - cover[..., None]))
    assert np.array_equal(np.rint(back).astype(np.uint8)[mask], rgb[mask])            # exact from its own camera
    mixed = mask & (true_cover > 0.3) & (true_cover < 0.95)
    assert mixed.sum() > 500
    assert np.median(np.abs(cover[mixed] - true_cover[mixed])) < 0.03
    # no white left in it: the hair is his fur's colour nearby (its fine texture within the edge is not recovered:
    # the separation reads one colour of fur, so each hair comes out at the fur's average brightness there)
    assert np.median(np.abs(hair[mixed] - np.array([150.0, 152.0, 165.0]))) < 2.0
    assert np.all(cover[mask & (true_cover >= 1)] > 0.9)
    assert np.all(cover[~mask] == 1.0)


def test_his_marks_and_sensitive_parts_at_the_edge_are_never_separated():
    """Never touched (precision protocol): within 10 px of an eye ring or any not-touched mark, on his ears, peets or
    underfluff tuft (and 10 px around), and on a whisker: the photo's own colour, all of it him."""
    import light
    rgb, mask, el, reg, true_cover, _ = _edge_photo()
    el = el.copy(); reg = reg.copy()
    el[115:120, 38:44] = light.RING                            # a lash touching his outline on the left (x ~ 40)
    reg[:, 190:] = np.where(mask[:, 190:], 6, 0)               # his right side is a peet
    el[118:121, 120:240] = np.where(mask[118:121, 120:240], light.STRAND, el[118:121, 120:240])   # a whisker
    cover, hair = px.edge_cover(rgb, mask, el, reg)
    yy, xx = np.mgrid[0:240, 0:240]
    from scipy import ndimage as ndi
    lash = ndi.distance_transform_edt(el != light.RING) <= px.COVER_CLEAR_PX
    for where in (lash & mask, mask & (xx >= 190), mask & (yy >= 118) & (yy <= 120) & (xx >= 120)):
        assert where.any() and np.all(cover[where] == 1.0) and np.array_equal(hair[where], rgb[where].astype(float))
    elsewhere = mask & (true_cover > 0.2) & (true_cover < 0.9) & ~lash & (xx < 175) & ((yy < 112) | (yy > 126))
    assert np.all(cover[elsewhere] < 1.0)                      # the rest of his edge is separated


def test_a_partly_white_pixel_is_laid_over_what_is_behind_it():
    """From the master's camera his edge pixel is hair over the white: identical to the photo when nothing of him is
    behind it, and seen through (so differing) when something is. Nothing of a lower photo may be behind it."""
    proj = _pinhole()
    rgb, mask, el, reg, true_cover, _ = _edge_photo(n=400, rad=150.0)
    cover, hair = px.edge_cover(rgb, mask, el, reg)
    H = W = 400
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.stack([(xx + 0.5 - 200) / 400, -(yy + 0.5 - 200) / 400, np.ones((H, W))], -1)
    Xm = (np.array([0, 0, -30.0]) + d * 30.0)[mask]             # a flat him at z = 0, each pixel on its own ray
    anchor = dict(mask=mask, rgb=rgb, seen=mask, colour=hair, cover=cover)
    _, chk = px.master_check(anchor, proj, np.zeros((0, 3)), np.zeros((0, 3)), master_X=Xm)
    assert chk["identical_pixels"] == chk["his_pixels"] == mask.sum() and chk["differing_pixels"] == 0
    edge = np.argwhere(mask & (cover < 0.6))[0]
    inner = np.argwhere(mask & (cover == 1.0) & (np.hypot(xx - 200, yy - 200) < 50))[0]
    behind = (np.array([0, 0, -30.0]) + d[tuple(edge)] * 31.0)[None]       # 1 cm behind that edge pixel
    _, chk = px.master_check(anchor, proj, behind, np.full((1, 3), 30.0), master_X=Xm)
    assert chk["differing_pixels"] == 1
    hidden = (np.array([0, 0, -30.0]) + d[tuple(inner)] * 31.0)[None]      # behind a pixel that is all him
    _, chk = px.master_check(anchor, proj, hidden, np.full((1, 3), 30.0), master_X=Xm)
    assert chk["differing_pixels"] == 0
    Z = np.where(mask, 30.0, np.nan)                                       # the limit: the same two points
    model = dict(mask=mask, seen=mask, cover=cover, P=np.dstack([np.zeros((H, W, 2)), Z]))
    import json
    scale = json.loads((ROOT / "data/scene/visible_depth_moge2.json").read_text())["placed_in_the_room"]["scale"]
    model["P"] = model["P"] / scale                                        # inside_test scales the master's depth
    test = px.inside_test(model, lambda X: (lambda u, v, z: (u, v, z - 30.0 + 30.0))(*proj(X)), behind_surface=True)
    assert not test(behind + [0, 1e-3, 0])[0] and test(hidden + [0, 1e-3, 0])[0]


def test_the_fullbright_lands_on_the_same_surface_as_the_photos_own_colour():
    """Owner, 2026-12-23: his model as the Fullbright Bnuy. Swapping a photo's colour must not move a single cell: the
    same cells, the same distance, and in each cell the colour of the same point (here: its colour turned inside out)."""
    Xg, ok, rgb = _textured_sphere()
    m = dict(rgb=rgb, colour=rgb, seen=ok, cos=np.ones(ok.shape), sticking_out=np.zeros(ok.shape, bool))
    r1, g1, k1, f1 = so.splat_photo(Xg, m, np.zeros(3))
    r2, g2, k2, f2 = so.splat_photo(Xg, dict(m, colour=255.0 - rgb), np.zeros(3))
    have = np.isfinite(r1)
    assert have.sum() > 1000
    assert np.array_equal(have, np.isfinite(r2)) and np.array_equal(r1[have], r2[have])
    assert np.array_equal(k1[have], k2[have])
    assert np.allclose(g2[have], 255.0 - g1[have])


def test_the_fullbright_front_relit_by_its_own_light_is_the_photo():
    """The front photo's pixels in the Fullbright, relit by the light that was taken out, give back the photo."""
    import light
    rng = np.random.default_rng(3)
    photo = rng.integers(0, 256, (20, 30, 3)).astype(float)
    Lc = rng.uniform(0.3, 1.4, (20, 30, 3))
    A = light.to_linear(photo) / Lc
    master = dict(colour=photo, rgb=photo)
    drawn, relit = so.fullbright_master(master, (A, Lc))
    assert np.array_equal(np.rint(relit["colour"]), photo)
    assert np.allclose(drawn["colour"], light.to_srgb(A))


def test_the_belly_audit_measures_a_piece_along_its_own_length_then_across():
    """A flat 4 x 2 cm piece turned any way measures 4 along and 2 across (2.5-97.5% of a uniform spread: 95%)."""
    import belly_audit as ba
    from scipy.spatial.transform import Rotation
    rng = np.random.default_rng(1)
    P = np.c_[rng.uniform(0, 4, 20000), rng.uniform(0, 2, 20000), np.zeros(20000)]
    P = Rotation.from_euler("xyz", [30, 50, 70], degrees=True).apply(P) + 5.0
    along, across, thin = ba.size(P)
    assert abs(along - 3.8) < 0.05 and abs(across - 1.9) < 0.05 and thin < 0.01


def test_putting_photo_10s_camera_farther_away_keeps_its_picture_exactly():
    """The camera-distance test moves the camera back and narrows its lens to match: from its own camera every point
    still lands on its own pixel's centre, so the photo itself is unchanged; only the depth of the scene changes."""
    import belly_audit as ba
    m2, pl, f2, cam = ba.camera_back(150)
    P, K = m2["P"], m2["K"]
    seen = m2["seen"]
    H, W = seen.shape
    yy, xx = np.mgrid[:H, :W]
    u = K[0, 0] * P[..., 0] / P[..., 2] + K[0, 2]
    v = K[1, 1] * P[..., 1] / P[..., 2] + K[1, 2]
    assert np.allclose(u[seen], xx[seen] + 0.5, atol=1e-6) and np.allclose(v[seen], yy[seen] + 0.5, atol=1e-6)
    assert f2 > px.load("10")["K"][0, 0] and cam > 40


def test_the_peets_trial_moves_only_photo_10s_peets_and_fits_them_to_the_front_photos():
    """Photo 10's peets made bigger by one size, the front pair moved to the front photo's (as far apart, their front
    ends together), the back pair kept in place; nothing else in photo 10 moves."""
    import peets_part as pp
    box = px.his_box()
    m, master = px.load("10"), px.load("anchor")
    Xk = px.room(m, px.place(m, box))
    X, sel, rep = pp.placed(Xk, m, master, px.anchor_placement(master))
    same = ~sel & np.isfinite(Xk).all(-1)
    assert np.array_equal(X[same], Xk[same])
    assert abs(rep["photo10_front_peets_apart_cm"]["after"] - rep["front_photo_front_peets_apart_cm"]) < 0.01
    p = rep["peets"]
    fronts = [v["after"]["front_z"][0] for n, v in p.items() if "front" in n]
    assert abs(np.mean(fronts) - np.mean(rep["front_photo_front_ends_z"])) < 0.01
    backs = [v for n, v in p.items() if "back" in n]           # the back pair's middle stays (each moves apart)
    assert np.allclose(np.mean([v["after"]["middle"] for v in backs], 0),
                       np.mean([v["before"]["middle"] for v in backs], 0), atol=0.02)
    for v in p.values():
        assert abs(v["after"]["wide"][0] / v["before"]["wide"][0] - rep["size"]) < 0.02


def test_moving_all_of_photo_10_keeps_it_in_one_piece_and_fits_its_front_peets():
    """All of photo 10 moved by one shift beyond the fade round its peets; inside, its peets made bigger by one size,
    smoothly (no pixel jumps away from its neighbour: nothing is cut); its front peets as far apart as the front
    photo's, their front ends together."""
    import peets_part as pp
    box = px.his_box()
    m, master = px.load("10"), px.load("anchor")
    Xk = px.room(m, px.place(m, box))
    X, sel, rep = pp.placed(Xk, m, master, px.anchor_placement(master), how="whole")
    seen = m["seen"] & np.isfinite(Xk).all(-1)
    D = X - Xk
    w, _ = pp.fade_weights(m, Xk)
    shift = np.asarray(rep["all_of_photo_10_moved_cm"])
    assert np.allclose(D[seen & (w == 0)], D[seen & (w == 0)][0], atol=1e-9)
    assert np.allclose(D[seen & (w == 0)][0], shift, atol=0.006)
    for axis, both in ((1, seen[:, 1:] & seen[:, :-1]), (0, seen[1:] & seen[:-1])):   # nothing cut: no two neighbours
        before = np.linalg.norm(np.diff(Xk, axis=axis), axis=-1)[both]                   # move apart more than the
        after = np.linalg.norm(np.diff(X, axis=axis), axis=-1)[both]                     # size it is made bigger by
        assert np.all(after <= rep["size"] * before + 0.01)       # 0.1 mm (found: at most 0.05 mm, at his sides)
    assert abs(rep["photo10_front_peets_apart_cm"]["after"] - rep["front_photo_front_peets_apart_cm"]) < 0.01
    fronts = [v["after"]["front_z"][0] for n, v in rep["peets"].items() if "front" in n]
    assert abs(np.mean(fronts) - np.mean(rep["front_photo_front_ends_z"])) < 0.01


def test_the_owners_move_for_photo_05_keeps_half_its_shift_forward_and_nothing_else():
    """Owner 2026-12-25, "Apply 05 halfway": photo 05 keeps half of stage A's shift along his room's z (forward);
    its turn, the rest of its shift, its scale and white balance, and every other photo exactly as stage A left them.
    With no changes the moves come back as they were (the undo)."""
    assert so.OWNER_MOVES == {"05": dict(axis=2, keep=0.5)}
    raw = {"anchor": np.r_[np.zeros(7), np.ones(3)],
           "05": np.array([0.0355, -0.0506, 0.0481, 0.7861, -0.209, -0.7927, 0.0118, 1.0095, 1.0162, 0.988]),
           "04": np.array([0.01, 0.02, 0.03, 0.1, 0.2, -0.3, 0.004, 1.0, 1.01, 0.99])}
    out = so.owner_moves(raw)
    assert out["05"][5] == raw["05"][5] * 0.5
    assert np.array_equal(np.delete(out["05"], 5), np.delete(raw["05"], 5))
    for k in ("anchor", "04"):
        assert np.array_equal(out[k], raw[k])
    assert raw["05"][5] == -0.7927                                  # stage A's own moves are not changed in place
    centre = np.array([0.3, 5.0, -1.0])
    X = np.array([[1.0, 2.0, 3.0], [-4.0, 7.5, 0.25]])
    d = so.move(X, out["05"], centre) - so.move(X, raw["05"], centre)
    assert np.allclose(d, [0.0, 0.0, 0.79270 / 2], atol=1e-12)     # 05 is carried 3.96 mm forward, nothing else
    back = so.owner_moves(raw, changes={})
    assert all(np.array_equal(back[k], raw[k]) for k in raw)
