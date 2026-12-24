"""Bnuy Anatomy Regularizer step 0b, part 1: which photo makes each part of him (owner, 2026-12-24, "One photo per
part, no ranks": "opting for one angle for each section of him, no angle extending too far or being chopped up and
mangled. An angle for his back, an angle for his belly, etc.").

- The front photo's part: every cell the front camera makes in his model now. It never changes.
- His ears stay exactly as his model has them now (photo and surface; nothing added). His peets keep their
  approved photos (the front photo, 10).
- Every other cell starts with the photo that sees it most squarely (how head-on its camera saw that spot).
- Then the parts are made whole: every change of photo between neighbouring cells has a price, higher where the two
  photos' surfaces disagree there (so the borders go where neighbours agree best), and pieces still left apart are
  handed to the photo around them, if it sees them.

Choosing and measuring only: no photo is traced or cut out, and his model does not change until the owner approves.
Reads .cache/placed_grids.npz (`seam_optimizer.py --reuse-a --placed-only`) and .cache/optimized.npz.
Writes .cache/who_makes_what.npz and data/scene/overlay/who_makes_what.json (with how far apart neighbouring
parts' surfaces are where they meet: what the bending step has to close).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pixel_models as px  # noqa: E402

COS_MIN = 0.15          # a photo that sees a spot more edge-on than this (81 deg) does not make it
PRICE = 0.3             # the price of a change of photo between two neighbouring cells (squareness runs 0..1)
STEP_CM = 0.3           # ... doubled where the two photos' surfaces are this far apart there
SWEEPS = 40
MIN_PIECE_CM2 = 0.5     # a piece smaller than this, apart from its photo's main part, goes to the photo around it


def cell_area(r):
    el = np.radians(90 - (np.arange(r.shape[0]) + 0.5) * px.CELL_DEG)[:, None]
    return (np.radians(px.CELL_DEG) * np.nan_to_num(r)) ** 2 * np.cos(el)


def neighbours(a, fill):
    """The four neighbours of every cell: up, down (no wrap at the poles), left, right (round his middle)."""
    up = np.vstack([np.full((1,) + a.shape[1:], fill, a.dtype), a[:-1]])
    down = np.vstack([a[1:], np.full((1,) + a.shape[1:], fill, a.dtype)])
    return up, down, np.roll(a, 1, 1), np.roll(a, -1, 1)


def choose(r, cos, sees, fixed, price=PRICE, step_cm=STEP_CM, sweeps=SWEEPS):
    """r, cos, sees: (K, R, C) per photo; fixed: (R, C) label or -1 (free). Returns the label per cell (-1: no photo
    sees it). Each free cell: the photo with the least (1 - squareness) + price x (1 + surface step / step_cm) summed
    over the neighbours that have another photo; updated in a checkerboard until nothing changes."""
    K, R, C = r.shape
    data = np.where(sees, 1.0 - np.nan_to_num(cos), np.inf)
    free = fixed == -1
    lab = np.where(free, np.argmin(data, 0), np.maximum(fixed, -1))
    lab = np.where(free & ~np.isfinite(data.min(0)), -1, lab)
    rr = np.nan_to_num(r)
    parity = (np.add.outer(np.arange(R), np.arange(C)) % 2).astype(bool)
    for it in range(sweeps):
        changed = 0
        for par in (False, True):
            R_now = np.where(lab >= 0, np.take_along_axis(rr, np.clip(lab, 0, None)[None], 0)[0], np.nan)
            nl = neighbours(lab, -1); nr = neighbours(R_now, np.nan)
            cost = data.copy()
            for l_n, r_n in zip(nl, nr):
                other = (l_n[None] >= 0) & (l_n[None] != np.arange(K)[:, None, None])
                step = np.abs(rr - np.nan_to_num(r_n)[None])
                cost += np.where(other, price * (1.0 + step / step_cm), 0.0)
            best = np.argmin(cost, 0)
            ok = np.isfinite(cost.min(0))
            upd = free & ok & (parity == par) & (best != lab)
            lab = np.where(upd, best, lab); changed += int(upd.sum())
        if changed == 0:
            break
    return lab, it + 1


def pieces(lab, k):
    """Connected pieces of photo k's part (4-neighbour, joined round his middle)."""
    m = lab == k
    pl, n = ndi.label(m)
    if n and m[:, 0].any() and m[:, -1].any():                    # join across the seam at the back of the grid
        a, b = pl[:, 0], pl[:, -1]
        for x, y in set(zip(a[(a > 0) & (b > 0)], b[(a > 0) & (b > 0)])):
            if x != y:
                pl[pl == y] = x
    ids = np.unique(pl[pl > 0])
    return pl, ids


def absorb(lab, sees, fixed, area, min_cm2=MIN_PIECE_CM2):
    """Pieces apart from their photo's main part, smaller than min_cm2, go to the photo around them where it sees
    them (grown in from their edge); a piece nothing around it sees stays, and is reported."""
    kept = []
    K = sees.shape[0]
    R, C = lab.shape
    for k in range(K):
        pl, ids = pieces(lab, k)
        if len(ids) < 2:
            continue
        sizes = ndi.sum(area, pl, ids)
        main = ids[int(np.argmax(sizes))]
        objs = ndi.find_objects(pl)
        for i, size in zip(ids, sizes):
            if i == main or size >= min_cm2:
                continue
            sl = objs[i - 1]
            if sl is None:
                continue
            ys = slice(max(sl[0].start - 2, 0), min(sl[0].stop + 2, R))
            xs = slice(max(sl[1].start - 2, 0), min(sl[1].stop + 2, C)) if sl[1].stop - sl[1].start < C // 2 \
                else slice(0, C)
            sub = lab[ys, xs].copy(); sub_sees = sees[:, ys, xs]
            cells = (pl[ys, xs] == i) & (fixed[ys, xs] == -1)
            for _ in range(200):
                if not cells.any():
                    break
                votes = np.zeros((K,) + sub.shape)
                for l_n in neighbours(sub, -1):
                    for j in range(K):
                        if j != k:
                            votes[j] += (l_n == j)
                votes = np.where(sub_sees, votes, 0)
                best = np.argmax(votes, 0); has = votes.max(0) > 0
                go = cells & has
                if not go.any():
                    break
                sub = np.where(go, best, sub); cells &= ~go
            lab[ys, xs] = sub
            if cells.any():
                kept.append(dict(photo=int(k), cm2=round(float(area[ys, xs][cells].sum()), 3)))
    return lab, kept


def border_steps(keys, lab, r, min_cells=300):
    """Where two parts meet: both photos' surfaces at the same border cell, how far apart (mm), per pair of photos."""
    pairs = {}
    for l1, l2 in ((lab[:-1], lab[1:]), (lab, np.roll(lab, -1, 1))):
        ii, jj = np.nonzero((l1 >= 0) & (l2 >= 0) & (l1 != l2))
        a, b = l1[ii, jj], l2[ii, jj]
        d = np.abs(r[a, ii, jj] - r[b, ii, jj])
        for x, y, v in zip(a, b, d):
            pairs.setdefault(" & ".join(sorted((keys[x], keys[y]))), []).append(v)
    out = {}
    for key, ds in sorted(pairs.items(), key=lambda t: -len(t[1])):
        ds = np.array(ds); f = np.isfinite(ds)
        if len(ds) >= min_cells and f.any():
            out[key] = dict(border_cells=len(ds), both_photos_there=round(float(f.mean()), 2),
                            apart_mm_median=round(float(np.median(ds[f])) * 10, 1),
                            apart_mm_p90=round(float(np.percentile(ds[f], 90)) * 10, 1))
    return out


def report(keys, lab, area, label="now"):
    out = {}
    for i, k in enumerate(keys):
        pl, ids = pieces(lab, i)
        if not len(ids):
            continue
        sizes = sorted((area[pl == j].sum() for j in ids), reverse=True)
        out[k] = dict(cm2=round(float(sum(sizes)), 1), pieces=len(ids),
                      main_piece_share=round(float(sizes[0] / sum(sizes)), 3),
                      pieces_under_0_1_cm2=int(sum(s < 0.1 for s in sizes)))
    return out


def main(argv) -> int:
    g = np.load(px.CACHE / "placed_grids.npz")
    z = np.load(px.CACHE / "optimized.npz")
    keys = [str(k) for k in g["keys"]]
    assert keys == [str(k) for k in z["keys"]]
    K = len(keys)
    r = np.stack([g[f"r_{k}"].astype(float) for k in keys])
    cos = np.stack([g[f"cos_{k}"].astype(float) for k in keys])
    out = np.stack([g[f"out_{k}"] for k in keys])
    own_now, r_now = z["own"], z["r"]
    fixed = np.full(own_now.shape, -1)
    fixed[own_now == 0] = 0                                        # the front photo's part: never changes
    r[0] = np.where(own_now == 0, r_now, np.nan)                   # (its surface as his model has it)
    sees = np.isfinite(r) & (np.nan_to_num(cos) >= COS_MIN) & ~out
    sees[0] = own_now == 0
    locked = {}
    ears = np.zeros(own_now.shape, bool)                           # his ears (a Sensitive Bnuy Area, approved from the
    for k in ("anchor", "03", "07"):                               # front photo, 03 and 07): every cell of them stays
        if f"ear_{k}" in g.files:                                  # exactly as his model has it now, photo and surface,
            ears |= g[f"ear_{k}"]                                  # and nothing is added where there is nothing now
    ears = ndi.binary_dilation(ears, iterations=2)
    for i in range(K):
        m = ears & (own_now == i) & (fixed < 0)
        fixed[m] = i; r[i] = np.where(m, r_now, r[i]); sees[i] |= m
    sees &= ~(ears & (own_now < 0))[None]
    no_photo = ears & (own_now < 0)
    fixed[no_photo] = -2
    locked["ears, cells kept as now"] = int((ears & (own_now >= 0)).sum())
    locked["ears, empty now and kept empty"] = int(no_photo.sum())
    if "peets_10" in g.files:                                      # his peets: the front photo and 10
        i = keys.index("10")
        m = g["peets_10"] & np.isfinite(r[i]) & (fixed < 0)
        fixed[m] = i; sees[i] |= m; locked["peets 10"] = int(m.sum())
    r_used = np.where(fixed[None] == np.arange(K)[:, None, None], np.nan_to_num(r), r)
    area_now = cell_area(r_now)
    first = np.where(fixed != -1, np.maximum(fixed, -1), np.where(np.isfinite(np.where(sees, 1 - cos, np.inf).min(0)),
                                                np.argmin(np.where(sees, 1 - cos, np.inf), 0), -1))
    lab, n_sweeps = choose(r_used, cos, sees, fixed)
    R_lab = np.where(lab >= 0, np.take_along_axis(np.nan_to_num(r_used), np.clip(lab, 0, None)[None], 0)[0], np.nan)
    area = cell_area(R_lab)
    lab, kept = absorb(lab, sees, fixed, area)
    R_lab = np.where(lab >= 0, np.take_along_axis(np.nan_to_num(r_used), np.clip(lab, 0, None)[None], 0)[0], np.nan)
    area = cell_area(R_lab)
    rep = dict(
        rule="One photo per part, no ranks (owner, 2026-12-24)",
        settings=dict(cos_min=COS_MIN, price=PRICE, step_cm=STEP_CM, min_piece_cm2=MIN_PIECE_CM2, sweeps=n_sweeps),
        locked_cells=locked,
        now_by_rank=report(keys, own_now, area_now),
        most_squarely_only=report(keys, first, cell_area(np.where(first >= 0, np.take_along_axis(
            np.nan_to_num(r_used), np.clip(first, 0, None)[None], 0)[0], np.nan))),
        new_rule=report(keys, lab, area),
        pieces_kept_nothing_around_sees_them=kept,
        no_photo_sees_cm2=round(float(cell_area(np.nanmax(np.nan_to_num(r_used), 0))[lab < 0].sum()), 2),
        cells_changing_photo=int(((own_now >= 0) & (lab >= 0) & (own_now != lab)).sum()),
        where_parts_meet=border_steps(keys, lab, r_used),
    )
    np.savez_compressed(px.CACHE / "who_makes_what.npz", keys=np.array(keys), own=lab, r=R_lab, first=first,
                        ears=ears, keep_empty=no_photo)
    (px.OUT / "who_makes_what.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k not in ("now_by_rank", "most_squarely_only", "new_rule",
                                                                "pieces_kept_nothing_around_sees_them")}))
    for name in ("now_by_rank", "most_squarely_only", "new_rule"):
        print(name)
        for k, v in rep[name].items():
            print(f"  {k:>6}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
