"""Regularizer step 4: his grain turned to meet at every join, pixel by pixel.

Owner, 2026-12-26: "trial piece turning, combined with a new technique that directly goes pixel by pixel, at his
resolution, changing pixels' tint and orientation to go with the grain directly", then (after the 04|05 trial) "refine
the edges, make sure there is no hard cut between bnuy grains, then apply it and extend it". Measured first
(grain_joins.py): at seven joins the two sides' grain differs by 42-78 deg, and no warp of a photo's pixels can line
that up without squeezing strands thinner. So his fur is turned, not warped. On his flat coat (his fine layer as
built), at every join between two photos at once, within BAND_MM of it:
 1. The grain field. Each photo's grain on its own cells (structure tensor of Fullbright L*, from differences at his
    pixel size, averaged as 3D tensors over his surface, so it means the same everywhere on him, even at the top of
    the grid where its cells are hundreds of times finer than a pixel). At each join the two sides meet at the
    direction between them (smoothed along the join over FIELD_MM); each side turns by its half at the join, less
    further away, none at BAND_MM, and none near what is kept exactly (the front photo, his ears, 10's peets, his
    identity pixels, with border_blend's clear margin) or a photo not turned. Where two of a photo's joins come near
    each other their turns mix over MIX_MM, so there is no line where one join's turn gives way to the other's.
 2. Pieces shaped like locks of his fur (ALONG_MM along the turned grain, ACROSS_MM across), each a whole, rigid
    turn of its own photo's fur on his surface (in 3D), never bent or squeezed (his strands keep their width). Each
    piece's spot on its photo is searched within SHIFT_MM so that it fits what is already laid where they overlap. A
    piece may reach CROSS_MM over the join, so the hand-over between the two photos is cut pixel by pixel too.
 3. Pixel by pixel: where a piece overlaps what is already there, a minimum cut decides for every cell which one it
    shows, so the edges between pieces fall where the two look alike, and along his strands rather than across them
    (ACROSS_COST). Every cell is one pixel of its photo, taken as the build takes pixels: the pixel whose point lies in
    the cell-sized box at the cell's turned spot, coloured as the build coloured that pixel. Never averaged, never
    sharpened or softened. (The first version picked every cell's source on its own and chopped his strands into
    bits; the second copied already-placed cells and rounded twice: PROGRESS 2026-12-26.)
 4. Tint, pixel by pixel, on his Fullbright colour: one correction that makes every step between neighbouring cells
    his fur's own step there: inside a piece the piece's own step; across an edge between pieces or photos the step
    each piece has there itself; at the band's edge the step as built. So no edge is harder than his fur. The photo
    light colouring is the turned Fullbright in each place's own photo light, as built.
Writes .cache/grain_turn/ (the trial layer, maps) and data/scene/overlay/grain_turn.json. Once the owner's switch is
on (--apply), the build does it: tools/seam_optimizer.py -> for_build(), every rebuild.

    python tools/grain_turn.py            # the trial at every join (his model as built, nothing changed in it)
    python tools/grain_turn.py 04 05      # the trial at one join
    python tools/grain_turn.py --draw     # renders for the review sheet
    python tools/grain_turn.py --apply    # the owner's switch: the build turns his grain from now on
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import fft as sfft
from scipy import ndimage as ndi
from scipy import sparse
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pixel_models as px  # noqa: E402
import fine_surface as fs  # noqa: E402

OUT = px.CACHE / "grain_turn"
REPORT = Path(__file__).resolve().parent.parent / "data/scene/overlay/grain_turn.json"
# every join between two photos with fur free to turn (grain_joins.py; the rest lie inside what is kept exactly)
PAIRS = [("06", "09"), ("03", "04"), ("05", "06"), ("06", "07"), ("04", "05"), ("05", "09"), ("07", "09"),
         ("03", "09"), ("04", "09"), ("04", "10")]
# joins with free cells left as built, each with its reason (rule 5: a fix that makes it worse is not applied)
LEFT_AS_BUILT = {"03|10": "trialled 2026-12-26 at every join: on its 84 free join cells (the rest lie in cells kept "
                          "as identity, his shaded lower side) the grain gap went 9.8 -> 13.7 deg and 10's strand "
                          "clarity 0.49 -> 0.28, with no visible gain at 4x; the sides already met within 10 deg"}
BAND_MM = 5.0            # the turn reaches this far on each side (the grain "turned gradually over about 1 cm")
GRAIN_MM = 1.0           # grain measured over this (as grain_joins.py)
FIELD_MM = 2.0           # the turning field: each side's grain over this, and smoothed along the join over this
MIX_MM = 1.0             # two joins of one photo: their turns mix over this where they come near each other
GRAD_MM = 0.08           # strand gradients over +-this (his pixel, 0.16 mm, across): one scale all over him
ALONG_MM = 3.0           # a piece: this long along the turned grain ...
ACROSS_MM = 1.0          # ... and this wide across it (about four strand widths)
OVERLAP = 1.35           # a piece may show this much beyond its middle part, where it fits better than what is there
SHIFT_MM = 1.0           # each piece's spot on its own photo searched within this ...
SHIFT_STEP_MM = 0.15     # ... in steps of this
SEARCH_CELLS = 20000     # a piece's spot searched on at most this many of its cells (where the grid is far finer)
REACH_MM = 2.0           # and no cell's colour from further than this on its own photo
ORIG_DEG = 15.0          # as-built fur counts in a piece's search only while the piece turns less than this
MISS = 400.0             # search cost of a middle cell whose source would be off its own photo (20 L*, squared)
SEAM_SCALE = 20          # colour difference (dE) to a whole number for the minimum cut
FADE_MM = 1.0            # the turn fades to none over this, next to kept cells and photos not turned
CROSS_MM = 1.0           # a piece may reach this far over the join into the other photo's side (the hand-over)
ACROSS_COST = 3.0        # an edge between pieces cutting across his strands costs this much more (they run along)
SEED = 0
MARGIN_MM = BAND_MM + REACH_MM + 2.0


def wrap(x):
    """Angle difference of an axis (period pi) into [-pi/2, pi/2)."""
    return (np.asarray(x) + np.pi / 2) % np.pi - np.pi / 2


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


class Window:
    """Rows of his fine layer, all the way round him (columns wrap), with a true mm chart at every cell."""

    def __init__(self, fine, prot, rows):
        self.r0, self.r1 = int(rows[0]), int(rows[1])
        C = fine["own"].shape[1]
        self.C = C
        g = lambda a: np.asarray(a[self.r0:self.r1])  # noqa: E731
        self.own, self.keep = g(fine["own"]), g(fine["keep"])
        self.rgb_p, self.rgb_b = g(fine["rgb_photo"]), g(fine["rgb_fullbright"])
        self.prot = g(prot)
        h, w = self.own.shape
        self.shape = (h, w)
        self.centre = np.asarray(fine["centre"], float)
        d = fs.dirs_of(np.repeat(np.arange(self.r0, self.r1), w), np.tile(np.arange(w), h)).reshape(h, w, 3)
        r = np.where(self.keep, np.nan_to_num(g(fine["r"]).astype(float)), 0.0)
        m = self.keep.astype(float)
        num = ndi.gaussian_filter(r, 3.0, mode=("nearest", "wrap"))
        den = ndi.gaussian_filter(m, 3.0, mode=("nearest", "wrap"))
        rs = np.where(den > 1e-6, num / np.maximum(den, 1e-6), np.nan)
        rs = np.where(np.isfinite(rs), rs, np.nanmedian(rs))
        self.X = (self.centre + rs[..., None] * d) * 10.0                       # mm
        del d, r, m, num, den
        Xc = (np.roll(self.X, -1, 1) - np.roll(self.X, 1, 1)) / 2
        Xr = np.gradient(self.X, axis=0)
        self.a = np.linalg.norm(Xc, axis=-1)
        ehat = Xc / np.maximum(self.a, 1e-12)[..., None]
        self.b = (Xr * ehat).sum(-1)
        sv = Xr - self.b[..., None] * ehat
        self.c = np.linalg.norm(sv, axis=-1)
        self.ehat = ehat.astype(np.float32)
        self.shat = (sv / np.maximum(self.c, 1e-12)[..., None]).astype(np.float32)
        del Xc, Xr, sv, ehat
        self.c_med = float(np.median(self.c[self.keep])) if self.keep.any() else float(np.median(self.c))
        a_row = np.nanmedian(np.where(self.keep, self.a, np.nan), axis=1)
        self.a_row = np.where(np.isfinite(a_row), a_row, np.median(self.a, axis=1))
        self.kc = np.maximum(1, np.round(GRAD_MM / self.a_row)).astype(int)    # columns for +-GRAD_MM, per row
        self.kr = max(1, int(round(GRAD_MM / self.c_med)))
        self.Lb = fs.lab_of(self.rgb_b.reshape(-1, 3).astype(float)).reshape(h, w, 3).astype(np.float32)
        self.Lp = fs.lab_of(self.rgb_p.reshape(-1, 3).astype(float)).reshape(h, w, 3).astype(np.float32)

    def to_mm(self, dr, dc, rr, cc):
        return self.a[rr, cc] * dc + self.b[rr, cc] * dr, self.c[rr, cc] * dr

    def spots(self, X3):
        """Points on (or just off) his surface, mm -> fractional window (row, col); columns wrap."""
        cd = fs.cell_deg()
        d = X3 / 10.0 - self.centre
        r = np.linalg.norm(d, axis=-1)
        el = np.degrees(np.arcsin(np.clip(d[..., 1] / np.maximum(r, 1e-12), -1, 1)))
        az = np.degrees(np.arctan2(d[..., 0], d[..., 2]))
        return np.stack([(90 - el) / cd - 0.5 - self.r0, ((az + 180) / cd - 0.5) % self.C], -1)

    def gauss_mm(self, x, sigma_mm):
        """Gaussian over sigma_mm on his surface: round him (each row by its own mm per column, periodic), then along
        the rows (edges extended). By FFT, so a wide filter costs the same as a narrow one."""
        x = np.asarray(x, np.float32)
        h, w = self.shape
        F_ = sfft.rfft(x, axis=1, workers=-1)
        f = np.fft.rfftfreq(w)
        sc = sigma_mm / self.a_row
        H = np.exp(-2 * np.pi ** 2 * (sc[:, None] * f[None, :]) ** 2).astype(np.float32)
        F_ *= H.reshape(H.shape + (1,) * (x.ndim - 2))
        y = sfft.irfft(F_, n=w, axis=1, workers=-1)
        del F_
        sr = sigma_mm / self.c_med
        pad = int(4 * sr) + 2
        yp = np.pad(y, [(pad, pad)] + [(0, 0)] * (x.ndim - 1), mode="edge")
        del y
        n = sfft.next_fast_len(yp.shape[0], real=True)
        G = sfft.rfft(yp, n=n, axis=0, workers=-1)
        del yp
        fr = np.fft.rfftfreq(n)
        G *= np.exp(-2 * np.pi ** 2 * (sr * fr) ** 2).astype(np.float32).reshape((-1,) + (1,) * (x.ndim - 1))
        return np.ascontiguousarray(sfft.irfft(G, n=n, axis=0, workers=-1)[pad:pad + h], dtype=np.float32)

    def nconv(self, x, m, sigma_mm):
        """Mean of x over cells m, within sigma_mm (normalised)."""
        mm = m.astype(np.float32)
        if np.ndim(x) == 3:
            mm = mm[..., None]
        num = self.gauss_mm(np.asarray(x, np.float32) * mm, sigma_mm)
        den = self.gauss_mm(np.broadcast_to(mm, np.shape(x)).copy(), sigma_mm)
        return num / np.maximum(den, 1e-9)

    def grain(self, L, m, sigma_mm):
        """Grain along the strands on cells m: angle in each cell's own (e, s) chart, and coherence (0 where not
        measured). Gradients at his pixel size (+-GRAD_MM); averaged as 3D tensors, so the average means the same
        wherever the grid's own directions turn (round the top of the grid)."""
        h, w = self.shape
        L = np.asarray(L, np.float32)
        gc = np.zeros_like(L)
        vx = np.zeros_like(m)
        for k in np.unique(self.kc):
            rows = self.kc == k
            Lr, mr = L[rows], m[rows]
            gc[rows] = (np.roll(Lr, -k, 1) - np.roll(Lr, k, 1)) / (2 * k)
            vx[rows] = mr & np.roll(mr, -k, 1) & np.roll(mr, k, 1)
        kr = self.kr
        gr = np.zeros_like(L)
        gr[kr:-kr] = (L[2 * kr:] - L[:-2 * kr]) / (2 * kr)
        vy = np.zeros_like(m)
        vy[kr:-kr] = m[kr:-kr] & m[2 * kr:] & m[:-2 * kr]
        wt = (vx & vy).astype(np.float32)
        de = (gc / self.a).astype(np.float32)
        ds = ((gr - gc * self.b / self.a) / self.c).astype(np.float32)
        del gc, gr
        T = np.empty((h, w, 7), np.float32)
        comp = ((0, 0), (0, 1), (0, 2), (1, 1), (1, 2), (2, 2))
        for n_, (i, j) in enumerate(comp):
            T[..., n_] = (de * self.ehat[..., i] + ds * self.shat[..., i]) * \
                         (de * self.ehat[..., j] + ds * self.shat[..., j]) * wt
        T[..., 6] = wt
        del de, ds
        T = self.gauss_mm(T, sigma_mm)
        W_ = T[..., 6].copy()
        M = np.empty((h, w, 3, 3), np.float32)
        for n_, (i, j) in enumerate(comp):
            M[..., i, j] = T[..., n_]
            M[..., j, i] = T[..., n_]
        del T
        Me = np.einsum("hwij,hwj->hwi", M, self.ehat)
        Ms = np.einsum("hwij,hwj->hwi", M, self.shat)
        del M
        jee, jes, jss = (Me * self.ehat).sum(-1), (Me * self.shat).sum(-1), (Ms * self.shat).sum(-1)
        del Me, Ms
        th = wrap(0.5 * np.arctan2(2 * jes, jee - jss) + np.pi / 2)
        coh = np.sqrt((jee - jss) ** 2 + 4 * jes ** 2) / np.maximum(jee + jss, 1e-12)
        return th.astype(np.float32), np.where(m & (W_ > 0.05), np.clip(coh, 0, 1), 0.0).astype(np.float32)


def window_rows(fine, cells):
    R = fine["own"].shape[0]
    m = int(np.ceil(MARGIN_MM / 0.06))
    return max(0, int(cells[:, 0].min()) - m), min(R, int(cells[:, 0].max()) + m + 1)


def joins_between(own, keep, A, B):
    """Cells of A next to B, and of B next to A (four neighbours; columns wrap round him)."""
    a, b = keep & (own == A), keep & (own == B)

    def nb(x):
        y = np.roll(x, 1, 1) | np.roll(x, -1, 1)
        y[1:] |= x[:-1]
        y[:-1] |= x[1:]
        return y
    return a & nb(b), b & nb(a)


def smooth_on(points, values, sigma_mm, voxel=0.16):
    """Gaussian average of values over nearby points (3D, mm). Points are first gathered into voxel-sized bits (the
    grid's cells are far finer than a pixel at the top of the grid), so every bit of his surface counts once."""
    key = np.floor(points / voxel).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = np.asarray(inv).ravel()
    n = int(inv.max()) + 1
    v = values.reshape(len(points), -1)
    cnt = np.bincount(inv, minlength=n).astype(float)
    vp = np.stack([np.bincount(inv, points[:, k], n) for k in range(3)], 1) / cnt[:, None]
    vv = np.stack([np.bincount(inv, v[:, k], n) for k in range(v.shape[1])], 1) / cnt[:, None]
    t = cKDTree(vp)
    D = t.sparse_distance_matrix(t, 3 * sigma_mm, output_type="coo_matrix")
    Wm = sparse.coo_matrix((np.exp(-D.data ** 2 / (2 * sigma_mm ** 2)), (D.row, D.col)), shape=D.shape).tocsr()
    Wm = Wm + sparse.identity(n, format="csr")
    s = np.asarray(Wm.sum(1)).ravel()
    out = (Wm @ vv) / s[:, None]
    return out[inv].reshape(values.shape)


def photo_lookups(W_, fine, keys, src_code, sides, points_of=None, log=print):
    """For each side's photo, a lookup from fractional spots (window cells) on its own photo to the cell to copy: the
    photo pixel there (of the sub-pixel points inside the cell-sized box round the spot, the outermost, as the build
    gives each cell the pixel whose point lands in it; else the nearest point), taken as the build colours that pixel:
    from a cell of the same photo the build gave that pixel. One step from the photo, as everywhere else on him.
    lookup(spots) -> (cells (n, 2), has (n,)); where the pixel has no such cell, has is False.
    `points_of(k)` -> (X, seen): the photo's pixels in the room as the build placed them, with the build's own pixel
    per cell in fine["pix"] (in the build); default: border_blend's copy of the build's placing."""
    import border_blend as bb
    h, w = W_.shape
    C = W_.C
    centre = W_.centre
    if points_of is None:
        box = px.his_box()
        moves = {k: np.array(v) for k, v in json.loads((px.CACHE / "stage_a_moves.json").read_text())["moves"].items()}
    looks, rep = {}, {}
    PADR = 6
    for s in sides:
        k = keys[s]
        if points_of is None:
            S = bb.photo_on_fine(k, W_.r0, W_.r1, centre, box, moves)
            X, seen = S["X"], S["seen"]
            srcw = S["src"][W_.r0:W_.r1]
            del S
        else:
            X, seen = points_of(k)
            srcw = np.asarray(fine["pix"][W_.r0:W_.r1]).astype(np.int64)
        pts, par = fs.subpixels(X, seen)
        rc = W_.spots(pts * 10.0)
        inw = (rc[:, 0] > -3) & (rc[:, 0] < h + 2)
        P2 = np.stack([rc[inw, 0] + PADR, rc[inw, 1] % C], 1)
        r_w = np.linalg.norm(pts[inw] - centre, axis=1)
        par_w = par[inw]
        del pts, par, rc
        tree = cKDTree(P2, boxsize=[h + 4 * PADR, C])
        # the cells the photo's points land in, each with its outermost point's pixel (the build's own pick), for
        # spots whose box holds no point: the build then takes the nearest such cell's pixel
        cr = np.floor(P2[:, 0] + 0.5).astype(np.int64)
        cl = np.floor(P2[:, 1] + 0.5).astype(np.int64) % C
        cid = cr * C + cl
        o_ = np.lexsort((-r_w, cid))
        first_ = np.ones(len(o_), bool)
        first_[1:] = cid[o_][1:] != cid[o_][:-1]
        occ = o_[first_]
        occ_tree = cKDTree(np.stack([cr[occ].astype(float), cl[occ].astype(float)], 1) % [h + 4 * PADR, C],
                           boxsize=[h + 4 * PADR, C])
        occ_pix = par_w[occ]
        mine = (src_code == s) & (srcw >= 0)
        rr, cc = np.nonzero(mine)
        pix = srcw[rr, cc]
        upix, first = np.unique(pix, return_index=True)
        top = int(max(par_w.max() if len(par_w) else 0, upix.max() if len(upix) else 0)) + 2
        cell_of = -np.ones((top, 2), np.int64)
        cell_of[upix] = np.stack([rr[first], cc[first]], 1)
        own_pix = np.where(mine, srcw, -1)
        near9 = sorted(((dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1)), key=lambda t: t[0] ** 2 + t[1] ** 2)

        def lookup(f, P2=P2, tree=tree, par_w=par_w, r_w=r_w, cell_of=cell_of, occ_tree=occ_tree,
                   occ_pix=occ_pix, own_pix=own_pix):
            f = np.asarray(f, float).reshape(-1, 2)
            if not len(f):
                return np.zeros((0, 2), np.int64), np.zeros(0, bool)
            q = np.stack([np.clip(f[:, 0] + PADR, 0, h + 4 * PADR - 1e-6), f[:, 1] % C], 1)
            dist, j_ = occ_tree.query(q)
            outp = np.where(dist <= fs.NEAREST_REACH, occ_pix[np.minimum(j_, len(occ_pix) - 1)], -1)
            for n_, ids in enumerate(tree.query_ball_point(q, 0.7072)):
                if ids:
                    ids = np.asarray(ids)
                    dc = (P2[ids, 1] - q[n_, 1] + C / 2) % C - C / 2
                    inb = ids[(np.abs(P2[ids, 0] - q[n_, 0]) < 0.5) & (np.abs(dc) < 0.5)]
                    if len(inb):
                        outp[n_] = par_w[inb[np.argmax(r_w[inb])]]
            # the pixel's colour as the build gave it: from the cell holding that pixel nearest the spot (the spot's
            # own cell or a neighbour, else any cell the build gave that pixel)
            got = np.where(outp[:, None] >= 0, cell_of[np.maximum(outp, 0)], -1)
            done = np.zeros(len(f), bool)
            fr, fc_ = np.round(f[:, 0]).astype(np.int64), np.round(f[:, 1]).astype(np.int64)
            for dr, dc in near9:
                r2, c2 = np.clip(fr + dr, 0, h - 1), (fc_ + dc) % C
                hit = ~done & (outp >= 0) & (own_pix[r2, c2] == outp)
                got[hit] = np.stack([r2[hit], c2[hit]], 1)
                done |= hit
            return got, got[:, 0] >= 0
        samp = np.random.default_rng(SEED).choice(len(rr), min(20000, len(rr)), replace=False)
        g0, h0 = lookup(np.stack([rr[samp], cc[samp]], 1).astype(float))
        rep[k] = dict(own_spot_gives_own_pixel=round(float((h0 & (srcw[g0[:, 0], g0[:, 1]] == pix[samp])).mean()), 4),
                      own_spot_gives_own_cell=round(float((h0 & (g0[:, 0] == rr[samp]) & (g0[:, 1] == cc[samp])).mean()), 4))
        looks[s] = lookup
        del X, seen
    return looks, rep


class Pieces:
    """Rigid turns of a photo's fur on his surface: piece n maps a cell x to the spot
    X_seed + R(-rot) (x - X_seed) + offset, in the seed's tangent plane (3D, mm)."""

    def __init__(self, W_):
        self.W = W_
        self.seed, self.rot, self.off, self.side = [], [], [], []

    def add(self, seed_rc, rot, side):
        self.seed.append((int(seed_rc[0]), int(seed_rc[1])))
        self.rot.append(float(rot))
        self.off.append((0.0, 0.0))
        self.side.append(int(side))

    def freeze(self):
        W_ = self.W
        self.seed_a = np.asarray(self.seed, np.int64).reshape(-1, 2)
        self.rot_a = np.asarray(self.rot)
        self.off_a = np.asarray(self.off, float).reshape(-1, 2)
        self.side_a = np.asarray(self.side, np.int16)
        r, c = self.seed_a[:, 0], self.seed_a[:, 1]
        self.Xs, self.es, self.ss = W_.X[r, c], W_.ehat[r, c].astype(float), W_.shat[r, c].astype(float)

    def spots(self, n, rr, cc, offsets):
        """Piece n's spots for cells (rr, cc), for each offset (k, 2) mm: (k, len, 2)."""
        W_ = self.W
        r, c = self.seed[n]
        Xs, es, ss = W_.X[r, c], W_.ehat[r, c].astype(float), W_.shat[r, c].astype(float)
        v = W_.X[rr, cc] - Xs
        e, s = v @ es, v @ ss
        cr, sn = np.cos(self.rot[n]), np.sin(self.rot[n])
        e2, s2 = cr * e + sn * s, -sn * e + cr * s
        X3 = Xs + (e2[None] + offsets[:, :1])[..., None] * es + (s2[None] + offsets[:, 1:])[..., None] * ss
        return W_.spots(X3)

    def spots_many(self, P, rr, cc):
        """Spots of pieces P (one per cell) for cells (rr, cc), after freeze()."""
        W_ = self.W
        v = W_.X[rr, cc] - self.Xs[P]
        e, s = (v * self.es[P]).sum(1), (v * self.ss[P]).sum(1)
        cr, sn = np.cos(self.rot_a[P]), np.sin(self.rot_a[P])
        e2 = cr * e + sn * s + self.off_a[P, 0]
        s2 = -sn * e + cr * s + self.off_a[P, 1]
        return W_.spots(self.Xs[P] + e2[:, None] * self.es[P] + s2[:, None] * self.ss[P])


def turn_all(fine, prot, keys, pairs, points_of=None, log=print):
    """His grain turned at the joins `pairs` (photo keys), all at once. Returns (window, colours, maps, report)."""
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    pairs_i = [(keys.index(a), keys.index(b)) for a, b in pairs]
    turned = sorted({s for p in pairs_i for s in p})
    own_all, keep_all = np.asarray(fine["own"]), np.asarray(fine["keep"])
    jc = np.zeros(own_all.shape, bool)
    for A, B in pairs_i:
        ja, jb = joins_between(own_all, keep_all, A, B)
        jc |= ja | jb
    W_ = Window(fine, prot, window_rows(fine, np.argwhere(jc)))
    del jc
    h, w = W_.shape
    own, keep, prot_w, X = W_.own, W_.keep, W_.prot, W_.X
    log(f"  window: rows {W_.r0}..{W_.r1}, all {w} columns ({time.time() - t0:.0f}s)")
    sides = {s: keep & (own == s) for s in turned}
    hard = keep & (prot_w | ~np.isin(own, turned))
    L0 = W_.Lb[..., 0]

    # 1. the grain field of every photo turned, and the turn at each of its joins
    field = {}
    for s in turned:
        field[s] = W_.grain(L0, sides[s], FIELD_MM)
        log(f"  grain of {keys[s]} ({time.time() - t0:.0f}s)")
    jp = {s: [] for s in turned}          # per photo: (pair index, its join points 3D, its turn at them)
    join_maps = {}
    turn_rep = {}
    for j, (A, B) in enumerate(pairs_i):
        Ja, Jb = joins_between(own, keep, A, B)
        join_maps[j] = (Ja, Jb)
        pa, pb = np.argwhere(Ja), np.argwhere(Jb)
        if not len(pa) or not len(pb):
            continue
        Pa, Pb = X[pa[:, 0], pa[:, 1]], X[pb[:, 0], pb[:, 1]]
        ta, ca = field[A][0][pa[:, 0], pa[:, 1]], field[A][1][pa[:, 0], pa[:, 1]]
        tb, cb = field[B][0][pb[:, 0], pb[:, 1]], field[B][1][pb[:, 0], pb[:, 1]]
        nb_a = cKDTree(Pb).query(Pa)[1]
        nb_b = cKDTree(Pa).query(Pb)[1]
        # each side's turn to the middle, relative to its own grain (so it means the same in every cell's chart),
        # smoothed along the join on its own side
        for s, P, t_own, c_own, t_oth, c_oth in ((A, Pa, ta, ca, tb[nb_a], cb[nb_a]),
                                                 (B, Pb, tb, cb, ta[nb_b], ca[nb_b])):
            m2 = c_own + c_oth * np.exp(2j * wrap(t_oth - t_own))
            m2s = smooth_on(P, np.stack([m2.real, m2.imag], 1), FIELD_MM)
            jp[s].append((j, P, 0.5 * np.arctan2(m2s[:, 1], m2s[:, 0])))
        turn_rep[f"{pairs[j][0]}|{pairs[j][1]}"] = dict(join_cells=int(len(pa) + len(pb)))
    # each photo's band, and its turn: its joins' turns, mixed where two of them come near each other
    d_join = np.full((h, w), np.inf, np.float32)
    rho = np.zeros((h, w), np.float32)
    E = np.zeros((h, w), bool)
    for s in turned:
        if not jp[s]:
            continue
        rr, cc = np.nonzero(sides[s] & ~prot_w)
        Xs_ = X[rr, cc]
        ds, vals = [], []
        for j, P, delta in jp[s]:
            dd, ii = cKDTree(P).query(Xs_, distance_upper_bound=BAND_MM + 3 * MIX_MM)
            vals.append(np.where(np.isfinite(dd), delta[np.minimum(ii, len(P) - 1)], 0.0))
            ds.append(dd)
        ds, vals = np.stack(ds), np.stack(vals)
        fin = np.isfinite(ds)
        dmin = np.where(fin, ds, np.inf).min(0)
        dmin_f = np.where(np.isfinite(dmin), dmin, 0.0)
        wgt = np.where(fin, np.exp(-(np.where(fin, ds, 0.0) - dmin_f[None]) / MIX_MM), 0.0)
        wgt /= np.maximum(wgt.sum(0), 1e-12)
        band = np.where(fin, 1 - smoothstep(np.where(fin, ds, BAND_MM) / BAND_MM), 0.0)
        raw = (wgt * band * vals).sum(0)
        inb = dmin <= BAND_MM
        E[rr[inb], cc[inb]] = True
        d_join[rr, cc] = np.minimum(d_join[rr, cc], dmin)
        tmp = np.zeros((h, w), np.float32)
        tmp[rr, cc] = raw
        Es = E & (own == s)
        sm = W_.nconv(tmp, Es, 0.5)
        rho[Es] = sm[Es]
        del tmp, sm, ds, vals, wgt, band
    hard_pts = X[hard]
    d_hard = cKDTree(hard_pts).query(X[E], distance_upper_bound=FADE_MM)[0] if len(hard_pts) else np.full(E.sum(), np.inf)
    fade = np.zeros((h, w), np.float32)
    fade[E] = smoothstep(np.minimum(d_hard, FADE_MM) / FADE_MM)
    rho *= fade
    del hard_pts, d_hard
    log(f"  field: {int(E.sum())} cells to turn ({time.time() - t0:.0f}s)")

    # 2. pieces shaped like locks of his fur, along the turned grain; a piece may reach CROSS_MM over its join
    import border_blend as bb
    er, ec = np.nonzero(E)
    N = len(er)
    own_e = own[er, ec].astype(np.int16)
    src_code = np.where(keep & ~prot_w, own, -1).astype(np.int16)
    target = np.zeros((h, w), np.float32)
    for s in turned:
        Es = E & (own == s)
        target[Es] = field[s][0][Es] + rho[Es]
    del field
    Xe = X[er, ec]
    may = {}
    for s in turned:
        m_ = own_e == s
        for j, P, _ in jp[s]:
            A, B = pairs_i[j]
            o = B if s == A else A
            cand = np.nonzero(own_e == o)[0]
            if len(cand):
                dd = cKDTree(P).query(Xe[cand], distance_upper_bound=CROSS_MM)[0]
                m_[cand[np.isfinite(dd)]] = True
        may[s] = m_
    tree = cKDTree(Xe)
    covered = np.zeros(N, bool)
    pieces_list = []
    for i in rng.permutation(N):
        if covered[i]:
            continue
        th = target[er[i], ec[i]]
        t3 = np.cos(th) * W_.ehat[er[i], ec[i]] + np.sin(th) * W_.shat[er[i], ec[i]]
        n3 = -np.sin(th) * W_.ehat[er[i], ec[i]] + np.cos(th) * W_.shat[er[i], ec[i]]
        near = np.asarray(tree.query_ball_point(Xe[i], OVERLAP * ALONG_MM / 2), int)
        near = near[may[own_e[i]][near]]
        dv = Xe[near] - Xe[i]
        q = ((dv @ t3) / (ALONG_MM / 2)) ** 2 + ((dv @ n3) / (ACROSS_MM / 2)) ** 2
        core = near[(q <= 1) & (own_e[near] == own_e[i])]
        covered[core] = True
        pieces_list.append((int(i), core, near[q <= OVERLAP ** 2]))
    del tree
    pieces_list.sort(key=lambda t: (er[t[0]], ec[t[0]]))
    PC = Pieces(W_)
    for i, _, _ in pieces_list:
        PC.add((er[i], ec[i]), rho[er[i], ec[i]], own_e[i])
    n_p = len(pieces_list)
    log(f"  {n_p} pieces ({time.time() - t0:.0f}s)")

    # 3. laid one by one; a minimum cut decides, cell by cell, which piece shows. Cut costs by the length of edge
    #    each cell side stands for (the grid's cells are not square everywhere), and an edge cutting across his
    #    strands (the step between its two cells runs along the grain) costs ACROSS_COST times more
    label = -np.ones(N, np.int64)
    frac = np.stack([er, ec], 1).astype(np.float64)
    src = np.stack([er, ec], 1).astype(np.int64)
    cur = W_.Lb.copy()
    oo = np.arange(-SHIFT_MM, SHIFT_MM + 1e-9, SHIFT_STEP_MM)
    oe_, os_ = np.meshgrid(oo, oo)
    keep_o = oe_ ** 2 + os_ ** 2 <= SHIFT_MM ** 2 + 1e-9
    offs = np.stack([oe_[keep_o], os_[keep_o]], 1)
    offs = offs[np.argsort((offs ** 2).sum(1), kind="stable")]
    area = (W_.a * W_.c).astype(np.float32)
    area_ref = float(np.median(area[E])) if E.any() else 1.0
    regmask = -np.ones((h, w), np.int64)
    laid, skipped, shifts_used = 0, 0, []
    for n_, (i, core, region) in enumerate(pieces_list):
        s = own_e[i]
        rr, cc = er[region], ec[region]
        in_core = np.isin(region, core)
        turned_ = label[region] >= 0
        rm = PC.rot[n_]
        wt_all = np.where(turned_, 1.0, max(0.0, 1 - abs(np.degrees(rm)) / ORIG_DEG)) * area[rr, cc] / area_ref
        # the search, on (at most SEARCH_CELLS of) the piece's cells
        si = np.arange(len(region))
        if len(si) > SEARCH_CELLS:
            si = np.sort(rng.choice(len(region), SEARCH_CELLS, replace=False))
        candf = PC.spots(n_, rr[si], cc[si], offs)
        cand = np.round(candf).astype(np.int64)
        cand[..., 1] %= w
        inw = (cand[..., 0] >= 0) & (cand[..., 0] < h)
        cr_, cc_ = np.clip(cand[..., 0], 0, h - 1), cand[..., 1]
        ok = inw & (src_code[cr_, cc_] == s)
        ok &= np.linalg.norm(X[cr_, cc_] - X[rr[si], cc[si]][None], axis=-1) <= REACH_MM
        wt = wt_all[si]
        newL = W_.Lb[cr_, cc_, 0].astype(np.float64)
        err = np.where(ok, (newL - cur[rr[si], cc[si], 0][None]) ** 2, 0.0) * wt[None]
        miss = ((~ok & in_core[si][None]) * (area[rr[si], cc[si]] / area_ref)[None]).sum(1) * MISS
        cost = (err.sum(1) + miss) / max(float(wt.sum()), 1e-9) + 0.01 * (offs ** 2).sum(1)
        b_ = int(np.argmin(cost))
        del candf, cand, inw, cr_, cc_, ok, newL, err
        # the piece at its spot, on all its cells
        cf = PC.spots(n_, rr, cc, offs[b_:b_ + 1])[0]
        nsrc = np.round(cf).astype(np.int64)
        nsrc[:, 1] %= w
        nok = (nsrc[:, 0] >= 0) & (nsrc[:, 0] < h)
        nsrc[:, 0] = np.clip(nsrc[:, 0], 0, h - 1)
        nok &= src_code[nsrc[:, 0], nsrc[:, 1]] == s
        nok &= np.linalg.norm(X[nsrc[:, 0], nsrc[:, 1]] - X[rr, cc], axis=-1) <= REACH_MM
        regmask[rr, cc] = np.arange(len(region))
        boundary = np.zeros(len(region), bool)
        edges, along, seg = [], [], []
        for st in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            q0, q1 = rr + st[0], (cc + st[1]) % w
            qin = (q0 >= 0) & (q0 < h)
            q0c = np.clip(q0, 0, h - 1)
            oth = regmask[q0c, q1]
            boundary |= qin & (oth < 0) & keep[q0c, q1]
            if st in ((0, 1), (1, 0)):
                both = qin & (oth >= 0)
                u = np.nonzero(both)[0]
                edges.append(np.stack([u, oth[both]], 1))
                e, s_ = W_.to_mm(np.full(len(u), float(st[0])), np.full(len(u), float(st[1])), rr[u], cc[u])
                th = target[rr[u], cc[u]]
                along.append(np.abs(np.cos(th) * e + np.sin(th) * s_) / np.maximum(np.hypot(e, s_), 1e-12))
                # the cell side this edge crosses: a step round him crosses a side c long, a row step a side a long
                seg.append((W_.c if st == (0, 1) else W_.a)[rr[u], cc[u]] / W_.c_med)
        regmask[rr, cc] = -1
        edges, along, seg = np.concatenate(edges), np.concatenate(along), np.concatenate(seg)
        new_lab = W_.Lb[nsrc[:, 0], nsrc[:, 1]].astype(np.float64)
        d = np.where(nok, np.linalg.norm(new_lab - cur[rr, cc], axis=1), 0.0)
        sink = in_core & ~turned_ & nok & ~boundary
        if not sink.any():
            skipped += 1
            continue
        old_side = boundary | ~nok
        cap = np.round(10 * seg * (SEAM_SCALE * (d[edges[:, 0]] + d[edges[:, 1]]) * (1 + ACROSS_COST * along ** 2) + 1)
                       ).astype(np.int64) + 1
        keep_old = bb.min_cut(len(region), edges, cap, np.nonzero(old_side)[0], np.nonzero(sink)[0])
        take = ~keep_old & nok
        label[region[take]] = n_
        src[region[take]] = nsrc[take]
        frac[region[take]] = cf[take]
        cur[rr[take], cc[take]] = new_lab[take]
        PC.off[n_] = (float(offs[b_, 0]), float(offs[b_, 1]))
        laid += 1
        shifts_used.append(float(np.hypot(*offs[b_])))
        if n_ % 1000 == 0:
            log(f"    piece {n_} of {n_p} ({time.time() - t0:.0f}s)")
    PC.freeze()
    del cur, regmask
    shown = np.where(label >= 0, PC.side_a[np.maximum(label, 0)], own_e).astype(np.int16)
    log(f"  laid {laid} pieces, {skipped} not needed; {int((label < 0).sum())} cells as built; "
        f"{int((shown != own_e).sum())} cells show the other photo across a join ({time.time() - t0:.0f}s)")
    looks, pix_rep = photo_lookups(W_, fine, keys, src_code, turned, points_of, log)
    c = src.copy()
    for s in turned:
        sel = np.nonzero((shown == s) & (label >= 0))[0]
        got, has = looks[s](frac[sel])
        c[sel[has]] = got[has]
        pix_rep[keys[s]].update(turned_cells=int(len(sel)), from_the_photo_pixel=int(has.sum()),
                                nearest_cell_instead=int((~has).sum()))
        log(f"  {keys[s]}: {pix_rep[keys[s]]} ({time.time() - t0:.0f}s)")
    E_flat = er * w + ec
    fc = c[:, 0] * w + c[:, 1]
    rgb_b = W_.rgb_b.reshape(-1, 3).copy()
    rgb_b[E_flat] = W_.rgb_b.reshape(-1, 3)[fc]
    copied = rgb_b.reshape(h, w, 3)
    lab_map = -np.ones((h, w), np.int64)
    lab_map[er, ec] = label
    shown_map = own.astype(np.int16).copy()
    shown_map[er, ec] = shown

    # 4. tint, pixel by pixel
    final, tint_rep, edges_rep = seam_tint(W_, E, keep, lab_map, shown_map, copied, PC, looks, log)
    log(f"  tint ({time.time() - t0:.0f}s)")
    maps = dict(E=E, rho=rho, c=c, label=lab_map, shown=shown_map, target=target, d_join=d_join, fade=fade,
                **{f"Ja_{j}": join_maps[j][0] for j in join_maps}, **{f"Jb_{j}": join_maps[j][1] for j in join_maps})
    Xf = X.reshape(-1, 3)
    pdist = np.linalg.norm(Xf[fc] - Xf[E_flat], axis=1)
    rep = dict(cells_turned=int(N), photo_pixels=pix_rep, joins=turn_rep,
               pieces=dict(made=n_p, laid=laid, not_needed=skipped, cells_left_as_built=int((label < 0).sum()),
                           cells_showing_the_other_photo=int((shown != own_e).sum()),
                           shift_mm_median=round(float(np.median(shifts_used)), 2) if shifts_used else None),
               tint=tint_rep, edges=edges_rep,
               pick_distance_mm=dict(median=round(float(np.median(pdist)), 3), max=round(float(pdist.max()), 3)))
    return W_, final, maps, rep


def edge_pairs(keep, E, h, w):
    """Neighbouring cell pairs (round him, then down) with both cells on him and at least one turned."""
    pr, pc = np.nonzero(keep & np.roll(keep, -1, 1) & (E | np.roll(E, -1, 1)))
    yield pr, pc, pr, (pc + 1) % w, (0, 1)
    pr, pc = np.nonzero(keep[:-1] & keep[1:] & (E[:-1] | E[1:]))
    yield pr, pc, pr + 1, pc, (1, 0)


def seam_tint(W_, E, keep, lab_map, shown_map, copied, PC, looks, log=print):
    """The tint, pixel by pixel, on his Fullbright colour: one correction o (Lab) on the turned cells so that every
    step between neighbouring cells is his fur's own step there. Inside a piece that is the piece's own step (what
    was copied); across an edge between two pieces, or between the two photos, it is the step each piece has there
    itself (each piece's colour at the other cell, found as every pixel is found: its photo pixel at the piece's
    turned spot), the mean of the two; at the band's edge, the step as built. Least squares over all steps, each
    weighted by its true shape on his surface (the side it crosses over the step it spans); cells outside the band
    keep their colour. So there is no edge anywhere that is harder than his fur, and every piece keeps its own
    detail. The photo-light colouring is then the turned Fullbright in each place's own light (the photo's light at
    that cell, as built: photo / Fullbright, which is smooth to under 0.1% over 0.5 mm)."""
    from scipy.sparse.linalg import splu
    h, w = W_.shape
    idx = -np.ones((h, w), np.int64)
    er, ec = np.nonzero(E)
    idx[er, ec] = np.arange(len(er))
    Lb = W_.Lb
    Lc = fs.lab_of(copied.reshape(-1, 3).astype(float)).reshape(h, w, 3).astype(np.float32)

    def content(L, rr, cc):
        """Piece L's Fullbright colour at cells (as built where L < 0); NaN where it has none."""
        out = np.full((len(rr), 3), np.nan)
        asb = L < 0
        out[asb] = Lb[rr[asb], cc[asb]]
        sides_ = PC.side_a[np.maximum(L, 0)]
        for s in np.unique(sides_[~asb]):
            pc = np.nonzero(~asb & (sides_ == s))[0]
            got, has = looks[s](PC.spots_many(L[pc], rr[pc], cc[pc]))
            out[pc[has]] = Lb[got[has, 0], got[has, 1]]
        return out

    rows, cols, vals = [], [], []
    rhs = np.zeros((len(er), 3))
    counts = dict(steps_inside=0, edges_between_pieces=0, edges_between_photos=0, edges_without_a_step_of_their_own=0)
    for pr, pc, qr, qc, st in edge_pairs(keep, E, h, w):
        ip, iq = idx[pr, pc], idx[qr, qc]
        lp, lq = lab_map[pr, pc], lab_map[qr, qc]
        seam = (lp != lq) | (shown_map[pr, pc] != shown_map[qr, qc])
        outer = (ip < 0) | (iq < 0)
        Fp, Fq = Lc[pr, pc].astype(float), Lc[qr, qc].astype(float)
        target = Fp - Fq
        ap, cp = 0.5 * (W_.a[pr, pc] + W_.a[qr, qc]), 0.5 * (W_.c[pr, pc] + W_.c[qr, qc])
        wgt = (cp / np.maximum(ap, 1e-12)) if st == (0, 1) else (ap / np.maximum(cp, 1e-12))
        ss = np.nonzero(seam & ~outer)[0]
        if len(ss):
            n1 = Fp[ss] - content(lp[ss], qr[ss], qc[ss])
            n2 = content(lq[ss], pr[ss], pc[ss]) - Fq[ss]
            both = np.stack([n1, n2])
            fin = np.isfinite(both).all(-1)
            cnt = fin.sum(0)
            target[ss] = np.where(fin[..., None], both, 0.0).sum(0) / np.maximum(cnt, 1)[:, None]
            wgt[ss[cnt == 0]] = 0.0
            counts["edges_without_a_step_of_their_own"] += int((cnt == 0).sum())
        oo = np.nonzero(outer)[0]
        target[oo] = Lb[pr[oo], pc[oo]].astype(float) - Lb[qr[oo], qc[oo]]
        g = target - (Fp - Fq)
        counts["steps_inside"] += int((~seam).sum())
        counts["edges_between_pieces"] += int((seam & ~outer).sum())
        counts["edges_between_photos"] += int((shown_map[pr, pc] != shown_map[qr, qc]).sum())
        bu = (ip >= 0) & (iq >= 0)
        pu = (ip >= 0) & (iq < 0)
        qu = (ip < 0) & (iq >= 0)
        rows += [ip[bu], iq[bu], ip[bu], iq[bu], ip[pu], iq[qu]]
        cols += [ip[bu], iq[bu], iq[bu], ip[bu], ip[pu], iq[qu]]
        vals += [wgt[bu], wgt[bu], -wgt[bu], -wgt[bu], wgt[pu], wgt[qu]]
        np.add.at(rhs, ip[bu], wgt[bu, None] * g[bu])
        np.add.at(rhs, iq[bu], -wgt[bu, None] * g[bu])
        np.add.at(rhs, ip[pu], wgt[pu, None] * g[pu])
        np.add.at(rhs, iq[qu], -wgt[qu, None] * g[qu])
    n = len(er)
    M = sparse.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsc()
    del rows, cols, vals
    log(f"    tint: {n} cells, solving")
    o = splu(M + 1e-9 * sparse.identity(n, format="csc"), permc_spec="MMD_AT_PLUS_A").solve(rhs)
    del M
    lab_new = Lc[er, ec].astype(float) + o
    rgb_new = fs.rgb_of(lab_new)
    same = np.abs(o).max(1) < 0.05
    rgb_new[same] = copied[er[same], ec[same]]
    fb = W_.rgb_b.copy()
    fb[er, ec] = rgb_new
    ratio = (W_.rgb_p[er, ec].astype(np.float64) + 1) / (W_.rgb_b[er, ec].astype(np.float64) + 1)
    ph = W_.rgb_p.copy()
    ph[er, ec] = np.clip(np.round((fb[er, ec].astype(np.float64) + 1) * ratio - 1), 0, 255)
    final = dict(fullbright=fb.astype(np.uint8), photo=ph.astype(np.uint8))
    dE = np.linalg.norm(o, axis=1)
    tint_rep = dict(fullbright=dict(median_dE=round(float(np.median(dE)), 2), p99_dE=round(float(np.percentile(dE, 99)), 2),
                                    max_dE=round(float(dE.max()), 2)),
                    photo="the turned Fullbright in each place's own photo light, as built (photo / Fullbright there)")
    edges_rep = dict(counts, mean_Lstep=edge_steps(W_, E, keep, lab_map, shown_map, final, Lc))
    return final, tint_rep, edges_rep


def edge_steps(W_, E, keep, lab_map, shown_map, final, Lc=None):
    """How hard the edges are: mean L* step by kind of edge (after; the same cells as built; after the copy)."""
    h, w = W_.shape
    Lf = fs.lab_of(final["fullbright"].reshape(-1, 3).astype(float))[:, 0].reshape(h, w)
    Lb = W_.Lb[..., 0].astype(float)
    acc = {}
    for pr, pc, qr, qc, _ in edge_pairs(keep, E, h, w):
        outer = E[pr, pc] != E[qr, qc]
        photo = ~outer & (shown_map[pr, pc] != shown_map[qr, qc])
        piece = ~outer & ~photo & (lab_map[pr, pc] != lab_map[qr, qc])
        inside = ~outer & ~photo & ~piece
        for nm, m in (("inside_a_piece", inside), ("between_two_pieces", piece), ("between_the_photos", photo),
                      ("at_the_bands_edge", outer)):
            a = acc.setdefault(nm, [[], [], []])
            a[0].append(np.abs(Lf[pr, pc] - Lf[qr, qc])[m])
            a[1].append(np.abs(Lb[pr, pc] - Lb[qr, qc])[m])
            if Lc is not None:
                a[2].append(np.abs(Lc[pr, pc, 0].astype(float) - Lc[qr, qc, 0])[m])
    out = {}
    for nm, (a1, a0, ac) in acc.items():
        a1, a0 = np.concatenate(a1), np.concatenate(a0)
        out[nm] = dict(edges=int(len(a1)), after=round(float(a1.mean()), 3) if len(a1) else None,
                       after_p99=round(float(np.percentile(a1, 99)), 2) if len(a1) else None,
                       same_cells_as_built=round(float(a0.mean()), 3) if len(a0) else None)
        if ac:
            ac = np.concatenate(ac)
            out[nm]["after_the_copy_before_the_tint"] = round(float(ac.mean()), 3) if len(ac) else None
    return out


def measure(W_, final, maps, pairs, keys):
    """Before and after, measured the same way: the grain at each join, the turn made, strand clarity, and cuts."""
    h, w = W_.shape
    own, keep, E = W_.own, W_.keep, maps["E"]
    Lb0 = W_.Lb[..., 0]
    Lb1 = fs.lab_of(final["fullbright"].reshape(-1, 3).astype(float))[:, 0].reshape(h, w).astype(np.float32)
    turned = sorted({keys.index(k) for p in pairs for k in p})
    X = W_.X
    out = dict(joins={})
    g = {}
    for tag, L in (("before", Lb0), ("after", Lb1)):
        for s in turned:
            g[tag, s] = W_.grain(L, keep & (own == s), GRAIN_MM)
    for j, (ka, kb) in enumerate(pairs):
        A, B = keys.index(ka), keys.index(kb)
        if f"Ja_{j}" not in maps:
            continue
        pa, pb = np.argwhere(maps[f"Ja_{j}"]), np.argwhere(maps[f"Jb_{j}"])
        if not len(pa) or not len(pb):
            continue
        nb = cKDTree(X[pb[:, 0], pb[:, 1]]).query(X[pa[:, 0], pa[:, 1]])[1]
        free = maps["fade"][pa[:, 0], pa[:, 1]] > 0.99
        res = {}
        for tag in ("before", "after"):
            ta, wa = g[tag, A][0][pa[:, 0], pa[:, 1]], g[tag, A][1][pa[:, 0], pa[:, 1]]
            tb, wb = g[tag, B][0][pb[nb, 0], pb[nb, 1]], g[tag, B][1][pb[nb, 0], pb[nb, 1]]
            ok = (wa > 0) & (wb > 0) & free
            if not ok.any():
                res[tag] = None
                continue
            deg = np.degrees(np.abs(wrap(tb - ta)))[ok]
            wt = (wa * wb)[ok]
            srt = np.argsort(deg)
            cw = np.cumsum(wt[srt]) / max(wt.sum(), 1e-12)
            res[tag] = dict(join_cells=int(ok.sum()),
                            grain_difference_weighted_median_deg=round(float(deg[srt][np.searchsorted(cw, 0.5)]), 1),
                            share_over_20_deg=round(float((deg > 20).mean()), 2),
                            clarity_median=round(float(np.median(np.concatenate([wa[ok], wb[ok]]))), 2))
        res["join_cells_near_what_is_kept_exactly"] = int((~free).sum())
        out["joins"][f"{ka}|{kb}"] = res
    rho = maps["rho"]
    made = np.zeros((h, w), np.float32)
    clar = np.zeros((h, w), np.float32)
    for s in turned:
        m = keep & (own == s)
        made[m] = wrap(g["after", s][0] - g["before", s][0])[m]
        clar[m] = g["before", s][1][m]
    bins = {}
    for lo, hi in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5)):
        m = E & (clar > 0.15) & (maps["d_join"] >= lo) & (maps["d_join"] < hi)
        if m.sum() > 50:
            big = np.abs(rho[m]) > np.radians(5)
            bins[f"{lo}-{hi} mm"] = dict(asked_deg=round(float(np.degrees(np.median(np.abs(rho[m])))), 1),
                                         made_deg=round(float(np.degrees(np.median(np.abs(made[m])))), 1),
                                         same_way=round(float((np.sign(made[m]) == np.sign(rho[m]))[big].mean()), 2)
                                         if big.any() else None)
    out["turn_by_distance"] = bins
    out["strand_clarity_on_turned_cells"] = {
        keys[s]: dict(before=round(float(np.median(g["before", s][1][E & (own == s)])), 3),
                      after=round(float(np.median(g["after", s][1][E & (own == s)])), 3))
        for s in turned if (E & (own == s)).any()}
    lab, tgt = maps["label"], maps["target"]
    n_seam, n_across, n_pairs = 0, 0, 0
    for pr, pc, qr, qc, st in edge_pairs(keep, E, h, w):
        both = E[pr, pc] & E[qr, qc] & (own[pr, pc] == own[qr, qc])
        u = np.nonzero(both & (lab[pr, pc] != lab[qr, qc]))[0]
        e, s_ = W_.to_mm(np.full(len(u), float(st[0])), np.full(len(u), float(st[1])), pr[u], pc[u])
        th = tgt[pr[u], pc[u]]
        along = np.abs(np.cos(th) * e + np.sin(th) * s_) / np.maximum(np.hypot(e, s_), 1e-12)
        n_pairs += int(both.sum())
        n_seam += len(u)
        n_across += int((along > 0.7).sum())
    out["seams"] = dict(neighbour_pairs=n_pairs, between_pieces=n_seam, share=round(n_seam / max(n_pairs, 1), 3),
                        cutting_across_strands=n_across, share_across=round(n_across / max(n_seam, 1), 2))
    return out


def safety(fine, new, allowed, prot):
    """Only the turned cells changed; the front, his ears and peets, and every kept cell untouched."""
    changed = np.zeros(np.shape(fine["own"]), bool)
    for key in ("rgb_photo", "rgb_fullbright"):
        changed |= (new[key] != np.asarray(fine[key])).any(-1)
    wm = np.load(px.CACHE / "who_makes_what.npz")
    g = np.load(px.CACHE / "placed_grids.npz")
    ep = np.repeat(np.repeat(wm["ears"] | g["peets_10"], fs.F, 0), fs.F, 1)
    return dict(cells_changed=int(changed.sum()), changed_outside_turned_cells=int((changed & ~allowed).sum()),
                front_cells_changed=int((changed & (np.asarray(fine["own"]) == 0)).sum()),
                ears_and_peets_cells_changed=int((changed & ep).sum()),
                kept_cells_changed=int((changed & prot).sum()),
                surface_arrays="own, r, keep, pixel_mm not touched (only colours are written)")


def turn(fine, prot, keys, pairs, points_of=None, log=print):
    """turn_all on a copy of his fine colours. Returns (new colours, window, colours in the window, maps, report,
    the cells allowed to change)."""
    W_, final, maps, rep = turn_all(fine, prot, keys, pairs, points_of, log)
    new = {k: np.array(fine[k]) for k in ("rgb_photo", "rgb_fullbright")}
    new["rgb_photo"][W_.r0:W_.r1] = final["photo"]
    new["rgb_fullbright"][W_.r0:W_.r1] = final["fullbright"]
    allowed = np.zeros(np.shape(fine["own"]), bool)
    allowed[W_.r0:W_.r1] = maps["E"]
    return new, W_, final, maps, rep, allowed


def parameters():
    return dict(band_mm=BAND_MM, grain_mm=GRAIN_MM, field_mm=FIELD_MM, mix_mm=MIX_MM, grad_mm=GRAD_MM,
                along_mm=ALONG_MM, across_mm=ACROSS_MM, overlap=OVERLAP, shift_mm=SHIFT_MM,
                shift_step_mm=SHIFT_STEP_MM, search_cells=SEARCH_CELLS, reach_mm=REACH_MM, orig_deg=ORIG_DEG,
                miss=MISS, seam_scale=SEAM_SCALE, fade_mm=FADE_MM, cross_mm=CROSS_MM, across_cost=ACROSS_COST,
                seed=SEED, joins=[f"{a}|{b}" for a, b in PAIRS], left_as_built=LEFT_AS_BUILT)


def applied():
    """True once the owner has put the turning into his model (--apply)."""
    if not REPORT.exists():
        return False
    return bool(json.loads(REPORT.read_text()).get("applied", False))


def for_build(fine, own_build, lab_build, keys, positions, models, centre, log=print):
    """In the build (seam_optimizer, after his fine layer is made): his grain turned at every join, in place.
    `own_build`, `lab_build`: the build's own final grid (for what is kept exactly); `positions`, `models`: the
    photos' pixels in the room exactly as the build placed them (with fine["pix"], the pixel it gave each cell).
    Keeps his colours as built before turning in OUT (to compare, or for a new trial). Returns the report."""
    import border_blend as bb
    t0 = time.time()
    prot_c, prot_rep = bb.protected_cells(dict(own=own_build, lab=lab_build))
    prot = np.repeat(np.repeat(prot_c, fs.F, 0), fs.F, 1)
    view = dict(fine, centre=centre)
    new, W_, final, maps, rep, allowed = turn(view, prot, keys, PAIRS,
                                              lambda k: (positions[k], models[k]["seen"]), log)
    rep["safe"] = safety(fine, new, allowed, prot)
    OUT.mkdir(parents=True, exist_ok=True)
    idx = np.flatnonzero(allowed)
    np.savez_compressed(OUT / "as_built_before_turning.npz", idx=idx,
                        rgb_photo=fine["rgb_photo"].reshape(-1, 3)[idx],
                        rgb_fullbright=fine["rgb_fullbright"].reshape(-1, 3)[idx])
    np.savez_compressed(OUT / "maps_built.npz", r0=W_.r0, r1=W_.r1, pairs=np.array([f"{a}|{b}" for a, b in PAIRS]),
                        **maps)
    fine["rgb_photo"], fine["rgb_fullbright"] = new["rgb_photo"], new["rgb_fullbright"]
    rep["protected"] = prot_rep
    rep["seconds"] = round(time.time() - t0)
    return rep


def run(pairs=PAIRS):
    import border_blend as bb
    t0 = time.time()
    fine, z = bb.load_model()
    fine = dict(fine)
    if applied() and (OUT / "as_built_before_turning.npz").exists():
        before = np.load(OUT / "as_built_before_turning.npz")
        for k in ("rgb_photo", "rgb_fullbright"):          # the trial always starts from his fur as built
            a = np.array(fine[k]).reshape(-1, 3)
            a[before["idx"]] = before[k]
            fine[k] = a.reshape(np.shape(fine[k]))
        print("his model has his grain turned already: the trial starts from his colours as built before it")
    keys = [str(k) for k in fine["keys"]]
    prot_c, prot_rep = bb.protected_cells(z)
    prot = np.repeat(np.repeat(prot_c, fs.F, 0), fs.F, 1)
    rep = dict(about=__doc__.split("\n\n")[0], owner=[
        '2026-12-26: "trial piece turning, combined with a new technique that directly goes pixel by pixel, at his '
        'resolution, changing pixels\' tint and orientation to go with the grain directly"',
        '2026-12-26: "refine the edges, make sure there is no hard cut between bnuy grains, then apply it and extend '
        'it"'], applied=False, pairs=[f"{a}|{b}" for a, b in pairs], parameters=parameters(), protected=prot_rep)
    new, W_, final, maps, r, allowed = turn(fine, prot, keys, pairs)
    rep.update(r)
    rep["measured"] = measure(W_, final, maps, pairs, keys)
    print("  measured:", json.dumps(rep["measured"])[:2000], flush=True)
    rep["safe"] = safety(fine, new, allowed, prot)
    print("safe:", rep["safe"], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "maps.npz", r0=W_.r0, r1=W_.r1, pairs=np.array(rep["pairs"]), **maps)
    np.savez(OUT / "optimized_fine.npz", **{k: (new[k] if k in new else v) for k, v in fine.items()})
    np.savez_compressed(OUT / "as_built_trial_input.npz", rgb_fullbright=fine["rgb_fullbright"],
                        rgb_photo=fine["rgb_photo"])
    rep["seconds"] = round(time.time() - t0)
    return rep


def main(argv) -> int:
    if "--draw" in argv:
        return draw()
    if "--apply" in argv:
        rep = json.loads(REPORT.read_text())
        rep["applied"] = True
        rep["applied_by"] = ('owner, 2026-12-26: "refine the edges, make sure there is no hard cut between bnuy grains, '
                             'then apply it and extend it"')
        REPORT.write_text(json.dumps(rep, indent=1) + "\n")
        print("applied: the build now turns his grain at every join (run tools/seam_optimizer.py --reuse-a)")
        return 0
    keys_ = [a for a in argv if not a.startswith("--")]
    pairs = [tuple(keys_[i:i + 2]) for i in range(0, len(keys_), 2)] if keys_ else PAIRS
    was = json.loads(REPORT.read_text()) if REPORT.exists() else {}
    rep = run(pairs)
    for key in ("applied", "applied_by"):                         # a new trial keeps the owner's switch as it is
        if key in was:
            rep[key] = was[key]
    REPORT.write_text(json.dumps(rep, indent=1) + "\n")
    return 0


def draw(views=("back", "top", "his left", "his right", "underneath")):
    """His model before and after the trial (Fullbright), from several sides at his pixel size, and where each join
    is seen most squarely (for crops)."""
    from PIL import Image
    D = OUT / "draw"
    D.mkdir(parents=True, exist_ok=True)
    base = dict(np.load(OUT / "optimized_fine.npz"))
    before = dict(base)
    inp = np.load(OUT / "as_built_trial_input.npz")
    before["rgb_fullbright"], before["rgb_photo"] = inp["rgb_fullbright"], inp["rgb_photo"]
    for tag, f in (("before", before), ("after", base)):
        Pp, Cc, Nn, _ = fs.drawing_points(f, f["centre"], "rgb_fullbright")
        for v in views:
            Image.fromarray(fs.view_render(Pp, Cc, px.VIEWS[v], centre=f["centre"], normals=Nn)).save(D / f"{v.replace(' ', '_')}_{tag}.png")
        del Pp, Cc, Nn
        print(tag, "drawn", flush=True)
    mp = np.load(OUT / "maps.npz")
    r0 = int(mp["r0"])
    centre = np.asarray(base["centre"], float)
    ppc = 10 / fs.TARGET_MM
    crops = []
    for j, pair in enumerate([str(p) for p in mp["pairs"]]):
        if f"Ja_{j}" not in mp.files:
            continue
        rr, cc = np.nonzero(mp[f"Ja_{j}"] & (mp["fade"] > 0.99))
        if not len(rr):
            continue
        R_ = rr + r0
        d = fs.dirs_of(R_, cc)
        X = centre + base["r"][R_, cc, None].astype(float) * d
        best = None
        for v in views:                                             # the view that sees this join most squarely
            right, up, fwd = px.view_axes(**px.VIEWS[v])
            facing = d @ -fwd
            if best is None or np.median(facing) > best[1]:
                best = (v, float(np.median(facing)), right, up, facing)
        v, _, right, up, facing = best
        n = Image.open(D / f"{v.replace(' ', '_')}_before.png").size[0]
        ok = facing > 0.5
        jx = (n / 2 + (X - centre) @ right * ppc)[ok]
        jy = (n / 2 - (X - centre) @ up * ppc)[ok]
        if not len(jx):
            continue
        order = np.argsort(jy)
        for q in (0.25, 0.75):
            k = order[int(q * (len(order) - 1))]
            crops.append(dict(join=pair, view=v.replace(" ", "_"), where=q, centre=[int(jx[k]), int(jy[k])]))
    (D / "crops.json").write_text(json.dumps(crops, indent=1))
    print(json.dumps(crops, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
