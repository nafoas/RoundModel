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
    """Coarse cells with no value take their neighbours' (a few rounds), so sampling never meets a hole."""
    a = a.copy()
    for _ in range(60):
        miss = ~np.isfinite(a).all(-1)
        if not miss.any():
            break
        for ch in range(a.shape[-1]):
            nm = px.neighbour_mean(a[..., ch])
            a[..., ch][miss] = nm[miss]
        a[~np.isfinite(a)] = np.nan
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


def broad_colours(keys):
    """Every photo's broad Fullbright colour on the coarse grid, and the coarse grid's points on his surface."""
    centre = np.asarray(px.his_box()["centre_cm"])
    r_model = np.load(px.CACHE / "optimized.npz")["r"]
    R, C = r_model.shape
    area = np.cos(np.radians(90 - (np.arange(R) + 0.5) * px.CELL_DEG))[:, None] * np.ones((R, C))
    rsum, rs = to_coarse(r_model[..., None], area)
    rc = np.where(rs > 0, rsum[..., 0] / np.maximum(rs, 1e-12), np.nan)
    Dc = coarse_dirs()
    P = centre + rc[..., None] * Dc
    have = np.isfinite(rc)
    G = gauss(P[have], BROAD_CM)
    broad = {}
    for k in keys:
        S = F.surface(k)
        m = S["m"]
        el = np.load(px.CACHE / ("l0_anchor_elements.npz" if k == "anchor" else f"l0_elements_{k}.npz"))["el"]
        fur = m["mask"] & (el == light.FUR) & (m["inner"] > light.EDGE_PX) & S["good"] & m["measured"]
        A = true_linear(k)
        seen_well = fur if k == "anchor" else fur & (S["cos"] >= SEEN_COS)   # the front: all of its own fur, as it
        val = np.where(seen_well[..., None], A, np.nan)                            # is what gets recoloured
        X, (v, c) = px.dense(S["X"], m["measured"] & S["good"], val, S["cos"])
        _, vv, _ = px.splat(X, centre, v, c)
        V, W = to_coarse(vv, area)
        num = G @ V[have].astype(np.float32)
        den = G @ W[have].astype(np.float32)
        b = np.full(V.shape, np.nan)
        b[have] = np.where(den[:, None] > 1e-3 * den.max(), num / np.maximum(den[:, None], 1e-12), np.nan)
        broad[k] = b
        print(f"  {k}: broad colour on {np.isfinite(b).all(-1).sum()} of {have.sum()} coarse cells", flush=True)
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


def main(argv) -> int:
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
