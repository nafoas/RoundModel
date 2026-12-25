"""Every angle of him as a pixel model, overlaid in one box, one master per point (owner's method, 2026-12-04).

Owner: "Turn every single angle of him into a pixel model ... set a fixed width, length, and height for him using
the prior measurements. Then, overlay every single one of the angles, scaled and angled to fit the anchor and his
actual size, ignoring any foreshortening or camera weirdness or him doing a thing. Then, for any pixel overlap
regions ... have the highest ranked one in the hierarchy structure (starting at his front anchor) govern
exclusively that point, with the hierarchy going off of deviation from that front anchor."
Steps (docs/MORE_PHOTOS.md §0; agreed 2026-12-04):
1. HIS BOX: 15.5 cm wide and 16.65 cm to the top of his head (approved; the anchor's own placement). His length:
   from the two side profiles (03, 07), each one's length / height (top of his head without his ears) times 16.65.
   Its front: the anchor's front-most point; across: centred on the anchor.
2. EACH PHOTO'S PIXEL MODEL: the photo's own measured surface (MoGe-2, its own camera), only the pixels of him that
   it really sees (his outermost 4 px and anything edge-on, more than 80 deg, left out), turned to its LABELLED
   angle (the line from its camera to the middle of him), then scaled and moved so his extent fits the box (an
   ellipsoid inside the box, seen from that angle) and his surface lies on the box's near side, in the middle. No landmarks; his pose and the camera's quirks not corrected.
   The anchor is not moved: its approved placement defines the box.
3. ONE MASTER PER POINT: a point on him is a direction from the box centre (a 0.25 deg grid). Each photo's pixel
   model lands on that grid; the point belongs only to the highest-ranked photo that sees it (rank = how far the
   photo's angle is from the front; the anchor first); a tie goes to the photo that sees that point more head-on.
   Output: who owns what, the gaps nobody sees, and how big the seams are.
His pixels are found by colour (white fur, his dark marks and eyes inside him) cut at jumps in measured distance;
the photos' backgrounds differ (a blanket, a couch, a light wall). Measuring only: nothing is traced from a photo.

Usage: python tools/pixel_models.py   -> data/scene/overlay/overlay.json + docs/images/overlay/*.png
                                         (+ .cache/overlay.npz, the grid, not committed)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import photo_measure as pm  # noqa: E402
import visible_depth as vd  # noqa: E402

OUT = ROOT / "data/scene/overlay"
IMG = ROOT / "docs/images/overlay"
CACHE = ROOT / ".cache"
ANCHOR = "data/photos/anchor_front.webp"
BY = "data/photos/by_angle/"

WIDTH_CM = vd.WIDTH_CM            # 15.5, owner-approved
HEAD_TOP_CM = 16.65               # top of his head, owner-approved (the anchor's placement: 16.64)
EDGE_PX = vd.EDGE_INSET_PX        # his outermost 4 px are not seen (they blend into the background)
BAND_PX = 10                      # his extent is read from the pixels 4-10 px inside his outline
EDGE_ON_DEG = 80.0                # seen more edge-on than this: not seen
JUMP = 1.05                       # a 5% jump in measured distance between neighbours: an edge in depth
FUR_L, FUR_C = 25.0, 15.0         # his fur: lightness above 25 and colourfulness below 15 (backgrounds measured:
                                  # light wall C* 16-25, blanket L* 4-17, couch L* 6-27 with C* 4-18)
EARS_OFF = 0.12                   # ears (and peets) removed for his extent: an opening 12% of his width across
                                  # (8%: ears kept; 12% and 16% agree to 1.5% on his length)
CELL_DEG = 0.25                   # the grid of points on him (about 0.35 mm at his side)
# His edge seen from anywhere but the master's own camera (2026-12-15; PROGRESS Session 7, "the pale rim"): the
# master's outer pixels are part fur, part the cut-out's white background (pure 255), so from the side they showed as
# a pale line. Each is separated into how much of it is him (its cover) and his hair's own colour; laid back over the
# white, the hair gives the photo's pixel exactly (edge_cover).
COVER_PX = 10                     # his outer 10 px carry the white (measured on his sides: up to 9 px in)
COVER_FUR_PX = (10, 16)           # his fur's colour there: the fur 10-16 px in, nearby (an 8 px blur)
COVER_REGIONS = (1, 2, 3)         # his head, intermediate bnuy and undercarriage only (light.REGION_NAMES). Not his
                                  # ears or peets (Sensitive Bnuy Areas, their own parts) nor his underfluff tuft (his
                                  # stance): there his edge met the blanket, not white, and separating it from white
                                  # turned the tuft's edge navy (first try, 2026-12-15).
COVER_CLEAR_PX = 10               # ...nor within 10 px of those, nor of any mark that is never touched (his right eye's
                                  # lashes reach his outline; his hocks); whiskers and wisps (2 px around) left as well

# The photos overlaid (data/photos/index.json): one per angle (the other front photos see nothing the anchor does
# not). rank = how far the labelled angle is from the front (deg). yaw: the camera's direction from him (orbit
# sense, docs/SPACE.md: 0 in front, +90 on his left); pitch > 0 above. 02 is held out: its label (his right) and
# its picture (more of his left cheek) disagree; the owner decides.
PHOTOS = {
    "anchor": dict(path=ANCHOR, rank=0, yaw=0, pitch=0),
    "17": dict(path=BY + "11_front_low/17_from_below_da_boss.webp", rank=30, yaw=0, pitch=-30,
               note="'front, from well below': 30 deg below is an estimate"),
    "08": dict(path=BY + "08_front_3q_his_left/08_front_3q_left.webp", rank=45, yaw=45, pitch=0),
    "03": dict(path=BY + "03_side_his_right/03_right_profile.webp", rank=90, yaw=-90, pitch=0),
    "07": dict(path=BY + "07_side_his_left/07_left_profile.webp", rank=90, yaw=90, pitch=0),
    "09": dict(path=BY + "09_top/09_top_down.webp", rank=90, yaw=0, pitch=90, up=(0, 0, -1),
               note="from above, his head at the bottom of the picture"),
    "10": dict(path=BY + "10_underneath/10_bottom_up.webp", rank=90, yaw=0, pitch=-90, up=(0, 0, 1),
               note="from underneath (belly up, mid-roll), his head at the top of the picture"),
    "04": dict(path=BY + "04_back_3q_his_right/04_back_3q_right.webp", rank=135, yaw=-135, pitch=0),
    "06": dict(path=BY + "06_back_3q_his_left/06_back_3q_left.webp", rank=135, yaw=135, pitch=0),
    "05": dict(path=BY + "05_back/05_back.webp", rank=180, yaw=180, pitch=0),
}
HELD_OUT = {"02": "label says from his right, the picture shows more of his left cheek (as 08): the owner decides"}
PROFILES = ("03", "07")
COLOURS = {"anchor": (230, 25, 75), "17": (245, 130, 48), "08": (255, 225, 25), "03": (60, 180, 75),
           "07": (70, 240, 240), "09": (0, 130, 200), "10": (145, 30, 180), "04": (240, 50, 230),
           "06": (128, 128, 0), "05": (0, 0, 128)}


# ---------------------------------------------------------------------------------------------- his pixels
def opening(m, r):
    """Binary opening with a disk of radius r (by distances: big radii stay cheap)."""
    if r <= 0:
        return m.copy()
    p = int(r) + 2
    e = ndi.distance_transform_edt(np.pad(m, p)) > r
    return (ndi.distance_transform_edt(~e) <= r)[p:-p, p:-p]


def depth_edges(P, jump=JUMP):
    D = np.linalg.norm(P, axis=-1)
    return ndi.maximum_filter(D, 3) / np.maximum(ndi.minimum_filter(D, 3), 1e-9) > jump


def his_pixels(rgb, P):
    """The pixels of him in a photo: fur-coloured (or enclosed by fur: eyes, marks), cut at jumps in measured
    distance, the piece over the middle of the photo, small notches closed. For MEASURING only."""
    from skimage import color
    lab = color.rgb2lab(rgb)
    fur = (lab[..., 0] > FUR_L) & (np.hypot(lab[..., 1], lab[..., 2]) < FUR_C)
    ok = ndi.binary_opening(fur & ~depth_edges(P), structure=disk(3))
    lab_, n = ndi.label(ok)
    H, W = ok.shape
    mid = np.zeros_like(ok); mid[H // 4:3 * H // 4, W // 4:3 * W // 4] = True
    k = 1 + int(np.argmax(ndi.sum(mid, lab_, range(1, n + 1))))
    return ndi.binary_fill_holes(ndi.binary_closing(lab_ == k, structure=disk(6)))


def disk(r):
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


# ---------------------------------------------------------------------------------------------- one photo
EAR_DEPTH = OUT / "ear_depth.npz"
RIM_DEPTH = OUT / "rim_depth.npz"


def load(key, ear_depth=True, rim_depth=True):
    """A photo's own pixel model before it is placed: camera-frame points (H, W, 3, cm, its own units), colours,
    the pixels of him, the ones it really sees, and how head-on it sees each (cos of the viewing angle).
    The anchor's ear pixels slide along their own lines of sight to the depth its side photos give (tools/ear_depth.py,
    owner 2026-12-23), where that is applied: from its own camera nothing changes. Its edge-on rim likewise slides
    onto the parts beside it (tools/rim_depth.py, step 0b part 4), where that is applied; never with `ear_depth`
    off (the approved box and the ears' own measuring use the approved surface)."""
    cfg = PHOTOS[key]
    rgb = np.asarray(Image.open(ROOT / cfg["path"]).convert("RGB"))
    m = pm.run_moge2(cfg["path"])
    if key == "anchor":                                          # the approved anchor surface (its own distances)
        P, lens, _ = vd.surface_camera_frame("moge2")
        mask = vd.him_mask(*P.shape[:2])
    else:
        P = m["P"]
        mask = his_pixels(rgb, P)
    N = m["N"]
    ray = P / np.maximum(np.linalg.norm(P, axis=-1, keepdims=True), 1e-12)
    cos = np.abs((ray * N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)).sum(-1))
    sticking_out = mask & ~opening(mask, EARS_OFF * np.ptp(np.nonzero(mask)[1]))   # ears, peets out of his outline
    inner = ndi.distance_transform_edt(mask)
    measured = (inner > EDGE_PX) & ~ndi.binary_dilation(depth_edges(np.nan_to_num(P)), iterations=EDGE_PX) \
        & np.isfinite(P[..., 0]) & (cos > np.cos(np.radians(EDGE_ON_DEG)))
    cover, colour = None, rgb
    if key == "anchor":
        # The master keeps EVERY pixel of him (owner, 2026-12-07: from its own camera the model must look exactly like
        # the photo). Its outermost pixels blend into the removed background, so their measured distance is not his:
        # each stays on its own line of sight, at the depth of the nearest pixel 4 px or more inside his outline.
        P = fill_edge(P, mask, (inner > EDGE_PX) & np.isfinite(P[..., 0]), lens)
        if ear_depth and EAR_DEPTH.exists():
            z = np.load(EAR_DEPTH)
            if int(z["applied"]):
                P = P * z["factor"][..., None]                   # along each pixel's own line of sight only
        if ear_depth and rim_depth and RIM_DEPTH.exists():
            z = np.load(RIM_DEPTH)
            if int(z["applied"]):
                P = P * z["factor"][..., None]                   # along each pixel's own line of sight only
        seen = mask & np.isfinite(P[..., 0])
        cover, colour = edge_cover(rgb, mask)                    # his colour from anywhere else: no white in it
    else:
        seen = measured
    return dict(key=key, rgb=rgb, colour=colour, cover=cover, P=P, mask=mask, inner=inner, seen=seen,
                measured=measured, cos=cos, sticking_out=sticking_out, K=m.get("K"))


def edge_cover(rgb, mask, el=None, reg=None):
    """The master's edge separated from the cut-out's white background: per pixel how much of it is him (cover, 0-1)
    and his hair's own colour (sRGB, float). Each of his outer COVER_PX pixels is hair of his fur's colour over pure
    white: his fur's colour is read just inside (COVER_FUR_PX, nearby), and the cover is the one value (all three
    channels at once) that best explains the pixel as that, raised if needed so that no channel of the hair goes
    below black; the hair is then what is left when the white is taken out (linear light). Exact by construction:
    cover x hair + (1 - cover) x white is the photo's pixel. Only on COVER_REGIONS, clear of the parts and marks that
    are never touched (COVER_CLEAR_PX), not on whiskers and wisps; and a hair that comes out not his fur's colour
    (FUR_L, FUR_C) is left as it was (unsure). Everywhere else: cover 1, the photo's own colour.
    `el`, `reg`: the anchor's elements and parts (light.py l0: .cache/l0_anchor_elements.npz)."""
    import light
    from skimage import color
    if el is None or reg is None:
        path = CACHE / "l0_anchor_elements.npz"
        if not path.exists():
            raise FileNotFoundError(f"{path} is missing: run `python tools/light.py l0` first")
        z = np.load(path)
        el, reg = z["el"], z["reg"]
    I = light.to_linear(rgb.astype(float))
    d = ndi.distance_transform_edt(mask)
    near = ((d > COVER_FUR_PX[0]) & (d <= COVER_FUR_PX[1])).astype(float)
    w = ndi.gaussian_filter(near, 8.0)
    fur = np.stack([ndi.gaussian_filter(I[..., c] * near, 8.0) for c in range(3)], -1) / \
        np.maximum(w, 1e-9)[..., None]
    nearest = reg[tuple(ndi.distance_transform_edt(reg == 0, return_distances=False, return_indices=True))]
    clear = ~np.isin(nearest, COVER_REGIONS) | np.isin(el, light.NOT_TOUCHED)
    keep = (ndi.distance_transform_edt(~clear) <= COVER_CLEAR_PX) | ndi.binary_dilation(el == light.STRAND,
                                                                                          iterations=2)
    band = mask & (d <= COVER_PX) & ~keep
    u, v = 1.0 - I, 1.0 - fur                                     # what the white lacks: in the pixel, in his fur
    a = (u * u).sum(-1) / np.maximum((u * v).sum(-1), 1e-12)     # least squares: u = a (white - hair) ~ a v
    a = np.clip(np.maximum(a, u.max(-1)), 0.0, 1.0)
    a = np.where(band & (a > 0), a, 1.0)
    hair = 1.0 - u / a[..., None]
    lab = color.rgb2lab(light.to_srgb(hair) / 255.0)
    sure = (lab[..., 0] > FUR_L) & (np.hypot(lab[..., 1], lab[..., 2]) < FUR_C)
    a = np.where(sure, a, 1.0)
    hair = np.where((a < 1.0)[..., None], light.to_srgb(1.0 - u / a[..., None]), rgb.astype(float))
    return a, hair


def fill_edge(P, mask, core, lens):
    """Pixels of him outside `core` (his outermost pixels, or with no distance): on their own line of sight, at the
    camera depth of the nearest core pixel. Every pixel keeps its own ray, so seen from its camera nothing moves."""
    H, W = mask.shape
    todo = mask & ~core
    if not todo.any():
        return P
    _, (iy, ix) = ndi.distance_transform_edt(~core, return_indices=True)
    yy, xx = np.nonzero(todo)
    z = P[iy[yy, xx], ix[yy, xx], 2]
    d = lens.ray_camera(np.c_[xx + 0.5, yy + 0.5])
    out = P.copy()
    out[yy, xx] = d * (z / d[:, 2])[:, None]
    return out


def view_axes(yaw=0.0, pitch=0.0, up=None, **_):
    """The labelled view as room axes: (right, up, forward) of the picture; forward = from the camera toward him."""
    y, p = np.radians([yaw, pitch])
    f = -np.array([np.sin(y) * np.cos(p), np.sin(p), np.cos(y) * np.cos(p)])
    u = np.array(up if up is not None else (0.0, 1.0, 0.0), float)
    u = u - (u @ f) * f
    if np.linalg.norm(u) < 1e-9:
        raise ValueError("picture-up is along the view: give `up`")
    u /= np.linalg.norm(u)
    return np.cross(f, u), u, f                                  # right = down x forward = forward x up


def camera_axes(P, where):
    """The same three axes in the photo's own camera frame: forward = the line from its camera to the middle of
    him (the photo may be cropped, so not the picture's centre); up = the picture's up, square to it."""
    d = P[where]
    d = d / np.linalg.norm(d, axis=1, keepdims=True)
    f = d.mean(0); f /= np.linalg.norm(f)
    u = np.array([0.0, -1.0, 0.0]); u = u - (u @ f) * f; u /= np.linalg.norm(u)
    return np.cross(f, u), u, f


def turn(model):
    """Rotation (3x3) taking the photo's camera frame to the room, at its labelled angle."""
    cfg = PHOTOS[model["key"]]
    room = np.stack(view_axes(**cfg))
    cam = np.stack(camera_axes(model["P"], model["seen"]))
    return room.T @ cam


def band(model, mask, lo=EDGE_PX, hi=BAND_PX):
    d = ndi.distance_transform_edt(mask)
    return (d > lo) & (d <= hi) & model["seen"]


def extent(values, q=99.8):
    return float(np.percentile(values, 100 - q)), float(np.percentile(values, q))


def ellipsoid_extent(box, axis):
    return 2.0 * float(np.sqrt(np.sum((np.asarray(box["semi_axes_cm"]) * axis) ** 2)))


_BOX_PREP = {}


def _box_prep(model):
    """The parts of the box fit that come from his outline alone (the same at every angle): kept per photo."""
    key = (model["key"], int(model["mask"].sum()), int(model["seen"].sum()))
    if key not in _BOX_PREP:
        w = np.ptp(np.nonzero(model["mask"])[1])
        no_ears = opening(model["mask"], EARS_OFF * w)
        cut = cut_by_frame(model["mask"])
        _BOX_PREP[key] = dict(b_open=band(model, no_ears), b_raw=band(model, model["mask"]), cut=cut,
                              far_from_cut=~ndi.binary_dilation(cut, iterations=2 * BAND_PX) if cut.any() else None)
    return _BOX_PREP[key]


def fit_to_box(model, box):
    """Place a photo's pixel model: turned to its labelled angle, then each picture axis scaled so his extent
    (without ears and peets; with his peets at the bottom when he sits upright) fills the box's ellipsoid seen
    from that angle; the depth axis by the mean of the two scales (the depth model's own shape); then moved along
    the view so that, in the middle, his surface sits on the near side of that ellipsoid (the side the camera faces).
    (First pass put his outline's depth at the box centre: 3-5 cm too deep, because a close camera's outline runs
    in front of his widest part.)"""
    cfg = PHOTOS[model["key"]]
    Q = turn(model)
    X = model["P"] @ Q.T                                         # room directions, its own units
    right, up, fwd = view_axes(**cfg)
    prep = _box_prep(model)
    b_open, b_raw = prep["b_open"], prep["b_raw"]
    centre = np.asarray(box["centre_cm"])
    scales, shift = {}, np.zeros(3)
    if prep["cut"].any():                                        # he runs off the picture: his extent is unknown
        s, a0, b0 = fit_outline_to_ellipse(X[b_open & prep["far_from_cut"]], right, up, box)
        scales.update(right=s, up=s)
        shift += right * a0 + up * b0
    else:
        a_lo, a_hi = extent(X[b_open] @ right)
        v_lo = extent(X[b_raw if abs(cfg["pitch"]) <= 30 else b_open] @ up)[0]  # sitting upright: down to his peets
        v_hi = extent(X[b_open] @ up)[1]                                   # up to the top of his head, not ears
        for name, axis, lo, hi in (("right", right, a_lo, a_hi), ("up", up, v_lo, v_hi)):
            e = ellipsoid_extent(box, axis)
            scales[name] = e / (hi - lo)
            shift += axis * (centre @ axis - scales[name] * (lo + hi) / 2)
    scales["forward"] = (scales["right"] + scales["up"]) / 2
    A = scales["right"] * np.outer(right, right) + scales["up"] * np.outer(up, up) \
        + scales["forward"] * np.outer(fwd, fwd)
    M = A @ Q                                                    # camera frame -> room (before the shift)
    Y = model["P"][model["seen"]] @ M.T + shift
    depth = float(np.nanmedian(to_near_side(Y, fwd, box)))
    shift += fwd * depth
    return dict(M=M, shift=shift, scales=scales, depth_shift_cm=depth,
                aim_off_picture_centre_deg=float(np.degrees(np.arccos(np.clip(camera_axes(model["P"], model["seen"])[2][2], -1, 1)))))


def cut_by_frame(mask, margin=12):
    """Pixels of him within `margin` px of the picture's border: there the frame, not his outline, ends him."""
    near = np.zeros_like(mask)
    near[:margin] = near[-margin:] = True
    near[:, :margin] = near[:, -margin:] = True
    return mask & near


def fit_outline_to_ellipse(Xb, right, up, box):
    """For a photo that cuts him off: one scale and a shift across the picture so the uncut part of his outline
    (points just inside it) lies on the outline of the box's ellipsoid seen from that angle."""
    from scipy.optimize import least_squares
    Pm = np.stack([right, up])
    M = Pm @ np.diag(np.asarray(box["semi_axes_cm"]) ** 2) @ Pm.T
    Mi = np.linalg.inv(M)
    c2 = Pm @ np.asarray(box["centre_cm"])
    ab = Xb @ Pm.T

    def res(q):
        y = np.exp(q[0]) * ab + q[1:] - c2
        return np.sqrt(np.einsum("ni,ij,nj->n", y, Mi, y)) - 1

    s0 = np.sqrt(np.trace(M) / 2) / np.sqrt(np.mean(np.sum((ab - ab.mean(0)) ** 2, 1)))
    q0 = np.r_[np.log(s0), c2 - s0 * ab.mean(0)]
    q = least_squares(res, q0, loss="soft_l1", f_scale=0.02).x
    return float(np.exp(q[0])), float(q[1]), float(q[2])


def to_near_side(Y, f, box):
    """How far along the view (cm; negative: toward the camera) each point must move to sit on the near side of the
    box's ellipsoid, the side its camera faces. NaN where its line of sight misses the ellipsoid."""
    s, c = np.asarray(box["semi_axes_cm"]), np.asarray(box["centre_cm"])
    d = (Y - c) / s; g = f / s
    A = g @ g; B = 2 * d @ g; C = (d * d).sum(1) - 1
    disc = B * B - 4 * A * C
    return np.where(disc >= 0, (-B - np.sqrt(np.maximum(disc, 0))) / (2 * A), np.nan)


def anchor_placement(model):
    """The anchor stays exactly where it was approved (data/scene/visible_depth_moge2.json)."""
    meta = json.loads((ROOT / "data/scene/visible_depth_moge2.json").read_text())["placed_in_the_room"]
    from prince.space import Camera
    cam = Camera.from_dict(meta["camera"])
    return dict(M=meta["scale"] * cam.R.T, shift=cam.C, scales=dict(all=meta["scale"]), depth_shift_cm=None,
                aim_off_picture_centre_deg=None)


LINEUP = OUT / "lineup.json"


def lineup_moves():
    """Each photo's line-up move kept by tools/lineup.py: 6 numbers (a turn as a rotation vector, a shift in cm) about
    his box centre. Only where the owner has decided to use it (lineup.json "applied" and "applied_to": 08, 09, 03
    and 07, owner 2026-12-22: "Line those four up"; the rest keep the place their body gives them) and the photo's
    body agreed ("kept")."""
    if not LINEUP.exists():
        return {}
    doc = json.loads(LINEUP.read_text())
    if not doc.get("applied"):
        return {}
    use = set(doc.get("applied_to", []))
    return {k: np.asarray(v["move"], float) for k, v in doc["photos"].items() if v.get("kept") and k in use}


def moved(placement, q, centre):
    """A placement turned (q[:3], rotation vector) about `centre` and shifted (q[3:6], cm): rigid, his size kept."""
    from scipy.spatial.transform import Rotation
    R = Rotation.from_rotvec(np.asarray(q[:3], float)).as_matrix()
    return dict(placement, M=R @ placement["M"],
                shift=centre + R @ (np.asarray(placement["shift"]) - centre) + np.asarray(q[3:6], float),
                lineup=[float(v) for v in q[:6]])


def place(model, box):
    """Where a photo sits in his room, for every tool: the anchor as approved; each other photo fitted to his box at
    its labelled angle, then lined up by its marks where that was kept (tools/lineup.py; owner 2026-12-16: "Line
    them up")."""
    if model["key"] == "anchor":
        return anchor_placement(model)
    pl = fit_to_box(model, box)
    q = lineup_moves().get(model["key"])
    return pl if q is None else moved(pl, q, np.asarray(box["centre_cm"]))


def room(model, placement):
    return model["P"] @ placement["M"].T + placement["shift"]


# ---------------------------------------------------------------------------------------------- his box
def profile_ratio(key):
    """A side profile's length / height: his whole length (nose to rump) over floor to the top of his head (ears
    and peets removed by the opening for the top; the bottom from his peets), in the picture."""
    model = load(key)
    m = model["mask"]
    ys, xs = np.nonzero(m)
    no_ears = opening(m, EARS_OFF * np.ptp(xs))
    yo = np.nonzero(no_ears)[0]
    return float((np.ptp(xs) + 1) / (ys.max() - yo.min() + 1))


def his_box():
    anchor = load("anchor", ear_depth=False)                    # the approved box: his ears' depth never moves it
    pl = anchor_placement(anchor)
    X = room(anchor, pl)[anchor["measured"]]                    # as before the master kept every pixel
    ratios = {k: profile_ratio(k) for k in PROFILES}
    L = HEAD_TOP_CM * float(np.mean(list(ratios.values())))
    x_lo, x_hi = extent(X[:, 0])
    front = float(X[:, 2].max())
    centre = np.array([(x_lo + x_hi) / 2, HEAD_TOP_CM / 2, front - L / 2])
    return dict(width_cm=WIDTH_CM, height_to_top_of_head_cm=HEAD_TOP_CM, length_cm=round(L, 3),
                length_from={k: dict(length_over_height=round(v, 4), length_cm=round(HEAD_TOP_CM * v, 2))
                             for k, v in ratios.items()},
                front_z_cm=round(front, 3), centre_cm=np.round(centre, 3).tolist(),
                semi_axes_cm=[WIDTH_CM / 2, HEAD_TOP_CM / 2, L / 2],
                rule="15.5 wide, 16.65 to the top of his head (approved); length from the two side profiles, each "
                     "scaled so his height matches; front at the anchor's front-most point; centred across on the "
                     "anchor; floor at y = 0")


# ---------------------------------------------------------------------------------------------- the grid
def grid_shape():
    return int(round(180 / CELL_DEG)), int(round(360 / CELL_DEG))


def cell_dirs():
    """Unit direction of every grid cell from the box centre: rows from straight up (top) to straight down;
    columns from behind him (-180), through his right (-90), his front (0), his left (+90)."""
    R, C = grid_shape()
    el = np.radians(90 - (np.arange(R) + 0.5) * CELL_DEG)
    az = np.radians(-180 + (np.arange(C) + 0.5) * CELL_DEG)
    E, A = np.meshgrid(el, az, indexing="ij")
    return np.stack([np.cos(E) * np.sin(A), np.sin(E), np.cos(E) * np.cos(A)], -1)


def to_cells(X, centre):
    d = X - centre
    r = np.linalg.norm(d, axis=-1)
    el = np.degrees(np.arcsin(np.clip(d[..., 1] / np.maximum(r, 1e-12), -1, 1)))
    az = np.degrees(np.arctan2(d[..., 0], d[..., 2]))
    return r, (90 - el) / CELL_DEG, (az + 180) / CELL_DEG               # fractional row, col


def dense(Xg, seen, *fields):
    """Each pixel of him plus the points halfway to its right / lower / diagonal neighbours (both seen): the
    photo's surface sampled finer than the grid, so the grid has no pinholes."""
    out_X, out_f = [Xg[seen]], [[f[seen] for f in fields]]
    for dy, dx in ((0, 1), (1, 0), (1, 1)):
        a = seen[:seen.shape[0] - dy, :seen.shape[1] - dx]
        b = seen[dy:, dx:]
        ok = a & b
        if dy and dx:
            ok &= seen[dy:, :seen.shape[1] - dx] & seen[:seen.shape[0] - dy, dx:]
        sl0 = (slice(0, seen.shape[0] - dy), slice(0, seen.shape[1] - dx))
        sl1 = (slice(dy, None), slice(dx, None))
        out_X.append((Xg[sl0][ok] + Xg[sl1][ok]) / 2)
        out_f.append([(f[sl0][ok].astype(float) + f[sl1][ok]) / 2 for f in fields])
    return np.concatenate(out_X), [np.concatenate([o[i] for o in out_f]) for i in range(len(fields))]


def splat(X, centre, rgb, cos):
    """One photo's points onto the grid: per cell its outermost point (seen from outside him), its colour (and any
    other per-pixel values given with it) and how head-on the photo saw it; tiny cracks (a cell with 5+ of 8 neighbours filled) closed. NaN: not seen."""
    R, C = grid_shape()
    r, row, col = to_cells(X, centre)
    cell = np.clip(row.astype(int), 0, R - 1) * C + np.clip(col.astype(int), 0, C - 1)
    order = np.lexsort((r, cell))
    cell, last = cell[order], np.r_[cell[order][1:] != cell[order][:-1], True]
    pick = order[last]
    out_r = np.full(R * C, np.nan); out_r[cell[last]] = r[pick]
    out_c = np.full((R * C, rgb.shape[1]), np.nan); out_c[cell[last]] = rgb[pick]
    out_k = np.full(R * C, np.nan); out_k[cell[last]] = cos[pick]
    out_r, out_c, out_k = out_r.reshape(R, C), out_c.reshape(R, C, -1), out_k.reshape(R, C)
    for _ in range(2):
        have = np.isfinite(out_r)
        nb = sum(np.roll(np.pad(have, ((1, 1), (0, 0)))[1 + dy:R + 1 + dy], -dx, 1)
                 for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        fill = ~have & (nb >= 5)
        if not fill.any():
            break
        for arr in (out_r, out_k):
            arr[fill] = neighbour_mean(arr)[fill]
        for ch in range(out_c.shape[-1]):
            out_c[..., ch][fill] = neighbour_mean(out_c[..., ch])[fill]
    return out_r, out_c, out_k


def neighbour_mean(a):
    R = a.shape[0]
    v = np.where(np.isfinite(a), a, 0.0); w = np.isfinite(a).astype(float)
    pv, pw = np.pad(v, ((1, 1), (0, 0))), np.pad(w, ((1, 1), (0, 0)))
    s = sum(np.roll(pv[1 + dy:R + 1 + dy], -dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
    n = sum(np.roll(pw[1 + dy:R + 1 + dy], -dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
    return s / np.maximum(n, 1)


def on_grid(model, placement, centre):
    Xg = room(model, placement)
    X, (rgb, cos) = dense(Xg, model["seen"], model.get("colour", model["rgb"]), model["cos"])
    return splat(X, centre, rgb, cos)


# ---------------------------------------------------------------------------------------------- one master
def owners(keys, r, cos):
    """Per cell the one photo that governs it: the lowest rank that sees it; a tie (same rank) goes to the one that
    sees it more head-on. -1: nobody sees it (a gap)."""
    rank = np.array([PHOTOS[k]["rank"] for k in keys], float)[:, None, None]
    score = np.where(np.isfinite(r), rank - 0.5 * np.nan_to_num(cos, nan=0.0), np.inf)
    own = np.argmin(score, 0)
    return np.where(np.isfinite(score.min(0)), own, -1)


def composite(own, r, rgb):
    R, C = own.shape
    rr = np.full((R, C), np.nan); cc = np.full((R, C, 3), np.nan)
    for k in range(r.shape[0]):
        m = own == k
        rr[m] = r[k][m]; cc[m] = rgb[k][m]
    return rr, cc


def lab(rgb):
    from skimage import color
    return color.rgb2lab(np.clip(np.nan_to_num(rgb), 0, 255).astype(np.uint8))


def seams(own, rr, cc):
    """How big the seams are: across neighbouring cells with different masters, the jump in distance (mm) and in
    colour (CIE76 dE), against the same jumps between neighbours with the same master (his surface's own slope and
    fur texture). Horizontal neighbours are compared at the same physical spacing as vertical ones."""
    L = lab(cc)
    out = {"same_master": {"mm": [], "dE": []}, "seam": {"mm": [], "dE": []}}
    pairs = []
    for dy, dx in ((1, 0), (0, 1)):
        a = (slice(0, own.shape[0] - dy), slice(None))
        b = (slice(dy, None), slice(None))
        oa, ob = own[a], np.roll(own, -dx, 1)[b]
        ra, rb = rr[a], np.roll(rr, -dx, 1)[b]
        La, Lb = L[a], np.roll(L, -dx, 1)[b]
        ok = (oa >= 0) & (ob >= 0)
        jump = np.abs(ra - rb) * 10
        if dx:                                                  # horizontal neighbours sit cos(elevation) closer
            el = np.radians(90 - (np.arange(own.shape[0]) + 0.5) * CELL_DEG)[:, None]
            ok &= np.cos(el) > 0.25
            jump = jump / np.maximum(np.cos(el), 0.25)
        dE = np.linalg.norm(La - Lb, axis=-1)
        for name, sel in (("same_master", ok & (oa == ob)), ("seam", ok & (oa != ob))):
            out[name]["mm"].append(jump[sel]); out[name]["dE"].append(dE[sel])
        pairs.append((oa[ok & (oa != ob)], ob[ok & (oa != ob)], jump[ok & (oa != ob)], dE[ok & (oa != ob)]))
    stats = {}
    for name, v in out.items():
        mm, de = np.concatenate(v["mm"]), np.concatenate(v["dE"])
        stats[name] = dict(cells=int(len(mm)), median_mm=round(float(np.median(mm)), 3) if len(mm) else None,
                           mean_mm=round(float(np.mean(mm)), 3) if len(mm) else None,
                           median_dE=round(float(np.median(de)), 2) if len(de) else None,
                           mean_dE=round(float(np.mean(de)), 2) if len(de) else None)
    return stats, pairs


# ---------------------------------------------------------------------------------------------- the master rule
# Owner, 2026-12-07: "the master is simply *how he looks* from the front ... from the right angle, it should be
# indistinguishable whether you are looking at the model or a PNG"; "It should never change a photo that is higher
# in priority, only make the one next to it conform to it"; ears and peets "an extension of this rule", and "any
# anatomy must connect to any other anatomy". So, seen from a higher photo's camera, a lower photo must stay inside
# his outline there (and, for the master, behind his surface): it may never show from there. And nothing floats.
# Measured 2026-12-03 on three shots counted as one moment; the owner said on 2026-12-15 that one of them (01_front)
# is another moment. The anchor and 18 alone: 0.1131 (tolerance 18 mm). Kept at 0.0807 until the owner says whether
# 18 is the anchor's moment (data/scene/his_variation.json, DECISIONS "The anchor and 01_front are different moments").
TOLERANCE_CM = 2 * float(np.sqrt(2) * 0.0807 * 5.765)    # twice the expected disagreement of two photos (13 mm)
JOIN_CM = TOLERANCE_CM                                    # neighbours closer than this are joined (one surface)
STEP_CM, REACH_CM = 0.05, 16.0                            # how finely and how far out the limits are traced


def camera_of(model, placement, q=None, centre=None):
    """Room points -> (u, v) in the photo's own picture (pixel (c, r) covers [c, c+1) x [r, r+1)) and depth along
    its view, by undoing its placement (and the optimizer's move q about `centre`)."""
    if model["key"] == "anchor":
        from prince.space import Camera
        meta = json.loads((ROOT / "data/scene/visible_depth_moge2.json").read_text())["placed_in_the_room"]
        cam = Camera.from_dict(meta["camera"])

        def proj(X):
            q_ = cam.to_camera(X)
            return cam.cx + cam.f * q_[:, 0] / q_[:, 2], cam.cy + cam.f * q_[:, 1] / q_[:, 2], q_[:, 2]
        return proj
    from scipy.spatial.transform import Rotation
    Minv = np.linalg.inv(placement["M"])
    K = model["K"]
    R = Rotation.from_rotvec(q[:3]).as_matrix() if q is not None else np.eye(3)
    s = np.exp(q[6]) if q is not None else 1.0
    t = q[3:6] if q is not None else np.zeros(3)
    c = np.zeros(3) if centre is None else np.asarray(centre)

    def proj(X):
        Y = c + ((X - c - t) @ R) / s                           # undo the move
        P = (Y - placement["shift"]) @ Minv.T                   # undo the placement: its own camera frame
        z = P[:, 2]
        zz = np.where(z > 1e-9, z, np.nan)
        return K[0, 0] * P[:, 0] / zz + K[0, 2], K[1, 1] * P[:, 1] / zz + K[1, 2], z
    return proj


def inside_test(model, proj, behind_surface):
    """Room points -> True where a lower photo may be: on or above the floor and, seen from this photo's camera,
    inside his outline (outside the picture: no say) and, if `behind_surface` (the master), not in front of his
    surface. The master's outline is taken 1 px in, so nothing of a lower photo lands on his edge pixels, nor behind
    a pixel that is partly the white background (its cover below 1: it would show through)."""
    mask = model["mask"]
    H, W = mask.shape
    if behind_surface:
        mask = ndi.binary_erosion(mask, iterations=1)
        if model.get("cover") is not None:
            mask = mask & (model["cover"] >= 1.0)
        Z = np.where(model["seen"], model["P"][..., 2], np.nan)
        scale = json.loads((ROOT / "data/scene/visible_depth_moge2.json").read_text())["placed_in_the_room"]["scale"]
        Z = Z * scale                                           # cm along the master's view

    def test(X):
        u, v, z = proj(X)
        ok = X[:, 1] >= 0.0
        fin = np.isfinite(u) & np.isfinite(v) & (z > 0)
        ui = np.floor(np.nan_to_num(u, nan=-1)).astype(int); vi = np.floor(np.nan_to_num(v, nan=-1)).astype(int)
        inframe = fin & (ui >= 0) & (ui < W) & (vi >= 0) & (vi < H)
        uc, vc = np.clip(ui, 0, W - 1), np.clip(vi, 0, H - 1)
        if behind_surface:                                      # the master: everything of him is in its picture
            ok &= inframe & mask[vc, uc] & (z >= np.nan_to_num(Z[vc, uc], nan=np.inf))
        else:
            ok &= ~inframe | mask[vc, uc]
        return ok
    return test


def limit_grid(test, centre, chunk=8000):
    """For every grid direction from the box centre: how far out a lower photo may reach (cm): the last point, going
    out from the centre in 0.5 mm steps, before `test` first fails."""
    D = cell_dirs().reshape(-1, 3)
    ts = np.arange(STEP_CM, REACH_CM + STEP_CM / 2, STEP_CM)
    out = np.empty(len(D))
    for a in range(0, len(D), chunk):
        d = D[a:a + chunk]
        X = (np.asarray(centre)[None, None, :] + d[:, None, :] * ts[None, :, None]).reshape(-1, 3)
        ok = test(X).reshape(len(d), len(ts))
        first_bad = np.where((~ok).any(1), np.argmax(~ok, 1), len(ts))
        out[a:a + chunk] = np.where(first_bad > 0, ts[np.maximum(first_bad - 1, 0)], 0.0)
    return out.reshape(grid_shape())


def conform(r, limit, tol=TOLERANCE_CM):
    """A lower photo's distances conformed to the limit the photos above it set: a little beyond it (within the
    tolerance) is pulled in onto it; further beyond is not him as the higher photo sees him (another pose, an ear
    held differently): left out. Returns the new distances, and where it pulled and where it left out."""
    over = r - limit
    pull = np.isfinite(over) & (over > 0) & (over <= tol)
    drop = np.isfinite(over) & (over > tol)
    out = r.copy()
    out[pull] = limit[pull]
    out[drop] = np.nan
    return out, pull, drop


def floating(own, rr, join=JOIN_CM):
    """Cells of him that float: not joined, neighbour to neighbour (no step bigger than `join`), to the master's
    cells. Every part of him must connect to the rest (owner, 2026-12-07)."""
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    R, C = own.shape
    have = (own >= 0) & np.isfinite(rr)
    idx = np.arange(R * C).reshape(R, C)
    rows, cols = [], []
    for dy, dx in ((1, 0), (0, 1)):
        a = (slice(0, R - dy), slice(None))
        b = (slice(dy, None), slice(None))
        ha, hb = have[a], np.roll(have, -dx, 1)[b]
        ra, rb = rr[a], np.roll(rr, -dx, 1)[b]
        e = ha & hb & (np.abs(ra - rb) <= join)
        rows.append(idx[a][e]); cols.append(np.roll(idx, -dx, 1)[b][e])
    rows, cols = np.concatenate(rows), np.concatenate(cols)
    g = sparse.coo_matrix((np.ones(len(rows), bool), (rows, cols)), shape=(R * C, R * C))
    _, lab = connected_components(g, directed=False)
    lab = lab.reshape(R, C)
    keep = np.unique(lab[have & (own == 0)])
    return have & ~np.isin(lab, keep)


def floating_points(X_master, X_lower, voxel_cm=0.1):
    """The final test of "any anatomy must connect to any other anatomy" (owner, 2026-12-07), in 3D: every point in
    1 mm voxels; voxels touching (26 neighbours) are one piece. A lower photo's point in a piece holding none of the
    master's points floats. (The grid test joins neighbouring cells up to 13 mm apart in distance: the first run left
    35 specks of 1-107 points that touched nothing.)"""
    X = np.concatenate([X_master, X_lower])
    lo = (np.floor(X.min(0) / voxel_cm) - 1) * voxel_cm         # voxels fixed in the room: the same answer every time
    ijk = np.floor((X - lo) / voxel_cm + 1e-9).astype(int)
    occ = np.zeros(ijk.max(0) + 2, bool)
    occ[tuple(ijk.T)] = True
    lab, _ = ndi.label(occ, structure=np.ones((3, 3, 3)))
    pl = lab[tuple(ijk.T)]
    keep = np.unique(pl[:len(X_master)])
    return ~np.isin(pl[len(X_master):], keep)


def master_check(anchor, cam_proj, lower_X, lower_rgb, master_X=None):
    """The owner's check: the model seen from the master's own camera, every point drawn nearest-first, against the
    master photo, pixel by pixel. The master's points carry his hair's colour and how much of each pixel is him
    (its cover): the nearest point is laid over whatever is behind it, or the white background. Returns the picture,
    and where it differs inside / shows outside his outline."""
    H, W = anchor["mask"].shape
    master_X = room_points_of(anchor) if master_X is None else master_X
    seen = anchor["seen"]
    lower_X = lower_X.reshape(-1, 3)
    X = np.concatenate([lower_X, master_X])                                      # the master last: on a tie, on top
    col = np.concatenate([lower_rgb.reshape(-1, 3).astype(float),
                          np.asarray(anchor.get("colour", anchor["rgb"]), float)[seen]])
    cov = None if anchor.get("cover") is None else np.r_[np.ones(len(lower_X)), anchor["cover"][seen]]
    img, hit = draw(cam_proj, H, W, X, col, cov)
    photo = anchor["rgb"].astype(float)
    m = anchor["mask"]
    diff = np.abs(img - photo).max(-1)
    return img.astype(np.uint8), dict(
        his_pixels=int(m.sum()),
        identical_pixels=int(((diff == 0) & m & hit).sum()),
        differing_pixels=int(((diff > 0) & m).sum()),
        largest_difference=float(diff[m].max()),
        model_showing_outside_his_outline=int((hit & ~m).sum()),
        his_pixels_left_empty=int((m & ~hit).sum()))


def draw(proj, H, W, X, col, cover=None):
    """Points drawn into a camera's picture, one pixel each, nearest on top; at equal depth, the later point in the
    list. With `cover` (how much of its pixel each point is, 0-1), the nearest point is laid over the next one behind
    it, or over white (the cut-out's background) if there is none, in linear light."""
    u, v, z = proj(X)
    ui = np.floor(np.nan_to_num(u, nan=-1)).astype(int); vi = np.floor(np.nan_to_num(v, nan=-1)).astype(int)
    ok = np.flatnonzero((ui >= 0) & (ui < W) & (vi >= 0) & (vi < H) & (z > 0))
    pix = vi[ok] * W + ui[ok]
    order = np.lexsort((-ok, z[ok], pix))                       # per pixel: nearest first; a tie: the later point
    pix, idx = pix[order], ok[order]
    first = np.r_[True, pix[1:] != pix[:-1]]
    img = np.zeros((H * W, 3)); hit = np.zeros(H * W, bool)
    img[pix[first]] = col[idx[first]]
    hit[pix[first]] = True
    if cover is not None:
        import light
        second = np.r_[False, first[:-1]] & ~first
        back = np.full((H * W, 3), 255.0)
        back[pix[second]] = col[idx[second]]
        c = np.ones(H * W); c[pix[first]] = cover[idx[first]]
        part = hit & (c < 1.0)
        img[part] = light.to_srgb(c[part, None] * light.to_linear(img[part]) +
                                  (1.0 - c[part, None]) * light.to_linear(back[part]))
    return np.clip(np.rint(img), 0, 255).astype(np.uint8).reshape(H, W, 3), hit.reshape(H, W)


_ROOM_POINTS = {}


def room_points_of(anchor):
    """The master's own pixels in the room (its approved placement), every pixel of him."""
    key = id(anchor)
    if key not in _ROOM_POINTS:
        _ROOM_POINTS[key] = room(anchor, anchor_placement(anchor))[anchor["seen"]]
    return _ROOM_POINTS[key]


# ---------------------------------------------------------------------------------------------- run
def build(keys=None):
    keys = list(keys or PHOTOS)
    box = his_box()
    centre = np.asarray(box["centre_cm"])
    R, C = grid_shape()
    r = np.full((len(keys), R, C), np.nan, np.float32)
    rgb = np.full((len(keys), R, C, 3), np.nan, np.float32)
    cos = np.full((len(keys), R, C), np.nan, np.float32)
    placements, models = {}, {}
    for i, k in enumerate(keys):
        model = load(k)
        pl = place(model, box)
        r[i], rgb[i], cos[i] = on_grid(model, pl, centre)
        placements[k] = pl
        models[k] = dict(seen_pixels=int(model["seen"].sum()), his_pixels=int(model["mask"].sum()))
        print(f"  {k}: {models[k]['seen_pixels']} pixels seen, on {int(np.isfinite(r[i]).sum())} grid cells", flush=True)
    return dict(keys=keys, box=box, r=r, rgb=rgb, cos=cos, placements=placements, models=models)


def main(argv) -> int:
    OUT.mkdir(parents=True, exist_ok=True); IMG.mkdir(parents=True, exist_ok=True)
    g = build()
    keys = g["keys"]
    own = owners(keys, g["r"], g["cos"])
    rr, cc = composite(own, g["r"], g["rgb"])
    stats, _ = seams(own, rr, cc)
    np.savez_compressed(CACHE / "overlay.npz", keys=np.array(keys), r=g["r"], rgb=g["rgb"], cos=g["cos"],
                        own=own, centre=np.asarray(g["box"]["centre_cm"]))
    area = np.cos(np.radians(90 - (np.arange(own.shape[0]) + 0.5) * CELL_DEG))[:, None] * np.ones_like(own)
    tot = area.sum()
    doc = dict(
        about="Every angle of him as a pixel model, overlaid in one box, one master per point (owner's method, "
              "2026-12-04; docs/MORE_PHOTOS.md §0). Rough placement: nothing aligned yet (the seam optimizer is next).",
        status="first pass, not yet verified",
        photos_used={k: PHOTOS[k]["path"] for k in keys}, held_out=HELD_OUT,
        box=g["box"],
        grid=dict(cell_deg=CELL_DEG, centre="the box centre", rows="straight up to straight down",
                  columns="behind him (-180), his right (-90), his front (0), his left (+90)"),
        placements={k: dict(rank_deg=PHOTOS[k]["rank"], labelled_view=dict(yaw_deg=PHOTOS[k]["yaw"], pitch_deg=PHOTOS[k]["pitch"]),
                            note=PHOTOS[k].get("note"),
                            scales={a: round(float(v), 5) for a, v in p["scales"].items()},
                            aim_off_picture_centre_deg=None if p["aim_off_picture_centre_deg"] is None
                            else round(p["aim_off_picture_centre_deg"], 2), **g["models"][k])
                    for k, p in g["placements"].items()},
        ownership={k: dict(share_of_his_surface=round(float(area[own == i].sum() / tot), 4),
                           sees=round(float(area[np.isfinite(g["r"][i])].sum() / tot), 4))
                   for i, k in enumerate(keys)},
        gaps=dict(share_of_directions_nobody_sees=round(float(area[own < 0].sum() / tot), 4)),
        seams=stats)
    (OUT / "overlay.json").write_text(json.dumps(doc, indent=1))
    pictures(g, own, rr, cc)
    print(json.dumps({k: doc[k] for k in ("box", "ownership", "gaps", "seams")}, indent=1))
    return 0


# ---------------------------------------------------------------------------------------------- pictures
def view_render(points, colours, view, px_per_cm=24, size_cm=26, centre=None, splat=None):
    """Orthographic picture of points (N, 3) from a room direction, nearest point wins. Each point is drawn as a
    square about one grid cell wide (2 px at 24 px/cm), so the far side never shows through gaps."""
    right, up, fwd = view_axes(**view)
    c = np.asarray(centre)
    u = (points - c) @ right; v = (points - c) @ up; d = (points - c) @ fwd
    n = int(size_cm * px_per_cm)
    x = np.floor(n / 2 + u * px_per_cm).astype(int); y = np.floor(n / 2 - v * px_per_cm).astype(int)
    k = splat or max(2, int(np.ceil(px_per_cm / 12)))
    img = np.full((n, n, 3), 255, np.uint8)
    offs = [(dy, dx) for dy in range(k) for dx in range(k)]
    xx = np.concatenate([x + dx - k // 2 for dy, dx in offs])
    yy = np.concatenate([y + dy - k // 2 for dy, dx in offs])
    dd, cc = np.tile(d, len(offs)), np.tile(colours, (len(offs), 1))
    order = np.argsort(-dd, kind="stable")                       # far first, near last overwrites
    xx, yy, cc = xx[order], yy[order], cc[order]
    ok = (xx >= 0) & (xx < n) & (yy >= 0) & (yy < n)
    img[yy[ok], xx[ok]] = cc[ok]
    return img


VIEWS = {"front": dict(yaw=0), "his left": dict(yaw=90), "back": dict(yaw=180), "his right": dict(yaw=-90),
         "top": dict(pitch=90, up=(0, 0, -1)), "underneath": dict(pitch=-90, up=(0, 0, 1))}


def pictures(g, own, rr, cc):
    from PIL import ImageDraw
    keys = g["keys"]; centre = np.asarray(g["box"]["centre_cm"])
    D = cell_dirs()
    have = own >= 0
    pts = centre + rr[have][:, None] * D[have]
    col = np.clip(cc[have], 0, 255).astype(np.uint8)
    pal = np.array([COLOURS[k] for k in keys], np.uint8)
    owncol = pal[own[have]]
    sheet_rows = []
    for colours in (col, owncol):
        tiles = []
        for name, v in VIEWS.items():
            im = Image.fromarray(view_render(pts, colours, v, centre=centre)).resize((390, 390), Image.LANCZOS)
            ImageDraw.Draw(im).text((6, 4), name, fill=(0, 0, 0))
            tiles.append(im)
        row = Image.new("RGB", (6 * 394, 394), "white")
        for i, t in enumerate(tiles):
            row.paste(t, (i * 394, 0))
        sheet_rows.append(row)
    legend = Image.new("RGB", (6 * 394, 26), "white"); dr = ImageDraw.Draw(legend)
    for i, k in enumerate(keys):
        dr.rectangle([8 + i * 150, 6, 22 + i * 150, 20], fill=COLOURS[k]); dr.text((28 + i * 150, 7), k, fill=(0, 0, 0))
    sheet = Image.new("RGB", (6 * 394, 2 * 394 + 26), "white")
    sheet.paste(sheet_rows[0], (0, 0)); sheet.paste(sheet_rows[1], (0, 394)); sheet.paste(legend, (0, 788))
    sheet.save(IMG / "overlay_views.png")
    # the grid itself: colour and masters (equirectangular: up at the top, his front in the middle)
    canvas = np.full(own.shape + (3,), 255, np.uint8)
    canvas[have] = col
    masters = np.full(own.shape + (3,), 40, np.uint8); masters[have] = owncol
    Image.fromarray(np.vstack([canvas, masters])).resize((own.shape[1] // 2, own.shape[0])).save(IMG / "overlay_grid.png")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
