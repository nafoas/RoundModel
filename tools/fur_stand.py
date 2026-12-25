"""Why two photos of the same patch of him disagree on his fur's direction (Regularizer step 1's open question), and
what his strands really do. Measuring only: nothing of any photo is traced or cut out, nothing in his model changes.

The grain map (tools/three_maps.py) reads each photo's strand lines in its own picture and turns them onto his surface
as if his strands lay flat in it. Tested here, on his back and sides where photos 03, 04, 05, 06 and 07 overlap:

1. Flat?  Each photo's picture line and its camera fix a plane the strand lies in (this needs no depth). If his strands
   lay flat, where that plane cuts his MODEL's surface would be the strand, the same for every photo. Two photos'
   results are compared (and, for reference, the grain map's own way, with each photo's own depth surface).
2. Standing?  Two photos' planes cut in one line: the strand's 3D direction. Its angle above his model's surface is
   the elevation (0 lying flat, 90 standing straight out); along his surface, its lay. A control: the same with one
   photo's lines turned 90 deg (what lines unrelated to his strands give).
3. Where each photo's strand lines fan out from (the picture point that best explains them as lines out of one point),
   and where that point is on his body. A crown in his fur would be one place on him for every photo; strands that
   stand out fan out from a different place for each camera, in front of it.
4. A third photo checks it: the 3D direction from the two photos either side, drawn into the middle photo's own
   picture, against the strands that photo shows; and the grain map's way (one outer photo's direction carried over).

5. His strands over all of him (--map): wherever two or more photos (all ten, the front photo included, measuring
   only) see a patch, the 3D direction every photo's plane there holds best (the least eigenvector of the sum of
   their planes, each photo counted once), with its elevation and which way its tip leans along his surface.

Usage: python tools/fur_stand.py -> data/scene/overlay/fur_stand.json (the numbers) and .cache/fur_stand.npz;
python tools/fur_stand.py --map [--reuse] -> .cache/his_strands.npz and data/scene/overlay/his_strands.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

KEYS = ("03", "04", "05", "06", "07")      # round his back and sides, each beside the next
COS_MIN = 0.35                             # pixels the photo sees at least this head-on (wider than the map's 0.6, so
COH_MIN = 0.5                              # that three photos overlap); strands read clearly (structure coherence)
COND_MIN = 0.3                             # two planes must cross at least this clearly (sin of their angle)
OUT_JSON = ROOT / "data/scene/overlay/fur_stand.json"


def line_diff_deg(a, b):
    """Angle between two undirected lines given by angles (radians), 0-90 deg."""
    return np.degrees(np.abs(np.angle(np.exp(2j * (np.asarray(a) - np.asarray(b)))))) / 2


def plane_normal(X, cam, t):
    """The plane through the camera and the 3D point X that holds every direction the photo shows as the same picture
    line; t is any direction in it (e.g. the photo's own lift of its picture line). Unit normals, one per row."""
    n = np.cross(np.asarray(X, float) - np.asarray(cam, float), np.asarray(t, float))
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


def strand_from_two(na, nb):
    """The 3D line two such planes share (unit), and how clearly they cross (sin of their angle)."""
    h = np.cross(na, nb)
    s = np.linalg.norm(h, axis=-1)
    return h / np.maximum(s[..., None], 1e-12), s


def flat_on_surface(n, N):
    """If the strand lay flat: where the photo's plane (normal n) cuts his surface (normal N). Unit."""
    l = np.cross(N, n)
    return l / np.maximum(np.linalg.norm(l, axis=-1, keepdims=True), 1e-12)


def elevation_deg(h, N):
    """The strand's angle above his surface (0 flat, 90 straight out)."""
    return np.degrees(np.arcsin(np.clip(np.abs((h * N).sum(-1)), 0.0, 1.0)))


def model_frame(z):
    """His model's surface points, normals and the frame the grain map uses (round him, up) on every cell."""
    import pixel_models as px
    centre = np.asarray(z["centre"], float)
    r = z["r"].astype(float)
    D = px.cell_dirs()
    X = centre + r[..., None] * D
    N = np.cross(np.gradient(X, axis=1), np.gradient(X, axis=0))
    N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)
    N *= np.sign((N * D).sum(-1, keepdims=True))
    e_round = np.cross(np.array([0.0, 1.0, 0.0]), D)
    e_round /= np.maximum(np.linalg.norm(e_round, axis=-1, keepdims=True), 1e-9)
    e_up = np.cross(D, e_round)
    return X, N, e_round, e_up


def grain_cells(key, box, centre, shape):
    """The grain map's own reading for one photo, on every cell it sees (cos >= COS_MIN, strands clear): the angle on
    his surface (radians, from round him towards up), each photo's own depth used to turn it onto his surface."""
    import pixel_models as px
    import light
    import three_maps as tm
    m = px.load(key)
    pl = px.place(m, box)
    X = px.room(m, pl)
    theta, coh = tm.grain_in_picture(m["rgb"])
    el = np.load(px.CACHE / f"l0_elements_{key}.npz")["el"]
    ok = m["seen"] & np.isin(el, (light.FUR,)) & (np.nan_to_num(m["cos"]) >= COS_MIN) & np.isfinite(X[..., 0])
    dXx = np.gradient(X, axis=1)
    dXy = np.gradient(X, axis=0)
    yy, xx = np.nonzero(ok)
    t = np.cos(theta[yy, xx])[:, None] * dXx[yy, xx] + np.sin(theta[yy, xx])[:, None] * dXy[yy, xx]
    _, rr, cc = px.to_cells(X[yy, xx], centre)
    R, C = shape
    ri = np.clip(rr.astype(int), 0, R - 1)
    ci = cc.astype(int) % C
    Dd = px.cell_dirs()[ri, ci]
    er = np.cross(np.array([0.0, 1.0, 0.0]), Dd)
    er /= np.maximum(np.linalg.norm(er, axis=1, keepdims=True), 1e-9)
    eu = np.cross(Dd, er)
    ang = np.arctan2((t * eu).sum(1), (t * er).sum(1))
    w = coh[yy, xx] * np.nan_to_num(m["cos"])[yy, xx] * (coh[yy, xx] > COH_MIN)
    c_ = np.zeros(shape)
    s_ = np.zeros(shape)
    n_ = np.zeros(shape)
    np.add.at(c_, (ri, ci), w * np.cos(2 * ang))
    np.add.at(s_, (ri, ci), w * np.sin(2 * ang))
    np.add.at(n_, (ri, ci), w)
    return np.where(n_ > 0.5, 0.5 * np.arctan2(s_, c_), np.nan), m, pl


def fan_centre(theta, ok, mask, min_px=120, n=40000):
    """The picture point the strand lines best fan out from: the point c that makes the lines most nearly point at it
    (least mean sin^2 of the angle between each line and the direction to c, over lines more than min_px away).
    Returns (x, y, mean sin^2); lines at random give 0.5."""
    yy, xx = np.nonzero(ok)
    if len(yy) > n:
        sel = np.random.default_rng(0).choice(len(yy), n, replace=False)
        yy, xx = yy[sel], xx[sel]
    th = theta[yy, xx]

    def cost(cx, cy):
        dx, dy = xx - cx, yy - cy
        f = np.hypot(dx, dy) > min_px
        return float(np.mean(np.sin(th[f] - np.arctan2(dy[f], dx[f])) ** 2)) if f.any() else 1.0
    ys, xs = np.nonzero(mask)
    best = min((cost(cx, cy), cx, cy) for cy in range(int(ys.min()), int(ys.max()), 20)
               for cx in range(int(xs.min()), int(xs.max()), 20))
    _, bx, by = best
    best = min([best] + [(cost(cx, cy), cx, cy) for cy in range(by - 20, by + 21, 4) for cx in range(bx - 20, bx + 21, 4)])
    return best[1], best[2], best[0]


def _up_round(d):
    d = np.asarray(d, float) / np.linalg.norm(d)
    return [round(float(np.degrees(np.arcsin(d[1])))), round(float(np.degrees(np.arctan2(d[0], d[2]))))]


ALL_KEYS = ("anchor", "17", "08", "03", "07", "09", "10", "04", "06", "05")
MAP_COND = 0.05             # the planes must hold one direction clearly better than any other (second eigenvalue,
                            # each photo counted once: two photos crossing at 26 deg give 0.05)


def plane_sums(key, box, centre, shape, cos_min=COS_MIN):
    """One photo's strand planes summed per cell of his model, its pixels averaged (the photo counts once): the 3x3
    sum of n n^T over its pixels there divided by their weight, and that weight."""
    import pixel_models as px
    import light
    import three_maps as tm
    m = px.load(key)
    pl = px.place(m, box)
    X = px.room(m, pl)
    cam = np.asarray(pl["shift"], float)
    theta, coh = tm.grain_in_picture(m["rgb"])
    el = np.load(px.CACHE / (f"l0_elements_{key}.npz" if key != "anchor" else "l0_anchor_elements.npz"))["el"]
    cos = np.nan_to_num(m["cos"])
    ok = m["seen"] & np.isin(el, (light.FUR,)) & (cos >= cos_min) & (coh > COH_MIN) & np.isfinite(X[..., 0])
    yy, xx = np.nonzero(ok)
    dXx = np.gradient(X, axis=1)[yy, xx]
    dXy = np.gradient(X, axis=0)[yy, xx]
    t = np.cos(theta[yy, xx])[:, None] * dXx + np.sin(theta[yy, xx])[:, None] * dXy
    n = plane_normal(X[yy, xx], cam, t)
    w = coh[yy, xx] * cos[yy, xx]
    _, rr, cc = px.to_cells(X[yy, xx], centre)
    R, C = shape
    ri = np.clip(rr.astype(int), 0, R - 1)
    ci = cc.astype(int) % C
    S = np.zeros((R, C, 3, 3))
    W = np.zeros((R, C))
    for i in range(3):
        for j in range(i, 3):
            np.add.at(S[..., i, j], (ri, ci), w * n[:, i] * n[:, j])
            if j != i:
                S[..., j, i] = S[..., i, j]
    np.add.at(W, (ri, ci), w)
    S /= np.maximum(W, 1e-12)[..., None, None]
    return S, W


def strands_from_planes(S, K, N):
    """Per cell: the direction the summed planes hold best (unit, tip outward from his surface), how clearly
    (second eigenvalue over K photos) and how well all agree (smallest over second; 0 = all planes hold it)."""
    lam, vec = np.linalg.eigh(S)
    h = vec[..., :, 0]
    h = h * np.where((h * N).sum(-1, keepdims=True) < 0, -1.0, 1.0)
    cond = lam[..., 1] / np.maximum(K, 1)
    resid = lam[..., 0] / np.maximum(lam[..., 1], 1e-12)
    return h, cond, resid


def strand_map(z, keys=ALL_KEYS):
    import pixel_models as px
    centre = np.asarray(z["centre"], float)
    box = px.his_box()
    X, N, e_round, e_up = model_frame(z)
    shape = X.shape[:2]
    S = np.zeros(shape + (3, 3))
    K = np.zeros(shape)
    by = {}
    for k in keys:
        Sk, Wk = plane_sums(k, box, centre, shape)
        have = Wk > 0.5
        S[have] += Sk[have]
        K += have
        by[k] = int(have.sum())
        print(f"  {k}: {by[k]} cells", flush=True)
    sel = K >= 2
    h = np.full(shape + (3,), np.nan)
    cond = np.zeros(shape)
    resid = np.full(shape, np.nan)
    hs, cs, rs = strands_from_planes(S[sel], K[sel], N[sel])
    h[sel], cond[sel], resid[sel] = hs, cs, rs
    good = sel & (cond >= MAP_COND) & np.isfinite(N[..., 0])
    elev = np.where(good, elevation_deg(np.nan_to_num(h), N), np.nan)
    tang = h - (h * N).sum(-1, keepdims=True) * N
    lean = np.where(good, np.degrees(np.arctan2((tang * e_up).sum(-1), (tang * e_round).sum(-1))) % 360, np.nan)
    return dict(h=np.where(good[..., None], h, np.nan).astype(np.float32), elevation=elev.astype(np.float32),
                lean=lean.astype(np.float32), photos=K.astype(np.int8), clarity=cond.astype(np.float32),
                agreement=np.where(good, resid, np.nan).astype(np.float32)), by


def _pct(v):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return [round(float(x), 1) for x in np.percentile(v, [25, 50, 75])] if len(v) else None


def main_map(reuse=False) -> int:
    import pixel_models as px
    import who_makes_what as wmw
    z = np.load(px.CACHE / "optimized.npz")
    cached = px.CACHE / "his_strands.npz"
    if reuse and cached.exists():
        maps = dict(np.load(cached))
        by = json.loads((ROOT / "data/scene/overlay/his_strands.json").read_text())["photos_cells"]
    else:
        maps, by = strand_map(z)
        np.savez_compressed(cached, **maps)
    own, r = z["own"], z["r"].astype(float)
    him = (own >= 0) & np.isfinite(r)
    area = wmw.cell_area(np.where(np.isfinite(r), r, np.nanmedian(r)))
    good = him & np.isfinite(maps["elevation"])
    D = px.cell_dirs()
    up = np.degrees(np.arcsin(D[..., 1]))
    rnd = np.degrees(np.arctan2(D[..., 0], D[..., 2]))
    parts = {"top of him (above 45 deg up)": up > 45, "his front (round -45 to 45)": (up <= 45) & (up > -45) & (np.abs(rnd) < 45),
             "his sides (round 45 to 135 either side)": (up <= 45) & (up > -45) & (np.abs(rnd) >= 45) & (np.abs(rnd) <= 135),
             "his back (round beyond 135)": (up <= 45) & (up > -45) & (np.abs(rnd) > 135), "underneath (below 45 down)": up <= -45}
    rows = {}
    for name, mk in parts.items():
        g = good & mk
        lean = maps["lean"][g]
        down = float(np.mean(np.cos(np.radians(lean - 270)) > np.cos(np.radians(45)))) if g.any() else None
        rows[name] = dict(share_with_strands=round(float(area[g].sum() / max(area[him & mk].sum(), 1e-12)), 2),
                          elevation_deg_p25_50_75=_pct(maps["elevation"][g]),
                          tips_leaning_within_45_deg_of_straight_down=None if down is None else round(down, 2),
                          where_3_or_more_photos_all_planes_agree_within_0_1=round(float(np.mean(
                              maps["agreement"][g & (maps["photos"] >= 3)] < 0.1)), 2)
                          if (g & (maps["photos"] >= 3)).any() else None)
    rep = dict(about="His strands over all of him: where two or more photos see a patch, the 3D direction their strand "
                     "planes hold best (measuring only; nothing in his model changed). Elevation 0 = lying flat, 90 = "
                     "standing straight out; lean: which way the tip leans along his surface (0 round him, 90 up, 270 "
                     "down); agreement (smallest over second eigenvalue): 0 = every photo's plane holds the direction exactly.",
               status="first pass, not yet verified by the owner", photos_cells=by,
               share_of_him_with_strands=round(float(area[good].sum() / area[him].sum()), 3),
               settings=dict(cos_min=COS_MIN, coherence_min=COH_MIN, clarity_min=MAP_COND), by_part=rows)
    (ROOT / "data/scene/overlay/his_strands.json").write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps(rep, indent=1))
    return 0


def main(argv=()) -> int:
    import pixel_models as px
    import light
    import three_maps as tm
    if "--map" in argv:
        return main_map(reuse="--reuse" in argv)
    z = np.load(px.CACHE / "optimized.npz")
    centre = np.asarray(z["centre"], float)
    box = px.his_box()
    X, N, e_round, e_up = model_frame(z)
    shape = X.shape[:2]
    per, photo, cam = {}, {}, {}
    for k in KEYS:
        per[k], m, pl = grain_cells(k, box, centre, shape)
        photo[k] = (m, pl)
        cam[k] = np.asarray(pl["shift"], float)          # its camera in his room (the placement's origin)
        print(f"  {k}: {int(np.isfinite(per[k]).sum())} cells", flush=True)

    def t_of(k, ys, xs, turn=0.0):
        a = per[k][ys, xs] + turn
        return np.cos(a)[:, None] * e_round[ys, xs] + np.sin(a)[:, None] * e_up[ys, xs]

    pairs = {}
    for i, a in enumerate(KEYS):
        for b in KEYS[i + 1:]:
            mm = np.isfinite(per[a]) & np.isfinite(per[b]) & np.isfinite(X[..., 0]) & np.isfinite(N[..., 0])
            if mm.sum() < 500:
                continue
            ys, xs = np.nonzero(mm)
            Xc, Nc = X[ys, xs], N[ys, xs]
            na = plane_normal(Xc, cam[a], t_of(a, ys, xs))
            nb = plane_normal(Xc, cam[b], t_of(b, ys, xs))
            fa, fb = flat_on_surface(na, Nc), flat_on_surface(nb, Nc)
            d_flat = np.degrees(np.arccos(np.clip(np.abs((fa * fb).sum(1)), 0, 1)))
            d_own = line_diff_deg(per[a][ys, xs], per[b][ys, xs])
            h, s = strand_from_two(na, nb)
            good = s > COND_MIN
            el = elevation_deg(h, Nc)
            na90 = plane_normal(Xc, cam[a], t_of(a, ys, xs, np.pi / 2))
            h90, s90 = strand_from_two(na90, nb)
            el90 = elevation_deg(h90, Nc)
            hl = h - (h * Nc).sum(1, keepdims=True) * Nc
            lay = np.degrees(np.arctan2((hl * e_up[ys, xs]).sum(1), (hl * e_round[ys, xs]).sum(1))) % 180
            dd = (Xc - centre).mean(0)
            dd /= np.linalg.norm(dd)
            pairs[f"{a} & {b}"] = dict(
                cells=int(mm.sum()), where_up_round_deg=[round(float(np.degrees(np.arcsin(dd[1])))),
                                                          round(float(np.degrees(np.arctan2(dd[0], dd[2]))))],
                grain_map_way_median_deg=round(float(np.median(d_own)), 1),
                flat_on_his_model_median_deg=round(float(np.median(d_flat)), 1),
                flat_on_his_model_within_20=round(float((d_flat < 20).mean()), 2),
                standing_cells=int(good.sum()), elevation_deg_p25_50_75=_pct(el[good]),
                control_one_turned_90_p25_50_75=_pct(el90[s90 > COND_MIN]),
                lay_deg_p25_50_75=_pct(lay[good]))
            print(f"  {a} & {b}: {pairs[f'{a} & {b}']}", flush=True)

    fans = {}
    for k in KEYS:
        m, pl = photo[k]
        theta, coh = tm.grain_in_picture(m["rgb"])
        el = np.load(px.CACHE / f"l0_elements_{k}.npz")["el"]
        ok = m["seen"] & np.isin(el, (light.FUR,)) & (coh > COH_MIN)
        fx, fy, c0 = fan_centre(theta, ok, m["mask"])
        Xk = px.room(m, pl)
        Xp = np.nanmean(Xk[fy - 3:fy + 4, fx - 3:fx + 4].reshape(-1, 3), 0)
        fans[k] = dict(fan_centre_px=[int(fx), int(fy)], lines_mean_sin2=round(c0, 3),
                       on_him_up_round_deg=_up_round(Xp - centre), its_camera_up_round_deg=_up_round(cam[k] - centre))
        print(f"  {k} fans out from: {fans[k]}", flush=True)

    third = {}
    H = {}
    for a, b, c in zip(KEYS, KEYS[1:], KEYS[2:]):
        mm = np.isfinite(per[a]) & np.isfinite(per[c]) & np.isfinite(X[..., 0]) & np.isfinite(N[..., 0])
        ys, xs = np.nonzero(mm)
        Xc, Nc = X[ys, xs], N[ys, xs]
        h, s = strand_from_two(plane_normal(Xc, cam[a], t_of(a, ys, xs)), plane_normal(Xc, cam[c], t_of(c, ys, xs)))
        g = s > COND_MIN
        Hs = np.full(shape + (3,), np.nan)
        Hs[ys[g], xs[g]] = h[g]
        Ha = np.full(shape + (3,), np.nan)
        Ha[ys[g], xs[g]] = t_of(a, ys, xs)[g]
        H[f"{b}_from_{a}_{c}"] = Hs.astype(np.float32)
        m, pl = photo[b]
        Xb = px.room(m, pl)
        theta, coh = tm.grain_in_picture(m["rgb"])
        el = np.load(px.CACHE / f"l0_elements_{b}.npz")["el"]
        ok = m["seen"] & np.isin(el, (light.FUR,)) & (np.nan_to_num(m["cos"]) >= COS_MIN) & (coh > COH_MIN) \
            & np.isfinite(Xb[..., 0])
        py, pxx = np.nonzero(ok)
        _, rr, cc = px.to_cells(Xb[py, pxx], centre)
        ri = np.clip(rr.astype(int), 0, shape[0] - 1)
        ci = cc.astype(int) % shape[1]
        sel = np.isfinite(Hs[ri, ci, 0])
        py, pxx, ri, ci = py[sel], pxx[sel], ri[sel], ci[sel]
        proj = px.camera_of(m, pl)
        X0 = Xb[py, pxx]
        u0, v0, _ = proj(X0)
        errs = {}
        for name, V in (("standing strand from the two either side", Hs), (f"photo {a}'s direction carried over", Ha)):
            u1, v1, _ = proj(X0 + 0.05 * V[ri, ci])
            errs[name] = line_diff_deg(np.arctan2(v1 - v0, u1 - u0), theta[py, pxx])
        third[f"{b} from {a} & {c}"] = dict(
            pixels=int(len(py)), median_error_deg={k: round(float(np.nanmedian(v)), 1) for k, v in errs.items()},
            within_15_deg={k: round(float(np.nanmean(v < 15)), 2) for k, v in errs.items()})
        print(f"  {b} from {a} & {c}: {third[f'{b} from {a} & {c}']}", flush=True)

    np.savez_compressed(px.CACHE / "fur_stand.npz", **{f"per_{k}": per[k].astype(np.float32) for k in KEYS}, **H)
    rep = dict(
        about="Why photos disagree on his fur's direction, and what his strands do (measuring only; nothing in his "
              "model changed). Angles on his surface: 0 = round him, 90 = up/down; elevation: 0 = lying flat, "
              "90 = standing straight out.",
        status="first pass, not yet verified by the owner", photos=list(KEYS),
        settings=dict(cos_min=COS_MIN, coherence_min=COH_MIN, planes_cross_min=COND_MIN),
        flat_test_and_standing=pairs, fan_centres=fans, third_photo_check=third)
    OUT_JSON.write_text(json.dumps(rep, indent=1) + "\n")
    print(f"wrote {OUT_JSON.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
