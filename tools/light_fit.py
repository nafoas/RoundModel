"""The light step, L1 and L2 (docs/LIGHT_PLAN.md): each photo's light, fitted on his white fur only; then the light
test on the anchor (L5 check 1, the owner's direct point of reference).

L1, his shape for light only: each photo's own surface (its MoGe-2 points, placed in the room as approved: the
anchor's placement, the others fitted to his box plus their stage A move), smoothed over about 1 cm, so his creases
(the seam under his mouth is about 7.5 mm across) stay his and are never read as light.

L2, each photo's light, a handful of numbers (12), in linear light, per colour channel:
  * the main light: its direction (2), colour (3) and softness (1: how far round him it wraps);
  * the soft fill from above (3) and from below (3: in the anchor, the navy blanket's blue).
  The camera's exposure and white balance are in those colours. His fur is taken as one colour while the light is
  fitted (his measured white, data/scene/light/l0.json); his layers come back in L3.
  Pixels used: his white fur only (element FUR: never what is not touched, his form, his ears' or nose's own-colour
  fur, whiskers, flags), more than 6 px inside his outline, measured, seen less than 80 deg edge-on, not sticking out
  of his outline, not his peets. The fit is robust (stray hairs cannot pull it). Overfitting test: fitted on half of
  his fur (2 cm patches, a checkerboard), tested on the other half.

The light test: his white fur in ONE colour, lit by the anchor's light alone, from the anchor's camera, against the
photo; what is left over is how wrong the light is.

Would any distant light do better? The most general one (second-order spherical harmonics, 27 numbers) is fitted
the same way as a diagnostic: if it leaves the same patches, their cause is not the light model's form.

    python tools/light_fit.py [keys]  -> data/scene/light/l2.json, docs/images/light/l2_light_test_anchor.png
    python tools/light_fit.py tests   -> every photo's light test numbers, l2_light_test_anchor_crops.png
    python tools/light_fit.py distant -> the anchor's light test with any distant light, by zone
    python tools/light_fit.py others [keys] -> the Fullbright Bnuy (L3) on every other photo, the anchor's approved
        method; each photo's white is where its light on him is brightest, as his forehead on the anchor
        -> data/scene/light/l3_other_photos.json, docs/images/light/l3_{key}.png and l3_{key}_crops.png
"""
from __future__ import annotations

import functools
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
import light  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/scene/light"
IMG = ROOT / "docs/images/light"
CACHE = ROOT / ".cache"

SMOOTH_CM = 0.5                     # L1: his surface smoothed with this sigma (about 1 cm across)
FIT_INSIDE_PX = light.EDGE_PX + 2   # fur used for the light: at least this far inside his outline
EDGE_ON_DEG = 80.0                  # ...and seen less edge-on than this
FIT_SAMPLE = 40000                  # pixels the fit uses per photo (random, fixed seed); every pixel is tested
PATCH_CM = 2.0                      # the overfitting test's checkerboard
OVERFIT_RATIO = 1.25                # the tested half's median error this much worse than the fitted half's: stop
BROAD_CM = 0.5                      # "his light and shade" compared over this much (single hairs averaged out)
ROBUST_SCALE = 0.02                 # linear-light error beyond which a pixel counts less (stray hairs, odd marks)
EXPECTED_TILT_DEG = 33.0            # the anchor's main light, measured 2026-11-16: about 33 deg from straight up
                                    # toward his right (DECISIONS, "The light in the anchor photo")


# ---------------------------------------------------------------------------------------------- L1
def surface(key):
    """One photo's own surface in the room, per pixel: points X, normals N (smoothed over about 1 cm, facing its
    camera), how head-on its camera sees each (cos), and where the normal can be trusted.
    The front photo: its surface as the light was fitted and the Fullbright approved on, without the ears' depth
    from 03 and 07 (tools/ear_depth.py). That depth is for his 3D model only. Here it moved the light read on his
    forehead, which sets his brightness, and so dimmed his whole approved Fullbright by about 1% (found 2026-12-23,
    building his model as the Fullbright Bnuy; owner: no change to the front photo's bnuy, not even a pixel)."""
    import pixel_models as px
    import seam_optimizer as so
    m = px.load(key, ear_depth=False)
    box = px.his_box()
    centre = np.asarray(box["centre_cm"])
    pl = px.place(m, box)
    X = px.room(m, pl)
    cam = np.asarray(pl["shift"], float)                              # its camera: the frame's origin, placed
    moves = json.loads((CACHE / "stage_a_moves.json").read_text())["moves"] \
        if (CACHE / "stage_a_moves.json").exists() else {}
    if key != "anchor" and key in moves:
        q = np.asarray(moves[key][:7], float)
        X = so.move(X.reshape(-1, 3), q, centre).reshape(X.shape)
        cam = so.move(cam[None], q, centre)[0]
    X = so.bent(X, so.load_bends().get(key), centre)              # its body's gentle bend, if it is lined up
    ok = m["measured"] & np.isfinite(X).all(-1)
    step = np.linalg.norm(X[:, 1:] - X[:, :-1], axis=-1)[ok[:, 1:] & ok[:, :-1]]
    cm_per_px = float(np.median(step))
    s = SMOOTH_CM / cm_per_px
    w = ndi.gaussian_filter(ok.astype(float), s)
    Xs = np.stack([ndi.gaussian_filter(np.where(ok, X[..., i], 0.0), s) for i in range(3)], -1) / \
        np.maximum(w, 1e-9)[..., None]
    N = np.cross(np.gradient(Xs, axis=1), np.gradient(Xs, axis=0))
    N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)
    to_cam = cam - X
    to_cam /= np.maximum(np.linalg.norm(to_cam, axis=-1, keepdims=True), 1e-12)
    flip = (N * to_cam).sum(-1) < 0
    N[flip] *= -1
    cos = (N * to_cam).sum(-1)
    good = ok & (w > 0.5) & np.isfinite(N).all(-1)
    return dict(m=m, X=X, N=N, cos=cos, good=good, cam=cam, cm_per_px=cm_per_px)


# ---------------------------------------------------------------------------------------------- L2
NAMES = ["main light: up-tilt (deg from straight up)", "main light: turn (deg from his forward toward his left)",
         "main light: softness (wrap, 0 hard .. 1 all round)"] + \
        [f"main light: {c}" for c in "RGB"] + [f"fill from above: {c}" for c in "RGB"] + \
        [f"fill from below: {c}" for c in "RGB"]


def direction(tilt_deg, turn_deg):
    """Room direction (+X his left, +Y up, +Z his forward) from tilt off straight up and turn from his forward."""
    t, p = np.radians(tilt_deg), np.radians(turn_deg)
    return np.array([np.sin(t) * np.sin(p), np.cos(t), np.sin(t) * np.cos(p)])


def shading(params, N):
    """The light falling on a surface facing N, per colour channel (linear): main light wrapped by its softness,
    fill from above and below."""
    tilt, turn, wrap = params[:3]
    S, A, B = params[3:6], params[6:9], params[9:12]
    lam = N @ direction(tilt, turn)
    main = np.maximum(0.0, (lam + wrap) / (1.0 + wrap))
    up = (1 + N[:, 1]) / 2
    return main[:, None] * S + up[:, None] * A + (1 - up)[:, None] * B


def fit_light(N, I, white, starts=None):
    """The 12 numbers that best explain the fur's linear colours I (n, 3) as white x shading(N), robustly."""
    def resid(p):
        return (white * shading(p, N) - I).ravel()
    lo = [0, -180, 0] + [0] * 9
    hi = [180, 180, 0.999] + [5] * 9
    few = np.random.default_rng(1).choice(len(N), min(4000, len(N)), replace=False)

    def resid_few(p):
        return (white * shading(p, N[few]) - I[few]).ravel()
    best = None                                                       # many starts on a few pixels: no local trap
    for tilt in (20, 50, 80, 110, 150):
        for turn in range(-180, 180, 45):
            p0 = np.r_[tilt, turn, 0.3, [0.6] * 3, [0.3] * 3, [0.2] * 3]
            r = least_squares(resid_few, p0, bounds=(lo, hi), loss="soft_l1", f_scale=ROBUST_SCALE, max_nfev=80)
            if best is None or r.cost < best.cost:
                best = r
    r = least_squares(resid, best.x, bounds=(lo, hi), loss="soft_l1", f_scale=ROBUST_SCALE, max_nfev=500)
    p = r.x.copy()
    p[1] = (p[1] + 180) % 360 - 180
    return p


def fur_for_light(key, S):
    """His white fur in this photo that the light is fitted on (see the module docstring)."""
    m = S["m"]
    el = np.load(CACHE / ("l0_anchor_elements.npz" if key == "anchor" else f"l0_elements_{key}.npz"))["el"]
    use = (el == light.FUR) & (m["inner"] > FIT_INSIDE_PX) & S["good"] & ~m["sticking_out"] & \
        (S["cos"] > np.cos(np.radians(EDGE_ON_DEG)))
    H, W = use.shape
    if key == "anchor":
        reg = np.load(CACHE / "l0_anchor_elements.npz")["reg"]
        use &= ~np.isin(reg, (6, 8))                                  # his peets
    else:                                                             # his peets: left out of the fit only
        for b in light.PHOTO_FEATURES.get(key, {}).get("peets", []):
            use &= ~light.box_mask(H, W, b)
    return use, el


def checkerboard(X):
    i = np.floor(X / PATCH_CM).astype(int)
    return (i.sum(-1) % 2) == 0


def photo_light(key, white):
    S = surface(key)
    use, el = fur_for_light(key, S)
    rgb = S["m"]["rgb"]
    I = light.to_linear(rgb[use])
    N = S["N"][use]
    X = S["X"][use]
    rng = np.random.default_rng(0)
    half = checkerboard(X)
    a = np.flatnonzero(half)
    b = np.flatnonzero(~half)
    pick = rng.choice(a, min(FIT_SAMPLE, a.size), replace=False)
    p_half = fit_light(N[pick], I[pick], white)

    def med_err(p, idx):
        return float(np.median(np.abs(white * shading(p, N[idx]) - I[idx]).mean(-1)))
    overfit = dict(fitted_half_median=round(med_err(p_half, a), 5), tested_half_median=round(med_err(p_half, b), 5))
    overfit["ratio"] = round(overfit["tested_half_median"] / max(overfit["fitted_half_median"], 1e-9), 3)
    overfit["copying_noise"] = overfit["ratio"] > OVERFIT_RATIO
    pick = rng.choice(use.sum(), min(FIT_SAMPLE, int(use.sum())), replace=False)
    p = fit_light(N[pick], I[pick], white)
    d = direction(p[0], p[1])
    in_plane = float(np.degrees(np.arctan2(-d[0], d[1])))             # off straight up toward his right, in his front
    return dict(S=S, use=use, el=el, params=p, report=dict(
        pixels_fitted_on=int(use.sum()), cm_per_px=round(S["cm_per_px"], 4),
        light={n: round(float(v), 4) for n, v in zip(NAMES, p)},
        main_light_direction_room=[round(float(v), 3) for v in d],
        main_light_seen_from_the_front_deg_from_up_toward_his_right=round(in_plane, 1),
        median_error_linear=round(med_err(p, np.arange(use.sum())), 5), overfitting_test=overfit))


# ---------------------------------------------------------------------------------------------- the light test
def lab_of_linear(v):
    return light.lab(np.clip(light.to_srgb(v), 0, 255).astype(np.float64))


def light_test(R, white, shade=None):
    """His white fur in one colour, lit by the anchor's light, from the anchor's camera, against the photo.
    shade(params, N): the light model (default: the 12-number one)."""
    shade = shade or shading
    S, el, p = R["S"], R["el"], R["params"]
    m = S["m"]
    rgb = m["rgb"]
    him = m["mask"]
    fur = (el == light.FUR) & S["good"]
    pred = rgb.astype(float).copy()
    lin = white * shade(p, S["N"][fur])
    pred[fur] = light.to_srgb(lin)
    Lp, Lq = light.lab(rgb.astype(float)), light.lab(pred)
    dE = np.linalg.norm(Lp - Lq, axis=-1)
    dL = Lq[..., 0] - Lp[..., 0]                                       # + : the model is brighter than the photo
    Y = Lp[..., 0]
    Yq = Lq[..., 0]

    def explained(a, b, mask):
        return float(1 - ((a - b)[mask] ** 2).sum() / ((a[mask] - a[mask].mean()) ** 2).sum())
    sig = BROAD_CM / S["cm_per_px"]
    w = ndi.gaussian_filter(fur.astype(float), sig)
    Yb = ndi.gaussian_filter(np.where(fur, Y, 0), sig) / np.maximum(w, 1e-9)
    Yqb = ndi.gaussian_filter(np.where(fur, Yq, 0), sig) / np.maximum(w, 1e-9)
    core = fur & (w > 0.6)
    rep = dict(fur_pixels=int(fur.sum()),
               light_and_shade_explained_pixel_by_pixel=round(explained(Y, Yq, fur), 3),
               light_and_shade_explained_over_half_a_cm=round(explained(Yb, Yqb, core), 3),
               colour_difference_dE=dict(median=round(float(np.median(dE[fur])), 2),
                                         p95=round(float(np.percentile(dE[fur], 95)), 2),
                                         worst=round(float(dE[fur].max()), 2)),
               lightness_left_over_over_half_a_cm=dict(
                   median_abs=round(float(np.median(np.abs(Yqb - Yb)[core])), 2),
                   p95_abs=round(float(np.percentile(np.abs(Yqb - Yb)[core], 95)), 2)))
    return pred.astype(np.uint8), dL, fur, rep, (Yqb - Yb), core


def left_over_picture(rgb, him, leftover, core, scale=6.0):
    """The left-over lightness over half a cm, tinted on the photo: red where the model is brighter, blue darker
    (full colour at `scale` L*)."""
    out = np.where(him[..., None], rgb, 255).astype(float)
    a = np.clip(np.abs(leftover) / scale, 0, 1)[..., None] * 0.7
    col = np.where((leftover > 0)[..., None], np.array([230, 0, 0]), np.array([0, 60, 255]))
    out = np.where(core[..., None], out * (1 - a) + col * a, out)
    return out.astype(np.uint8)


def sheet(R, pred, leftover, core, rep, path):
    m = R["S"]["m"]
    rgb, him = m["rgb"], m["mask"]
    show = np.where(him[..., None], rgb, 255).astype(np.uint8)
    pr = np.where(him[..., None], pred, 255).astype(np.uint8)
    lo = left_over_picture(rgb, him, leftover, core)
    ys, xs = np.nonzero(him)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    panels = [Image.fromarray(a[y0:y1, x0:x1]) for a in (show, pr, lo)]
    W = sum(p.width for p in panels) + 40
    head = 70
    im = Image.new("RGB", (W, panels[0].height + head), "white")
    d = ImageDraw.Draw(im)
    import review_sheet as rs
    f = rs.font(20)
    labels = ["the photo", "his white in one colour, under the fitted light",
              "left over (over half a cm): red brighter, blue darker than the photo"]
    x = 0
    for p, t in zip(panels, labels):
        im.paste(p, (x, head))
        d.text((x + 4, 10), t, fill=(0, 0, 0), font=f)
        x += p.width + 20
    im.save(path)
    return im


CROPS = {"his face and eyes": (330, 300, 790, 720), "his right side (left of the photo)": (150, 560, 470, 1060),
         "his left side (right of the photo)": (650, 560, 980, 1060), "the top of his head and his ears": (330, 170, 760, 420),
         "his peets and underneath": (230, 1080, 870, 1433)}


def crops_picture(R, pred, leftover, core, path, crops=CROPS):
    """Rule 6: each region at full resolution, photo | his white under the fitted light | what is left over."""
    import review_sheet as rs
    m = R["S"]["m"]
    rgb, him = m["rgb"], m["mask"]
    show = np.where(him[..., None], rgb, 255).astype(np.uint8)
    pr = np.where(him[..., None], pred, 255).astype(np.uint8)
    lo = left_over_picture(rgb, him, leftover, core)
    rows = []
    for name, (x0, y0, x1, y1) in crops.items():
        ps = [Image.fromarray(a[y0:y1, x0:x1]) for a in (show, pr, lo)]
        row = Image.new("RGB", (sum(p.width for p in ps) + 40, ps[0].height + 34), "white")
        ImageDraw.Draw(row).text((4, 6), f"{name}: x {x0}-{x1}, y {y0}-{y1}, full resolution", fill=(0, 0, 0),
                                 font=rs.font(20))
        x = 0
        for p_ in ps:
            row.paste(p_, (x, 34)); x += p_.width + 20
        rows.append(row)
    W = max(r.width for r in rows)
    im = Image.new("RGB", (W, sum(r.height + 16 for r in rows)), "white")
    y = 0
    for r in rows:
        im.paste(r, (0, y)); y += r.height + 16
    im.save(path)
    return im


def overall_light(params, N):
    """Where the light comes from overall, main light and fills together: the brightness on his fur fitted as
    a + b . n over the surface directions the photo sees; b's direction (first order, like the earlier
    measurement on the anchor's shading)."""
    lum = shading(params, N) @ np.array([0.2126, 0.7152, 0.0722])
    A = np.c_[np.ones(len(N)), N]
    b = np.linalg.lstsq(A, lum, rcond=None)[0][1:]
    d = b / np.linalg.norm(b)
    return dict(direction_room=[round(float(v), 3) for v in d],
                seen_from_the_front_deg_from_up_toward_his_right=round(float(np.degrees(np.arctan2(-d[0], d[1]))), 1),
                toward_his_forward_deg=round(float(np.degrees(np.arcsin(np.clip(d[2], -1, 1)))), 1))


# ---------------------------------------------------------------------------------------------- any distant light?
# Where the anchor's light test leaves its broadest patches (picked by looking at the left-over map, 2026-12-13).
LEFTOVER_ZONES = {"top of his head and forehead": (420, 290, 700, 420), "cheek, picture left": (340, 470, 480, 600),
                  "cheek, picture right": (700, 480, 760, 560), "his left side by the neck seam": (650, 780, 760, 880),
                  "lower chest between his peets": (450, 1090, 800, 1200),
                  "his right peet (picture left)": (250, 1090, 400, 1200)}


def sh2_basis(N):
    """Second-order spherical harmonics of the surface direction: 9 shapes that capture almost all of what ANY
    distant light can do to a matte surface (Ramamoorthi and Hanrahan 2001)."""
    x, y, z = N[:, 0], N[:, 1], N[:, 2]
    return np.c_[np.ones_like(x), y, z, x, x * y, y * z, 3 * z * z - 1, x * z, x * x - y * y]


def fit_any_distant_light(N, I, white, rounds=15):
    """27 numbers (9 per channel), robust like the 12-number fit: the most general distant light, as a diagnostic."""
    B = sh2_basis(N)
    coef = np.zeros((9, 3))
    for c in range(3):
        w = np.ones(len(N))
        for _ in range(rounds):
            coef[:, c] = np.linalg.lstsq(B * white[c] * np.sqrt(w)[:, None], I[:, c] * np.sqrt(w), rcond=None)[0]
            w = 1 / np.sqrt(1 + (np.abs(B @ coef[:, c] * white[c] - I[:, c]) / ROBUST_SCALE) ** 2)
    return coef


def any_distant_light(key, white):
    """Would any distant light explain the light test's patches? The 12-number light and the most general distant
    light, side by side: the light test's numbers and the mean left-over lightness in each zone (+: model brighter)."""
    S = surface(key)
    use, el = fur_for_light(key, S)
    I = light.to_linear(S["m"]["rgb"][use])
    N = S["N"][use]
    pick = np.random.default_rng(0).choice(use.sum(), min(2 * FIT_SAMPLE, int(use.sum())), replace=False)
    twelve = np.asarray(list(json.loads((OUT / "l2.json").read_text())["photos"][key]["light"].values()), float)
    general = fit_any_distant_light(N[pick], I[pick], white)
    out = {}
    for name, fn, p in (("the 12-number light", shading, twelve),
                        ("any distant light (27 numbers)", lambda q, n: sh2_basis(n) @ q, general)):
        pred, dL, fur, rep, leftover, core = light_test(dict(S=S, el=el, params=p), white, shade=fn)
        rep["zones_mean_left_over_L"] = {z: round(float(np.mean(leftover[y0:y1, x0:x1][core[y0:y1, x0:x1]])), 1)
                                         for z, (x0, y0, x1, y1) in LEFTOVER_ZONES.items()}
        out[name] = rep
    return out


# ---------------------------------------------------------------------------------------------- a first look at L3
# The parts of him whose light comes out: his fur (his white, his ears' and nose's own-colour fur, his form, the
# flagged bits). Everything not touched, his whiskers and the edge stay exactly the photo.
LIGHT_OUT = (light.FUR, light.NOSE_FUR, light.EAR_FUR, light.FORM, light.FLAG_DARK, light.FLAG_BRIGHT,
             light.FLAG_COLOUR)


# Only the light comes out of him (owner, 2026-12-15: "accounting for the light would be a purely subtractive thing-
# figure out how the light affects the color, where it affects it, and subtract it, leaving the true color. We don't
# change his color or smooth out actual differences"). The light is the photo's fitted light on his shape (the 12
# numbers: the lamp, the room's fill from above, the navy blanket's from below), carried gently; nothing is read off
# his colour after the fit. Tried, NOT used and removed (lesson 58; in git history before 2026-12-15): his
# white's colour evened over 1 cm, all of him
# (colour_evened, 2026-12-14: it took his peets' cream, his fur's own colours and the pink of his nose); a cap at his
# forehead's brightness (brighter_than_his_white, 2026-12-14: his peets really are lighter); the blanket's blue read
# off his fur (blanket_read, 2026-12-14: it took the violet of his nose's fur). Also NOT used: the broad correction
# (below) took every broad difference out as light, 2026-12-13, and flattened his layers (lesson 55). It is kept for
# L3's rule, where only a leftover one photo alone shows goes into its light.
# The light follows his shape at the size the model rebuilds it (owner, 2026-12-15, of the fourth pass: "It looks
# good, just, not enough. Do whatever you did but more"): the light on each spot is the 12-number light for the way
# his surface, smoothed over SHAPE_CM, faces there. It was the light for his surface over 0.5 cm, blurred across the
# picture over 3 cm (brightness) and 1 cm (colour). The blur mixed the light of parts that face different ways
# (his lit chin and the shaded chest under it), so some of the photo's light stayed in him; the 1 cm colour took
# his own fine colour out with it. Shade finer than SHAPE_CM is his fur's own layers and tufts shading each other
# (his, owner 2026-12-08), and it stays.
SHAPE_CM = 2.0                      # his surface smoothed over this (sigma) for the light's directions: the size the
                                    # model rebuilds his shape at
BRIGHT_CM = 2.0                     # the light's brightness then carried over this (sigma): no edge the photo lacks
                                    # (was 3 cm on a light blurred across the picture; 2 -> 3 cm, owner 2026-12-14:
                                    # "make it more detailed")
COLOUR_CM = 2.0                     # the light's colour carried over this (sigma) (was 1 cm: finer than his shape)
BRIGHTNESS = "his forehead's"       # his true colour's overall brightness, one number for all of him. The owner's
                                    # choice (2026-12-15, of the fifth pass): "Take his forehead's brightness as the
                                    # fullbright bnuy one, going forward ... since that's the one where he is actually
                                    # fullbright": the light is 1 on his forehead, so his white is the photo's
                                    # forehead. The other: "the photo's" (the light averages 1 over his white fur).
                                    # Either way it changes no difference between any two parts of him.
LUMA = np.array([0.2126, 0.7152, 0.0722])                             # linear light's brightness from its RGB
PEETS_MATCH = "matched to the underside"   # his peets on the anchor's Fullbright matched to the photo from underneath
                                           # (10): tools/peets_shift.py. NOT used: rolled back (owner, 2026-12-22: "The
                                           # creaminess is gone ... I prefer how it was before"); true_colour's peets
PEETS = None                               # his peets as used: only the light taken out, his own cream kept
HEAD_REGION = 1                     # the anchor's approved head (light.REGION_NAMES): where his white as he looks
                                    # is measured


def fill_smooth(field, have, where, sigma_px):
    """A smooth field (H, W, C), known where `have`, carried over `where` from its neighbours (normalized Gaussian),
    widening until every pixel of `where` has a value. Values where `have` are kept as they are."""
    if not have.any():
        raise ValueError("fill_smooth: nothing known to carry over")
    out = field.copy()
    known = have.copy()
    s = float(sigma_px)
    while (where & ~known).any():
        w = ndi.gaussian_filter(known.astype(float), s)
        new = where & ~known & (w > 1e-3)
        for c in range(out.shape[-1]):
            f = ndi.gaussian_filter(np.where(known, out[..., c], 0.0), s)
            out[..., c][new] = f[new] / w[new]
        known |= new
        s *= 2
    return out


def broad_correction(I, predicted, measure, where, sigma_px):
    """How far off the light model is, broadly: the photo over the prediction on his white fur (`measure`), in log
    (a dark hair and a bright one pull equally), smoothed with sigma_px, carried over `where`. Per channel."""
    logr = np.zeros(I.shape)
    logr[measure] = np.log(np.maximum(I[measure], 1e-4) / np.maximum(predicted[measure], 1e-6))
    w = ndi.gaussian_filter(measure.astype(float), sigma_px)
    sm = np.stack([ndi.gaussian_filter(logr[..., c], sigma_px) for c in range(3)], -1) / np.maximum(w, 1e-9)[..., None]
    have = w > 0.05
    return np.exp(fill_smooth(np.where(have[..., None], sm, 0.0), have, where, sigma_px))


def forehead(el, fur):
    """His forehead's white fur on the anchor (BLANKET_ZONES): where he is plainly lit, facing the camera. The light's
    colour there is white, so his white's hue is the photo's forehead (owner 2026-12-14; lesson 57)."""
    return zone_masks(fur, el)["forehead"]


def light_scale(Lc, fh, fur, brightness=BRIGHTNESS):
    """What the light (Lc, linear, per channel) is divided by, so that its colour on his forehead (`fh`) is white
    and its brightness is 1 where `brightness` says: "the photo's" (its geometric mean over his white fur `fur`: his
    overall brightness stays the photo's, and where the light brightened him comes off as well as where it darkened
    him) or "his forehead's" (1 on his forehead: every other part of him comes out brighter). One number per colour
    channel for all of him: it changes no difference between any two parts of him."""
    ref = np.exp(np.log(np.maximum(Lc[fh], 1e-6)).mean(0))            # the light on his forehead, colour and all
    if brightness == "the photo's":
        ref = ref * np.exp(np.log(np.maximum((Lc[fur] / ref) @ LUMA, 1e-6)).mean())
    elif brightness != "his forehead's":
        raise ValueError(f"brightness: \"the photo's\" or \"his forehead's\", not {brightness!r}")
    return ref


@functools.lru_cache(None)
def his_white_hue():
    """His white's hue (a*, b*), from every measuring photo (owner 2026-12-13: "how he really looks, minus the
    shadow"): halfway between the median over the photos of all his white fur (shade and the blanket's blue included:
    too blue) and of each photo's best-lit 10% (the lamps' warmth included: too warm)."""
    import pixel_models as px
    rows = []
    for key in px.PHOTOS:
        m = px.load(key)
        el = np.load(CACHE / ("l0_anchor_elements.npz" if key == "anchor" else f"l0_elements_{key}.npz"))["el"]
        fur = m["mask"] & (el == light.FUR) & (m["inner"] > light.EDGE_PX)
        lab = light.lab(m["rgb"][fur][None].astype(float))[0]
        top = lab[:, 0] >= np.percentile(lab[:, 0], 90)
        rows.append([*np.median(lab[:, 1:], 0), *np.median(lab[top, 1:], 0)])
    a_all, b_all, a_lit, b_lit = np.median(np.array(rows), 0)
    return dict(photos=len(rows), all_fur=[round(float(a_all), 2), round(float(b_all), 2)],
                best_lit=[round(float(a_lit), 2), round(float(b_lit), 2)],
                hue=[round(float((a_all + a_lit) / 2), 2), round(float((b_all + b_lit) / 2), 2)])


def his_white():
    """His white for the true colour (linear): the lightness of his head's white as it looks in the anchor
    (his_white_as_he_looks, owner 2026-12-13) with his white's hue from every photo (his_white_hue)."""
    from skimage import color
    L = float(light.lab(light.to_srgb(his_white_as_he_looks())[None, None])[0, 0, 0])
    a, b = his_white_hue()["hue"]
    return light.to_linear(np.clip(color.lab2rgb(np.array([[[L, a, b]]]))[0, 0] * 255, 0, 255))


def his_white_as_he_looks():
    """His white for the true colour (owner, 2026-12-13: "how he really looks, minus the shadow"; the darker options
    "do look better than the original bright one"): his head's white fur as it looks in the anchor (the approved
    head, more than 4 px inside his outline), averaged in linear light between the 10% and 90% by lightness."""
    import pixel_models as px
    a = px.load("anchor")
    z = np.load(CACHE / "l0_anchor_elements.npz")
    sel = a["mask"] & (z["el"] == light.FUR) & (z["reg"] == HEAD_REGION) & (a["inner"] > light.EDGE_PX)
    rgb = a["rgb"][sel].astype(float)
    Lp = light.lab(rgb[None])[0][:, 0]
    lo, hi = np.percentile(Lp, [10, 90])
    return light.to_linear(rgb[(Lp >= lo) & (Lp <= hi)]).mean(0)


def variety(srgb, fur, cm_per_px, smooth_cm=0.5):
    """His colour's variety (LIGHT_PLAN L5 check 8: "A flattened, one-colour coat is a failure"): over his white fur,
    the spread of L*, a*, b* smoothed over smooth_cm (his layers), and of what that smoothing leaves (single hairs)."""
    lab = light.lab(np.clip(srgb, 0, 255))
    sig = smooth_cm / cm_per_px
    w = ndi.gaussian_filter(fur.astype(float), sig)
    core = fur & (w > 0.6)
    out = {}
    for i, n in enumerate(("L*", "a*", "b*")):
        sm = ndi.gaussian_filter(np.where(fur, lab[..., i], 0), sig) / np.maximum(w, 1e-9)
        out[f"{n} layers"] = round(float(sm[core].std()), 2)
        out[f"{n} single hairs"] = round(float((lab[..., i] - sm)[core].std()), 2)
    return out


BANDS_CM = (0.1, 0.3, 1.0, 3.0)
BAND_NAMES = ("finer than 1 mm", "1-3 mm", "3-10 mm", "1-3 cm", "broader than 3 cm")


def by_size(srgb, fur, inner, cm_per_px, inside_cm=1.0):
    """His colour's variety size by size (LIGHT_PLAN L5 check 8): over his white fur more than inside_cm inside his
    outline (`inner`: px from it), the spread of L*, a*, b* in each size band (BAND_NAMES). A coat flattened at some
    size shows in that band; the blanket's blue is broad, his single hairs and layers are not."""
    lab = light.lab(np.clip(srgb, 0, 255))
    px = 1.0 / cm_per_px
    core = fur & (ndi.gaussian_filter(fur.astype(float), 0.5 * px) > 0.85) & (inner > inside_cm * px)
    out = {}
    for i, n in enumerate(("L*", "a*", "b*")):
        prev, vals = lab[..., i], []
        for s in BANDS_CM:
            w = ndi.gaussian_filter(fur.astype(float), s * px)
            sm = ndi.gaussian_filter(np.where(fur, prev, 0), s * px) / np.maximum(w, 1e-9)
            vals.append(round(float((prev - sm)[core].std()), 2))
            prev = sm
        vals.append(round(float(prev[core].std()), 2))
        out[n] = dict(zip(BAND_NAMES, vals))
    return out


def shape_normals(S, shape_cm):
    """His surface's directions with the surface smoothed over shape_cm (sigma), facing the camera; kept in S."""
    key = f"N_shape_{shape_cm}"
    if key not in S:
        X, ok = S["X"], S["m"]["measured"] & np.isfinite(S["X"]).all(-1)
        s = shape_cm / S["cm_per_px"]
        w = ndi.gaussian_filter(ok.astype(float), s)
        Xs = np.stack([ndi.gaussian_filter(np.where(ok, X[..., i], 0.0), s) for i in range(3)], -1) / \
            np.maximum(w, 1e-9)[..., None]
        N = np.cross(np.gradient(Xs, axis=1), np.gradient(Xs, axis=0))
        N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)
        to_cam = S["cam"] - X
        N[(N * to_cam).sum(-1) < 0] *= -1
        S[key] = N
    return S[key]


MOST_DIRECT = dict(top=0.05, seen_cos=0.5)   # where a photo's light on him is brightest ("fullbright", as his
                                            # forehead is on the anchor): the 5% of his white fur under the most
                                            # light, seen from its camera at most 60 deg off head-on. Its light is
                                            # white and 1 there, so taking it out brightens him everywhere else, as on
                                            # the anchor. (First try, 2026-12-15: the place with the most DIRECT light,
                                            # its main light's share; in 08 that place has little fill, so less light
                                            # in all, and his true colour came out darker than the photo. How direct
                                            # the light is decides only which photo colours each spot:
                                            # tools/most_direct_light.py.)


def direct_share(params, N):
    """How direct the light is on a surface facing N: the main light's share of all the light there (luminance)."""
    params = np.asarray(params, float)
    tilt, turn, wrap = params[:3]
    lam = N @ direction(tilt, turn)
    main = np.maximum(0.0, (lam + wrap) / (1.0 + wrap))[..., None] * params[3:6]
    up = ((1 + N[..., 1]) / 2)[..., None]
    total = main + up * params[6:9] + (1 - up) * params[9:12]
    return (main @ LUMA) / np.maximum(total @ LUMA, 1e-9)


def brightest_lit(S, Lc, measure, top=MOST_DIRECT["top"], seen_cos=MOST_DIRECT["seen_cos"]):
    """Where a photo's light (Lc, the gentle light taken out) on his white fur is brightest (MOST_DIRECT)."""
    lum = Lc @ LUMA
    ok = measure & S["good"] & (S["cos"] >= seen_cos) & np.isfinite(lum)
    return ok & (lum >= np.percentile(lum[ok], 100 * (1 - top)))


def gentle_light(params, S, el, bright_cm=BRIGHT_CM, colour_cm=COLOUR_CM, smooth_light=True, shape_cm=SHAPE_CM):
    """The light a 12-number light (`params`) gives on him in one photo (S: its surface; el: its elements), as
    true_colour takes it out: shaded by the way his fur's own surface faces, that surface smoothed over shape_cm
    (shape_normals; None: the surface as L1 measured it, over 0.5 cm), carried smoothly over everything else, then ONE
    gentle light over all of him, its brightness smoothed over bright_cm, its colour over colour_cm. Any light can be
    given, so his true colour can be lit again by a light that is not the photo's (relight)."""
    rgb, him = S["m"]["rgb"], S["m"]["mask"]
    N = S["N"] if shape_cm is None else shape_normals(S, shape_cm)
    # The light is read off his fur's own surface directions only. Everything else takes the light of the fur around
    # it: what was kept as the photo; his form (its darkness is his, owner 2026-12-08), never the dip the surface
    # makes there; and his ears' fur (a Sensitive Bnuy Area, the careful choice: a thin ear's surface is the least
    # sure, so his ears take the light of his head around them. On the anchor his ears keep the photo's relation to
    # the fur right beside them: lightness 3.7 below it vs 2.9 in the photo, hue within 0.7).
    have = him & S["good"] & np.isin(el, LIGHT_OUT) & ~np.isin(el, (light.FORM, light.EAR_FUR))
    L = np.ones(rgb.shape, float)
    L[have] = shading(np.asarray(params, float), N[have])
    px = 1.0 / S["cm_per_px"]
    L = fill_smooth(L, have, him, SMOOTH_CM * px)                     # the light everywhere on him, smoothly

    def smooth_on_him(v, s):
        w = ndi.gaussian_filter(him.astype(float), s)
        return np.stack([ndi.gaussian_filter(np.where(him, v[..., c], 0.0), s) for c in range(v.shape[-1])], -1) / \
            np.maximum(w, 1e-9)[..., None]
    if smooth_light:                                                  # ONE gentle light: its brightness over
        lum = (L @ LUMA)[..., None]                                   # bright_cm, its colour over colour_cm
        L = smooth_on_him(lum, bright_cm * px) * smooth_on_him(L / np.maximum(lum, 1e-6), colour_cm * px)
        L[~him] = 1.0
    return L


def true_colour(key, reference="his forehead", brightness=BRIGHTNESS, everything=True, bright_cm=BRIGHT_CM,
                colour_cm=COLOUR_CM, smooth_light=True, correct=False, shape_cm=SHAPE_CM, peets=PEETS):
    """His true colour from one photo, pixel by pixel: the photo divided by that photo's light (linear light, per
    channel), every hair kept; and the photo again from it (true colour x the same light).
    Only the light comes out (owner, 2026-12-15: "purely subtractive"): the fitted 12-number light, read off the way
    his fur's surface faces (smoothed over shape_cm, the size the model rebuilds his shape), carried smoothly over fur
    with no surface direction (holes, the very edge of the measured
    surface), over his form (the neck seam and fold: its darkness is his, so its light comes from the fur around it)
    and over everything that is not fur. Then ONE gentle light over all of him, so no edge can appear that the photo
    lacks: its brightness smoothed over bright_cm (finer shade is his fur's own layers, owner 2026-12-08, and the model
    only rebuilds his shape at about that size), its colour over colour_cm. Nothing is read off his colour: every
    colour and every lighter or darker place of his own stays his (his peets' cream, his greys, his lavender places).
    This light is exactly what relight() carries for the photo's own 12 numbers.
    reference: the white the light's colour is balanced to: "his forehead" (the default, the anchor only: where he is
    plainly lit, the light's colour is white, so his forehead's hue is the photo's; its brightness: `brightness`,
    light_scale), "his white" (his_white: the anchor head's lightness, his hue from every photo), "as he looks"
    (his_white_as_he_looks, the first look of 2026-12-13), None for his most directly lit white (l0.json), or a
    colour. The light takes the opposite scale, so relit he is the same.
    everything: the same smooth light comes out of every pixel of him, the parts kept as the photo included (what is
    not touched, whiskers and wisps, the 4 px edge), so their look against the fur around them stays the photo's
    (owner, 2026-12-13: "Yes, all of them"). False: only his fur.
    correct: also take every broad leftover out as light (not used: it flattens his layers, lesson 55).
    peets: on the anchor with his forehead as the reference, his peets after the light is out. None (PEETS, used):
    only the light taken out, his peets' own cream kept (owner, 2026-12-22, rolled back to before the match: "The
    creaminess is gone. You can clearly see the cream peets in both his front and belly up images ... I prefer how it
    was before"). PEETS_MATCH (not used): each peet as far from his forehead as the photo from underneath has his
    peets from its white (peets_shift.matched_to_the_underside, in proportion); the light there is then the photo over
    them (shadow_under_him), so relit he is still the photo."""
    p = np.asarray(list(json.loads((OUT / "l2.json").read_text())["photos"][key]["light"].values()), float)
    white = np.asarray(json.loads((OUT / "l0.json").read_text())["his_white"]["his_white"]["linear"], float)
    S = surface(key)
    m = S["m"]
    rgb, him = m["rgb"], m["mask"]
    el = np.load(CACHE / ("l0_anchor_elements.npz" if key == "anchor" else f"l0_elements_{key}.npz"))["el"]
    out = him & (np.isin(el, LIGHT_OUT) | everything)
    L = gentle_light(p, S, el, bright_cm, colour_cm, smooth_light, shape_cm)   # the photo's light, one gentle light
    px = 1.0 / S["cm_per_px"]
    I = light.to_linear(rgb)
    measure = him & (el == light.FUR) & (m["inner"] > light.EDGE_PX)  # his white fur
    C = np.ones(rgb.shape)
    if correct:
        C = broad_correction(I, white * L, measure, him, bright_cm * px)
    Lc = L * C
    fh = None
    ref_name = reference if isinstance(reference, str) else "his most directly lit white (l0)" if reference is None \
        else "a colour"
    if isinstance(reference, str):
        if reference == "his forehead":
            if key != "anchor":
                raise ValueError("his forehead is measured on the anchor only")
            fh = forehead(el, measure)
            reference = white * light_scale(Lc, fh, measure, brightness)
            ref_name = f"his forehead's colour, {brightness} brightness"
        elif reference == "its brightest light":
            fh = brightest_lit(S, Lc, measure)
            reference = white * light_scale(Lc, fh, measure, "his forehead's")
            ref_name = "where this photo's light on him is brightest (as his forehead on the anchor)"
        elif reference == "his white":
            reference = his_white()
        else:
            reference = his_white_as_he_looks()
    if reference is not None:
        Lc = Lc * (white / np.asarray(reference, float))
    A = I.copy()
    A[out] = I[out] / np.maximum(Lc[out], 1e-6)                       # his true colour (linear)
    peets_changed = np.zeros(him.shape, bool)
    shadow = np.ones(rgb.shape)
    if peets is not None and key == "anchor" and ref_name.startswith("his forehead's colour"):
        if peets != PEETS_MATCH:
            raise ValueError(f"peets: {PEETS_MATCH!r} or None, not {peets!r}")
        import peets_shift
        A, peets_changed, _ = peets_shift.matched_to_the_underside(A, S, el)
        Lc = Lc.copy()
        before = Lc[peets_changed]
        Lc[peets_changed] = I[peets_changed] / A[peets_changed]       # the photo over his peets: relit, the photo
        shadow[peets_changed] = Lc[peets_changed] / before            # the shadow under him as it really was
    back = rgb.copy()
    back[out] = np.round(light.to_srgb(A[out] * Lc[out])).astype(np.uint8)
    same = (back == rgb).all(-1) & him
    fur = out & (el == light.FUR)
    Ls = light.lab(light.to_srgb(A))[..., 0]
    ref = white if reference is None else np.asarray(reference, float)
    ref_photo = ref
    if fh is not None:                                                # his white: his forehead, true colour and photo
        ref = np.exp(np.log(np.maximum(A[fh], 1e-4)).mean(0))
        ref_photo = np.exp(np.log(np.maximum(I[fh], 1e-4)).mean(0))
    ref_L = float(light.lab(light.to_srgb(ref)[None, None])[0, 0, 0])
    lum = Lc[out] @ LUMA
    reg = np.load(CACHE / "l0_anchor_elements.npz")["reg"] if peets_changed.any() else None
    return dict(S=S, el=el, out=out, light=Lc, base_light=white * L, correction=C, true=A, back=back, white=ref,
                white_photo=ref_photo, to_light=white / (white if reference is None else np.asarray(reference)),
                params=p, shadow_under_him=shadow, report=dict(
        pixels_light_taken_out=int(out.sum()), pixels_of_him=int(him.sum()),
        relit_identical_to_the_photo=int(same.sum()),
        only_the_fitted_light_taken_out=not correct,
        his_white_from=ref_name,
        his_peets=(PEETS_MATCH if peets_changed.any() else "only the light taken out"),
        pixels_changed_by_the_peets_match=int(peets_changed.sum()),
        the_photos_shadow_under_him=None if reg is None else dict(
            about="the photo's light where his peets were matched, as it really was (the photo over his matched "
                  "colour), against the 12 numbers' guess: x 1 is the guess",
            pixels=int(peets_changed.sum()),
            **{nm: round(float(np.median((shadow @ LUMA)[peets_changed & (reg == r)])), 3)
               for nm, r in (("his right peet", 6), ("his left peet", 8))}),
        his_white_srgb=[int(round(v)) for v in light.to_srgb(ref)],
        his_white_lab=[round(float(v), 1) for v in light.lab(light.to_srgb(ref)[None, None])[0, 0]],
        true_colour_fur_srgb_median=[int(round(v)) for v in np.median(light.to_srgb(A[fur]), 0)],
        pixels_made_lighter_by_the_light_coming_out=int((lum < 0.98).sum()),
        pixels_made_darker_by_the_light_coming_out=int((lum > 1.02).sum()),
        fur_far_brighter_than_his_white=int((fur & (Ls > ref_L + 7)).sum()),
        fur_past_full_white=int((fur & (A > 1).any(-1)).sum()),
        light_shape_cm=shape_cm, light_brightness_cm=bright_cm, light_colour_cm=colour_cm))


def fullbright_pictures(T, path, crops_path, crops=None):
    """photo | the light alone (his white under it, grey) | his true colour | true colour x the light; and crops
    (default: the anchor's FULLBRIGHT_CROPS; "auto": four full-size boxes on this photo's own him, at his top, sides
    and bottom)."""
    m = T["S"]["m"]
    him, rgb = m["mask"], m["rgb"]
    lum = T["light"] @ np.array([0.2126, 0.7152, 0.0722])
    grey = np.repeat(light.to_srgb(np.where(T["out"], lum / max(np.percentile(lum[T["out"]], 99), 1e-6), 1.0) *
                                   0.75)[..., None], 3, -1)
    grey[~T["out"]] = rgb[~T["out"]] * 0.35 + 255 * 0.65              # what keeps its photo colour: pale
    true = light.to_srgb(T["true"])
    panels = [np.where(him[..., None], a, 255).astype(np.uint8) for a in (rgb, grey, true, T["back"])]
    labels = ["the photo", "its light alone", "his true colour (the Fullbright Bnuy)",
              "true colour x the same light"]
    ys, xs = np.nonzero(him)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    import review_sheet as rs
    f = rs.font(20)
    ims = [Image.fromarray(a[y0:y1, x0:x1]) for a in panels]
    im = Image.new("RGB", (sum(i.width for i in ims) + 60, ims[0].height + 50), "white")
    d = ImageDraw.Draw(im)
    x = 0
    for i, t in zip(ims, labels):
        im.paste(i, (x, 50)); d.text((x + 4, 12), t, fill=(0, 0, 0), font=f); x += i.width + 20
    im.save(path)
    if crops == "auto":
        h, w = y1 - y0, x1 - x0
        cy, cx, half = (y0 + y1) // 2, (x0 + x1) // 2, 170
        crops = {"his top": (cx - half, y0, cx + half, y0 + 2 * half),
                 "left of the picture": (x0, cy - half, x0 + 2 * half, cy + half),
                 "right of the picture": (x1 - 2 * half, cy - half, x1, cy + half),
                 "his bottom": (cx - half, y1 - 2 * half, cx + half, y1)}
    rows = []
    for name, (a0, b0, a1, b1) in (crops or FULLBRIGHT_CROPS).items():
        ps = [Image.fromarray(a[b0:b1, a0:a1]) for a in (panels[0], panels[2], panels[3])]
        row = Image.new("RGB", (sum(q.width for q in ps) + 40, ps[0].height + 34), "white")
        ImageDraw.Draw(row).text((4, 6), f"{name}: x {a0}-{a1}, y {b0}-{b1}, full resolution: the photo | his true "
                                 "colour | true colour x the same light", fill=(0, 0, 0), font=rs.font(18))
        xx = 0
        for q in ps:
            row.paste(q, (xx, 34)); xx += q.width + 20
        rows.append(row)
    W = max(r.width for r in rows)
    cm = Image.new("RGB", (W, sum(r.height + 16 for r in rows)), "white")
    yy = 0
    for r in rows:
        cm.paste(r, (0, yy)); yy += r.height + 16
    cm.save(crops_path)


FULLBRIGHT_CROPS = dict(CROPS)


# Where the navy blanket's blue shows on the anchor (pixel boxes, the anchor's camera): it grows down his face toward
# the blanket. His white fur only; his peets and ears by their elements and regions.
BLANKET_ZONES = {"forehead": [(440, 300, 680, 420)], "muzzle": [(500, 560, 620, 640)],
                 "cheeks": [(380, 520, 460, 640), (660, 520, 740, 640)], "top of chest": [(440, 780, 700, 880)],
                 "middle of chest": [(440, 900, 700, 1100)], "his right side": [(200, 640, 340, 900)],
                 "his left side": [(760, 640, 900, 900)]}


def zone_masks(fur, el):
    """BLANKET_ZONES on his white fur, his peets' white fur and his ears' fur (the anchor)."""
    reg = np.load(CACHE / "l0_anchor_elements.npz")["reg"]
    sel = {}
    for name, boxes in BLANKET_ZONES.items():
        z = np.zeros_like(fur)
        for x0, y0, x1, y1 in boxes:
            z[y0:y1, x0:x1] = True
        sel[name] = z & fur
    sel["his peets"] = fur & np.isin(reg, (6, 8))
    sel["his ears' fur"] = el == light.EAR_FUR
    return sel


def zones_lab(photo_srgb, true_srgb, fur, el):
    """Median L*, a*, b* per zone (zone_masks): the photo, then his true colour."""
    sel = zone_masks(fur, el)
    lp, lt = light.lab(np.clip(photo_srgb, 0, 255)), light.lab(np.clip(true_srgb, 0, 255))
    return {n: [[round(float(v), 1) for v in np.median(lp[z], 0)], [round(float(v), 1) for v in np.median(lt[z], 0)]]
            for n, z in sel.items()}


def nose_pink(photo_srgb, true_srgb, fur, el, white_photo, white_true, near_px=60):
    """L5 check 7: the pink fur around his nose stays pink. Its a* above his white's (the photo: against his white as
    it looks there; his true colour: against the white it is scaled to), and above the white fur around it."""
    nose = el == light.NOSE_FUR
    near = fur & ndi.binary_dilation(nose, iterations=near_px) & ~nose
    out = {}
    for name, srgb, w in (("photo", photo_srgb, white_photo), ("true colour", true_srgb, white_true)):
        a = light.lab(np.clip(srgb, 0, 255))[..., 1]
        wa = float(light.lab(light.to_srgb(w)[None, None])[0, 0, 1])
        out[name] = dict(above_his_white=round(float(np.median(a[nose])) - wa, 2),
                         above_the_white_fur_around_it=round(float(np.median(a[nose]) - np.median(a[near])), 2))
    return out


MARKS = {"his eyes": light.EYE, "his eye rings": light.RING, "his nose": light.NOSE, "his mouth": light.MOUTH,
         "the pink fur by his nose": light.NOSE_FUR, "his peets' marks": light.HOCK,
         "his eyes with their rings (one mark where not split)": light.EYE_AND_RING,   # the other photos' eyes
         "inside his ears": light.EAR_INSIDE, "his ears' marks": light.EAR_MARK}
PEETS = {"his right peet": 6, "his left peet": 8}                    # the anchor's regions (light.REGION_NAMES)


def marks_lab(photo_srgb, true_srgb, him, fur, el, near_px=25, peets=True):
    """His Sensitive Bnuy Areas (owner 2026-12-15: "his little pink nose and black eye markings are less vibrant,
    even his mouth looks less dark"), the photo then his true colour: each mark's median L*, chroma (how vivid) and
    b*, and its L* against the white fur right around it (within near_px). Then his peets' white fur: L* and b*
    (owner: "his peets are lighter", "Cream peet is actually cream")."""
    lp, lt = light.lab(np.clip(photo_srgb, 0, 255)), light.lab(np.clip(true_srgb, 0, 255))
    r1 = lambda v: round(float(v), 1)
    out = {}
    for name, e in MARKS.items():
        s = him & (el == e)
        if not s.any():                                               # not in this photo
            continue
        ring = fur & ndi.binary_dilation(s, iterations=near_px) & ~s
        row = {}
        for k, lab in (("photo", lp), ("true colour", lt)):
            v = np.median(lab[s], 0)
            row[k] = dict(L=r1(v[0]), chroma=r1(np.median(np.hypot(lab[s][:, 1], lab[s][:, 2]))), b=r1(v[2]),
                          L_against_the_fur_around_it=r1(v[0] - np.median(lab[ring][:, 0])))
        out[name] = row
    if not peets:                                                     # his parts are drawn on the anchor only
        return out
    reg = np.load(CACHE / "l0_anchor_elements.npz")["reg"]
    for name, r in PEETS.items():
        z = fur & (reg == r)
        out[name] = {k: dict(L=r1(np.median(lab[z][:, 0])), b=r1(np.median(lab[z][:, 2])))
                     for k, lab in (("photo", lp), ("true colour", lt))}
    z = fur & ~np.isin(reg, tuple(PEETS.values()))
    out["the rest of his white fur"] = {k: dict(L=r1(np.median(lab[z][:, 0])), b=r1(np.median(lab[z][:, 2])))
                                        for k, lab in (("photo", lp), ("true colour", lt))}
    return out


# ---------------------------------------------------------------------------------------------- L5b
# His true colour lit again by lights that are not the photo's, to see he looks like himself under any light, not
# only the photo's (owner, 2026-12-14: "make sure that he looks sensical and normal from all lighting conditions, so
# that we haven't just made something weird specifically for this"). Studio lights, 12 numbers each (NAMES): a main
# light from one side, a little fill from above and less from below.
def studio(tilt, turn, main=(1.0, 1.0, 1.0), above=(0.25, 0.25, 0.25), below=(0.05, 0.05, 0.05), wrap=0.3):
    return [tilt, turn, wrap, *main, *above, *below]


STUDIO = {"even, from all around": None,
          "from the front": studio(60, 0),
          "from straight above": studio(5, 0),
          "from his left": studio(80, 90),
          "from his right": studio(80, -90),
          "from behind him": studio(60, 180),
          "from below": studio(150, 0),
          "a warm lamp, high, front left": studio(45, 40, main=(1.0, 0.78, 0.5), above=(0.2, 0.22, 0.28)),
          "soft cool daylight": studio(30, -30, main=(0.82, 0.92, 1.05), above=(0.4, 0.42, 0.48), wrap=0.9)}
RELIGHT_PERCENTILE = 98             # exposed like a camera: his white fur's brightness at this percentile at the photo's


def relight(T, params, shadow=None):
    """His true colour (true_colour's T) lit by a light: 12 numbers (NAMES), or None for one even white light from
    all around. The light as the model will carry it (gentle_light: the same smoothing the photo's light was taken
    out with), in the photo's colour scale (T["to_light"]), then exposed like a camera (RELIGHT_PERCENTILE). Returns
    his colour lit (linear) and the light.
    shadow: for the photo's own light only, the shadow under him as it really was in that photo
    (T["shadow_under_him"], owner 2026-12-22: "This is simply a correction in how you viewed the lighting"): with
    it, the anchor's own light gives the anchor back exactly."""
    S, el = T["S"], T["el"]
    m = S["m"]
    him = m["mask"]
    L = np.ones(m["rgb"].shape) if params is None else gentle_light(params, S, el) * T["to_light"]
    if shadow is not None:
        L = L * shadow
    lit = T["true"] * L
    fur = him & (el == light.FUR) & (m["inner"] > light.EDGE_PX)
    k = np.percentile(light.to_linear(m["rgb"])[fur] @ LUMA, RELIGHT_PERCENTILE) / \
        np.percentile(lit[fur] @ LUMA, RELIGHT_PERCENTILE)
    return lit * k, L * k


def relight_checks(T, lit, L):
    """Does he look like himself under this light? On his white fur: how many pixels go past full white; per zone
    (zone_masks), his lightness lit and the light's alone (a sensible coat is bright where the light is); and how
    closely his lit brightness, over 1 cm, follows the light's (1: all of it is the light; his own greys lower it)."""
    m = T["S"]["m"]
    him, el = m["mask"], T["el"]
    fur = him & (el == light.FUR) & (m["inner"] > light.EDGE_PX)
    zl, zL = {}, {}
    lab = light.lab(np.clip(light.to_srgb(lit), 0, 255))
    lum = L @ LUMA                                                    # the light alone, on its own scale (its
    lum = lum / max(float(lum[fur].max()), 1e-9)                      # brightest on his fur is full white), so
    Llum = light.lab(np.clip(light.to_srgb(np.repeat(lum[..., None], 3, -1)), 0, 255))[..., 0]   # it never clips
    for n, z in zone_masks(fur, el).items():
        zl[n] = round(float(np.median(lab[..., 0][z])), 1)
        zL[n] = round(float(np.median(Llum[z])), 1)
    px = 1.0 / T["S"]["cm_per_px"]
    w = ndi.gaussian_filter(fur.astype(float), px)
    core = fur & (w > 0.6)
    sm = lambda v: ndi.gaussian_filter(np.where(fur, v, 0.0), px) / np.maximum(w, 1e-9)
    a, b = sm(np.log(np.maximum(lit @ LUMA, 1e-6)))[core], sm(np.log(np.maximum(L @ LUMA, 1e-6)))[core]
    follows = float(np.corrcoef(a, b)[0, 1]) if b.std() > 1e-6 else None
    za, zb = np.array(list(zl.values())), np.array(list(zL.values()))
    return dict(fur_past_full_white=int((fur & (lit > 1).any(-1)).sum()),
                zones_lightness_lit=zl, zones_lightness_of_the_light_alone=zL,
                zones_lit_follow_the_light=None if zb.std() < 1e-6 else round(float(np.corrcoef(za, zb)[0, 1]), 3),
                lit_follows_the_light_over_1cm=None if follows is None else round(follows, 3),
                brightest_zone=max(zl, key=zl.get), darkest_zone=min(zl, key=zl.get),
                brightest_zone_of_the_light=max(zL, key=zL.get), darkest_zone_of_the_light=min(zL, key=zL.get))


def photo_light_left_in(T):
    """How much of the photo's own light is still in his true colour, size by size: over his white fur, the
    correlation of his true colour's brightness with the photo's light (not smoothed: shaded by his surface
    directions) at 1-3 cm and broader than 3 cm; and the photo's own, for comparison. Broad: should be about 0 (the
    light is out). 1-3 cm: the light's own finer shade, kept as his layers and tufts by design (SHAPE_CM)."""
    S, el = T["S"], T["el"]
    m = S["m"]
    him = m["mask"]
    fur = him & (el == light.FUR) & (m["inner"] > light.EDGE_PX)
    Lraw = gentle_light(T["params"], S, el, smooth_light=False, shape_cm=None)   # its finest: L1's surface, 0.5 cm
    px = 1.0 / S["cm_per_px"]
    w1, w3 = (ndi.gaussian_filter(fur.astype(float), s * px) for s in (1.0, 3.0))
    core = fur & (w1 > 0.6) & (w3 > 0.6)

    def bands(v):
        lv = np.where(fur, np.log(np.maximum(v @ LUMA, 1e-6)), 0.0)
        g1 = ndi.gaussian_filter(lv, px) / np.maximum(w1, 1e-9)
        g3 = ndi.gaussian_filter(lv, 3 * px) / np.maximum(w3, 1e-9)
        return (g1 - g3)[core], g3[core]
    l13, l3 = bands(Lraw)
    out = {}
    for name, v in (("photo", light.to_linear(m["rgb"])), ("true colour", T["true"])):
        b13, b3 = bands(v)
        out[name] = {"1-3 cm": round(float(np.corrcoef(b13, l13)[0, 1]), 3),
                     "broader than 3 cm": round(float(np.corrcoef(b3, l3)[0, 1]), 3)}
    return out


def relight_sheet(cells, path, scale=0.5, per_row=5):
    """A grid of pictures of him (sRGB, white around him), each with its label, scaled by `scale`."""
    import review_sheet as rs
    f = rs.font(18)
    ims = [(t, Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))) for t, a in cells]
    ims = [(t, i.resize((max(1, int(i.width * scale)), max(1, int(i.height * scale))), Image.LANCZOS)) for t, i in ims]
    cw, ch = max(i.width for _, i in ims), max(i.height for _, i in ims)
    rows = -(-len(ims) // per_row)
    sheet_ = Image.new("RGB", (per_row * (cw + 20), rows * (ch + 50)), "white")
    d = ImageDraw.Draw(sheet_)
    for n, (t, i) in enumerate(ims):
        x, y = (n % per_row) * (cw + 20), (n // per_row) * (ch + 50)
        d.text((x + 4, y + 8), t, fill=(0, 0, 0), font=f)
        sheet_.paste(i, (x, y + 40))
    sheet_.save(path)


def him_only(rgb, mask, pad=4):
    """One photo's pixels of him, white around him, cropped to him."""
    ys, xs = np.nonzero(mask)
    a = np.where(mask[..., None], rgb, 255)
    return a[max(ys.min() - pad, 0):ys.max() + pad, max(xs.min() - pad, 0):xs.max() + pad]


def test_only(key, white):
    """The light test's numbers for any photo, with its fitted light from l2.json (no new fit)."""
    p = np.asarray(list(json.loads((OUT / "l2.json").read_text())["photos"][key]["light"].values()), float)
    S = surface(key)
    use, el = fur_for_light(key, S)
    out = light_test(dict(S=S, el=el, params=p), white)
    out[3]["overall_light"] = overall_light(p, S["N"][use])
    return out


def main(argv) -> int:
    if argv and argv[0] == "tests":                                   # light test numbers for every fitted photo
        l0 = json.loads((OUT / "l0.json").read_text())
        white = np.asarray(l0["his_white"]["his_white"]["linear"], float)
        doc = json.loads((OUT / "l2.json").read_text())
        for key in doc["photos"]:
            pred, dL, fur, rep, leftover, core = test_only(key, white)
            doc["photos"][key]["light_test"] = rep
            print(key, rep["light_and_shade_explained_pixel_by_pixel"], rep["light_and_shade_explained_over_half_a_cm"],
                  rep["colour_difference_dE"], rep["lightness_left_over_over_half_a_cm"], rep["overall_light"],
                  flush=True)
            if key == "anchor":
                R = dict(S=surface(key))
                crops_picture(R, pred, leftover, core, IMG / "l2_light_test_anchor_crops.png")
        (OUT / "l2.json").write_text(json.dumps(doc, indent=1))
        return 0
    if argv and argv[0] == "fullbright":                              # his true colour, the Fullbright Bnuy (L3)
        T = true_colour("anchor")
        fullbright_pictures(T, IMG / "l3_first_look_anchor.png", IMG / "l3_first_look_anchor_crops.png")
        np.savez_compressed(CACHE / "l3_first_look_anchor.npz", true=T["true"].astype(np.float32), out=T["out"],
                            shadow_under_him=T["shadow_under_him"].astype(np.float32))
        m = T["S"]["m"]
        cpp = T["S"]["cm_per_px"]
        fur = m["mask"] & (T["el"] == light.FUR) & (m["inner"] > light.EDGE_PX)
        rep = dict(T["report"])
        rep["his_white_hue_from_every_photo"] = his_white_hue()
        rep["his_white_as_he_looks_linear"] = [round(float(v), 4) for v in his_white_as_he_looks()]
        true = light.to_srgb(T["true"])
        rep["by_size_photo"] = by_size(m["rgb"].astype(float), fur, m["inner"], cpp)
        rep["by_size_true_colour"] = by_size(true, fur, m["inner"], cpp)
        rep["variety_photo"] = variety(m["rgb"].astype(float), fur, cpp)
        rep["variety_true_colour"] = variety(true, fur, cpp)
        rep["zones_photo_then_true_colour_Lab"] = zones_lab(m["rgb"].astype(float), true, fur, T["el"])
        rep["nose_pink_check_7"] = nose_pink(m["rgb"].astype(float), true, fur, T["el"], T["white_photo"], T["white"])
        rep["his_marks_and_peets_photo_then_true_colour"] = marks_lab(m["rgb"].astype(float), true, m["mask"], fur,
                                                                      T["el"])
        other = "his forehead's" if BRIGHTNESS == "the photo's" else "the photo's"
        T2 = true_colour("anchor", brightness=other)
        rep[f"with {other} brightness instead"] = dict(
            his_white_lab=T2["report"]["his_white_lab"],
            pixels_made_lighter_by_the_light_coming_out=T2["report"]["pixels_made_lighter_by_the_light_coming_out"],
            pixels_made_darker_by_the_light_coming_out=T2["report"]["pixels_made_darker_by_the_light_coming_out"],
            fur_past_full_white=T2["report"]["fur_past_full_white"],
            zones_photo_then_true_colour_Lab=zones_lab(m["rgb"].astype(float), light.to_srgb(T2["true"]), fur, T["el"]),
            his_marks_and_peets_photo_then_true_colour=marks_lab(m["rgb"].astype(float), light.to_srgb(T2["true"]),
                                                                 m["mask"], fur, T["el"]))
        np.savez_compressed(CACHE / "l3_other_brightness.npz", true=T2["true"].astype(np.float32))
        doc = dict(about="L3 on the anchor (tools/light_fit.py fullbright): his true colour, the Fullbright Bnuy: the "
                         "photo divided by one gentle light, every pixel of him; relit, the photo again.",
                   status="fifth pass (2026-12-15: the light follows his shape at 2 cm; purely subtractive), approved by "
                          "the owner 2026-12-15 (\"okay, I like this\"), with his forehead's brightness (the owner's "
                          "choice: \"the one where he is actually fullbright\"); his peets with only the light taken out, "
                          "their own cream kept (the match to the photo from underneath, used on 2026-12-22, rolled back "
                          "the same day, owner: \"I prefer how it was before\")", anchor=rep)
        (OUT / "l3_first_look.json").write_text(json.dumps(doc, indent=1))
        print(json.dumps(rep, indent=1))
        return 0
    if argv and argv[0] == "others":                                  # the Fullbright Bnuy for every other photo
        import pixel_models as px                                     # (L3; owner 2026-12-15: "the exact same
        keys = argv[1:] or [k for k in px.PHOTOS if k != "anchor"]   # fullbright method for everything")
        path = OUT / "l3_other_photos.json"
        doc = json.loads(path.read_text()) if path.exists() else {}
        doc.update(about="L3 on every other photo (tools/light_fit.py others): his true colour from each photo by the "
                         "anchor's approved method (fifth pass: only the light comes out, following his shape at 2 cm; "
                         "every hair kept); each photo's light is white and 1 where it is brightest on him "
                         "(MOST_DIRECT), as the anchor's is on his forehead. Not yet matched to each other.",
                   status="first pass, not yet verified by the owner")
        doc.setdefault("photos", {})
        for k in keys:
            T = true_colour(k, reference="its brightest light")
            m = T["S"]["m"]
            cpp = T["S"]["cm_per_px"]
            fur = m["mask"] & (T["el"] == light.FUR) & (m["inner"] > light.EDGE_PX)
            true = light.to_srgb(T["true"])
            fh = brightest_lit(T["S"], T["light"], fur)
            ys, xs = np.nonzero(fh)
            rep = dict(T["report"], photo=px.PHOTOS[k]["path"],
                       brightest_light_at_px=dict(pixels=int(fh.sum()), centre_xy=[int(xs.mean()), int(ys.mean())]),
                       direct_share_there=round(float(np.median(direct_share(T["params"],
                                                                             shape_normals(T["S"], SHAPE_CM))[fh])), 3),
                       by_size_photo=by_size(m["rgb"].astype(float), fur, m["inner"], cpp),
                       by_size_true_colour=by_size(true, fur, m["inner"], cpp),
                       variety_photo=variety(m["rgb"].astype(float), fur, cpp),
                       variety_true_colour=variety(true, fur, cpp),
                       his_marks_photo_then_true_colour=marks_lab(m["rgb"].astype(float), true, m["mask"], fur,
                                                                  T["el"], peets=False))
            doc["photos"][k] = rep
            np.savez_compressed(CACHE / f"l3_true_{k}.npz", true=T["true"].astype(np.float32),
                                light=T["light"].astype(np.float32), brightest=fh)
            fullbright_pictures(T, IMG / f"l3_{k}.png", IMG / f"l3_{k}_crops.png", crops="auto")
            path.write_text(json.dumps(doc, indent=1))
            print(k, json.dumps({x: rep[x] for x in ("relit_identical_to_the_photo", "pixels_of_him", "his_white_srgb",
                                                     "true_colour_fur_srgb_median", "direct_share_there")}), flush=True)
        return 0
    if argv and argv[0] == "relight":                                 # his true colour under other lights (L5b)
        T = true_colour("anchor")
        m = T["S"]["m"]
        him, rgb = m["mask"], m["rgb"]
        cached = np.load(CACHE / "l3_first_look_anchor.npz")["true"]
        show = lambda lin: np.where(him[..., None], np.round(light.to_srgb(np.clip(lin, 0, 1))), 255)
        ys, xs = np.nonzero(him)
        box = (slice(ys.min() - 4, ys.max() + 4), slice(xs.min() - 4, xs.max() + 4))
        rep = dict(about="L5b on the anchor (tools/light_fit.py relight): his true colour lit again, by the photo's own "
                         "light and by lights that are not the photo's. Each light as the model will carry it "
                         "(gentle_light), exposed like a camera (his white fur's 98th percentile of brightness at the "
                         "photo's).",
                   status="fourth run (2026-12-15, the fifth pass's true colour at his forehead's brightness; the third "
                          "run, the same at the photo's brightness, the owner: \"I especially love the soft, cool "
                          "daylight\")",
                   true_colour_same_as_the_fullbright=bool(np.abs(T["true"].astype(np.float32) - cached).max() < 1e-5),
                   photo_light={"relit_identical_to_the_photo": T["report"]["relit_identical_to_the_photo"],
                                "pixels_of_him": T["report"]["pixels_of_him"]},
                   photo_light_left_in_his_true_colour=photo_light_left_in(T), lights={})
        diff = np.abs(T["back"].astype(int) - rgb.astype(int)).max(-1)
        own, own_L = relight(T, T["params"], T["shadow_under_him"])
        rep["lights"]["the photo's own light"] = relight_checks(T, own, own_L)
        own_srgb = np.round(light.to_srgb(own)).astype(np.uint8)
        rep["photo_light"]["relit_by_its_light_as_the_model_carries_it_identical"] = int(
            ((own_srgb == rgb).all(-1) & T["out"]).sum())
        rep["photo_light"]["carried_as"] = ("its 12 numbers" if not np.any(T["shadow_under_him"] != 1) else
                                            "its 12 numbers, and the shadow under him as it really was (his peets)")
        alone = np.round(light.to_srgb(relight(T, T["params"])[0])).astype(np.uint8)
        rep["photo_light"]["relit_by_its_12_numbers_alone_identical"] = int(((alone == rgb).all(-1) & T["out"]).sum())
        rep["photo_light"]["of_pixels_light_taken_out"] = int(T["out"].sum())
        relight_sheet([("the photo", np.where(him[..., None], rgb, 255)[box]),
                       ("his true colour x the photo's light", np.where(him[..., None], T["back"], 255)[box]),
                       ("difference x 50 (black: none)", np.where(him[..., None], np.repeat(
                           np.clip(diff * 50, 0, 255)[..., None], 3, -1), 255)[box]),
                       ("his true colour x the photo's 12 numbers, as the model carries them", show(own)[box])],
                      IMG / "l5b_relight_photo_light.png", scale=0.5, per_row=4)
        lights = json.loads((OUT / "l2.json").read_text())["photos"]
        import pixel_models as px
        cells, keep = [], {}
        for key, v in lights.items():
            if key == "anchor":
                continue
            lit, L = relight(T, list(v["light"].values()))
            name = f"photo {key}'s light"
            rep["lights"][name] = relight_checks(T, lit, L)
            mk = px.load(key)
            cells += [(f"photo {key}", him_only(mk["rgb"], mk["mask"])), (f"him under photo {key}'s light", show(lit)[box])]
            print(name, rep["lights"][name]["brightest_zone"], rep["lights"][name]["zones_lit_follow_the_light"],
                  flush=True)
        relight_sheet(cells, IMG / "l5b_relight_other_photos.png", scale=0.4, per_row=6)
        cells = []
        for name, params in STUDIO.items():
            lit, L = relight(T, params)
            rep["lights"][name] = relight_checks(T, lit, L)
            cells.append((name, show(lit)[box]))
            keep[name] = show(lit)
            print(name, rep["lights"][name]["brightest_zone"], rep["lights"][name]["zones_lit_follow_the_light"],
                  flush=True)
        relight_sheet(cells, IMG / "l5b_relight_studio.png", scale=0.5, per_row=5)
        rows = []
        import review_sheet as rs
        tests = ("from his left", "from his right", "from below", "a warm lamp, high, front left")
        for region, (a0, b0, a1, b1) in FULLBRIGHT_CROPS.items():
            ps = [Image.fromarray(keep[t][b0:b1, a0:a1].astype(np.uint8)) for t in tests]
            row = Image.new("RGB", (sum(q.width for q in ps) + 20 * len(ps), ps[0].height + 34), "white")
            ImageDraw.Draw(row).text((4, 6), f"{region}, full resolution: " + " | ".join(tests), fill=(0, 0, 0),
                                     font=rs.font(18))
            xx = 0
            for q in ps:
                row.paste(q, (xx, 34)); xx += q.width + 20
            rows.append(row)
        cm = Image.new("RGB", (max(r.width for r in rows), sum(r.height + 16 for r in rows)), "white")
        yy = 0
        for r in rows:
            cm.paste(r, (0, yy)); yy += r.height + 16
        cm.save(IMG / "l5b_relight_crops.png")
        np.savez_compressed(CACHE / "l5b_relight_anchor.npz", **{k.replace(" ", "_").replace(",", ""): v.astype(np.uint8)
                                                                  for k, v in keep.items()})
        (OUT / "l5b_relight.json").write_text(json.dumps(rep, indent=1))
        print(json.dumps({k: v for k, v in rep.items() if k != "lights"}, indent=1))
        return 0
    if argv and argv[0] == "distant":                                 # would any distant light explain the patches?
        l0 = json.loads((OUT / "l0.json").read_text())
        white = np.asarray(l0["his_white"]["his_white"]["linear"], float)
        doc = json.loads((OUT / "l2.json").read_text())
        res = any_distant_light("anchor", white)
        doc["light_test_anchor"]["any_distant_light"] = res
        print(json.dumps(res, indent=1))
        (OUT / "l2.json").write_text(json.dumps(doc, indent=1))
        return 0
    import pixel_models as px
    OUT.mkdir(parents=True, exist_ok=True)
    IMG.mkdir(parents=True, exist_ok=True)
    l0 = json.loads((OUT / "l0.json").read_text())
    white = np.asarray(l0["his_white"]["his_white"]["linear"], float)
    keys = argv or list(px.PHOTOS)
    doc = dict(about=__doc__.split("\n\n")[0], status="L1-L2 first pass, not yet verified by the owner",
               his_white_linear=[float(v) for v in white], photos={})
    for key in keys:
        R = photo_light(key, white)
        doc["photos"][key] = R["report"]
        print(key, json.dumps(R["report"]["light"]), R["report"]["overfitting_test"],
              R["report"]["main_light_seen_from_the_front_deg_from_up_toward_his_right"])
        if key == "anchor":
            pred, dL, fur, rep, leftover, core = light_test(R, white)
            rep["expected_main_light_deg_from_up_toward_his_right"] = EXPECTED_TILT_DEG
            doc["light_test_anchor"] = rep
            sheet(R, pred, leftover, core, rep, IMG / "l2_light_test_anchor.png")
            np.savez_compressed(CACHE / "l2_anchor.npz", pred=pred, leftover=leftover, core=core,
                                N=R["S"]["N"].astype(np.float32))
            print(json.dumps(rep, indent=1))
    old = json.loads((OUT / "l2.json").read_text()) if (OUT / "l2.json").exists() and argv else None
    if old:
        old["photos"].update(doc["photos"])
        doc["photos"] = old["photos"]
        doc.setdefault("light_test_anchor", old.get("light_test_anchor"))
    (OUT / "l2.json").write_text(json.dumps(doc, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
