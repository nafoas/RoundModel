"""The light step's L0 (tools/light.py): the seam rule, the pixel convention, his white, the round maps, the
per-photo flat maps' crack filling, and the rules that mark his ear skin and mouth in the other photos. Synthetic
checks, fast (the only photo use: reading each photo's size, to check every place looked at lies inside it)."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light  # noqa: E402


def test_a_dark_valley_is_measured_at_half_its_depth():
    off = np.arange(-40, 40.01, 0.5)
    p = 60 - 10 * np.exp(-0.5 * (off / 6) ** 2)                      # a seam 10 L* deep, sigma 6 px
    depth, a, b = light.valley(p, off)
    assert abs(depth - 10) < 0.05
    half = 6 * np.sqrt(2 * np.log(2))                                 # half depth at +-7.06 px
    assert abs(a + half) <= 0.5 and abs(b - half) <= 0.5


def test_a_profile_that_only_gets_darker_has_no_valley():
    off = np.arange(-40, 40.01, 0.5)
    assert light.valley(60 - 0.2 * off, off)[0] == 0.0                # light falling off is not a seam


def test_a_valley_against_his_mouth_is_measured_from_the_fur_side_only():
    off = np.arange(-40, 40.01, 0.5)
    p = 50 - 20 * np.clip(1 - (off + 20) / 30, 0, 1)                  # darkest right under the mouth, at -20
    p[off < -20] = np.nan                                              # the mouth itself: not touched
    cut = off < -20
    depth, a, b = light.valley(p, off, cut)
    assert abs(depth - 20) < 0.5 and a == -20.0 and abs(b - (-5)) <= 0.5
    assert light.valley(p, off)[0] == 0.0                              # without knowing it is his mouth: no valley


def test_pixel_c_r_covers_c_to_c_plus_one():
    m = np.zeros((3, 4), bool)
    m[1, 2] = True
    X = np.array([[2.0, 1.0], [2.999, 1.999], [3.0, 1.5], [1.999, 1.5], [-0.5, 1.0]])
    assert light.at_pixel(m, X).tolist() == [True, True, False, False, False]


def test_linear_light_round_trip():
    v = np.arange(256)
    assert np.allclose(light.to_srgb(light.to_linear(v)), v, atol=1e-6)


def test_his_white_is_the_most_lit_fur_never_assumed_white():
    rng = np.random.default_rng(1)
    H, W = 200, 200
    rgb = np.zeros((H, W, 3))
    shade = np.linspace(0.45, 1.0, W)[None, :, None]                   # lit from his left (picture right)
    off_white = np.array([222.0, 212.0, 204.0])
    rgb[:] = off_white * shade
    rgb += rng.normal(0, 1.0, rgb.shape)
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    fur = np.ones((H, W), bool)
    w, use = light.most_lit_white(rgb, fur, sigma_px=3)
    assert np.abs(np.array(w["srgb"]) - off_white).max() <= 4          # his off-white, not (255, 255, 255)
    assert use[:, :150].sum() == 0                                     # only the most lit side was used


def test_round_maps_put_his_front_at_the_bottom_and_his_sides_the_right_way():
    n = light.ROUND_PX
    centre = np.zeros(3)
    e = np.radians(50)
    pts = np.array([[0, np.sin(e), np.cos(e)],                         # up and to his front
                    [np.cos(e), np.sin(e), 0],                         # up and to his left (+X)
                    [0, -np.sin(e), np.cos(e)],                        # down and to his front
                    [np.cos(e), -np.sin(e), 0]])                       # down and to his left
    r = np.linalg.norm(pts, axis=1)
    pid = np.arange(4)
    top, _ = light.round_pix(pts[:2], pid[:2], r[:2], centre, "top")
    v, u = np.nonzero(top == 0); assert v.mean() > n / 2 and abs(u.mean() - n / 2) < 3     # front: bottom
    v, u = np.nonzero(top == 1); assert u.mean() > n / 2 and abs(v.mean() - n / 2) < 3     # his left: right
    under, _ = light.round_pix(pts[2:], pid[2:], r[2:], centre, "underneath")
    v, u = np.nonzero(under == 2); assert v.mean() > n / 2                                 # front: bottom
    v, u = np.nonzero(under == 3); assert u.mean() < n / 2                                 # his left: left


def test_the_outermost_point_wins_a_cell():
    cell = np.array([5, 5, 5, 7])
    r = np.array([1.0, 3.0, 2.0, 1.0])
    pid = np.array([10, 11, 12, 13])
    out = light.outermost(cell, r, pid, 9)
    assert out[5] == 11 and out[7] == 13 and (out[[0, 1, 2, 3, 4, 6, 8]] == -1).all()


def test_cracks_are_filled_but_what_a_photo_does_not_see_stays_empty():
    pix = np.full((40, 40), -1, np.int64)
    pix[5:25, 5:25] = 1
    pix[15, 15] = -1                                                    # a crack inside the photo's own surface
    n = light.fill_cracks(pix, mode="constant")
    assert pix[15, 15] == 1 and n >= 1
    assert (pix[30:, 30:] == -1).all()                                  # far outside: never invented
    assert (pix[4, 5:25] == -1).all() and (pix[5:25, 25] == -1).all()   # its outline is not grown


def test_owner_protected_parts():
    """Owner, 2026-12-08: his peets' dark marks (probably his hocks) are not touched; the pink fur around his nose is
    fur (the light comes out) but its own element, so its pink is never pulled toward his white."""
    assert light.HOCK in light.NOT_TOUCHED and light.EYE_AND_RING in light.NOT_TOUCHED
    assert light.NOSE_FUR not in light.NOT_TOUCHED and light.NOSE_FUR != light.FUR
    assert len(set(light.TINT.values()) - {None}) == len(light.TINT) - 1     # every element its own colour


def test_ear_skin_is_its_pink_core_to_half_way_and_the_hairs_over_it_stay_fur():
    """Owner, 2026-12-08: "The actual furry bits of his ears are still furs"."""
    H, W = 60, 80
    a_s = np.full((H, W), 4.0)                                          # ear fur
    a_s[20:40, 30:50] = 14.0                                            # skin showing: pink
    a_s[20:40, 50:53] = 8.0                                             # a little pinkish, below half way (9.0)
    L = np.full((H, W), 72.0)
    L[20:40, 30:50] = 50.0
    L[30, 30:50] = 75.0                                                 # one white hair across the skin
    L[20:40, 50:53] = 58.0                                              # the pinkish strip: skin seen through hairs
    region = np.ones((H, W), bool)
    inner = np.full((H, W), 50.0)
    skin, faint, d = light.ear_skin(a_s, L, region, inner, region)
    assert skin[20:40, 30:50].sum() == 20 * 20 - 20                     # the skin, less the hair over it
    assert not skin[30, 30:50].any() and not skin[:, 50:].any()
    assert d["hairs_over_it_left_as_fur_px"] == 20 and not faint.any()  # no white fur given: no faint pink looked for
    _, faint, d = light.ear_skin(a_s, L, region, inner, region, white_a=2.0)
    assert faint[20:40, 50:53].all() and faint.sum() == 20 * 3         # pinker than half way from his white (8.0)
    nothing, _, d0 = light.ear_skin(np.full((H, W), 8.9), L, region, inner, region)   # the backs in 05: no skin
    assert not nothing.any() and d0["skin_px"] == 0


def test_ear_skin_does_not_depend_on_its_box():
    """Lesson 46, fixed in his ears' pass (2026-12-10): the ear fur its edge is measured against is a ring around the
    skin, so a box that is too small, or big enough to take in whiter head fur, gives the same skin."""
    H, W = 200, 300
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.where((abs(yy - 100) < 20) & (xx > 60) & (xx < 220), 14.0, 4.5)  # pink skin in pinkish ear fur
    a = np.where(yy > 170, 1.5, a)                                          # his whiter head fur, far below
    a = np.where((abs(yy - 100) == 20) & (xx > 60) & (xx < 220), 9.0, a)    # the skin's soft edge
    L = np.full((H, W), 60.0)
    mask = np.ones((H, W), bool)
    inner = np.full((H, W), 50.0)
    got = [light.ear_skin(a, L, light.box_mask(H, W, box) & mask, inner, mask, 1.5)[:2]
           for box in ((40, 40, 150, 160), (40, 40, 260, 160), (0, 0, 300, 200))]
    for skin, faint in got[1:]:
        assert (skin == got[0][0]).all() and (faint == got[0][1]).all()
    assert got[0][0][100, 61:220].all()                                     # the whole strip, past the small box


def test_the_mouth_is_joined_along_the_philtrum_and_each_lip_line():
    H, W = 80, 100
    L = np.full((H, W), 70.0)
    Lm = np.full((H, W), 70.0)
    L[10:40, 49:51] = 30.0                                              # the philtrum
    L[40:42, 30:70] = 30.0                                              # the lips' line, joined to it
    L[60:63, 10:14] = 30.0                                              # a dark bit of fur nearby, not joined
    zone = np.ones((H, W), bool)
    seed = light.philtrum_seed(H, W, (50, 5), (50, 40), [(30, 41), (69, 41)])
    mouth, core, level = light.mouth_rule(L, Lm, zone, seed)
    assert mouth[10:40, 49:51].all() and mouth[40:42, 30:70].all()
    assert not mouth[60:63, 10:14].any() and level == 30.0


def test_every_place_looked_at_is_inside_its_photo():
    import pixel_models as px
    for key, f in light.PHOTO_FEATURES.items():
        assert key in px.PHOTOS and key != "anchor"
        H, W = np.asarray(Image.open(ROOT / px.PHOTOS[key]["path"])).shape[:2]
        boxes = f.get("eyes", []) + f.get("ears", []) + f.get("peets", []) + \
            [f[k] for k in ("nose", "mouth") if k in f]
        for x0, y0, x1, y1 in boxes:
            assert 0 <= x0 < x1 <= W and 0 <= y0 < y1 <= H, (key, (x0, y0, x1, y1))
        if "mouth" in f:
            assert "nose" in f and "philtrum_bottom" in f


def test_no_box_cuts_his_eye_ear_or_peet_off_unnoticed():
    """Lesson 46: in the latest run (data/scene/light/l0.json), wherever a box, not the rule, decides where his eye,
    ear skin or a peet mark ends, it is named for the owner (BOX_CUTS_NAMED); every other such box cuts nothing
    off. His nose and mouth are stopped by their boxes on purpose."""
    import json
    doc = json.loads((ROOT / "data/scene/light/l0.json").read_text())
    named = {(k, light.box_name(kind, light.PHOTO_FEATURES[k][kind][i])) for k, kind, i in light.BOX_CUTS_NAMED}
    checked = 0
    for key, p in doc["flat_maps"]["photos"].items():
        if key == "anchor":
            continue
        cuts = p["measured"]["cut_off_by_its_box_px"]
        f = light.PHOTO_FEATURES[key]
        assert set(cuts) == {light.box_name(kind, b) for kind in light.BOX_KINDS
                             for b in (f.get(kind, []) if kind in ("eyes", "ears", "peets") else
                                       [f[kind]] if kind in f else [])}, key    # this run used today's boxes
        for name, n in cuts.items():
            checked += 1
            assert n == 0 or "on purpose" in name or (key, name) in named, (key, name, n)
    assert checked > 20
    for (k, kind, i), (alt, what) in light.BOX_CUTS_NAMED.items():
        x0, y0, x1, y1 = light.PHOTO_FEATURES[k][kind][i]
        assert alt[0] <= x0 and alt[1] <= y0 and alt[2] >= x1 and alt[3] >= y1 and what   # a bigger box


def test_a_box_that_cuts_a_part_in_two_is_caught():
    """The check behind lesson 46, on a made-up ear: pink skin running past the box's edge is counted."""
    H, W = 200, 300
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.where((abs(yy - 100) < 20) & (xx > 60) & (xx < 220), 16.0, 2.0)  # a pink strip, x 61-219
    L = np.full((H, W), 60.0)
    mask = np.ones((H, W), bool)
    inner = np.full((H, W), 50.0)
    cut_box, whole_box = (40, 40, 150, 160), (40, 40, 260, 160)
    for box, carries_on in ((cut_box, True), (whole_box, False)):
        bigger = (box[0] - 40, box[1] - 40, box[2] + 40, box[3] + 40)
        skin_big, _, _ = light.ear_skin(a, L, light.box_mask(H, W, bigger) & mask, inner, mask)
        past = skin_big & ~light.box_mask(H, W, box)
        assert past.any() == carries_on


def _sensitive_spots(measured):
    """Every spot listed on his eyes, ears and peets in one photo's measurements (l0.json)."""
    out = [("peet spot", d) for d in measured.get("hock_marks", [])]
    out += [("outline gap", d) for d in measured.get("outline_gaps", []) if d["sensitive"]]
    out += [("eye shine", d) for e in measured.get("eyes", []) for d in e.get("bright_pieces_inside_its_shape", [])]
    out += [("ear skin", d) for e in measured.get("ear_insides", []) for d in e.get("pieces", [])]
    out += [("ear faint pink", d) for e in measured.get("ear_insides", []) for d in e.get("faint_pink_beside_it", [])]
    out += [("ear mark", d) for d in measured.get("ear_marks", [])]
    return out


def _small_ear_bits(measured):
    """The bits of skin and faint pink too small to list one by one, counted by decision."""
    for e in measured.get("ear_insides", []):
        for kind, name in (("ear skin", "small_pieces"), ("ear faint pink", "small_faint_pink_beside_it")):
            if e.get(name):
                yield kind, e[name]


def test_every_spot_on_his_eyes_ears_and_peets_is_decided_one_by_one():
    """Sensitive Bnuy Areas (owner, 2026-12-09; METHOD §3): in the latest run every spot the rules find on his eyes,
    ears and peets in the other photos has a decision made for it in tools/light_spots.py, with its reason; and every
    decision there still matches a spot (none left behind when a rule changes). The bits of ear skin too small to list
    are decided for their photo as a whole ("all")."""
    import json
    import light_spots
    doc = json.loads((ROOT / "data/scene/light/l0.json").read_text())
    used, n = set(), 0
    for key, p in doc["flat_maps"]["photos"].items():
        if key == "anchor":
            continue
        for kind, d in _sensitive_spots(p["measured"]):
            n += 1
            assert d["decided_by"] is not None and "not yet looked at" not in d["why"], (key, kind, d["at_px"])
            assert d["decision"] in ("not touched", "background", "fur")
            used.add((key, kind, d["decided_by"] if d["decided_by"] == "all" else tuple(d["decided_by"])))
        for kind, counts in _small_ear_bits(p["measured"]):
            assert set(counts) <= {"not touched", "background", "fur"}, (key, kind, counts)
            assert light_spots.decide(key, kind, (-999, -999)) is not None, (key, kind)
            used.add((key, kind, "all"))
    assert n > 100
    assert set(light_spots.SPOTS) <= used, set(light_spots.SPOTS) - used


def test_a_spot_takes_the_nearest_decision_made_for_it_else_the_photos_own():
    import light_spots
    keep = dict(light_spots.SPOTS)
    try:
        light_spots.SPOTS.clear()
        light_spots.SPOTS.update({("x", "peet spot", (99, 101)): ("background", "a"),
                                  ("x", "peet spot", (102.5, 100.5)): ("not touched", "b"),
                                  ("x", "peet spot", "all"): ("fur", "c")})
        assert light_spots.decide("x", "peet spot", (101.6, 100.5))[:2] == ("not touched", "b")   # the nearer
        assert light_spots.decide("x", "peet spot", (99.5, 100.5))[:2] == ("background", "a")
        assert light_spots.decide("x", "peet spot", (150, 150))[:2] == ("fur", "c")              # none near
        assert light_spots.decide("y", "peet spot", (100, 100)) is None
    finally:
        light_spots.SPOTS.clear()
        light_spots.SPOTS.update(keep)


def test_two_marks_whose_soft_edges_meet_never_share_a_pixel():
    """Lesson 49: along a dark fringe one mark's soft edge reached over its neighbours, so a 'not touched' decision
    silently covered spots decided 'background'. Each pixel now belongs to the mark whose core is nearest; together
    they still cover exactly what they covered before."""
    L = np.full((40, 60), 70.0)
    L[18:23, 10:15] = 55.0                      # two faint cores (half way: 62.5, below the fur's 70)...
    L[18:23, 40:45] = 55.0
    L[19:22, 15:40] = 61.0                      # ...joined by a fringe darker than half way, too faint to be a core
    Lm = np.full_like(L, 70.0)
    region = np.ones(L.shape, bool)
    marks, found = light.dark_marks(L, Lm, region, inside_px=1)
    assert len(found) == 2
    a, b = found[0]["_mask"], found[1]["_mask"]
    assert not (a & b).any()
    assert ((a | b) == marks).all()
    assert a[20, 12] and b[20, 42] and a[20, 20] and b[20, 35]      # each keeps its own core and its own side
