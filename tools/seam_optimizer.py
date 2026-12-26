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
          .cache/, as computed last time; it is deterministic, but stale once any photo's colours or placement
          change: run it without --reuse-a then)
       Step 0b, one photo per part (in his model tentatively, owner 2026-12-25): the build needs, in order,
       `--placed-only` (every photo as placed, fitted to the front photo only -> .cache/placed_grids.npz, then stop),
       tools/who_makes_what.py and tools/meet_parts.py. --by-rank: the build as before step 0b.
       Also the other photos at one pixel size, the front photo's (Bnuy Anatomy Regularizer step 0, tools/
          fine_surface.py; in his model tentatively, owner 2026-12-24) -> .cache/optimized_fine.npz; his side
          pictures are drawn from it. --no-fine: as before (the build's grid only)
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
# Measured 2026-12-03 on three shots counted as one moment; the owner said on 2026-12-15 that one of them (01_front)
# is another moment. The anchor and 18 alone: 0.1131 (tolerance 18 mm). Kept at 0.0807 until the owner says whether
# 18 is the anchor's moment (data/scene/his_variation.json, DECISIONS "The anchor and 01_front are different moments").
SIGMA_R_CM = float(np.sqrt(2) * 0.0807 * 5.765)
SIGMA_DE = 5.0                    # colour: dE 5 (a clearly visible difference)
COST_AT = dict(turn_deg=5.0, shift_cm=1.0, scale=0.05, gain=0.05)     # the size of change that costs 1
NEAR_SEAM_DEG = 10.0              # stage A compares the overlap within 10 deg of the photo's own area
FADE_DEG = 10.0                   # stage B fades to nothing 10 deg into the lower-ranked photo's area
SMOOTH_SEAM_CELLS = dict(r=6, colour=12)    # the leftover at a seam, smoothed along it (cells; colour: texture out)
MAX_SAMPLES = 40000
# His body, bent gently (docs/MORE_PHOTOS.md section 3, step 3; owner 2026-12-22: "Build the plan's way"): only the
# photos lined up by his face (their camera from his face, tools/lineup.py) get a bend, after their stage A move.
BEND_HEAD_ON = 0.5                # agreement asked only where both see him at least this head-on (cos), as lineup.py
BELLY_DY = -0.5                  # belly trial: his underside, cells more than 30 degrees below level from his middle
BEND_LENGTH_CM = 3.0              # how gently: the bend changes over about this much of his surface (his head is ~6)
BEND_STEP_PX = 6                  # the bend is solved on every 6th pixel and spread smoothly between them
BEND_MAX_CM = 4.0                 # farther apart than this is not the same surface (an ear against his head): not used
IDENTITY = dict(L_below=55.0, C_above=14.0, grow_cells=2)   # his marks, eyes, grey / cream peets, pink nose / ears
# The owner's changes to stage A's moves, applied after stage A (its own moves stay in the cache as moves_stage_a).
# Each entry keeps this share of stage A's shift along one axis of his room (0 x his left, 1 y up, 2 z forward).
# Owner 2026-12-25, "Apply 05 halfway" (REGULARIZER step 6): stage A shifted photo 05 7.9 mm backward on the fewest
# points of any photo; half of that shift is kept (05 about 4 mm forward of stage A's place). Undo: delete the entry.
OWNER_MOVES = {"05": dict(axis=2, keep=0.5)}


def lab(rgb):
    from skimage import color
    return color.rgb2lab(np.clip(rgb / 255.0, 0, 1))


def move(X, q, centre):
    """Stage A's move: turn (rotation vector, rad), shift (cm), log-scale, about the box centre."""
    R = Rotation.from_rotvec(q[:3]).as_matrix()
    return centre + np.exp(q[6]) * (X - centre) @ R.T + q[3:6]


def owner_moves(raw, changes=None):
    """Stage A's moves with the owner's changes (OWNER_MOVES): each listed photo keeps `keep` of its shift along
    `axis`; every other number, and every other photo, exactly as stage A left it. Returns new arrays."""
    changes = OWNER_MOVES if changes is None else changes
    out = {k: np.array(v, float) for k, v in raw.items()}
    for k, c in changes.items():
        if k in out:
            out[k][3 + int(c["axis"])] *= float(c["keep"])
    return out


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
    grids, moves, report, bends = {}, {}, {}, {}
    to_bend = set(px.lineup_moves())                              # the photos lined up by his face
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
        Xq = move(Xg.reshape(-1, 3), q, centre).reshape(Xg.shape)
        if k in to_bend:
            done = [j for j in grids]
            ref = ref_composite(done, grids)
            d, rep_b = bend_body(Xq, m, ref[0], owner_cos(done, grids), centre)
            bends[k] = d.astype(np.float32)
            Xq = bent(Xq, d, centre)
            report[k]["body_bend"] = rep_b
            print(f"  bend {k}: {rep_b}", flush=True)
        grids[k] = splat_photo(Xq, m, centre, gain=q[7:10])
    return grids, moves, report, bends


def owner_cos(keys, grids):
    """How head-on the photo that owns each cell saw it (the composite's own head-on-ness)."""
    r = np.stack([grids[k][0] for k in keys]); cos = np.stack([grids[k][2] for k in keys])
    own = px.owners(keys, r, cos)
    c = np.take_along_axis(np.nan_to_num(cos), np.clip(own, 0, None)[None], 0)[0]
    return np.where(own >= 0, c, np.nan)


def bend_body(Xg, m, ref_r, ref_cos, centre):
    """The gentlest bend of a photo's body that makes it agree with the photos placed before it (the plan's step 3):
    one distance in or out along each pixel's direction from his centre, as smooth as it can be (least change from
    one place to the next over BEND_LENGTH_CM) while matching, where both see him head-on, the distance the photos
    placed before give there. Where nothing placed before sees him, the bend carries on smoothly from where they do.
    Returns (H, W) cm (NaN off him) and a report. Ears and peets out of his outline are not asked to agree (thin;
    they go with the body)."""
    H, W = m["seen"].shape
    r, row, col = px.to_cells(Xg, centre)
    R, C = ref_r.shape
    ri = np.clip(np.round(np.nan_to_num(row)).astype(int), 0, R - 1)
    ci = np.clip(np.round(np.nan_to_num(col)).astype(int), 0, C - 1)
    rr, rc = ref_r[ri, ci], ref_cos[ri, ci]
    e = rr - r
    data = m["seen"] & np.isfinite(e) & (m["cos"] > BEND_HEAD_ON) & (rc > BEND_HEAD_ON) & (np.abs(e) < BEND_MAX_CM) \
        & ~m["sticking_out"]
    S = BEND_STEP_PX
    on = ndi.binary_dilation(m["seen"], iterations=S) & np.isfinite(Xg).all(-1)
    gy, gx = np.arange(0, H + S, S), np.arange(0, W + S, S)
    nodes = np.zeros((len(gy), len(gx)), bool)
    yy, xx = np.nonzero(on)
    nodes[yy // S, xx // S] = True
    nodes[np.minimum(yy // S + 1, len(gy) - 1), xx // S] = True
    nodes[yy // S, np.minimum(xx // S + 1, len(gx) - 1)] = True
    nodes[np.minimum(yy // S + 1, len(gy) - 1), np.minimum(xx // S + 1, len(gx) - 1)] = True
    idx = -np.ones(nodes.shape, int); idx[nodes] = np.arange(nodes.sum()); n = int(nodes.sum())
    # each node's data: the mean disagreement of the pixels next to it, weighted by how many there are
    dy, dx = np.nonzero(data)
    fy, fx = dy / S, dx / S
    y0, x0 = np.floor(fy).astype(int), np.floor(fx).astype(int)
    ty, tx = fy - y0, fx - x0
    num = np.zeros(n); den = np.zeros(n)
    for oy, ox, w in ((0, 0, (1 - ty) * (1 - tx)), (1, 0, ty * (1 - tx)), (0, 1, (1 - ty) * tx), (1, 1, ty * tx)):
        j = idx[y0 + oy, x0 + ox]
        np.add.at(num, j, w * e[dy, dx]); np.add.at(den, j, w)
    wd = np.minimum(den / (S * S), 1.0)
    ebar = np.where(den > 0, num / np.maximum(den, 1e-12), 0.0)
    # how far apart neighbouring nodes are on him (cm): the photo's own scale
    both = (m["seen"][S:, :] & m["seen"][:-S, :])[::S]
    step = np.nanmedian(np.linalg.norm(Xg[S:, :] - Xg[:-S, :], axis=-1)[::S][both])
    lam = (BEND_LENGTH_CM / step) ** 2
    rows_, cols_ = [], []
    for a, b in ((idx[:, :-1], idx[:, 1:]), (idx[:-1, :], idx[1:, :])):
        ok = (a >= 0) & (b >= 0)
        rows_.append(a[ok]); cols_.append(b[ok])
    i_, j_ = np.concatenate(rows_), np.concatenate(cols_)
    deg = np.bincount(i_, minlength=n) + np.bincount(j_, minlength=n)
    L = sparse.coo_matrix((np.r_[-np.ones(len(i_)), -np.ones(len(i_))], (np.r_[i_, j_], np.r_[j_, i_])), shape=(n, n))
    A = sparse.diags(wd + 1e-6 + lam * deg) + lam * L
    d_nodes = spsolve(A.tocsc(), wd * ebar)
    grid = np.full(nodes.shape, np.nan); grid[nodes] = d_nodes
    # spread to every pixel, bilinear between the nodes
    yy, xx = np.mgrid[0:H, 0:W]
    fy, fx = yy / S, xx / S
    y0, x0 = np.floor(fy).astype(int), np.floor(fx).astype(int)
    ty, tx = fy - y0, fx - x0
    g = np.nan_to_num(grid)
    has = nodes.astype(float)
    num = sum(w * g[y0 + oy, x0 + ox] * has[y0 + oy, x0 + ox]
              for oy, ox, w in ((0, 0, (1 - ty) * (1 - tx)), (1, 0, ty * (1 - tx)), (0, 1, (1 - ty) * tx), (1, 1, ty * tx)))
    den = sum(w * has[y0 + oy, x0 + ox]
              for oy, ox, w in ((0, 0, (1 - ty) * (1 - tx)), (1, 0, ty * (1 - tx)), (0, 1, (1 - ty) * tx), (1, 1, ty * tx)))
    d = np.where(m["seen"] & (den > 0), num / np.maximum(den, 1e-12), np.nan)
    after = e - d
    rep = dict(pixels_compared=int(data.sum()), share_of_its_pixels_compared=round(float(data.sum() / m["seen"].sum()), 3),
               disagreement_mm_median=dict(before=round(float(np.median(np.abs(e[data]))) * 10, 2) if data.any() else None,
                                           after=round(float(np.median(np.abs(after[data]))) * 10, 2) if data.any() else None),
               bend_mm=dict(median=round(float(np.nanmedian(np.abs(d))) * 10, 2),
                            p95=round(float(np.nanpercentile(np.abs(d), 95)) * 10, 2),
                            max=round(float(np.nanmax(np.abs(d))) * 10, 2)),
               node_step_cm=round(float(step), 3))
    return d, rep


def bent(Xg, d, centre):
    """A photo's points with its body's bend: each moved in or out along its direction from his centre."""
    if d is None:
        return Xg
    u = Xg - centre
    u = u / np.maximum(np.linalg.norm(u, axis=-1, keepdims=True), 1e-12)
    return Xg + np.nan_to_num(d)[..., None] * u


def splat_photo(Xg, m, centre, gain=None):
    """A photo on the grid: (distance, colour, how head-on, sticking out: its ears / peets out of his outline)."""
    rgb = np.asarray(m.get("colour", m["rgb"]), float) * (1 if gain is None else gain)   # the master: no white in it
    vals = np.dstack([rgb, m["sticking_out"].astype(float)])
    X, (c, cos) = px.dense(Xg, m["seen"], vals, m["cos"])
    r, c, k = px.splat(X, centre, c, cos)
    return r, c[..., :3], k, c[..., 3]


def samples(Xg, m, zone, centre):
    X = Xg[m["seen"]]
    rgb = np.asarray(m.get("colour", m["rgb"]), float)[m["seen"]]
    _, row, col = px.to_cells(X, centre)
    R, C = zone.shape
    keep = zone[np.clip(row.astype(int), 0, R - 1), np.clip(col.astype(int), 0, C - 1)]
    idx = np.flatnonzero(keep)
    idx = idx[:: max(1, len(idx) // MAX_SAMPLES)]
    return X[idx], rgb[idx]


PART_MAP = None    # step 0b (owner, 2026-12-24, "One photo per part, no ranks"; in his model tentatively, 2026-12-25):
                   # (map, ears kept empty) from tools/who_makes_what.py; None: by rank (--by-rank, --placed-only)


def owners_of(keys, r, cos):
    """Per cell the one photo that makes it. By rank (pixel_models.owners) with --by-rank. Step 0b: the front
    photo keeps every cell it has; elsewhere the map's photo where it has a surface there, else the photo that sees
    the spot most squarely (no ranks); cells of his ears that are empty now stay empty."""
    if PART_MAP is None:
        return px.owners(keys, r, cos)
    lab, keep_empty = PART_MAP
    have = np.isfinite(r)
    ok = (lab >= 0) & np.take_along_axis(have, np.clip(lab, 0, None)[None], 0)[0]
    alt = np.where(have.any(0), np.argmax(np.where(have, np.nan_to_num(cos, nan=0.0), -np.inf), 0), -1)
    out = np.where(ok, lab, alt)
    out = np.where(have[0], 0, out)
    return np.where(keep_empty & ~have[0], -1, out)


def ref_composite(keys, grids):
    r = np.stack([grids[k][0] for k in keys]); rgb = np.stack([grids[k][1] for k in keys])
    cos = np.stack([grids[k][2] for k in keys])
    own = owners_of(keys, r, cos)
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
    own = owners_of(keys, r, cos)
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
def bend_grid(Xg, m, d, centre):
    """A photo's body bend on the grid of directions from his centre (cm, + out): the mean bend of its pixels in each
    cell, and every other cell given its nearest cell's bend (the bend is smooth, and carries on past its edge)."""
    R, C = px.grid_shape()
    ok = m["seen"] & np.isfinite(d) & np.all(np.isfinite(Xg), axis=-1)
    _, row, col = px.to_cells(Xg[ok], centre)
    ri = np.clip(np.round(row).astype(int), 0, R - 1); ci = np.clip(np.round(col).astype(int), 0, C - 1) % C
    s = np.zeros((R, C)); n = np.zeros((R, C))
    np.add.at(s, (ri, ci), d[ok]); np.add.at(n, (ri, ci), 1)
    g = np.where(n > 0, s / np.maximum(n, 1), np.nan)
    if not np.isfinite(g).any():
        return np.zeros((R, C))
    idx = ndi.distance_transform_edt(~np.isfinite(g), return_distances=False, return_indices=True)
    return g[idx[0], idx[1]]


def unbent_test(test, g, centre):
    """A photo's outline test that follows its body bend: a room point is taken back along its direction from his
    centre by the bend there, to where it was before the bend, and tested from the photo's own camera there."""
    R, C = g.shape
    c = np.asarray(centre)

    def t(X):
        r, row, col = px.to_cells(X, c)
        ri = np.clip(np.round(np.nan_to_num(row)).astype(int), 0, R - 1)
        ci = np.clip(np.round(np.nan_to_num(col)).astype(int), 0, C - 1) % C
        u = (X - c) / np.maximum(r, 1e-12)[:, None]
        return test(c + np.maximum(r - g[ri, ci], 0.0)[:, None] * u)
    return t


EAR_SOURCES = {"ear_right": ("anchor", "03"), "ear_left": ("anchor", "07")}
"""Owner, 2026-12-23: "Sensitive Bnuy Areas should have as few masters as possible to avoid mangling them. Leave the
parts of his ears governed by the anchor image entirely untouched, as always, but then do an audit and see the fewest
possible number of camera angles that can flesh out his little ears." Audit (docs/DECISIONS.md, 2026-12-23): the front
photo sees the inside of both ears; the one side photo that sees each ear whole and head-on (03 his right side, 07
his left) adds most of the rest (90% and 81% of the ear in the build). Photos from behind or above only spread the ear
wider; 08's and 04's ears are depth streaks along their own line of sight."""


def ear_pixels(k, model, placement, centre):
    """Photo k's ear pixels as {his side: (H, W) bool} (tools/parts.py: its ear elements, their rim included)."""
    import parts
    X = px.room(model, placement)
    return {e["name"]: e["sel"] & model["seen"] for e in parts.ears(parts.elements(k), model["mask"], X, centre)}


def fewest_for_ears(keys, models, placements, centre, sources=EAR_SOURCES):
    """Each ear only from its sources: every other photo's ear pixels are left out (they supply nothing there; its
    outline is kept). Changes `models` in place (a copy of each model it changes). Returns {photo: {side: pixels}} of
    the ears kept, and a report."""
    kept, report = {}, {}
    for k in keys:
        if k == "anchor":
            continue
        for side, sel in ear_pixels(k, models[k], placements[k], centre).items():
            if k in sources.get(side, ()):
                kept.setdefault(k, {})[side] = sel
                report[f"{k} {side}"] = f"kept ({int(sel.sum())} pixels)"
            else:
                models[k] = dict(models[k])
                models[k]["seen"] = models[k]["seen"] & ~sel
                report[f"{k} {side}"] = f"left out ({int(sel.sum())} pixels)"
    return kept, report


def ear_cells(kept, models, placements, moves, centre, grow=2, Xs=None):
    """The grid cells of each kept side-photo ear (after its move, or where `Xs` puts it): there only the front photo
    (and the floor) may limit it, not the photos whose ears were left out."""
    R, C = px.grid_shape()
    out = {}
    for k, ears in kept.items():
        X = Xs[k] if Xs and k in Xs else \
            move(px.room(models[k], placements[k]).reshape(-1, 3), moves[k], centre).reshape(models[k]["P"].shape)
        g = np.zeros((R, C), bool)
        for sel in ears.values():
            ok = sel & np.all(np.isfinite(X), axis=-1)
            _, row, col = px.to_cells(X[ok], centre)
            g[np.clip(np.round(row).astype(int), 0, R - 1), np.round(col).astype(int) % C] = True
        out[k] = ndi.binary_dilation(g, iterations=grow)
    return out


def conform_all(keys, models, placements, moves, grids, centre, bends=None, free=None, keep_on=None, front_only=False):
    """Each lower photo conformed to every photo ranked above it (owner, 2026-12-07: "only make the one next to it
    conform to it"): seen from each higher photo's camera it must stay inside his outline there, and for the master
    also behind his surface; and above the floor. Photos of equal rank do not limit each other. A higher photo whose
    body was bent (MORE_PHOTOS section 3) is tested with its outline bent the same way. `keep_on`: cells where a
    photo is never left out, only laid onto the limit (the belly trial: photo 10 on his underside). `front_only`
    ("One photo per part, no ranks", owner 2026-12-24): only the front photo (and the floor) limits the others."""
    ranks = {k: (0 if k == "anchor" else 1) if front_only else px.PHOTOS[k]["rank"] for k in keys}
    bends = bends or {}
    limits, tests, report = {}, {}, {}
    for j in keys:
        if not any(ranks[k] > ranks[j] for k in keys):
            continue
        proj = px.camera_of(models[j], placements[j], None if j == "anchor" else moves[j], centre)
        tests[j] = px.inside_test(models[j], proj, behind_surface=(j == "anchor"))
        if j != "anchor" and bends.get(j) is not None:
            Xq = move(px.room(models[j], placements[j]).reshape(-1, 3), moves[j], centre).reshape(models[j]["P"].shape)
            tests[j] = unbent_test(tests[j], bend_grid(Xq, models[j], bends[j], centre), centre)
        limits[j] = px.limit_grid(tests[j], centre)
        print(f"  limit from {j}: median {np.median(limits[j]):.2f} cm", flush=True)
    dy = px.cell_dirs()[..., 1]
    floor = np.where(dy < -1e-9, centre[1] / np.maximum(-dy, 1e-9), px.REACH_CM)
    out = dict(grids)
    lim_of = {}
    for k in keys:
        if k == "anchor":
            continue
        lim = np.minimum.reduce([limits[j] for j in keys if ranks[j] < ranks[k]] + [floor])
        if free and k in free:                                    # its ear: only the front photo limits it
            lim = np.where(free[k], np.minimum(limits["anchor"], floor), lim)
        lim_of[k] = lim
        r, g, c, f = grids[k]
        r2, pull, drop = px.conform(r, lim)
        laid = np.zeros(r.shape, bool)
        if keep_on and k in keep_on:                              # owner 2026-12-24: "Just use model 10 for his belly"
            laid = drop & keep_on[k]
            r2 = np.where(laid, lim, r2); pull = pull | laid; drop = drop & ~laid
        g2, c2, f2 = g.copy(), c.copy(), f.copy()
        g2[drop] = np.nan; c2[drop] = np.nan; f2[drop] = np.nan
        out[k] = (r2, g2, c2, f2)
        seen = np.isfinite(r)
        higher_sees = np.any([np.isfinite(grids[j][0]) for j in keys if ranks[j] < ranks[k]], axis=0)
        report[k] = dict(cells_seen=int(seen.sum()), pulled_in=int(pull.sum()), left_out=int(drop.sum()),
                         left_out_where_no_higher_photo_sees=int((drop & ~higher_sees).sum()),
                         pulled_in_mm_median=round(float(np.median((r - lim)[pull])) * 10, 2) if pull.any() else 0,
                         **({"laid_onto_his_outline_not_left_out": int(laid.sum())} if laid.any() else {}))
        print(f"  conform {k}: {report[k]}", flush=True)
    return out, lim_of, tests, report


def guard(keys, own, rr, tests, centre, step=0.01, reach=0.2, free=None, front_only=False):
    """The exact check, point by point: the limits are traced in 0.5 mm steps, and between two steps a point can fall
    in a neighbouring pixel of a higher photo, of another depth (first run: one point of 08 showed 0.5 mm in front of
    the master's surface, one pixel). Each final point of a lower photo is tested against every photo ranked above
    it and the floor; a point that fails moves in along its own line, 0.1 mm at a time, up to 2 mm; else left out.
    `front_only` (step 0b trial, "One photo per part, no ranks"): every other photo tested against the front photo."""
    ranks = {k: (0 if k == "anchor" else 1) if front_only else px.PHOTOS[k]["rank"] for k in keys}
    D = px.cell_dirs()
    out = rr.copy()
    report = {}
    for i, k in enumerate(keys):
        higher = [tests[j] for j in keys if ranks[j] < ranks[k] and j in tests]
        m = (own == i) & np.isfinite(out)
        if not higher or not m.any():
            continue
        idx = np.argwhere(m)
        d = D[m]
        r = out[m]
        f_all = free[k][m] if free and k in free else np.zeros(len(r), bool)
        front = [tests["anchor"]] if "anchor" in tests else []

        def ok_all(X, f):                                         # in its kept ear: only the front photo
            a = np.all([t(X) for t in higher], axis=0)
            if not f.any():
                return a
            b = np.all([t(X) for t in front], axis=0) if front else np.ones(len(X), bool)
            return np.where(f, b, a)
        bad = ~ok_all(np.asarray(centre) + r[:, None] * d, f_all)
        failed = int(bad.sum())
        moved = np.zeros(len(r), bool)
        for n in range(1, int(round(reach / step)) + 1):
            if not bad.any():
                break
            rt = r[bad] - n * step
            good = ok_all(np.asarray(centre) + rt[:, None] * d[bad], f_all[bad])
            b = np.flatnonzero(bad)[good]
            r[b] = rt[good]; moved[b] = True; bad[b] = False
        r[bad] = np.nan
        out[idx[:, 0], idx[:, 1]] = r
        report[k] = dict(points_failing_exact_check=failed, moved_in=int(moved.sum()), left_out=int(bad.sum()))
    print(f"  exact check: {report}", flush=True)
    return out, report


def unfloat(keys, grids, rounds=3):
    """Nothing may float (owner, 2026-12-07: "any anatomy must connect to any other anatomy"): a piece not joined to
    the master's part of him is left out of the photo it came from, and the next photo that sees that spot gets it."""
    grids = dict(grids)
    report = {k: 0 for k in keys if k != "anchor"}
    for _ in range(rounds):
        rr_, _, _, own = ref_composite(keys, grids)
        fl = px.floating(own, rr_)
        if not fl.any():
            break
        for i, k in enumerate(keys):
            m = fl & (own == i)
            if k == "anchor" or not m.any():
                continue
            r, g, c, f = grids[k]
            r, g, c, f = r.copy(), g.copy(), c.copy(), f.copy()
            r[m] = np.nan; g[m] = np.nan; c[m] = np.nan; f[m] = np.nan
            grids[k] = (r, g, c, f)
            report[k] += int(m.sum())
    report = dict(left_out_cells=report)
    print(f"  nothing floats: {report}", flush=True)
    return grids, report


def shares(keys, own):
    """How much of his surface each photo governs, and the gaps nobody covers: by area (a cell near straight up or
    down covers less), as overlay.json counts it."""
    area = np.cos(np.radians(90 - (np.arange(own.shape[0]) + 0.5) * px.CELL_DEG))[:, None] * np.ones(own.shape)
    tot = area.sum()
    out = {k: round(float(area[own == i].sum() / tot) * 100, 2) for i, k in enumerate(keys)}
    out["gaps"] = round(float(area[own < 0].sum() / tot) * 100, 2)
    return dict(percent_of_his_surface_by_direction=out)


def clip_to_limits(keys, own, rr, limits):
    out = rr.copy()
    for i, k in enumerate(keys):
        if k in limits:
            m = (own == i) & (out > limits[k])
            out[m] = limits[k][m]
    return out


def lower_points(own, rr, LL, centre):
    """The cells the other photos govern, as room points with colours."""
    from skimage import color
    D = px.cell_dirs()
    m = (own > 0) & np.isfinite(rr) & np.isfinite(LL[..., 0])
    X = np.asarray(centre) + rr[m][:, None] * D[m]
    rgb = np.clip(color.lab2rgb(LL[m]), 0, 1) * 255
    return X, rgb


def seam_score(own, rr, LL):
    from skimage import color
    cc = np.full(LL.shape, np.nan)
    ok = np.isfinite(LL[..., 0])
    cc[ok] = color.lab2rgb(LL[ok]) * 255
    return px.seams(own, rr, cc)[0]


BENDS = px.CACHE / "stage_a_bends.npz"


def save_bends(bends):
    np.savez_compressed(BENDS, **bends) if bends else (BENDS.unlink() if BENDS.exists() else None)


def load_bends():
    """Each bent photo's body bend (H, W, cm), as stage A computed it; none for the photos not bent."""
    if not BENDS.exists():
        return {}
    z = np.load(BENDS)
    lined = px.lineup_moves()                                     # a bend belongs to a photo lined up by his face
    return {k: z[k] for k in z.files if k in lined}


FULLBRIGHT = True     # his model in the Fullbright Bnuy's colours (owner, 2026-12-23: "make it so his 3D model is the
                      # fullbright bnuy version"); False: the photos' own colours, in their own light


def fullbright_of(k, m):
    """Photo k's Fullbright Bnuy (light_fit.true_colour: only the photo's light taken out, every hair kept), linear,
    one value per pixel of the photo, and that light. The front photo: its approved Fullbright, computed afresh, with
    its outermost pixels' hair (pixel_models.edge_cover: his hair without the cut-out's white) under the same light;
    relit by that light it is the photo, pixel for pixel. The other photos: their Fullbright of 2026-12-15
    (`python tools/light_fit.py others`, .cache/l3_true_<k>.npz)."""
    import light
    if k == "anchor":
        import light_fit
        T = light_fit.true_colour("anchor")
        A, Lc = np.array(T["true"], float), np.array(T["light"], float)
        band = m["cover"] < 1.0
        A[band] = light.to_linear(np.asarray(m["colour"], float)[band]) / np.maximum(Lc[band], 1e-6)
        cached = np.load(px.CACHE / "l3_first_look_anchor.npz")["true"]
        same = ~band & m["mask"]
        return A, Lc, dict(largest_difference_from_the_approved_fullbright=round(float(
            np.abs(A[same] - cached[same]).max()), 6), edge_pixels_hair_only=int((band & m["mask"]).sum()))
    z = np.load(px.CACHE / f"l3_true_{k}.npz")
    A, Lc = z["true"].astype(float), z["light"].astype(float)
    untouched = m["seen"] & np.all(A == light.to_linear(m["rgb"]), -1)
    return A, Lc, dict(source=f".cache/l3_true_{k}.npz", seen_pixels_light_not_taken_out=int(untouched.sum()))


def fullbright_colours(keys, models, placements, moves, bends, side_X, centre, grids, LB):
    """His model's colour as the Fullbright Bnuy, on exactly the same surface: each photo's Fullbright splatted by
    the same points as its own colour (the same cells, the same pick in each), the cells the build left out left out,
    then the same gentle colour blend at the seams (stage B, its colour only). No gain: each photo's white balance
    was its light, and that is what the Fullbright takes out."""
    import light
    fb, rep, fb_grids = {}, {}, {}
    for k in keys:
        A, Lc, rep[k] = fullbright_of(k, models[k])
        fb[k] = (A, Lc)
        rep[k]["seen_pixels_past_full_white"] = int((models[k]["seen"] & (A > 1.0).any(-1)).sum())
        Xk = side_X.get(k)
        if Xk is None:
            Xk = bent(move(px.room(models[k], placements[k]).reshape(-1, 3), moves[k], centre)
                      .reshape(models[k]["P"].shape), bends.get(k), centre)
        r, g, c, f = grids[k]
        _, g_fb, _, _ = splat_photo(Xk, dict(models[k], colour=light.to_srgb(A)), centre)
        fb_grids[k] = (r, np.where(np.isfinite(g[..., :1]) & np.isfinite(g_fb[..., :1]), g_fb, np.nan), c, f)
        rep[k]["cells_with_colour_but_no_fullbright"] = int((np.isfinite(g[..., 0]) & ~np.isfinite(g_fb[..., 0])).sum())
    print(f"  Fullbright: {rep}", flush=True)
    print("  Fullbright colour blend at the seams:", flush=True)
    _, _, LB_fb, _, dL_fb, rep_b = stage_b(keys, fb_grids)
    LB_fb = np.where(np.isfinite(LB[..., :1]) & np.isfinite(LB_fb[..., :1]), LB_fb, np.nan)
    rep_all = dict(per_photo=rep, colour_blend=rep_b,
                   cells_left_without_colour=int((np.isfinite(LB[..., 0]) & ~np.isfinite(LB_fb[..., 0])).sum()))
    return LB_fb, fb, rep_all, dL_fb


def fullbright_master(master, fb_anchor):
    """The front photo's own pixels in the Fullbright (for drawing his model), and the same relit by the front
    photo's own light (for the owner's 1:1 check against the photo)."""
    import light
    A, Lc = fb_anchor
    return dict(master, colour=light.to_srgb(A)), dict(master, colour=light.to_srgb(A * Lc))


def ears_applied():
    """His ears as the owner kept them (2026-12-23, tentatively): the fewest photos (front photo, 03, 07), 03's and
    07's ears placed for the model, the front photo's ear depth from them. On when `ear_depth.npz` says "applied"
    (tools/ear_depth.py --apply); without it, `--fewest-ears` and `--side-ears` still turn them on for a trial."""
    import ear_depth
    if not ear_depth.OUT.exists():
        return False
    return bool(int(np.load(ear_depth.OUT)["applied"]))


def main(argv) -> int:
    box = px.his_box()
    keys = list(px.PHOTOS)
    models, placements = {}, {}
    for k in keys:
        models[k] = px.load(k)
        placements[k] = px.place(models[k], box)
    centre = np.asarray(box["centre_cm"])
    kept_ears = None
    ears_in = ears_applied()                                      # owner 2026-12-23: "Put them in the model, tentatively"
    if "--fewest-ears" in argv or ears_in:
        kept_ears, rep_e = fewest_for_ears(keys, models, placements, centre)
        print(f"  ears: {rep_e}", flush=True)
    rough = {k: splat_photo(px.room(models[k], placements[k]), models[k], centre) for k in keys}
    r0 = ref_composite(keys, rough)
    score0 = seam_score(r0[3], r0[0], r0[2])
    cache = px.CACHE / "stage_a_moves.json"
    if "--reuse-a" in argv and cache.exists():                   # stage A is deterministic: reuse its moves
        saved = json.loads(cache.read_text())
        raw = {k: np.array(v) for k, v in saved.get("moves_stage_a", saved["moves"]).items()}
        rep_a = saved["report"]
        bends = load_bends()
        grids, redo = {}, list(keys)
    else:
        grids, raw, rep_a, bends = stage_a(models, placements, box)
        save_bends(bends)
        redo = [k for k in OWNER_MOVES if k in grids]            # stage A drew these where it put them
    moves = owner_moves(raw)                                      # the owner's changes to stage A's moves
    cache.write_text(json.dumps(dict(moves={k: v.tolist() for k, v in moves.items()},
                                     moves_stage_a={k: v.tolist() for k, v in raw.items()},
                                     owner_moves=OWNER_MOVES, report=rep_a)))
    for k in redo:
        grids[k] = splat_photo(bent(move(px.room(models[k], placements[k]).reshape(-1, 3), moves[k], centre)
                                    .reshape(models[k]["P"].shape), bends.get(k), centre),
                               models[k], centre, gain=moves[k][7:10])
    if OWNER_MOVES:
        print(f"  owner's moves: {OWNER_MOVES}", flush=True)
    ra = ref_composite(keys, grids)
    score_a = seam_score(ra[3], ra[0], ra[2])
    side_X, rep_s = {}, {}
    if kept_ears and ("--side-ears" in argv or ears_in):
        import ear_depth
        made = json.loads(ear_depth.OUT.with_suffix(".json").read_text())["ears"]
        bases = {s_: tuple(v["base_room_cm"]) for s_, v in made.items()}
        lowers = {s_: float(v.get("lowered_cm", 0.0)) for s_, v in made.items()}
        for k, ears in kept_ears.items():
            Xk = bent(move(px.room(models[k], placements[k]).reshape(-1, 3), moves[k], centre)
                      .reshape(models[k]["P"].shape), bends.get(k), centre)
            for side, sel in ears.items():
                Xe, rep_s[f"{k} {side}"] = ear_depth.side_ear(k, side, sel, models["anchor"], centre, box, bases[side],
                                                                lowers[side])
                Xk[sel] = Xe[sel]
            side_X[k] = Xk
            grids[k] = splat_photo(Xk, models[k], centre, gain=moves[k][7:10])
        print(f"  side ears: {rep_s}", flush=True)
    rep_p, peet_sel = None, None
    trial = next((a for a in ("--peets-trial", "--whole-10-trial", "--whole-10-back-trial", "--belly-10-trial")
                  if a in argv), None)
    if trial is None and "--no-belly-10" not in argv:            # IN HIS MODEL, TENTATIVELY (owner, 2026-12-24:
        trial = "--belly-10-trial"                                # "Apply tentatively"): all of photo 10 moved, his
    keep_on = None                                                # belly from photo 10. --no-belly-10: as before
    if trial:                                                     # owner 2026-12-24: "try rescaling his little peets",
        import peets_part                                         # "Move all of photo 10", "Keep and fix the back",
        k = peets_part.KEY                                        # "Just use model 10 for his belly". The first three:
                                                                  # trials, not applied; the belly one: the default
        Xk = side_X.get(k)
        if Xk is None:
            Xk = bent(move(px.room(models[k], placements[k]).reshape(-1, 3), moves[k], centre)
                      .reshape(models[k]["P"].shape), bends.get(k), centre)
        Xk, sel, rep_p = peets_part.placed(Xk, models[k], models["anchor"], placements["anchor"],
                                           how="peets" if trial == "--peets-trial" else "whole")
        if trial in ("--whole-10-back-trial", "--belly-10-trial"):
            # Other photos dropped only where 10's own front peets are (the second trial also dropped them under its
            # back peets). Third trial: photo 10's back peets left out, thinking 09 drew them there (it did not:
            # holes; another pose, his back legs stretched toward its camera, past his outline and below the floor).
            back = np.zeros(sel.shape, bool)
            for n, s in peets_part.selection(models[k]).items():
                if "back" in n:
                    back |= s
            sel = sel & ~back
            if trial == "--whole-10-back-trial":
                models[k] = dict(models[k], seen=models[k]["seen"] & ~back)
                rep_p["photo_10s_back_peets_left_out_pixels"] = int(back.sum())
        if trial == "--belly-10-trial":
            # Owner 2026-12-24: "Just use model 10 for his belly, because otherwise there are these weird holes".
            # On his underside (cells more than 30 degrees below level from his middle) photo 10 is never left
            # out: what is past his outline or below the floor is laid onto it.
            keep_on = {k: px.cell_dirs()[..., 1] < BELLY_DY}
            rep_p["belly_cells_dy_below"] = BELLY_DY
        side_X[k] = Xk
        peet_sel = sel
        grids[k] = splat_photo(Xk, models[k], centre, gain=moves[k][7:10])
        peet_cells = np.isfinite(splat_photo(Xk, dict(models[k], seen=models[k]["seen"] & sel), centre)[0])
        peet_cells = ndi.binary_dilation(peet_cells, iterations=2)
        rep_p["other_photos_points_dropped_where_his_peets_are"] = {}
        for k2 in keys:                                           # the fewest photos: the front photo and 10
            if k2 in ("anchor", k):
                continue
            r2, c2, cos2, so2 = grids[k2]
            drop = peet_cells & np.isfinite(r2)
            rep_p["other_photos_points_dropped_where_his_peets_are"][k2] = int(drop.sum())
            grids[k2] = (np.where(drop, np.nan, r2), np.where(drop[..., None], np.nan, c2),
                         np.where(drop, np.nan, cos2), np.where(drop, np.nan, so2))
        print(f"  peets trial: {rep_p}", flush=True)
    free = ear_cells(kept_ears, models, placements, moves, centre, Xs=side_X) if kept_ears else None
    import hashlib
    placed_from = hashlib.sha1(b"".join(np.nan_to_num(grids[k][0]).astype(np.float32).tobytes() for k in keys)
                               ).hexdigest()
    one = "--placed-only" not in argv and "--by-rank" not in argv  # step 0b, IN HIS MODEL, TENTATIVELY (owner,
    if one:                                                       # 2026-12-25: "Fix the hooks, then apply"): every
        import meet_parts                                         # photo bent to meet its neighbours
        global PART_MAP                                           # (tools/meet_parts.py), each part from the map
        mb = np.load(px.CACHE / "meet_bends.npz")                 # (tools/who_makes_what.py), fitted to the front
                                                                  # photo only. --by-rank: as before step 0b
        if str(mb["placed_from"]) != placed_from:
            raise SystemExit("meet_bends.npz was made from other placed photos: run --placed-only, "
                             "who_makes_what.py and meet_parts.py again")
        wm = np.load(px.CACHE / "who_makes_what.npz")
        import loose_pieces                                       # step 0b part 5: floating specks removed, specks
        lab_, empty_, rep_lp = loose_pieces.for_build(wm["own"], wm["keep_empty"], placed_from)   # handed over, when
        print(f"  loose pieces: {rep_lp}", flush=True)            # tools/loose_pieces.py --apply was run on this map
        PART_MAP = (lab_, empty_)
        # His ears and photo 10's peets (Sensitive Bnuy Areas): exactly as his model has them now, coarse and fine,
        # whatever changes around them: not bent, and taken over from his model as it is now
        # taken from his model as it was before step 0b, kept once in .cache/step0b_before*.npz (made from the model
        # in .cache the first time, which must then be the one built before step 0b), so later builds do not copy
        # from their own output
        before, before_f = px.CACHE / "step0b_before.npz", px.CACHE / "step0b_before_fine.npz"
        if not before.exists():
            import shutil
            shutil.copyfile(px.CACHE / "optimized.npz", before); shutil.copyfile(px.CACHE / "optimized_fine.npz", before_f)
        NOW = dict(np.load(before)); NOW_FINE = dict(np.load(before_f))
        import fine_surface as _fs
        if [str(k) for k in NOW["keys"]] != keys or str(NOW_FINE["built_from"]) != _fs.fingerprint(NOW["own"], NOW["r"]):
            raise SystemExit("his model in .cache is not one build (optimized.npz and optimized_fine.npz differ)")
        keep_now = wm["ears"] | (peet_cells if peet_sel is not None else False)
        R_, C_ = keep_now.shape

        def in_keep(X):
            ok = np.all(np.isfinite(X), axis=-1)
            out_ = np.zeros(X.shape[:-1], bool)
            _, row_, col_ = px.to_cells(X[ok], centre)
            out_[ok] = keep_now[np.clip(row_.astype(int), 0, R_ - 1), np.clip(col_.astype(int), 0, C_ - 1) % C_]
            return out_
        rep_one = {}
        for k in keys:
            if f"bend_{k}" not in mb.files:
                continue
            Xk = side_X.get(k)
            if Xk is None:
                Xk = bent(move(px.room(models[k], placements[k]).reshape(-1, 3), moves[k], centre)
                          .reshape(models[k]["P"].shape), bends.get(k), centre)
            hand = mb[f"hand_{k}"] if f"hand_{k}" in mb.files else None   # each join handed over exactly
            d = meet_parts.at_points(mb[f"bend_{k}"], Xk, centre, hand)
            still = np.zeros(d.shape, bool)                       # his ears and photo 10's peets: not bent, exactly
            for sel in (kept_ears or {}).get(k, {}).values():
                still |= sel
            if k == "10" and peet_sel is not None:
                still |= peet_sel
            still |= in_keep(Xk)
            d = np.where(still, 0.0, np.nan_to_num(d))
            side_X[k] = bent(Xk, d, centre)
            dc = meet_parts.at_cells(mb[f"bend_{k}"], grids[k][0].shape)   # the same bend on its grid: a pixel moves
            if hand is not None:
                dc = dc + hand
            dc = np.where(keep_now, 0.0, dc)
            r_, c_, cos_, so_ = grids[k]                                   # along its own line from his centre, so it
            grids[k] = (r_ + dc, c_, cos_, so_)                            # stays in its cell (keeps the peets' drop)
            seen = models[k]["seen"]
            rep_one[k] = dict(bent_mm_median=round(float(np.median(d[seen])) * 10, 2),
                              bent_mm_most=round(float(np.abs(d[seen]).max()) * 10, 2),
                              not_bent_pixels=int((still & seen).sum()))
        print(f"  one photo per part, bent to meet: {rep_one}", flush=True)
    if "--placed-only" in argv:                                   # step 0b (owner, 2026-12-24: "One photo per part,
        grids, _, _, rep_f = conform_all(keys, models, placements, moves, grids, centre, bends, free, keep_on,
                                         front_only=True)         # no ranks"): every photo as placed, fitted to the
        out = dict(keys=np.array(keys), centre=centre)            # front photo only (no trimming by rank), for
        for k in keys:                                            # tools/who_makes_what.py
            r_, c_, cos_, so_ = grids[k]
            out.update({f"r_{k}": r_.astype(np.float32), f"cos_{k}": cos_.astype(np.float16),
                        f"out_{k}": np.nan_to_num(so_) > 0.5, f"rgb_{k}": np.clip(np.nan_to_num(c_), 0, 255).astype(np.uint8)})
        for k, f_ in (free or {}).items():
            out[f"ear_{k}"] = f_
        ea = ear_cells({"anchor": ear_pixels("anchor", models["anchor"], placements["anchor"], centre)}, models,
                       placements, {"anchor": np.zeros(10)}, centre, Xs={"anchor": px.room(models["anchor"],
                                                                                           placements["anchor"])})
        out["ear_anchor"] = ea["anchor"]
        if trial == "--belly-10-trial":
            out["peets_10"] = peet_cells
        out["placed_from"] = placed_from
        np.savez_compressed(px.CACHE / "placed_grids.npz", **out)
        print("  saved every photo as placed:", px.CACHE / "placed_grids.npz", flush=True)
        return 0
    grids, limits, tests, rep_c = conform_all(keys, models, placements, moves, grids, centre, bends, free, keep_on,
                                              front_only=one)
    grids, rep_f = unfloat(keys, grids)
    rc = ref_composite(keys, grids)
    score_c = seam_score(rc[3], rc[0], rc[2])
    own, rB, LB, dR, dL, rep_b = stage_b(keys, grids)
    rB = clip_to_limits(keys, own, rB, limits)                    # the blend may not push past a limit either
    rB, rep_g = guard(keys, own, rB, tests, centre, free=free, front_only=one)   # every final point checked exactly
    own = np.where(np.isfinite(rB) | (own == 0), own, -1)
    LB = np.where(np.isfinite(rB)[..., None] | (own == 0)[..., None], LB, np.nan)
    left = px.floating(own, rB)                                   # and nothing may float afterwards
    own = np.where(left, -1, own); rB = np.where(left, np.nan, rB); LB = np.where(left[..., None], np.nan, LB)
    rep_f["after_blend_left_out_cells"] = int(left.sum())
    if one:                                                       # his ears and 10's peets: exactly as now
        own = np.where(keep_now, NOW["own"], own); rB = np.where(keep_now, NOW["r"], rB)
        LB = np.where(keep_now[..., None], NOW["lab_photo_light"], LB)
        dR = np.where(keep_now, NOW["dR"], dR); dL = np.where(keep_now[..., None], NOW["dL"], dL)
        rep_one["kept_exactly_as_now_cells"] = int(keep_now.sum())
    score_b = seam_score(own, rB, LB)
    master = models["anchor"]
    proj = px.camera_of(master, placements["anchor"])
    X_low, _ = lower_points(own, rB, LB, centre)
    fl3 = px.floating_points(px.room_points_of(master), X_low)    # and nothing floats in 3D either
    cells = (own > 0) & np.isfinite(rB) & np.isfinite(LB[..., 0])
    gone = np.zeros(own.shape, bool); gone[cells] = fl3
    rep_f["floating_in_3d_left_out_points"] = {k: int((gone & (own == i)).sum()) for i, k in enumerate(keys)
                                               if (gone & (own == i)).any()}
    print(f"  nothing floats in 3D: {rep_f['floating_in_3d_left_out_points']}", flush=True)
    own = np.where(gone, -1, own); rB = np.where(gone, np.nan, rB); LB = np.where(gone[..., None], np.nan, LB)
    X_low, rgb_low = lower_points(own, rB, LB, centre)
    master_img, check = px.master_check(master, proj, X_low, rgb_low)
    print("  master check:", check, flush=True)
    LB_photo, rep_fb, front_img, master_draw = LB, None, None, master
    if FULLBRIGHT:
        LB, fb, rep_fb, dL_fb = fullbright_colours(keys, models, placements, moves, bends, side_X, centre, grids,
                                                   LB_photo)
        if one:
            LB = np.where(keep_now[..., None], NOW["lab"], LB)
        master_draw, master_relit = fullbright_master(master, fb["anchor"])
        X_fb, rgb_fb = lower_points(own, rB, LB, centre)
        front_img, _ = px.master_check(master_draw, proj, X_fb, rgb_fb)
        master_img, check_fb = px.master_check(master_relit, proj, X_fb, rgb_fb)
        rep_fb["master_check_relit_by_the_front_photos_own_light"] = check_fb
        rep_fb["the_same_points_as_the_photo_coloured_model"] = bool(np.array_equal(X_fb, X_low))
        print("  master check, the Fullbright relit by the front photo's own light:", check_fb, flush=True)
    fine, rep_fine = None, None
    if "--no-fine" not in argv and FULLBRIGHT:                    # Regularizer step 0 (owner, 2026-12-24): one pixel
        import fine_surface                                       # size over all of him, the front photo's. IN HIS
                                                                  # MODEL, TENTATIVELY (owner approved, 2026-12-24)
        positions = {k: side_X[k] if k in side_X else
                     bent(move(px.room(models[k], placements[k]).reshape(-1, 3), moves[k], centre)
                          .reshape(models[k]["P"].shape), bends.get(k), centre) for k in keys if k != "anchor"}
        gains = {k: moves[k][7:10] for k in keys if k != "anchor"}
        import one_definition                                     # his one sharpness: IN HIS MODEL (owner,
        sharp = one_definition.for_build(own, LB) if one_definition.applied() else None   # 2026-12-26: "Find then
        fine, rep_fine = fine_surface.build(keys, models, positions, gains, fb, own, rB, LB_photo, LB, dL, dL_fb,
                                            centre, tests, free, sharp=sharp)   # apply"; tools/one_definition.py)
        if sharp:
            rep_fine["one_definition"] = sharp["report"]
        if one:                                                   # his ears and 10's peets: the finer layer as now
            kf = np.repeat(np.repeat(keep_now, fine["F"], 0), fine["F"], 1)
            for name in ("own", "r", "rgb_photo", "rgb_fullbright", "keep", "pixel_mm"):
                fine[name] = np.where(kf[..., None] if fine[name].ndim == 3 else kf, NOW_FINE[name], fine[name])
            rep_fine["ears_and_peets_kept_exactly_as_now_fine_cells"] = int(kf.sum())
        import grain_turn                                         # step 4, his grain turned to meet at every join:
        if grain_turn.applied():                                  # IN HIS MODEL (owner, 2026-12-26: "refine the
            rep_fine["grain_turn"] = grain_turn.for_build(        # edges ... then apply it and extend it")
                fine, own, LB, keys, positions, models, centre)
        Xf, cf = fine_surface.points(fine, centre, "rgb_photo")
        _, rep_fine["master_check_photo_colours"] = px.master_check(master, proj, Xf, cf)
        Xf, cf = fine_surface.points(fine, centre, "rgb_fullbright")
        _, rep_fine["master_check_fullbright_relit_by_the_front_photos_own_light"] = px.master_check(
            master_relit, proj, Xf, cf)
        print("  fine surface:", {k: v for k, v in rep_fine.items() if k != "photos"}, flush=True)
        np.savez_compressed(px.CACHE / "optimized_fine.npz", centre=centre, keys=np.array(keys),
                            built_from=fine_surface.fingerprint(own, rB),
                            **{k: v for k, v in fine.items() if k not in ("F", "SUB")}, F=fine["F"], SUB=fine["SUB"])
        (px.CACHE / "optimized_fine.json").write_text(json.dumps(rep_fine, indent=1))
    elif (px.CACHE / "optimized_fine.npz").exists():
        (px.CACHE / "optimized_fine.npz").unlink()                # never left over from another build
    doc = dict(
        about="The seam optimizer (owner's method step 4, 2026-12-04): stage A one small move per photo, stage B a "
              "gentle blend on the lower-ranked side of each seam. Deterministic.",
        status="first pass, not yet verified",
        photos_used={k: px.PHOTOS[k]["path"] for k in keys}, held_out=px.HELD_OUT,
        settings=dict(sigma_distance_cm=round(SIGMA_R_CM, 3), sigma_colour_dE=SIGMA_DE, cost_of_one_unit=COST_AT,
                      near_seam_deg=NEAR_SEAM_DEG, fade_deg=FADE_DEG, identity=IDENTITY),
        master_check=dict(rule="the model seen from the master's own camera, every point drawn nearest-first, "
                                "against the master photo, pixel by pixel (owner, 2026-12-07: indistinguishable "
                                "from the PNG)", **check),
        seams=dict(rough_placement=score0, after_stage_A=score_a, after_conforming=score_c, after_stage_B=score_b),
        stage_A=rep_a, conforming=rep_c, exact_check=rep_g, nothing_floats=rep_f, stage_B=rep_b,
        **(dict(side_ears=rep_s) if rep_s else {}),
        **(dict(one_photo_per_part=dict(rep_one, about="step 0b (owner, 2026-12-24): one photo per part, bent to "
                                                       "meet (all parts together, each join handed over exactly); in his "
                                                       "model tentatively, 2026-12-25")) if one else {}),
        **(dict(photo_10_moved=dict(rep_p, build=trial.lstrip("-"),
                                    in_his_model_tentatively=trial == "--belly-10-trial")) if rep_p else {}),
        colour=("the Fullbright Bnuy (only each photo's light taken out; owner 2026-12-23)" if FULLBRIGHT
                else "the photos' own colours, in their own light"),
        **(dict(fullbright=rep_fb) if rep_fb else {}),
        **(dict(one_pixel_size=dict(rep_fine, about="Bnuy Anatomy Regularizer step 0 (owner, 2026-12-24): the other "
                                    "photos at the front photo's pixel size; in his model tentatively")) if rep_fine
           else {}),
        shares=shares(keys, own))
    (px.OUT / "optimized.json").write_text(json.dumps(doc, indent=1))
    np.savez_compressed(px.CACHE / "optimized.npz", keys=np.array(keys), own=own, r=rB, lab=LB, dR=dR, dL=dL,
                        r_rough=r0[0], lab_rough=r0[2], own_rough=r0[3], centre=centre, lab_photo_light=LB_photo,
                        fullbright=FULLBRIGHT)
    pictures(keys, centre, master_draw, proj, own, rB, LB, master_img, front_img, fine)
    seam_pictures()
    print(json.dumps(doc["seams"], indent=1))
    return 0


def pictures(keys, centre, master, proj, own, rr, LL, master_img, front_img=None, fine=None):
    """The model now: from the master's own camera (front), then his left, back, his right, top and underneath; top
    row in colour, bottom row by master photo. And the owner's check: the master photo with every pixel where the
    model differs from it tinted red, and anything of the model outside his outline tinted blue. With `fine` (step
    0's layer), the sides are drawn from it at his one pixel size (0.16 mm per picture pixel), each photo's surface on
    its own, and red where the inside of his surface shows (a hole)."""
    from PIL import Image, ImageDraw
    X_low, rgb_low = lower_points(own, rr, LL, centre)
    low_own = own[(own > 0) & np.isfinite(rr) & np.isfinite(LL[..., 0])]
    X_m = px.room_points_of(master)
    pal = np.array([px.COLOURS[k] for k in keys], np.uint8)
    X = np.concatenate([X_m, X_low])
    colf = np.concatenate([np.asarray(master["colour"], float)[master["seen"]], rgb_low])
    col = np.rint(colf).astype(np.uint8)
    cov = np.r_[master["cover"][master["seen"]], np.ones(len(X_low))]     # from its own camera: over the white
    owc = np.concatenate([np.repeat(pal[:1], len(X_m), 0), pal[low_own]])
    H, W = master["mask"].shape
    ys, xs = np.nonzero(master["mask"])
    y0, y1, x0, x1 = max(ys.min() - 40, 0), min(ys.max() + 40, H), max(xs.min() - 40, 0), min(xs.max() + 40, W)
    side = max(y1 - y0, x1 - x0)
    side_view = lambda vname, colours: px.view_render(X, colours, px.VIEWS[vname], px_per_cm=48, centre=centre)
    if fine is not None:                                          # Regularizer step 0: at his one pixel size
        import fine_surface as fs
        Xg_m = px.room(master, px.anchor_placement(master))
        cm = np.concatenate([np.asarray(master["colour"], float), fs.normals_of(Xg_m, master["seen"], centre)], -1)
        PM, CM = fs.spread(Xg_m, master["seen"], cm)
        PF, CF, NF, OF = fs.drawing_points(fine, centre, "rgb_fullbright" if FULLBRIGHT else "rgb_photo")
        P_all = np.concatenate([PF, PM]); N_all = np.concatenate([NF, CM[:, 3:]])
        C_all = np.concatenate([CF, CM[:, :3]]); O_all = np.concatenate([pal[OF], np.repeat(pal[:1], len(PM), 0)])
        del PF, CF, NF, OF, PM, CM
        side_view = lambda vname, colours: fs.view_render(P_all, C_all if colours is col else O_all, px.VIEWS[vname],
                                                          centre=centre, normals=N_all,    # by photo: holes black
                                                          hole_colour=fs.HOLE if colours is col else (0, 0, 0))
    rows = []
    for colours in (col, owc):
        img, _ = (px.draw(proj, H, W, X, colf, cov) if colours is col else px.draw(proj, H, W, X, colours.astype(float)))
        img = np.where(img.any(-1, keepdims=True), img, 255).astype(np.uint8)
        front = Image.new("RGB", (side, side), "white")
        front.paste(Image.fromarray(img[y0:y1, x0:x1]), ((side - (x1 - x0)) // 2, (side - (y1 - y0)) // 2))
        tiles = [front.resize((390, 390), Image.LANCZOS)]
        ImageDraw.Draw(tiles[0]).text((6, 4), "front (master's own camera)", fill=(0, 0, 0))
        for vname in ("his left", "back", "his right", "top", "underneath"):
            full = side_view(vname, colours)
            if colours is col:                                    # rule 6: every side at full size
                Image.fromarray(full).save(px.IMG / f"optimized_{vname.replace(' ', '_')}_full.png")
            im = Image.fromarray(full).resize((390, 390), Image.LANCZOS)
            ImageDraw.Draw(im).text((6, 4), vname, fill=(0, 0, 0))
            tiles.append(im)
        row = Image.new("RGB", (6 * 394, 394), "white")
        for i, t in enumerate(tiles):
            row.paste(t, (i * 394, 0))
        rows.append(row)
    legend = Image.new("RGB", (6 * 394, 26), "white"); dr = ImageDraw.Draw(legend)
    for i, k in enumerate(keys):
        dr.rectangle([8 + i * 150, 6, 22 + i * 150, 20], fill=px.COLOURS[k]); dr.text((28 + i * 150, 7), k, fill=(0, 0, 0))
    if fine is not None:
        dr.text((8 + len(keys) * 150, 7), "a hole (the inside of his surface): red above, black below", fill=(0, 0, 0))
    sheet = Image.new("RGB", (6 * 394, 2 * 394 + 26), "white")
    sheet.paste(rows[0], (0, 0)); sheet.paste(rows[1], (0, 394)); sheet.paste(legend, (0, 788))
    sheet.save(px.IMG / "optimized_views.png")
    # the owner's check, full size: photo | model from the master's camera | photo with differences tinted on top
    photo = master["rgb"]
    m = master["mask"]
    shown = master_img.any(-1)
    diff = (np.abs(master_img.astype(int) - photo.astype(int)).max(-1) > 0) & m
    tint = photo.copy()
    tint[diff] = (0.4 * tint[diff] + 0.6 * np.array([255, 0, 0])).astype(np.uint8)
    out = shown & ~m
    tint[out] = (0.4 * tint[out] + 0.6 * np.array([0, 90, 255])).astype(np.uint8)
    model_view = np.where(shown[..., None], master_img, 255).astype(np.uint8)
    panel = np.hstack([photo[y0:y1, x0:x1], model_view[y0:y1, x0:x1], tint[y0:y1, x0:x1]])
    Image.fromarray(panel).save(px.IMG / "master_check.png")      # with the Fullbright: relit by the photo's light
    own_view = model_view if front_img is None else \
        np.where(front_img.any(-1, keepdims=True), front_img, 255).astype(np.uint8)
    Image.fromarray(own_view[y0:y1, x0:x1]).save(px.IMG / "optimized_front_full.png")
    # rule 6: every edge region at full resolution (each pixel drawn 2 x 2): photo | model | differences tinted on it
    ys, xs = np.nonzero(m)
    t0, t1, l0, l1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    h, w = t1 - t0, l1 - l0
    regions = dict(ears=(t0 - 20, t0 + int(0.32 * h), l0 + int(0.2 * w), l1 - int(0.2 * w)),
                   peets=(t1 - int(0.25 * h), t1 + 20, l0 + int(0.1 * w), l1 - int(0.1 * w)),
                   his_right_side=(t0 + int(0.3 * h), t1 - int(0.2 * h), l0 - 20, l0 + int(0.22 * w)),
                   his_left_side=(t0 + int(0.3 * h), t1 - int(0.2 * h), l1 - int(0.22 * w), l1 + 20))
    for name, (a, b, c, d) in regions.items():
        a, b, c, d = max(a, 0), min(b, H), max(c, 0), min(d, W)
        crop = np.hstack([photo[a:b, c:d], np.full((b - a, 6, 3), 255, np.uint8), model_view[a:b, c:d],
                          np.full((b - a, 6, 3), 255, np.uint8), tint[a:b, c:d]])
        Image.fromarray(crop.repeat(2, 0).repeat(2, 1)).save(px.IMG / f"master_check_{name}.png")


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
        master = px.load("anchor")
        proj = px.camera_of(master, px.anchor_placement(master))
        X_low, rgb_low = lower_points(z["own"], z["r"], z["lab"], z["centre"])
        front = None
        if "fullbright" in z.files and bool(z["fullbright"]):
            A, Lc, _ = fullbright_of("anchor", master)
            master, relit = fullbright_master(master, (A, Lc))
            front, _ = px.master_check(master, proj, X_low, rgb_low)
            img, _ = px.master_check(relit, proj, X_low, rgb_low)
        else:
            img, _ = px.master_check(master, proj, X_low, rgb_low)
        fine = None
        if (px.CACHE / "optimized_fine.npz").exists():           # step 0's layer, only if made from this build
            import fine_surface
            f = np.load(px.CACHE / "optimized_fine.npz")
            if "built_from" in f.files and str(f["built_from"]) == fine_surface.fingerprint(z["own"], z["r"]):
                fine = {k: f[k] for k in f.files}
            else:
                print("  the finer layer is not from this build: sides drawn from the build's grid", flush=True)
        pictures(list(z["keys"]), z["centre"], master, proj, z["own"], z["r"], z["lab"], img, front, fine)
        seam_pictures()
        raise SystemExit(0)
    raise SystemExit(main(sys.argv[1:]))
