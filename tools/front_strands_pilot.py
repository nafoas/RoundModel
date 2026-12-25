"""Regularizer step 4 pilot, his left (a TRIAL: nothing here changes his model).

Where the front photo sees his left side at a slant, each of its pixels covers a long patch of him (median 0.84 mm,
up to 2 mm), drawn as smeared streaks beside 07's sharp strands. Inside each such patch, 07's own strands (its
Fullbright, at the same direction from his middle, exactly where the build puts 07) are laid on, and each patch's
average is kept exactly the front pixel's own value (whole numbers, sums equal), so the front photo from its own
camera cannot change. Sensitive Bnuy Areas are left alone (his eyes and marks, nose, mouth, whisker pads, ears,
peets, every untouched element, every whisker and wisp).

    python tools/front_strands_pilot.py           # the pilot's points (.cache/front_strands_pilot/)
    python tools/front_strands_pilot.py --draw    # his left side before and after, at his pixel size
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pixel_models as px  # noqa: E402

OUT = px.CACHE / "front_strands_pilot"
REPORT = Path(__file__).resolve().parent.parent / "data/scene/overlay/front_strands_pilot.json"
COS_FULL, COS_NONE = 0.30, 0.55        # 07's strands fully where the front sees him at cos <= 0.30, none at >= 0.55
GAP_CM = 3.0                           # 07's surface within this along his radius (the front's rim lies inside 07's)
CLEAR_PX = dict(untouched=40, eyes=80, whisker_pads=120, whiskers=4)   # front pixels kept clear of each
SIDE_CM = 2.0                          # his left side: more than this to his left of his middle


def keep_averages(base8, new, group):
    """Whole-number colours near `new` whose sum over each group is exactly the sum of `base8` there (each front
    pixel's patch keeps its average). `new` must already average to `base8` in each group but for rounding; each
    point then moves by at most one level. base8: (n, 3) int; new: (n, 3) float; group: (n,) ints 0..G-1."""
    base8 = np.asarray(base8, int)
    out = np.rint(new).astype(int)
    n_g = np.bincount(group)
    order0 = np.argsort(group, kind="stable")
    starts = np.r_[0, np.cumsum(n_g)[:-1]]
    for c in range(3):
        need = np.bincount(group, weights=base8[:, c], minlength=len(n_g)) - np.bincount(
            group, weights=out[:, c], minlength=len(n_g))
        need = np.rint(need).astype(int)
        if np.any(np.abs(need) > n_g):                     # more than one step per point: not just rounding
            raise ValueError("keep_averages: the new colours do not average to the old ones")
        frac = new[:, c] - out[:, c]                       # who rounded furthest gets the remainder first
        key = -frac * np.sign(need[group] + 1e-9)
        order = order0[np.lexsort((key[order0], group[order0]))]
        rank = np.empty(len(order), int)
        rank[order] = np.arange(len(order)) - np.repeat(starts, n_g)
        out[:, c] += np.where(rank < np.abs(need)[group], np.sign(need[group]), 0)
    return out


def allowed_pixels():
    """The front pixels the pilot may touch: his plain fur on his head, body and undercarriage, clear of every
    Sensitive Bnuy Area."""
    import light
    E = np.load(px.CACHE / "l0_anchor_elements.npz")
    el, reg = E["el"], E["reg"]
    clear = lambda m, d: ndi.distance_transform_edt(~m) > d
    ok = (clear(np.isin(el, light.NOT_TOUCHED), CLEAR_PX["untouched"])
          & clear(np.isin(el, (light.EYE, light.SHINE, light.RING, light.EYE_AND_RING)), CLEAR_PX["eyes"])
          & clear(np.isin(el, (light.NOSE, light.MOUTH, light.NOSE_FUR)), CLEAR_PX["whisker_pads"])
          & clear(el == light.STRAND, CLEAR_PX["whiskers"]))
    return np.isin(reg, (1, 2, 3)) & (el == light.FUR) & ok


def front_points(A, XA):
    """The front pixels spread over their patches, as the build draws them (fine_surface.spread), with the pixel
    each point belongs to."""
    import fine_surface as fs
    seen = A["seen"]
    ys, xs = np.nonzero(seen)
    nb = fs._neighbours(XA, seen, ys, xs)
    X0 = XA[ys, xs]
    reach = np.max([np.linalg.norm(v - X0, axis=-1) for kk_, v in nb.items() if 0 in kk_], axis=0)
    kk = np.clip(np.ceil(reach / (fs.TARGET_MM / 10)), 1, 8).astype(int)
    del nb
    P, PAR = [], []
    for k_ in np.unique(kk):
        sel = np.zeros(seen.shape, bool)
        sel[ys[kk == k_], xs[kk == k_]] = True
        p_, par = fs.subpixels(XA, seen, int(k_), sel=sel)
        P.append(p_.astype(np.float32))
        PAR.append(par)
    return np.concatenate(P), np.concatenate(PAR), reach


def photo_as_built(k, centre, box):
    """Photo k's points exactly where the build puts them (stage A move, earlier bend, meet bend and hand-over)."""
    import seam_optimizer as so
    import meet_parts
    m = px.load(k)
    moves = {kk: np.array(v) for kk, v in json.loads((px.CACHE / "stage_a_moves.json").read_text())["moves"].items()}
    X = so.bent(so.move(px.room(m, px.place(m, box)).reshape(-1, 3), moves[k], centre).reshape(m["P"].shape),
                so.load_bends().get(k), centre)
    mb = np.load(px.CACHE / "meet_bends.npz")
    d = meet_parts.at_points(mb[f"bend_{k}"], X, centre, mb[f"hand_{k}"])
    return m, so.bent(X, np.nan_to_num(d), centre)


def main(argv) -> int:
    if "--draw" in argv:
        return draw()
    from scipy.spatial import cKDTree
    import light
    import seam_optimizer as so
    z = np.load(px.CACHE / "optimized.npz")
    centre = np.asarray(z["centre"], float)
    box = px.his_box()
    A = px.load("anchor")
    XA = px.room(A, px.anchor_placement(A))
    seen, cosA = A["seen"], np.nan_to_num(A["cos"])
    col = np.asarray(light.to_srgb(so.fullbright_of("anchor", A)[0]), float)   # as his model draws the front photo
    band = seen & (XA[..., 0] > centre[0] + SIDE_CM) & (cosA < COS_NONE)
    allowed = allowed_pixels()
    band_all = int(band.sum())
    band &= allowed

    M7, X7 = photo_as_built("07", centre, box)
    C7 = np.asarray(light.to_srgb(so.fullbright_of("07", M7)[0]), float)
    s7 = M7["seen"] & np.all(np.isfinite(X7), -1)
    cos7 = np.nan_to_num(M7["cos"])
    U7 = X7 - centre
    R7 = np.linalg.norm(U7, axis=-1)
    U7 = U7 / np.maximum(R7, 1e-9)[..., None]
    ys7, xs7 = np.nonzero(s7)
    tree = cKDTree(U7[ys7, xs7])
    dUx, dUy = np.gradient(U7, axis=1), np.gradient(U7, axis=0)

    P, PAR, reach = front_points(A, XA)
    C0 = col.reshape(-1, 3)[PAR]
    inb = band.reshape(-1)[PAR]
    Pb = P[inb].astype(float)
    u = Pb - centre
    rb = np.linalg.norm(u, axis=-1)
    u = u / rb[:, None]
    dist, j = tree.query(u)                                   # 07 at the same direction from his middle
    y0, x0 = ys7[j], xs7[j]
    J = np.stack([dUx[y0, x0], dUy[y0, x0]], -1)
    dxy = np.clip(np.nan_to_num(np.einsum("nij,nj->ni", np.linalg.pinv(J), u - U7[y0, x0])), -1, 1)
    xf, yf = x0 + dxy[:, 0], y0 + dxy[:, 1]
    H7, W7 = s7.shape
    xa = np.clip(np.floor(xf).astype(int), 0, W7 - 2)
    ya = np.clip(np.floor(yf).astype(int), 0, H7 - 2)
    fx, fy = np.clip(xf - xa, 0, 1), np.clip(yf - ya, 0, 1)
    wts = [((1 - fx) * (1 - fy), 0, 0), (fx * (1 - fy), 0, 1), ((1 - fx) * fy, 1, 0), (fx * fy, 1, 1)]
    four = np.all([s7[ya + a, xa + b] for _, a, b in wts], axis=0)
    c7 = sum(w[:, None] * C7[ya + a, xa + b] for w, a, b in wts)
    r7 = sum(w * R7[ya + a, xa + b] for w, a, b in wts)
    gap = rb - r7
    near = dist <= 2 * (np.linalg.norm(dUx[y0, x0], axis=-1) + np.linalg.norm(dUy[y0, x0], axis=-1))
    ok = four & near & (np.abs(gap) <= GAP_CM) & (cos7[ya, xa] >= 0.2)

    par_b = PAR[inb]
    uniq, inv = np.unique(par_b, return_inverse=True)
    n_all, n_ok = np.bincount(inv), np.bincount(inv, weights=ok)
    full = (n_ok >= 2) & (n_all >= 4)
    mean7 = np.stack([np.bincount(inv, weights=np.where(ok, c7[:, c], 0)) for c in range(3)], 1) / np.maximum(
        n_ok, 1)[:, None]
    det = np.where((ok & full[inv])[:, None], c7 - mean7[inv], 0.0)     # 07's strands, 0 on average in each patch
    w = np.clip((COS_NONE - cosA.reshape(-1)[par_b]) / (COS_NONE - COS_FULL), 0, 1)
    base = C0[inb]
    step = w[:, None] * det
    with np.errstate(divide="ignore"):
        lim = np.where(step > 0, (255 - base) / step, np.where(step < 0, base / -step, np.inf))
    s_px = np.ones(len(uniq))
    np.minimum.at(s_px, inv, np.minimum(lim.min(1), 1.0))             # never past black or white
    orig8 = np.rint(base).astype(int)
    new8 = keep_averages(orig8, base + s_px[inv][:, None] * step, inv)
    assert new8.min() >= 0 and new8.max() <= 255
    same = np.all(np.stack([np.bincount(inv, weights=new8[:, c]) for c in range(3)], 1)
                  == np.stack([np.bincount(inv, weights=orig8[:, c]) for c in range(3)], 1), axis=1)
    changed = np.bincount(inv, weights=(np.abs(new8 - orig8).sum(1) > 0)) > 0
    patch_mm = 20 * reach[band[seen]]
    rep = dict(trial_only=True, photos=["anchor", "07"],
               left_side_slanted_front_pixels=band_all, allowed_clear_of_sensitive_areas=int(band.sum()),
               given_07s_strands=int(changed.sum()),
               each_pixels_average_exactly_its_own=f"{int(same.sum())} of {len(uniq)}",
               patch_mm_p10_50_90=[round(float(v), 2) for v in np.percentile(patch_mm, [10, 50, 90])],
               radial_gap_cm_p5_50_95=[round(float(v), 2) for v in np.percentile(gap[four & near], [5, 50, 95])],
               strand_detail_rms_levels=round(float(np.sqrt(((new8 - orig8) ** 2).mean())), 2),
               cos_full_none=[COS_FULL, COS_NONE], gap_limit_cm=GAP_CM, clear_px=CLEAR_PX)
    print(rep, flush=True)
    C1 = np.rint(C0).astype(np.uint8)
    C1[inb] = new8.astype(np.uint8)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "points.npz", P=P, C0=np.rint(C0).astype(np.uint8), C1=C1)
    REPORT.write_text(json.dumps(rep, indent=1) + "\n")
    return 0


def draw():
    from PIL import Image
    import fine_surface as fs
    z = np.load(px.CACHE / "optimized.npz")
    centre = np.asarray(z["centre"], float)
    fine = dict(np.load(px.CACHE / "optimized_fine.npz"))
    pp = np.load(OUT / "points.npz")
    A = px.load("anchor")
    XA = px.room(A, px.anchor_placement(A))
    PM, NM = fs.spread(XA, A["seen"], fs.normals_of(XA, A["seen"], centre))
    assert len(PM) == len(pp["P"]) and np.allclose(PM, pp["P"], atol=1e-4)
    PF, CF, NF, _ = fs.drawing_points(fine, centre, "rgb_fullbright")
    P_all, N_all = np.concatenate([PF, PM]), np.concatenate([NF, NM])
    for tag in ("C0", "C1"):
        img = fs.view_render(P_all, np.concatenate([CF, pp[tag].astype(np.float32)]), px.VIEWS["his left"],
                             centre=centre, normals=N_all)
        Image.fromarray(img.astype(np.uint8)).save(OUT / f"left_{'before' if tag == 'C0' else 'after'}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
