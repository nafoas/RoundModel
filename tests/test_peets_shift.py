"""His peets kept at the photo's distance from his forehead (tools/peets_shift.py). Synthetic, fast."""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import peets_shift as ps  # noqa: E402


def test_colour_past_white_survives_the_round_trip():
    v = np.array([0.0, 0.002, 0.2, 0.9, 1.0, 1.5, 2.8])
    s = ps.srgb_ext(v)
    assert s[-1] > 255 and s[-2] > 255                              # past white stays past white, not clipped
    assert np.allclose(ps.lin_ext(s), v, atol=1e-9)


def _scene():
    rng = np.random.default_rng(3)
    A = rng.uniform(0.2, 1.4, (40, 60, 3))                           # some of it past full white, like his right peet
    peet = np.zeros((40, 60), bool)
    peet[20:35, 10:30] = True
    him = np.ones((40, 60), bool)
    him[:, 55:] = False
    return A, peet, him


def test_every_pixel_of_the_peet_keeps_its_exact_distance_to_every_other():
    A, peet, him = _scene()
    w = ps.fade(peet, him, 0.05, 0.3)
    A2, below, touched = ps.shifted(A, [(w, (-20.0, -15.0, -10.0))])
    s, s2 = ps.srgb_ext(A), ps.srgb_ext(A2)
    d = s[peet] - s[peet][0]
    d2 = s2[peet] - s2[peet][0]
    assert not below.any()
    assert np.allclose(d, d2, atol=1e-6)                             # every hair and mark kept
    assert np.allclose(s2[peet] - s[peet], (-20.0, -15.0, -10.0), atol=1e-6)


def test_off_him_and_beyond_the_fade_nothing_changes():
    A, peet, him = _scene()
    w = ps.fade(peet, him, 0.05, 0.3)
    A2, _, touched = ps.shifted(A, [(w, (-20.0, -15.0, -10.0))])
    assert np.array_equal(A2[~touched], A[~touched])
    assert not touched[~him].any()
    assert w[peet].min() == 1.0 and w[~him].max() == 0.0


def test_the_fade_falls_off_with_distance_from_the_peet():
    peet = np.zeros((10, 200), bool)
    peet[:, :50] = True
    him = np.ones_like(peet)
    w = ps.fade(peet, him, 0.01, 0.3)                                # 100 px per cm: 0.3 cm is 30 px
    assert np.isclose(w[5, 49 + 30], np.exp(-0.5), atol=1e-6)
    assert (np.diff(w[5, 49:]) <= 0).all()


def test_the_offset_puts_the_peet_at_the_photos_distance_from_his_white():
    rng = np.random.default_rng(5)
    photo = rng.uniform(60, 200, (30, 30, 3))
    fb = rng.uniform(100, 250, (30, 30, 3))
    peet = np.zeros((30, 30), bool)
    peet[:10] = True
    white = np.zeros((30, 30), bool)
    white[20:] = True
    d_photo, d_fb, o = ps.offset(photo, fb, peet, white)
    after = fb.copy()
    after[peet] += o
    assert np.allclose(after[peet].mean(0) - after[white].mean(0), d_photo)


def test_below_black_is_counted_and_set_just_above_black():
    A = np.full((4, 4, 3), 0.01)
    w = np.ones((4, 4))
    A2, below, _ = ps.shifted(A, [(w, (-200.0, -200.0, -200.0))])
    assert below.all()
    assert np.allclose(A2, ps.FLOOR)


def test_toward_puts_the_peet_as_far_from_his_white_as_the_other_photos_peets_are():
    under = dict(peet_srgb=[195.4, 180.7, 167.9], white_srgb=[219.7, 208.3, 199.5])     # 10's, in its Fullbright
    peet, white = np.array([214.5, 204.5, 185.0]), np.array([204.5, 198.3, 197.5])
    o = ps.toward(peet, white, under)
    d_under = ps.lab_of(under["peet_srgb"]) - ps.lab_of(under["white_srgb"])
    assert np.allclose(ps.lab_of(peet + o) - ps.lab_of(white), d_under, atol=1e-3)


def test_in_proportion_keeps_the_match_and_every_mark_in_proportion():
    """Changed in proportion (owner, 2026-12-22: "Holistically change his marks, don't blanket change them"): each
    peet's white fur has exactly the mean the flat offset gives it, every pixel of the peet (its marks too) keeps its
    proportion to every other, the fade beyond it is a gain too, and nothing beyond the fade changes."""
    rng = np.random.default_rng(3)
    H, W = 60, 80
    him = np.zeros((H, W), bool)
    him[5:55, 5:75] = True
    peet = np.zeros((H, W), bool)
    peet[30:50, 10:40] = True
    A = np.where(him[..., None], 0.6 + 0.1 * rng.random((H, W, 3)), 1.0)
    A[38:42, 20:24] = 0.12                                                          # a dark mark on the peet
    fur = peet.copy()
    fur[38:42, 20:24] = False
    w = ps.fade(peet, him, 0.05)
    o = np.array([-30.0, -28.0, -15.0])
    A2, touched, gains = ps.in_proportion(A, [(w, o)], {"his right peet": dict(fur=fur, peet=peet)})
    assert np.allclose(ps.srgb_ext(A2[fur]).mean(0), ps.srgb_ext(A[fur]).mean(0) + o, atol=1e-6)
    r = A2[peet] / A[peet]
    assert np.allclose(r, r[0])                                                     # one gain over the whole peet
    beyond = touched & ~peet
    assert beyond.any() and np.all((A2[beyond] < A[beyond]) | np.isclose(A2[beyond], A[beyond]))
    assert np.array_equal(A2[~touched], A[~touched])
    flat, _, _ = ps.shifted(A, [(w, o)])
    mark = np.zeros((H, W), bool)
    mark[38:42, 20:24] = True
    ring = peet & ~mark & (ndi.distance_transform_edt(~mark) <= 4)
    ratio = lambda X: X[mark].mean(0) / X[ring].mean(0)                             # per channel
    assert np.allclose(ratio(A2), ratio(A))                                         # the mark as dark as before
    assert (ratio(flat) < ratio(A) - 0.02).all()                                    # a flat offset darkens it


def test_a_shorter_colour_fade_changes_only_what_is_beyond_the_peet():
    """The preview of 2026-12-22 (the peet's colour fading out faster than its brightness): on the peet nothing
    differs; just beyond it, its brightness change is the same and only its colour change is less."""
    rng = np.random.default_rng(5)
    H, W = 60, 80
    him = np.zeros((H, W), bool)
    him[5:55, 5:75] = True
    peet = np.zeros((H, W), bool)
    peet[30:50, 10:40] = True
    A = np.where(him[..., None], 0.5 + 0.1 * rng.random((H, W, 3)), 1.0)
    w = ps.fade(peet, him, 0.05)
    o = np.array([20.0, 13.0, 19.0])
    pz = {"his left peet": dict(fur=peet, peet=peet)}
    same, _, g = ps.in_proportion(A, [(w, o)], pz)
    short, _, _ = ps.in_proportion(A, [(w, o)], pz, him, 0.05, 0.1)
    assert np.allclose(short[peet], same[peet])
    near = him & ~peet & (ndi.distance_transform_edt(~peet) == 3)
    luma = np.array([0.2126, 0.7152, 0.0722])
    b = lambda X: np.log(X[near] / A[near]) @ luma
    assert np.allclose(b(short), b(same))                                           # the same brightness change
    tint = lambda X: np.log(X[near] / A[near]) - b(X)[:, None]
    assert (np.abs(tint(short)) < np.abs(tint(same))).all()                         # less of its colour
