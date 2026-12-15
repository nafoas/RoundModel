"""Each part of him coloured from the photo that lights it most directly (owner, 2026-12-15): first on his front,
for the owner to compare with the approved Fullbright.

Owner: "colorize things based on their color in the photo where that area is the most directly colorized ... then
recolorize other shots of them to match it". On his white: "He has a color gradient. "his white" is actually just a
narrow range of RGB values ... What matters is that his color scheme is consistent, cohesive, and actually lines up
without harsh color banding." On his front: "send me a version where you do that to his front, then send me the
original, and let me compare".

How (only colour broader than about 2 cm moves; every hair, every mark and every finer shade stays the photo's):
  1. Each photo's Fullbright colour (light_fit: the anchor's approved pass, the others' `others` pass), his white fur
     only, seen at most 60 deg off head-on (the front photo, being recoloured: all its fur), put on the build's grid of directions from his centre (the same cells the
     build compares photos by), then smoothed over his surface (BROAD_CM) into that photo's broad colour.
  2. Which photo colours each spot: the one whose light there is most direct (most_direct_light.py), handed over
     from one photo to the next gently (BLEND_CM), so no edge appears that he does not have.
  3. His front's Fullbright times (that broad colour / the front photo's own broad colour), per channel, in linear
     light, scaled to keep his brightness: only his colour moves, never how light or dark he is (each photo's
     brightness is set by its own brightest place, so it does not compare across photos; and shade his own body
     casts is his, 2026-12-08). Relit by the front photo's light divided by the same factor, he is the photo exactly.

    python tools/recolour.py front [--fresh] -> docs/images/light/recolour_front_rule.png (the rule applied),
        recolour_front_original.png (the approved Fullbright, framed the same), recolour_front_where.png,
        data/scene/light/recolour_front.json
    The owner chose the rule on his face ("Yeah, I like the new one"); kept as the approved comparison.

Every photo (owner, 2026-12-15: "Now, have this apply to all of them. Ensure color banding never happens by actually
making it such that photos influence his color variation in other photos, such that there is never a harsh break.
Even for stuff like his peets being creamier, there would be a transition to that"): ONE colour for all of him,
shared by every photo, so the photos agree and no photo's part of him can meet the next with an edge.
  1. Spot by spot on the build's grid, the photos that light it directly enough vote for their Fullbright colour
     there (votes: the most directly lit leads, to the 4th power; a photo where only soft light reaches the spot
     has next to no vote: the cause of the front's bluer lower sides in the first try, 03 with no direct light).
  2. The votes are gathered over his surface (2 cm, the broad colour's own scale), so each photo's part hands over
     to the next gradually, and his creamier peets fade into the white round them. Where few spots round a spot are
     lit directly, its colour is gathered from further round (REACH_CM).
  3. Every photo's Fullbright (the front's too) times that colour over its own broad colour: colour only, never
     brightness; every hair, mark and finer shade stays the photo's. Relit with its light over the same factor, each
     is its photo, every pixel.

    python tools/recolour.py all [--fresh] -> .cache/l3_recoloured_{k}.npz, data/scene/light/recolour_all.json,
        docs/images/light/recolour_all_overview.png (all of them, shrunk), recolour_all_{k}_crops.png (full size),
        recolour_all_field.png (the shared colour on the model from six sides, and who colours where)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light  # noqa: E402
import light_fit as F  # noqa: E402
import pixel_models as px  # noqa: E402

BROAD_CM = F.COLOUR_CM          # a photo's broad colour: smoothed over this (sigma), the scale its light's colour has
BLEND_CM = 1.0                  # one photo's area handing over to the next: smoothed over this (sigma)
COARSE_DEG = 3.0                # the grid the broad colour is worked on (2 cm is about 20 deg on him)
SEEN_COS = F.MOST_DIRECT["seen_cos"]


def true_linear(k):
    if k == "anchor":
        return np.load(px.CACHE / "l3_first_look_anchor.npz")["true"].astype(float)
    return np.load(px.CACHE / f"l3_true_{k}.npz")["true"].astype(float)


def coarse_dirs():
    R, C = int(round(180 / COARSE_DEG)), int(round(360 / COARSE_DEG))
    el = np.radians(90 - (np.arange(R) + 0.5) * COARSE_DEG)
    az = np.radians(-180 + (np.arange(C) + 0.5) * COARSE_DEG)
    E, A = np.meshgrid(el, az, indexing="ij")
    return np.stack([np.cos(E) * np.sin(A), np.sin(E), np.cos(E) * np.cos(A)], -1)


def to_coarse(values, weight):
    """Fine grid (R, C, ch) with NaN -> coarse sums of weight*values and of weight (the fine cells' area)."""
    R, C = weight.shape
    f = int(round(COARSE_DEG / px.CELL_DEG))
    ok = np.isfinite(values).all(-1) & np.isfinite(weight) & (weight > 0)
    w = np.where(ok, weight, 0.0)
    v = np.where(ok[..., None], values, 0.0) * w[..., None]
    return v.reshape(R // f, f, C // f, f, -1).sum((1, 3)), w.reshape(R // f, f, C // f, f).sum((1, 3))


def gauss(P, sigma_cm):
    P = np.asarray(P, np.float32)
    n2 = (P ** 2).sum(1)
    d2 = np.maximum(n2[:, None] + n2[None, :] - 2 * (P @ P.T), 0)
    d2 *= np.float32(-1 / (2 * sigma_cm ** 2))
    return np.exp(d2, out=d2)


def fill_coarse(a):
    """Coarse cells with no value take their valued neighbours' mean, ring by ring, so sampling never meets a hole.
    Only cells with a valued neighbour are filled each round (the first version also filled cells with none, with
    0, and kept the 0: a colour factor of 0 in photo 10's view of the holes underneath him, 2026-12-15)."""
    a = a.copy()
    for _ in range(sum(a.shape[:2])):
        ok = np.isfinite(a).all(-1)
        if ok.all():
            break
        fill = ~ok & (px.neighbour_mean(ok.astype(float)) > 0)
        if not fill.any():
            break
        a[~ok] = np.nan
        for ch in range(a.shape[-1]):
            nm = px.neighbour_mean(a[..., ch])
            a[..., ch][fill] = nm[fill]
    return a


def sample(coarse, row_f, col_f):
    """Bilinear sample of a coarse field (R, C, ch) at fine-grid fractional cells (longitude wraps)."""
    f = COARSE_DEG / px.CELL_DEG
    R, C = coarse.shape[:2]
    r = np.clip(row_f / f - 0.5, 0, R - 1)
    c = col_f / f - 0.5
    r0 = np.clip(np.floor(r).astype(int), 0, R - 2); fr = (r - r0)[..., None]
    c0 = np.floor(c).astype(int); fc = (c - c0)[..., None]
    c0m, c1m = c0 % C, (c0 + 1) % C
    return ((1 - fr) * ((1 - fc) * coarse[r0, c0m] + fc * coarse[r0, c1m]) +
            fr * ((1 - fc) * coarse[r0 + 1, c0m] + fc * coarse[r0 + 1, c1m]))


def grid_area():
    R, C = px.grid_shape()
    return np.cos(np.radians(90 - (np.arange(R) + 0.5) * px.CELL_DEG))[:, None] * np.ones((R, C))


def coarse_points():
    """The coarse grid's points on his surface (the model), and which coarse cells have one."""
    centre = np.asarray(px.his_box()["centre_cm"])
    r_model = np.load(px.CACHE / "optimized.npz")["r"]
    rsum, rs = to_coarse(r_model[..., None], grid_area())
    rc = np.where(rs > 0, rsum[..., 0] / np.maximum(rs, 1e-12), np.nan)
    P = centre + rc[..., None] * coarse_dirs()
    return P, np.isfinite(rc), centre


def his_fur(k, S):
    m = S["m"]
    el = np.load(px.CACHE / ("l0_anchor_elements.npz" if k == "anchor" else f"l0_elements_{k}.npz"))["el"]
    return m["mask"] & (el == light.FUR) & (m["inner"] > light.EDGE_PX) & S["good"] & m["measured"], el


def broad_of(A, S, sel, centre, G, have):
    """A photo's colour A (linear) over its pixels `sel`, onto the coarse grid, smoothed over his surface by G."""
    val = np.where(sel[..., None], A, np.nan)
    X, (v, c) = px.dense(S["X"], S["m"]["measured"] & S["good"], val, S["cos"])
    _, vv, _ = px.splat(X, centre, v, c)
    V, W = to_coarse(vv, grid_area())
    num = G @ V[have].astype(np.float32)
    den = G @ W[have].astype(np.float32)
    b = np.full(V.shape, np.nan)
    b[have] = np.where(den[:, None] > 1e-3 * den.max(), num / np.maximum(den[:, None], 1e-12), np.nan)
    return b


def broad_colours(keys):
    """Every photo's broad Fullbright colour on the coarse grid, and the coarse grid's points on his surface."""
    P, have, centre = coarse_points()
    G = gauss(P[have], BROAD_CM)
    broad = {}
    for k in keys:
        S = F.surface(k)
        fur, _ = his_fur(k, S)
        seen_well = fur if k == "anchor" else fur & (S["cos"] >= SEEN_COS)   # the front: all of its own fur, as it
        broad[k] = broad_of(true_linear(k), S, seen_well, centre, G, have)    # is what gets recoloured
        print(f"  {k}: broad colour on {np.isfinite(broad[k]).all(-1).sum()} of {have.sum()} coarse cells", flush=True)
    return broad, P, have, centre


def front(fresh=False):
    z = np.load(px.CACHE / "most_direct_light.npz")
    keys, best = list(z["keys"]), z["best"]
    cache = px.CACHE / "recolour_broad.npz"
    if cache.exists() and not fresh:
        c = np.load(cache)
        broad, P, have = {k: c[f"broad_{k}"] for k in keys}, c["P"], c["have"]
        centre = np.asarray(px.his_box()["centre_cm"])
    else:
        broad, P, have, centre = broad_colours(keys)
        np.savez_compressed(cache, P=P, have=have, **{f"broad_{k}": v for k, v in broad.items()})
    # who colours each spot: the most directly lit photo, handed over gently (BLEND_CM); unseen spots: the anchor
    R, C = best.shape
    area = np.cos(np.radians(90 - (np.arange(R) + 0.5) * px.CELL_DEG))[:, None] * np.ones((R, C))
    b = np.where(best < 0, keys.index("anchor"), best)
    ind = np.stack([(b == i).astype(float) for i in range(len(keys))], -1)
    I, Wa = to_coarse(ind, area)
    Gw = gauss(P[have], BLEND_CM)
    w = np.full(I.shape, np.nan)
    w[have] = (Gw @ I[have].astype(np.float32)) / np.maximum(Gw @ Wa[have].astype(np.float32), 1e-12)[:, None]
    # a photo with no broad colour at a spot gives its share back to the others
    ratio = np.stack([broad[k] / broad["anchor"] for k in keys], 0)                # (K, Rc, Cc, 3)
    okr = np.isfinite(ratio).all(-1)
    wk = np.where(okr, np.moveaxis(w, -1, 0), 0.0)
    wk[keys.index("anchor")] = np.where(np.isfinite(broad["anchor"]).all(-1), wk[keys.index("anchor")], 0.0)
    tot = wk.sum(0)
    factor = np.where((tot > 0)[..., None], (wk[..., None] * np.nan_to_num(ratio, nan=0.0)).sum(0) /
                      np.maximum(tot, 1e-12)[..., None], np.nan)
    factor = fill_coarse(factor)
    # colour only, never brightness (owner: "colorize"; 2026-12-08: shade his own body casts is his; and each photo's
    # Fullbright brightness is set by its own brightest place, so brightness does not compare across photos)
    factor = factor / np.maximum(factor @ F.LUMA, 1e-9)[..., None]
    share = np.where((tot > 0)[None], wk / np.maximum(tot, 1e-12)[None], 0.0)
    # onto the front photo's pixels
    m = px.load("anchor")
    X = px.room(m, px.anchor_placement(m))
    him = m["mask"]
    okx = him & np.isfinite(X).all(-1)
    _, row_f, col_f = px.to_cells(np.where(okx[..., None], X, centre + np.array([0, 0, 1.0])), centre)
    Fp = sample(factor, row_f, col_f)
    Sp = np.moveaxis(sample(np.moveaxis(share, 0, -1), row_f, col_f), -1, 0)
    idx = ndi.distance_transform_edt(~okx, return_distances=False, return_indices=True)   # pixels with no point:
    Fp = Fp[idx[0], idx[1]]                                                              # the nearest pixel's
    Sp = Sp[:, idx[0], idx[1]]
    out = np.load(px.CACHE / "l3_first_look_anchor.npz")["out"]
    A = true_linear("anchor")
    A2 = A.copy()
    A2[out] = A[out] * Fp[out]
    return dict(keys=keys, A=A, A2=A2, factor=Fp, share=Sp, him=him, out=out, m=m, broad=broad)


# ---------------------------------------------------------------------------------------------- every photo
DIRECT_POWER = 4.0      # photos seeing the same spot: each counts by how directly it lights it, to this power, so the
                        # most directly lit leads and the hand-over between photos stays gradual
LIT_SHARE = 0.15        # a spot counts fully once a photo seeing it has this much of its light direct; less lit, its
                        # vote fades (to the same power): a photo's colour where only soft light reaches is not trusted
REACH_CM = 4.0          # where few spots round a spot are lit directly, its colour is gathered from this far round


def votes(keys):
    """Spot by spot on the build's grid (most_direct_light.py): each photo's part of the spot's vote for its colour.
    Photos seeing the spot at most 60 deg off head-on share it by (the main light's share of their light there)^
    DIRECT_POWER; the spot's whole vote is 1 if that light is direct enough (LIT_SHARE), fading below. Also returns
    how directly lit the spot is (about the most direct photo's share)."""
    z = np.load(px.CACHE / "most_direct_light.npz")
    if list(z["keys"]) != list(keys):
        raise ValueError("most_direct_light.npz is for other photos: run tools/most_direct_light.py")
    share, view = z["share"], z["view"]
    seen = np.isfinite(share) & (view >= SEEN_COS)
    w = np.where(seen, np.clip(np.nan_to_num(share), 0, 1), 0.0) ** DIRECT_POWER
    tot = w.sum(0)
    lit = tot ** (1 / DIRECT_POWER)
    vote = np.clip(lit / LIT_SHARE, 0, 1) ** DIRECT_POWER
    return vote[None] * np.where(tot > 0, w / np.maximum(tot, 1e-30), 0.0), lit


def chroma(b):
    """A colour's hue and saturation alone: scaled to brightness 1 (each photo's brightness stays its own)."""
    return b / np.maximum(b @ F.LUMA, 1e-9)[..., None]


def broad_all(keys, fresh=False):
    """Every photo's broad Fullbright colour twice: as a source (its white fur seen at most 60 deg off head-on) and
    as a target (all its white fur: what gets recoloured), and its source colour spot by spot on the build's grid
    (unsmoothed). Cached; also hands back the surfaces it read."""
    cache = px.CACHE / "recolour_all_broad.npz"
    P, have, centre = coarse_points()
    if cache.exists() and not fresh:
        c = np.load(cache)
        if (c["have"] == have).all() and all(f"fine_{k}" in c for k in keys):
            return ({k: c[f"src_{k}"] for k in keys}, {k: c[f"tgt_{k}"] for k in keys},
                    {k: c[f"fine_{k}"].astype(float) for k in keys}, P, have, centre, {})
    G = gauss(P[have], BROAD_CM)
    src, tgt, fine, surf = {}, {}, {}, {}
    for k in keys:
        S = F.surface(k)
        fur, _ = his_fur(k, S)
        A = true_linear(k)
        sel = fur & (S["cos"] >= SEEN_COS)
        src[k] = broad_of(A, S, sel, centre, G, have)
        tgt[k] = broad_of(A, S, fur, centre, G, have)
        X, (v, c) = px.dense(S["X"], S["m"]["measured"] & S["good"], np.where(sel[..., None], A, np.nan), S["cos"])
        fine[k] = px.splat(X, centre, v, c)[1]
        surf[k] = {x: S[x] for x in ("X", "cos", "good", "m", "cm_per_px")}
        print(f"  {k}: broad colour as a source on {np.isfinite(src[k]).all(-1).sum()}, as a target on "
              f"{np.isfinite(tgt[k]).all(-1).sum()} of {have.sum()} coarse cells", flush=True)
    np.savez_compressed(cache, have=have, **{f"src_{k}": v for k, v in src.items()},
                        **{f"tgt_{k}": v for k, v in tgt.items()},
                        **{f"fine_{k}": v.astype(np.float32) for k, v in fine.items()})
    return src, tgt, fine, P, have, centre, surf


def shared_colour(keys, src, fine, P, have):
    """One colour for all of him, the same for every photo (hue and saturation only; his brightness stays each
    photo's own). Spot by spot, the photos that light it directly enough vote for their colour there (votes), each
    photo's colour taken relative to its own broad brightness; then the votes are gathered over his surface
    (BROAD_CM), so one photo's part hands over to the next gradually and no spot's colour can jump from its
    neighbours'. Where few spots round a spot are lit directly (none of the photos that see it has direct light
    there), its colour is gathered from further round (REACH_CM), fading from one to the other.
    Returns the colour (coarse grid, brightness 1), each photo's share of it, and how much of it is gathered near."""
    V, _ = votes(keys)
    area = grid_area()
    has = np.isfinite(np.load(px.CACHE / "optimized.npz")["r"])
    one = to_coarse(np.ones(area.shape + (1,)), area * has)[1]
    num = np.zeros(one.shape + (3,))
    per = np.zeros((len(keys),) + one.shape)
    for i, k in enumerate(keys):
        bright = src[k] @ F.LUMA
        okc = np.isfinite(bright) & (bright > 0)
        sums, wsum = to_coarse(fine[k], area * V[i])
        num += np.where(okc[..., None], sums / np.where(okc, bright, 1.0)[..., None], 0.0)
        per[i] = np.where(okc, wsum, 0.0)
    return gather(P, have, num, per, one)


def gather(P, have, num, per, one):
    """shared_colour's arithmetic, on the coarse grid: num (Rc, Cc, 3) the votes' colour sums, per (K, Rc, Cc) each
    photo's votes, one (Rc, Cc) his surface's area (votes are at most 1 per area)."""
    got = {}
    for name, sig in (("near", BROAD_CM), ("far", REACH_CM)):
        G = gauss(P[have], sig)
        G /= G.sum(1, keepdims=True)
        got[name] = (G @ num[have].astype(np.float32), G @ per[:, have].T.astype(np.float32),
                     G @ one[have].astype(np.float32))
        del G
    (xn, kn, on), (xf, kf, _) = got["near"], got["far"]
    dn, df = kn.sum(1), kf.sum(1)
    near = np.clip(dn / np.maximum(on, 1e-30), 0, 1)              # how much of the area round it is lit directly
    Tn = xn / np.maximum(dn, 1e-30)[:, None]
    Tf = xf / np.maximum(df, 1e-30)[:, None]
    T = np.full(P.shape, np.nan)
    T[have] = np.where((df > 0)[:, None], near[:, None] * Tn + (1 - near)[:, None] * Tf, np.nan)
    who = np.zeros(per.shape)
    who[:, have] = (near[:, None] * kn / np.maximum(dn, 1e-30)[:, None] +
                    (1 - near)[:, None] * kf / np.maximum(df, 1e-30)[:, None]).T
    L = np.full(P.shape[:2], np.nan)
    L[have] = near
    return chroma(fill_coarse(T)), who, L


def factor_for(T, tgt):
    """What one photo's colour is multiplied by: the shared colour over its own broad colour, brightness kept."""
    f = fill_coarse(T / chroma(tgt))
    f = np.where(np.isfinite(f), f, 1.0)
    return f / np.maximum(f @ F.LUMA, 1e-9)[..., None]


def on_pixels(field, X, okx, centre):
    """A coarse field sampled at each pixel's direction from his centre; pixels with no point: the nearest pixel's."""
    _, row_f, col_f = px.to_cells(np.where(okx[..., None], X, centre + np.array([0, 0, 1.0])), centre)
    v = sample(field, row_f, col_f)
    idx = ndi.distance_transform_edt(~okx, return_distances=False, return_indices=True)
    return v[idx[0], idx[1]]


def show(lin, him):
    return np.where(him[..., None], np.round(light.to_srgb(np.clip(lin, 0, 1))), 255).astype(np.uint8)


def broad_lab(lin, him, sigma_px):
    s = ndi.gaussian_filter(him.astype(float), sigma_px)
    v = np.stack([ndi.gaussian_filter(np.where(him, lin[..., c], 0.0), sigma_px) for c in range(3)], -1)
    return light.lab(light.to_srgb(np.clip(v / np.maximum(s, 1e-9)[..., None], 0, 1)))     # unrounded: no 8-bit steps


def steepness(lin, him, inner, cm_per_px):
    """How fast his broad colour (0.5 cm) changes: dE per cm, inside him (away from his edge)."""
    L = broad_lab(lin, him, 0.5 / cm_per_px)
    gy, gx = np.gradient(L, axis=(0, 1))
    g = np.sqrt((gx ** 2 + gy ** 2).sum(-1)) / cm_per_px
    core = him & (inner > 1.0 / cm_per_px)
    return g, core


def tint_of(Fp, him):
    """The recolouring alone, five times stronger, on light grey: yellower = warmer, bluer = cooler."""
    v = np.clip(0.8 * (1 + 5 * (Fp - 1)), 0, 1)
    return np.where(him[..., None], np.round(light.to_srgb(v)), 255).astype(np.uint8)


def crops_of(k, A, A2, Fp, him, el, path, size=300):
    """Full size, three places: where his colour moves most, his peets' marks (or his ears), his eyes. Each: the
    Fullbright | the recoloured | the recolouring alone (5x)."""
    import review_sheet as rs
    a, b = show(A, him), show(A2, him)
    t = tint_of(Fp, him)
    g = np.abs(Fp - Fp[him].mean(0)).sum(-1) * ndi.binary_erosion(him, iterations=size // 3)
    places = [("where his colour moves most", np.unravel_index(np.argmax(g), g.shape))]
    for name, marks in (("his peets", (light.HOCK,)), ("his ears", (light.EAR_INSIDE, light.EAR_MARK)),
                        ("his eyes", (light.EYE_AND_RING, light.EYE, light.RING))):
        mk = him & np.isin(el, marks)
        if mk.sum() > 200 and not (name == "his ears" and places[-1][0] == "his peets"):   # peets, else ears
            ys, xs = np.nonzero(mk)
            places.append((name, (int(np.median(ys)), int(np.median(xs)))))
    H, W = him.shape
    rows = []
    for name, (cy, cx) in places:
        y0, x0 = int(np.clip(cy - size // 2, 0, H - size)), int(np.clip(cx - size // 2, 0, W - size))
        sl = (slice(y0, y0 + size), slice(x0, x0 + size))
        row = Image.new("RGB", (3 * size + 20, size + 30), "white")
        ImageDraw.Draw(row).text((4, 4), f"{name} (x {x0}-{x0 + size}, y {y0}-{y0 + size})", fill=(0, 0, 0),
                                 font=rs.font(16))
        for i, im in enumerate((a, b, t)):
            row.paste(Image.fromarray(im[sl]), (i * (size + 10), 30))
        rows.append(row)
    head = Image.new("RGB", (3 * size + 20, 30), "white")
    for i, txt in enumerate(("the Fullbright", "recoloured", "the recolouring alone, 5x")):
        ImageDraw.Draw(head).text((i * (size + 10) + 4, 6), txt, fill=(0, 0, 0), font=rs.font(16))
    out = Image.new("RGB", (head.width, head.height + sum(r.height for r in rows)), "white")
    out.paste(head, (0, 0))
    y = head.height
    for r in rows:
        out.paste(r, (0, y)); y += r.height
    out.save(path)


def anchor_light():
    T = F.true_colour("anchor")
    if not np.allclose(T["true"], true_linear("anchor"), atol=1e-5):
        raise RuntimeError("the anchor's cached Fullbright is not today's true_colour(): re-run light_fit fullbright")
    return T["light"]


def ab_diff(b1, b2):
    """Two broad colours' difference in hue and saturation alone (a*, b* at the same brightness)."""
    l1 = light.lab(light.to_srgb(np.clip(chroma(b1) * 0.6, 0, 1)))
    l2 = light.lab(light.to_srgb(np.clip(chroma(b2) * 0.6, 0, 1)))
    return np.hypot(l1[..., 1] - l2[..., 1], l1[..., 2] - l2[..., 2])


def every_photo(fresh=False):
    keys = list(px.PHOTOS)
    src, tgt, fine, P, have, centre, surf = broad_all(keys, fresh)
    T, who, lit = shared_colour(keys, src, fine, P, have)
    z = np.load(px.CACHE / "most_direct_light.npz")
    seen_fine = np.isfinite(z["share"]) & (z["view"] >= SEEN_COS)
    area = grid_area()
    one = to_coarse(np.ones(area.shape + (1,)), area)[1]
    seen_frac = np.stack([to_coarse(sf[..., None].astype(float), area)[0][..., 0] / np.maximum(one, 1e-12)
                          for sf in seen_fine])
    G = gauss(P[have], BROAD_CM)
    rep, after = {}, {}
    for k in keys:
        S = surf.get(k) or F.surface(k)
        m = S["m"]
        him = m["mask"]
        fur, el = his_fur(k, S)
        A = true_linear(k)
        out = np.load(px.CACHE / "l3_first_look_anchor.npz")["out"] if k == "anchor" else him
        Lc = anchor_light() if k == "anchor" else np.load(px.CACHE / f"l3_true_{k}.npz")["light"].astype(float)
        factor = factor_for(T, tgt[k])
        okx = him & np.isfinite(S["X"]).all(-1)
        Fp = on_pixels(factor, S["X"], okx, centre)
        Wp = np.moveaxis(on_pixels(np.moveaxis(who, 0, -1), S["X"], okx, centre), -1, 0)
        A2 = A.copy()
        A2[out] = A[out] * Fp[out]
        back = np.round(light.to_srgb(A2[out] * Lc[out] / Fp[out])).astype(np.uint8)
        same = int((back == m["rgb"][out]).all(-1).sum())
        after[k] = broad_of(A2, S, fur, centre, G, have)
        cpp = S["cm_per_px"]
        g0, core = steepness(A, him, m["inner"], cpp)
        g1, _ = steepness(A2, him, m["inner"], cpp)
        gF, _ = steepness(Fp * 0.6, him, m["inner"], cpp)
        lum = (A2[him] @ F.LUMA) / np.maximum(A[him] @ F.LUMA, 1e-9) - 1
        whitefur = him & (el == light.FUR) & (m["inner"] > light.EDGE_PX)
        l0, l1 = light.lab(show(A, him)), light.lab(show(A2, him))
        q = lambda g: dict(p95=round(float(np.percentile(g[core], 95)), 2), p99=round(float(np.percentile(g[core], 99)), 2),
                           max=round(float(g[core].max()), 2))
        rep[k] = dict(
            photo=px.PHOTOS[k]["path"],
            relit_identical_to_the_photo=f"{same} of {int(out.sum())}",
            coloured_by={kk: round(float(Wp[i][him].mean()), 3) for i, kk in enumerate(keys) if Wp[i][him].mean() >= 0.01},
            factor_range={c: [round(float(np.percentile(Fp[him][:, j], p)), 3) for p in (1, 50, 99)]
                          for j, c in enumerate("RGB")},
            brightness_change_percent=[round(float(100 * np.percentile(lum, p)), 3) for p in (1, 50, 99)],
            white_fur_lab_before_after=[[round(float(v), 1) for v in np.median(l[whitefur], 0)] for l in (l0, l1)],
            broad_colour_change_dE_per_cm=dict(fullbright=q(g0), recoloured=q(g1), the_recolouring_alone=q(gF)),
            his_marks_fullbright_then_recoloured=F.marks_lab(show(A, him).astype(float), show(A2, him).astype(float),
                                                            him, whitefur, el, peets=False))
        crops_of(k, A, A2, Fp, him, el, F.IMG / f"recolour_all_{k}_crops.png")
        np.savez_compressed(px.CACHE / f"l3_recoloured_{k}.npz", true=A2.astype(np.float32), factor=Fp.astype(np.float32))
        print(k, json.dumps({x: rep[k][x] for x in ("relit_identical_to_the_photo", "coloured_by", "factor_range",
                                                    "white_fur_lab_before_after")}), flush=True)
        print("   dE/cm", json.dumps(rep[k]["broad_colour_change_dE_per_cm"]), flush=True)
    # do the photos now agree? every pair, on the cells both see well (half or more of the cell, within 60 deg)
    pairs = {"before": [], "after": []}
    worst = {}
    for i, a in enumerate(keys):
        for j in range(i + 1, len(keys)):
            b = keys[j]
            both = have & (seen_frac[i] >= 0.5) & (seen_frac[j] >= 0.5) & np.isfinite(tgt[a]).all(-1) & \
                np.isfinite(tgt[b]).all(-1) & np.isfinite(after[a]).all(-1) & np.isfinite(after[b]).all(-1)
            if both.sum() < 10:
                continue
            d0, d1 = ab_diff(tgt[a], tgt[b])[both], ab_diff(after[a], after[b])[both]
            pairs["before"].append(d0); pairs["after"].append(d1)
            worst[f"{a}-{b}"] = [round(float(np.median(d0)), 2), round(float(np.median(d1)), 2), int(both.sum())]
    agree = {w: dict(median=round(float(np.median(np.concatenate(v))), 2),
                     p95=round(float(np.percentile(np.concatenate(v), 95)), 2)) for w, v in pairs.items()}
    to_T = {k: round(float(np.nanmedian(np.where(seen_frac[i] >= 0.5, ab_diff(after[k], T), np.nan))), 2)
            for i, k in enumerate(keys)}
    return dict(keys=keys, T=T, who=who, lit=lit, P=P, have=have, centre=centre, rep=rep, agree=agree, pairs=worst,
                to_shared=to_T)


def all_pictures(R):
    """The overview (each photo: the Fullbright | recoloured, shrunk: for the whole look only; the crops are the
    full-size check) and the shared colour on the model from six sides."""
    import review_sheet as rs
    keys = R["keys"]
    tiles = []
    for k in keys:
        m = px.load(k)
        him = m["mask"]
        ys, xs = np.nonzero(him)
        box = (slice(ys.min() - 4, ys.max() + 5), slice(xs.min() - 4, xs.max() + 5))
        a = Image.fromarray(show(true_linear(k), him)[box])
        b = Image.fromarray(show(np.load(px.CACHE / f"l3_recoloured_{k}.npz")["true"].astype(float), him)[box])
        h = 420
        w = int(round(a.width * h / a.height))
        t = Image.new("RGB", (2 * w + 10, h + 30), "white")
        t.paste(a.resize((w, h), Image.LANCZOS), (0, 30)); t.paste(b.resize((w, h), Image.LANCZOS), (w + 10, 30))
        ImageDraw.Draw(t).text((4, 4), f"{k}: the Fullbright | recoloured", fill=(0, 0, 0), font=rs.font(18))
        tiles.append(t)
    cols = 2
    cw = max(t.width for t in tiles) + 20
    rh = max(t.height for t in tiles) + 10
    ov = Image.new("RGB", (cols * cw, ((len(tiles) + 1) // cols) * rh), "white")
    for i, t in enumerate(tiles):
        ov.paste(t, ((i % cols) * cw, (i // cols) * rh))
    ov.save(F.IMG / "recolour_all_overview.png")
    # the shared colour on his surface
    centre = R["centre"]
    D = px.cell_dirs()
    r_model = np.load(px.CACHE / "optimized.npz")["r"]
    hv = np.isfinite(r_model)
    rows_, cols_ = np.nonzero(hv)
    pts = centre + r_model[hv][:, None] * D[hv]
    T = sample(R["T"], rows_ + 0.5, cols_ + 0.5)
    who = sample(np.moveaxis(R["who"], 0, -1), rows_ + 0.5, cols_ + 0.5)
    lit = sample(fill_coarse(R["lit"][..., None]), rows_ + 0.5, cols_ + 0.5)[:, 0]
    pal = np.array([px.COLOURS[k] for k in keys], float)
    layers = [(np.round(light.to_srgb(np.clip(0.6 * (1 + 4 * (T - 1)), 0, 1))).astype(np.uint8),
               "his shared colour (hue and saturation 4x stronger, all at one brightness)"),
              (np.clip(who @ pal, 0, 255).astype(np.uint8), "which photos colour each spot (their colours mixed)"),
              ((np.clip(lit, 0, 1)[:, None] * 255).repeat(3, 1).astype(np.uint8),
               "how directly lit (white: by the photos that see it; dark: its colour gathered from further round)")]
    rows = []
    for colours, title in layers:
        row = Image.new("RGB", (6 * 304, 330), "white")
        ImageDraw.Draw(row).text((6, 4), title, fill=(0, 0, 0), font=rs.font(18))
        for i, v in enumerate(("front", "his left", "back", "his right", "top", "underneath")):
            im = Image.fromarray(px.view_render(pts, colours, px.VIEWS[v], centre=centre)).resize((300, 300),
                                                                                                   Image.LANCZOS)
            ImageDraw.Draw(im).text((6, 4), v, fill=(0, 0, 0), font=rs.font(16))
            row.paste(im, (i * 304, 28))
        rows.append(row)
    leg = Image.new("RGB", (6 * 304, 56), "white")
    d = ImageDraw.Draw(leg)
    for i, k in enumerate(keys):
        x, y = 8 + (i % 5) * 360, 6 + (i // 5) * 24
        d.rectangle([x, y, x + 16, y + 16], fill=tuple(int(c) for c in pal[i]))
        d.text((x + 22, y), k, fill=(0, 0, 0), font=rs.font(16))
    sheet = Image.new("RGB", (6 * 304, 3 * 330 + 56), "white")
    for i, r in enumerate(rows):
        sheet.paste(r, (0, i * 330))
    sheet.paste(leg, (0, 3 * 330))
    sheet.save(F.IMG / "recolour_all_field.png")


def main(argv) -> int:
    if argv and argv[0] == "all":
        R = every_photo(fresh="--fresh" in argv)
        all_pictures(R)
        doc = dict(
            about="Every photo's Fullbright coloured by one shared colour for all of him (tools/recolour.py all; "
                  "owner 2026-12-15: \"have this apply to all of them ... photos influence his color variation in "
                  "other photos, such that there is never a harsh break\"). Only his broad colour (about 2 cm and "
                  "broader) moves, never his brightness; every hair, mark and finer shade stays each photo's.",
            status="first pass, not yet verified by the owner; NOT TO BE USED YET: built on the photos' "
                   "placements, which put 08, 09 and 10's nose and eyes 31-47 deg from the front photo's "
                   "(tools/registration_check.py), so photos share colour between parts that do not match",
            broad_cm=BROAD_CM, reach_cm=REACH_CM, direct_power=DIRECT_POWER, lit_share=LIT_SHARE,
            photos_agree_dE_ab=R["agree"], pairs_median_before_after_cells=R["pairs"],
            each_photo_from_the_shared_colour_dE_ab=R["to_shared"], photos=R["rep"])
        (F.OUT / "recolour_all.json").write_text(json.dumps(doc, indent=1))
        print(json.dumps(dict(agree=R["agree"], to_shared=R["to_shared"]), indent=1))
        return 0
    if not argv or argv[0] != "front":
        print(__doc__)
        return 1
    T = front(fresh="--fresh" in argv)
    keys, him, m = T["keys"], T["him"], T["m"]
    S = F.surface("anchor")
    cpp = S["cm_per_px"]
    ys, xs = np.nonzero(him)
    box = (slice(ys.min() - 4, ys.max() + 5), slice(xs.min() - 4, xs.max() + 5))
    names = {"rule": "his front coloured by the photo that lights each part most directly (first pass)",
             "original": "the original: his approved Fullbright"}
    for key, lin in (("rule", T["A2"]), ("original", T["A"])):
        im = Image.fromarray(show(lin, him)[box])
        canvas = Image.new("RGB", (im.width, im.height + 34), "white")
        canvas.paste(im, (0, 34))
        import review_sheet as rs
        ImageDraw.Draw(canvas).text((6, 6), names[key], fill=(0, 0, 0), font=rs.font(18))
        canvas.save(F.IMG / f"recolour_front_{key}.png")
    # where each photo's colour comes from, tinted on the original
    tint = show(T["A"], him).astype(float)
    col = np.zeros(tint.shape)
    for i, k in enumerate(keys):
        col += T["share"][i][..., None] * np.asarray(px.COLOURS[k], float)
    where = np.where(him[..., None], 0.55 * tint + 0.45 * col, 255).astype(np.uint8)[box]
    Image.fromarray(where).save(F.IMG / "recolour_front_where.png")
    # numbers
    el = np.load(px.CACHE / "l0_anchor_elements.npz")["el"]
    fur = him & (el == light.FUR) & (m["inner"] > light.EDGE_PX)
    lab0, lab1 = light.lab(show(T["A"], him)), light.lab(show(T["A2"], him))
    zones = {}
    for name, boxes in F.BLANKET_ZONES.items():
        zz = np.zeros(him.shape, bool)
        for (x0, y0, x1, y1) in boxes:
            zz[y0:y1, x0:x1] = True
        zz &= fur
        zones[name] = dict(original=[round(float(v), 1) for v in np.median(lab0[zz], 0)],
                           rule=[round(float(v), 1) for v in np.median(lab1[zz], 0)])
    g0, core = steepness(T["A"], him, m["inner"], cpp)
    g1, _ = steepness(T["A2"], him, m["inner"], cpp)
    gF, _ = steepness(T["factor"] * np.array([0.6, 0.6, 0.6]), him, m["inner"], cpp)   # the recolouring alone
    marks = F.marks_lab(show(T["A"], him).astype(float), show(T["A2"], him).astype(float), him, fur, el, peets=False)
    rep = dict(
        about="His front's Fullbright coloured by the photo that lights each part most directly (tools/recolour.py "
              "front; owner 2026-12-15). Only colour broader than about 2 cm moves; first pass, for the owner to "
              "compare with the approved Fullbright.",
        broad_cm=BROAD_CM, blend_cm=BLEND_CM,
        share_of_his_front_by_photo={k: round(float(T["share"][i][him].mean()), 3) for i, k in enumerate(keys)
                                     if T["share"][i][him].mean() >= 0.001},
        factor_range={c: [round(float(np.percentile(T["factor"][him][:, j], p)), 3) for p in (1, 50, 99)]
                      for j, c in enumerate("RGB")},
        zones_lab_original_then_rule=zones,
        broad_colour_change_dE_per_cm=dict(
            original=dict(p95=round(float(np.percentile(g0[core], 95)), 2), p99=round(float(np.percentile(g0[core], 99)), 2),
                          max=round(float(g0[core].max()), 2)),
            rule=dict(p95=round(float(np.percentile(g1[core], 95)), 2), p99=round(float(np.percentile(g1[core], 99)), 2),
                      max=round(float(g1[core].max()), 2)),
            the_recolouring_alone=dict(p95=round(float(np.percentile(gF[core], 95)), 2),
                                       p99=round(float(np.percentile(gF[core], 99)), 2),
                                       max=round(float(gF[core].max()), 2))),
        his_marks_original_then_rule=marks)
    (F.OUT / "recolour_front.json").write_text(json.dumps(rep, indent=1))
    np.savez_compressed(px.CACHE / "recolour_front.npz", A2=T["A2"].astype(np.float32),
                        factor=T["factor"].astype(np.float32), share=T["share"].astype(np.float32))
    print(json.dumps({k: rep[k] for k in ("share_of_his_front_by_photo", "factor_range", "zones_lab_original_then_rule",
                                          "broad_colour_change_dE_per_cm")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
