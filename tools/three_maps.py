"""Bnuy Anatomy Regularizer, step 1: three maps measured from his real photos before anything changes
(docs/REGULARIZER.md, suggestion 2). They are the targets every blend and fill is checked against.

1. His colour: his average colour (Fullbright: light taken out) over his white fur only (not his eye marks, eyes, ear
   insides or marks, nose, mouth or peets: his identity cells, IDENTITY in seam_optimizer, plus his ears' and photo
   10's peets' cells), and how it drifts gently over his body: his model's Fullbright colour per cell, white fur only,
   smoothed over his surface (COLOUR_SIGMA_CM), as a difference from the average.
2. His fur grain: which way the strands run in each small patch, from the photo that makes that patch (step 0b: the
   one that sees it most squarely). Measured in each photo's own picture, where its pixels are not copied into blocks:
   the strands' direction from the structure of its lightness at strand scale (a band-pass, GRAIN_BAND_PX, then the
   structure tensor over GRAIN_WIN_PX), on his fur only (its element map: FUR), where it sees him at cos >= GRAIN_COS;
   that direction in the picture is turned into a direction on his surface with the photo's own 3D points (along its
   pixel rows and columns), and stored per cell of his model as an angle from "round him" (0 deg) towards "up" (90),
   0-180 deg, with how clearly the strands run one way there (coherence, 0-1).
3. His detail: strand width and sharpness per part (each part is one photo), in that photo's own picture, on his fur
   seen squarely (cos >= DETAIL_COS): strand width from the ratio of the lightness's slope to its curvature (for
   strands a wavelength apart, sqrt(E|grad|^2 / E|lap|^2) = wavelength / 2 pi; a strand is half a wavelength), in mm
   on him from the photo's own pixel size there; sharpness as the share of that detail at the finest scale (the
   energy in the 0.5-1 px band over the 0.5-4 px band). The front photo's are his reference.
Measuring only: nothing of any photo is traced or cut out to make his shape, and nothing in his model changes.

Usage: python tools/three_maps.py -> .cache/three_maps.npz (the maps on his model's grid) and
data/scene/overlay/three_maps.json (the numbers).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

COLOUR_SIGMA_CM = 1.5       # his colour's drift: smoothed over about this much of his surface
GRAIN_BAND_PX = (0.7, 3.0)  # strands: lightness band-passed between these Gaussian widths (px) ...
GRAIN_WIN_PX = 5.0          # ... and their direction read over this window (px)
GRAIN_COS = 0.6             # only where the photo sees him at least this head-on
DETAIL_COS = 0.7
DETAIL_WIN_PX = 10.0        # strand width and sharpness read over windows this wide (px)
OUT_JSON = ROOT / "data/scene/overlay/three_maps.json"


def _smooth_sphere(val, w, sigma_cells):
    """Normalised Gaussian smoothing on his grid: `sigma_cells` up and down, wider round him near his top and bottom
    (each row by 1 / cos of its height), wrapping round his middle."""
    R, C = w.shape
    el = np.radians(90 - (np.arange(R) + 0.5) * 0.25)
    num = np.zeros_like(val); den = np.zeros_like(w)
    for i in range(R):
        s = min(sigma_cells / max(np.cos(el[i]), 0.05), C / 4)
        num[i] = ndi.gaussian_filter1d(val[i] * w[i][..., None] if val.ndim == 3 else val[i] * w[i], s, axis=0, mode="wrap")
        den[i] = ndi.gaussian_filter1d(w[i], s, mode="wrap")
    num = ndi.gaussian_filter1d(num, sigma_cells, axis=0, mode="nearest")
    den = ndi.gaussian_filter1d(den, sigma_cells, axis=0, mode="nearest")
    return num / np.maximum(den[..., None] if val.ndim == 3 else den, 1e-9), den


def colour_map(z, keepc):
    import seam_optimizer as so
    L = z["lab"].astype(float)
    own, r = z["own"], z["r"]
    ok = (own >= 0) & np.isfinite(r) & np.isfinite(L[..., 0])
    white = ok & ~so.identity_cells(L) & ~ndi.binary_dilation(keepc, iterations=3)
    mean = np.median(L[white], 0)
    rmed = float(np.nanmedian(r[ok]))
    sigma = COLOUR_SIGMA_CM / (rmed * np.radians(0.25))
    sm, den = _smooth_sphere(np.where(white[..., None], L, 0.0), white.astype(float), sigma)
    drift = np.where((den > 0.05)[..., None] & ok[..., None], sm - mean, np.nan)
    D = drift[np.isfinite(drift[..., 0])]
    from skimage import color
    srgb = np.clip(color.lab2rgb(mean[None, None])[0, 0] * 255, 0, 255)
    rep = dict(white_fur_cells=int(white.sum()), white_fur_share_of_him=round(float(white.sum() / ok.sum()), 3),
               average_lab=[round(float(x), 2) for x in mean], average_srgb=[int(round(x)) for x in srgb],
               drift_lab_p5_p95={c: [round(float(np.percentile(D[:, i], 5)), 2), round(float(np.percentile(D[:, i], 95)), 2)]
                                 for i, c in enumerate(("L", "a", "b"))},
               smoothed_over_cm=COLOUR_SIGMA_CM)
    # where on him: top of his head, his back, his sides, his chest, near his peets (by height and round)
    Dd = __import__("pixel_models").cell_dirs()
    up = Dd[..., 1]
    regions = {"top of his head and back (up > 0.6)": up > 0.6, "his middle (|up| < 0.3)": np.abs(up) < 0.3,
               "low on him, by his peets (up < -0.4)": up < -0.4}
    keys = [str(k) for k in z["keys"]]
    rep["by_photo_lab"] = {keys[k]: [round(float(x), 2) for x in np.median(L[white & (own == k)], 0)]
                           for k in range(len(keys)) if (white & (own == k)).sum() >= 1000}
    rep["by_height_lab"] = {k: [round(float(x), 2) for x in np.nanmedian(np.where(m[..., None], L, np.nan)[white], 0)]
                            for k, m in regions.items() if (m & white).any()}
    return dict(white=white, mean=mean, drift=drift.astype(np.float32)), rep


def grain_in_picture(rgb):
    """The strands' direction in a picture, per pixel: angle (radians, x right, y down) and coherence (0-1)."""
    rgb = np.asarray(rgb, float)
    Lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    a, b = GRAIN_BAND_PX                                       # the band's slope, by Gaussian derivatives (the same
    gx = ndi.gaussian_filter(Lum, a, order=(0, 1)) - ndi.gaussian_filter(Lum, b, order=(0, 1))   # in every direction,
    gy = ndi.gaussian_filter(Lum, a, order=(1, 0)) - ndi.gaussian_filter(Lum, b, order=(1, 0))   # unlike differences)
    Jxx = ndi.gaussian_filter(gx * gx, GRAIN_WIN_PX); Jyy = ndi.gaussian_filter(gy * gy, GRAIN_WIN_PX)
    Jxy = ndi.gaussian_filter(gx * gy, GRAIN_WIN_PX)
    lam_d = np.sqrt((Jxx - Jyy) ** 2 + 4 * Jxy ** 2)
    coh = lam_d / np.maximum(Jxx + Jyy, 1e-9)
    theta_g = 0.5 * np.arctan2(2 * Jxy, Jxx - Jyy)             # the strongest change of lightness ...
    return theta_g + np.pi / 2, coh                            # ... the strands run across it


def _grain_in_photo(key, box, centre):
    """The strands' direction in one photo's own picture, turned onto his surface, per pixel: cell (row, col), angle on
    his surface (radians, 0-pi, from round him towards up), coherence, and the weight (cos)."""
    import pixel_models as px
    import light
    m = px.load(key)
    pl = px.place(m, box)
    X = px.room(m, pl)
    theta, coh = grain_in_picture(m["rgb"])
    el_path = px.CACHE / f"l0_elements_{key}.npz" if key != "anchor" else px.CACHE / "l0_anchor_elements.npz"
    el = np.load(el_path)["el"]
    fur = np.isin(el, (light.FUR,))
    ok = m["seen"] & fur & (np.nan_to_num(m["cos"]) >= GRAIN_COS) & np.isfinite(X[..., 0])
    # the direction on his surface: along the picture's columns (x) and rows (y), from the photo's own 3D points
    dXx = np.gradient(X, axis=1); dXy = np.gradient(X, axis=0)
    yy, xx = np.nonzero(ok)
    t = np.cos(theta[yy, xx])[:, None] * dXx[yy, xx] + np.sin(theta[yy, xx])[:, None] * dXy[yy, xx]
    _, rr, cc = px.to_cells(X[yy, xx], centre)
    ri = np.clip(rr.astype(int), 0, 719); ci = cc.astype(int) % 1440
    Dd = px.cell_dirs()[ri, ci]
    e_up = np.array([0.0, 1.0, 0.0])
    e_round = np.cross(e_up, Dd); n_r = np.linalg.norm(e_round, axis=1, keepdims=True)
    e_round = e_round / np.maximum(n_r, 1e-9)
    e_upward = np.cross(Dd, e_round)
    ang = np.mod(np.arctan2((t * e_upward).sum(1), (t * e_round).sum(1)), np.pi)
    good = np.isfinite(ang) & (np.linalg.norm(t, axis=1) > 0)
    return ri[good], ci[good], ang[good], coh[yy, xx][good], np.nan_to_num(m["cos"])[yy, xx][good]


def grain_map(z, keys, box):
    import pixel_models as px
    R, C = z["own"].shape
    centre = np.asarray(z["centre"], float)
    best_c = np.zeros((R, C)); best_s = np.zeros((R, C)); best_w = np.zeros((R, C))
    rep = {}
    own = z["own"]
    per = {}
    for i, k in enumerate(keys):
        ri, ci, ang, coh, cosw = _grain_in_photo(k, box, centre)
        w_all = coh * cosw * (coh > 0.5)                          # for the check below: everywhere it sees him
        c_ = np.zeros((R, C)); s_ = np.zeros((R, C)); n_ = np.zeros((R, C))
        np.add.at(c_, (ri, ci), w_all * np.cos(2 * ang)); np.add.at(s_, (ri, ci), w_all * np.sin(2 * ang))
        np.add.at(n_, (ri, ci), w_all)
        per[k] = np.where(n_ > 0.5, 0.5 * np.arctan2(s_, c_), np.nan)
        # only in the part this photo makes (step 0b), where it has measured strands
        mine = own[ri, ci] == i
        ri, ci, ang, coh, cosw = ri[mine], ci[mine], ang[mine], coh[mine], cosw[mine]
        w = coh * cosw
        np.add.at(best_c, (ri, ci), w * np.cos(2 * ang)); np.add.at(best_s, (ri, ci), w * np.sin(2 * ang))
        np.add.at(best_w, (ri, ci), w)
        rep[k] = dict(pixels=int(len(ri)), median_coherence=round(float(np.median(coh)), 3) if len(coh) else None)
    # a little smoothing (about 1 mm), keeping it per part
    cs = ndi.gaussian_filter(best_c, 1.0); ss = ndi.gaussian_filter(best_s, 1.0); ws = ndi.gaussian_filter(best_w, 1.0)
    angle = np.degrees(0.5 * np.arctan2(ss, cs)) % 180.0
    coherence = np.hypot(cs, ss) / np.maximum(ws, 1e-9)
    have = (ws > 1e-3) & (own >= 0)
    angle = np.where(have, angle, np.nan).astype(np.float32); coherence = np.where(have, coherence, np.nan).astype(np.float32)
    agree = {}                     # check (rule 8): two photos that see the same patch, each measured on its own
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            m = np.isfinite(per[a]) & np.isfinite(per[b])
            if m.sum() < 500:
                continue
            d = np.degrees(np.abs(np.angle(np.exp(2j * (per[a][m] - per[b][m]))))) / 2
            agree[f"{a} & {b}"] = dict(cells=int(m.sum()), median_difference_deg=round(float(np.median(d)), 1),
                                       within_20_deg=round(float((d < 20).mean()), 2))
    rep_all = dict(cells_with_grain=int(have.sum()), share_of_him=round(float(have.sum() / max((own >= 0).sum(), 1)), 3),
                   by_photo=rep, two_photos_same_patch=agree,
                   note="angle on his surface: 0 = round him, 90 = up/down; coherence (the map's): how consistently the "
                        "strands' direction holds over about 1 mm (near 1 almost everywhere); how clearly the strands "
                        "show in each photo is that photo's median_coherence")
    return dict(angle=angle, coherence=coherence), rep_all


def _detail_in_photo(key):
    import pixel_models as px
    import light
    m = px.load(key)
    rgb = m["rgb"].astype(float)
    Lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    el_path = px.CACHE / f"l0_elements_{key}.npz" if key != "anchor" else px.CACHE / "l0_anchor_elements.npz"
    el = np.load(el_path)["el"]
    ok = m["seen"] & np.isin(el, (light.FUR,)) & (np.nan_to_num(m["cos"]) >= DETAIL_COS)
    ok = ndi.binary_erosion(ok, iterations=3)
    base = Lum - ndi.gaussian_filter(Lum, 4.0)                 # only the strand-scale detail (shading out)
    gy, gx = np.gradient(base)
    lap = ndi.laplace(base)
    W = DETAIL_WIN_PX
    eg = ndi.gaussian_filter(gx * gx + gy * gy, W); el2 = ndi.gaussian_filter(lap * lap, W)
    ell = np.sqrt(eg / np.maximum(el2, 1e-9))                 # px: wavelength / 2 pi
    width_px = np.pi * ell                                     # a strand: half a wavelength
    fine = ndi.gaussian_filter(Lum, 0.5) - ndi.gaussian_filter(Lum, 1.0)
    allb = ndi.gaussian_filter(Lum, 0.5) - ndi.gaussian_filter(Lum, 4.0)
    sharp = ndi.gaussian_filter(fine ** 2, W) / np.maximum(ndi.gaussian_filter(allb ** 2, W), 1e-9)
    # the photo's own pixel size on him (mm), from its 3D points in the room
    box = px.his_box()
    X = px.room(m, px.place(m, box))
    step = np.linalg.norm(np.gradient(X, axis=1), axis=-1)       # cm on his surface between neighbouring pixels
    mm_px = step * 10.0
    v = ok & np.isfinite(mm_px)
    if not v.any():
        return None
    w_mm = width_px[v] * mm_px[v]
    return dict(pixels=int(v.sum()), pixel_mm_median=round(float(np.median(mm_px[v])), 3),
                strand_width_px_median=round(float(np.median(width_px[v])), 2),
                strand_width_mm=dict(p25=round(float(np.percentile(w_mm, 25)), 3), median=round(float(np.median(w_mm)), 3),
                                     p75=round(float(np.percentile(w_mm, 75)), 3)),
                sharpness_finest_share=dict(p25=round(float(np.percentile(sharp[v], 25)), 3),
                                            median=round(float(np.median(sharp[v])), 3),
                                            p75=round(float(np.percentile(sharp[v], 75)), 3)))


def detail_map(keys, own):
    rep = {}
    for i, k in enumerate(keys):
        if not (own == i).any():
            continue
        rep[k] = _detail_in_photo(k)
        print(f"  detail {k}: {rep[k]}", flush=True)
    return rep


def main(argv=()) -> int:
    import pixel_models as px
    z = np.load(px.CACHE / "optimized.npz")
    w = np.load(px.CACHE / "who_makes_what.npz")
    g = np.load(px.CACHE / "placed_grids.npz")
    keys = [str(k) for k in z["keys"]]
    keepc = w["ears"] | (g["peets_10"] if "peets_10" in g.files else False)
    cmap, rep_c = colour_map(z, keepc)
    print(f"  colour: {rep_c}", flush=True)
    box = px.his_box()
    gmap, rep_g = grain_map(z, keys, box)
    print(f"  grain: {rep_g}", flush=True)
    rep_d = detail_map(keys, z["own"])
    np.savez_compressed(px.CACHE / "three_maps.npz", white=cmap["white"], colour_mean_lab=cmap["mean"],
                        colour_drift_lab=cmap["drift"], grain_angle_deg=gmap["angle"], grain_coherence=gmap["coherence"])
    doc = dict(about=__doc__.split("\n\n")[0], status="first pass, not yet verified by the owner",
               photos_used="the front photo and every by_angle photo that makes a part of him (data/photos/index.json); "
                           "expressions never",
               settings=dict(colour_sigma_cm=COLOUR_SIGMA_CM, grain_band_px=GRAIN_BAND_PX, grain_win_px=GRAIN_WIN_PX,
                             grain_cos=GRAIN_COS, detail_cos=DETAIL_COS, detail_win_px=DETAIL_WIN_PX),
               colour=rep_c, grain=rep_g, detail=rep_d)
    OUT_JSON.write_text(json.dumps(doc, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
