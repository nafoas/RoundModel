"""The light step's L0 (tools/light.py): the seam rule, the pixel convention, his white, the round maps and the
per-photo flat maps' crack filling. Synthetic checks only: fast, no photos needed."""
import sys
from pathlib import Path

import numpy as np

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
    assert light.HOCK in light.NOT_TOUCHED
    assert light.NOSE_FUR not in light.NOT_TOUCHED and light.NOSE_FUR != light.FUR
    assert len(set(light.TINT.values()) - {None}) == len(light.TINT) - 1     # every element its own colour
