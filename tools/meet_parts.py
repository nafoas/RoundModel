"""Bnuy Anatomy Regularizer step 0b, part 2: his shape. Each part of him bent gently so it meets its neighbours where
they join (owner, 2026-12-24, "One photo per part, no ranks": "Neighbours agree. Where two parts meet, they are shaped
to meet ... A disagreement is settled by making the two parts consistent, never by which photo wins").

- The front photo never moves ("his anchor bnuy self, must still never change upon any circumstances"); a part that
  meets it is bent all the way onto it.
- Two other parts meet halfway: each is bent to the middle of the two surfaces, so neither wins.
- His ears are not bent (kept exactly as now), nor photo 10's peets (approved).
- All parts are solved together (2026-12-25): each pair of neighbours is made to agree over a band on both sides
  of their join, so their slopes agree too and no join folds, and each part keeps its own photo's size (the bend
  averages 0 over it); then each join is handed over exactly, cell by cell.
  (Solved one part at a time, a part near two neighbours was pulled two ways at once and the parts stayed apart:
  hook-shaped folds behind his head.)
- A bend is one distance in or out along each direction from his centre, so a pixel stays on its own line from his
  centre: only moved, never cut or added, and nothing gets coarser. It is the gentlest such field (least change from
  place to place on his surface) that meets the borders, so a part that stands out as a whole (photo 05's shell behind
  him) moves in as a whole rather than being dented at its edges.

Reads .cache/placed_grids.npz and .cache/who_makes_what.npz (tools/who_makes_what.py) and the front photo's surface
from .cache/optimized.npz. Writes .cache/meet_bends.npz (per photo, the bend on every NODE-th cell) and
data/scene/overlay/meet_parts.json (how far apart the parts are where they meet, before and after). Nothing goes into
his model here: the build's trial (`seam_optimizer.py --one-per-part-trial`) applies it and checks the front photo.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy import sparse
from scipy.sparse.linalg import spsolve

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pixel_models as px  # noqa: E402
import who_makes_what as wmw  # noqa: E402

NODE = 4                 # the bend is solved on every 4th cell (1 deg, about 1.4 mm on him) and spread between them
BAND = 16                # cells either side of a join over which the two parts are made to agree (about 5.6 mm on
                         # him), most firmly at the join, fading to nothing at the band's edge: agreeing over a band on
                         # both sides, their slopes agree too, so the join does not fold (owner, 2026-12-25: "Yes, do
                         # the plan": step 0b part 2, check 2). Wider than the fold check's 6 cells, so the check
                         # sees the shared turn, not the line. (The first trial met on a line, 2 cells on each
                         # part's own side: 45% of the joins folded.)
FRONT_BAND = 2           # on a part's own side, the front photo's surface is only at the join itself: met there, onto
                         # the nearest front pixel (as the first trial); on the front photo's side, over the band
SMOOTH_NODES = BAND / NODE   # the bend's slope changes no faster than over about this many nodes: no crease at the
                             # band's edge, at a pin or where three parts meet (the first trial's bend had none of
                             # this stiffness and pinched small dents there)
MAX_GAP_CM = 4.0         # farther apart than this is not the same surface (as BEND_MAX_CM): not asked to meet
W_BORDER = 1000.0        # meeting at the borders: firm
W_STAY = 1e-3            # elsewhere: only the gentlest field (it keeps the system well posed)
W_PIN = 1e4              # his ears and photo 10's peets: not bent (held at exactly 0, one node wider, so nothing
                         # leaks in)
FRONT_HEAD_ON = 0.5      # a part meets the front photo only where the front photo saw that spot at least this
                         # head-on (cos), as the earlier bends (BEND_HEAD_ON): its edge pixels, seen edge-on, have a
                         # guessed depth (at his top they stand 13-14 mm past his outline as 04 and 06 see him) and
                         # stay exactly as they are now


def _dist_to(mask, cap, nearest=False):
    """Cells from the nearest cell of `mask`, wrapping round his middle (exact up to `cap` + 1); with `nearest`, also
    that cell (row, col)."""
    pad = int(cap) + 2
    C = mask.shape[1]
    m = np.concatenate([mask[:, -pad:], mask, mask[:, :pad]], 1)
    if not nearest:
        return ndi.distance_transform_edt(~m)[:, pad:-pad]
    d, (iy, ix) = ndi.distance_transform_edt(~m, return_indices=True)
    return d[:, pad:-pad], iy[:, pad:-pad], (ix[:, pad:-pad] - pad) % C


def targets(lab, r, k, cos0=None, front=0, band=BAND, weights=False):
    """Where part k meets another part: per cell within `band` cells of the join, on both sides of it, how far k must
    move (cm) to agree with the other part's surface at that same cell: all the way onto the front photo (only where
    it saw that spot at least FRONT_HEAD_ON head-on: `cos0`), halfway to any other photo (that one is moved the other
    half, so the two agree). Firmest at the join, fading to nothing at the band's edge. NaN where nothing is asked.
    With `weights`, also returns how firmly each cell is asked (0-1, more where parts meet more than one other)."""
    R, C = lab.shape
    num = np.zeros((R, C)); den = np.zeros((R, C))
    mine = lab == k
    if not mine.any():
        e = np.full((R, C), np.nan)
        return (e, den) if weights else e
    d_k = _dist_to(mine, band)
    rk = r[k]
    for j in np.unique(lab[(lab >= 0) & (lab != k)]):
        other = lab == j
        if not (d_k[other] <= 1.5).any():                       # not a neighbour
            continue
        d_j = _dist_to(other, band)
        on_k = mine & (d_j <= band)                             # k's side of the join
        on_j = other & (d_k <= band)                            # j's side of the join
        dist = np.where(on_k, d_j, d_k)
        wt = np.clip(1.0 - (dist - 1.0) / band, 0.0, 1.0)
        rj = r[j]
        ok = (on_k | on_j) & np.isfinite(rj) & np.isfinite(rk) & (wt > 0)
        ok &= np.abs(np.nan_to_num(rj - rk, nan=np.inf)) < MAX_GAP_CM
        if j == front and cos0 is not None:
            ok &= np.nan_to_num(cos0) >= FRONT_HEAD_ON
        frac = 1.0 if j == front else 0.5
        num[ok] += wt[ok] * frac * (rj - rk)[ok]; den[ok] += wt[ok]
        if j == front:                                          # on k's own side: onto the nearest front pixel
            dd, iy, ix = _dist_to(other, FRONT_BAND, nearest=True)
            rf = rj[iy, ix]
            okf = mine & (dd <= FRONT_BAND) & np.isfinite(rf) & np.isfinite(rk)
            okf &= np.abs(np.nan_to_num(rf - rk, nan=np.inf)) < MAX_GAP_CM
            if cos0 is not None:
                okf &= np.nan_to_num(cos0[iy, ix]) >= FRONT_HEAD_ON
            num[okf] += (rf - rk)[okf]; den[okf] += 1.0
    e = np.where(den > 0, num / np.maximum(den, 1e-12), np.nan)
    return (e, np.minimum(den, 1.0)) if weights else e


def solve(e, pin, have, rmed, w=None):
    """The gentlest bend on the node grid: membrane smoothness plus stiffness (its slope changes gradually, over about
    SMOOTH_NODES nodes), horizontal links weighted for the sphere and wrapping round his middle; firm where the parts
    meet (e, asked with weights `w`, 1 if not given), pinned to 0 where `pin`. Only nodes where the photo has a
    surface. Returns (R // NODE, C // NODE) cm, NaN where the photo has none."""
    R, C = e.shape
    Rn, Cn = R // NODE, C // NODE
    blk = lambda a: a[:Rn * NODE, :Cn * NODE].reshape(Rn, NODE, Cn, NODE)
    fin = np.isfinite(e)
    wc = np.where(fin, 1.0 if w is None else w, 0.0)
    cnt = blk(wc).sum((1, 3)); s = blk(np.nan_to_num(e) * wc).sum((1, 3))
    eb = np.where(cnt > 0, s / np.maximum(cnt, 1e-12), 0.0)
    wb = W_BORDER * cnt / NODE ** 2
    wp = W_PIN * ndi.binary_dilation(blk(pin).any((1, 3)), iterations=1)
    on = blk(have).any((1, 3))
    idx = -np.ones((Rn, Cn), int); idx[on] = np.arange(on.sum()); n = int(on.sum())
    el = np.radians(90 - (np.arange(Rn) + 0.5) * NODE * px.CELL_DEG)
    wh = 1.0 / np.maximum(np.cos(el), 0.1) ** 2
    rows, cols, ws = [], [], []
    a, b = idx[:-1], idx[1:]; ok = (a >= 0) & (b >= 0)                          # up-down
    rows.append(a[ok]); cols.append(b[ok]); ws.append(np.ones(ok.sum()))
    a, b = idx, np.roll(idx, -1, 1); ok = (a >= 0) & (b >= 0)                   # left-right, round his middle
    rows.append(a[ok]); cols.append(b[ok]); ws.append(np.broadcast_to(wh[:, None], idx.shape)[ok])
    i_, j_, w_ = np.concatenate(rows), np.concatenate(cols), np.concatenate(ws)
    step = np.radians(NODE * px.CELL_DEG) * rmed                                # cm between nodes on him
    lam = (3.0 / step) ** 2 / 100.0                     # smoothness: far below the border weight, so the parts meet,
                                                        # and far above the stay weight, so between borders the bend
                                                        # is the smoothest field there is (no dents)
    deg = np.bincount(i_, w_, n) + np.bincount(j_, w_, n)
    L = sparse.coo_matrix((np.r_[-w_, -w_], (np.r_[i_, j_], np.r_[j_, i_])), shape=(n, n))
    # stiffness: second differences along each way (three nodes in a row), so the bend's slope has no kink
    tr, tw = [], []
    a, b, c = idx[:-2], idx[1:-1], idx[2:]; ok = (a >= 0) & (b >= 0) & (c >= 0)
    tr.append(np.stack([a[ok], b[ok], c[ok]], 1)); tw.append(np.ones(ok.sum()))
    a, b, c = np.roll(idx, 1, 1), idx, np.roll(idx, -1, 1); ok = (a >= 0) & (b >= 0) & (c >= 0)
    tr.append(np.stack([a[ok], b[ok], c[ok]], 1)); tw.append((np.broadcast_to(wh[:, None], idx.shape) ** 2)[ok])
    tri, tw = np.concatenate(tr), np.concatenate(tw)
    m = len(tri)
    D2 = sparse.coo_matrix((np.tile([1.0, -2.0, 1.0], m), (np.repeat(np.arange(m), 3), tri.ravel())), shape=(m, n))
    mu = lam * SMOOTH_NODES ** 2
    T = (D2.T @ sparse.diags(tw) @ D2) * mu
    wd = (wb + W_STAY)[on]
    A = (sparse.diags(wd + lam * deg) + lam * L + T).tocsr()
    rhs = (wb * eb)[on]
    free = ~(wp[on] > 0)                                # pinned nodes are held at exactly 0, not solved for
    d = np.zeros(n)
    if free.any():
        d[free] = spsolve(A[free][:, free].tocsc(), rhs[free])
    out = np.full((Rn, Cn), np.nan); out[on] = d
    return out


def _smooth_block(have, rmed):
    """One photo's smoothness on the node grid (membrane plus stiffness, horizontal links weighted for the sphere,
    wrapping round his middle) over the nodes where it has a surface. Returns (on, A) with A the (n, n) matrix."""
    Rn, Cn = have.shape
    idx = -np.ones((Rn, Cn), int); idx[have] = np.arange(have.sum()); n = int(have.sum())
    el = np.radians(90 - (np.arange(Rn) + 0.5) * NODE * px.CELL_DEG)
    wh = 1.0 / np.maximum(np.cos(el), 0.1) ** 2
    rows, cols, ws = [], [], []
    a, b = idx[:-1], idx[1:]; ok = (a >= 0) & (b >= 0)
    rows.append(a[ok]); cols.append(b[ok]); ws.append(np.ones(ok.sum()))
    a, b = idx, np.roll(idx, -1, 1); ok = (a >= 0) & (b >= 0)
    rows.append(a[ok]); cols.append(b[ok]); ws.append(np.broadcast_to(wh[:, None], idx.shape)[ok])
    i_, j_, w_ = np.concatenate(rows), np.concatenate(cols), np.concatenate(ws)
    step = np.radians(NODE * px.CELL_DEG) * rmed
    lam = (3.0 / step) ** 2 / 100.0
    deg = np.bincount(i_, w_, n) + np.bincount(j_, w_, n)
    L = sparse.coo_matrix((np.r_[-w_, -w_], (np.r_[i_, j_], np.r_[j_, i_])), shape=(n, n))
    tr, tw = [], []
    a, b, c = idx[:-2], idx[1:-1], idx[2:]; ok = (a >= 0) & (b >= 0) & (c >= 0)
    tr.append(np.stack([a[ok], b[ok], c[ok]], 1)); tw.append(np.ones(ok.sum()))
    a, b, c = np.roll(idx, 1, 1), idx, np.roll(idx, -1, 1); ok = (a >= 0) & (b >= 0) & (c >= 0)
    tr.append(np.stack([a[ok], b[ok], c[ok]], 1)); tw.append((np.broadcast_to(wh[:, None], idx.shape) ** 2)[ok])
    tri, tw = np.concatenate(tr), np.concatenate(tw)
    m = len(tri)
    D2 = sparse.coo_matrix((np.tile([1.0, -2.0, 1.0], m), (np.repeat(np.arange(m), 3), tri.ravel())), shape=(m, n))
    A = sparse.diags(lam * deg + W_STAY) + lam * L + (D2.T @ sparse.diags(tw) @ D2) * (lam * SMOOTH_NODES ** 2)
    return idx, A.tocsr()


def solve_joint(lab, r, pins, cos0=None, front=0, band=BAND):
    """Every part's bend solved together: each pair of neighbouring parts made to agree over `band` cells on both
    sides of their join (both move; where three parts meet, all three agree, so no part is pulled two ways at once,
    which is what kept the parts apart when each was solved on its own); a part meets the front photo all the way, as
    `targets` (the front photo never moves); each part keeps its own photo's size (the bend averages 0 over it);
    `pins[k]`: cells held at exactly 0 (his ears, 10's peets). Returns
    {k: (R // NODE, C // NODE) bend in cm, NaN where photo k has no surface}."""
    K, R, C = r.shape
    Rn, Cn = R // NODE, C // NODE
    blk = lambda a: a[:Rn * NODE, :Cn * NODE].reshape(Rn, NODE, Cn, NODE)
    parts = [k for k in range(K) if k != front and (lab == k).any()]
    blocks, off, idxs, n_tot = [], {}, {}, 0
    for k in parts:
        have = blk(np.isfinite(r[k])).any((1, 3))
        idx, A = _smooth_block(have, float(np.nanmedian(r[k])))
        off[k] = n_tot; idxs[k] = idx; blocks.append(A); n_tot += A.shape[0]
    A = sparse.block_diag(blocks).tocoo()
    rows, cols, vals = [A.row], [A.col], [A.data]
    rhs = np.zeros(n_tot)

    def node_sum(wc, val):
        return blk(wc).sum((1, 3)), blk(wc * val).sum((1, 3))

    S_ = lambda d: np.clip(1.0 - (d - 1.0) / band, 0.0, 1.0)
    dist = {k: _dist_to(lab == k, band) for k in range(K) if (lab == k).any()}
    for a_i, k in enumerate(parts):
        for j in parts[a_i + 1:]:
            if not (dist[k][lab == j] <= 1.5).any():
                continue
            on = ((lab == k) & (dist[j] <= band)) | ((lab == j) & (dist[k] <= band))
            wt = np.where(lab == k, S_(dist[j]), S_(dist[k]))
            gap = r[j] - r[k]
            ok = on & np.isfinite(gap) & (np.abs(np.nan_to_num(gap, nan=np.inf)) < MAX_GAP_CM)
            wc = np.where(ok, wt, 0.0)
            ws, gs = node_sum(wc, np.nan_to_num(gap))
            sel = (ws > 0) & (idxs[k] >= 0) & (idxs[j] >= 0)
            w_n = W_BORDER * ws[sel] / NODE ** 2; dl = gs[sel] / ws[sel]
            ik, ij = off[k] + idxs[k][sel], off[j] + idxs[j][sel]
            rows += [ik, ij, ik, ij]; cols += [ik, ij, ij, ik]; vals += [w_n, w_n, -w_n, -w_n]
            np.add.at(rhs, ik, w_n * dl); np.add.at(rhs, ij, -w_n * dl)
    # the front photo, and the cells held at 0: fixed
    fixed = np.zeros(n_tot, bool)
    for k in parts:
        e, we = targets(np.where((lab == k) | (lab == front), lab, -1), r, k, cos0, front, band, weights=True)
        ws, es = node_sum(np.where(np.isfinite(e), we, 0.0), np.nan_to_num(e))
        sel = (ws > 0) & (idxs[k] >= 0)
        w_n = W_BORDER * ws[sel] / NODE ** 2
        ik = off[k] + idxs[k][sel]
        rows.append(ik); cols.append(ik); vals.append(w_n); np.add.at(rhs, ik, w_n * es[sel] / ws[sel])
        if cos0 is not None:
            # where the front photo saw the spot nearly edge-on, a part is not asked to meet it, and not moved either:
            # it stays where its own photo placed it (else the bend there was only carried on from the rest of the
            # part: 13 mm outward for a piece of 04 on top of his head that already agreed with the front photo to
            # 0.4 mm, and the build then left it out, a hole; first run 2026-12-25)
            d_f, iy, ix = _dist_to(lab == front, band, nearest=True)
            edge_on = np.nan_to_num(cos0[iy, ix]) < FRONT_HEAD_ON
            st = (lab == k) & (d_f <= band) & edge_on & np.isfinite(r[k])
            wst = np.where(st, S_(d_f), 0.0)
            ws0 = node_sum(wst, np.zeros((R, C)))[0]
            sel = (ws0 > 0) & (idxs[k] >= 0)
            rows.append(off[k] + idxs[k][sel]); cols.append(off[k] + idxs[k][sel]); vals.append(W_BORDER * ws0[sel] / NODE ** 2)
        pn = ndi.binary_dilation(blk(pins[k]).any((1, 3)), np.ones((3, 3), bool)) & (idxs[k] >= 0)
        fixed[off[k] + idxs[k][pn]] = True
    M = sparse.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n_tot, n_tot)).tocsr()
    free = ~fixed
    d = np.zeros(n_tot)
    # Each part keeps its own photo's size: the bend's average over the part (by area on him) is exactly 0, so it only
    # reshapes the part where it meets its neighbours. Without this only the joins were asked anything, nothing held a
    # part to its own photo, and the front photo's pull (it asks 09 about 15 mm and 10 about 9.5 mm outward where
    # they meet it) carried every part outward: his width 15.88 cm, approved 15.5 (first run, 2026-12-25). Holding
    # each part to its photo cell by cell instead made terraces; making neighbours also meet halfway brought the
    # hooks back as soft dips. One condition per part, solved exactly (Lagrange).
    el = np.radians(90 - (np.arange(Rn) + 0.5) * NODE * px.CELL_DEG)
    cols_ = []
    for k in parts:
        c = np.zeros(n_tot); m = idxs[k] >= 0
        c[off[k] + idxs[k][m]] = np.broadcast_to(np.cos(el)[:, None], m.shape)[m]
        cols_.append(c[free])
    Cm = sparse.csr_matrix(np.array(cols_)).T                          # (free nodes, parts)
    K_ = sparse.bmat([[M[free][:, free], Cm], [Cm.T, None]]).tocsc()
    d[free] = spsolve(K_, np.r_[rhs[free], np.zeros(len(parts))])[:free.sum()]
    out = {}
    for k in parts:
        o = np.full((Rn, Cn), np.nan); m = idxs[k] >= 0
        o[m] = d[off[k] + idxs[k][m]]
        out[k] = o
    return out


def hand_over(lab, rb, keep, front=0, band=BAND):
    """After the bend, each join handed over exactly, cell by cell: within `band` cells of a join with another part
    (not the front photo, nor `keep`: his ears and 10's peets, which stay as they are), a part fades smoothly into the
    average of its own surface and its neighbours' at that cell, reaching it at the join, so the two sides meet in
    place and in slope (the gentle bend alone left them 0.3-1 mm apart there, enough to fold where the join curls).
    Where three parts meet, all three reach the same average. `rb`: every photo's bent surface (K, R, C). Returns
    per photo the extra distance in or out (K, R, C), 0 outside its own part's band; a pixel only moves along its
    own line from his centre."""
    K, R, C = rb.shape
    out = np.zeros((K, R, C))
    S_ = lambda t: t * t * (3 - 2 * t)                       # smooth: no kink where the hand-over starts
    for k in range(K):
        mine = (lab == k) & ~keep
        if k == front or not mine.any():
            continue
        d_k = _dist_to(lab == k, band)
        num = np.zeros((R, C)); den = np.ones((R, C))
        for j in np.unique(lab[(lab >= 0) & (lab != k)]):
            if j == front:
                continue
            other = (lab == j) & ~keep
            if not (d_k[other] <= 1.5).any():
                continue
            d_j = _dist_to(other, band)
            a = np.where(mine & (d_j <= band), S_(np.clip(1.0 - (d_j - 1.0) / band, 0.0, 1.0)), 0.0)
            gap = rb[j] - rb[k]
            ok = (a > 0) & np.isfinite(gap) & (np.abs(np.nan_to_num(gap, nan=np.inf)) < MAX_GAP_CM)
            num[ok] += (a * gap)[ok]; den[ok] += a[ok]
        out[k] = np.where(mine, num / den, 0.0)
    return out


def at_cells(dn, shape):
    """A node-grid bend at every cell (bilinear, wrapping round his middle); NaN nodes count as 0 weight."""
    R, C = shape
    Rn, Cn = dn.shape
    fy = (np.arange(R) + 0.5) / NODE - 0.5; fx = (np.arange(C) + 0.5) / NODE - 0.5
    y0 = np.clip(np.floor(fy).astype(int), 0, Rn - 1); y1 = np.clip(y0 + 1, 0, Rn - 1); ty = np.clip(fy - y0, 0, 1)
    x0 = np.floor(fx).astype(int) % Cn; x1 = (x0 + 1) % Cn; tx = fx - np.floor(fx)
    g = np.nan_to_num(dn); h = np.isfinite(dn).astype(float)
    num = den = 0
    for yy, wy in ((y0, 1 - ty), (y1, ty)):
        for xx, wx in ((x0, 1 - tx), (x1, tx)):
            w = wy[:, None] * wx[None, :] * h[yy][:, xx]
            num = num + w * g[yy][:, xx]; den = den + w
    return np.where(den > 0, num / np.maximum(den, 1e-12), 0.0)


def at_points(dn, X, centre, cells=None):
    """A node-grid bend at room points (each by its own cell); 0 where the bend has no value. `cells`: a per-cell field
    added on top (the hand-over)."""
    shape = px.grid_shape()
    full = at_cells(dn, shape)
    if cells is not None:
        full = full + np.nan_to_num(cells)
    ok = np.all(np.isfinite(X), axis=-1)
    out = np.full(X.shape[:-1], np.nan)
    _, row, col = px.to_cells(X[ok], centre)
    out[ok] = full[np.clip(row.astype(int), 0, shape[0] - 1), np.clip(col.astype(int), 0, shape[1] - 1) % shape[1]]
    return out


def main(argv) -> int:
    g = np.load(px.CACHE / "placed_grids.npz")
    w = np.load(px.CACHE / "who_makes_what.npz")
    keys = [str(k) for k in w["keys"]]
    lab = w["own"]
    K = len(keys)
    r = np.stack([g[f"r_{k}"].astype(float) for k in keys])
    r[0] = np.where(lab == 0, r[0], np.nan)                              # the front photo as placed (the same cells
                                                                         # and surface as his model has it, checked
                                                                         # 2026-12-25; read from the placed photos so
                                                                         # a changed front depth is seen at once)
    ears = w["ears"]
    peets = g["peets_10"] if "peets_10" in g.files else np.zeros(lab.shape, bool)
    cos0 = np.where(lab == 0, g["cos_anchor"].astype(float), np.nan)
    bends, hands, rep = {}, {}, {}
    keep = ears | peets
    pins = {i: ears | (peets if k == "10" else False) for i, k in enumerate(keys)}
    joint = solve_joint(lab, r, pins, cos0)                              # every part together (2026-12-25)
    r_after = r.copy()
    for i, dn in joint.items():
        r_after[i] = r[i] + np.where(keep, 0.0, at_cells(dn, lab.shape))
    ho = hand_over(lab, r_after, keep)                                   # then each join handed over exactly
    for i, dn in joint.items():
        k = keys[i]
        d = np.where(keep, 0.0, at_cells(dn, lab.shape))
        bends[k] = dn.astype(np.float32); hands[k] = ho[i].astype(np.float32)
        r_after[i] = r[i] + d + ho[i]
        part = lab == i
        rep[k] = dict(bent_mm_in_its_part=dict(median=round(float(np.median(d[part])) * 10, 1),
                                               most_in=round(float(d[part].min()) * 10, 1),
                                               most_out=round(float(d[part].max()) * 10, 1)),
                      handed_over_mm=dict(median=round(float(np.median(np.abs(ho[i][part & (ho[i] != 0)]))) * 10, 2)
                                          if (part & (ho[i] != 0)).any() else 0.0,
                                          most=round(float(np.abs(ho[i]).max()) * 10, 2)),
                      bent_in_ears_or_pinned_mm_max=round(float(np.abs(at_cells(dn, lab.shape)[pins[i]]).max()) * 10, 3)
                      if pins[i].any() else 0.0)
        print(f"  {k}: {rep[k]}", flush=True)
    before = wmw.border_steps(keys, lab, r)
    after = wmw.border_steps(keys, lab, r_after)
    e_all = np.stack([targets(lab, r, i) for i in range(1, K)])            # as asked without the head-on limit
    edge = np.isfinite(e_all).any(0) & ~np.isfinite(np.stack([targets(lab, r, i, cos0) for i in range(1, K)])).any(0)
    out = dict(rule="One photo per part, no ranks (owner, 2026-12-24): neighbours meet; the front photo never moves",
               front_photo_edge_left_as_now=dict(
                   note="border cells next to the front photo's pixels that it saw edge-on (cos < FRONT_HEAD_ON): not "
                        "asked to meet them; those pixels stay exactly as now",
                   cells=int(edge.sum()),
                   gap_mm_median=round(float(np.nanmedian(np.abs(np.nanmax(np.abs(e_all), 0)[edge]))) * 10, 1)
                   if edge.any() else 0),
               settings=dict(node_cells=NODE, band_cells=BAND, smooth_nodes=SMOOTH_NODES, max_gap_cm=MAX_GAP_CM,
                             w_border=W_BORDER, w_stay=W_STAY, solved="all parts together, then each join handed "
                             "over exactly (2026-12-25)"),
               bends=rep,
               where_parts_meet={p: dict(before_mm=before[p]["apart_mm_median"],
                                         after_mm=after.get(p, {}).get("apart_mm_median"),
                                         before_p90_mm=before[p]["apart_mm_p90"],
                                         after_p90_mm=after.get(p, {}).get("apart_mm_p90")) for p in before},
               note="before conforming to the front photo; the build's trial fits every bent part to the front "
                    "photo again and checks it pixel by pixel")
    np.savez_compressed(px.CACHE / "meet_bends.npz", keys=np.array(keys), node=NODE,
                        placed_from=str(g["placed_from"]) if "placed_from" in g.files else "",
                        **{f"bend_{k}": v for k, v in bends.items()}, **{f"hand_{k}": v for k, v in hands.items()})
    (px.OUT / "meet_parts.json").write_text(json.dumps(out, indent=1))
    for p, v in out["where_parts_meet"].items():
        print(f"  {p:>16}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
