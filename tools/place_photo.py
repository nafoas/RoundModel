"""Place a photo of Prince in the room, against a photo already placed (docs/MORE_PHOTOS.md §3 and §5; the chain:
owner, 2026-12-04, "Sounds good, chain it"). First link: the anchor -> 11_front_low/17_from_below_da_boss.

Nothing is invented and nothing is hand-placed; each step is a rule:
1. POINTS, found by the same rule on both photos: his nose (the pinkest spot: box-independent, on the anchor 0.5 px
   from its nose landmark), his left eye (the plain oval; his right eye is seen too edge-on in 17 to fit), and where
   his mouth splits (the darkest point straight down his philtrum; it moves with his mouth, so only a check).
2. SIZE from his biology (MORE_PHOTOS §3.4): his left eye to his nose, in 3D, in each photo.
3. PINNED at his nose, his left eye pointing the same way from it as on the anchor (weighted as much as all the
   surface together), and TURNED about that line until its surface around his face lies on the anchor's head
   surface (iterative closest points, the size fixed, the best 70% of pairs each round). The start: its eye and
   mouth split pointing the same way from the nose as on the anchor.
   (Surfaces alone were tried first, 2026-12-04: a rounded head lies on a rounded head in many ways; the fit slid
   74 deg, put 17's camera at his side and his eye 75 mm off. The eye check caught it.)
4. CHECKS that the fit did not use: his mouth split after placing; where its camera ends up (17 was taken from below,
   in front of him). The perspective rule (MORE_PHOTOS §7) gives each check's expected wobble.

Usage: python tools/place_photo.py -> data/scene/placed/<photo>.json, docs/images/space/placed_<photo>_*.png
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import his_variation as hv  # noqa: E402
import landmarks as lmk  # noqa: E402
import photo_measure as pm  # noqa: E402
import visible_depth as vd  # noqa: E402

OUT = ROOT / "data/scene/placed"
IMG = ROOT / "docs/images/space"
ANCHOR = "data/photos/anchor_front.webp"
P17 = "data/photos/by_angle/11_front_low/17_from_below_da_boss.webp"
# Rough boxes (x0, y0, x1, y1): only WHERE TO LOOK.
BOXES = {ANCHOR: dict(nose=hv.NOSE_BOXES[ANCHOR], eye_his_left=lmk.EYE_BOXES["eye_his_left"]),
         P17: dict(nose=(440, 230, 620, 360), eye_his_left=(700, 180, 800, 300))}
STATUS = ("FIRST PASS, NOT TRUSTWORTHY (2026-12-04): on 17 his left eye is seen from below as a narrow slit that runs "
          "into his dark marking and lashes; the plain oval fitted the marking, ~35 px from his eyeball (its catchlight), "
          "and that point was used to place it. Do not build on this placement until the eye point is fixed.")
KEEP = 0.70          # best fraction of pairs used each round
ROUNDS = 60
HIDDEN_CM = 0.2      # a point more than 2 mm behind the front-most point of his head on its line of sight is hidden
JUMP = 1.05         # a 5% jump in distance between neighbouring pixels: his silhouette
SPLIT_REACH = 2.0    # the mouth split is looked for within 2 nose-widths below the nose (found the same from 1.5 to 3)


def nose_width(rgb, nose, R=120):
    """Width (px) of his nose's pink Y at half its pinkness: only to say how far below to look for his mouth."""
    from skimage import color
    A = ndi.gaussian_filter(color.rgb2lab(rgb)[..., 1], 1.5); x, y = int(nose[0]), int(nose[1])
    win = A[y - R:y + R, x - R:x + R]; lev = np.median(win) + 0.5 * (A[y, x] - np.median(win))
    lab, _ = ndi.label(win > lev); xs = np.nonzero(lab == lab[R, R])[1]
    return float(xs.max() - xs.min())


def mouth_split(rgb, nose):
    """Where his mouth splits: the darkest point straight down his philtrum from his nose (the line followed row by
    row, moving at most 1 px sideways per row). A moving part: a check only."""
    from skimage import color
    L = ndi.gaussian_filter(color.rgb2lab(rgb)[..., 0], 1.5)
    x, y = int(nose[0]), int(nose[1]); path = []
    for yy in range(y + 1, y + int(SPLIT_REACH * nose_width(rgb, nose))):
        xs = np.arange(x - 1, x + 2); x = int(xs[np.argmin(L[yy, xs])]); path.append((x + 0.5, yy + 0.5, L[yy, x]))
    p = np.array(path)
    return p[int(np.argmin(p[:, 2])), :2]


def points(path, rgb):
    b = BOXES[path]
    nose, _ = hv.find_nose(rgb, b["nose"])
    eye = lmk.measure_eye(rgb.astype(float).mean(-1), b["eye_his_left"])
    return dict(nose=nose, eye_his_left=np.asarray(eye["centre"]), mouth_split=mouth_split(rgb, nose),
                eye_fit_rms_px=float(eye["rms_px"]))


def anchor_head():
    """The anchor's head surface in the room (cm): the approved head part, his outermost 4 px left out."""
    import body_parts as bp
    import face_whiskers as fw
    lines = json.loads((ROOT / "data/lines/body_parts_lines.json").read_text())
    reg = bp.regions(fw.Face(), np.array(lines["head_line"]["sampled_curve"]), np.array(lines["fold_line"]["sampled_curve"]))
    cam, P, _ = vd.room_points("moge2")
    H, W = P.shape[:2]
    head = (reg == 1) & vd.inside_band(vd.him_mask(H, W)) & np.isfinite(P[..., 0])
    return cam, P, head


def kabsch(A, B, w=None):
    """Rotation R minimising sum w |R a - b|^2 (both already centred on the pin)."""
    w = np.ones(len(A)) if w is None else w
    U, _, Vt = np.linalg.svd((A * w[:, None]).T @ B)
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    return Vt.T @ D @ U.T


def frame(v1, v2):
    e1 = v1 / np.linalg.norm(v1); e3 = np.cross(v1, v2); e3 /= np.linalg.norm(e3)
    return np.stack([e1, np.cross(e3, e1), e3], 1)


def place(src, tgt, pin_s, pin_t, scale, R0, eye_s, eye_t):
    """Turn src (pinned at pin_s, scaled) about the pin until it lies on tgt, its eye pulled onto the target's eye
    with as much weight as all the surface pairs together. Returns R and the last round's distances."""
    tree = cKDTree(tgt); R = R0
    A = (src - pin_s) * scale
    e = (eye_s - pin_s) * scale; et = eye_t - pin_t
    for _ in range(ROUNDS):
        Y = A @ R.T + pin_t
        d, j = tree.query(Y)
        keep = d <= np.quantile(d, KEEP)
        n = int(keep.sum())
        Rn = kabsch(np.vstack([A[keep], e]), np.vstack([tgt[j[keep]] - pin_t, et]), np.r_[np.ones(n), n])
        if np.degrees(np.arccos(np.clip((np.trace(Rn.T @ R) - 1) / 2, -1, 1))) < 1e-3:
            R = Rn; break
        R = Rn
    Y = A @ R.T + pin_t
    d, j = tree.query(Y)
    return R, d, d <= np.quantile(d, KEEP)


def normals(P):
    """Unit surface normals of a per-pixel point map (H, W, 3), pointing toward its own camera (at the origin of
    the frame the points are given in, or `toward`)."""
    gx = np.zeros_like(P); gy = np.zeros_like(P)
    gx[:, 1:-1] = P[:, 2:] - P[:, :-2]; gy[1:-1] = P[2:] - P[:-2]
    n = np.cross(gx, gy)
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


def both_see(cam_a, Pa, head, Pb, near_b, scale, R, nose_a, nose_b, f_b):
    """Where both photos see his head, compared along the PLACED photo's own lines of sight: each anchor head point
    that faces the placed photo's camera is taken into that photo; its own measured surface there minus the anchor's
    point (mm in the room; + = the placed photo's surface further from its camera). NaN where the placed photo does
    not see that point (turned away from it, outside its picture, or not him there)."""
    H, W = head.shape; Hb, Wb = Pb.shape[:2]
    X = Pa[head]
    n = normals(Pa)[head]
    n *= np.sign(((cam_a.C - X) * n).sum(1))[:, None]              # facing the anchor camera
    C = nose_a - scale * (nose_b @ R.T)                             # the placed camera, in the room
    facing = ((C - X) * n).sum(1) > 0
    Xb = ((X - nose_a) / scale) @ R + nose_b                        # into the placed photo's camera frame
    u = f_b * Xb[:, 0] / Xb[:, 2] + Wb / 2; v = f_b * Xb[:, 1] / Xb[:, 2] + Hb / 2
    ok = facing & (Xb[:, 2] > 0) & (u >= 0) & (u < Wb) & (v >= 0) & (v < Hb)
    ui, vi = np.clip(u.astype(int), 0, Wb - 1), np.clip(v.astype(int), 0, Hb - 1)
    ok &= near_b[vi, ui]
    mine = np.linalg.norm(Xb, axis=1)
    # hidden: something else of his head (the anchor's own surface) is in front of it from the placed camera
    # (from below, his muzzle hides his forehead). Each point covers its pixel and the 8 next to it.
    zb = np.full((Hb, Wb), np.inf)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            np.minimum.at(zb, (np.clip(vi[ok] + dy, 0, Hb - 1), np.clip(ui[ok] + dx, 0, Wb - 1)), mine[ok])
    ok &= mine <= zb[vi, ui] + HIDDEN_CM / scale
    meas = np.linalg.norm(Pb[vi, ui], axis=1)
    d = np.where(ok, (meas - mine) * scale * 10, np.nan)
    out = np.full((H, W), np.nan); out[head] = d
    return out


def silhouette_band(P, jump=JUMP, px=vd.EDGE_INSET_PX):
    """His silhouette in a photo with any background: where the measured distance jumps (him to what is behind him)
    by more than 5% between neighbouring pixels; the 4 px around it count as not seen, as on the anchor (there the
    depth blends into the background). Works on a light wall, where the brightness rule cannot."""
    D = np.linalg.norm(P, axis=-1)
    edge = ndi.maximum_filter(D, 3) / np.maximum(ndi.minimum_filter(D, 3), 1e-9) > jump
    return ndi.binary_dilation(edge, iterations=px)


def expected_disagreement_mm(A3):
    """The perspective rule (MORE_PHOTOS §7): each photo's depth wobbles toward its camera by the same-moment shots'
    measured wobble (data/scene/his_variation.json; 0.081 eye spacings on three shots, 0.113 since 2026-12-15 on the
    anchor and 18: 01_front is another moment); two photos compared: sqrt(2) times that; tolerance twice it."""
    per = json.loads((ROOT / "data/scene/his_variation.json").read_text())["perspective"]
    spacing = np.linalg.norm(A3["eye_his_left"] - A3["eye_his_right"]) * 10
    sd = np.sqrt(2) * per["depth_wobble_eye_spacings"] * spacing
    return float(sd), float(2 * sd)


def main() -> int:
    rgb_a = np.asarray(Image.open(ROOT / ANCHOR).convert("RGB")); rgb_b = np.asarray(Image.open(ROOT / P17).convert("RGB"))
    pa, pb = points(ANCHOR, rgb_a), points(P17, rgb_b)
    cam_a, Pa, head = anchor_head()
    mb = pm.run_moge2(P17); Pb = mb["P"]
    A3 = {k: vd.point_near(Pa, v) for k, v in pa.items() if k != "eye_fit_rms_px"}
    A3["eye_his_right"] = vd.point_near(Pa, lmk.measure_eye(rgb_a.astype(float).mean(-1), lmk.EYE_BOXES["eye_his_right"])["centre"])
    B3 = {k: vd.point_near(Pb, v) for k, v in pb.items() if k != "eye_fit_rms_px"}
    scale = np.linalg.norm(A3["eye_his_left"] - A3["nose"]) / np.linalg.norm(B3["eye_his_left"] - B3["nose"])
    # start: eye and mouth split pointing the same way from the nose
    R0 = frame(A3["eye_his_left"] - A3["nose"], A3["mouth_split"] - A3["nose"]) @ \
        frame(B3["eye_his_left"] - B3["nose"], B3["mouth_split"] - B3["nose"]).T
    tgt = Pa[head][::3]
    reach = np.linalg.norm(tgt - A3["nose"], axis=1).max() / scale        # as far from his nose as his head reaches
    Hb, Wb = Pb.shape[:2]
    near = np.isfinite(Pb[..., 0]) & (np.linalg.norm(Pb - B3["nose"], axis=-1) <= reach) & ~silhouette_band(Pb)
    src = Pb[near][::3]
    R, d, keep = place(src, tgt, B3["nose"], A3["nose"], scale, R0, B3["eye_his_left"], A3["eye_his_left"])
    to_room = lambda X: (X - B3["nose"]) * scale @ R.T + A3["nose"]          # noqa: E731
    checks = {k: dict(off_mm=round(float(np.linalg.norm(to_room(B3[k]) - A3[k]) * 10), 1),
                      as_fraction_of_eye_to_nose=round(float(np.linalg.norm(to_room(B3[k]) - A3[k])
                                                             / np.linalg.norm(A3["eye_his_left"] - A3["nose"])), 3))
              for k in ("eye_his_left", "mouth_split")}
    checks["eye_his_left"]["note"] = "used in the fit (direction from the nose); its distance is set by the size"
    C = to_room(np.zeros(3)); look = R @ np.array([0, 0, 1.0])
    diff = both_see(cam_a, Pa, head, Pb, near, scale, R, A3["nose"], B3["nose"], mb["focal_px"])
    sd_mm, tol_mm = expected_disagreement_mm(A3)
    dv = diff[np.isfinite(diff)]
    rot_from_start = float(np.degrees(np.arccos(np.clip((np.trace(R.T @ R0) - 1) / 2, -1, 1))))
    doc = dict(
        about=__doc__.split("\n\n")[0], photo=P17, placed_against=ANCHOR, status=STATUS,
        points_px={"anchor": {k: np.round(v, 2).tolist() if not isinstance(v, float) else round(v, 2) for k, v in pa.items()},
                   "17": {k: np.round(v, 2).tolist() if not isinstance(v, float) else round(v, 2) for k, v in pb.items()}},
        size=dict(rule="his left eye to his nose, 3D, in each photo (biology)", scale_room_cm_per_model_cm=round(float(scale), 5),
                  eye_to_nose_cm=round(float(np.linalg.norm(A3["eye_his_left"] - A3["nose"])), 3)),
        pose=dict(rotation=np.round(R, 6).tolist(), pin="his nose", turned_from_start_deg=round(rot_from_start, 1),
                  camera_in_room_cm=np.round(C, 2).tolist(), camera_looks=np.round(look, 3).tolist(),
                  note="room: cm, floor y=0, +x his left, +y up, +z his forward"),
        agreement=dict(what="distance from each of its face points to the anchor's head surface (the best 70% were "
                            "fitted; all are reported)",
                       fitted_mm=dict(median=round(float(np.median(d[keep]) * 10), 2), p90=round(float(np.quantile(d[keep], .9) * 10), 2)),
                       all_mm=dict(median=round(float(np.median(d) * 10), 2), p90=round(float(np.quantile(d, .9) * 10), 2)),
                       points=int(len(d))),
        where_both_see=dict(
            what="each anchor head point that faces the placed photo's camera, along that camera's line of sight: "
                 "the placed photo's measured surface minus the anchor's point (mm; + = further from its camera)",
            head_seen_by_both_fraction=round(float(len(dv) / head.sum()), 3),
            median_mm=round(float(np.median(dv)), 2), median_abs_mm=round(float(np.median(np.abs(dv))), 2),
            p90_abs_mm=round(float(np.quantile(np.abs(dv), .9)), 2),
            expected_wobble_mm=round(sd_mm, 2), tolerance_mm=round(tol_mm, 2),
            within_tolerance_fraction=round(float(np.mean(np.abs(dv) <= tol_mm)), 3),
            tolerance_rule="MORE_PHOTOS §7: 2x the expected wobble; the depth model's wobble toward each camera, "
                           "in eye spacings (data/scene/his_variation.json), two photos: sqrt(2) x that"),
        checks=checks)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{Path(P17).stem}.json").write_text(json.dumps(doc, indent=1))
    pictures(Path(P17).stem, rgb_a, Pa, head, to_room(Pb[near]), diff, tol_mm, cam_a, C, look, A3)
    points_picture(Path(P17).stem, rgb_a, pa, rgb_b, pb)
    print(json.dumps({k: doc[k] for k in ("size", "pose", "agreement", "where_both_see", "checks")}, indent=1))
    return 0


def pictures(stem, rgb_a, Pa, head, Yb, diff, tol_mm, cam_a, C, look, A3):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    # (1) on the anchor photo, where both photos see his head: the placed photo's surface minus the anchor's (mm)
    idx = np.argwhere(head)
    y0, y1 = idx[:, 0].min() - 20, idx[:, 0].max() + 20; x0, x1 = idx[:, 1].min() - 20, idx[:, 1].max() + 20
    fig, ax = plt.subplots(1, 2, figsize=(15, 7.5))
    ax[0].imshow(rgb_a[y0:y1, x0:x1]); ax[0].set_title("anchor photo (his head)"); ax[0].axis("off")
    ax[1].imshow(rgb_a[y0:y1, x0:x1].mean(-1), cmap="gray", alpha=0.45)
    q = ax[1].imshow(diff[y0:y1, x0:x1], cmap="RdBu_r", vmin=-2 * tol_mm, vmax=2 * tol_mm)
    beyond = ndi.binary_opening(np.abs(np.nan_to_num(diff[y0:y1, x0:x1])) > tol_mm, iterations=2)
    ax[1].contour(beyond, levels=[0.5], colors="k", linewidths=1.0)
    ax[1].set_title(f"where both photos see his head: 17's surface minus the anchor's (mm), along 17's line of sight\n"
                    f"red = 17's further from its camera, blue = nearer; black line: beyond the tolerance "
                    f"(+-{tol_mm:.0f} mm). Blank: 17 does not see it", fontsize=9)
    ax[1].axis("off"); fig.colorbar(q, ax=ax[1], fraction=0.035)
    fig.tight_layout(); fig.savefig(IMG / f"placed_{stem}_agreement.png", dpi=90); plt.close(fig)
    # (2) the room from his right side: the anchor's surface, 17's placed face, both cameras
    fig, ax = plt.subplots(1, 2, figsize=(16, 7))
    allA = Pa[np.isfinite(Pa[..., 0])][::25]; hA = Pa[head][::9]; Y = Yb[::9]
    for a, (i, j, xl, yl, ttl) in zip(ax, [(2, 1, "his forward (cm)", "up (cm)", "from his right side"),
                                         (0, 2, "his left (cm)", "his forward (cm)", "from above")]):
        a.scatter(allA[:, i], allA[:, j], s=0.2, c="0.8", label="anchor: all of him it sees")
        a.scatter(hA[:, i], hA[:, j], s=0.3, c="tab:blue", label="anchor: his head")
        a.scatter(Y[:, i], Y[:, j], s=0.3, c="tab:orange", alpha=0.5, label="17: around his face, placed")
        for cc, lk, name, col in ((cam_a.C, cam_a.R.T @ np.array([0, 0, 1.0]), "anchor camera", "tab:blue"),
                                  (C, look, "17's camera", "tab:orange")):
            a.plot(cc[i], cc[j], "o", c=col); a.annotate(name, (cc[i], cc[j]), color=col)
            a.plot([cc[i], cc[i] + 6 * lk[i]], [cc[j], cc[j] + 6 * lk[j]], c=col)
        a.plot(A3["nose"][i], A3["nose"][j], "k+", ms=12)
        a.set_aspect("equal"); a.grid(alpha=0.3); a.set_xlabel(xl); a.set_ylabel(yl); a.set_title(ttl)
    ax[0].legend(loc="lower left", markerscale=20, fontsize=8)
    fig.suptitle("17_from_below_da_boss placed in the room (pinned at his nose, sized by his eye-to-nose, turned to "
                 "lie on the anchor's head)")
    fig.tight_layout(); fig.savefig(IMG / f"placed_{stem}_room.png", dpi=90); plt.close(fig)


def points_picture(stem, rgb_a, pa, rgb_b, pb):
    """The points on both photos, zoomed 3x: nose (cyan), his left eye (yellow), mouth split (red)."""
    from PIL import ImageDraw
    tiles = []
    for rgb, p in ((rgb_a, pa), (rgb_b, pb)):
        xs = [p[k][0] for k in ("nose", "eye_his_left", "mouth_split")]; ys = [p[k][1] for k in ("nose", "eye_his_left", "mouth_split")]
        x0, x1, y0, y1 = int(min(xs)) - 60, int(max(xs)) + 60, int(min(ys)) - 50, int(max(ys)) + 50
        s = 3; im = Image.fromarray(rgb[y0:y1, x0:x1]).resize(((x1 - x0) * s, (y1 - y0) * s), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        for k, col in (("nose", (0, 220, 255)), ("eye_his_left", (255, 220, 0)), ("mouth_split", (255, 40, 40))):
            X, Y = (p[k][0] - x0) * s, (p[k][1] - y0) * s
            d.line([X - 18, Y, X + 18, Y], fill=col, width=3); d.line([X, Y - 18, X, Y + 18], fill=col, width=3)
        tiles.append(im)
    H = max(t.height for t in tiles); sheet = Image.new("RGB", (sum(t.width for t in tiles) + 20, H), (255, 255, 255))
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0)); x += t.width + 20
    sheet.save(IMG / f"placed_{stem}_points.png")


if __name__ == "__main__":
    sys.exit(main())
