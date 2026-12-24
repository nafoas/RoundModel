"""Bnuy Anatomy Regularizer step 0b, part 2: his shape. Each part of him bent gently so it meets its neighbours where
they join (owner, 2026-12-24, "One photo per part, no ranks": "Neighbours agree. Where two parts meet, they are shaped
to meet ... A disagreement is settled by making the two parts consistent, never by which photo wins").

- The front photo never moves ("his anchor bnuy self, must still never change upon any circumstances"); a part that
  meets it is bent all the way onto it.
- Two other parts meet halfway: each is bent to the middle of the two surfaces, so neither wins.
- His ears are not bent (kept exactly as now), nor photo 10's peets (approved).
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
BAND = 2                 # cells either side of a border where the two parts are asked to meet
MAX_GAP_CM = 4.0         # farther apart than this is not the same surface (as BEND_MAX_CM): not asked to meet
W_BORDER = 1000.0        # meeting at the borders: firm
W_STAY = 1e-3            # elsewhere: only the gentlest field (it keeps the system well posed)
W_PIN = 1e4              # his ears and photo 10's peets: not bent (pinned one node wider, so nothing leaks in)
FRONT_HEAD_ON = 0.5      # a part meets the front photo only where the front photo saw that spot at least this
                         # head-on (cos), as the earlier bends (BEND_HEAD_ON): its edge pixels, seen edge-on, have a
                         # guessed depth (at his top they stand 13-14 mm past his outline as 04 and 06 see him) and
                         # stay exactly as they are now


def targets(lab, r, k, cos0=None, front=0):
    """Where part k meets another part: per cell of k near the border, how far k must move (cm): all the way onto the
    front photo (where it saw that spot at least FRONT_HEAD_ON head-on: `cos0`), halfway to any other photo. NaN
    elsewhere."""
    R, C = lab.shape
    num = np.zeros((R, C)); den = np.zeros((R, C))
    mine = lab == k
    rk = r[k]
    for dy, dx in [(a, 0) for a in range(-BAND, BAND + 1) if a] + [(0, a) for a in range(-BAND, BAND + 1) if a]:
        lj = np.full((R, C), -1)
        rj = np.full((R, C), np.nan)
        ys = slice(max(dy, 0), R + min(dy, 0)); yd = slice(max(-dy, 0), R + min(-dy, 0))
        lj[yd] = np.roll(lab, -dx, 1)[ys]
        idx = np.clip(lj, 0, None)
        rr = np.roll(r, -dx, 2)[:, ys]                            # every photo's surface at the neighbouring cell
        rj[yd] = np.take_along_axis(rr, np.clip(np.roll(lab, -dx, 1)[ys], 0, None)[None], 0)[0]
        ok = mine & (lj >= 0) & (lj != k) & np.isfinite(rj) & np.isfinite(rk)
        if cos0 is not None:
            cj = np.zeros((R, C)); cj[yd] = np.roll(np.nan_to_num(cos0), -dx, 1)[ys]
            ok &= (lj != front) | (cj >= FRONT_HEAD_ON)
        gap = rj - rk
        ok &= np.abs(gap) < MAX_GAP_CM
        e = np.where(lj == front, gap, 0.5 * gap)
        num[ok] += e[ok]; den[ok] += 1
        del idx
    return np.where(den > 0, num / np.maximum(den, 1), np.nan)


def solve(e, pin, have, rmed):
    """The gentlest bend on the node grid: membrane smoothness (horizontal links weighted for the sphere, wrapping
    round his middle), firm at the borders (e), pinned to 0 where `pin`. Only nodes where the photo has a surface.
    Returns (R // NODE, C // NODE) cm, NaN where the photo has none."""
    R, C = e.shape
    Rn, Cn = R // NODE, C // NODE
    blk = lambda a: a[:Rn * NODE, :Cn * NODE].reshape(Rn, NODE, Cn, NODE)
    fin = np.isfinite(e)
    cnt = blk(fin).sum((1, 3)); s = blk(np.nan_to_num(e)).sum((1, 3))
    eb = np.where(cnt > 0, s / np.maximum(cnt, 1), 0.0)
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
    wd = (wb + wp + W_STAY)[on]
    A = sparse.diags(wd + lam * deg) + lam * L
    rhs = (wb * eb)[on]
    d = spsolve(A.tocsc(), rhs)
    out = np.full((Rn, Cn), np.nan); out[on] = d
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


def at_points(dn, X, centre):
    """A node-grid bend at room points (each by its own cell); 0 where the bend has no value."""
    shape = px.grid_shape()
    full = at_cells(dn, shape)
    ok = np.all(np.isfinite(X), axis=-1)
    out = np.full(X.shape[:-1], np.nan)
    _, row, col = px.to_cells(X[ok], centre)
    out[ok] = full[np.clip(row.astype(int), 0, shape[0] - 1), np.clip(col.astype(int), 0, shape[1] - 1) % shape[1]]
    return out


def main(argv) -> int:
    g = np.load(px.CACHE / "placed_grids.npz")
    w = np.load(px.CACHE / "who_makes_what.npz")
    z = np.load(px.CACHE / "optimized.npz")
    keys = [str(k) for k in w["keys"]]
    lab = w["own"]
    K = len(keys)
    r = np.stack([g[f"r_{k}"].astype(float) for k in keys])
    r[0] = np.where(z["own"] == 0, z["r"], np.nan)                       # the front photo as his model has it
    ears = w["ears"]
    peets = g["peets_10"] if "peets_10" in g.files else np.zeros(lab.shape, bool)
    cos0 = np.where(lab == 0, g["cos_anchor"].astype(float), np.nan)
    bends, rep = {}, {}
    r_after = r.copy()
    for i, k in enumerate(keys):
        if i == 0 or not (lab == i).any():
            continue
        e = targets(lab, r, i, cos0)
        pin = ears | (peets if k == "10" else False)
        dn = solve(e, pin, np.isfinite(r[i]), float(np.nanmedian(r[i])))
        d = at_cells(dn, lab.shape)
        bends[k] = dn.astype(np.float32)
        r_after[i] = r[i] + d
        part = lab == i
        rep[k] = dict(border_cells_asked=int(np.isfinite(e).sum()),
                      asked_mm_median=round(float(np.nanmedian(np.abs(e))) * 10, 1) if np.isfinite(e).any() else 0,
                      bent_mm_in_its_part=dict(median=round(float(np.median(d[part])) * 10, 1),
                                               most_in=round(float(d[part].min()) * 10, 1),
                                               most_out=round(float(d[part].max()) * 10, 1)),
                      bent_in_ears_or_pinned_mm_max=round(float(np.abs(d[pin]).max()) * 10, 3)
                      if pin.any() else 0.0)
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
               settings=dict(node_cells=NODE, band_cells=BAND, max_gap_cm=MAX_GAP_CM, w_border=W_BORDER,
                             w_stay=W_STAY, w_pin=W_PIN),
               bends=rep,
               where_parts_meet={p: dict(before_mm=before[p]["apart_mm_median"],
                                         after_mm=after.get(p, {}).get("apart_mm_median"),
                                         before_p90_mm=before[p]["apart_mm_p90"],
                                         after_p90_mm=after.get(p, {}).get("apart_mm_p90")) for p in before},
               note="before conforming to the front photo; the build's trial fits every bent part to the front "
                    "photo again and checks it pixel by pixel")
    np.savez_compressed(px.CACHE / "meet_bends.npz", keys=np.array(keys), node=NODE,
                        placed_from=str(g["placed_from"]) if "placed_from" in g.files else "",
                        **{f"bend_{k}": v for k, v in bends.items()})
    (px.OUT / "meet_parts.json").write_text(json.dumps(out, indent=1))
    for p, v in out["where_parts_meet"].items():
        print(f"  {p:>16}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
