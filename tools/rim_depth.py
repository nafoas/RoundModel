"""The front photo's edge-on rim, laid onto the parts beside it along its own lines of sight (step 0b part 4, overnight
2026-12-25; a judgment call under the owner's overnight go-ahead, NIGHT.log #2; REGULARIZER suggestion 5: "its pixels
may move along their own lines of sight (the front view cannot change), to lay its stretched streaks along his sides
better").

Why (step 0b part 4, `docs/REGULARIZER.md`): most of the folds and curls left after step 0b part 2 are drawn by the
front photo itself, at its rim, where it sees him edge-on (cos < 0.5). Its depth there is a guess (one front view
cannot see how far back a grazing pixel lies), and its outermost pixels sit at the depth of the pixels 4 px inside
them (`pixel_models.fill_edge`), a flat lip. Near the joins they stand outside the surface of the part beside them:
by photo 09 (his top) 11 mm in the middle, 30 mm at the 90th percentile; 04 5.5 mm, 10 3.5 mm, 03 2.5 mm, 07 0.5 mm.
Seen from behind or above, the lip shows its inside; where the parts meet it, the join folds.

What: every front-photo pixel keeps its place in the front picture and its colour; only its distance from the front
camera changes, along its own line of sight (so from the front camera the model is the photo, pixel for pixel: the
master check). The new distances are a separate file, applied when the front photo is loaded (pixel_models.load).
The front photo and its approved depth file are not changed.

How:
  - which pixels: those the front photo sees edge-on (its own cos below EDGE_COS, fully below FULL_COS) and its
    outermost OUTLINE_PX pixels (the lip), only where it meets another part (within JOIN_CELLS, fading out over
    JOIN_FADE_CELLS); never within KEEP_CLEAR_CELLS of his ears or photo 10's peets (Sensitive Bnuy Areas, kept
    exactly), fading in beyond that;
  - where to: along its own line of sight, within WINDOW_CM either way, to the nearest place where it lies on the
    surface of the part beside it (that photo's whole surface as placed and bent by step 0b, tools/meet_parts.py);
    where the line of sight misses that surface (the front photo sees him wider there: its outline is the reliable
    measure of his width), to where it passes closest. Beside two parts, their answers are blended by how near each
    part is (SOFT_CELLS), so the rim does not step where two parts meet;
  - smoothed over the front picture (SIGMA_PX), and faded to nothing where the front photo sees him head-on, so its
    trusted surface is unchanged and nothing steps.
Measuring only: no photo is traced or cut out to make his shape.

Usage: python tools/rim_depth.py [--apply] -> data/scene/overlay/rim_depth.npz (factor: new distance / old, 1
elsewhere; applied: 0 or 1) and rim_depth.json (the numbers). Then the step 0b chain again: seam_optimizer.py
--reuse-a --placed-only, who_makes_what.py, meet_parts.py, seam_optimizer.py --reuse-a.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

OUT = ROOT / "data/scene/overlay/rim_depth.npz"
EDGE_COS = 0.5          # the front photo sees a pixel edge-on below this (as meet_parts.FRONT_HEAD_ON) ...
FULL_COS = 0.3          # ... and the slide is full below this, fading to nothing at EDGE_COS
OUTLINE_PX = 6          # his outermost pixels in the front picture: the lip (fill_edge's 4 px and 2 more)
KEEP_CLEAR_CELLS = 12   # his ears and photo 10's peets: not touched within this many cells (about 4 mm) ...
KEEP_FADE_CELLS = 12    # ... and fading in over this many more
WINDOW_CM = 3.0         # a pixel slides at most this far along its line of sight ...
AWAY_ONLY = True        # ... and only away from the front camera: at his outline his surface turns to face sideways,
                        # so its outermost pixels lie deeper, never nearer (trial A, both ways: the lip tipped
                        # further forward, more of his inside showed from every side, and he came out 3.6 mm
                        # narrower)
STEP_CM = 0.02          # searched in 0.2 mm steps
SOFT_CELLS = 10.0       # beside two parts, each one's answer weighted by how near it is (Gaussian, cells)
SIGMA_PX = 6.0          # the slide smoothed over the front picture (pixels)
KEEP_MARGIN_CM = 0.05   # and never deeper than 0.5 mm in front of any point of his ears or photo 10's peets drawn at
                        # the same front pixel (those are copied unchanged into every build, so the master check
                        # holds: trial A, without this, slid one front pixel 8.8 mm deeper along a grazing line
                        # of sight behind 09's points at his ear's base, and the finer layer's check failed by it)
JOIN_CELLS = 16         # only where the front photo meets another part: within this many cells of it (as
                        # meet_parts.BAND, about 5.6 mm), where the lip and the folds are ...
JOIN_FADE_CELLS = 16    # ... fading out over this many more; deeper inside the front photo's edge-on band its
                        # surface is left as it is (the other photos' whole surfaces there are not reconciled)


def _neighbour_surfaces(keys, g, mb):
    """Each other photo's whole surface on the grid, as placed and bent by step 0b (bend plus hand-over)."""
    import meet_parts as mp
    R = {}
    for i, k in enumerate(keys):
        if i == 0 or f"r_{k}" not in g.files:
            continue
        rk = g[f"r_{k}"].astype(float)
        if f"bend_{k}" in mb.files:
            rk = rk + np.nan_to_num(mp.at_cells(mb[f"bend_{k}"], rk.shape))
        if f"hand_{k}" in mb.files:
            rk = rk + np.nan_to_num(mb[f"hand_{k}"])
        R[i] = rk
    return R


def _search(C0, u, t0, Rk, centre):
    """Along each line of sight (from C0, direction u, now at distance t0): the nearest place within WINDOW_CM where it
    lies on the surface Rk (distance from his centre per cell), else where it passes closest. Returns (shift cm,
    gap cm (0 where it meets), found)."""
    import pixel_models as px
    ts = np.arange(0.0 if AWAY_ONLY else -WINDOW_CM, WINDOW_CM + 1e-9, STEP_CM)
    n = len(t0)
    shift = np.full(n, np.nan); gap = np.full(n, np.nan); meets = np.zeros(n, bool)
    R_, C_ = Rk.shape
    for s0 in range(0, n, 8000):
        sl = slice(s0, min(s0 + 8000, n))
        P = C0 + (t0[sl, None] + ts[None, :])[..., None] * u[sl, None, :]
        rho, rr, cc = px.to_cells(P.reshape(-1, 3), centre)
        rk = Rk[np.clip(rr.astype(int), 0, R_ - 1), cc.astype(int) % C_].reshape(-1, len(ts))
        dr = rho.reshape(-1, len(ts)) - rk
        fin = np.isfinite(dr)
        sgn = np.sign(np.where(fin, dr, np.nan))
        cross = fin[:, :-1] & fin[:, 1:] & (sgn[:, :-1] != sgn[:, 1:])
        tc = np.where(cross, np.abs(0.5 * (ts[:-1] + ts[1:])), np.inf)
        j = np.argmin(tc, 1)
        has = np.isfinite(tc[np.arange(len(j)), j])
        a = np.where(fin, np.abs(dr), np.inf)
        jm = np.argmin(a, 1)
        anyf = fin.any(1)
        # the crossing: interpolated between the two samples
        d0 = dr[np.arange(len(j)), j]; d1 = dr[np.arange(len(j)), np.minimum(j + 1, len(ts) - 1)]
        tcross = ts[j] + STEP_CM * np.clip(d0 / np.where(d0 - d1 == 0, 1e-12, d0 - d1), 0, 1)
        shift[sl] = np.where(has, tcross, np.where(anyf, ts[jm], np.nan))
        gap[sl] = np.where(has, 0.0, np.where(anyf, a[np.arange(len(jm)), jm], np.nan))
        meets[sl] = has
    return shift, gap, meets


def _kept_limit(master, pl, keepc, centre):
    """Per front pixel: the camera depth of the nearest point of his ears or photo 10's peets drawn there (coarse and
    fine, as every build copies them: .cache/step0b_before*.npz), inf where none."""
    import pixel_models as px
    import fine_surface as fs
    H, W = master["mask"].shape
    proj = px.camera_of(master, pl)
    zmin = np.full(H * W, np.inf)
    Xs = []
    bc = np.load(px.CACHE / "step0b_before.npz")
    D = px.cell_dirs()
    m = keepc & (bc["own"] >= 0) & np.isfinite(bc["r"])
    Xs.append(np.asarray(centre) + bc["r"][m][:, None] * D[m])
    bf = np.load(px.CACHE / "step0b_before_fine.npz")
    F = int(bf["F"])
    kf = np.repeat(np.repeat(keepc, F, 0), F, 1) & bf["keep"]
    rows, cols = np.nonzero(kf)
    Xs.append(np.asarray(centre) + bf["r"][rows, cols, None].astype(np.float64) * fs.dirs_of(rows, cols))
    for X in Xs:
        u, v, z = proj(X)
        ui = np.floor(np.nan_to_num(u, nan=-1)).astype(int); vi = np.floor(np.nan_to_num(v, nan=-1)).astype(int)
        ok = (ui >= 0) & (ui < W) & (vi >= 0) & (vi < H) & (z > 0)
        np.minimum.at(zmin, vi[ok] * W + ui[ok], z[ok])
    return zmin.reshape(H, W), proj


def compute(verbose=True):
    import pixel_models as px
    import meet_parts as mp
    g = np.load(px.CACHE / "placed_grids.npz")
    mb = np.load(px.CACHE / "meet_bends.npz")
    w = np.load(px.CACHE / "who_makes_what.npz")
    keys = [str(k) for k in w["keys"]]
    lab = w["own"]
    centre = np.asarray(g["centre"], float)
    master = px.load("anchor", rim_depth=False)
    pl = px.anchor_placement(master)
    X = px.room(master, pl)
    seen = master["seen"]
    H, W = seen.shape
    C0 = np.asarray(pl["shift"], float)                     # the front camera in the room
    cosp = np.nan_to_num(master["cos"])
    a_cos = np.clip((EDGE_COS - cosp) / (EDGE_COS - FULL_COS), 0.0, 1.0)
    a_out = (master["inner"] <= OUTLINE_PX).astype(float)
    alpha = np.where(seen, np.maximum(a_cos, a_out), 0.0)
    # his ears and photo 10's peets: kept exactly, clear of them, fading in
    keep = w["ears"] | g["peets_10"]
    d_keep = mp._dist_to(keep, KEEP_CLEAR_CELLS + KEEP_FADE_CELLS + 2)
    yy, xx = np.nonzero(seen)
    _, rr, cc = px.to_cells(X[yy, xx], centre)
    ri = np.clip(rr.astype(int), 0, lab.shape[0] - 1); ci = cc.astype(int) % lab.shape[1]
    beta = np.clip((d_keep[ri, ci] - KEEP_CLEAR_CELLS) / KEEP_FADE_CELLS, 0.0, 1.0)
    d_join = mp._dist_to((lab > 0), JOIN_CELLS + JOIN_FADE_CELLS + 2)   # cells from another part
    beta = beta * np.clip((JOIN_CELLS + JOIN_FADE_CELLS - d_join[ri, ci]) / JOIN_FADE_CELLS, 0.0, 1.0)
    a_px = alpha[yy, xx] * beta
    todo = a_px > 0
    if verbose:
        print(f"  front pixels {seen.sum()}, to slide {todo.sum()} (edge-on or outline, clear of his ears and peets)",
              flush=True)
    # the parts beside it, softly: per part, distance (cells) from the pixel's cell to that part
    R = _neighbour_surfaces(keys, g, mb)
    parts = [i for i in R if (lab == i).any()]
    D = {i: mp._dist_to(lab == i, 400) for i in parts}
    dmin = np.min(np.stack([D[i][ri[todo], ci[todo]] for i in parts]), 0)
    Xt = X[yy[todo], xx[todo]]
    ray = Xt - C0
    t0 = np.linalg.norm(ray, axis=1)
    u = ray / t0[:, None]
    num = np.zeros(todo.sum()); den = np.zeros(todo.sum())
    met = np.zeros(todo.sum()); gap_w = np.zeros(todo.sum())
    rep_parts = {}
    for i in parts:
        di = D[i][ri[todo], ci[todo]]
        wi = np.exp(-0.5 * ((di - dmin) / SOFT_CELLS) ** 2) * (di - dmin <= 3 * SOFT_CELLS)
        sel = np.nonzero(wi > 1e-3)[0]
        if not len(sel):
            continue
        sh, gp, ok = _search(C0, u[sel], t0[sel], R[i], centre)
        good = np.isfinite(sh)
        s_ = sel[good]
        num[s_] += wi[s_] * sh[good]; den[s_] += wi[s_]
        met[s_] += wi[s_] * ok[good]; gap_w[s_] += wi[s_] * gp[good]
        main = (wi[sel] > 0.5) & good
        if main.any():
            rep_parts[keys[i]] = dict(pixels=int(main.sum()),
                                      slide_mm={p: round(float(np.percentile(sh[main] * 10, p)), 1) for p in (10, 50, 90)},
                                      meets_its_surface_pct=round(100 * float(ok[main].mean()), 1),
                                      gap_left_mm_where_it_misses={p: round(float(np.percentile(gp[main & ~ok] * 10, p)), 1)
                                                                   for p in (50, 90)} if (main & ~ok).any() else None)
    have = den > 0
    s = np.where(have, num / np.maximum(den, 1e-12), 0.0)
    # smoothed over the front picture (normalised: only pixels with an answer count), faded by alpha
    S_img = np.zeros((H, W)); Wt = np.zeros((H, W))
    S_img[yy[todo][have], xx[todo][have]] = s[have]; Wt[yy[todo][have], xx[todo][have]] = 1.0
    sm = ndi.gaussian_filter(S_img, SIGMA_PX) / np.maximum(ndi.gaussian_filter(Wt, SIGMA_PX), 1e-6)
    sm = np.where(ndi.gaussian_filter(Wt, SIGMA_PX) > 1e-3, sm, 0.0)
    A = np.zeros((H, W)); A[yy, xx] = a_px
    slide = np.where(seen, A * sm, 0.0)
    dist = np.linalg.norm(X - C0, axis=-1)
    factor = np.where(seen & np.isfinite(dist), (dist + slide) / np.maximum(dist, 1e-9), 1.0)
    # never behind his ears' or photo 10's peets' points at the same front pixel (camera depth scales with the factor)
    zlim, proj = _kept_limit(master, pl, keep, centre)
    z0 = np.full((H, W), np.nan)
    z0[yy, xx] = proj(X[yy, xx])[2]
    cap = np.where(np.isfinite(zlim) & np.isfinite(z0), np.maximum(1.0, (zlim - KEEP_MARGIN_CM) / np.maximum(z0, 1e-9)), np.inf)
    capped = seen & (factor > cap)
    factor = np.where(capped, np.maximum(np.minimum(factor, cap), 1.0 if AWAY_ONLY else 0.0), factor).astype(np.float32)
    slide = np.where(seen, (factor - 1.0) * dist, 0.0)
    sl = slide[seen & (A > 0)] * 10
    report = dict(front_pixels=int(seen.sum()), slid_pixels=int((np.abs(slide) > 1e-4).sum()),
                  slide_mm={p: round(float(np.percentile(sl, p)), 1) for p in (5, 25, 50, 75, 95)} if sl.size else {},
                  slide_mm_most=round(float(np.abs(sl).max()), 1) if sl.size else 0.0,
                  meets_a_surface_pct=round(100 * float((met[have] / den[have]).mean()), 1) if have.any() else 0.0,
                  by_part=rep_parts,
                  ears_and_peets_pixels_moved=int(((beta == 0) & (np.abs(slide[yy, xx]) > 1e-6)).sum()),
                  held_in_front_of_ears_or_peets_pixels=int(capped.sum()))
    if verbose:
        print(f"  {report}", flush=True)
    return factor, report


def main(argv=()) -> int:
    factor, report = compute()
    applied = "--apply" in argv
    np.savez_compressed(OUT, factor=factor, applied=np.int8(applied))
    doc = dict(about=__doc__.split("\n\n")[0], applied=applied,
               status="first pass, not yet verified by the owner (overnight judgment call, NIGHT.log #2)",
               settings=dict(keep_margin_cm=KEEP_MARGIN_CM, away_only=AWAY_ONLY, join_cells=JOIN_CELLS, join_fade_cells=JOIN_FADE_CELLS, edge_cos=EDGE_COS, full_cos=FULL_COS, outline_px=OUTLINE_PX, keep_clear_cells=KEEP_CLEAR_CELLS,
                             keep_fade_cells=KEEP_FADE_CELLS, window_cm=WINDOW_CM, soft_cells=SOFT_CELLS, sigma_px=SIGMA_PX),
               report=report)
    OUT.with_suffix(".json").write_text(json.dumps(doc, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
