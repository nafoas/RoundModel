"""The seam optimizer: step 4 of the owner's method (2026-12-04; docs/MORE_PHOTOS.md §0).

Owner: the overlay "will make odd gaps ... the solution is to ... make all the areas that connect together and have
the odd gaps and boundaries ... be fed into an algorithm ... such that it can move pixels around from where two
images overlap. It is scored higher the less seam, and more cohesiveness there is." Agreed (2026-12-04): a
deterministic step-by-step optimizer, not a genetic one, with these guards:
- only the LOWER-ranked side of a seam moves; the anchor never moves;
- his identity parts (eyes and marks, ears, peets, nose, mouth: his dark, grey, cream and pink pixels) move only as
  a whole, never smudged or recoloured;
- moving far or changing colour costs score (else blurring or erasing his markings would "win": rule 8);
- whiskers and wisps stay out until last (they are not in any photo's pixels of him).
Two stages, photo by photo in rank order (pixel_models.PHOTOS), each against everything ranked above it:
A. ONE SMALL MOVE PER PHOTO: a turn, a shift, one scale and a white balance (a gain per colour channel: black
   stays black), fitted where the photo overlaps the higher-ranked ones near its seams: its distance from the box
   centre and its colour against theirs (robust least squares), each change paying a cost for its size
   (1 unit at: 5 deg, 1 cm, 5% scale, 5% gain). Rigid: every part of the photo, his identity parts included,
   moves together.
B. A GENTLE BLEND ON THE LOWER SIDE: what is left at each seam (distance and colour, smoothed along the seam) is
   spread into the lower-ranked photo's own area as smoothly as possible (a harmonic field), fading to nothing
   10 deg (about 1.4 cm) from the seam. Only fur against fur is blended (a mark, an eye, an ear or a peet on either
   side is never used, or it would be smeared into his fur: the first run did exactly that), and only up to twice
   the expected disagreement (13 mm); a bigger leftover is a real difference (his pose, his ears) and is flagged,
   not blended. His identity parts are never recoloured and keep one shift each.
Scored: the jump across seams (mm, colour dE) against the jump between neighbours with the same master; and how
far everything moved. Measuring and placing only: no photo is traced.

Usage: python tools/seam_optimizer.py [--reuse-a | --pictures]
       -> data/scene/overlay/optimized.json + docs/images/overlay/optimized_*.png (--reuse-a: stage A's moves from
          .cache/, as computed last time; it is deterministic)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy import sparse
from scipy.optimize import least_squares
from scipy.sparse.linalg import spsolve
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pixel_models as px  # noqa: E402

# How far two photos' surfaces are expected to disagree (MORE_PHOTOS §7: each photo's depth wobbles 0.0807 eye
# spacings toward its camera; two photos: sqrt 2 times that; his eye spacing 5.76 cm): 0.66 cm.
SIGMA_R_CM = float(np.sqrt(2) * 0.0807 * 5.765)
SIGMA_DE = 5.0                    # colour: dE 5 (a clearly visible difference)
COST_AT = dict(turn_deg=5.0, shift_cm=1.0, scale=0.05, gain=0.05)     # the size of change that costs 1
NEAR_SEAM_DEG = 10.0              # stage A compares the overlap within 10 deg of the photo's own area
FADE_DEG = 10.0                   # stage B fades to nothing 10 deg into the lower-ranked photo's area
SMOOTH_SEAM_CELLS = dict(r=6, colour=12)    # the leftover at a seam, smoothed along it (cells; colour: texture out)
MAX_SAMPLES = 40000
IDENTITY = dict(L_below=55.0, C_above=14.0, grow_cells=2)   # his marks, eyes, grey / cream peets, pink nose / ears


def lab(rgb):
    from skimage import color
    return color.rgb2lab(np.clip(rgb / 255.0, 0, 1))


def move(X, q, centre):
    """Stage A's move: turn (rotation vector, rad), shift (cm), log-scale, about the box centre."""
    R = Rotation.from_rotvec(q[:3]).as_matrix()
    return centre + np.exp(q[6]) * (X - centre) @ R.T + q[3:6]


def prior(q):
    return np.r_[q[:3] / np.radians(COST_AT["turn_deg"]), q[3:6] / COST_AT["shift_cm"], q[6] / COST_AT["scale"],
                 (q[7:10] - 1) / COST_AT["gain"]]


class Lookup:
    """Bilinear look-up on the grid (columns wrap round him), NaN-aware."""

    def __init__(self, a, smooth=0.0):
        valid = np.isfinite(a if a.ndim == 2 else a[..., 0]).astype(float)
        v = np.nan_to_num(a)
        if smooth:
            w = ndi.gaussian_filter(valid, smooth, mode=("nearest", "wrap"))
            if v.ndim == 2:
                v = ndi.gaussian_filter(v * valid, smooth, mode=("nearest", "wrap")) / np.maximum(w, 1e-9)
            else:
                v = np.stack([ndi.gaussian_filter(v[..., c] * valid, smooth, mode=("nearest", "wrap"))
                              for c in range(v.shape[-1])], -1) / np.maximum(w, 1e-9)[..., None]
        self.v = np.concatenate([v[:, -2:], v, v[:, :2]], 1)
        self.w = np.concatenate([valid[:, -2:], valid, valid[:, :2]], 1)

    def __call__(self, row, col):
        coords = np.stack([row - 0.5, col - 0.5 + 2])
        ok = ndi.map_coordinates(self.w, coords, order=1, mode="nearest") > 0.99
        if self.v.ndim == 2:
            return ndi.map_coordinates(self.v, coords, order=1, mode="nearest"), ok
        return np.stack([ndi.map_coordinates(self.v[..., c], coords, order=1, mode="nearest")
                         for c in range(self.v.shape[-1])], -1), ok


def fit_move(X, rgb, ref_r, ref_lab, centre, smooth_steps=(4.0, 1.0)):
    """Stage A for one photo: its sampled points X (room) and colours against the higher-ranked surface."""
    q = np.r_[np.zeros(7), np.ones(3)]
    n = len(X)
    for sm in smooth_steps:                                       # coarse first (wide pull), then fine
        Lr, Lc = Lookup(ref_r, sm), Lookup(ref_lab, sm)

        def res(q):
            Y = move(X, q, centre)
            r, row, col = px.to_cells(Y, centre)
            rr, ok = Lr(row, col)
            cc, ok2 = Lc(row, col)
            ok &= ok2
            c = lab(rgb * q[7:10])
            dr = np.where(ok, (r - rr) / SIGMA_R_CM, 0.0)
            dc = np.where(ok[:, None], (c - cc) / SIGMA_DE, 0.0)
            z = np.r_[dr, dc.ravel()]
            robust = np.sign(z) * np.sqrt(2 * (np.sqrt(1 + z * z) - 1))   # soft-L1 on the data only
            return np.r_[robust / np.sqrt(n), prior(q)]                   # mean data cost + the cost of moving

        q = least_squares(res, q, diff_step=5e-3, max_nfev=200).x
    return q


def cost_parts(X, rgb, q, ref_r, ref_lab, centre):
    Lr, Lc = Lookup(ref_r), Lookup(ref_lab)
    Y = move(X, q, centre)
    r, row, col = px.to_cells(Y, centre)
    rr, ok = Lr(row, col); cc, ok2 = Lc(row, col); ok &= ok2
    c = lab(rgb * q[7:10])
    return dict(overlap_points=int(ok.sum()),
                median_distance_mm=round(float(np.median(np.abs(r - rr)[ok])) * 10, 2),
                median_colour_dE=round(float(np.median(np.linalg.norm(c - cc, axis=1)[ok])), 2))


def describe(q):
    return dict(turn_deg=round(float(np.degrees(np.linalg.norm(q[:3]))), 2),
                shift_mm=round(float(np.linalg.norm(q[3:6])) * 10, 1),
                scale_change_pct=round(float(np.expm1(q[6])) * 100, 2),
                white_balance_gain=[round(float(g), 4) for g in q[7:10]],
                cost=round(float(np.sum(prior(q) ** 2)), 3))


# ---------------------------------------------------------------------------------------------- stage A
def stage_a(models, placements, box):
    centre = np.asarray(box["centre_cm"])
    keys = list(models)
    grids, moves, report = {}, {}, {}
    for k in keys:
        m, pl = models[k], placements[k]
        Xg = px.room(m, pl)
        if k == "anchor":                                         # never moves
            q = np.r_[np.zeros(7), np.ones(3)]
        else:
            done = list(grids)
            ref = ref_composite(done, grids)
            r_k, _, cos_k, _ = splat_photo(Xg, m, centre)
            own = px.owners(done + [k], np.stack([grids[j][0] for j in done] + [r_k]),
                            np.stack([grids[j][2] for j in done] + [cos_k]))
            mine = own == len(done)
            near = ndi.distance_transform_edt(~mine) <= NEAR_SEAM_DEG / px.CELL_DEG
            zone = near & ~mine & np.isfinite(ref[0]) & np.isfinite(r_k)
            X, rgb = samples(Xg, m, zone, centre)
            before = cost_parts(X, rgb, np.r_[np.zeros(7), np.ones(3)], ref[0], ref[2], centre)
            q = fit_move(X, rgb, ref[0], ref[2], centre)
            after = cost_parts(X, rgb, q, ref[0], ref[2], centre)
            report[k] = dict(compared_against=done, before=before, after=after, move=describe(q))
            print(f"  A {k}: {describe(q)}  overlap {before['median_distance_mm']} -> {after['median_distance_mm']} mm,"
                  f" dE {before['median_colour_dE']} -> {after['median_colour_dE']}", flush=True)
        moves[k] = q
        grids[k] = splat_photo(move(Xg.reshape(-1, 3), q, centre).reshape(Xg.shape), m, centre,
                               gain=q[7:10])
    return grids, moves, report


def splat_photo(Xg, m, centre, gain=None):
    """A photo on the grid: (distance, colour, how head-on, sticking out: its ears / peets out of his outline)."""
    rgb = m["rgb"].astype(float) * (1 if gain is None else gain)
    vals = np.dstack([rgb, m["sticking_out"].astype(float)])
    X, (c, cos) = px.dense(Xg, m["seen"], vals, m["cos"])
    r, c, k = px.splat(X, centre, c, cos)
    return r, c[..., :3], k, c[..., 3]


def samples(Xg, m, zone, centre):
    X = Xg[m["seen"]]
    rgb = m["rgb"][m["seen"]].astype(float)
    _, row, col = px.to_cells(X, centre)
    R, C = zone.shape
    keep = zone[np.clip(row.astype(int), 0, R - 1), np.clip(col.astype(int), 0, C - 1)]
    idx = np.flatnonzero(keep)
    idx = idx[:: max(1, len(idx) // MAX_SAMPLES)]
    return X[idx], rgb[idx]


def ref_composite(keys, grids):
    r = np.stack([grids[k][0] for k in keys]); rgb = np.stack([grids[k][1] for k in keys])
    cos = np.stack([grids[k][2] for k in keys])
    own = px.owners(keys, r, cos)
    rr, cc = px.composite(own, r, rgb)
    return rr, cc, lab_grid(cc), own


def lab_grid(cc):
    out = np.full(cc.shape, np.nan)
    ok = np.isfinite(cc[..., 0])
    out[ok] = lab(cc[ok])
    return out


# ---------------------------------------------------------------------------------------------- stage B
def identity_cells(L, sticking_out=None):
    """His identity pixels on the grid: dark (eyes, hotot marks, grey peet), colourful (pink nose and ears, cream
    peet), and whatever sticks out of his outline in that photo (ears, peets), grown by 2 cells."""
    C = np.hypot(L[..., 1], L[..., 2])
    ident = np.isfinite(L[..., 0]) & ((L[..., 0] < IDENTITY["L_below"]) | (C > IDENTITY["C_above"]))
    if sticking_out is not None:
        ident |= np.nan_to_num(sticking_out) > 0.5
    return ndi.binary_dilation(ident, iterations=IDENTITY["grow_cells"])


def stage_b(keys, grids):
    """The harmonic blend. Returns corrected per-cell radius and Lab colour of the composite, the owner map, and
    what moved."""
    r = np.stack([grids[k][0] for k in keys]).astype(float)
    rgb = np.stack([grids[k][1] for k in keys]).astype(float)
    cos = np.stack([grids[k][2] for k in keys])
    out_flag = np.stack([grids[k][3] if len(grids[k]) > 3 else np.zeros(r.shape[1:]) for k in keys])
    own = px.owners(keys, r, cos)
    Lk = np.stack([lab_grid(rgb[i]) for i in range(len(keys))])
    fur = np.stack([~identity_cells(Lk[i], out_flag[i]) & np.isfinite(r[i]) for i in range(len(keys))])
    tol = 2 * SIGMA_R_CM                                          # beyond this: a real difference, not a seam
    rr, _ = px.composite(own, r, rgb)
    LL = np.full(own.shape + (3,), np.nan)
    for i in range(len(keys)):
        LL[own == i] = Lk[i][own == i]
    dR = np.zeros(own.shape); dL = np.zeros(own.shape + (3,))
    el = np.radians(90 - (np.arange(own.shape[0]) + 0.5) * px.CELL_DEG)
    wh = 1.0 / np.maximum(np.cos(el), 0.1) ** 2                   # horizontal neighbours are closer on the sphere
    report = {}
    for i, k in enumerate(keys):
        if k == "anchor":
            continue
        mine = own == i
        if not mine.any():
            continue
        higher = (own >= 0) & (own < i)                           # earlier in rank order: these never move for k
        seam = mine & shifted_any(higher)
        if not seam.any():
            continue
        # the leftover at each seam cell: the higher photo's surface (as corrected) minus k's
        # The leftover at each seam cell: the higher photo's surface (as corrected) minus k's. Only fur against fur
        # (never a mark, an eye, an ear or a peet on either side, so none is smeared into his fur), and only up to
        # the tolerance (twice the expected disagreement); bigger: a real difference (his pose, his ears), flagged.
        tgt_r = np.full(own.shape, np.nan); tgt_L = np.full(own.shape + (3,), np.nan)
        too_big = np.zeros(own.shape, bool)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            q_own = shift(own, dy, dx, -1)
            q_r = shift(rr + dR, dy, dx, np.nan); q_L = shift(LL + dL, dy, dx, np.nan)
            for j in range(i):
                sel = seam & (q_own == j) & np.isnan(tgt_r) & ~too_big
                if not sel.any():
                    continue
                q_dR = shift(dR, dy, dx, 0.0); q_dL = shift(dL, dy, dx, 0.0)
                j_here = fur[j]                                   # j sees this cell itself, as fur
                q_fur = shift(fur[j], dy, dx, False)              # else: j's neighbouring cell, if fur
                rj = np.where(j_here, r[j] + q_dR, np.where(q_fur, q_r, np.nan))
                Lj = np.where(j_here[..., None], Lk[j] + q_dL, np.where(q_fur[..., None], q_L, np.nan))
                d_r = rj - r[i]
                ok = sel & fur[i] & np.isfinite(d_r)
                big = ok & (np.abs(d_r) > tol)
                too_big |= big
                ok &= ~big
                tgt_r[ok] = d_r[ok]
                tgt_L[ok] = (Lj - Lk[i])[ok]
        fixed = seam & np.isfinite(tgt_r)
        b_r = smooth_on(fixed, tgt_r, SMOOTH_SEAM_CELLS["r"])
        b_L = np.stack([smooth_on(fixed, tgt_L[..., c], SMOOTH_SEAM_CELLS["colour"]) for c in range(3)], -1)
        dist = ndi.distance_transform_edt(~seam)
        fade = FADE_DEG / px.CELL_DEG
        free = mine & ~fixed & (dist < fade)
        f_r = harmonic(free, fixed, b_r, mine, wh)
        f_L = np.stack([harmonic(free, fixed, b_L[..., c], mine, wh) for c in range(3)], -1)
        ident = identity_cells(Lk[i], out_flag[i]) & mine
        f_L[ident] = 0.0                                          # never recoloured
        lab_, n = ndi.label(ident)
        if n:
            means = ndi.mean(f_r, lab_, np.arange(1, n + 1))
            f_r[ident] = means[lab_[ident] - 1]                   # each identity part keeps one shift
        dR[mine] = f_r[mine]; dL[mine] = f_L[mine]
        moved = np.abs(f_r[mine]) * 10
        recol = np.linalg.norm(f_L[mine], axis=-1)
        report[k] = dict(seam_cells=int(seam.sum()), seam_cells_blended=int(fixed.sum()),
                         seam_cells_too_different_flagged=int(too_big.sum()),
                         cells_changed=int((moved > 0.01).sum()),
                         distance_moved_mm=dict(median=round(float(np.median(moved[moved > 0.01])), 2) if (moved > 0.01).any() else 0,
                                                max=round(float(moved.max()), 2)),
                         colour_changed_dE=dict(median=round(float(np.median(recol[recol > 0.01])), 2) if (recol > 0.01).any() else 0,
                                                max=round(float(recol.max()), 2)),
                         identity_cells=int(ident.sum()))
        print(f"  B {k}: {report[k]}", flush=True)
    return own, rr + dR, LL + dL, dR, dL, report


def shift(a, dy, dx, fill):
    """a shifted so that out[p] = a[p + (dy, dx)]; columns wrap, rows filled with `fill`."""
    out = np.roll(a, -dx, 1)
    if dy:
        out = np.roll(out, -dy, 0)
        if dy > 0:
            out[-dy:] = fill
        else:
            out[:-dy] = fill
    return out


def shifted_any(mask):
    out = np.zeros_like(mask)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        out |= shift(mask, dy, dx, False)
    return out


def smooth_on(where, values, sigma):
    """Values on the seam cells, smoothed along the seam (normalised Gaussian over seam cells only)."""
    ok = where & np.isfinite(values)
    v = ndi.gaussian_filter(np.where(ok, values, 0.0), sigma, mode=("nearest", "wrap"))
    w = ndi.gaussian_filter(ok.astype(float), sigma, mode=("nearest", "wrap"))
    return np.where(where, v / np.maximum(w, 1e-9), np.nan)


def harmonic(free, fixed, values, region, wh):
    """The smoothest field on `free` cells: equal to `values` on `fixed` cells, zero at the fade's edge (cells of
    the region that are neither), unconstrained where the region ends (other photos' areas, gaps)."""
    out = np.zeros(free.shape)
    out[fixed] = np.nan_to_num(values[fixed])
    idx = -np.ones(free.shape, int)
    idx[free] = np.arange(free.sum())
    n = int(free.sum())
    if n == 0:
        return out
    rows, cols, vals = [], [], []
    rhs = np.zeros(n)
    diag = np.zeros(n)
    fr, fc = np.nonzero(free)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr = fr + dy; nc = (fc + dx) % free.shape[1]
        inside = (nr >= 0) & (nr < free.shape[0])
        nr_c = np.clip(nr, 0, free.shape[0] - 1)
        w = np.where(dx != 0, wh[fr], 1.0) * inside * region[nr_c, nc]   # only neighbours inside k's own area
        diag += w
        nb_free = inside & free[nr_c, nc]
        rows.append(idx[fr, fc][nb_free]); cols.append(idx[nr_c, nc][nb_free]); vals.append(-w[nb_free])
        known = inside & ~free[nr_c, nc]
        rhs += np.where(known, w * out[nr_c, nc], 0.0)            # fixed seam values, or 0 at the fade's edge
    A = sparse.csr_matrix((np.concatenate(vals + [diag + 1e-9]),
                           (np.concatenate(rows + [np.arange(n)]), np.concatenate(cols + [np.arange(n)]))),
                          shape=(n, n))
    out[free] = spsolve(A.tocsc(), rhs)
    return out


# ---------------------------------------------------------------------------------------------- run
def seam_score(own, rr, LL):
    from skimage import color
    cc = np.full(LL.shape, np.nan)
    ok = np.isfinite(LL[..., 0])
    cc[ok] = color.lab2rgb(LL[ok]) * 255
    return px.seams(own, rr, cc)[0]


def main(argv) -> int:
    box = px.his_box()
    keys = list(px.PHOTOS)
    models, placements = {}, {}
    for k in keys:
        models[k] = px.load(k)
        placements[k] = px.anchor_placement(models[k]) if k == "anchor" else px.fit_to_box(models[k], box)
    centre = np.asarray(box["centre_cm"])
    rough = {k: splat_photo(px.room(models[k], placements[k]), models[k], centre) for k in keys}
    r0 = ref_composite(keys, rough)
    score0 = seam_score(r0[3], r0[0], r0[2])
    cache = px.CACHE / "stage_a_moves.json"
    if "--reuse-a" in argv and cache.exists():                   # stage A is deterministic: reuse its moves
        saved = json.loads(cache.read_text())
        moves = {k: np.array(v) for k, v in saved["moves"].items()}
        rep_a = saved["report"]
        grids = {k: splat_photo(move(px.room(models[k], placements[k]).reshape(-1, 3), moves[k], centre)
                                .reshape(models[k]["P"].shape), models[k], centre, gain=moves[k][7:10]) for k in keys}
    else:
        grids, moves, rep_a = stage_a(models, placements, box)
        cache.write_text(json.dumps(dict(moves={k: v.tolist() for k, v in moves.items()}, report=rep_a)))
    ra = ref_composite(keys, grids)
    score_a = seam_score(ra[3], ra[0], ra[2])
    own, rB, LB, dR, dL, rep_b = stage_b(keys, grids)
    score_b = seam_score(own, rB, LB)
    doc = dict(
        about="The seam optimizer (owner's method step 4, 2026-12-04): stage A one small move per photo, stage B a "
              "gentle blend on the lower-ranked side of each seam. Deterministic.",
        status="first pass, not yet verified",
        photos_used={k: px.PHOTOS[k]["path"] for k in keys}, held_out=px.HELD_OUT,
        settings=dict(sigma_distance_cm=round(SIGMA_R_CM, 3), sigma_colour_dE=SIGMA_DE, cost_of_one_unit=COST_AT,
                      near_seam_deg=NEAR_SEAM_DEG, fade_deg=FADE_DEG, identity=IDENTITY),
        seams=dict(rough_placement=score0, after_stage_A=score_a, after_stage_B=score_b),
        stage_A=rep_a, stage_B=rep_b)
    (px.OUT / "optimized.json").write_text(json.dumps(doc, indent=1))
    np.savez_compressed(px.CACHE / "optimized.npz", keys=np.array(keys), own=own, r=rB, lab=LB, dR=dR, dL=dL,
                        r_rough=r0[0], lab_rough=r0[2], own_rough=r0[3], centre=centre)
    pictures(keys, centre, r0, (own, rB, LB))
    seam_pictures()
    print(json.dumps(doc["seams"], indent=1))
    return 0


def pictures(keys, centre, rough, final):
    from PIL import Image, ImageDraw
    from skimage import color
    D = px.cell_dirs()
    rows = []
    for name, (own, rr, LL) in (("rough placement", (rough[3], rough[0], rough[2])), ("optimized", final)):
        have = (own >= 0) & np.isfinite(rr) & np.isfinite(LL[..., 0])
        pts = centre + rr[have][:, None] * D[have]
        col = (np.clip(color.lab2rgb(LL[have]), 0, 1) * 255).astype(np.uint8)
        tiles = []
        for vname, v in px.VIEWS.items():
            im = Image.fromarray(px.view_render(pts, col, v, centre=centre)).resize((390, 390), Image.LANCZOS)
            ImageDraw.Draw(im).text((6, 4), f"{vname} ({name})", fill=(0, 0, 0))
            tiles.append(im)
        row = Image.new("RGB", (6 * 394, 394), "white")
        for i, t in enumerate(tiles):
            row.paste(t, (i * 394, 0))
        rows.append(row)
        if name == "optimized":                                   # full size, for zoomed checks
            for vname in ("front", "his left", "his right", "back"):
                Image.fromarray(px.view_render(pts, col, px.VIEWS[vname], px_per_cm=48, centre=centre)).save(
                    px.IMG / f"optimized_{vname.replace(' ', '_')}_full.png")
    sheet = Image.new("RGB", (6 * 394, 2 * 394), "white")
    sheet.paste(rows[0], (0, 0)); sheet.paste(rows[1], (0, 394))
    sheet.save(px.IMG / "optimized_before_after.png")


def seam_pictures(path=None):
    """Rule 6: the optimized surface at full size with every seam outlined on top (a thin line in the colour of the
    lower-ranked photo), each side view, plus zoomed crops where the seams are densest."""
    from PIL import Image, ImageDraw
    from skimage import color
    z = np.load(path or px.CACHE / "optimized.npz")
    keys, own, rr, LL, centre = list(z["keys"]), z["own"], z["r"], z["lab"], z["centre"]
    D = px.cell_dirs()
    have = (own >= 0) & np.isfinite(rr) & np.isfinite(LL[..., 0])
    pts = centre + rr[have][:, None] * D[have]
    col = (np.clip(color.lab2rgb(LL[have]), 0, 1) * 255).astype(np.uint8)
    pal = np.array([px.COLOURS[k] for k in keys], np.uint8)
    tag = np.stack([own[have] % 256, np.ones(have.sum()), np.zeros(have.sum())], -1).astype(np.uint8)
    crops = []
    for vname in ("front", "his left", "back", "his right", "top", "underneath"):
        v = px.VIEWS[vname]
        img = px.view_render(pts, col, v, px_per_cm=48, centre=centre)
        idx = px.view_render(pts, tag, v, px_per_cm=48, centre=centre).astype(int)
        blank = idx[..., 1] != 1                                  # no point of him here
        o = np.where(blank, -1, idx[..., 0])
        edge = np.zeros(o.shape, bool); lower = np.full(o.shape, -1)
        for dy, dx in ((0, 1), (1, 0)):
            a = o[:o.shape[0] - dy, :o.shape[1] - dx]; b = o[dy:, dx:]
            e = (a != b) & (a >= 0) & (b >= 0)
            edge[:o.shape[0] - dy, :o.shape[1] - dx] |= e
            lower[:o.shape[0] - dy, :o.shape[1] - dx][e] = np.maximum(a, b)[e]
        out = img.copy(); out[edge] = pal[lower[edge]]
        Image.fromarray(out).save(px.IMG / f"optimized_{vname.replace(' ', '_')}_seams.png")
        dens = ndi.uniform_filter(edge.astype(float), 160)
        dens[:80] = dens[-80:] = 0; dens[:, :80] = dens[:, -80:] = 0
        for _ in range(2):                                        # the two places with the most seam
            y, x = np.unravel_index(np.argmax(dens), dens.shape)
            tile = Image.fromarray(np.hstack([img[y - 80:y + 80, x - 80:x + 80], out[y - 80:y + 80, x - 80:x + 80]]))
            ImageDraw.Draw(tile).text((4, 2), vname, fill=(0, 0, 0))
            crops.append(tile.resize((640, 320), Image.NEAREST))
            dens[max(0, y - 200):y + 200, max(0, x - 200):x + 200] = 0
    sheet = Image.new("RGB", (2 * 644, 6 * 324), "white")
    for i, t in enumerate(crops):
        sheet.paste(t, ((i % 2) * 644, (i // 2) * 324))
    sheet.save(px.IMG / "optimized_seam_crops.png")


if __name__ == "__main__":
    if "--pictures" in sys.argv:                                  # redraw every picture from the saved result
        z = np.load(px.CACHE / "optimized.npz")
        pictures(list(z["keys"]), z["centre"], (z["r_rough"], None, z["lab_rough"], z["own_rough"]),
                 (z["own"], z["r"], z["lab"]))
        seam_pictures()
        raise SystemExit(0)
    raise SystemExit(main(sys.argv[1:]))
