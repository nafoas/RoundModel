"""Regularizer step 4, measured first: his fur grain on each side of every join, on his model as built.

Owner rule 3: no hard cuts; the fur grain, colour and shape made to really line up. Owner, 2026-12-26: "There can't be
bnuy seams". Before anything is lined up, this measures how far it is out, and in which way:
 - each side's grain: his model's own colours (Fullbright L*), each photo's own cells only, a structure tensor over
   GRAIN_MM on his surface (rows and columns each by their own size in mm); its direction where the strands run;
 - per join (two photos' cells side by side, at least MIN_CELLS): the angle between the two sides' grains, and each
   side's angle from the join's own direction (the join's cells over JOIN_MM);
 - the viewing test: each camera's "away" direction on his surface at the join (from the camera to the spot, laid
   flat on his surface). Where the grains differ by over 30 deg and the two cameras' away-directions lie on opposite
   sides of the grain between them, does each side lean toward its own camera's away-direction?
Cells near what is kept exactly (border_blend.protected_cells) are not measured. The front photo is drawn from its own
pixels outside this layer, so its joins are not in it. Nothing is changed.

    python tools/grain_joins.py        # -> data/scene/overlay/grain_joins.json
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pixel_models as px  # noqa: E402
import fine_surface as fs  # noqa: E402

REPORT = Path(__file__).resolve().parent.parent / "data/scene/overlay/grain_joins.json"
GRAIN_MM = 1.0
JOIN_MM = 1.5
MIN_CELLS = 200
COH_MIN = 0.05


def wrap(x):
    """An angle between two strand directions (a strand has no head or tail): into (-90, 90] deg, in radians."""
    return 0.5 * np.arctan2(np.sin(2 * x), np.cos(2 * x))


class Model:
    def __init__(self):
        import border_blend as bb
        self.bb = bb
        self.fine, self.z = bb.load_model()
        f = self.fine
        self.keys = [str(k) for k in f["keys"]]
        self.centre = np.asarray(f["centre"], float)
        self.R, self.C = fs.shape()
        R, C = self.R, self.C
        self.own, self.keep, self.r = f["own"], f["keep"], f["r"]
        prot_c, _ = bb.protected_cells(self.z)
        self.prot = np.repeat(np.repeat(prot_c, fs.F, 0), fs.F, 1)
        cd = np.radians(fs.cell_deg())
        lat = np.radians(90 - (np.arange(R) + 0.5) * fs.cell_deg())
        rm = np.nanmedian(np.where(self.keep, self.r, np.nan), axis=1) * 10 * cd
        self.row_mm = np.where(np.isfinite(rm), rm, np.nanmedian(rm))
        self.col_mm = self.row_mm * np.maximum(np.cos(lat), 1e-3)
        self.L = np.zeros((R, C), np.float32)
        for r0 in range(0, R, 240):
            self.L[r0:r0 + 240] = fs.lab_of(f["rgb_fullbright"][r0:r0 + 240].reshape(-1, 3).astype(float))[:, 0] \
                .reshape(-1, C)

    def joins(self):
        """{(a, b): (cells on a's side, cells on b's side)}: neighbouring fine cells of two photos, a < b."""
        bb, own, keep = self.bb, self.own, self.keep
        out = {}
        for dy, dx in ((0, 1), (1, 0)):
            o2 = bb.shifted(own, dy, dx, -1)
            k2 = bb.shifted(keep, dy, dx, False)
            m = keep & k2 & (own != o2) & (own >= 0) & (o2 >= 0)
            rr, cc = np.nonzero(m)
            r2, c2 = rr + dy, (cc + dx) % self.C
            oa, ob = own[rr, cc], own[r2, c2]
            for a, b in set(zip(oa.tolist(), ob.tolist())):
                sel = (oa == a) & (ob == b)
                A_ = np.stack([rr[sel], cc[sel]], 1)
                B_ = np.stack([r2[sel], c2[sel]], 1)
                key, (P, Q) = ((a, b), (A_, B_)) if a < b else ((b, a), (B_, A_))
                pa, pb = out.get(key, (np.zeros((0, 2), int), np.zeros((0, 2), int)))
                out[key] = (np.concatenate([pa, P]), np.concatenate([pb, Q]))
        return {k: v for k, v in out.items() if len(v[0]) >= MIN_CELLS}

    def tensor(self, i, rows):
        """Photo i's grain on its own cells over rows (and a margin): (first row, direction, coherence)."""
        R = self.R
        r0, r1 = max(0, rows[0] - 40), min(R, rows[1] + 41)
        Ls = self.L[r0:r1].astype(float)
        v = (self.keep & (self.own == i))[r0:r1]
        rm, cm = self.row_mm[r0:r1], self.col_mm[r0:r1]
        vx = v & np.roll(v, 1, 1) & np.roll(v, -1, 1)
        vy = v.copy()
        vy[1:-1] &= v[:-2] & v[2:]
        vy[[0, -1]] = False
        gx = np.where(vx, (np.roll(Ls, -1, 1) - np.roll(Ls, 1, 1)) / 2 / cm[:, None], 0)
        gy = np.zeros_like(Ls)
        gy[1:-1] = (Ls[2:] - Ls[:-2]) / 2 / rm[1:-1, None]
        gy = np.where(vy, gy, 0)
        w = (vx & vy).astype(float)
        J = [gx * gx * w, gx * gy * w, gy * gy * w, w]
        sr = GRAIN_MM / float(np.median(rm))
        groups = np.round(np.log(GRAIN_MM / np.maximum(cm, 1e-6)) * 20).astype(int)
        for n_, j in enumerate(J):
            j = ndi.gaussian_filter1d(j, sr, axis=0, mode="nearest")
            for g in np.unique(groups):
                rows_ = groups == g
                j[rows_] = ndi.gaussian_filter1d(j[rows_], float(np.exp(g / 20)), axis=1, mode="wrap")
            J[n_] = j
        jxx, jxy, jyy, ww = J
        th = 0.5 * np.arctan2(2 * jxy, jxx - jyy) + np.pi / 2           # along the strands, (east, south) in mm
        coh = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / np.maximum(jxx + jyy, 1e-9)
        return r0, th, np.where(ww > COH_MIN, coh, 0)

    def frame(self, rr, cc):
        """Unit east and south directions on his surface at fine cells."""
        R, C = self.R, self.C
        e = fs.dirs_of(rr, (cc + 1) % C) - fs.dirs_of(rr, (cc - 1) % C)
        s = fs.dirs_of(np.minimum(rr + 1, R - 1), cc) - fs.dirs_of(np.maximum(rr - 1, 0), cc)
        return e / np.linalg.norm(e, axis=1, keepdims=True), s / np.linalg.norm(s, axis=1, keepdims=True)


def cameras(keys, centre):
    """Each photo's camera in his room (its placement's origin, moved by stage A's move)."""
    import seam_optimizer as so
    box = px.his_box()
    moves = {k: np.array(v) for k, v in json.loads((px.CACHE / "stage_a_moves.json").read_text())["moves"].items()}
    return {k: so.move(np.asarray(px.place(px.load(k), box)["shift"], float)[None], moves[k], centre)[0]
            for k in keys if k != "anchor"}


def run():
    from scipy.spatial import cKDTree
    t0 = time.time()
    M = Model()
    keys = M.keys
    cam = cameras(keys, M.centre)
    out = dict(about=__doc__.split("\n\n")[0], parameters=dict(grain_mm=GRAIN_MM, join_mm=JOIN_MM,
                                                                min_cells=MIN_CELLS), joins={})
    for (a, b), (ca, cb) in sorted(M.joins().items()):
        ka, kb = keys[a], keys[b]
        rows = (int(min(ca[:, 0].min(), cb[:, 0].min())), int(max(ca[:, 0].max(), cb[:, 0].max())))
        ra, tha, cha = M.tensor(a, rows)
        rb, thb, chb = M.tensor(b, rows)
        ta, wa = tha[ca[:, 0] - ra, ca[:, 1]], cha[ca[:, 0] - ra, ca[:, 1]]
        tb, wb = thb[cb[:, 0] - rb, cb[:, 1]], chb[cb[:, 0] - rb, cb[:, 1]]
        ok = (wa > 0) & (wb > 0) & ~M.prot[ca[:, 0], ca[:, 1]] & ~M.prot[cb[:, 0], cb[:, 1]]
        o = dict(join_fine_cells=int(len(ca)), measured=int(ok.sum()))
        if ok.sum() < 50:
            o["not_measured"] = "fewer than 50 cells away from what is kept exactly (his peets, dark fur, ears)"
            out["joins"][f"{ka}|{kb}"] = o
            continue
        ca_, ta, tb, wa, wb = ca[ok], ta[ok], tb[ok], wa[ok], wb[ok]
        diff = wrap(tb - ta)
        deg = np.degrees(np.abs(diff))
        w = wa * wb
        srt = np.argsort(deg)
        cw = np.cumsum(w[srt]) / w.sum()
        # the join's own direction (its cells' layout within JOIN_MM)
        P = np.stack([ca_[:, 1] * M.col_mm[ca_[:, 0]], ca_[:, 0] * M.row_mm[ca_[:, 0]]], 1).astype(float)
        tree = cKDTree(P)
        jd = np.zeros(len(P))
        for j_, ids in enumerate(tree.query_ball_point(P, JOIN_MM)):
            if len(ids) >= 3:
                Q = P[ids] - P[ids].mean(0)
                jd[j_] = np.arctan2(*np.linalg.eigh(Q.T @ Q)[1][::-1, -1])
        rel_a, rel_b = np.degrees(np.abs(wrap(ta - jd))), np.degrees(np.abs(wrap(tb - jd)))
        o.update(grain_difference_deg=dict(weighted_median=round(float(deg[srt][np.searchsorted(cw, 0.5)]), 1),
                                           median=round(float(np.median(deg)), 1),
                                           p90=round(float(np.percentile(deg, 90)), 1),
                                           share_over_20=round(float((deg > 20).mean()), 2)),
                 from_join_direction_deg={ka: round(float(np.median(rel_a)), 1), kb: round(float(np.median(rel_b)), 1)},
                 coherence_median={ka: round(float(np.median(wa)), 2), kb: round(float(np.median(wb)), 2)})
        if ka != "anchor" and kb != "anchor":
            rr, cc = ca_[:, 0], ca_[:, 1]
            d = fs.dirs_of(rr, cc)
            X = M.centre + M.r[rr, cc, None].astype(float) * d
            E, S = M.frame(rr, cc)

            def away(k):
                v = X - cam[k]
                v = v - (v * d).sum(1, keepdims=True) * d
                return np.arctan2((v * S).sum(1), (v * E).sum(1))
            mid = ta + diff / 2                                     # the grain between them (the smaller turn)
            da = wrap(ta - mid)
            pa, pb = wrap(away(ka) - mid), wrap(away(kb) - mid)
            opp = np.sign(pa) != np.sign(pb)
            big = deg > 30
            sel = big & opp
            o["viewing_test"] = dict(
                over_30_deg_and_cameras_on_opposite_sides=int(sel.sum()),
                each_side_leans_toward_its_own_cameras_away_direction=(
                    round(float((np.sign(da[sel]) == np.sign(pa[sel])).mean()), 2) if sel.any() else None))
        out["joins"][f"{ka}|{kb}"] = o
        print(f"  {ka}|{kb}: {o} ({time.time() - t0:.0f}s)", flush=True)
    return out


def main(argv) -> int:
    rep = run()
    REPORT.write_text(json.dumps(rep, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
