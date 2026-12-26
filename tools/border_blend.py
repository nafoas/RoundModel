"""Regularizer step 4: the blend where two photos meet, on his flat coat. A TRIAL: his model in .cache is not changed;
the blended layer is written beside it (.cache/border_blend/) for review.

Owner rule 9 (2026-12-25): "For now, let's do a flat coat, then we add strand coat towards the end." So where two
photos meet, the join is lined up from those two photos' own pixels on his surface, not from a model of his strands.
Plan (REGULARIZER item 4): "In the band, the side photo's pixels are moved so strands and marks meet, recoloured to
match, and handed over along a line that follows the strands; never two photos averaged."

Both photos' colours are read across a narrow band round the build's seam, each exactly as the build computes it on
his fine surface (fine_surface.build: the photo's own pixel nearest each fine cell, with the build's own seam blend;
checked against the build's cells: `--check-sampler`). Then:
 1. THE HAND-OVER LINE: inside the band (up to CUT_MM either side of the build's seam) the line runs where it crosses
    the fewest strands and where the two photos look most alike: a minimum cut, each step of the line costing the
    two photos' difference on both sides of it, plus how squarely it crosses the strands each photo shows there (its
    own pixels' grain, a structure tensor over TENSOR_MM), plus a little for its length. Each fine cell then takes ONE
    photo's colour, whole: never two photos averaged.
 2. RECOLOURED TO MATCH: the two photos' colour difference across the band, smoothed along the seam (strands averaged
    out, SMOOTH_CELLS as the build's seam blend), is shared halfway (SHARE): at the line each side is moved half of it
    toward the other, fading to nothing FADE_DEG into each photo's area (the smoothest field, as the build's seam
    blend, also fading to nothing at the front photo, his ears and peets and his identity pixels). Only a smooth
    field is added: every strand keeps its own light and dark.
 3. STRANDS MEETING: measured, not applied. Each photo is its own moment of his fur (MORE_PHOTOS section 1), so the
    best small shift between the two photos' strands in the band, and how well they then agree, is reported only.
Nothing else changes: his surface (own, r, keep) is untouched, so his shape, holes, size and the inside showing cannot
change; the front photo's cells, his ears and 10's peets with CLEAR_CELLS round them, and his identity pixels are
never touched. Every parameter here was fixed before the first run.

    python tools/border_blend.py                  # the trial on his back: 05 with 04, 06, 09 and 10
    python tools/border_blend.py --check-sampler  # each photo's colours as the build makes them, on its own cells
    python tools/border_blend.py --draw           # his back and top, now and the trial, at his pixel size
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pixel_models as px  # noqa: E402
import fine_surface as fs  # noqa: E402

OUT = px.CACHE / "border_blend"
REPORT = Path(__file__).resolve().parent.parent / "data/scene/overlay/border_blend.json"
BACK = [("05", "04"), ("05", "06"), ("05", "09"), ("05", "10")]   # REGULARIZER item 4: "Then his back (... 05)"
CUT_MM = 1.5          # the hand-over line may move up to this far from the build's seam, either way
COS_MIN = 0.35        # a photo's colour is used in the band only where it sees him at cos >= this (the strand map's)
TENSOR_MM = 0.4       # each photo's grain from its own pixels, over about 2.5 of his pixels (0.16 mm)
LENGTH_COST = 0.1     # each step of the line also costs this (relative): the line does not wander for nothing
SHARE = 0.5           # each photo meets the other halfway ("One photo per part, no ranks")
CLEAR_CELLS = 6       # build cells (1.5 deg, about 2 mm) kept clear round his ears, peets, identity and the front
PAD_ROWS = 48         # fine rows read round a seam (more than CUT_MM anywhere on him)


def _so():
    import seam_optimizer as so
    return so


FADE_DEG = 10.0       # as the build's seam blend (seam_optimizer.FADE_DEG)
SMOOTH_CELLS = 12     # as the build's seam blend (seam_optimizer.SMOOTH_SEAM_CELLS["colour"])


# ------------------------------------------------------------------------------------------- the photos' colours
def photo_on_fine(k, rows_lo, rows_hi, centre, box, moves, filt=None):
    """Photo k on the fine grid as the build places and colours it: per fine cell (rows_lo..rows_hi and a margin) the
    photo pixel the build would take there (its own point in the cell, else the nearest within 2 build cells), and
    the pixel colours the build uses (photo light with its gain, and its Fullbright; averaged down if finer)."""
    import light
    so = _so()
    M, X = positions_as_built(k, centre, box, moves)
    mm = fs.pixel_mm(X, M["seen"], M["cos"])
    col_p = np.asarray(M.get("colour", M["rgb"]), np.float64) * np.asarray(moves[k][7:10], np.float64)
    col_b = light.to_srgb(so.fullbright_of(k, M)[0]) * 1.0
    raw_p, raw_b = col_p, col_b
    if filt is not None:                                          # e.g. one_definition: the photo's sharpness
        col_p, col_b = filt(col_p, M["seen"]), filt(col_b, M["seen"])
    factor = fs.TARGET_MM / mm if mm < fs.FINER_LIMIT * fs.TARGET_MM else 1.0
    if factor > 1.0:
        col_p = fs.average_down(col_p, M["seen"], factor)
        col_b = fs.average_down(col_b, M["seen"], factor)
    pts, par = fs.subpixels(X, M["seen"])
    cl, pick = fs.splat_index(pts, centre)
    R, C = fs.shape()
    src_of = np.full(R * C, -1, np.int64)
    src_of[cl] = par[pick]
    src_of = src_of.reshape(R, C)
    r0, r1 = max(0, rows_lo - fs.NEAREST_REACH), min(R, rows_hi + fs.NEAREST_REACH + 1)
    sub = src_of[r0:r1]
    dist, (iy, ix) = ndi.distance_transform_edt(sub < 0, return_indices=True)
    src = np.full((R, C), -1, np.int64)
    src[r0:r1] = np.where(dist <= fs.NEAREST_REACH, sub[iy, ix], -1)
    return dict(src=src, W=M["seen"].shape[1], col_p=col_p, col_b=col_b, cos=np.nan_to_num(M["cos"]),
                averaged_down_by=factor, pixel_mm=mm, seen=M["seen"], raw_p=raw_p, raw_b=raw_b, X=X)


def positions_as_built(k, centre, box, moves):
    """Photo k's pixels in his room exactly where the build puts them (seam_optimizer.main): stage A's move (with the
    owner's changes) and its earlier bend; for photo 10 all of it moved as his belly (peets_part, "whole", the
    owner's "Just use model 10 for his belly"); its ear pixels left out where the ears come from other photos;
    then the bend that meets its neighbours (meet_parts), except where
    the build leaves points unbent: 10's front peets, and any point over his ears or 10's peets. The ears 03 and 07
    make (their side ears) are placed as the build places them (ear_depth.side_ear) and left unbent."""
    import meet_parts
    so = _so()
    m = px.load(k)
    pl = px.place(m, box)
    kept_ears = {}
    if so.ears_applied():                                         # each ear only from its own photos: the others'
        for side, sel in so.ear_pixels(k, m, pl, centre).items():  # ear pixels left out (fewest_for_ears)
            if k not in so.EAR_SOURCES.get(side, ()):
                m = dict(m, seen=m["seen"] & ~sel)
            else:
                kept_ears[side] = sel
    X = so.bent(so.move(px.room(m, pl).reshape(-1, 3), moves[k], centre).reshape(m["P"].shape),
                so.load_bends().get(k), centre)
    still = np.zeros(m["seen"].shape, bool)
    if kept_ears:                                                 # seam_optimizer.main's side ears, exactly
        import ear_depth
        made = json.loads(ear_depth.OUT.with_suffix(".json").read_text())["ears"]
        for side, sel in kept_ears.items():
            Xe, _ = ear_depth.side_ear(k, side, sel, px.load("anchor"), centre, box,
                                       tuple(made[side]["base_room_cm"]), float(made[side].get("lowered_cm", 0.0)))
            X[sel] = Xe[sel]
            still |= sel
    if k == "10":
        import peets_part
        A = px.load("anchor")
        X, sel, _ = peets_part.placed(X, m, A, px.place(A, box), how="whole")
        back = np.zeros(sel.shape, bool)
        for n, s_ in peets_part.selection(m).items():
            if "back" in n:
                back |= s_
        still |= sel & ~back
    keep_now = np.load(px.CACHE / "who_makes_what.npz")["ears"] | np.load(px.CACHE / "placed_grids.npz")["peets_10"]
    ok = np.all(np.isfinite(X), axis=-1)
    _, row, col = px.to_cells(X[ok], centre)
    Rr, Cc = keep_now.shape
    inside = np.zeros(ok.shape, bool)
    inside[ok] = keep_now[np.clip(row.astype(int), 0, Rr - 1), np.clip(col.astype(int), 0, Cc - 1) % Cc]
    still |= inside
    mb = np.load(px.CACHE / "meet_bends.npz")
    if f"bend_{k}" in mb.files:
        hand = mb[f"hand_{k}"] if f"hand_{k}" in mb.files else None
        d = meet_parts.at_points(mb[f"bend_{k}"], X, centre, hand)
        X = so.bent(X, np.where(still, 0.0, np.nan_to_num(d)), centre)
    return m, X


def raw_colours(S, rr, cc):
    """Lab (photo light, Fullbright) and cos of photo S at fine cells (rr, cc); ok where it has a pixel there."""
    s = S["src"][rr, cc]
    ok = s >= 0
    sy, sx = s[ok] // S["W"], s[ok] % S["W"]
    lp = np.full((len(rr), 3), np.nan)
    lb = np.full((len(rr), 3), np.nan)
    cos = np.zeros(len(rr))
    lp[ok] = fs.lab_of(S["col_p"][sy, sx])
    lb[ok] = fs.lab_of(S["col_b"][sy, sx])
    cos[ok] = S["cos"][sy, sx]
    return lp, lb, cos, ok


def built_change(S, fine, i, rows_lo, rows_hi):
    """The build's own seam blend on photo i (stage B: a smooth colour change in its own area), read back from the
    fine layer (built colour minus the raw pixel) per build cell, and carried on past its area by the nearest cell
    (the change is smooth), so the photo's colour just outside its own area continues as the build has it inside.
    Returns per-build-cell changes (photo light, Fullbright), shape (rows, cols, 3) for the build grid."""
    F = fs.F
    R, C = fs.shape()
    r0, r1 = max(0, rows_lo - PAD_ROWS), min(R, rows_hi + PAD_ROWS)
    r0, r1 = (r0 // F) * F, min(R, -(-r1 // F) * F)
    mine = fine["keep"][r0:r1] & (fine["own"][r0:r1] == i)
    rr, cc = np.nonzero(mine)
    lp, lb, _, ok = raw_colours(S, rr + r0, cc)
    out = []
    for raw, arr in ((lp, "rgb_photo"), (lb, "rgb_fullbright")):
        d = fs.lab_of(fine[arr][rr + r0, cc].astype(float)) - raw
        g = np.zeros(((r1 - r0) // F, C // F, 3))
        n = np.zeros(((r1 - r0) // F, C // F))
        np.add.at(g, (rr[ok] // F, cc[ok] // F), d[ok])
        np.add.at(n, (rr[ok] // F, cc[ok] // F), 1)
        has = n > 0
        g = g / np.maximum(n, 1)[..., None]
        if has.any():
            iy, ix = ndi.distance_transform_edt(~has, return_distances=False, return_indices=True)
            g = g[iy, ix]
        out.append(g)
    return r0, out[0], out[1]


SPREAD_ROUNDS = 6     # rounds fitting the build's spread seam blend (2026-12-26: 6 rebuild 05 and 03 exactly)


def fit_spread(obs, ok, rr, cc, mine, rounds=SPREAD_ROUNDS):
    """One value per build cell whose spread (fine_surface.upsample over `mine`, as fine_surface.build spreads stage
    B's change) matches `obs` (n, 3) at fine cells (rr, cc) where `ok`: start from each build cell's mean, then
    `rounds` times move each cell by its fine cells' mean leftover (a cell with none observed takes its nearest
    observed cell's value). Returns the build-grid values (R, C, 3) and the
    spread change at (rr, cc) (n, 3)."""
    F = fs.F
    full = np.zeros(mine.shape + (3,))
    up = np.zeros((len(rr), 3))
    for _ in range(rounds + 1):
        res = np.where(ok[:, None], obs - up, 0.0)
        g = np.zeros(full.shape)
        n = np.zeros(mine.shape)
        np.add.at(g, (rr // F, cc // F), res)
        np.add.at(n, (rr // F, cc // F), ok.astype(float))
        has = n > 0
        full += np.where(has[..., None], g / np.maximum(n, 1)[..., None], 0.0)
        if has.any() and not has.all():                           # a build cell with nothing observed: its nearest
            iy, ix = ndi.distance_transform_edt(~has, return_distances=False, return_indices=True)
            full = full[iy, ix]                                   # observed cell's value (the change is smooth)
        up = np.stack([_spread_at(full[..., c], mine, rr, cc) for c in range(3)], -1)
    return full, up


def _spread_at(a, mine, rr, cc):
    """fine_surface.upsample(a, mine) at fine cells (rr, cc) only (the same straight interpolation between cell
    centres, from cells in `mine`; rows clamped, columns wrapped)."""
    F = fs.F
    R, C = a.shape
    v = np.where(mine & np.isfinite(a), a, 0.0)
    w = (mine & np.isfinite(a)).astype(np.float64)
    u = (rr + 0.5) / F - 0.5
    y0 = np.floor(u).astype(int); ty = u - y0
    y1 = np.clip(y0 + 1, 0, R - 1); y0 = np.clip(y0, 0, R - 1)
    t = (cc + 0.5) / F - 0.5
    x0 = np.floor(t).astype(int); tx = t - x0
    x1 = (x0 + 1) % C; x0 = x0 % C
    def bil(z):
        return ((z[y0, x0] * (1 - tx) + z[y0, x1] * tx) * (1 - ty) + (z[y1, x0] * (1 - tx) + z[y1, x1] * tx) * ty)
    num, den = bil(v), bil(w)
    return np.where(den > 0.25, num / np.maximum(den, 1e-12), 0.0)


def built_change_spread(S, fine, i, rr, cc, mine, rounds=SPREAD_ROUNDS):
    """The build's own seam blend on photo i at its fine cells (rr, cc), read back as the build lays it: fitted
    (fit_spread) to the fine layer's colour minus the raw pixel. `mine`: the build cells photo i owns. Returns the
    change (photo light, Fullbright; Lab, (n, 3) each) and ok (the reader has a pixel there)."""
    lp, lb, _, ok = raw_colours(S, rr, cc)
    out = []
    for raw, arr in ((lp, "rgb_photo"), (lb, "rgb_fullbright")):
        obs = np.where(ok[:, None], fs.lab_of(fine[arr][rr, cc].astype(float)) - np.nan_to_num(raw), 0.0)
        out.append(fit_spread(obs, ok, rr, cc, mine, rounds)[1])
    return out[0], out[1], ok


# ------------------------------------------------------------------------------------------- grain and the cut
def grain(L, valid, row_mm, col_mm, sigma_mm=TENSOR_MM):
    """A photo's strands from its own pixels (L*, a window of the fine grid, NaN where it has none): per cell the
    strand direction (east, south components, unit) and how clearly there is one (coherence 0..1), from the
    structure tensor smoothed over `sigma_mm` on his surface (rows and columns each by their own size in mm)."""
    if not valid.any():
        return np.zeros(L.shape + (2,)), np.zeros(L.shape)
    iy, ix = ndi.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    Lf = L[iy, ix]
    gy = np.gradient(Lf, axis=0) / row_mm[:, None]
    gx = (np.roll(Lf, -1, 1) - np.roll(Lf, 1, 1)) / 2 / col_mm[:, None]
    J = [gx * gx, gx * gy, gy * gy]
    sr = sigma_mm / max(float(np.median(row_mm)), 1e-6)
    sc = sigma_mm / np.maximum(col_mm, 1e-6)
    groups = np.round(np.log(sc) * 20).astype(int)
    for n_, j in enumerate(J):
        j = ndi.gaussian_filter1d(j, sr, axis=0, mode="nearest")
        for g in np.unique(groups):
            rows = groups == g
            j[rows] = ndi.gaussian_filter1d(j[rows], float(np.exp(g / 20)), axis=1, mode="wrap")
        J[n_] = j
    jxx, jxy, jyy = J
    theta = 0.5 * np.arctan2(2 * jxy, jxx - jyy) + np.pi / 2          # across the strongest change: along strands
    coh = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / np.maximum(jxx + jyy, 1e-9)
    return np.stack([np.cos(theta), np.sin(theta)], -1), np.clip(coh, 0, 1)


def min_cut(n, edges, cap, src_nodes, sink_nodes):
    """Minimum cut of a graph of n nodes (undirected `edges` (m, 2) with capacities `cap`), the given nodes tied to
    the source or the sink. Returns a bool per node: on the source's side."""
    from scipy.sparse.csgraph import breadth_first_order, maximum_flow
    S, T = n, n + 1
    big = np.int32(2 ** 30)
    u = np.concatenate([edges[:, 0], edges[:, 1], np.full(len(src_nodes), S), sink_nodes])
    v = np.concatenate([edges[:, 1], edges[:, 0], src_nodes, np.full(len(sink_nodes), T)])
    c = np.concatenate([cap, cap, np.full(len(src_nodes), big), np.full(len(sink_nodes), big)]).astype(np.int32)
    G = sparse.csr_matrix((c, (u, v)), shape=(n + 2, n + 2))
    G.sum_duplicates()
    flow = maximum_flow(G, S, T, method="dinic").flow
    res = (G - flow).tocsr()
    res.data = (res.data > 0).astype(np.int8)
    res.eliminate_zeros()
    reach = breadth_first_order(res, S, directed=True, return_predecessors=False)
    side = np.zeros(n + 2, bool)
    side[reach] = True
    return side[:n]


def shifted(a, dy, dx, fill):
    """out[p] = a[p + (dy, dx)]; columns wrap, rows filled."""
    out = np.roll(a, -dx, 1)
    if dy:
        out = np.roll(out, -dy, 0)
        if dy > 0:
            out[-dy:] = fill
        else:
            out[:-dy] = fill
    return out


# ------------------------------------------------------------------------------------------- the trial
def load_model():
    fine = {k: v for k, v in np.load(px.CACHE / "optimized_fine.npz").items()}
    z = {k: v for k, v in np.load(px.CACHE / "optimized.npz").items()}
    if str(fine["built_from"]) != fs.fingerprint(z["own"], z["r"]):
        raise SystemExit("his model in .cache is not one build (optimized.npz and optimized_fine.npz differ)")
    return fine, z


def protected_cells(z):
    """Build cells never touched, with CLEAR_CELLS round them: the front photo's, his ears and 10's peets (Sensitive
    Bnuy Areas), and his identity pixels (dark or colourful: marks, eyes, peets, nose, ears)."""
    so = _so()
    wm = np.load(px.CACHE / "who_makes_what.npz")
    g = np.load(px.CACHE / "placed_grids.npz")
    base = wm["ears"] | g["peets_10"] | (z["own"] == 0) | so.identity_cells(z["lab"])
    return ndi.binary_dilation(base, iterations=CLEAR_CELLS) | base, dict(
        ears_and_peets_cells=int((wm["ears"] | g["peets_10"]).sum()), front_cells=int((z["own"] == 0).sum()),
        identity_cells=int(so.identity_cells(z["lab"]).sum()))


def run(pairs=BACK):
    t0 = time.time()
    so = _so()
    fine, z = load_model()
    keys = [str(k) for k in fine["keys"]]
    centre = np.asarray(fine["centre"], float)
    box = px.his_box()
    moves = {k: np.array(v) for k, v in json.loads((px.CACHE / "stage_a_moves.json").read_text())["moves"].items()}
    F = fs.F
    R, C = fs.shape()
    own_f, keep, r_f = fine["own"], fine["keep"], fine["r"]
    own_c = z["own"]
    prot_c, rep_prot = protected_cells(z)
    prot_f = np.repeat(np.repeat(prot_c, F, 0), F, 1)
    cd = np.radians(fs.cell_deg())
    el_rows = np.radians(90 - (np.arange(R) + 0.5) * fs.cell_deg())

    # 1. each pair's seam and band (3D distance on his surface), cells in two bands left as they are
    from scipy.spatial import cKDTree
    bands = {}
    for a, b in pairs:
        ia, ib = keys.index(a), keys.index(b)
        A = keep & (own_f == ia)
        B = keep & (own_f == ib)
        seam = np.zeros((R, C), bool)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            seam |= (A & shifted(B, dy, dx, False)) | (B & shifted(A, dy, dx, False))
        sr = np.nonzero(seam.any(1))[0]
        r0, r1 = max(0, sr.min() - PAD_ROWS), min(R, sr.max() + PAD_ROWS + 1)
        rr, cc = np.nonzero((A | B)[r0:r1])
        rr = rr + r0
        Xc = centre + r_f[rr, cc, None].astype(float) * fs.dirs_of(rr, cc)
        on_seam = seam[rr, cc]
        d, _ = cKDTree(Xc[on_seam]).query(Xc, distance_upper_bound=CUT_MM / 10)
        near = np.isfinite(d) & ~prot_f[rr, cc]
        why = None
        if not near.any() and np.isfinite(d).any():
            pc = np.unique(np.stack([rr[np.isfinite(d)] // F, cc[np.isfinite(d)] // F], 1), axis=0)
            wm_ = np.load(px.CACHE / "who_makes_what.npz"); g_ = np.load(px.CACHE / "placed_grids.npz")
            kinds = dict(ears_or_peets=wm_["ears"] | g_["peets_10"], front=z["own"] == 0,
                         identity=so.identity_cells(z["lab"]))
            why = "every cell is kept clear: " + ", ".join(
                f"{nm} within {CLEAR_CELLS} cells of {int((ndi.binary_dilation(m_, iterations=CLEAR_CELLS) | m_)[pc[:, 0], pc[:, 1]].sum())} of {len(pc)} build cells"
                for nm, m_ in kinds.items())
        bands[(a, b)] = dict(ia=ia, ib=ib, rows=(r0, r1), seam_cells=int(seam.sum()), rr=rr[near], cc=cc[near],
                             why=why)
        print(f"  {a}|{b}: seam {int(seam.sum())} fine cells, rows {r0}-{r1}, near {int(near.sum())}", flush=True)
    count = np.zeros((R, C), np.int8)
    for v in bands.values():
        count[v["rr"], v["cc"]] += 1
    shared = count > 1

    # 2. the photos' colours (as built) on and round each band
    photos = sorted({p for ab in pairs for p in ab}, key=keys.index)
    rows_of = {p: [] for p in photos}
    for (a, b), v in bands.items():
        rows_of[a].append(v["rows"]); rows_of[b].append(v["rows"])
    S, chg = {}, {}
    for p in photos:
        lo = min(r[0] for r in rows_of[p]); hi = max(r[1] for r in rows_of[p])
        S[p] = photo_on_fine(p, lo, hi, centre, box, moves)
        chg[p] = built_change(S[p], fine, keys.index(p), lo, hi)
        print(f"  photo {p} read ({time.time() - t0:.0f}s)", flush=True)

    def as_built(p, rr, cc):
        """Photo p's colour at fine cells as the build has it: on its own cells exactly the fine layer, elsewhere its
        pixel there with the build's seam blend carried on."""
        lp, lb, cos, ok = raw_colours(S[p], rr, cc)
        r0c, gp, gb = chg[p]
        ci = np.clip(rr // F - r0c // F, 0, gp.shape[0] - 1)
        lp = lp + gp[ci, cc // F]
        lb = lb + gb[ci, cc // F]
        mine = keep[rr, cc] & (own_f[rr, cc] == keys.index(p))
        lp[mine] = fs.lab_of(fine["rgb_photo"][rr[mine], cc[mine]].astype(float))
        lb[mine] = fs.lab_of(fine["rgb_fullbright"][rr[mine], cc[mine]].astype(float))
        return lp, lb, cos, ok

    new_p = {}
    new_b = {}
    offset_b = np.zeros((R, C, 3), np.float32)
    offset_p = np.zeros((R, C, 3), np.float32)
    label_f = own_f.astype(np.int16).copy()
    report = dict(trial_only=True, flat_coat=True, pairs={}, protected=rep_prot,
                  parameters=dict(cut_mm=CUT_MM, cos_min=COS_MIN, tensor_mm=TENSOR_MM, length_cost=LENGTH_COST,
                                  share=SHARE, fade_deg=FADE_DEG, smooth_cells=SMOOTH_CELLS, clear_cells=CLEAR_CELLS))
    el_c = np.radians(90 - (np.arange(own_c.shape[0]) + 0.5) * px.CELL_DEG)
    wh = 1.0 / np.maximum(np.cos(el_c), 0.1) ** 2
    for (a, b), v in bands.items():
        ia, ib = v["ia"], v["ib"]
        r0, r1 = v["rows"]
        rr, cc = v["rr"], v["cc"]
        keep_ = ~shared[rr, cc]
        rr, cc = rr[keep_], cc[keep_]
        pa, ba, ca, oka = as_built(a, rr, cc)
        pb, bb, cb, okb = as_built(b, rr, cc)
        inb = oka & okb & (ca >= COS_MIN) & (cb >= COS_MIN)
        rr, cc, pa, ba, pb, bb = rr[inb], cc[inb], pa[inb], ba[inb], pb[inb], bb[inb]
        n = len(rr)
        if n == 0:
            report["pairs"][f"{a}|{b}"] = dict(band_fine_cells=0, seam_fine_cells=v["seam_cells"],
                                               left_as_it_is=v.get("why", "no cell both photos see well"))
            print(f"  {a}|{b}: nothing to blend ({report['pairs'][f'{a}|{b}']})", flush=True)
            continue
        # the colour difference across the band, per build cell, smoothed along the seam (strands averaged out)
        band_c = np.zeros(own_c.shape, bool)
        band_c[rr // F, cc // F] = True
        Ds = {}
        for nm, xa, xb in (("photo", pa, pb), ("fullbright", ba, bb)):
            g = np.zeros(own_c.shape + (3,))
            cnt = np.zeros(own_c.shape)
            np.add.at(g, (rr // F, cc // F), xb - xa)
            np.add.at(cnt, (rr // F, cc // F), 1)
            g = g / np.maximum(cnt, 1)[..., None]
            Ds[nm] = np.stack([so.smooth_on(band_c, g[..., c], SMOOTH_CELLS) for c in range(3)], -1)
        Dfb = Ds["fullbright"][rr // F, cc // F]
        # the cut: cost per cell = the two photos' difference once the smooth colour difference is shared out
        diff = np.linalg.norm((bb - (1 - SHARE) * Dfb) - (ba + SHARE * Dfb), axis=-1)
        # each photo's grain from its own pixels over the band's rows
        h = r1 - r0
        rows_mm = (np.nanmedian(np.where(keep[r0:r1], r_f[r0:r1], np.nan), axis=1) * 10 * cd)
        rows_mm = np.where(np.isfinite(rows_mm), rows_mm, np.nanmedian(rows_mm))
        cols_mm = rows_mm * np.maximum(np.cos(el_rows[r0:r1]), 1e-3)
        tangents = {}
        for p in (a, b):
            Lw = np.full((h, C), np.nan)
            seen_rows, seen_cols = np.nonzero(S[p]["src"][r0:r1] >= 0)
            _, lb_, _, ok_ = raw_colours(S[p], seen_rows + r0, seen_cols)
            Lw[seen_rows[ok_], seen_cols[ok_]] = lb_[ok_, 0]
            tangents[p] = grain(Lw, np.isfinite(Lw), rows_mm, cols_mm)
        idx = -np.ones((R, C), np.int64)
        idx[rr, cc] = np.arange(n)
        E, CAP, src_n, snk_n = [], [], [], []
        med = max(float(np.median(diff)), 1e-6)
        ta, coa = tangents[a]
        tb, cob = tangents[b]
        cross_all = []
        for dy, dx in ((0, 1), (1, 0)):
            nr, nc = rr + dy, (cc + dx) % C
            okr = nr < R
            j = np.where(okr, idx[np.clip(nr, 0, R - 1), nc], -1)
            both = j >= 0
            comp = 0 if dx else 1                                  # east edge: the line runs north-south
            wr_ = rr - r0
            cross = 0.5 * (coa[wr_, cc] * np.abs(ta[wr_, cc, comp]) + cob[wr_, cc] * np.abs(tb[wr_, cc, comp]))
            length = cols_mm[wr_] if dy else rows_mm[wr_]           # the line's step: across the edge
            cross_all.append(cross[both])
            E.append(np.stack([np.arange(n)[both], j[both]], 1))
            CAP.append((length[both], diff[both], diff[j[both]], cross[both]))
        cmed = max(float(np.median(np.concatenate(cross_all))), 1e-6)
        edges = np.concatenate(E)
        cost = np.concatenate([L_ * (0.5 * (d1 + d2) / med + c_ / cmed + LENGTH_COST) for L_, d1, d2, c_ in CAP])
        cap = np.clip(np.rint(cost / np.median(cost) * 100), 1, 10 ** 6).astype(np.int32)
        # ties: a band cell next to a cell outside the band takes that cell's side if it is one of the two photos,
        # else (another photo, a hole, a kept area, a cell only one photo sees) stays its own photo's
        own_band = own_f[rr, cc]
        to_a = np.zeros(n, bool)
        to_b = np.zeros(n, bool)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nr, nc = rr + dy, (cc + dx) % C
            okr = (nr >= 0) & (nr < R)
            nr = np.clip(nr, 0, R - 1)
            outside = okr & (idx[nr, nc] < 0)
            o = np.where(keep[nr, nc], own_f[nr, nc], -1)
            to_a |= outside & ((o == ia) | ((o != ib) & (own_band == ia)))
            to_b |= outside & ((o == ib) | ((o != ia) & (own_band == ib)))
        both_t = to_a & to_b
        to_a &= ~(both_t & (own_band == ib))
        to_b &= ~(both_t & (own_band == ia))
        side_a = min_cut(n, edges, cap, np.flatnonzero(to_a), np.flatnonzero(to_b))
        lab_band = np.where(side_a, ia, ib)
        label_f[rr, cc] = lab_band
        # recoloured to match: the smooth difference shared halfway, fading into each photo's own area
        fade = FADE_DEG / px.CELL_DEG
        dist = ndi.distance_transform_edt(~band_c)
        region = own_c >= 0
        fields = {}
        for nm in ("photo", "fullbright"):
            fld = np.zeros(own_c.shape + (3,))
            for ii in (ia, ib):
                free = (own_c == ii) & ~band_c & (dist < fade) & ~prot_c
                f_ = np.stack([so.harmonic(free, band_c, Ds[nm][..., c], region, wh) for c in range(3)], -1)
                fld[own_c == ii] = f_[own_c == ii]
            fld[band_c] = np.nan_to_num(Ds[nm][band_c])
            fld[prot_c] = 0.0
            fields[nm] = fld
        mask_c = (own_c == ia) | (own_c == ib) | band_c
        fr0, fr1 = max(0, r0 - int(fade * F) - F), min(R, r1 + int(fade * F) + F)
        for nm, off in (("photo", offset_p), ("fullbright", offset_b)):
            up = np.stack([fs.upsample(fields[nm][..., c], mask_c) for c in range(3)], -1)[fr0:fr1]
            lab_w = label_f[fr0:fr1]
            kw = keep[fr0:fr1] & ~prot_f[fr0:fr1]
            sign = np.where(lab_w == ia, SHARE, np.where(lab_w == ib, -(1 - SHARE), 0.0))
            off[fr0:fr1] += np.where(kw[..., None], np.nan_to_num(up) * sign[..., None], 0.0).astype(np.float32)
        # the cells that change photo take the other photo's colour (as built), whole
        sw = lab_band != own_band
        for nm, xa, xb, store in (("photo", pa, pb, new_p), ("fullbright", ba, bb, new_b)):
            val = np.where(side_a[:, None], xa, xb)
            for q in np.flatnonzero(sw):
                store[(int(rr[q]), int(cc[q]))] = val[q]
        # measured only: do the two photos' strands line up with a small shift?
        shift_rep = strands_meet(ba[:, 0], bb[:, 0], rr, cc, r0, C)
        seam_len = line_length(np.where(keep[r0:r1], own_f[r0:r1], -1), ia, ib, rows_mm, cols_mm)
        new_len = line_length(np.where(keep[r0:r1], label_f[r0:r1], -1), ia, ib, rows_mm, cols_mm)
        report["pairs"][f"{a}|{b}"] = dict(
            band_fine_cells=int(n), seam_fine_cells=v["seam_cells"],
            cells_in_two_bands_left_as_they_are=int((~keep_).sum()),
            cells_one_photo_does_not_see_well=int((~inb).sum()),
            cells_changing_photo=dict(**{f"{a}_to_{b}": int((sw & (own_band == ia)).sum()),
                                         f"{b}_to_{a}": int((sw & (own_band == ib)).sum())}),
            line_length_mm=dict(build_seam=round(seam_len, 1), hand_over_line=round(new_len, 1)),
            colour_difference_across_band_dE=dict(
                fullbright_median=round(float(np.median(np.linalg.norm(Ds["fullbright"][band_c], axis=-1))), 2),
                fullbright_p90=round(float(np.percentile(np.linalg.norm(Ds["fullbright"][band_c], axis=-1), 90)), 2),
                L_median=round(float(np.median(Ds["fullbright"][band_c][:, 0])), 2),
                a_median=round(float(np.median(Ds["fullbright"][band_c][:, 1])), 2),
                b_median=round(float(np.median(Ds["fullbright"][band_c][:, 2])), 2)),
            strands_meet_measured_only=shift_rep)
        print(f"  {a}|{b}: {report['pairs'][f'{a}|{b}']} ({time.time() - t0:.0f}s)", flush=True)

    # 3. the blended layer
    out = {k: v for k, v in fine.items()}
    for nm, arr, store, off in (("photo", "rgb_photo", new_p, offset_p), ("fullbright", "rgb_fullbright", new_b,
                                                                           offset_b)):
        moved = np.any(np.abs(off) > 0.05, -1) | np.zeros((R, C), bool)
        for (y, x) in store:
            moved[y, x] = True
        moved &= keep & ~prot_f
        ys, xs = np.nonzero(moved)
        lab = fs.lab_of(fine[arr][ys, xs].astype(float))
        if store:
            sy = np.array([k[0] for k in store]); sx = np.array([k[1] for k in store])
            pos = -np.ones((R, C), np.int64)
            pos[ys, xs] = np.arange(len(ys))
            lab[pos[sy, sx]] = np.array(list(store.values()))
        lab = lab + off[ys, xs]
        new = fine[arr].copy()
        new[ys, xs] = fs.rgb_of(lab)
        out[arr] = new
        report[f"{nm}_cells_changed"] = int(np.any(new != fine[arr], -1).sum())
    report["his_surface_unchanged"] = True
    report["protected_fine_cells_identical"] = bool(all(np.array_equal(out[a_][prot_f], fine[a_][prot_f])
                                                        for a_ in ("rgb_photo", "rgb_fullbright")))
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "optimized_fine.npz", **out)
    np.save(OUT / "label.npy", label_f)
    return report


def line_length(lab, ia, ib, rows_mm, cols_mm):
    """Where photos ia and ib meet in a window of fine cells (`lab`: which photo each cell shows), its length on his
    surface (mm), counted step by step along the cells' sides (a slanting line counts its stairs)."""
    east = ((lab == ia) & (np.roll(lab, -1, 1) == ib)) | ((lab == ib) & (np.roll(lab, -1, 1) == ia))
    south = np.zeros_like(east)
    south[:-1] = ((lab[:-1] == ia) & (lab[1:] == ib)) | ((lab[:-1] == ib) & (lab[1:] == ia))
    return float((east.sum(1) * rows_mm).sum() + (south.sum(1) * cols_mm).sum())


def strands_meet(La, Lb, rr, cc, r0, C, max_shift=4):
    """Measured only: the two photos' fine detail (L* minus its local mean) in the band, and how well they agree at
    the best small shift (up to max_shift fine cells each way) against no shift (correlation)."""
    h = rr.max() - r0 + 1
    A = np.full((h + 2 * max_shift, C), np.nan)
    B = np.full_like(A, np.nan)
    A[rr - r0 + max_shift, cc] = La
    B[rr - r0 + max_shift, cc] = Lb

    def detail(X):
        ok = np.isfinite(X)
        m = ndi.uniform_filter(np.where(ok, X, 0), 9, mode="wrap") / np.maximum(ndi.uniform_filter(ok * 1.0, 9,
                                                                                                    mode="wrap"), 1e-9)
        return np.where(ok, X - m, np.nan)
    A, B = detail(A), detail(B)
    best = (0, 0, -1.0)
    zero = None
    for dy in range(-max_shift, max_shift + 1):
        for dx in range(-max_shift, max_shift + 1):
            Bs = np.roll(np.roll(B, dy, 0), dx, 1)
            ok = np.isfinite(A) & np.isfinite(Bs)
            if ok.sum() < 100:
                continue
            c = float(np.corrcoef(A[ok], Bs[ok])[0, 1])
            if dy == 0 and dx == 0:
                zero = c
            if c > best[2]:
                best = (dy, dx, c)
    return dict(correlation_no_shift=round(zero, 3) if zero is not None else None,
                best_shift_fine_cells=[best[0], best[1]], correlation_best_shift=round(best[2], 3))


def check_sampler(ks):
    fine, z = load_model()
    keys = [str(k) for k in fine["keys"]]
    centre = np.asarray(fine["centre"], float)
    box = px.his_box()
    moves = {k: np.array(v) for k, v in json.loads((px.CACHE / "stage_a_moves.json").read_text())["moves"].items()}
    out = {}
    for k in ks:
        i = keys.index(k)
        rr, cc = np.nonzero(fine["keep"] & (fine["own"] == i))
        S = photo_on_fine(k, rr.min(), rr.max(), centre, box, moves)
        r0c, gp, gb = built_change(S, fine, i, rr.min(), rr.max())
        lp, lb, _, ok = raw_colours(S, rr, cc)
        ci = rr // fs.F - r0c // fs.F
        got_p = fs.rgb_of(lp + gp[ci, cc // fs.F]).astype(int)
        got_b = fs.rgb_of(lb + gb[ci, cc // fs.F]).astype(int)
        dp = np.abs(got_p - fine["rgb_photo"][rr, cc].astype(int)).max(1)
        db = np.abs(got_b - fine["rgb_fullbright"][rr, cc].astype(int)).max(1)
        out[k] = dict(cells=int(len(rr)), with_a_pixel=int(ok.sum()),
                      photo_light_within_1_level=int((dp <= 1).sum()), fullbright_within_1_level=int((db <= 1).sum()),
                      photo_light_within_3=int((dp <= 3).sum()), fullbright_within_3=int((db <= 3).sum()),
                      largest=[int(dp.max()), int(db.max())])
        print(k, out[k], flush=True)
    return out


def draw(views=("back", "top")):
    """His model now and the trial, in the given views at his pixel size, with which photo colours each picture
    pixel (now: the build's; trial: after the hand-over line moved): .cache/border_blend/{now,trial,who_now,
    who_trial}_<view>.png/.npy."""
    from PIL import Image
    now = {k: v for k, v in np.load(px.CACHE / "optimized_fine.npz").items()}
    trial = {k: v for k, v in np.load(OUT / "optimized_fine.npz").items()}
    label = np.load(OUT / "label.npy")
    centre = now["centre"]
    for tag, f, lab in (("now", now, now["own"]), ("trial", trial, label)):
        f["lab_img"] = np.repeat((np.clip(lab, -1, 250) + 1).astype(np.uint8)[..., None], 3, -1)
        P, Cc, N, _ = fs.drawing_points(f, centre, "rgb_fullbright")
        _, L, _, _ = fs.drawing_points(f, centre, "lab_img")
        for v in views:
            img = fs.view_render(P, Cc, px.VIEWS[v], centre=centre, normals=N)
            who = fs.view_render(P, L, px.VIEWS[v], centre=centre, holes=False)[..., 0].astype(int) - 1
            who[who >= len(f["keys"])] = -1
            Image.fromarray(img).save(OUT / f"{tag}_{v.replace(' ', '_')}.png")
            np.save(OUT / f"who_{tag}_{v.replace(' ', '_')}.npy", who)
        print(f"  drawn: {tag}", flush=True)
    return 0


def main(argv) -> int:
    if "--draw" in argv:
        return draw()
    if "--check-sampler" in argv:
        rep = check_sampler([a for a in argv if not a.startswith("--")] or ["05", "04", "06", "09", "10"])
        print(json.dumps(rep))
        return 0
    rep = run()
    REPORT.write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
