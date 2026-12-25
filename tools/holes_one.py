"""Bnuy Anatomy Regularizer, holes step one (docs/REGULARIZER.md suggestion 7; owner: "Scour any and all photos to see
if there is any master, of any kind, of any rank"): every hole in his model tested against every photo of him.

A hole: a cell of his model with no surface (not the cells beside his ears kept empty as approved). Where the hole's
surface would be: his surface around it, carried smoothly across (a harmonic fill of his distance from his middle,
FILL_*), so a hole is closed the way the surface around it runs (not by any photo's outline). Each such spot is then
looked at from every photo's own camera (the front photo and every by_angle photo; expressions never): the photo sees
it if, there, the spot is inside his outline in that picture (a pixel of him with a surface), faces the camera
(cos >= SEE_COS) and the photo's own surface at that pixel is there (within HIDDEN_CM of the spot along its view: not
hidden behind it, and not a surface further back seen past the spot, which happens where he sat differently). This includes pixels of each photo left out of his model earlier (trimmed ears, pixels pulled
in or dropped): the photo's picture is looked at directly.

Output: data/scene/overlay/holes_one.json (each hole: size, place, which photos see how much of it, how squarely) and
.cache/holes_one.npz (per cell: the hole's surface, which photo sees it most squarely, its pixel there). Measuring
only: nothing in his model changes.

Usage: python tools/holes_one.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

SEE_COS = 0.2           # the spot faces the camera at least this much
HIDDEN_CM = (0.3, 0.5, 1.0)   # no more than this behind the photo's own surface (the middle one is used; all reported)
OUT_JSON = ROOT / "data/scene/overlay/holes_one.json"


def fill_surface(r, have):
    """His distance from his middle carried smoothly across the cells without a surface (harmonic: each such cell the
    mean of its four neighbours, his surface around it fixed), wrapping round his middle."""
    R, C = r.shape
    hole = ~have
    idx = -np.ones((R, C), np.int64)
    idx[hole] = np.arange(hole.sum())
    n = int(hole.sum())
    rows, cols, vals = [], [], []
    b = np.zeros(n)
    deg = np.zeros(n)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        yy, xx = np.nonzero(hole)
        ny, nx = yy + dy, (xx + dx) % C
        ok = (ny >= 0) & (ny < R)
        i = idx[yy[ok], xx[ok]]
        ny, nx = ny[ok], nx[ok]
        deg[i] += 1
        j = idx[ny, nx]
        inner = j >= 0
        rows.append(i[inner]); cols.append(j[inner]); vals.append(-np.ones(inner.sum()))
        np.add.at(b, i[~inner], r[ny[~inner], nx[~inner]])
    A = coo_matrix((np.concatenate(vals + [deg]), (np.concatenate(rows + [np.arange(n)]),
                                                   np.concatenate(cols + [np.arange(n)]))), shape=(n, n)).tocsr()
    out = r.copy()
    out[hole] = spsolve(A, b)
    return out


def normals_of(X):
    """Outward normals of a surface given on his grid (rows down from straight up, columns round him)."""
    dc = (np.roll(X, -1, 1) - np.roll(X, 1, 1))
    dr = np.zeros_like(X)
    dr[1:-1] = X[2:] - X[:-2]
    n = np.cross(dr, dc)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
    return n


def main(argv=()) -> int:
    import pixel_models as px
    import who_makes_what as wmw
    z = np.load(px.CACHE / "optimized.npz")
    w = np.load(px.CACHE / "who_makes_what.npz")
    keys = [str(k) for k in z["keys"]]
    own, r = z["own"], z["r"].astype(float)
    centre = np.asarray(z["centre"], float)
    have = (own >= 0) & np.isfinite(r)
    hole = ~have & ~w["keep_empty"]
    rf = fill_surface(np.where(have, r, 0.0), have)
    D = px.cell_dirs()
    X = centre + D * rf[..., None]
    N = normals_of(X)
    N *= np.sign((N * D).sum(-1, keepdims=True) + 1e-12)              # outward
    area = wmw.cell_area(rf) * 100.0                                    # mm2
    hy, hx = np.nonzero(hole)
    Xh, Nh = X[hy, hx], N[hy, hx]
    box = px.his_box()
    K = len(keys)
    best_cos = np.zeros(len(hy)); best_k = -np.ones(len(hy), np.int8)
    best_uv = np.full((len(hy), 2), np.nan, np.float32)
    sees_by = {}
    for k_i, k in enumerate(keys):
        m = px.load(k)
        pl = px.place(m, box)
        proj = px.camera_of(m, pl)
        cam = np.asarray(pl["shift"], float)
        u, v, zc = proj(Xh)
        H_, W_ = m["mask"].shape
        fin = np.isfinite(u) & np.isfinite(v) & (zc > 0)
        ui = np.clip(np.floor(np.nan_to_num(u, nan=-1)).astype(int), -1, W_)
        vi = np.clip(np.floor(np.nan_to_num(v, nan=-1)).astype(int), -1, H_)
        inframe = fin & (ui >= 0) & (ui < W_) & (vi >= 0) & (vi < H_)
        uc, vc = np.clip(ui, 0, W_ - 1), np.clip(vi, 0, H_ - 1)
        his = inframe & m["seen"][vc, uc]
        Xp = px.room(m, pl)[vc, uc]                                     # what the photo shows at that pixel
        zp = proj(Xp)[2]
        view = cam - Xh
        view /= np.maximum(np.linalg.norm(view, axis=1, keepdims=True), 1e-12)
        cosv = (Nh * view).sum(1)
        res = {}
        gap = zc - np.nan_to_num(zp, nan=np.inf)                       # + behind what the photo shows, - in front of it
        for tol in HIDDEN_CM:
            res[tol] = his & (cosv >= SEE_COS) & (np.abs(gap) <= tol)
        s = res[HIDDEN_CM[1]]
        in_front = his & (cosv >= SEE_COS) & (gap < -HIDDEN_CM[1])     # inside its outline, but its surface is further
        better = s & (cosv > best_cos)
        best_cos[better] = cosv[better]; best_k[better] = k_i
        best_uv[better] = np.stack([u[better], v[better]], 1)
        sees_by[k] = {f"hidden_cm_{t}": round(float(area[hy, hx][res[t]].sum()), 1) for t in HIDDEN_CM}
        sees_by[k]["cells"] = int(s.sum())
        sees_by[k]["in_front_of_what_it_shows_mm2"] = round(float(area[hy, hx][in_front].sum()), 1)
        print(f"  {k}: sees {sees_by[k]}", flush=True)
    seen = best_k >= 0
    # the holes, one by one (cells joined round his middle)
    hm = np.zeros(hole.shape, bool); hm[hy, hx] = True
    lab, n = ndi.label(hm)
    for i in range(hole.shape[0]):                                     # join pieces across the wrap round his middle
        a_, b_ = lab[i, 0], lab[i, -1]
        if a_ and b_ and a_ != b_:
            lab[lab == b_] = a_
    seen_map = np.zeros(hole.shape, bool); seen_map[hy[seen], hx[seen]] = True
    holes = []
    for j in np.unique(lab[lab > 0]):
        m = lab == j
        a = float(area[m].sum())
        if a < 0.5:                                                    # under half a mm2: counted, not listed
            continue
        rr, cc = np.nonzero(m)
        d = D[rr, cc].mean(0); d /= np.linalg.norm(d)
        sel = m[hy, hx]
        by = {keys[k]: round(float(area[hy[sel & (best_k == k)], hx[sel & (best_k == k)]].sum()), 1)
              for k in range(K) if (sel & (best_k == k)).any()}
        holes.append(dict(mm2=round(a, 1), cells=int(m.sum()), up_deg=round(float(np.degrees(np.arcsin(d[1]))), 1),
                          round_deg=round(float(np.degrees(np.arctan2(d[0], d[2]))), 1),
                          seen_mm2=round(float(area[m & seen_map].sum()), 1), best_photo_mm2=by,
                          unseen_mm2=round(float(area[m & ~seen_map].sum()), 1)))
    holes.sort(key=lambda h: -h["mm2"])
    total = float(area[hole].sum())
    rep = dict(about=__doc__.split("\n\n")[0], status="first pass, not yet verified by the owner; measuring only",
               settings=dict(see_cos=SEE_COS, hidden_cm=HIDDEN_CM),
               photos_used=keys, holes_mm2=round(total, 1), hole_cells=int(hole.sum()),
               kept_empty_by_his_ears_mm2=round(float(area[~have & w["keep_empty"]].sum()), 1),
               seen_by_a_photo_mm2=round(float(area[hy[seen], hx[seen]].sum()), 1),
               seen_by_no_photo_mm2=round(float(area[hy[~seen], hx[~seen]].sum()), 1),
               best_photo_mm2={keys[k]: round(float(area[hy[best_k == k], hx[best_k == k]].sum()), 1)
                               for k in range(K) if (best_k == k).any()},
               sees_by_photo_mm2=sees_by, holes=holes)
    OUT_JSON.write_text(json.dumps(rep, indent=1))
    np.savez_compressed(px.CACHE / "holes_one.npz", hole=hole, r_fill=rf.astype(np.float32), hy=hy, hx=hx,
                        best_k=best_k, best_cos=best_cos.astype(np.float32), best_uv=best_uv, normals=N.astype(np.float32))
    print(json.dumps({k: v for k, v in rep.items() if k not in ("holes", "sees_by_photo_mm2", "about")}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
