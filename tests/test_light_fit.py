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


def test_only_the_light_comes_out_and_both_ways():
    """Purely subtractive (owner, 2026-12-15): the light comes out and nothing else. His own colours (a cream peet, a
    grey place, a pink mark, each hair) keep every relation to each other. The light's colour on his forehead is
    white, so his forehead's hue is the photo's. With the photo's brightness, his overall brightness stays the
    photo's: where the light brightened him comes off as well as where it darkened him. With his forehead's, his
    forehead is the photo's and the rest of him comes out brighter."""
    rng = np.random.default_rng(8)
    H, W = 120, 100
    yy, xx = np.mgrid[:H, :W] / H
    coat = np.array([0.55, 0.53, 0.53]) * (1 + 0.1 * rng.normal(size=(H, W, 1)))           # his white, hair by hair
    coat[90:, :40] *= [1.06, 1.0, 0.85]                                                      # a cream peet, lighter
    coat[90:, :40] *= 1.15
    coat[40:60, 60:90] *= 0.8                                                                # a grey place of his own
    coat[50:55, 20:25] *= [1.1, 0.7, 0.8]                                                    # a pink mark
    shade = (1.2 - 0.8 * yy)[..., None]                                                      # lit from above
    tint = np.exp(np.clip(yy - 0.4, 0, None)[..., None] * np.array([-0.3, 0.0, 0.4]))      # bluer toward the floor
    Lc = shade * tint * np.array([1.0, 0.95, 0.8])                                           # a warm lamp
    I = coat * Lc
    fur = np.ones((H, W), bool)
    fh = (yy < 0.15) & (xx > 0.3) & (xx < 0.7)                                               # his forehead
    gm = lambda v, w: np.exp(np.log(v[w]).mean(0))
    for brightness in ("the photo's", "his forehead's"):
        A = I / (Lc / F.light_scale(Lc, fh, fur, brightness))
        k = A / coat
        assert np.allclose(k, k[0, 0])                                                       # only the light came out
        hue = lambda v: v / v[1]
        assert np.allclose(hue(gm(A, fh)), hue(gm(I, fh)))                                   # his forehead's hue
        lighter = (A @ F.LUMA > I @ F.LUMA * 1.001).mean()
        if brightness == "the photo's":
            light_now = Lc / F.light_scale(Lc, fh, fur, brightness)
            assert np.isclose(gm(light_now @ F.LUMA, fur), 1.0)                              # the light averages 1
            assert np.isclose(gm(A @ F.LUMA, fur), gm(I @ F.LUMA, fur), rtol=0.01)           # his overall brightness
            assert 0.2 < lighter < 0.8                                                       # the light out both ways
        else:
            assert np.allclose(gm(A, fh), gm(I, fh))                                         # his forehead, as photo
            assert lighter > 0.85                                                            # the rest made brighter
    import pytest
    with pytest.raises(ValueError):
        F.light_scale(Lc, fh, fur, "his ears'")
    assert F.BRIGHTNESS == "his forehead's"            # the owner's choice (2026-12-15): "where he is actually fullbright"


def test_the_smooth_fill_refuses_to_run_with_nothing_known():
    """A part too small to measure must stop, not loop forever (2026-12-14: per-part runs hung)."""
    import pytest
    with pytest.raises(ValueError):
        F.fill_smooth(np.zeros((10, 10, 1)), np.zeros((10, 10), bool), np.ones((10, 10), bool), 2)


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
    X = N * 6.0                                                                              # a ball 6 cm across
    S = dict(m=dict(rgb=np.full((H, W, 3), 150, np.uint8), mask=mask, inner=inner, measured=mask), N=N, X=X,
             cam=np.array([0.0, 0.0, 100.0]), good=mask, cm_per_px=0.1)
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


def test_the_photos_shadow_under_him_only_changes_its_own_light_there():
    """The photo's own light carries the shadow under him as it really was (owner, 2026-12-22): where the shadow is
    given, the light is that much more or less, exactly; everywhere else, and with no shadow, nothing changes."""
    import light
    H, W, r = 140, 140, 60.0
    yy, xx = np.mgrid[:H, :W]
    nx, ny = (xx - 70) / r, -(yy - 70) / r
    mask = nx ** 2 + ny ** 2 < 0.95
    N = np.zeros((H, W, 3))
    N[..., 0], N[..., 1] = nx, ny
    N[..., 2] = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))
    S = dict(m=dict(rgb=np.full((H, W, 3), 150, np.uint8), mask=mask, inner=ndi.distance_transform_edt(mask),
                    measured=mask), N=N, X=N * 6.0, cam=np.array([0.0, 0.0, 100.0]), good=mask, cm_per_px=0.1)
    T = dict(S=S, el=np.where(mask, light.FUR, 0), true=np.full((H, W, 3), 0.5), to_light=np.ones(3))
    p = F.studio(60, 0)
    patch = mask & (ny < -0.6)                                                               # under him
    shadow = np.ones((H, W, 3))
    shadow[patch] = (1.45, 1.48, 1.27)
    lit0, L0 = F.relight(T, p)
    lit1, L1 = F.relight(T, p, shadow)
    k = (L1 / L0)[mask & ~patch]
    assert np.allclose(k, k.flat[0])                                                         # only the exposure
    assert np.allclose((L1 / L0)[patch] / k.flat[0], (1.45, 1.48, 1.27))
    assert np.array_equal(F.relight(T, p, np.ones((H, W, 3)))[0], lit0)


def test_the_light_follows_the_way_each_part_faces():
    """The light follows his shape (SHAPE_CM), not a blur across the picture: two slopes side by side (a ridge), one
    facing his left and one his right, under a light from his left: the one facing it is lit, the other is not,
    right up close to the ridge. His fine bumps (finer than SHAPE_CM) do not change the light: they stay his."""
    import light
    H, W, cpp = 120, 160, 0.05                                                               # 8 cm across
    yy, xx = np.mgrid[:H, :W]
    x = (xx - 80) * cpp
    mask = np.ones((H, W), bool)
    el = np.full((H, W), light.FUR)
    p = F.studio(90, 90, wrap=0.0, above=(0, 0, 0), below=(0, 0, 0))                         # from his left only

    def lit(bumps):
        X = np.stack([x, -(yy - 60) * cpp, 5.0 - 0.8 * np.abs(x) + bumps], -1)              # a ridge toward camera
        S = dict(m=dict(rgb=np.full((H, W, 3), 150, np.uint8), mask=mask, measured=mask), X=X,
                 cam=np.array([0.0, 0.0, 100.0]), N=np.zeros((H, W, 3)), good=mask, cm_per_px=cpp)
        return F.gentle_light(p, S, el) @ F.LUMA
    L = lit(0.0)
    near = (slice(20, 100), slice(None))
    his_left, his_right = L[near][:, 90:100].mean(), L[near][:, 60:70].mean()               # 0.5-1 cm from the ridge
    assert his_left > 2 * his_right                                                          # each side its own light
    Lb = lit(0.05 * np.sin(xx * 1.3) * np.sin(yy * 1.1))                                     # his fur, finer than 1 cm
    assert np.abs(Lb - L)[near].max() / L[near].mean() < 0.005                               # the bumps stay his


def test_how_direct_the_light_is():
    """The main light's share of all the light: all of it facing a hard main light with no fill, none facing away,
    and in between with a fill (owner 2026-12-15: each part's colour from the photo that lights it most directly)."""
    p = np.r_[0, 0, 0.0, 1, 1, 1, 0, 0, 0, 0, 0, 0]                  # a hard main light from straight up, no fill
    N = np.array([[0, 1, 0], [0, -1, 0], [1, 0, 0]], float)
    assert np.allclose(F.direct_share(p, N), [1, 0, 0])
    p[6:9] = 1.0                                                      # a fill from above as strong as the main light
    s = F.direct_share(p, N[:1])
    assert 0.45 < s[0] < 0.55


def test_the_brightest_lit_place_is_its_top_five_percent_seen_head_on():
    """Each photo's white is where its light on him is brightest, as his forehead on the anchor; a grazing view
    never counts."""
    H, W = 40, 50
    lum = np.random.default_rng(0).permutation(np.linspace(0.2, 1.0, H * W)).reshape(H, W)   # no ties
    Lc = np.repeat(lum[..., None], 3, -1) / np.array(F.LUMA).sum()
    measure = np.ones((H, W), bool)
    cos = np.ones((H, W)); cos[:, -5:] = 0.2                           # these columns seen edge-on
    S = dict(good=np.ones((H, W), bool), cos=cos)
    fh = F.brightest_lit(S, Lc, measure)
    assert fh.any() and not fh[:, -5:].any()
    assert abs(fh.sum() - 0.05 * H * (W - 5)) <= 1                     # 5% of what may count
    allowed = lum[:, :-5]
    assert lum[fh].min() >= np.sort(allowed.ravel())[-int(fh.sum())] - 1e-12   # and the brightest of it


def test_the_marks_check_skips_a_mark_this_photo_does_not_show():
    """Another photo's eyes are one mark with their rings (EYE_AND_RING): it is checked; marks absent are skipped."""
    import light
    H, W = 60, 60
    el = np.full((H, W), light.FUR)
    el[20:30, 20:30] = light.EYE_AND_RING
    him = np.ones((H, W), bool)
    fur = el == light.FUR
    rgb = np.full((H, W, 3), 200.0); rgb[el == light.EYE_AND_RING] = 20.0
    out = F.marks_lab(rgb, rgb, him, fur, el, near_px=5, peets=False)
    key = "his eyes with their rings (one mark where not split)"
    assert key in out and "his eyes" not in out and "his nose" not in out
    assert out[key]["photo"]["L_against_the_fur_around_it"] < -50


def test_the_light_reads_the_front_photos_surface_without_the_ears_depth(monkeypatch):
    """Found 2026-12-23: the ears' depth from 03 and 07 (for his 3D model) moved the light read on his forehead and
    dimmed the approved Fullbright by about 1%. The light and the Fullbright read the surface they were approved on."""
    import pytest
    import pixel_models as px
    import light_fit as F
    seen = {}

    class Stop(Exception):
        pass

    def fake(key, ear_depth=True):
        seen["args"] = (key, ear_depth)
        raise Stop
    monkeypatch.setattr(px, "load", fake)
    with pytest.raises(Stop):
        F.surface("anchor")
    assert seen["args"] == ("anchor", False)
