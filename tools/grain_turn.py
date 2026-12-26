"""Regularizer step 4, a trial: his grain turned to meet at a join, pixel by pixel (nothing in his model changes).

Owner, 2026-12-26: "trial piece turning, combined with a new technique that directly goes pixel by pixel, at his
resolution, changing pixels' tint and orientation to go with the grain directly". Measured first (grain_joins.py): at
seven joins the two sides' grain differs by 42-78 deg, leaning along the join, and no warp of a photo's pixels can line
that up without squeezing strands thinner. So here his fur is turned, not warped. On his flat coat (his fine layer as
built), at one join, on both sides, within BAND_MM of it:
 1. The grain field. Each side's grain on its own cells (structure tensor of Fullbright L*, in a true mm chart at each
    cell: (e, s) along his surface, from his surface's own steps between cells). At the join the two sides meet at the
    direction between them (the smaller turn, smoothed along the join over FIELD_MM); each side turns by its half at
    the join, less further away, none at BAND_MM, and none near what is kept exactly (the front photo's cells, his
    ears, 10's peets, his identity pixels, with border_blend's clear margin) or near a third photo.
 2. Pieces shaped like locks of his fur (ALONG_MM along the turned grain, ACROSS_MM across), each a whole, rigid
    turn of its own photo's fur by the piece's angle, never bent or squeezed (his strands keep their width). Each
    piece's spot on its photo is searched within SHIFT_MM so that it fits what is already laid where they overlap.
 3. Pixel by pixel: where a piece overlaps what is already there, a minimum cut decides for every cell which one it
    shows, so the edges between pieces fall where the two look alike (mostly along strands, not across them). Every
    cell takes one cell of its OWN photo (at most REACH_MM away, never a kept cell), both colourings unchanged: one
    photo per pixel, never averaged, never sharpened or softened. (The first version picked every cell's source on its
    own and chopped his strands into bits: PROGRESS 2026-12-26.)
 4. Tint: each cell's colour moved so that over TINT_MM it is what it was at that place before (the turn moves his
    texture, not his shading), and at the join the two sides' colours meet halfway, fading over the band.
Writes .cache/grain_turn/ (the trial layer, maps) and data/scene/overlay/grain_turn.json.

    python tools/grain_turn.py            # the trial at 04|05
    python tools/grain_turn.py --draw     # renders and crops for the review sheet
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy import sparse
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pixel_models as px  # noqa: E402
import fine_surface as fs  # noqa: E402

OUT = px.CACHE / "grain_turn"
REPORT = Path(__file__).resolve().parent.parent / "data/scene/overlay/grain_turn.json"
PAIRS = [("04", "05")]   # the pilot: his back (REGULARIZER item 4)
BAND_MM = 5.0            # the turn reaches this far on each side (the grain "turned gradually over about 1 cm")
GRAIN_MM = 1.0           # grain measured over this (as grain_joins.py)
FIELD_MM = 2.0           # the turning field: each side's grain over this, and smoothed along the join over this
ALONG_MM = 3.0           # a piece: this long along the turned grain ...
ACROSS_MM = 1.0          # ... and this wide across it (about four strand widths)
OVERLAP = 1.35           # a piece may show this much beyond its middle part, where it fits better than what is there
SHIFT_MM = 1.0           # each piece's spot on its own photo searched within this ...
SHIFT_STEP_MM = 0.15     # ... in steps of this
REACH_MM = 2.0           # and no cell's colour from further than this on its own photo
ORIG_DEG = 15.0          # as-built fur counts in a piece's search only while the piece turns less than this
MISS = 400.0             # search cost of a middle cell whose source would be off its own photo (20 L*, squared)
SEAM_SCALE = 20          # colour difference (dE) to a whole number for the minimum cut
FADE_MM = 1.0            # the turn fades to none over this, next to kept cells and third photos
TINT_MM = 1.0            # colour kept over this
SEED = 0
MARGIN_MM = BAND_MM + REACH_MM + 2.0


def wrap(x):
    """An angle between two strand directions (no head or tail): into (-90, 90] deg, in radians."""
    return 0.5 * np.arctan2(np.sin(2 * x), np.cos(2 * x))


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Window:
    """A piece of his fine layer round one join, with a true mm chart at every cell."""

    def __init__(self, fine, prot, rows, cols):
        self.r0, self.r1, self.cols = rows[0], rows[1], cols
        g = lambda a: a[self.r0:self.r1][:, cols]  # noqa: E731
        self.own, self.keep = g(fine["own"]), g(fine["keep"])
        self.rgb_p, self.rgb_b = g(fine["rgb_photo"]), g(fine["rgb_fullbright"])
        self.prot = g(prot)
        h, w = self.own.shape
        self.shape = (h, w)
        rr = np.repeat(np.arange(self.r0, self.r1), w)
        cc = np.tile(cols, h)
        d = fs.dirs_of(rr, cc).reshape(h, w, 3)
        r = np.where(self.keep, np.nan_to_num(g(fine["r"]).astype(float)), 0.0)
        m = self.keep.astype(float)
        num, den = ndi.gaussian_filter(r, 3.0), ndi.gaussian_filter(m, 3.0)
        rs = np.where(den > 1e-6, num / np.maximum(den, 1e-6), np.nan)
        rs = np.where(np.isfinite(rs), rs, np.nanmedian(rs))
        self.X = (np.asarray(fine["centre"], float) + rs[..., None] * d) * 10.0     # mm
        Xc, Xr = np.gradient(self.X, axis=1), np.gradient(self.X, axis=0)
        self.a = np.linalg.norm(Xc, axis=-1)
        ehat = Xc / np.maximum(self.a, 1e-9)[..., None]
        self.b = (Xr * ehat).sum(-1)
        self.c = np.linalg.norm(Xr - self.b[..., None] * ehat, axis=-1)
        self.ehat = ehat
        self.shat = (Xr - self.b[..., None] * ehat) / np.maximum(self.c, 1e-9)[..., None]
        self.c_med = float(np.median(self.c[self.keep]))
        a_row = np.nanmedian(np.where(self.keep, self.a, np.nan), axis=1)
        self.a_row = np.where(np.isfinite(a_row), a_row, np.nanmedian(a_row))
        self.Lb = fs.lab_of(self.rgb_b.reshape(-1, 3).astype(float)).reshape(h, w, 3)
        self.Lp = fs.lab_of(self.rgb_p.reshape(-1, 3).astype(float)).reshape(h, w, 3)

    def to_cells(self, e, s, rr, cc):
        """mm along his surface (e, s) at cells (rr, cc) -> steps in rows and columns."""
        a, b, c = self.a[rr, cc], self.b[rr, cc], self.c[rr, cc]
        dr = s / c
        return dr, (e - b * dr) / a

    def to_mm(self, dr, dc, rr, cc):
        return self.a[rr, cc] * dc + self.b[rr, cc] * dr, self.c[rr, cc] * dr

    def gauss_mm(self, x, sigma_mm):
        """Gaussian over sigma_mm on his surface (rows by their mm, columns by each row's own mm)."""
        out = ndi.gaussian_filter1d(np.asarray(x, float), sigma_mm / self.c_med, axis=0, mode="nearest")
        groups = np.round(np.log(sigma_mm / self.a_row) * 20).astype(int)
        for gq in np.unique(groups):
            rows = groups == gq
            out[rows] = ndi.gaussian_filter1d(out[rows], float(np.exp(gq / 20)), axis=1, mode="nearest")
        return out

    def nconv(self, x, m, sigma_mm):
        """Mean of x over cells m, within sigma_mm (normalised)."""
        mm = m.astype(float)
        if x.ndim == 3:
            mm = mm[..., None]
        num = self.gauss_mm(x * mm, sigma_mm)
        den = self.gauss_mm(np.broadcast_to(mm, x.shape).copy(), sigma_mm)
        return num / np.maximum(den, 1e-9)

    def grain(self, L, m, sigma_mm):
        """Grain along the strands on cells m: angle in the (e, s) chart, and coherence (0 where not measured)."""
        vx = m.copy()
        vx[:, 1:-1] &= m[:, :-2] & m[:, 2:]
        vx[:, [0, -1]] = False
        vy = m.copy()
        vy[1:-1] &= m[:-2] & m[2:]
        vy[[0, -1]] = False
        gc = np.zeros_like(L)
        gc[:, 1:-1] = (L[:, 2:] - L[:, :-2]) / 2
        gr = np.zeros_like(L)
        gr[1:-1] = (L[2:] - L[:-2]) / 2
        w = (vx & vy).astype(float)
        de = gc / self.a
        ds = (gr - gc * self.b / self.a) / self.c
        T = self.gauss_mm(np.stack([de * de * w, de * ds * w, ds * ds * w, w], -1), sigma_mm)
        jee, jes, jss, W = T[..., 0], T[..., 1], T[..., 2], T[..., 3]
        th = wrap(0.5 * np.arctan2(2 * jes, jee - jss) + np.pi / 2)
        coh = np.sqrt((jee - jss) ** 2 + 4 * jes ** 2) / np.maximum(jee + jss, 1e-9)
        return th, np.where(m & (W > 0.05), np.clip(coh, 0, 1), 0.0)


def window_of(fine, cells):
    R, C = fine["own"].shape
    keep = fine["keep"]
    rows_mm = 0.06
    m = int(np.ceil(MARGIN_MM / rows_mm))
    r0, r1 = max(0, int(cells[:, 0].min()) - m), min(R, int(cells[:, 0].max()) + m + 1)
    cs = np.sort(np.unique(cells[:, 1]))
    gaps = np.diff(np.concatenate([cs, [cs[0] + C]]))
    start = int(cs[(np.argmax(gaps) + 1) % len(cs)])
    span = int((cs[np.argmax(gaps)] - start) % C) + 1
    w = min(C, span + 2 * m)
    cols = (start - m + np.arange(w)) % C
    del keep
    return (r0, r1), cols


def joins_between(own, keep, A, B):
    """Cells of A next to B, and of B next to A (four neighbours), inside a window."""
    a, b = keep & (own == A), keep & (own == B)

    def nb(x):
        y = np.zeros_like(x)
        y[1:] |= x[:-1]
        y[:-1] |= x[1:]
        y[:, 1:] |= x[:, :-1]
        y[:, :-1] |= x[:, 1:]
        return y
    return a & nb(b), b & nb(a)


def smooth_on(points, values, sigma_mm):
    """Gaussian average of values over nearby points (3D, mm)."""
    t = cKDTree(points)
    D = t.sparse_distance_matrix(t, 3 * sigma_mm, output_type="coo_matrix")
    W = sparse.coo_matrix((np.exp(-D.data ** 2 / (2 * sigma_mm ** 2)), (D.row, D.col)), shape=D.shape).tocsr()
    W = W + sparse.identity(len(points), format="csr")
    s = np.asarray(W.sum(1)).ravel()
    v = values.reshape(len(points), -1)
    return (W @ v / s[:, None]).reshape(values.shape)


def photo_pixels_at(W_, fine, keys, src_code, er, ec, side_code, frac, near_cell, label, log=print):
    """Each turned cell's colour from the photo pixel at its turned spot on its own photo (the pixel whose sub-pixel
    point lies nearest that spot, as the build gives each cell the pixel whose point lands in it), taken as the build
    colours that pixel: from a cell of the same photo the build gave that pixel. One step from the photo, as everywhere
    else on him. Where the pixel has no such cell, the nearest cell (counted). Returns the cells to copy from."""
    import border_blend as bb
    h, w = W_.shape
    C = fine["own"].shape[1]
    cd = fs.cell_deg()
    centre = np.asarray(fine["centre"], float)
    box = px.his_box()
    moves = {k: np.array(v) for k, v in json.loads((px.CACHE / "stage_a_moves.json").read_text())["moves"].items()}
    out = near_cell.copy()
    rep = {}
    for s in np.unique(side_code):
        k = keys[s]
        S = bb.photo_on_fine(k, W_.r0, W_.r1, centre, box, moves)
        srcw = S["src"][W_.r0:W_.r1][:, W_.cols]
        pts, par = fs.subpixels(S["X"], S["seen"])
        d = pts - centre
        r = np.linalg.norm(d, axis=-1)
        rowf = (90 - np.degrees(np.arcsin(np.clip(d[:, 1] / np.maximum(r, 1e-12), -1, 1)))) / cd - 0.5 - W_.r0
        colf = ((np.degrees(np.arctan2(d[:, 0], d[:, 2])) + 180) / cd - 0.5 - W_.cols[0]) % C
        inw = (rowf > -2) & (rowf < h + 1) & (colf > -2) & (colf < w + 1)
        P2 = np.stack([rowf[inw], colf[inw]], 1)
        tree = cKDTree(P2)
        par_w, r_w = par[inw], r[inw]

        def pixel_at(f):
            """As the build: of the points inside the cell-sized box round each spot, the outermost; else nearest."""
            outp = par_w[tree.query(f)[1]]
            for n_, ids in enumerate(tree.query_ball_point(f, 0.7072)):
                if ids:
                    ids = np.asarray(ids)
                    inb = ids[(np.abs(P2[ids, 0] - f[n_, 0]) < 0.5) & (np.abs(P2[ids, 1] - f[n_, 1]) < 0.5)]
                    if len(inb):
                        outp[n_] = par_w[inb[np.argmax(r_w[inb])]]
            return outp
        # a cell of this photo for every pixel the build gave one (the build's own colour of that pixel)
        mine = src_code == s
        rr, cc = np.nonzero(mine & (srcw >= 0))
        pix = srcw[rr, cc]
        upix, first = np.unique(pix, return_index=True)
        cell_of = dict(zip(upix.tolist(), zip(rr[first].tolist(), cc[first].tolist())))
        # sanity: an unturned cell's own spot gives back its own pixel
        rr0, cc0 = np.nonzero(mine & (srcw >= 0))
        samp = np.random.default_rng(SEED).choice(len(rr0), min(20000, len(rr0)), replace=False)
        j0 = pixel_at(np.stack([rr0[samp], cc0[samp]], 1).astype(float))
        agree = float((j0 == srcw[rr0[samp], cc0[samp]]).mean())
        sel = np.nonzero((side_code == s) & (label >= 0))[0]
        j = pixel_at(frac[sel])
        got = np.array([cell_of.get(int(x), (-1, -1)) for x in j], np.int64)
        has = got[:, 0] >= 0
        out[sel[has]] = got[has]
        rep[k] = dict(turned_cells=int(len(sel)), from_the_photo_pixel=int(has.sum()),
                      nearest_cell_instead=int((~has).sum()), own_spot_gives_own_pixel=round(agree, 4))
        log(f"  {k}: {rep[k]}")
        del S, pts, par, tree
    return out, rep


def turn_join(fine, prot, A, B, keys, log=print):
    """The trial at one join. Returns (window, maps, report)."""
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    own_all, keep_all = fine["own"], fine["keep"]
    # the join's cells over all of him, for the window
    j1 = joins_between(own_all, keep_all, A, B)
    cells = np.argwhere(j1[0] | j1[1])
    W_ = Window(fine, prot, *window_of(fine, cells))
    h, w = W_.shape
    own, keep, prot_w, X = W_.own, W_.keep, W_.prot, W_.X
    Ja, Jb = joins_between(own, keep, A, B)
    sides = {A: keep & (own == A), B: keep & (own == B)}
    hard = keep & (prot_w | ~((own == A) | (own == B)))
    L0 = W_.Lb[..., 0].astype(np.float64)

    # 1. the grain field and the turn
    field = {s: W_.grain(L0, sides[s], FIELD_MM) for s in (A, B)}
    pa, pb = np.argwhere(Ja), np.argwhere(Jb)
    Pa, Pb = X[pa[:, 0], pa[:, 1]], X[pb[:, 0], pb[:, 1]]
    ta, ca = field[A][0][pa[:, 0], pa[:, 1]], field[A][1][pa[:, 0], pa[:, 1]]
    tb, cb = field[B][0][pb[:, 0], pb[:, 1]], field[B][1][pb[:, 0], pb[:, 1]]
    nb_of_a = cKDTree(Pb).query(Pa)[1]
    nb_of_b = cKDTree(Pa).query(Pb)[1]
    # at every join point (both sides' cells), the two sides' grains; their middle, smoothed along the join
    P = np.concatenate([Pa, Pb])
    th_own = np.concatenate([ta, tb])
    th_other = np.concatenate([tb[nb_of_a], ta[nb_of_b]])
    co_own = np.concatenate([ca, cb])
    co_other = np.concatenate([cb[nb_of_a], ca[nb_of_b]])
    m2 = co_own * np.exp(2j * th_own) + co_other * np.exp(2j * th_other)
    m2s = smooth_on(P, np.stack([m2.real, m2.imag], 1), FIELD_MM)
    mid = 0.5 * np.arctan2(m2s[:, 1], m2s[:, 0])
    delta = wrap(mid - th_own)
    side_of_P = np.concatenate([np.full(len(Pa), A), np.full(len(Pb), B)])
    d_join, _ = cKDTree(P).query(X.reshape(-1, 3))
    d_join = d_join.reshape(h, w)
    E = keep & ((own == A) | (own == B)) & ~prot_w & (d_join <= BAND_MM)
    hard_pts = X[hard]
    d_hard = cKDTree(hard_pts).query(X[E], distance_upper_bound=FADE_MM)[0] if len(hard_pts) else np.full(E.sum(), np.inf)
    fade = np.zeros((h, w))
    fade[E] = smoothstep(np.minimum(d_hard, FADE_MM) / FADE_MM)
    rho_raw = np.zeros((h, w))
    for s in (A, B):
        sel = side_of_P == s
        Es = E & (own == s)
        j = cKDTree(P[sel]).query(X[Es])[1]
        rho_raw[Es] = delta[sel][j]
    wband = 1 - smoothstep(d_join / BAND_MM)
    rho = np.zeros((h, w))
    for s in (A, B):
        Es = E & (own == s)
        sm = W_.nconv(rho_raw * wband, Es, 0.5)
        rho[Es] = sm[Es]
    rho *= fade
    log(f"  field: {int(E.sum())} cells to turn; |turn at the join| median "
        f"{np.degrees(np.median(np.abs(delta))):.1f} deg ({time.time() - t0:.0f}s)")

    # 2. pieces shaped like locks of his fur, along the turned grain
    import border_blend as bb
    er, ec = np.nonzero(E)
    N = len(er)
    side_code = own[er, ec].astype(np.int16)
    src_code = np.where(keep & ~prot_w, own, -1).astype(np.int16)
    target = np.zeros((h, w))
    for s in (A, B):
        Es = E & (own == s)
        target[Es] = field[s][0][Es] + rho[Es]
    Xe = X[er, ec]
    tree = cKDTree(Xe)
    covered = np.zeros(N, bool)
    pieces = []
    for i in rng.permutation(N):
        if covered[i]:
            continue
        th = target[er[i], ec[i]]
        t3 = np.cos(th) * W_.ehat[er[i], ec[i]] + np.sin(th) * W_.shat[er[i], ec[i]]
        n3 = -np.sin(th) * W_.ehat[er[i], ec[i]] + np.cos(th) * W_.shat[er[i], ec[i]]
        near = np.asarray(tree.query_ball_point(Xe[i], OVERLAP * ALONG_MM / 2), int)
        near = near[side_code[near] == side_code[i]]
        dv = Xe[near] - Xe[i]
        q = ((dv @ t3) / (ALONG_MM / 2)) ** 2 + ((dv @ n3) / (ACROSS_MM / 2)) ** 2
        core = near[q <= 1]
        covered[core] = True
        pieces.append((int(i), core, near[q <= OVERLAP ** 2]))
    pieces.sort(key=lambda t: (er[t[0]], ec[t[0]]))
    log(f"  {len(pieces)} pieces ({time.time() - t0:.0f}s)")

    # 3. laid one by one; a minimum cut decides, cell by cell, which piece shows
    label = -np.ones(N, np.int64)
    src = np.stack([er, ec], 1).astype(np.int64)
    frac = src.astype(np.float64)
    cur = W_.Lb.astype(np.float64).copy()
    oo = np.arange(-SHIFT_MM, SHIFT_MM + 1e-9, SHIFT_STEP_MM)
    oe_, os_ = np.meshgrid(oo, oo)
    keep_o = oe_ ** 2 + os_ ** 2 <= SHIFT_MM ** 2 + 1e-9
    oe_, os_ = oe_[keep_o], os_[keep_o]
    srt = np.argsort(oe_ ** 2 + os_ ** 2, kind="stable")
    oe_, os_ = oe_[srt], os_[srt]
    regmask = -np.ones((h, w), np.int64)
    steps = ((0, 1), (1, 0), (0, -1), (-1, 0))
    laid, skipped, shifts_used = 0, 0, []
    for n_, (i, core, region) in enumerate(pieces):
        s = side_code[i]
        rm = rho[er[i], ec[i]]
        cr, sn = np.cos(rm), np.sin(rm)
        rr, cc = er[region], ec[region]
        e, s_ = W_.to_mm((rr - er[i]).astype(float), (cc - ec[i]).astype(float), er[i], ec[i])
        dr2, dc2 = W_.to_cells(cr * e + sn * s_, -sn * e + cr * s_, er[i], ec[i])
        base = np.stack([er[i] + dr2, ec[i] + dc2], 1)
        odr, odc = W_.to_cells(oe_, os_, er[i], ec[i])
        candf = base[None] + np.stack([odr, odc], 1)[:, None, :]
        cand = np.round(candf).astype(np.int64)
        inw = (cand[..., 0] >= 0) & (cand[..., 0] < h) & (cand[..., 1] >= 0) & (cand[..., 1] < w)
        cr_, cc_ = np.clip(cand[..., 0], 0, h - 1), np.clip(cand[..., 1], 0, w - 1)
        ok = inw & (src_code[cr_, cc_] == s)
        ok &= np.linalg.norm(X[cr_, cc_] - X[rr, cc][None], axis=-1) <= REACH_MM
        in_core = np.isin(region, core)
        turned = label[region] >= 0
        wt = np.where(turned, 1.0, max(0.0, 1 - abs(np.degrees(rm)) / ORIG_DEG))
        newL = W_.Lb[cr_, cc_, 0].astype(np.float64)
        err = np.where(ok, (newL - cur[rr, cc, 0][None]) ** 2, 0.0) * wt[None]
        miss = (~ok & in_core[None]).sum(1) * MISS
        cost = (err.sum(1) + miss) / max(float(wt.sum()), 1.0) + 0.01 * (oe_ ** 2 + os_ ** 2)
        b_ = int(np.argmin(cost))
        nsrc, nok = cand[b_], ok[b_]
        # the cut: old (what is there) against new (this piece)
        regmask[rr, cc] = np.arange(len(region))
        boundary = np.zeros(len(region), bool)
        edges = []
        for st in steps:
            q0, q1 = rr + st[0], cc + st[1]
            qin = (q0 >= 0) & (q0 < h) & (q1 >= 0) & (q1 < w)
            q0c, q1c = np.clip(q0, 0, h - 1), np.clip(q1, 0, w - 1)
            other = regmask[q0c, q1c]
            boundary |= qin & (other < 0) & keep[q0c, q1c] & (own[q0c, q1c] == s)
            if st in ((0, 1), (1, 0)):
                both = qin & (other >= 0)
                edges.append(np.stack([np.nonzero(both)[0], other[both]], 1))
        regmask[rr, cc] = -1
        edges = np.concatenate(edges) if edges else np.zeros((0, 2), np.int64)
        new_lab = W_.Lb[nsrc[:, 0].clip(0, h - 1), nsrc[:, 1].clip(0, w - 1)].astype(np.float64)
        d = np.where(nok, np.linalg.norm(new_lab - cur[rr, cc], axis=1), 0.0)
        sink = in_core & ~turned & nok & ~boundary
        if not sink.any():
            skipped += 1
            continue
        old_side = (boundary | ~nok)
        cap = np.round(SEAM_SCALE * (d[edges[:, 0]] + d[edges[:, 1]])).astype(np.int64) + 1
        keep_old = bb.min_cut(len(region), edges, cap, np.nonzero(old_side)[0], np.nonzero(sink)[0])
        take = ~keep_old & nok
        label[region[take]] = n_
        src[region[take]] = nsrc[take]
        frac[region[take]] = candf[b_][take]
        cur[rr[take], cc[take]] = new_lab[take]
        laid += 1
        shifts_used.append(float(np.hypot(oe_[b_], os_[b_])))
    log(f"  laid {laid} pieces, {skipped} not needed; {int((label < 0).sum())} cells as built "
        f"({time.time() - t0:.0f}s)")
    rep, pix_rep = photo_pixels_at(W_, fine, keys, src_code, er, ec, side_code, frac, src, label, log)
    c = rep
    P_e = np.stack([er, ec], 1)
    E_flat = er * w + ec
    fc = c[:, 0] * w + c[:, 1]
    Xf = X.reshape(-1, 3)

    # copy both colourings from the picked cells
    rgb_p, rgb_b = W_.rgb_p.reshape(-1, 3).copy(), W_.rgb_b.reshape(-1, 3).copy()
    rgb_p[E_flat], rgb_b[E_flat] = W_.rgb_p.reshape(-1, 3)[fc], W_.rgb_b.reshape(-1, 3)[fc]
    copied_p, copied_b = rgb_p.reshape(h, w, 3), rgb_b.reshape(h, w, 3)

    # 4. tint: the colour kept over TINT_MM at every place, and the two sides meeting halfway at the join
    final = {}
    tint_rep = {}
    for name, before, after in (("photo", W_.Lp, copied_p), ("fullbright", W_.Lb, copied_b)):
        lab_after = fs.lab_of(after.reshape(-1, 3).astype(float)).reshape(h, w, 3).astype(np.float64)
        off = np.zeros((h, w, 3))
        low_b = {s: W_.nconv(before.astype(np.float64), sides[s], TINT_MM) for s in (A, B)}
        for s in (A, B):
            Es = E & (own == s)
            low_a = W_.nconv(lab_after, sides[s], TINT_MM)
            off[Es] = (low_b[s] - low_a)[Es]
        mo = np.concatenate([low_b[A][pa[:, 0], pa[:, 1]], low_b[B][pb[:, 0], pb[:, 1]]])
        mt = np.concatenate([low_b[B][pb[nb_of_a, 0], pb[nb_of_a, 1]], low_b[A][pa[nb_of_b, 0], pa[nb_of_b, 1]]])
        jo = smooth_on(P, (mt - mo) / 2, FIELD_MM)
        for s in (A, B):
            sel = side_of_P == s
            Es = E & (own == s)
            j = cKDTree(P[sel]).query(X[Es])[1]
            off[Es] += jo[sel][j] * (wband * fade)[Es][:, None]
        lab_new = lab_after + off
        rgb_new = fs.rgb_of(lab_new.reshape(-1, 3)).reshape(h, w, 3)
        same = (np.abs(off).max(-1) < 0.05)
        rgb_new = np.where(same[..., None], after, rgb_new)
        as_built = W_.rgb_p if name == "photo" else W_.rgb_b
        final[name] = np.where(E[..., None], rgb_new, as_built).astype(np.uint8)
        dE = np.linalg.norm(off[E], axis=1)
        tint_rep[name] = dict(median_dE=round(float(np.median(dE)), 2), p99_dE=round(float(np.percentile(dE, 99)), 2),
                              join_step_dE_median_before=round(float(np.median(np.linalg.norm(mt - mo, axis=1))), 2))
    lab_map = -np.ones((h, w), np.int64)
    lab_map[er, ec] = label
    maps = dict(E=E, rho=rho, c=c, label=lab_map, target=target, d_join=d_join, P_e=P_e, Ja=Ja, Jb=Jb, fade=fade)
    rep = dict(cells_turned=int(N), photo_pixels=pix_rep, pieces=dict(made=len(pieces), laid=laid, not_needed=skipped,
                                                cells_left_as_built=int((label < 0).sum()),
                                                shift_mm_median=round(float(np.median(shifts_used)), 2)
                                                if shifts_used else None), tint=tint_rep,
               turn_at_join_deg=dict(median=round(float(np.degrees(np.median(np.abs(delta)))), 1),
                                     p90=round(float(np.degrees(np.percentile(np.abs(delta), 90))), 1)),
               picked_away_from_itself=int((c != P_e).any(1).sum()),
               pick_distance_mm=dict(median=round(float(np.median(np.linalg.norm(Xf[fc] - Xf[E_flat], axis=1))), 3),
                                     max=round(float(np.linalg.norm(Xf[fc] - Xf[E_flat], axis=1).max()), 3)))
    return W_, final, maps, rep


def measure(W_, final, maps, A, B, names):
    """Before and after, measured the same way: the grain at the join, the turn made, sharpness, and cuts."""
    h, w = W_.shape
    own, keep, E = W_.own, W_.keep, maps["E"]
    Lb0 = W_.Lb[..., 0].astype(np.float64)
    Lb1 = fs.lab_of(final["fullbright"].reshape(-1, 3).astype(float))[:, 0].reshape(h, w).astype(np.float64)
    sides = {A: keep & (own == A), B: keep & (own == B)}
    out = {}
    pa, pb = np.argwhere(maps["Ja"]), np.argwhere(maps["Jb"])
    X = W_.X
    nb = cKDTree(X[pb[:, 0], pb[:, 1]]).query(X[pa[:, 0], pa[:, 1]])[1]
    prot_near = ~(maps["fade"][pa[:, 0], pa[:, 1]] > 0.99)
    for tag, L in (("before", Lb0), ("after", Lb1)):
        g = {s: W_.grain(L, sides[s], GRAIN_MM) for s in (A, B)}
        ta, wa = g[A][0][pa[:, 0], pa[:, 1]], g[A][1][pa[:, 0], pa[:, 1]]
        tb, wb = g[B][0][pb[nb, 0], pb[nb, 1]], g[B][1][pb[nb, 0], pb[nb, 1]]
        ok = (wa > 0) & (wb > 0) & ~prot_near
        deg = np.degrees(np.abs(wrap(tb - ta)))[ok]
        wt = (wa * wb)[ok]
        srt = np.argsort(deg)
        cw = np.cumsum(wt[srt]) / wt.sum()
        out[tag] = dict(join_cells=int(ok.sum()),
                        grain_difference_weighted_median_deg=round(float(deg[srt][np.searchsorted(cw, 0.5)]), 1),
                        median_deg=round(float(np.median(deg)), 1),
                        share_over_20_deg=round(float((deg > 20).mean()), 2),
                        coherence_median=round(float(np.median(np.concatenate([wa[ok], wb[ok]]))), 2))
        out[tag]["_g"] = g
    # the turn made against the turn asked, by distance from the join
    rho = maps["rho"]
    made = np.zeros((h, w))
    for s in (A, B):
        made[sides[s]] = wrap(out["after"]["_g"][s][0] - out["before"]["_g"][s][0])[sides[s]]
    coh_ok = E & (out["before"]["_g"][A][1] + out["before"]["_g"][B][1] > 0.15)
    bins = {}
    for lo, hi in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5)):
        m = coh_ok & (maps["d_join"] >= lo) & (maps["d_join"] < hi)
        if m.sum() > 50:
            bins[f"{lo}-{hi} mm"] = dict(asked_deg=round(float(np.degrees(np.median(np.abs(rho[m])))), 1),
                                         made_deg=round(float(np.degrees(np.median(np.abs(made[m])))), 1),
                                         same_way=round(float((np.sign(made[m]) == np.sign(rho[m]))[np.abs(rho[m]) > np.radians(5)].mean()), 2)
                                         if (np.abs(rho[m]) > np.radians(5)).any() else None)
    for tag in ("before", "after"):
        del out[tag]["_g"]
    out["turn_by_distance"] = bins

    # sharpness: strand width (pi * ell, three_maps' measure) and detail strength, on the turned cells, per side
    def width(L, m):
        base = L - W_.nconv(L, m, 0.5)
        gr, gc = np.gradient(base)
        lap = ndi.laplace(base)
        mm_px = np.sqrt(W_.a * W_.c)
        g2 = ((gr / W_.c) ** 2 + (gc / W_.a) ** 2)[m]
        l2 = ((lap / (mm_px ** 2)) ** 2)[m]
        return float(np.pi * np.sqrt(g2.mean() / max(l2.mean(), 1e-12))), float(np.sqrt(g2.mean()))
    sh = {}
    for s in (A, B):
        m = E & (own == s)
        m_in = ndi.binary_erosion(m, iterations=2)
        wb0, gb0 = width(Lb0, m_in)
        wb1, gb1 = width(Lb1, m_in)
        sh[names[s]] = dict(strand_width_mm_before=round(wb0, 4), strand_width_mm_after=round(wb1, 4),
                          detail_before=round(gb0, 3), detail_after=round(gb1, 3))
    out["sharpness"] = sh
    # where pieces meet: neighbouring cells (same photo) showing different pieces, and how many of those edges cut
    # across his strands (the step between the two cells runs along the turned grain)
    lab, tgt = maps["label"], maps["target"]
    n_pairs, n_seam, n_across = 0, 0, 0
    for st in ((0, 1), (1, 0)):
        p0 = E[:h - st[0], :w - st[1]]
        q0 = E[st[0]:, st[1]:]
        same = p0 & q0 & (own[:h - st[0], :w - st[1]] == own[st[0]:, st[1]:])
        diff = same & (lab[:h - st[0], :w - st[1]] != lab[st[0]:, st[1]:])
        rr, cc = np.nonzero(diff)
        e, s_ = W_.to_mm(np.full(len(rr), float(st[0])), np.full(len(rr), float(st[1])), rr, cc)
        th = tgt[rr, cc]
        along = np.abs(np.cos(th) * e + np.sin(th) * s_) / np.maximum(np.hypot(e, s_), 1e-9)
        n_pairs += int(same.sum())
        n_seam += int(diff.sum())
        n_across += int((along > 0.7).sum())
    out["seams"] = dict(neighbour_pairs=n_pairs, between_pieces=n_seam, share=round(n_seam / max(n_pairs, 1), 3),
                        cutting_across_strands=n_across, share_across=round(n_across / max(n_seam, 1), 2))
    coh = {}
    for tag, L in (("before", Lb0), ("after", Lb1)):
        for s in (A, B):
            g_ = W_.grain(L, sides[s], GRAIN_MM)[1]
            coh.setdefault(tag, {})[names[s]] = round(float(np.median(g_[E & (own == s)])), 3)
    out["strand_clarity_on_turned_cells"] = coh
    return out


def run(pairs=PAIRS):
    import border_blend as bb
    t0 = time.time()
    fine, z = bb.load_model()
    keys = [str(k) for k in fine["keys"]]
    prot_c, prot_rep = bb.protected_cells(z)
    prot = np.repeat(np.repeat(prot_c, fs.F, 0), fs.F, 1)
    trial = {k: fine[k].copy() for k in ("rgb_photo", "rgb_fullbright")}
    rep = dict(about=__doc__.split("\n\n")[0], owner='2026-12-26: "trial piece turning, combined with a new technique '
               'that directly goes pixel by pixel, at his resolution, changing pixels\' tint and orientation to go '
               'with the grain directly"', applied=False,
               parameters=dict(band_mm=BAND_MM, grain_mm=GRAIN_MM, field_mm=FIELD_MM, along_mm=ALONG_MM,
                               across_mm=ACROSS_MM, overlap=OVERLAP, shift_mm=SHIFT_MM, shift_step_mm=SHIFT_STEP_MM,
                               reach_mm=REACH_MM, orig_deg=ORIG_DEG, miss=MISS, seam_scale=SEAM_SCALE,
                               fade_mm=FADE_MM, tint_mm=TINT_MM, seed=SEED),
               protected=prot_rep, joins={})
    OUT.mkdir(parents=True, exist_ok=True)
    for ka, kb in pairs:
        A, B = keys.index(ka), keys.index(kb)
        print(f"{ka}|{kb}", flush=True)
        W_, final, maps, r = turn_join(fine, prot, A, B, keys)
        r["measured"] = measure(W_, final, maps, A, B, {A: ka, B: kb})
        print("  ", json.dumps(r["measured"])[:900], flush=True)
        rows = slice(W_.r0, W_.r1)
        for name, key in (("photo", "rgb_photo"), ("fullbright", "rgb_fullbright")):
            blk = trial[key][rows]
            blk[:, W_.cols] = final[name]
            trial[key][rows] = blk
        np.savez_compressed(OUT / f"maps_{ka}_{kb}.npz", r0=W_.r0, r1=W_.r1, cols=W_.cols,
                            **{k: v for k, v in maps.items()})
        rep["joins"][f"{ka}|{kb}"] = r
    # safety: only the turned cells changed; the front, his ears and peets, and every kept cell untouched
    changed = np.zeros(fine["own"].shape, bool)
    for key in ("rgb_photo", "rgb_fullbright"):
        changed |= (trial[key] != fine[key]).any(-1)
    allowed = np.zeros_like(changed)
    for ka, kb in pairs:
        mp = np.load(OUT / f"maps_{ka}_{kb}.npz")
        blk = allowed[int(mp["r0"]):int(mp["r1"])]
        blk[:, mp["cols"]] |= mp["E"]
        allowed[int(mp["r0"]):int(mp["r1"])] = blk
    wm = np.load(px.CACHE / "who_makes_what.npz")
    g = np.load(px.CACHE / "placed_grids.npz")
    ep = np.repeat(np.repeat(wm["ears"] | g["peets_10"], fs.F, 0), fs.F, 1)
    rep["safe"] = dict(cells_changed=int(changed.sum()), changed_outside_turned_cells=int((changed & ~allowed).sum()),
                       front_cells_changed=int((changed & (fine["own"] == 0)).sum()),
                       ears_and_peets_cells_changed=int((changed & ep).sum()),
                       kept_cells_changed=int((changed & prot).sum()),
                       surface_arrays="own, r, keep, pixel_mm not touched (only colours are written)")
    print("safe:", rep["safe"], flush=True)
    np.savez(OUT / "optimized_fine.npz", **{k: (trial[k] if k in trial else v) for k, v in fine.items()})
    rep["seconds"] = round(time.time() - t0)
    REPORT.write_text(json.dumps(rep, indent=1) + "\n")
    return rep


def main(argv) -> int:
    if "--draw" in argv:
        return draw()
    run()
    return 0


def draw():
    """His back before and after, at his pixel size, and 2x crops along the join."""
    from PIL import Image, ImageDraw
    D = OUT / "draw"
    D.mkdir(parents=True, exist_ok=True)
    imgs = {}
    for tag, path in (("before", px.CACHE / "optimized_fine.npz"), ("after", OUT / "optimized_fine.npz")):
        f = {k: v for k, v in np.load(path).items()}
        Pp, Cc, Nn, _ = fs.drawing_points(f, f["centre"], "rgb_fullbright")
        imgs[tag] = fs.view_render(Pp, Cc, px.VIEWS["back"], centre=f["centre"], normals=Nn)
        Image.fromarray(imgs[tag]).save(D / f"back_{tag}.png")
        del Pp, Cc, Nn
        print(tag, "drawn", flush=True)
    centre = np.asarray(f["centre"], float)
    right, up, fwd = px.view_axes(**px.VIEWS["back"])
    n = imgs["before"].shape[0]
    ppc = 10 / fs.TARGET_MM
    crops = []
    for ka, kb in PAIRS:
        mp = np.load(OUT / f"maps_{ka}_{kb}.npz")
        r0, cols = int(mp["r0"]), mp["cols"]

        def proj(mask):
            rr, cc = np.nonzero(mask)
            R_, C_ = rr + r0, cols[cc]
            d = fs.dirs_of(R_, C_)
            X = centre + f["r"][R_, C_, None].astype(float) * d
            return n / 2 + (X - centre) @ right * ppc, n / 2 - (X - centre) @ up * ppc, d @ -fwd
        jx, jy, jf = proj(mp["Ja"])
        ok = jf > 0.5
        jx, jy = jx[ok], jy[ok]
        E, dj = mp["E"], mp["d_join"]
        edge = E & (dj > BAND_MM - 0.15)
        ex, ey, ef = proj(edge)
        ex, ey = ex[ef > 0.5], ey[ef > 0.5]
        order = np.argsort(jy)
        H = 100
        for i, q in enumerate((0.2, 0.5, 0.8)):
            k = order[int(q * (len(order) - 1))]
            x0, y0 = int(jx[k]), int(jy[k])
            box = (x0 - H, y0 - H, x0 + H, y0 + H)
            names = []
            for tag in ("before", "after"):
                im = Image.fromarray(imgs[tag]).crop(box).resize((4 * H, 4 * H), Image.NEAREST)
                p = D / f"crop_{ka}_{kb}_{i}_{tag}.png"
                im.save(p)
                names.append(str(p))
                if tag == "after":
                    dr = ImageDraw.Draw(im)
                    for xs, ys, col in ((jx, jy, (220, 0, 160)), (ex, ey, (0, 150, 220))):
                        sel = (np.abs(xs - x0) < H) & (np.abs(ys - y0) < H)
                        for x, y in list(zip(xs[sel], ys[sel]))[::6]:
                            X_, Y_ = 2 * (x - box[0]), 2 * (y - box[1])
                            dr.ellipse([X_ - 2, Y_ - 2, X_ + 2, Y_ + 2], fill=col)
                    p = D / f"crop_{ka}_{kb}_{i}_marked.png"
                    im.save(p)
                    names.append(str(p))
            crops.append(dict(join=f"{ka}|{kb}", where=q, box=box, files=names))
    (D / "crops.json").write_text(json.dumps(crops, indent=1))
    print(json.dumps(crops, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
