"""The light step's L2 (tools/light_fit.py): the light's directions are his (+X his left, +Y up, +Z his forward),
and a known light on a synthetic round shape is found again from its colours alone. Synthetic, fast."""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light_fit as F  # noqa: E402


def test_directions_are_his():
    assert np.allclose(F.direction(0, 0), [0, 1, 0])                 # straight up
    assert np.allclose(F.direction(90, 90), [1, 0, 0], atol=1e-12)   # level, toward his left
    assert np.allclose(F.direction(90, 0), [0, 0, 1], atol=1e-12)    # level, toward his forward
    assert np.allclose(F.direction(90, -90), [-1, 0, 0], atol=1e-12)  # level, toward his right


def _sphere(n=6000, seed=0):
    v = np.random.default_rng(seed).normal(size=(n, 3))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return v[v[:, 2] > 0.05]                                          # the half a front camera sees


def test_a_known_light_is_found_again():
    N = _sphere()
    white = np.array([0.72, 0.65, 0.60])
    true = np.r_[40, -60, 0.3, 0.8, 0.75, 0.6, 0.25, 0.27, 0.32, 0.05, 0.06, 0.12]
    I = white * F.shading(true, N)
    p = F.fit_light(N, I, white)
    assert np.abs(white * F.shading(p, N) - I).max() < 0.01          # it explains the colours
    d, e = F.direction(p[0], p[1]), F.direction(true[0], true[1])
    assert np.degrees(np.arccos(np.clip(d @ e, -1, 1))) < 5          # and the main light is where it was


def test_stray_hairs_cannot_pull_the_light():
    N = _sphere(seed=1)
    white = np.array([0.72, 0.65, 0.60])
    true = np.r_[40, -60, 0.3, 0.8, 0.75, 0.6, 0.25, 0.27, 0.32, 0.05, 0.06, 0.12]
    I = white * F.shading(true, N)
    bad = np.random.default_rng(2).choice(len(N), len(N) // 20, replace=False)
    I[bad] = 0.02                                                     # 5% dark stray hairs
    p = F.fit_light(N, I, white)
    good = np.setdiff1d(np.arange(len(N)), bad)
    assert np.median(np.abs(white * F.shading(p, N[good]) - I[good])) < 0.005


def test_the_checkerboard_splits_into_2cm_patches():
    X = np.array([[0.5, 0.5, 0.5], [2.5, 0.5, 0.5], [2.5, 2.5, 0.5], [0.5, 0.5, 2.5]])
    assert list(F.checkerboard(X)) == [True, False, True, False]


def test_any_distant_light_reproduces_the_12_number_light():
    """The diagnostic's general light (27 numbers) can do what the 12-number light does, so if it leaves the same
    patches, they are not the 12-number light's fault."""
    N = _sphere(seed=2)
    p = np.r_[50, -60, 0.3, 0.7, 0.65, 0.5, 0.5, 0.55, 0.65, 0.05, 0.05, 0.12]
    white = np.array([0.72, 0.65, 0.6])
    I = white * F.shading(p, N)
    coef = F.fit_any_distant_light(N, I, white)
    err = np.abs(white * (F.sh2_basis(N) @ coef) - I)
    assert np.median(err) < 0.01


def test_a_flattened_coat_is_caught():
    """L5 check 8: smoothing his broad colour away shows as lost 'layers'; his single hairs are measured apart."""
    rng = np.random.default_rng(3)
    H = W = 200
    yy, xx = np.mgrid[:H, :W]
    base = np.stack([200 + 15 * np.sin(xx / 25), 195 + 0 * xx, 190 + 12 * np.cos(yy / 30)], -1)   # broad layers
    hairs = rng.normal(0, 4, (H, W, 1))
    coat = base + hairs
    flat = base.mean((0, 1)) + hairs
    fur = np.ones((H, W), bool)
    v_coat, v_flat = F.variety(coat, fur, 0.05), F.variety(flat, fur, 0.05)
    assert v_flat["b* layers"] < 0.3 * v_coat["b* layers"]
    assert abs(v_flat["L* single hairs"] - v_coat["L* single hairs"]) < 0.3


def test_the_smooth_fill_reaches_everywhere_and_keeps_what_is_known():
    f = np.zeros((60, 60, 3)); f[:, :30] = 1.0
    have = np.zeros((60, 60), bool); have[:, :30] = True
    where = np.ones((60, 60), bool)
    out = F.fill_smooth(f, have, where, 3)
    assert np.isfinite(out).all() and np.allclose(out[:, :30], 1.0)
    assert np.allclose(out[:, 30:], 1.0)                              # only ones known: ones carried over


def test_only_the_blankets_blue_comes_out_and_his_hairs_and_warmth_stay():
    """The navy blanket's blue the fitted light misses (growing down him) is read off his white fur and taken out;
    a warm patch of his own (like his peets' cream) is left alone; his hair-by-hair colour stays; no brightness."""
    rng = np.random.default_rng(4)
    H, W = 160, 120
    yy = np.mgrid[:H, :W][0] / H
    coat = np.array([0.45, 0.43, 0.42]) * (1 + 0.15 * rng.normal(size=(H, W, 1)))          # his white, hair by hair
    coat[..., 2] *= 1 + 0.05 * rng.normal(size=(H, W))                                      # and their own colour
    coat[:40, :30] *= [1.04, 1.0, 0.9]                                                      # a warm patch, his own
    blue = np.exp(np.clip(yy - 0.5, 0, None)[..., None] * 0.4 * F.BLANKET_BLUE)            # the blanket, lower half
    I = coat * blue
    predicted = np.full((H, W, 3), [0.45, 0.43, 0.42])                                      # a light that misses it
    fur = np.ones((H, W), bool)
    zero = yy < 0.3                                                                         # fur it cannot reach
    K = F.blanket_read(I, predicted, fur, zero, fur, 8)
    assert np.allclose(K @ F.LUMA, 1, atol=1e-6)                                             # colour only
    A = I / K
    ratio = lambda v: (v[..., 2] / v[..., 0])
    top, bottom = ratio(A)[50:60, 40:-20].mean(), ratio(A)[-40:-30, 20:-20].mean()
    assert abs(bottom / top - 1) < 0.03                                                      # the blue is out
    assert ratio(I)[-40:-30, 20:-20].mean() / ratio(I)[50:60, 40:-20].mean() - 1 > 0.08      # (it was there)
    warm = (slice(5, 30), slice(3, 22))
    assert abs(ratio(A)[warm].mean() / ratio(coat)[warm].mean() - 1) < 0.01                 # his warmth stays
    inner = (slice(20, -20), slice(20, -20))
    hairs = lambda v: np.std(ratio(v)[inner] - ndi.gaussian_filter(ratio(v), 10)[inner])
    assert abs(hairs(A) / hairs(coat) - 1) < 0.1                                             # his hairs stay


def test_by_size_finds_hairs_fine_and_the_blue_broad():
    rng = np.random.default_rng(5)
    H = W = 300
    yy = np.mgrid[:H, :W][0]
    hairs = np.repeat(rng.normal(0, 6, (H, W, 1)), 3, -1)
    broad = np.stack([0 * yy, 0 * yy, -0.12 * yy], -1)                                       # bluer toward the bottom
    fur = np.ones((H, W), bool)
    inner = np.full((H, W), 999.0)
    b = F.by_size(180 + hairs + broad, fur, inner, 0.05)               # 15 cm across
    assert b["L*"]["finer than 1 mm"] > 3 * b["L*"]["broader than 3 cm"]                     # hairs are fine
    assert b["b*"]["broader than 3 cm"] > 3 * b["b*"]["1-3 mm"]                              # the blue is broad


def test_his_white_is_evened_but_his_hairs_greys_and_marks_stay():
    """Every colour his white fur shows broadly is the light's (the blanket's blue growing down him, a lamp's warm
    patch) and comes out; his hair-by-hair colour, his greys (brightness) and a mark's colour against the fur around
    it stay; one smooth field over all of him, so two parts side by side get no seam between them."""
    rng = np.random.default_rng(5)
    H, W = 160, 120
    yy, xx = np.mgrid[:H, :W] / H
    coat = np.array([0.45, 0.43, 0.42]) * (1 + 0.15 * rng.normal(size=(H, W, 1)))          # his white, hair by hair
    coat[..., 2] *= 1 + 0.05 * rng.normal(size=(H, W))                                      # and their own colour
    coat *= (1 - 0.3 * np.exp(-((yy - 0.7) ** 2 + (xx - 0.3) ** 2) / 0.02))[..., None]     # a grey of his own
    mark = (slice(70, 80), slice(60, 70))
    coat[mark] *= [1.1, 0.8, 0.85]                                                          # a pink mark, not fur
    blue = np.exp(np.clip(yy - 0.5, 0, None)[..., None] * 0.4 * F.BLANKET_BLUE)            # the blanket, lower half
    warm = np.exp(np.exp(-((yy - 0.25) ** 2 + (xx - 0.2) ** 2) / 0.01)[..., None] * np.array([0.06, 0.0, -0.1]))
    I = coat * blue * warm
    predicted = np.full((H, W, 3), [0.45, 0.43, 0.42])                                      # a light that misses both
    him = np.ones((H, W), bool)
    fur = him.copy()
    fur[mark] = False
    E = F.colour_evened(I, predicted, fur, him, 8)
    assert np.allclose(E @ F.LUMA, 1, atol=1e-6)                                             # colour only
    A = I / E
    ratio = lambda v: (v[..., 2] / v[..., 0])
    inner = (slice(20, -20), slice(20, -20))
    broad = ndi.gaussian_filter(ratio(A), 12)[inner]
    assert broad.std() / ndi.gaussian_filter(ratio(I), 12)[inner].std() < 0.15              # broad colour out
    hairs = lambda v: np.std(ratio(v)[inner] - ndi.gaussian_filter(ratio(v), 10)[inner])
    assert abs(hairs(A) / hairs(coat) - 1) < 0.1                                             # his hairs stay
    lum = lambda v: ndi.gaussian_filter(v @ F.LUMA, 6)[inner]
    assert np.corrcoef(lum(A).ravel(), lum(I).ravel())[0, 1] > 0.99                          # his greys stay
    ring = np.ones((18, 18), bool)
    ring[4:14, 4:14] = False                                                                 # the fur around it
    around = (slice(66, 84), slice(56, 74))
    rel = lambda v: ratio(v)[mark].mean() / ratio(v)[around][ring].mean()
    assert abs(rel(A) / rel(I) - 1) < 0.03                                                   # the mark's look stays
    step = np.abs(np.diff(np.log(E), axis=0)).max() + np.abs(np.diff(np.log(E), axis=1)).max()
    assert step < 0.02                                                                       # one smooth field


def test_the_smooth_fill_refuses_to_run_with_nothing_known():
    """A part too small to measure must stop, not loop forever (2026-12-14: per-part runs hung)."""
    import pytest
    with pytest.raises(ValueError):
        F.fill_smooth(np.zeros((10, 10, 1)), np.zeros((10, 10), bool), np.ones((10, 10), bool), 2)


def test_a_glow_brighter_than_his_white_goes_into_the_light_and_nothing_else_does():
    """Where the light is wrongly dark, his true colour glows brighter than his white: that glow (broad) comes down to
    his white's brightest; elsewhere nothing changes; his hairs and the glow's colour stay."""
    rng = np.random.default_rng(6)
    H, W = 160, 120
    yy, xx = np.mgrid[:H, :W] / H
    A = np.array([0.55, 0.53, 0.52]) * (1 + 0.1 * rng.normal(size=(H, W, 1)))             # his white, hair by hair
    A *= (1 - 0.25 * (yy > 0.5))[..., None]                                                # his own grey, lower half
    glow = np.exp(-((yy - 0.8) ** 2 + (xx - 0.5) ** 2) / 0.004)[..., None]
    G = A * (1 + 0.6 * glow)                                                                # a glow, the light's
    fur = np.ones((H, W), bool)
    white_where = (yy < 0.3) & (xx > 0.2) & (xx < 0.8)                                       # his forehead
    X = F.brighter_than_his_white(G, fur, white_where, fur, 4)
    assert X.min() >= 1.0 and X.shape == (H, W, 1)
    out = G / X
    assert np.allclose(X[glow[..., 0] < 1e-4], 1.0)                                          # elsewhere untouched
    sm = lambda v: np.exp(ndi.gaussian_filter(np.log(v @ F.LUMA), 4))                     # broad (log: hairs equal)
    assert sm(out)[110:150, 40:80].max() <= sm(G)[white_where].max() * 1.02                  # down to his white
    assert sm(G)[110:150, 40:80].max() > sm(G)[white_where].max() * 1.05                     # (it glowed)
    inner = (slice(115, 145), slice(45, 75))
    hairs = lambda v: np.std((v @ F.LUMA - sm(v))[inner] / sm(v)[inner])
    assert abs(hairs(out) / hairs(G) - 1) < 0.1                                              # his hairs stay
    assert np.allclose((out[..., 2] / out[..., 0]), (G[..., 2] / G[..., 0]))                   # colour untouched


def test_relit_he_is_bright_where_a_new_light_falls():
    """His true colour lit again by a light that is not the photo's: on a round surface, a light from his left
    makes his left half the bright one (his left is the picture's right, facing the camera), from his right the
    other half, and one even light from all around leaves his colour as it is."""
    import light
    H, W, r = 140, 140, 60.0
    yy, xx = np.mgrid[:H, :W]
    nx, ny = (xx - 70) / r, -(yy - 70) / r                                                   # +X his left, +Y up
    mask = nx ** 2 + ny ** 2 < 0.95
    N = np.zeros((H, W, 3))
    N[..., 0], N[..., 1] = nx, ny
    N[..., 2] = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))                                # toward the camera
    inner = ndi.distance_transform_edt(mask)
    S = dict(m=dict(rgb=np.full((H, W, 3), 150, np.uint8), mask=mask, inner=inner), N=N, good=mask,
             cm_per_px=0.1)
    el = np.where(mask, light.FUR, 0)
    rng = np.random.default_rng(7)
    A = np.where(mask[..., None], 0.5 * (1 + 0.05 * rng.normal(size=(H, W, 1))), 1.0)       # an even coat, hairs
    T = dict(S=S, el=el, true=A, to_light=np.ones(3))
    picture_left, picture_right = mask & (nx < -0.3), mask & (nx > 0.3)
    lum = lambda v, w: float((v @ F.LUMA)[w].mean())
    lit, _ = F.relight(T, F.studio(80, 90))
    assert lum(lit, picture_right) > 1.5 * lum(lit, picture_left)                           # his left is lit
    lit, _ = F.relight(T, F.studio(80, -90))
    assert lum(lit, picture_left) > 1.5 * lum(lit, picture_right)                           # his right is lit
    lit, L = F.relight(T, None)
    assert np.allclose(L[mask], L[mask][0]) and np.allclose(lit[mask] / A[mask], lit[mask][0] / A[mask][0])
