"""His little world: the cozy little navy blanket he stands on, its surface measured like his own.

Owner, 2026-12-15: "Do the navy blanket step. Make it so the little Bnuy exists on a cozy little navy blanket in his
little world", then: "What if instead of doing this, you used the same depth technique you did for the Bnuy himself?
You send out rays to the blanket, and you meticulously recreate the surface the little bun is standing on".

The blanket is a real surface in his room (docs/SPACE.md). It is NOT part of him and never baked into him.

- **Its surface is measured, the way his was** (tools/visible_depth.py). MoGe-2 runs on the photo the anchor was cut
  from. That photo is the owner's (2026-12-15, in the session); it is NOT in the repo, as it shows the owner's home.
  The run is placed in his room by exactly the rules that placed his surface, using only the pixels of him: his
  approved width, his eyes 0.5 cm above the camera, the floor through his peet bottoms, the origin under their
  middle. Then every blanket pixel's ray, cut at its measured distance, is a point of the blanket.
- **Its height on a 0.5 cm floor grid** is the median of the points in each cell (`heightfield`). It is stored in
  data/scene/blanket_surface.json: the shape only, no colours.
- **What the photo cannot see is INFERRED,** and every cell says so:
  - under him (FOOTPRINT, a rough ellipse) it is flat at his peet bottoms: he presses it flat where he sits;
  - behind him and beyond the picture it is filled smoothly from the measured cells, and it settles to the measured
    blanket's median height within a few cm (FAR_CM).
- **Its colour is measured** (numbers only, data/scene/blanket.json), under the anchor's own fitted light.
- **Its glow on him** (`glow_on_him`). From each spot of his surface, rays go out, cosine-weighted over what the spot
  faces, until they meet the measured surface. Each hit glows by the blanket's brightness there in the photo (a
  0.5 cm map, kept in .cache only: it is a picture of the owner's blanket). His own body is never in the way of a
  ray. Owner, 12-08: the shade his own parts cast on him is his, and stays in him.
- **His shadow on it in the pictures** comes from a rough round body of his measured size (an ellipsoid; inferred,
  pictures only). The blanket's own folds shade it too, from the measured shape.

Usage:
  python tools/blanket.py measure <the photo the anchor was cut from>
      -> data/scene/blanket_surface.json, data/scene/blanket.json, .cache/blanket_glow.npz
  python tools/blanket.py light      -> its glow on him against the photo (needs the .cache from `measure`)
  python tools/blanket.py pictures   -> docs/images/world/blanket_surface.png (its shape, by height)
  python tools/blanket.py world      -> those, and him in his world: docs/images/world/world_*.png
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import light                                                          # noqa: E402
import light_fit as F                                                 # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/scene/blanket.json"
SURFACE = ROOT / "data/scene/blanket_surface.json"
GLOW = ROOT / ".cache/blanket_glow.npz"                               # its brightness per cell: never committed
DEPTH = ROOT / ".cache/moge2_anchor_original.npz"                     # the depth run on the owner's photo
IMG = ROOT / "docs/images/world"
CELL_CM = 0.5                       # the floor grid
GRID = dict(x_cm=(-30.0, 30.0), z_cm=(-40.0, 22.0))  # the blanket in his world: 60 x 62 cm around him (a choice)
NEAR_HIM_PX = 6                     # blanket pixels at least this far from his outline (his edge blends into it)
MIN_POINTS = 3                      # a cell is measured when at least this many rays land in it
SMOOTH_CM = 0.5                     # measured heights smoothed over this (sigma): the depth model's noise
FOOTPRINT = dict(centre=(0.0, -4.5), half=(6.5, 5.5))  # under him (inferred): his lowest fur spans x -6.8..6.7 cm
#                                     and reaches z +1 cm in front; his back is not seen (a round bunny: about as
#                                     deep as he is wide)
FAR_CM = 4.0                        # beyond what the photo sees, the inferred blanket settles to the measured median
FUR_REFLECTANCE = 0.8               # his white fur's own reflectance (assumed): sets how bright the blanket glows
FAR_WALL_Z = -40.0                  # his world behind the blanket: a plain soft wall at its back edge (a placeholder)
WALL_COLOUR = (0.45, 0.42, 0.40)    # its colour, in his true colour's units (a soft warm grey; placeholder)
BODY = dict(centre=(0.3, 8.3, -4.0), axes=(7.75, 8.3, 7.75))   # his rough round body (inferred): his shadow only.
#                                     His measured front is at z 3.6-4.1 cm, his width 15.5 cm, his height 16.6 cm
#                                     without his ears
RAYS = 64                           # rays per spot of him for the blanket's glow
EDGE_FROM, EDGE_OVER = 3.0, 3.0     # pictures only: his edge fades in from 3 to 6 px inside
EDGE_WHITE_PX = 10                  # pictures only: his outer pixels carry the cut-out's removed white background, up
                                    # to 9 px in on his sides (brightness 0.56 at the edge, 0.31 from 9 px in; 1-3 px
                                    # at his peets): un-mixed from the white (edge_matte).
EDGE_WHITE_KEEP = (5, 6, 7, 8)      # ...but never on his ears or peets (Sensitive Bnuy Areas; their white reaches only
                                    # 1-3 px, which the fade covers; a first band-by-band read darkened his peets'
                                    # edge by up to 20%, so they are not touched), nor his underfluff tuft (his stance;
                                    # 2026-12-15: its white reaches 1-4 px, and the cut-out's colour of its edge carries
                                    # the near-black shadow beside it in the owner's photo, so un-mixed it came out
                                    # 14 L* darker and bluer: the same cause as in pixel_models.edge_cover)


# ---------------------------------------------------------------------------------------------- the light on a floor
def floor_light(params, n=(0.0, 1.0, 0.0)):
    """The light (12 numbers, light_fit.NAMES; shading units) on a floor facing n, nothing in the way."""
    return F.shading(np.asarray(params, float), np.atleast_2d(np.asarray(n, float)))[0]


def in_his_world(params, blanket=None):
    """A light as it is in his world: its lamp and its fill from above as given, its fill from below the blanket's
    glow under that same light (the blanket's reflectance x the light on the open blanket)."""
    b = load() if blanket is None else blanket
    p = np.asarray(params, float).copy()
    p[9:12] = 0.0
    p[9:12] = np.asarray(b["reflectance"], float) * floor_light(p)
    return p


def load():
    return json.loads(OUT.read_text())


# ---------------------------------------------------------------------------------------------- its surface
def grid():
    xs = np.arange(GRID["x_cm"][0], GRID["x_cm"][1] + 1e-9, CELL_CM)
    zs = np.arange(GRID["z_cm"][0], GRID["z_cm"][1] + 1e-9, CELL_CM)
    return xs, zs


def footprint(X, Z):
    c, h = FOOTPRINT["centre"], FOOTPRINT["half"]
    return ((X - c[0]) / h[0]) ** 2 + ((Z - c[1]) / h[1]) ** 2 <= 1.0


def cell_medians(points, values, xs, zs):
    """Per floor cell: the median of `values` (n, c) of the points (n, 3) landing in it, and how many landed."""
    j = np.floor((points[:, 0] - xs[0]) / CELL_CM + 0.5).astype(int)
    i = np.floor((points[:, 2] - zs[0]) / CELL_CM + 0.5).astype(int)
    ok = (i >= 0) & (i < len(zs)) & (j >= 0) & (j < len(xs)) & np.isfinite(values).all(-1)
    flat = (i * len(xs) + j)[ok]
    v = values[ok]
    order = np.argsort(flat, kind="stable")
    flat, v = flat[order], v[order]
    cells, start, count = np.unique(flat, return_index=True, return_counts=True)
    med = np.full((len(zs) * len(xs), v.shape[1]), np.nan)
    n = np.zeros(len(zs) * len(xs), int)
    for c, s, k in zip(cells, start, count):
        med[c] = np.median(v[s:s + k], 0)
    n[cells] = count
    return med.reshape(len(zs), len(xs), -1), n.reshape(len(zs), len(xs))


def fill(values, known, settle_to, settle_cm=FAR_CM, rounds=3000):
    """Cells not known, filled smoothly from the known ones (each the average of its neighbours, the known held),
    then settling to `settle_to` with distance from the known cells (over settle_cm)."""
    idx = ndi.distance_transform_edt(~known, return_distances=False, return_indices=True)
    v = values[idx[0], idx[1]].copy()
    for _ in range(rounds):
        p = np.pad(v, ((1, 1), (1, 1), (0, 0)), mode="edge")
        nb = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4
        v = np.where(known[..., None], values, nb)
    d = ndi.distance_transform_edt(~known) * CELL_CM
    a = np.exp(-d / settle_cm)[..., None]
    return np.where(known[..., None], values, settle_to + (v - settle_to) * a)


def heightfield(points):
    """The blanket's height on the floor grid from its measured points (n, 3): (xs, zs, height, kind, count).
    kind: 'm' measured, 'u' under him (inferred: flat at his peet bottoms), 'f' filled (inferred)."""
    xs, zs = grid()
    med, n = cell_medians(points, points[:, 1:2], xs, zs)
    X, Z = np.meshgrid(xs, zs)
    meas = n >= MIN_POINTS
    under = footprint(X, Z) & ~meas
    known = meas | under
    h0 = np.where(meas, med[..., 0], 0.0)[..., None]
    h = fill(h0, known, float(np.median(med[meas, 0])))[..., 0]
    h = ndi.gaussian_filter(h, SMOOTH_CM / CELL_CM)
    h[under] = 0.0
    kind = np.where(meas, "m", np.where(under, "u", "f"))
    return xs, zs, h, kind, n


def surface():
    """The stored surface: xs, zs, h (nz, nx), kind (nz, nx), camera (the measured run's, in the room)."""
    from prince.space import Camera
    d = json.loads(SURFACE.read_text())
    g = d["grid"]
    xs = g["x0_cm"] + CELL_CM * np.arange(g["nx"])
    zs = g["z0_cm"] + CELL_CM * np.arange(g["nz"])
    h = np.asarray(d["height_mm"], float) / 10.0
    kind = np.array([list(r) for r in d["kind"]])
    return dict(xs=xs, zs=zs, h=h, kind=kind, camera=Camera.from_dict(d["camera"]), doc=d)


def height_at(surf, x, z):
    """Bilinear height at room points (x, z); beyond the grid its edge carries on."""
    xs, zs = surf["xs"], surf["zs"]
    gi = np.clip((np.asarray(z) - zs[0]) / CELL_CM, 0, len(zs) - 1)
    gj = np.clip((np.asarray(x) - xs[0]) / CELL_CM, 0, len(xs) - 1)
    return ndi.map_coordinates(surf["h"], [np.ravel(gi), np.ravel(gj)], order=1, mode="nearest").reshape(np.shape(gi))


def normals(surf):
    gz, gx = np.gradient(surf["h"], CELL_CM)
    n = np.stack([-gx, np.ones_like(gx), -gz], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def march(surf, P0, D, t_max=100.0, step=0.25, grow=1.025, refine=6):
    """Where rays from P0 (n, 3) along D (n, 3) first meet the blanket: t (n,), inf where never (within t_max).
    Steps start at `step` cm and grow (fine near, coarser far), then the crossing is refined by halving."""
    P0, D = np.asarray(P0, float), np.asarray(D, float)
    n = len(P0)
    t_hit = np.full(n, np.inf)
    top, bottom = float(surf["h"].max()) + 0.01, float(surf["h"].min()) - 0.01
    up = D[:, 1] > 1e-9
    down = D[:, 1] < -1e-9
    t_end = np.broadcast_to(np.asarray(t_max, float), (n,)).copy()   # t_max: one number or one per ray
    t_end[up] = np.minimum(t_end[up], np.maximum((top - P0[up, 1]) / D[up, 1], 0))   # past the highest/lowest
    t_end[down] = np.minimum(t_end[down], np.maximum((bottom - P0[down, 1]) / D[down, 1], 0))   # blanket: never
    active = np.flatnonzero(t_end > 0)
    t_prev = np.zeros(len(active))
    t = np.full(len(active), step)
    s = step
    while len(active):
        P = P0[active] + D[active] * t[:, None]
        below = P[:, 1] <= height_at(surf, P[:, 0], P[:, 2])
        if below.any():                                               # crossed: refine between t_prev and t
            a, b = t_prev[below], t[below]
            idx = active[below]
            for _ in range(refine):
                mid = (a + b) / 2
                Q = P0[idx] + D[idx] * mid[:, None]
                under = Q[:, 1] <= height_at(surf, Q[:, 0], Q[:, 2])
                b = np.where(under, mid, b)
                a = np.where(under, a, mid)
            t_hit[idx] = b
        keep = ~below & (t < t_end[active])
        active, t_prev = active[keep], t[keep]
        s *= grow
        t = np.minimum(t_prev + s, t_end[active])
        t = np.where(t <= t_prev, t_prev + s, t)
    return t_hit


def cosine_rays(N, k=RAYS, seed=0):
    """k directions per normal (n, 3), cosine-weighted about it (each carries 1/k of what the spot faces); a fixed
    pattern turned randomly per spot."""
    rng = np.random.default_rng(seed)
    i = np.arange(k) + 0.5
    c = np.sqrt(1 - i / k)                                            # cos to the normal, cosine-weighted
    r = np.sqrt(1 - c * c)
    ph = np.pi * (1 + 5 ** 0.5) * i
    out = np.empty((len(N), k, 3))
    for s in range(0, len(N), 50000):
        n = N[s:s + 50000]
        a = np.where(np.abs(n[:, 1:2]) < 0.9, [[0.0, 1.0, 0.0]], [[1.0, 0.0, 0.0]])
        u = np.cross(n, a)
        u /= np.linalg.norm(u, axis=-1, keepdims=True)
        v = np.cross(n, u)
        spin = rng.uniform(0, 2 * np.pi, len(n))[:, None]
        cp, sp = np.cos(ph[None] + spin), np.sin(ph[None] + spin)
        out[s:s + 50000] = (r * cp)[..., None] * u[:, None] + (r * sp)[..., None] * v[:, None] + c[None, :, None] * \
            n[:, None]
    return out


def glow_on_him(surf, glow, X, N, k=RAYS):
    """What each spot of him (points X, normals N: (n, 3)) sees of the blanket: the blanket's light reaching it
    (n, 3: the mean over its cosine-weighted rays of the blanket's brightness where each ray lands, 0 for rays that
    miss it) and the share of its view the blanket fills (n,). His own body is never in the way."""
    E = np.zeros((len(X), 3))
    share = np.zeros(len(X))
    xs, zs = surf["xs"], surf["zs"]
    for s in range(0, len(X), 4000):
        x, n = X[s:s + 4000], N[s:s + 4000]
        D = cosine_rays(n, k, seed=s).reshape(-1, 3)
        P0 = np.repeat(x, k, axis=0)
        t = march(surf, P0, D)
        hit = np.isfinite(t)
        Q = P0[hit] + D[hit] * t[hit, None]
        gi = np.clip((Q[:, 2] - zs[0]) / CELL_CM, 0, len(zs) - 1)
        gj = np.clip((Q[:, 0] - xs[0]) / CELL_CM, 0, len(xs) - 1)
        L = np.zeros((len(D), 3))
        L[hit] = np.stack([ndi.map_coordinates(glow[..., c], [gi, gj], order=1, mode="nearest")
                           for c in range(3)], -1)
        E[s:s + 4000] = L.reshape(-1, k, 3).mean(1)
        share[s:s + 4000] = hit.reshape(-1, k).mean(1)
    return E, share


# ---------------------------------------------------------------------------------------------- measuring it
def depth_run(original_path):
    """MoGe-2 on the photo the anchor was cut from: points (H, W, 3) in its own camera frame (cm, its own units),
    valid, its lens (px). Cached in .cache (git-ignored), keyed by the photo's bytes."""
    from PIL import Image
    key = hashlib.sha256(Path(original_path).read_bytes()).hexdigest()
    if DEPTH.exists():
        z = np.load(DEPTH)
        if "photo_sha256" not in z or str(z["photo_sha256"]) == key:
            W = z["points"].shape[1]
            return z["points"].astype(float) * 100.0, z["valid"], float(z["K"][0, 0] * W)
    import torch
    from moge.model.v2 import MoGeModel
    import visible_depth as vd
    img = Image.open(original_path).convert("RGB")
    model = MoGeModel.from_pretrained(vd.MODELS["moge2"]).eval()
    t = torch.tensor(np.asarray(img, dtype=np.float32) / 255.0).permute(2, 0, 1)
    with torch.no_grad():
        out = model.infer(t, use_fp16=False)
    P, K, valid = out["points"].numpy(), out["intrinsics"].numpy(), out["mask"].numpy().astype(bool)
    np.savez_compressed(DEPTH, points=P.astype(np.float32), valid=valid, K=K, photo_sha256=key)
    return P.astype(float) * 100.0, valid, float(K[0, 0] * img.width)


def placed(original_path):
    """The depth run placed in his room by visible_depth's rules, from the pixels of him only: (camera, every
    pixel's point in the room (H, W, 3), scale, the placement's report, his mask)."""
    import visible_depth as vd
    from scene import widest_outline
    Pm, valid, f = depth_run(original_path)
    Pm[~valid] = np.nan
    H, W = Pm.shape[:2]
    lm = vd.load("data/strands/landmarks.json")["landmarks"]
    him = vd.him_mask(H, W)
    widest_y = int(widest_outline(np.array(vd.load("data/strands/body_outline.json")["sampled_curve"]))[1][2])
    frame = (np.where(him[..., None], Pm, np.nan), vd.model_camera(f, W, H))
    cam, _, s, rep = vd.place("moge2", him, lm, widest_y, frame=frame)
    return cam, (s * Pm) @ cam.R + cam.C, s, rep, him


def blanket_pixels(o, him):
    """The blanket in the photo: dark and blue (not the couch, not skin), and not his edge."""
    of = o.astype(float)
    far = ~ndi.binary_dilation(him, iterations=NEAR_HIM_PX)
    return far & (of[..., 2] > of[..., 0] + 3) & (of.sum(-1) < 200)


def measure(original_path):
    """Its surface and colour from the photo the anchor was cut from; writes SURFACE, OUT and GLOW."""
    from PIL import Image
    o = np.asarray(Image.open(original_path).convert("RGB"))
    T = F.true_colour("anchor")
    m = T["S"]["m"]
    if o.shape != m["rgb"].shape:
        raise ValueError("not the photo the anchor was cut from: its size differs")
    inner = m["mask"] & (m["inner"] > 6)
    same = float(np.median(np.abs(o.astype(int) - m["rgb"].astype(int)).max(-1)[inner]))
    if same > 3:
        raise ValueError(f"not the photo the anchor was cut from: inside him it differs by {same}")
    cam, P, s, rep, him = placed(original_path)
    navy = blanket_pixels(o, him) & np.isfinite(P).all(-1)
    pts = P[navy]
    xs, zs, h, kind, count = heightfield(pts)
    meas = kind == "m"
    med, _ = cell_medians(pts, pts[:, 1:2], xs, zs)
    spread = [np.subtract(*np.percentile(pts[:, 1][(np.abs(pts[:, 0] - x) < CELL_CM / 2) &
                                                     (np.abs(pts[:, 2] - z) < CELL_CM / 2)], [75, 25]))
              for z, x in zip(*[a[meas][::7] for a in np.meshgrid(zs, xs, indexing="ij")])]
    X, Z = np.meshgrid(xs, zs)
    areas = {"in front of him (z > 0)": meas & (Z > 0),
             "beside him on his right (-9 < x < -5, z < -2)": meas & (X > -9) & (X < -5) & (Z < -2),
             "beside him on his left (5 < x < 9, z < -2)": meas & (X > 5) & (X < 9) & (Z < -2),
             "out on his right (x < -10)": meas & (X < -10), "out on his left (x > 9)": meas & (X > 9)}
    r2 = lambda v: round(float(v), 2)
    sd = dict(
        about="The navy blanket's surface under him, measured like his own (tools/blanket.py): MoGe-2 on the photo "
              "the anchor was cut from (the owner's; not in the repo), placed in his room by the rules that placed "
              "his surface (tools/visible_depth.py), every blanket pixel's ray cut at its measured distance; the "
              "median height per 0.5 cm of floor. The shape only: no colours, no picture.",
        status="first pass, not yet verified by the owner",
        units="height_mm: the blanket's top above the floor through his peet bottoms, in mm (to 0.1 mm); rows go "
              "along z (his forward +), columns along x (his left +), from x0_cm, z0_cm",
        grid=dict(x0_cm=float(xs[0]), z0_cm=float(zs[0]), cell_cm=CELL_CM, nx=len(xs), nz=len(zs)),
        kind_means=dict(m="measured: at least 3 of the blanket's rays land in the cell (the median of their heights)",
                        u="inferred: under him (FOOTPRINT), flat at his peet bottoms, where he presses it flat",
                        f=f"inferred: not seen (behind him, beyond the picture): filled smoothly from the measured "
                          f"cells, settling to their median height over {FAR_CM} cm"),
        camera=cam.to_dict(),
        camera_note="the depth run's own camera, placed: the photo the anchor was cut from has the anchor's exact "
                    "pixels, so this camera sees the blanket where the photo shows it",
        placement=dict(lens_px=r2(cam.f), scale=round(s, 6), camera_to_nose_cm=rep["camera_to_nose_cm"],
                       camera_height_cm=rep["camera_height_cm"], top_of_head_cm=rep["top_of_head_cm"],
                       peet_bottoms_cm=rep["peet_bottoms_cm"], owner_remembered=rep["owner_remembered"]),
        measured=dict(blanket_pixels=int(navy.sum()), cells=int(meas.sum()),
                      rays_per_cell_p10_p50_p90=[int(v) for v in np.percentile(count[meas], [10, 50, 90])],
                      height_spread_within_a_cell_cm_p50_p90=[r2(v) for v in np.percentile(spread, [50, 90])],
                      heights_cm_p5_p50_p95=[r2(v) for v in np.percentile(med[meas, 0], [5, 50, 95])],
                      by_area_cm_p10_p50_p90={k: [r2(v) for v in np.percentile(med[a, 0], [10, 50, 90])]
                                              for k, a in areas.items() if a.any()}),
        height_mm=np.round(h * 10, 1).tolist(),
        kind=["".join(r) for r in kind])
    SURFACE.write_text(json.dumps(sd, separators=(",", ":")).replace('],[', '],\n['))
    # its brightness in the photo per cell (linear, the photo's own units): .cache only
    lin = light.to_linear(o.astype(float))[navy]
    g, gn = cell_medians(pts, lin, xs, zs)
    gm = gn >= MIN_POINTS
    lit_side = np.median(g[gm], 0)
    glow = fill(np.where(gm[..., None], g, 0.0), gm, lit_side)
    np.savez_compressed(GLOW, glow=glow, measured=gm)
    doc = colour(o, T, him, navy)
    doc["surface"] = "data/scene/blanket_surface.json"
    OUT.write_text(json.dumps(doc, indent=1))
    return sd, doc


def colour(o, T, him, navy):
    """The blanket's colour around him in the photo, under the anchor's own fitted light (numbers only)."""
    of = o.astype(float)
    H, W = him.shape
    ys, xs = np.nonzero(him)
    mid = int(np.median(xs))
    regions = {"on his right, beside him (lit by the lamp)": (int(0.57 * H), int(ys.max()), 0, mid),
               "in front of his peets (his shadow falls there)": (int(ys.max()) + 20, H, 0, W),
               "on his left, beside him (away from the lamp)": (int(0.57 * H), int(ys.max()), mid, W)}
    found = {}
    for name, (y0, y1, x0, x1) in regions.items():
        r = np.zeros_like(navy)
        r[y0:y1, x0:x1] = True
        r &= navy
        v = of[r]
        found[name] = dict(pixels=int(r.sum()), median_srgb=[int(x) for x in np.median(v, 0)],
                           p10_srgb=[int(x) for x in np.percentile(v, 10, 0)],
                           p90_srgb=[int(x) for x in np.percentile(v, 90, 0)],
                           mean_linear=[round(float(x), 5) for x in light.to_linear(v).mean(0)])
    lit = "on his right, beside him (lit by the lamp)"
    P = np.asarray(found[lit]["mean_linear"])                       # the open, lit blanket
    p = T["params"]
    open_floor = floor_light(p) * T["to_light"]                      # the light on an open floor, his true colour's units
    col = P / open_floor                                             # the blanket in his true colour's units
    fh = F.forehead(T["el"], T["out"] & (T["el"] == light.FUR))
    fur_white = np.exp(np.log(np.maximum(T["true"][fh], 1e-6)).mean(0))   # his forehead's true colour
    reflectance = col / fur_white * FUR_REFLECTANCE
    return dict(
        about="His little world's navy blanket (tools/blanket.py): a real surface in his room under him, never part "
              "of him. Its surface measured by depth rays (blanket_surface.json); its colour measured around him in "
              "the photo the anchor was cut from (owner, 2026-12-15; that photo is not in the repo), under the "
              "anchor's own fitted light.",
        status="first pass, not yet verified by the owner",
        size_cm=dict(x=list(GRID["x_cm"]), z=list(GRID["z_cm"]), note="a choice (cozy, little), the owner's to set"),
        measured_around_him=found, used=lit,
        colour_linear=[round(float(x), 5) for x in col],
        colour_srgb_lit_like_his_forehead=[int(round(x)) for x in light.to_srgb(np.clip(col, 0, 1))],
        fur_reflectance_assumed=FUR_REFLECTANCE,
        reflectance=[round(float(x), 5) for x in reflectance])


# ---------------------------------------------------------------------------------------------- its light on him
def light_check(sample=40000):
    """Does the measured blanket explain the light from below on his fur in the anchor? Three fits on the same fur
    as L2 (light_fit.fur_for_light), each robust like L2's:
      the photo's 12 numbers (L2: lamp, fill from above, fill from below);
      the measured blanket: lamp, the room's light from every way the blanket leaves open (one colour), and the
        blanket's measured glow where it is (its strength one number: his fur's reflectance);
      the measured blanket plus a free fill from below (what the blanket leaves unexplained).
    Reported: the median error, the overfitting test, and the broad leftover in each blanket zone."""
    from scipy.optimize import least_squares
    surf = surface()
    glow = np.load(GLOW)["glow"]
    white = np.asarray(json.loads((F.OUT / "l0.json").read_text())["his_white"]["his_white"]["linear"], float)
    p12 = np.asarray(list(json.loads((F.OUT / "l2.json").read_text())["photos"]["anchor"]["light"].values()), float)
    S = F.surface("anchor")
    m = S["m"]
    use, el = F.fur_for_light("anchor", S)
    fur = m["mask"] & (el == light.FUR) & (m["inner"] > light.EDGE_PX)
    zones = F.zone_masks(fur, el)
    zone_px = np.zeros_like(fur)
    for z in zones.values():
        zone_px |= z
    rng = np.random.default_rng(0)
    every = np.flatnonzero(use.ravel())
    pick = np.sort(rng.choice(every, min(sample, len(every)), replace=False))
    lattice = np.zeros_like(fur)
    lattice[::3, ::3] = True
    look = (lattice & (zone_px | use) & S["good"]).ravel()
    look[pick] = True
    where = np.flatnonzero(look)
    X, N = S["X"].reshape(-1, 3)[where], S["N"].reshape(-1, 3)[where]
    E, share = glow_on_him(surf, glow, X, N)
    I_all = light.to_linear(m["rgb"].astype(float)).reshape(-1, 3)
    pos = np.searchsorted(where, pick)
    Ip, Np, Ep, sp = I_all[pick], N[pos], E[pos], share[pos]
    half = F.checkerboard(S["X"].reshape(-1, 3)[pick])

    def model(p, n, e, sh, kind):
        tilt, turn, wrap = p[:3]
        d = F.direction(tilt, turn)
        main = np.maximum(0.0, (n @ d + wrap) / (1 + wrap))[:, None] * p[3:6]
        if kind == "12":
            return F.shading(p, n)
        out = main + (1 - sh)[:, None] * p[6:9] + p[9] * e / white
        if kind == "blanket + free below":
            out = out + ((1 - n[:, 1]) / 2)[:, None] * p[10:13]
        return out

    fits = {}
    for kind, p0, lo, hi in (
            ("12", p12, [0, -180, 0] + [0] * 9, [180, 180, 0.999] + [5] * 9),
            ("blanket", np.r_[p12[:9], FUR_REFLECTANCE], [0, -180, 0] + [0] * 6 + [0], [180, 180, 0.999] + [5] * 6 + [200]),
            ("blanket + free below", np.r_[p12[:9], FUR_REFLECTANCE, p12[9:12]], [0, -180, 0] + [0] * 6 + [0] + [0] * 3,
             [180, 180, 0.999] + [5] * 6 + [200] + [5] * 3)):
        res = lambda p, s: (white * model(p, Np[s], Ep[s], sp[s], kind) - Ip[s]).ravel()
        allp = np.arange(len(pick))
        r = least_squares(lambda p: res(p, allp), p0, bounds=(lo, hi), loss="soft_l1", f_scale=F.ROBUST_SCALE,
                          max_nfev=400)
        a = np.flatnonzero(half)
        rh = least_squares(lambda p: res(p, a), r.x, bounds=(lo, hi), loss="soft_l1", f_scale=F.ROBUST_SCALE,
                           max_nfev=300)
        med = lambda p, s: float(np.median(np.abs(white * model(p, Np[s], Ep[s], sp[s], kind) - Ip[s]).mean(-1)))
        fits[kind] = dict(params=r.x, median_error=med(r.x, allp),
                          overfit_ratio=med(rh.x, np.flatnonzero(~half)) / med(rh.x, a))
    # the broad leftover per zone: photo / model, smoothed over 2 cm, as log brightness and b*
    H, W = fur.shape
    px = 1 / S["cm_per_px"]
    rows = {}
    for kind, f in fits.items():
        L = np.full((H * W, 3), np.nan)
        L[where] = white * model(f["params"], N, E, share, kind)
        ok = np.isfinite(L).all(-1).reshape(H, W) & fur
        ratio = np.log(np.maximum(I_all, 1e-6) / np.maximum(np.nan_to_num(L, nan=1.0), 1e-6)).reshape(H, W, 3)
        wsum = ndi.gaussian_filter(ok.astype(float), 2 * px)           # over 2 cm (the spots are a lattice: weighed)
        sm = np.stack([ndi.gaussian_filter(np.where(ok, ratio[..., c], 0), 2 * px) for c in range(3)], -1) / \
            np.maximum(wsum, 1e-9)[..., None]
        out = {}
        for zn, z in zones.items():
            zz = z & (wsum > 0.02)
            if zz.sum() < 50:
                continue
            v = np.exp(np.median(sm[zz], 0))
            lab = light.lab(np.clip(light.to_srgb(v * 0.6), 0, 255)[None, None])[0, 0]
            out[zn] = dict(log_brightness=round(float(np.log(v @ F.LUMA)), 3), b_star=round(float(lab[2]), 1))
        rows[kind] = out
    zone_share = {zn: round(float(np.median(share[np.isin(where, np.flatnonzero(z.ravel()))])), 3)
                  for zn, z in zones.items() if np.isin(where, np.flatnonzero(z.ravel())).sum() > 20}
    zone_glow = {zn: [round(float(v), 5) for v in np.median(E[np.isin(where, np.flatnonzero(z.ravel()))], 0)]
                 for zn, z in zones.items() if np.isin(where, np.flatnonzero(z.ravel())).sum() > 20}
    f12, fb, fbf = fits["12"], fits["blanket"], fits["blanket + free below"]
    r4 = lambda v: round(float(v), 4)
    return dict(
        photo="data/photos/anchor_front.webp (the fur L2 fits on); the blanket from the photo it was cut from",
        spots=int(len(where)), rays_per_spot=RAYS,
        share_of_each_spots_view_that_is_blanket=zone_share,
        blanket_light_reaching_each_zone_linear=zone_glow,
        fits={k: dict(median_error=r4(v["median_error"]), overfit_ratio=round(v["overfit_ratio"], 3),
                      params=[round(float(x), 4) for x in v["params"]]) for k, v in fits.items()},
        blanket_strength_as_his_fur_reflectance=dict(alone=r4(fb["params"][9]), with_a_free_fill_from_below=r4(
            fbf["params"][9]), assumed=FUR_REFLECTANCE, means="1.0 would be a perfectly white fur; above 1 the "
            "blanket's measured glow is too weak for what the fit wants from it"),
        free_fill_from_below_left_over=[r4(x) for x in fbf["params"][10:13]],
        the_photos_fill_from_below=[r4(x) for x in p12[9:12]],
        broad_leftover_by_zone=rows,
        leftover_means="photo / model over 2 cm, median per zone: log brightness (-0.05 = the photo 5% darker than the "
                       "model) and b* (negative: bluer than the model)")


# ---------------------------------------------------------------------------------------------- his world, pictured
def body_blocks(P, dirs):
    """(n, k) bool: rays from points P along dirs meet his rough round body (BODY)."""
    c, s = np.asarray(BODY["centre"]), np.asarray(BODY["axes"])
    o = (P - c) / s
    d = dirs / s
    a = (d * d).sum(-1)[None]
    b = 2 * o @ d.T
    cc = (o * o).sum(-1)[:, None] - 1
    disc = b * b - 4 * a * cc
    t = (-b + np.sqrt(np.maximum(disc, 0))) / (2 * a)
    return (disc > 0) & (t > 1e-6)


def hemisphere(k=96, seed=0):
    i = np.arange(k) + 0.5
    y = np.sqrt(1 - i / k)                                            # cosine-weighted about straight up
    r = np.sqrt(1 - y * y)
    ph = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([r * np.cos(ph), y, r * np.sin(ph)], -1)


def cone(d, half_deg, k=48):
    i = np.arange(k) + 0.5
    c = 1 - (1 - np.cos(np.radians(half_deg))) * i / k
    r = np.sqrt(1 - c * c)
    ph = np.pi * (1 + 5 ** 0.5) * i
    local = np.stack([r * np.cos(ph), r * np.sin(ph), c], -1)
    z = d / np.linalg.norm(d)
    x = np.cross(z, [0.0, 1.0, 0.0] if abs(z[1]) < 0.9 else [1.0, 0.0, 0.0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    return local @ np.stack([x, y, z])


def open_to(surf, P, dirs):
    """(n, k): 1 where a ray from P (n, 3) along dirs (k, 3) is free of his round body and of the blanket's own
    folds."""
    free = ~body_blocks(P, dirs)
    k = len(dirs)
    P0 = np.repeat(P + [0.0, 0.02, 0.0], k, axis=0)
    D = np.tile(dirs, (len(P), 1))
    t = march(surf, P0, D, t_max=60.0, step=0.5, grow=1.05, refine=3)
    return free & ~np.isfinite(t).reshape(len(P), k)


def coarse(surf, step_cm=1.0):
    """The blanket's points on a coarser grid (for its light: smooth at this scale), and how to read them back."""
    xs, zs = surf["xs"], surf["zs"]
    k = int(round(step_cm / CELL_CM))
    cx, cz = xs[::k], zs[::k]
    GX, GZ = np.meshgrid(cx, cz)
    P = np.stack([GX.ravel(), height_at(surf, GX, GZ).ravel(), GZ.ravel()], -1)
    return P, (len(cz), len(cx)), k


def blanket_light(surf, params, to_light, sky_open=None):
    """The light on the blanket, per 0.5 cm cell (his true colour's units): its lamp (soft; his shadow and the
    blanket's own folds in the way), the fill from above (what his body and its folds leave of the sky), by the
    measured surface's own slope."""
    p = np.asarray(params, float)
    tilt, turn, wrap = p[:3]
    d = F.direction(tilt, turn)
    P, shape, k = coarse(surf)
    if sky_open is None:
        sky_open = open_to(surf, P, hemisphere()).mean(1)
    lamp_open = open_to(surf, P, cone(d, 10 + 40 * wrap)).mean(1)
    ii, jj = np.mgrid[0:surf["h"].shape[0], 0:surf["h"].shape[1]] / k
    up = lambda v: ndi.map_coordinates(v.reshape(shape), [ii, jj], order=1, mode="nearest")
    n = normals(surf)
    lam = n @ d
    main = np.maximum(0, (lam + wrap) / (1 + wrap)) * up(lamp_open)
    above = (1 + n[..., 1]) / 2 * up(sky_open)
    return (main[..., None] * p[3:6] + above[..., None] * p[6:9]) * to_light


def camera():
    return surface()["camera"]


def render_geometry(surf, cam, him):
    """The anchor camera's rays (the measured run's camera) into his world: where each lands on the blanket (cell
    coordinates), on the wall, and how far."""
    H, W = him.shape
    v, u = np.mgrid[0:H, 0:W]
    need = ndi.distance_transform_edt(him) < EDGE_FROM + EDGE_OVER     # inside him the picture is all him
    uv = np.c_[u[need] + 0.5, v[need] + 0.5]
    d = cam.ray(uv)
    t_wall = np.where(d[:, 2] < -1e-9, (FAR_WALL_Z - cam.C[2]) / np.minimum(d[:, 2], -1e-9), np.inf)
    t = march(surf, np.repeat(cam.C[None], len(d), axis=0), d, t_max=np.minimum(t_wall, 150.0), step=0.5,
              grow=1.02, refine=8)
    hit = np.isfinite(t)
    t = np.where(hit, t, t_wall)
    P = cam.C + d * np.where(np.isfinite(t), t, 1e4)[:, None]
    return dict(need=need, hit=hit, P=P, t=t)


def render(T, lit_him, k, params, surf, geo, sky_open, matte=None):
    """The anchor camera's picture of him in his world: him (lit_him, already exposed by k) on the measured blanket,
    the wall behind; everything not him lit by the same light (params) and exposed the same (k). Linear light."""
    b = load()
    m = T["S"]["m"]
    him = m["mask"]
    H, W = him.shape
    xs, zs = surf["xs"], surf["zs"]
    Lg = blanket_light(surf, params, T["to_light"], sky_open)
    col = np.asarray(b["colour_linear"], float)
    out = np.zeros((int(geo["need"].sum()), 3))
    hit, P = geo["hit"], geo["P"]
    gi = np.clip((P[hit, 2] - zs[0]) / CELL_CM, 0, len(zs) - 1)
    gj = np.clip((P[hit, 0] - xs[0]) / CELL_CM, 0, len(xs) - 1)
    on = (P[hit, 0] >= GRID["x_cm"][0]) & (P[hit, 0] <= GRID["x_cm"][1]) & (P[hit, 2] <= GRID["z_cm"][1])
    out[hit] = np.where(on[:, None], col, np.asarray(WALL_COLOUR)) * \
        np.stack([ndi.map_coordinates(Lg[..., c], [gi, gj], order=1) for c in range(3)], -1)   # beyond: the floor
    wall = ~hit & np.isfinite(geo["t"])
    out[wall] = np.asarray(WALL_COLOUR) * F.shading(np.asarray(params, float), np.array([[0.0, 0.0, 1.0]]))[0] * \
        T["to_light"]
    world = np.zeros((H, W, 3))
    world[geo["need"]] = out * k
    depth = np.full((H, W), 1e4)
    depth[geo["need"]] = np.where(np.isfinite(geo["t"]), geo["t"], 1e4)
    focus = float(np.median(np.linalg.norm(T["S"]["X"][him & np.isfinite(T["S"]["X"]).all(-1)] - surf["camera"].C,
                                           axis=-1)))
    blur = np.abs(1 / focus - 1 / np.minimum(depth, 1e4)) * surf["camera"].f * 0.35     # the photo's soft background
    levels = [0, 2, 5, 10, 20]
    stack = [world] + [np.stack([ndi.gaussian_filter(world[..., c], s) for c in range(3)], -1) for s in levels[1:]]
    idx = ndi.gaussian_filter(np.interp(blur, levels, np.arange(len(levels))), 3.0)   # no step where depth jumps
    lo = np.floor(idx).astype(int)
    hi = np.minimum(lo + 1, len(levels) - 1)
    f = (idx - lo)[..., None]
    world = sum(np.where((lo == i)[..., None], stack[i] * (1 - f), 0) + np.where((hi == i)[..., None], stack[i] * f, 0)
                for i in range(len(levels)))
    inside = ndi.distance_transform_edt(him)                          # his very edge (pictures only): his outer
    alpha = np.clip((inside - EDGE_FROM) / EDGE_OVER, 0, 1)            # pixels carry the removed background's white
    if matte is not None:                                             # un-mixed (edge_matte); ears, peets, tuft: the fade
        a, band = matte
        alpha = np.where(band, a * np.clip((inside - 0.5) / 1.5, 0, 1), alpha)
    return lit_him * alpha[..., None] + world * (1 - alpha[..., None])


def edge_matte(rgb, him, sigma_px=8.0, reg=None):
    """Pictures only: his outer EDGE_WHITE_PX pixels, un-mixed from the cut-out's white background (255, pure). Each
    is hair plus some white: how much of it is hair (alpha) is read from its brightness between the white and his fur
    just inside (10-16 px in, nearby), and the hair's own colour is what is left when the white is taken out. Not on
    the anchor's regions EDGE_WHITE_KEEP (his ears, peets and underfluff tuft), by their nearest region: those keep the plain fade.
    Returns (alpha, hair colour (linear), where it applies)."""
    I = light.to_linear(rgb.astype(float))
    d = ndi.distance_transform_edt(him)
    inner = ((d > EDGE_WHITE_PX) & (d <= EDGE_WHITE_PX + 6)).astype(float)
    w = ndi.gaussian_filter(inner, sigma_px)
    Fc = np.stack([ndi.gaussian_filter(I[..., c] * inner, sigma_px) for c in range(3)], -1) / \
        np.maximum(w, 1e-9)[..., None]
    B = np.ones(3)                                                    # the cut-out's background: pure white
    lb, lf, li = float(B @ F.LUMA), Fc @ F.LUMA, I @ F.LUMA
    a = np.clip((lb - li) / np.maximum(lb - lf, 1e-3), 0, 1)
    if reg is None:
        reg = np.load(F.CACHE / "l0_anchor_elements.npz")["reg"]
    idx = ndi.distance_transform_edt(reg == 0, return_distances=False, return_indices=True)
    band = him & (d <= EDGE_WHITE_PX) & ~np.isin(reg[idx[0], idx[1]], EDGE_WHITE_KEEP)
    alpha = np.where(band, a, 1.0)
    hair = np.where(band[..., None], np.clip((I - (1 - alpha[..., None]) * B) / np.maximum(alpha, 0.15)[..., None],
                                             0, None), I)
    return alpha, hair, band


def exposure(T, params, shadow=None):
    """relight's camera exposure for this light (the k it applied); shadow: the photo's own light only (relight)."""
    lit, L = F.relight(T, params, shadow)
    L0 = F.gentle_light(params, T["S"], T["el"]) * T["to_light"] * (1.0 if shadow is None else shadow)
    fur = T["S"]["m"]["mask"] & (T["el"] == light.FUR)
    return lit, float(np.median((L[fur] / np.maximum(L0[fur], 1e-9)).ravel()))


WORLD_LIGHTS = ["the photo's own light", "soft cool daylight", "a warm lamp, high, front left", "from the front",
                "from straight above", "from his left"]


def world(sizes=0.5):
    from PIL import Image, ImageDraw
    import review_sheet as rs
    T = F.true_colour("anchor")
    b = load()
    surf = surface()
    him = T["S"]["m"]["mask"]
    geo = render_geometry(surf, surf["camera"], him)
    a_edge, hair, band = edge_matte(T["S"]["m"]["rgb"], him)
    I = light.to_linear(T["S"]["m"]["rgb"].astype(float))
    P, shape, _ = coarse(surf)
    sky_open = open_to(surf, P, hemisphere()).mean(1)
    IMG.mkdir(parents=True, exist_ok=True)
    inside = ndi.distance_transform_edt(him) > EDGE_WHITE_PX
    rep = dict(blanket_colour_srgb_lit_like_his_forehead=b["colour_srgb_lit_like_his_forehead"],
               his_edge_unmixed_from_the_white=dict(px=EDGE_WHITE_PX, pixels=int(band.sum()),
                                                    hair_share_p10_p50_p90=[round(float(v), 3) for v in
                                                                            np.percentile(a_edge[band], [10, 50, 90])],
                                                    not_on="his ears, peets and underfluff tuft (the plain 3-6 px fade there)"),
               camera="the depth run's own camera on the photo the anchor was cut from (blanket_surface.json)",
               blanket_pixels_in_the_picture=int(geo["hit"].sum()), lights={})
    tiles = []
    for name in WORLD_LIGHTS:
        shadow = None
        if name == "the photo's own light":
            p = T["params"]                                           # as fitted, and the shadow under him as it
            shadow = T["shadow_under_him"]                            # really was: relit, him exactly the photo
        else:
            p = in_his_world(F.STUDIO[name])
        lit, k = exposure(T, p, shadow)
        lit_edge = np.where(band[..., None], hair * lit / np.maximum(I, 1e-4), lit)   # the hair, lit as he is there
        img = render(T, lit_edge, k, p, surf, geo, sky_open, matte=(a_edge, band))
        srgb = np.clip(np.round(light.to_srgb(np.clip(img, 0, 1))), 0, 255).astype(np.uint8)
        slug = name.replace("'", "").replace(",", "").replace(" ", "_")
        Image.fromarray(srgb).save(IMG / f"world_{slug}.png")
        rep["lights"][name] = dict(
            fill_from_below=[round(float(x), 4) for x in p[9:12]],
            him_identical_to_the_photo=dict(
                pixels_from_10_px_in=int(((srgb == T["S"]["m"]["rgb"]).all(-1) & inside).sum()),
                of=int(inside.sum())) if name == "the photo's own light" else None)
        t = Image.fromarray(srgb)
        tiles.append((name, t.resize((int(t.width * sizes), int(t.height * sizes)), Image.LANCZOS)))
    per = 3
    Wt, Ht = tiles[0][1].size
    rows = (len(tiles) + per - 1) // per
    sheet = Image.new("RGB", (per * (Wt + 12), rows * (Ht + 40)), "white")
    dr = ImageDraw.Draw(sheet)
    for i, (n, t) in enumerate(tiles):
        x, y = (i % per) * (Wt + 12), (i // per) * (Ht + 40)
        sheet.paste(t, (x, y + 34))
        dr.text((x + 4, y + 6), n, fill=(0, 0, 0), font=rs.font(22))
    sheet.save(IMG / "world_sheet.png")
    return rep


def relief(surf, cam, him=None):
    """A picture of the measured surface from a camera, by its rays: coloured by height (no photo colours), shaded
    by its own slope, inferred cells paler; him (a mask, anchor camera only) in white. Returns RGB uint8."""
    import matplotlib.cm as cm
    H, W = cam.height, cam.width
    v, u = np.mgrid[0:H, 0:W]
    uv = np.c_[u.ravel() + 0.5, v.ravel() + 0.5]
    d = cam.ray(uv)
    t = march(surf, np.repeat(cam.C[None], len(d), axis=0), d, t_max=200.0, step=0.5, grow=1.02, refine=8)
    hit = np.isfinite(t)
    P = cam.C + d * np.where(hit, t, 0)[:, None]
    xs, zs = surf["xs"], surf["zs"]
    on = hit & (P[:, 0] >= xs[0]) & (P[:, 0] <= xs[-1]) & (P[:, 2] >= zs[0]) & (P[:, 2] <= zs[-1])
    gi = (P[on, 2] - zs[0]) / CELL_CM
    gj = (P[on, 0] - xs[0]) / CELL_CM
    h = ndi.map_coordinates(surf["h"], [gi, gj], order=1)
    n = normals(surf)
    nq = np.stack([ndi.map_coordinates(n[..., c], [gi, gj], order=1) for c in range(3)], -1)
    sun = np.array([-0.45, 0.8, 0.4]) / np.linalg.norm([-0.45, 0.8, 0.4])
    shade = 0.35 + 0.65 * np.clip(nq @ sun, 0, 1)
    meas = ndi.map_coordinates((surf["kind"] == "m").astype(float), [gi, gj], order=0)
    under = ndi.map_coordinates((surf["kind"] == "u").astype(float), [gi, gj], order=0)
    col = cm.viridis(np.clip((h + 0.5) / 7.0, 0, 1))[:, :3]
    col = np.where(meas[:, None] > 0.5, col, 0.45 * col + 0.55)                    # inferred: paler
    col = np.where(under[:, None] > 0.5, [0.86, 0.80, 0.80], col)                   # under him
    band = np.abs(h - np.round(h)) < 0.04                                             # every 1 cm of height
    img = np.full((H * W, 3), 0.22)
    img[on] = col * shade[:, None]
    img[np.flatnonzero(on)[band]] *= 0.55
    img = img.reshape(H, W, 3)
    if him is not None:
        img[him] = 0.97
    return np.clip(img * 255, 0, 255).astype(np.uint8)


def surface_pictures():
    """docs/images/world/blanket_surface.png: the measured surface from above, from the anchor's camera, and from
    his front left; coloured by height only."""
    from PIL import Image, ImageDraw
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import review_sheet as rs
    from prince.space import Camera
    import visible_depth as vd
    surf = surface()
    xs, zs, h, kind = surf["xs"], surf["zs"], surf["h"], surf["kind"]
    IMG.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.2, 7.4))
    shown = np.where(kind == "m", h, np.nan)
    ax.imshow(np.where(kind != "m", h, np.nan), origin="lower", extent=[xs[0], xs[-1], zs[0], zs[-1]],
              cmap="viridis", vmin=-0.5, vmax=6.5, alpha=0.35)
    im = ax.imshow(shown, origin="lower", extent=[xs[0], xs[-1], zs[0], zs[-1]], cmap="viridis", vmin=-0.5, vmax=6.5)
    X, Z = np.meshgrid(xs, zs)
    ax.contour(X, Z, (kind == "m").astype(float), [0.5], colors="k", linewidths=0.7)
    ax.contour(X, Z, (kind == "u").astype(float), [0.5], colors="#d03030", linewidths=1.0, linestyles="--")
    ax.contour(X, Z, h, np.arange(0, 8), colors="w", linewidths=0.4, alpha=0.7)
    ax.set_xlim(-20, 20); ax.set_ylim(-25, 12)
    ax.set_xlabel("x: cm, his left +"); ax.set_ylabel("z: cm, his forward +")
    ax.set_title("From above. Solid: measured. Pale: inferred.\nRed dashes: under him (flat). White lines: every 1 cm",
                 fontsize=10)
    plt.colorbar(im, ax=ax, fraction=0.04, label="height above his peet bottoms (cm)")
    plt.tight_layout()
    top_path = IMG / "_top.png"
    fig.savefig(top_path, dpi=100)
    plt.close(fig)
    cam = surf["camera"]
    H, W = cam.height, cam.width
    him = vd.him_mask(H, W)
    a = Image.fromarray(relief(surf, cam, him)).resize((W // 2, H // 2), Image.LANCZOS)
    side = Camera.orbit([0.0, 1.0, -4.0], 46.0, yaw_deg=40.0, pitch_deg=32.0, f=900.0, width=1000, height=760)
    b = Image.fromarray(relief(surf, side))
    t = Image.open(top_path).convert("RGB")
    top_path.unlink()
    tiles = [("from above", t), ("from the anchor's camera (him in white)", a),
             ("from his front left, above (the hidden parts pale)", b)]
    Ht = max(im.height for _, im in tiles)
    sheet = Image.new("RGB", (sum(im.width for _, im in tiles) + 24 * len(tiles), Ht + 44), "white")
    dr = ImageDraw.Draw(sheet)
    x = 0
    for name, im in tiles:
        sheet.paste(im, (x, 40))
        dr.text((x + 4, 8), name, fill=(0, 0, 0), font=rs.font(22))
        x += im.width + 24
    sheet.save(IMG / "blanket_surface.png")
    return IMG / "blanket_surface.png"


def main(argv) -> int:
    if argv and argv[0] == "measure" and len(argv) > 1:
        sd, doc = measure(argv[1])
        print(json.dumps({k: v for k, v in sd.items() if k not in ("height_mm", "kind")}, indent=1))
        return 0
    if argv and argv[0] == "light":
        rep = light_check()
        doc = load()
        doc["its_light_on_him"] = rep
        OUT.write_text(json.dumps(doc, indent=1))
        print(json.dumps(rep, indent=1))
        return 0
    if argv and argv[0] == "world":
        print(surface_pictures())
        print(json.dumps(world(), indent=1))
        return 0
    if argv and argv[0] == "pictures":
        print(surface_pictures())
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
