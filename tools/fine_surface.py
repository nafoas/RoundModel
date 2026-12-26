"""Bnuy Anatomy Regularizer, step 0 (owner, 2026-12-24): one pixel size over all of him, the front photo's.

Owner: "you need to fix that so he has an actual pixel resolution. Aim for the pixel resolution of the Anchor Bnuy
Front Angle. It needs to have a homogenous definition." And: "Upscaling is allowed only if it is regular and still 1:1
ties back to the original reference photo via averaging, such that you're not inventing detail."

The build decides which photo makes each part of him, and where his surface is, on a grid of directions from his
middle (`pixel_models.CELL_DEG`, 0.25 deg: 0.28-0.45 mm on him). The other photos' colours were kept at that grid's
size, so his sides, back, top and belly kept a quarter to a sixth of their photos' detail (the front photo is drawn
from its own pixels and kept everything). Here the colours are put on a grid F times finer each way (0.0625 deg: at
most 0.13 mm anywhere on him, the farthest point of him being 11.84 cm from his middle):

- Each photo pixel becomes SUB x SUB points spread over its own footprint on him, every one with that pixel's own
  colour, unchanged: a regular upscale (averaging the points of a pixel gives the pixel back exactly). Nothing is
  averaged between two pixels, so no colour is made up.
- Each fine cell takes the photo the build chose for its cell (the same photo, the same rules), and in that photo the
  outermost point in its direction (the build's own rule per cell).
- Photos whose pixels on him are finer than the front photo's (by more than 10%: photo 17) are first averaged down to
  the front photo's pixel size, so the definition is the same all over him.
- His surface between the build's cells: each cell spread halfway toward its neighbours of the same photo on the same
  surface (never across a seam or a depth jump: a crack the build left stays a crack), then every point checked
  exactly as the build checks its own; the front stays exact.
- The build's gentle colour blend at the seams (stage B) is carried over as it was (a smooth recolouring).
"""
from __future__ import annotations

import numpy as np

import pixel_models as px

F = 4                         # fine cells per build cell, each way
SUB = 3                       # points per photo pixel, each way
TARGET_MM = 0.16              # the front photo's pixel size on him where it sees him squarely (its median)
FINER_LIMIT = 0.9             # photos finer than 0.9 x the target are averaged down to it


def shape():
    R, C = px.grid_shape()
    return R * F, C * F


def cell_deg():
    return px.CELL_DEG / F


def dirs_of(rows, cols):
    cd = cell_deg()
    el = np.radians(90 - (rows + 0.5) * cd)
    az = np.radians(-180 + (cols + 0.5) * cd)
    return np.stack([np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)], -1)


def pixel_mm(X, seen, cos):
    """One photo pixel on him (mm), median over the pixels it sees squarely (cos > 0.8)."""
    a = np.linalg.norm(X[:, 1:] - X[:, :-1], axis=-1)
    ok = seen[:, 1:] & seen[:, :-1] & (cos[:, 1:] > 0.8)
    return float(np.median(a[ok]) * 10) if ok.any() else float("nan")


def footprint_mm(X, seen):
    """How big each photo pixel is on him (mm): the square root of the area it covers, from its neighbours (where a
    neighbour is not seen, the other side's)."""
    def d(axis):
        a = np.diff(X, axis=axis)
        ok = np.diff(seen.astype(np.int8), axis=axis) == 0
        ok &= np.take(seen, range(0, seen.shape[axis] - 1), axis=axis)
        a = np.where(ok[..., None], a, np.nan)
        pad = [(0, 0)] * 3; pad[axis] = (0, 1)
        f = np.pad(a, pad, constant_values=np.nan)
        pad[axis] = (1, 0)
        b = np.pad(a, pad, constant_values=np.nan)
        return np.where(np.isfinite(f[..., :1]), f, b)
    du, dv = d(1), d(0)
    area = np.linalg.norm(np.cross(np.nan_to_num(du), np.nan_to_num(dv)), axis=-1)
    bad = ~np.isfinite(du[..., 0]) | ~np.isfinite(dv[..., 0])
    return np.where(seen & ~bad, np.sqrt(area) * 10, np.nan)


def average_down(img, seen, factor):
    """The photo's colours averaged over squares `factor` pixels wide (area-weighted, only over his own pixels), then
    each pixel given its square's average: its definition made `factor` times coarser, nothing made up."""
    from PIL import Image
    H, W = seen.shape
    h, w = max(1, int(round(H / factor))), max(1, int(round(W / factor)))
    wt = Image.fromarray(seen.astype(np.float32))
    den = np.asarray(wt.resize((w, h), Image.BOX), np.float64)
    out = np.empty_like(np.asarray(img, np.float64))
    for c in range(img.shape[-1]):
        ch = Image.fromarray((np.asarray(img[..., c], np.float64) * seen).astype(np.float32))
        num = np.asarray(ch.resize((w, h), Image.BOX), np.float64)
        low = np.where(den > 1e-6, num / np.maximum(den, 1e-6), 0.0)
        out[..., c] = np.asarray(Image.fromarray(low.astype(np.float32)).resize((W, H), Image.NEAREST), np.float64)
    return np.where(seen[..., None], out, img)


JUMP = 4.0      # a neighbour more than 4x the median pixel spacing away, and over 3x farther than the pixel's
SIDES = 3.0     # neighbour on the other side, is across a depth jump (a slope has both sides alike)


def _neighbours(Xg, seen, ys, xs, jump=JUMP, sides=SIDES):
    """For each pixel (ys, xs) and each of its 8 neighbours: that neighbour's position if it is on the same surface
    (seen, and not across a depth jump), else the pixel's own position. Returns a dict (dy, dx) -> positions."""
    H, W = seen.shape
    a = np.linalg.norm(Xg[:, 1:] - Xg[:, :-1], axis=-1)
    both = seen[:, 1:] & seen[:, :-1]
    step = float(np.median(a[both])) if both.any() else np.inf
    X0 = Xg[ys, xs]
    raw = {}
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if not (dy or dx):
                continue
            y2, x2 = np.clip(ys + dy, 0, H - 1), np.clip(xs + dx, 0, W - 1)
            ok = seen[y2, x2] & (ys + dy >= 0) & (ys + dy < H) & (xs + dx >= 0) & (xs + dx < W)
            Xn = Xg[y2, x2]
            raw[dy, dx] = (Xn, ok, np.where(ok, np.linalg.norm(Xn - X0, axis=-1), np.inf))
    out = {}
    for (dy, dx), (Xn, ok, d) in raw.items():
        _, ok_b, d_b = raw[-dy, -dx]
        far = d > jump * step * (1.5 if dy and dx else 1.0)
        jumpy = far & (~ok_b | (d > sides * d_b))
        out[dy, dx] = np.where((ok & ~jumpy)[:, None], Xn, X0)
    return out


def subpixels(Xg, seen, k=SUB, jump=JUMP, sel=None):
    """Each seen pixel (or each of `sel`) as k x k points spread over its own footprint: positions by straight
    interpolation toward its neighbours (a neighbour not seen, or across a depth jump: the pixel's own position), and
    the index of the pixel each point belongs to."""
    H, W = seen.shape
    ys, xs = np.nonzero(seen if sel is None else (sel & seen))
    parent = ys * W + xs
    offs = (np.arange(k) + 0.5) / k - 0.5                       # e.g. -1/3, 0, 1/3 (k=3); -1/4, 1/4 (k=2)
    X0 = Xg[ys, xs]
    nb = _neighbours(Xg, seen, ys, xs, jump) if k > 1 else {}

    def at(dy, dx):
        return nb[dy, dx]

    pts, par = [], []
    for a in offs:
        sa = 1 if a > 0 else -1
        Xa = at(sa, 0) if a else X0
        for b in offs:
            sb = 1 if b > 0 else -1
            Xb = at(0, sb) if b else X0
            Xab = at(sa, sb) if (a and b) else (Xa if a else Xb)
            wa, wb = abs(a), abs(b)
            P = (1 - wa) * (1 - wb) * X0 + wa * (1 - wb) * Xa + (1 - wa) * wb * Xb + wa * wb * Xab
            pts.append(P); par.append(parent)
    return np.concatenate(pts), np.concatenate(par)


def splat_index(X, centre):
    """The fine cells the points land in, and per cell the outermost point (as the build picks per cell)."""
    R, C = shape()
    cd = cell_deg()
    d = X - centre
    r = np.linalg.norm(d, axis=-1)
    el = np.degrees(np.arcsin(np.clip(d[:, 1] / np.maximum(r, 1e-12), -1, 1)))
    az = np.degrees(np.arctan2(d[:, 0], d[:, 2]))
    row = np.clip(((90 - el) / cd).astype(np.int64), 0, R - 1)
    col = np.clip(((az + 180) / cd).astype(np.int64), 0, C - 1)
    cell = row * C + col
    order = np.lexsort((r, cell))
    cs = cell[order]
    last = np.r_[cs[1:] != cs[:-1], True]
    return cs[last], order[last]


def upsample(a, mask):
    """A field on the build's grid onto the fine grid: straight interpolation between cell centres, only from cells in
    `mask` (rows clamped at the poles, columns wrapped round); NaN where no cell of `mask` is near."""
    R, C = a.shape
    v = np.where(mask & np.isfinite(a), a, 0.0).astype(np.float64)
    w = (mask & np.isfinite(a)).astype(np.float64)

    def along(arr, n, axis, wrap):
        u = (np.arange(n * F) + 0.5) / F - 0.5
        i0 = np.floor(u).astype(int); t = u - i0
        i1 = i0 + 1
        if wrap:
            i0, i1 = i0 % n, i1 % n
        else:
            i0, i1 = np.clip(i0, 0, n - 1), np.clip(i1, 0, n - 1)
        a0, a1 = np.take(arr, i0, axis=axis), np.take(arr, i1, axis=axis)
        sh = [1, 1]; sh[axis] = -1
        return a0 * (1 - t).reshape(sh) + a1 * t.reshape(sh)

    num = along(along(v, R, 0, False), C, 1, True)
    den = along(along(w, R, 0, False), C, 1, True)
    out = np.where(den > 0.25, num / np.maximum(den, 1e-12), np.nan)
    return out.astype(np.float32)


def surface_between(rB, mine, centre):
    """Photo k's surface on the fine grid, from the build's cells it makes (`mine`): each cell spread as F x F points,
    halfway toward its neighbours on the same surface (`subpixels`: never toward another photo's cells, never across
    a depth jump, where the cell stays as it is), each fine cell taking the distance of its own point. So a crack the
    build left (a depth jump within one photo) stays a crack: nothing is bridged that the build did not join."""
    R, C = rB.shape
    D = px.cell_dirs()
    Xg = np.asarray(centre) + np.nan_to_num(rB)[..., None] * D
    valid = mine & np.isfinite(rB)
    ys, xs = np.nonzero(valid)
    pts, _ = subpixels(Xg, valid, F)
    pts = pts.reshape(F, F, len(ys), 3)                          # (row offset, col offset, cell)
    out = np.full((R * F, C * F), np.nan, np.float32)
    for a in range(F):
        for b in range(F):
            out[ys * F + a, xs * F + b] = np.linalg.norm(pts[a, b] - np.asarray(centre), axis=-1)
    return out


def lab_of(rgb):
    from skimage import color
    return color.rgb2lab(np.clip(rgb / 255.0, 0, 1)).astype(np.float32)


def rgb_of(lab):
    from skimage import color
    return (np.clip(color.lab2rgb(lab.astype(np.float64)), 0, 1) * 255).round().astype(np.uint8)


NEAREST_REACH = 2 * F        # a fine cell with no point of its photo copies the nearest one within 2 build cells


def build(keys, models, positions, gains, fb, own, rB, LB_photo, LB_fb, dL_photo, dL_fb, centre, tests, free=None,
          step=0.01, reach=0.2, sharp=None):
    """The fine surface. Returns (fine arrays, report). `positions[k]`: photo k's pixels in the room exactly as the
    build placed them; `fb[k]` = (Fullbright, light) per pixel; own / rB / LB_*: the build's final grid; dL_*: its
    seam blend's colour change (Lab), photo-coloured and Fullbright; `tests`: the build's exact checks per photo
    (`free`: in a kept ear, only the front photo's), with its step and reach. `sharp` (tools/one_definition.py, his
    one sharpness): {"filters": {photo: f(colours, seen)}, "weight": per fine cell 0..1}: each photo's colours filtered
    to the front photo's sharpness before its averaging, the change (Lab) taken by each fine cell times its weight (0
    on what is kept exactly: nothing added there)."""
    import light
    from scipy import ndimage as ndi
    R, C = shape()
    size_mm = np.full((R, C), np.nan, np.float32)               # the photo pixel that coloured each fine cell (mm)
    own_f = np.repeat(np.repeat(own.astype(np.int8), F, 0), F, 1)
    r_f = np.full((R, C), np.nan, np.float32)
    lab_p = np.full((R, C, 3), np.nan, np.float32)
    lab_b = np.full((R, C, 3), np.nan, np.float32)
    pix_f = np.full((R, C), -1, np.int32)                     # the photo pixel each fine cell was given
    rep = dict(fine_grid=[R, C], fine_cell_deg=cell_deg(), points_per_photo_pixel=SUB * SUB,
               target_mm=TARGET_MM, photos={})
    for i, k in enumerate(keys):
        if k == "anchor":
            continue
        cells = own_f == i
        if not cells.any():
            continue
        m = models[k]
        mine = own == i
        r_f[cells] = surface_between(rB, mine, centre)[cells]
        dp = np.stack([upsample(dL_photo[..., c], mine) for c in range(3)], -1)
        db = np.stack([upsample(dL_fb[..., c], mine) for c in range(3)], -1)
        Xg = positions[k]
        mm = pixel_mm(Xg, m["seen"], m["cos"])
        col_p = np.asarray(m.get("colour", m["rgb"]), np.float64) * np.asarray(gains[k], np.float64)
        col_b = light.to_srgb(fb[k][0]) * 1.0
        filt = (sharp or {}).get("filters", {}).get(k)
        if filt is not None:                                      # his one sharpness (tools/one_definition.py)
            sp, sb = filt(col_p, m["seen"]), filt(col_b, m["seen"])
        factor = TARGET_MM / mm if mm < FINER_LIMIT * TARGET_MM else 1.0
        if factor > 1.0:
            col_p = average_down(col_p, m["seen"], factor)
            col_b = average_down(col_b, m["seen"], factor)
            if filt is not None:
                sp, sb = average_down(sp, m["seen"], factor), average_down(sb, m["seen"], factor)
        foot = footprint_mm(Xg, m["seen"])
        pts, par = subpixels(Xg, m["seen"])
        cl, pick = splat_index(pts, centre)
        W = m["seen"].shape[1]
        src_of = np.full(R * C, -1, np.int64)                    # per fine cell: the photo pixel whose point is there
        src_of[cl] = par[pick]
        src_of = src_of.reshape(R, C)
        r0, r1 = np.nonzero(cells.any(1))[0][[0, -1]]              # rows this photo governs (all columns: they wrap)
        r0, r1 = max(0, r0 - NEAREST_REACH), min(R, r1 + NEAREST_REACH + 1)
        sub = src_of[r0:r1]
        has = sub >= 0
        dist, (iy, ix) = ndi.distance_transform_edt(~has, return_indices=True)
        near = sub[iy, ix]                                        # the nearest point of this photo, copied
        near = np.where(dist <= NEAREST_REACH, near, -1)
        src_f = np.full((R, C), -1, np.int64); src_f[r0:r1] = near
        del dist, iy, ix, near, sub, has
        direct = cells & (src_of >= 0)
        nearest = cells & (src_of < 0) & (src_f >= 0)
        none = cells & (src_f < 0)
        ty, tx = np.nonzero(cells & (src_f >= 0))
        src = src_f[ty, tx]
        sy, sx = src // W, src % W
        lab_p[ty, tx] = lab_of(col_p[sy, sx]) + np.nan_to_num(dp[ty, tx])
        lab_b[ty, tx] = lab_of(col_b[sy, sx]) + np.nan_to_num(db[ty, tx])
        pix_f[ty, tx] = src
        if filt is not None:
            wv = np.asarray(sharp["weight"][ty, tx], np.float64)
            on = wv > 0                                           # weight 0: nothing added, exactly as before
            if on.any():
                wo, y_, x_ = wv[on][:, None], sy[on], sx[on]
                lab_p[ty[on], tx[on]] += wo * (lab_of(sp[y_, x_]) - lab_of(col_p[y_, x_]))
                lab_b[ty[on], tx[on]] += wo * (lab_of(sb[y_, x_]) - lab_of(col_b[y_, x_]))
            del sp, sb
        size_mm[ty, tx] = foot[sy, sx] * factor                  # averaged down: its squares' size
        my, mx = np.nonzero(none)                                 # nothing of the photo near: its build cell's colour
        lab_p[my, mx] = LB_photo[my // F, mx // F]
        lab_b[my, mx] = LB_fb[my // F, mx // F]
        del src_of, src_f
        rep["photos"][k] = dict(pixel_mm_where_seen_squarely=round(mm, 3),
                                averaged_down_by=round(factor, 2) if factor > 1 else None, fine_cells=int(cells.sum()),
                                a_point_of_its_own_in_the_cell=int(direct.sum()),
                                copied_from_its_nearest_point_slanted_pixel_bigger_than_the_cell=int(nearest.sum()),
                                no_point_within_2_build_cells_its_build_cells_colour=int(none.sum()))
        print(f"  fine {k}: {rep['photos'][k]}", flush=True)
    # his surface between the build's cells: every point checked exactly, as the build checks its own (the guard):
    # against every photo ranked above its photo and the floor (in a kept ear: the front photo only); a point that
    # fails moves in along its own line, 0.1 mm at a time, up to 2 mm; else left out
    ranks = {k: px.PHOTOS[k]["rank"] for k in keys}
    front = tests.get("anchor")
    guard = {}
    for i, k in enumerate(keys):
        if k == "anchor":
            continue
        rows, cols = np.nonzero(own_f == i)
        if not len(rows):
            continue
        higher = [tests[j] for j in keys if ranks[j] < ranks[k] and j in tests]
        fr = np.zeros(len(rows), bool)
        if free and k in free:
            fr = free[k][rows // F, cols // F]
        D = dirs_of(rows, cols)
        rr = r_f[rows, cols].astype(np.float64)
        coarse = rB[rows // F, cols // F]
        rr = np.where(np.isfinite(rr), rr, coarse)

        def ok_all(rv, sel):
            X = np.asarray(centre) + rv[:, None] * D[sel]
            out = np.ones(len(rv), bool)
            for s0 in range(0, len(rv), 1_000_000):
                sl = slice(s0, s0 + 1_000_000)
                a = np.all([t(X[sl]) for t in higher], axis=0) if higher else np.ones(len(X[sl]), bool)
                f_ = fr[sel][sl]
                if f_.any() and front is not None:
                    a = np.where(f_, front(X[sl]), a)
                out[sl] = a
            return out
        allidx = np.arange(len(rr))
        bad = ~ok_all(rr, allidx)
        failed = int(bad.sum()); moved = 0
        for n in range(1, int(round(reach / step)) + 1):
            if not bad.any():
                break
            b = np.flatnonzero(bad)
            rt = rr[b] - step * n
            good = ok_all(rt, b)
            rr[b[good]] = rt[good]; bad[b[good]] = False; moved += int(good.sum())
        rr[bad] = np.nan
        r_f[rows, cols] = rr.astype(np.float32)
        own_f[rows[bad], cols[bad]] = -1
        guard[k] = dict(points=int(len(rr)), failing_exact_check=failed, moved_in=moved, left_out=int(bad.sum()))
        print(f"  fine exact check {k}: {guard[k]}", flush=True)
    rep["exact_check_per_point"] = guard
    keep = (own_f > 0) & np.isfinite(r_f) & np.isfinite(lab_b[..., 0])
    out = dict(F=F, SUB=SUB, own=own_f, r=r_f, rgb_photo=np.where(keep[..., None], rgb_of(np.nan_to_num(lab_p)), 0),
               rgb_fullbright=np.where(keep[..., None], rgb_of(np.nan_to_num(lab_b)), 0), keep=keep,
               pixel_mm=np.where(keep, size_mm, np.nan).astype(np.float32),
               pix=np.where(keep, pix_f, -1).astype(np.int32))  # (index into its photo's pixels; step 4 reads it)
    rep["fine_points"] = int(keep.sum())
    rep["definition_by_area"] = definition(out)
    return out, rep


def definition(fine):
    """How much of the other photos' part of him has which pixel size, by area on him (a fine cell's area: its
    distance from his middle squared times its solid angle), with the fine cell's own size as the floor."""
    R, C = fine["own"].shape
    keep = fine["keep"]
    rows, cols = np.nonzero(keep)
    el = np.radians(90 - (rows + 0.5) * cell_deg())
    r = fine["r"][rows, cols].astype(np.float64)
    cell = np.radians(cell_deg()) * r * 10                       # mm, along a row of the grid
    area = (np.radians(cell_deg()) * r) ** 2 * np.cos(el)
    size = np.fmax(fine["pixel_mm"][rows, cols], cell)
    tot = area.sum()
    bands = [(0, 0.176), (0.176, 0.24), (0.24, 0.32), (0.32, 0.48), (0.48, np.inf)]
    out = {f"{a:.2f}-{b:.2f} mm" if np.isfinite(b) else f"over {a:.2f} mm":
           round(float(area[(size >= a) & (size < b)].sum() / tot) * 100, 1) for a, b in bands}
    out["unknown"] = round(float(area[~np.isfinite(size)].sum() / tot) * 100, 1)
    out["median_mm"] = round(float(np.nanmedian(size)), 3)
    return dict(percent_of_their_area=out, note="0.16 mm is the front photo's; up to 10% over counts as the same")


def points(fine, centre, which="rgb_fullbright"):
    """The fine cells the other photos make, as room points with colours."""
    rows, cols = np.nonzero(fine["keep"])
    X = np.asarray(centre) + fine["r"][rows, cols, None].astype(np.float64) * dirs_of(rows, cols)
    return X, fine[which][rows, cols].astype(float)


def spread(Xg, valid, colours, k=None, px_cm=TARGET_MM / 10, kmax=8):
    """Points for drawing: each stored pixel (of a photo, or a cell of a grid) spread as k x k points over the area it
    covers on him, each with that pixel's own colour (`colours`: per pixel, same shape as `valid`). k=None: per pixel,
    enough points that they are at most one drawing pixel (`px_cm`) apart (its farthest same-surface neighbour), up to
    kmax."""
    col = np.asarray(colours).reshape(-1, np.asarray(colours).shape[-1])
    if k is not None:
        pts, par = subpixels(Xg, valid, k)
        return pts, col[par]
    ys, xs = np.nonzero(valid)
    nb = _neighbours(Xg, valid, ys, xs)
    X0 = Xg[ys, xs]
    reach = np.max([np.linalg.norm(v - X0, axis=-1) for kk_, v in nb.items() if 0 in kk_], axis=0)   # along rows/cols
    kk = np.clip(np.ceil(reach / px_cm), 1, kmax).astype(int)
    del nb
    pts, cols = [], []
    for k_ in np.unique(kk):
        sel = np.zeros(valid.shape, bool); sel[ys[kk == k_], xs[kk == k_]] = True
        p_, par = subpixels(Xg, valid, int(k_), sel=sel)
        pts.append(p_.astype(np.float32)); cols.append(col[par])
    return np.concatenate(pts), np.concatenate(cols)


def fine_grid_points(fine, centre):
    """The fine cells as a grid of room points (H, W, 3), NaN where empty."""
    R, C = fine["own"].shape
    out = np.full((R, C, 3), np.nan, np.float32)
    rows, cols = np.nonzero(fine["keep"])
    out[rows, cols] = (np.asarray(centre) + fine["r"][rows, cols, None].astype(np.float64)
                       * dirs_of(rows, cols)).astype(np.float32)
    return out


def drawing_points(fine, centre, which="rgb_fullbright"):
    """For drawing: each photo's fine surface spread on its own (never joined across a seam to another photo's
    surface), as points, their colours, their surface facing (out of him) and which photo each comes from."""
    Xg = fine_grid_points(fine, centre)
    own, keep = fine["own"], fine["keep"]
    P, C, N, O = [], [], [], []
    for i in np.unique(own[keep]):
        m = keep & (own == i)
        c = np.concatenate([np.asarray(fine[which], np.float32), normals_of(Xg, m, centre)], -1)
        p_, c_ = spread(Xg, m, c)
        P.append(p_); C.append(c_[:, :3]); N.append(c_[:, 3:]); O.append(np.full(len(p_), i, np.int16))
        del c
    return np.concatenate(P), np.concatenate(C), np.concatenate(N), np.concatenate(O)


def fingerprint(own, r):
    """Which build a finer layer was made from (its owners and depths)."""
    import hashlib
    return hashlib.sha1(np.ascontiguousarray(own).tobytes() +
                        np.ascontiguousarray(np.nan_to_num(np.asarray(r, np.float64), nan=-1.0)).tobytes()).hexdigest()


HOLE = (235, 40, 70)           # a hole: what shows there is the inside of his surface


def normals_of(Xg, valid, centre):
    """Each grid point's surface direction (from its neighbours along both grid axes), turned to face out of him
    (away from his middle). NaN where a neighbour is missing on both sides."""
    X = np.where(valid[..., None], Xg, np.nan).astype(np.float64)
    def shifted(s, axis):                                         # X[i + s] along `axis`, NaN past the edge
        out = np.full_like(X, np.nan)
        src = [slice(None)] * 3; dst = [slice(None)] * 3
        src[axis] = slice(max(s, 0), X.shape[axis] + min(s, 0)); dst[axis] = slice(max(-s, 0), X.shape[axis] + min(-s, 0))
        out[tuple(dst)] = X[tuple(src)]
        return out
    def d(axis):
        f = shifted(1, axis) - X; b = X - shifted(-1, axis)
        return np.where(np.isfinite(f), f, b)
    n = np.cross(d(1), d(0))
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
    out = np.sign(np.sum(n * (X - np.asarray(centre)), axis=-1, keepdims=True))
    return (n * out).astype(np.float32)


def view_render(pts, colours, view, px_per_cm=10 / TARGET_MM, size_cm=26, centre=None, see_through_cm=0.3,
                holes=True, normals=None, hole_colour=HOLE):
    """His model as a picture with one picture pixel per 0.16 mm (his pixel size): every point drawn in the one pixel
    it falls in, nearest wins (give it points spread over their pixels' areas: `spread`); a pixel no point reached, or
    one showing something far behind its neighbours (his far side through a gap), takes its nearest neighbour's
    colour (copied, never mixed). `holes`: where what shows is the inside of his surface (its outward side faces away
    from the viewer: `normals`, else its direction from his middle), the pixel is painted `hole_colour`: a hole in front."""
    right, up, fwd = px.view_axes(**view)
    c = np.asarray(centre)
    u = (pts - c) @ right; v = (pts - c) @ up; d = (pts - c) @ fwd
    if holes:
        far = (d / np.maximum(np.linalg.norm(pts - c, axis=-1), 1e-9)) > 0.25
        if normals is not None:
            nf = np.asarray(normals, float) @ fwd
            far = np.where(np.isfinite(nf), nf > 0.2, far)
        colours = np.where(far[:, None], np.array(hole_colour, float), np.asarray(colours, float))
    n = int(round(size_cm * px_per_cm))
    x = np.floor(n / 2 + u * px_per_cm).astype(np.int64); y = np.floor(n / 2 - v * px_per_cm).astype(np.int64)
    ok = (x >= 0) & (x < n) & (y >= 0) & (y < n)
    x, y, d, col = x[ok], y[ok], d[ok], np.asarray(colours)[ok]
    pix = y * n + x
    order = np.lexsort((d, pix))
    first = np.r_[True, pix[order][1:] != pix[order][:-1]]
    sel = order[first]
    depth = np.full(n * n, np.inf); depth[pix[sel]] = d[sel]
    img = np.full((n * n, 3), 255, np.uint8); img[pix[sel]] = np.clip(col[sel], 0, 255).astype(np.uint8)
    return fill(img.reshape(n, n, 3), depth.reshape(n, n), see_through_cm)


def camera_render(proj, H, W, pts, colours, see_through_cm=0.3, ids=None):
    """His model through a photo's own camera, one point per pixel it falls in, nearest wins, gaps filled as in
    `view_render`. With `ids`: also which id drew each pixel (-1: none)."""
    u, v, z = proj(pts)
    x = np.floor(np.nan_to_num(u, nan=-1)).astype(np.int64); y = np.floor(np.nan_to_num(v, nan=-1)).astype(np.int64)
    ok = (x >= 0) & (x < W) & (y >= 0) & (y < H) & (z > 0)
    x, y, z, col = x[ok], y[ok], z[ok], np.asarray(colours)[ok]
    pix = y * W + x
    order = np.lexsort((z, pix))
    first = np.r_[True, pix[order][1:] != pix[order][:-1]]
    sel = order[first]
    depth = np.full(H * W, np.inf); depth[pix[sel]] = z[sel]
    img = np.full((H * W, 3), 255, np.uint8); img[pix[sel]] = np.clip(col[sel], 0, 255).astype(np.uint8)
    who = None
    if ids is not None:
        who = np.full(H * W, -1, np.int64); who[pix[sel]] = np.asarray(ids)[ok][sel]; who = who.reshape(H, W)
    return fill(img.reshape(H, W, 3), depth.reshape(H, W), see_through_cm, who)


def fill(img, depth, see_through_cm=0.3, who=None):
    """Pixels no point reached (5+ of 8 neighbours drawn), or showing something far behind their nearest neighbour,
    take that neighbour's colour, copied."""
    n0, n1 = depth.shape
    for _ in range(3):
        pd = np.pad(depth, 1, constant_values=np.inf)
        pi = np.pad(img, ((1, 1), (1, 1), (0, 0)), constant_values=255)
        nbs = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
        nb_d = np.stack([pd[1 + dy:1 + dy + n0, 1 + dx:1 + dx + n1] for dy, dx in nbs])
        nb_i = np.stack([pi[1 + dy:1 + dy + n0, 1 + dx:1 + dx + n1] for dy, dx in nbs])
        filled = np.isfinite(nb_d).sum(0)
        j = np.argmin(nb_d, 0)
        dmin = np.take_along_axis(nb_d, j[None], 0)[0]
        hole = (~np.isfinite(depth) & (filled >= 5)) | (np.isfinite(depth) & (depth > dmin + see_through_cm)
                                                         & (filled >= 5))
        if not hole.any():
            break
        yy, xx = np.nonzero(hole)
        img[yy, xx] = nb_i[j[yy, xx], yy, xx]
        if who is not None:
            pw = np.pad(who, 1, constant_values=-1)
            nb_w = np.stack([pw[1 + dy:1 + dy + n0, 1 + dx:1 + dx + n1] for dy, dx in nbs])
            who[yy, xx] = nb_w[j[yy, xx], yy, xx]
        depth[yy, xx] = dmin[yy, xx]
    return img if who is None else (img, who)
