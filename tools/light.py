"""The light step: the Fullbright Bnuy (docs/LIGHT_PLAN.md, owner 2026-12-08).

L0, for the owner, before any light is fitted:
  * his ELEMENTS on the anchor, pixel by pixel: his fur, what is not touched (his eyes and their shine, his dark eye
    rings and lashes, nose, mouth, ear insides), whiskers and wisps (weight 0), the edge (part background), his
    body's own form (the neck seam and the fold: kept, never taken out as light), and anything flagged for review;
  * his FLAT TEXTURE MAP: his whole surface unwrapped like a map of the world, plus his top and underneath as round
    maps (unstretched), each element marked;
  * his SECTIONS, each shown close up and in context;
  * his WHITE: measured from his most directly lit normal fur (never assumed pure white).

Owner, 2026-12-08: "for his little eye rings, nose, mouth, and ear insides, just don't touch those ... Change the
fur around his eyes and mouth, but not his eye rings or the inside of his mouth"; his peets: "that is still fur";
eye shine: "treat anything like that as something not to change"; the neck seam: "That isn't something to change,
since it is a part of his body"; "this entire thing needs to operate on an entirely case by case basis".

Usage: python tools/light.py l0  -> data/scene/light/l0.json, docs/images/light/l0_*.png
       python tools/light.py spots  -> the spot-by-spot review sheet (docs/images/review/), from the caches
       python tools/light.py ears   -> his ears' spot-by-spot review sheet (docs/images/review/), from the caches
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import visible_depth as vd  # noqa: E402
import ear_lines  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/scene/light"
IMG = ROOT / "docs/images/light"
CACHE = ROOT / ".cache"
ANCHOR = ROOT / "data/photos/anchor_front.webp"

# ---------------------------------------------------------------------------------------------- his elements
FUR, EYE, SHINE, RING, NOSE, MOUTH, EAR_INSIDE, STRAND, EDGE, FORM, FLAG_DARK, FLAG_BRIGHT, FLAG_COLOUR, HOCK, \
    NOSE_FUR, EYE_AND_RING, EAR_MARK, EAR_FUR = range(1, 19)
NAMES = {FUR: "his fur", EYE: "eye (not touched)", SHINE: "eye shine (not touched)",
         RING: "eye ring and lashes (not touched)", NOSE: "nose (not touched)", MOUTH: "mouth (not touched)",
         EAR_INSIDE: "ear inside (not touched)", STRAND: "whisker or wisp (weight 0, added last)",
         EDGE: "edge: part background (left out until the edge step)",
         FORM: "his form: the neck seam and fold, where measured darker (kept, not light)",
         FLAG_DARK: "flagged: darker than the fur around it", FLAG_BRIGHT: "flagged: brighter than the fur around it",
         FLAG_COLOUR: "flagged: colour unlike his fur",
         HOCK: "dark marks on his peets, probably his hocks (not touched)",
         NOSE_FUR: "pink fur around his nose (fur: light out, its pink always kept)",
         EYE_AND_RING: "eye with its shine, eye ring and lashes together (not touched; not split in this photo)",
         EAR_MARK: "his ears' darker grey-brown marking (not touched; like his eye marks)",
         EAR_FUR: "his ears' fur (fur: light out, its own colour kept; owner 2026-12-10)"}
NOT_TOUCHED = (EYE, SHINE, RING, NOSE, MOUTH, EAR_INSIDE, HOCK, EYE_AND_RING, EAR_MARK)
TINT = {FUR: None, EYE: (40, 90, 255), SHINE: (0, 230, 255), RING: (150, 40, 220), NOSE: (255, 60, 160),
        MOUTH: (255, 140, 0), EAR_INSIDE: (255, 0, 255), STRAND: (0, 200, 60), EDGE: (120, 120, 120),
        FORM: (240, 210, 0), FLAG_DARK: (220, 0, 0), FLAG_BRIGHT: (0, 0, 0), FLAG_COLOUR: (130, 70, 0),
        HOCK: (0, 150, 150), NOSE_FUR: (255, 175, 205), EYE_AND_RING: (95, 65, 255), EAR_MARK: (170, 85, 0),
        EAR_FUR: (230, 150, 60)}
OWN_COLOUR = (NOSE_FUR, EAR_FUR)    # fur whose light comes out but whose own colour is kept: never his white

EDGE_PX = vd.EDGE_INSET_PX          # his outermost 4 px blend into the removed background
EYE_GROW_PX = 2                     # each named part grown by this much (its soft, anti-aliased edge)
RING_DARK, RING_CORE = 130, 70      # the precision-protocol eye-mark rule (METHOD §3, tools/body_outline.py)
EYE_BOXES = {"his right eye": (270, 340, 380, 500), "his left eye": (670, 330, 790, 490)}
SHINE_L = 50.0                      # inside his eye, brighter than this (L*) is shine, not eye
NOSE_RADIUS_PX = 70                 # his nose is within this of the middle of its Y
NOSE_LINE_A, NOSE_LINE_DARK = 9.0, 6.0   # the pink lines of his Y: pinker than 9 (a*) and 6 darker (L*) than around
NOSE_CORE_A = 11.5                  # the pinkest middle of his Y; the fine fur around his nose is a* 6-8 (measured)
LASH_PX = 30                        # dark hairs within this of his eye are his lashes (part of his eye ring)
EYE_RIM_PX = 6                      # bright pixels within this of his eye: the wet rim's shine
MOUTH_DARK = 8.0                    # this much darker (L*) than the fur around it, along his mouth, is his mouth
EAR_CORE_A = 10.0                   # skin showing inside an ear: its core pinker (a*, smoothed 3 px) than this. Ears
#                                   showing no skin never are (measured: anchor 4.4, 09 5.6, the backs in 05 8.9);
#                                   every ear showing skin is (03 16.2, 07 15.3, 04 13.0, 06 11.8, 08 10.8). Its edge is
#                                   half way to the ear fur around it; hairs over it, brighter than half way between
#                                   the skin's and the fur's lightness, stay fur ("the actual furry bits of his ears
#                                   are still furs"). His ear's skin is thin and his fur there wispy (owner,
#                                   2026-12-09), so near its edges fine hairs and skin mix.
EAR_FUR_AWAY_PX = 20                # "the ear fur around it": a ring from this far from its core...
EAR_FUR_RING_PX = 20                # ...this wide (lesson 46: measured around the skin, never over a search box)
EAR_REACH_PX = 40                   # its soft edge (half way to that fur) within this of its core
EAR_CORE_MIN_PX = 10                # a core smaller than this is not skin showing
EAR_SKIN_MIN_PX = 15                # a piece of skin this big is decided on its own (tools/light_spots.py)
EAR_MARK_SMOOTH_PX = 1.5            # his ears' darker zones: looked for in lightness smoothed this much, so a zone
#                                   of darker hairs counts as one; then the peets' half-way rule (dark_marks)
STRAND_MIN_RADIUS_PX = 1.0          # a traced whisker or wisp, at least this half-width
FORM_LINES = {"head_line": (-90, 40), "fold_line": (-40, 40)}   # how far across each approved line to look for
#                                   its darker seam (px; minus is up, toward his head and mouth)
FORM_SMOOTH_PX = 3.0                # L* lightly smoothed first (single hairs are 1-3 px wide)
FORM_ALONG_PX = 31                  # a seam's depth and edges: a running median over this much of the line
FORM_CUT_PX = 20                    # a profile that ends this close to his mouth or nose has run into it
FORM_CHANCE_PCT = 95                # a seam counts where deeper than this percentile of the valleys plain fur
#                                   gives by chance (measured each run, random profiles away from both lines)
LOCAL_PX = 31                       # "the fur around it": a median over this window
FLAG_DARK_L, FLAG_BRIGHT_L = 14.0, 12.0   # flagged when this much darker / brighter than the fur around it
FLAG_C = 9.0                        # flagged when this much more colourful (C*) than his fur anywhere
HOCK_DARK = 10.0                    # a mark on his peets: its core this much darker (L*) than the fur around it,
HOCK_INSIDE_PX = 12                 # at least this far inside the peet (darker bits at a peet's edge are shade
HOCK_MIN_PX = 10                    # where it meets his body or the underfluff), and at least this big
GAP_BG_FROM_PX, GAP_BG_TO_PX = 10, 30   # the background next to him: this far outside his outline
GAP_DARK_BG_L = 30.0                # only where that background is dark (its median L* below this) can it be told apart
GAP_DEPTH_PX = 25                   # a gap in his fur the background shows through: within this of his outline
GAP_MIN_PX = 15                     # smaller gaps on his furry sides are not listed one by one (on his eyes, ears
#                                     and peets every gap is listed, whatever its size)
HOCK_REACH_PX = 20                  # its soft edge (half way to the fur around it) within this of its core
NOSE_FUR_FAR_PX = 150               # "his fur's usual pink": head fur at least this far from his nose
NOSE_FUR_PCT = 99.9                 # pinker than this percentile of it (a*, measured 4.8) is his nose's pink fur
NOSE_FUR_PX = NOSE_FUR_FAR_PX      # within this of the middle of his nose (where "far" starts: no cut inside)


def lab(rgb):
    from skimage import color
    return color.rgb2lab(np.asarray(rgb, float) / 255.0)


def polygon_mask(H, W, poly):
    from matplotlib.path import Path as MP
    poly = np.asarray(poly, float)
    x0, y0 = np.floor(poly.min(0)).astype(int) - 1
    x1, y1 = np.ceil(poly.max(0)).astype(int) + 2
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, W), min(y1, H)
    yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
    m = np.zeros((H, W), bool)
    m[y0:y1, x0:x1] = MP(poly).contains_points(np.c_[xx.ravel(), yy.ravel()]).reshape(yy.shape)
    return m


def strand_mask(H, W):
    """Every traced whisker, eyebrow whisker and wisp (not the 'not a hair' blobs), drawn at its own width."""
    img = Image.new("L", (W * 4, H * 4), 0)
    dr = ImageDraw.Draw(img)

    def line(pts, half):
        pts = np.asarray(pts, float)
        if len(pts) < 2:
            return
        w = max(1, int(round(2 * half * 4)))
        dr.line([tuple(p) for p in (pts * 4)], fill=255, width=w, joint="curve")

    w = json.loads((ROOT / "data/strands/whiskers_full.json").read_text())
    for s in w["whiskers"] + w["eyebrow_whiskers"]:
        cl = s["centreline"]
        line(json.loads(cl) if isinstance(cl, str) else cl, 1.5)
    ws = json.loads((ROOT / "data/strands/wisps.json").read_text())
    for s in ws["strands"]:
        if s["class"] == "not a hair (blob)":
            continue
        cl = s["centreline"]
        cl = json.loads(cl) if isinstance(cl, str) else cl
        sig = s.get("median_sigma_px")
        sig = float(sig) if sig not in (None, "None") else 0.8
        line(cl, max(STRAND_MIN_RADIUS_PX, 1.5 * sig))
    big = np.asarray(img) > 0
    return big.reshape(H, 4, W, 4).any((1, 3))


def regions():
    """The owner-approved parts of the anchor (head, intermediate bnuy, undercarriage, ears, peets, underfluff):
    rebuilt from the approved lines exactly as tools/body_parts.py does (cached)."""
    path = CACHE / "anchor_regions.npy"
    if path.exists():
        return np.load(path)
    import body_parts as bp
    import face_whiskers as fw
    F = fw.Face()
    a = json.loads(bp.APPROVED_LINES.read_text())
    reg = bp.regions(F, np.array(a["head_line"]["sampled_curve"]), np.array(a["fold_line"]["sampled_curve"]))
    np.save(path, reg)
    return reg


REGION_NAMES = {1: "head", 2: "intermediate bnuy", 3: "undercarriage", 5: "ears", 6: "cream peet (his right)",
                7: "underfluff tuft", 8: "grey peet (his left)"}


def local_median(L, him, size=LOCAL_PX):
    """The fur around each pixel: the median of his own pixels in a window (outside him does not count)."""
    v = np.where(him, L, np.nan)
    small = v[::2, ::2]
    from scipy.ndimage import generic_filter  # noqa: F401  (kept simple: nan-median on a half-size grid)
    pad = size // 4
    H2, W2 = small.shape
    out = np.full_like(small, np.nan)
    P = np.pad(small, pad, constant_values=np.nan)
    stack = np.stack([P[dy:dy + H2, dx:dx + W2] for dy in range(0, 2 * pad + 1, 2)
                      for dx in range(0, 2 * pad + 1, 2)], 0)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            out = np.nanmedian(stack, 0)
    up = np.repeat(np.repeat(out, 2, 0), 2, 1)[:L.shape[0], :L.shape[1]]
    return np.where(np.isfinite(up), up, L)


def smooth_inside(v, ok, sigma):
    """A Gaussian blur of v that uses only the pixels where ok (normalised), so nothing outside leaks in."""
    w = ndi.gaussian_filter(ok.astype(float), sigma)
    return ndi.gaussian_filter(np.where(ok, v, 0.0), sigma) / np.maximum(w, 1e-6)


def sample(img, X):
    """img at points X (n..., 2) in photo coordinates (pixel (c, r) covers [c, c+1): centres at c+0.5)."""
    return ndi.map_coordinates(img, [X[..., 1] - 0.5, X[..., 0] - 0.5], order=1, mode="nearest")


def at_pixel(m, X):
    """The pixel each point X (n..., 2) falls in (pixel (c, r) covers [c, c+1)), looked up in m (False outside)."""
    c, r = np.floor(X[..., 0]).astype(int), np.floor(X[..., 1]).astype(int)
    g = (c >= 0) & (c < m.shape[1]) & (r >= 0) & (r < m.shape[0])
    out = np.zeros(c.shape, bool)
    out[g] = m[r[g], c[g]]
    return out


def valley(p, off, cut=None):
    """The darkest point of a profile and the dark valley around it: (depth, from, to).
    The depth is measured against the lower of the brightest points either side; the valley's edges are where it
    is half that deep (where a soft, anti-aliased dark feature's edge sits). A side that runs into one of his
    not-touched parts (cut: his mouth, nose, eyes) is not counted, so the shade right under his mouth is measured
    against the fur below it; a profile that only gets darker toward one end has no valley (depth 0)."""
    n = len(p)
    fin = np.isfinite(p)
    if not fin.any():
        return 0.0, np.nan, np.nan
    runs, _ = ndi.label(fin)                                        # unbroken stretches of his fur
    k0 = int(np.argmin(np.abs(off)))                                # the stretch the line itself crosses
    r = runs[k0] if fin[k0] else np.bincount(runs[runs > 0]).argmax()
    idx = np.nonzero(runs == r)[0]
    a0, b0 = int(idx[0]), int(idx[-1])
    j = a0 + int(np.argmin(p[a0:b0 + 1]))

    def shoulder(lo, hi, beyond):
        if cut is not None and cut[min(max(beyond, 0), n - 1)]:   # (past the window: its end sample)
            return None                                             # runs into a not-touched part: not counted
        return float(p[lo:hi].max()) if hi > lo else np.nan

    sides = [v for v in (shoulder(a0, j, a0 - 1), shoulder(j + 1, b0 + 1, b0 + 1)) if v is not None]
    if not sides or not np.isfinite(sides).all():
        return 0.0, float(off[j]), float(off[j])
    sh = min(sides)
    thr = (p[j] + sh) / 2
    a = j
    while a > a0 and p[a - 1] < thr:
        a -= 1
    b = j
    while b < b0 and p[b + 1] < thr:
        b += 1
    return float(sh - p[j]), float(off[a]), float(off[b])


def chance_valleys(Ls, ok, plain, curves, n=3000, seed=0):
    """How deep a 'seam' plain fur gives by chance: valleys along random straight profiles (80 px long, random
    direction) centred on plain fur at least 80 px from both approved lines."""
    from scipy.spatial import cKDTree
    yy, xx = np.nonzero(plain)
    d, _ = cKDTree(np.vstack(curves)).query(np.c_[xx + 0.5, yy + 0.5])
    far = np.nonzero(d > 80)[0]
    rng = np.random.default_rng(seed)
    off = np.arange(-40, 40.01, 0.5)
    deps = []
    for i in rng.choice(far, min(n, len(far)), replace=False):
        th = rng.uniform(0, np.pi)
        X = np.array([xx[i] + 0.5, yy[i] + 0.5]) + off[:, None] * [np.cos(th), np.sin(th)]
        if not at_pixel(ok, X).all():
            continue
        deps.append(valley(sample(Ls, X), off)[0])
    return np.array(deps)


def form_seams(L, ok, plain, lines, cut):
    """His body's own form along the approved head line (the neck seam, where his neck rotates) and fold line:
    the darker seam measured across each line, kept where it is deeper than plain fur gives by chance.
    Owner, 2026-12-08: 'that little darker greyish seam? that's where his neck rotates. That isn't something to
    change, since it is a part of his body.'"""
    H, W = L.shape
    Ls = smooth_inside(L, ok, FORM_SMOOTH_PX)
    curves = [np.array(lines[n]["sampled_curve"], float) for n in FORM_LINES]
    chance = chance_valleys(Ls, ok, plain, curves)
    floor = float(np.percentile(chance, FORM_CHANCE_PCT))
    near_cut = ndi.distance_transform_edt(~cut) <= FORM_CUT_PX
    mask = np.zeros((H, W), bool)
    report = dict(chance_valley_depth_L=dict(profiles=int(len(chance)), median=round(float(np.median(chance)), 2),
                                             **{f"p{q}": round(float(np.percentile(chance, q)), 2)
                                                for q in (90, 95, 99)}),
                  counts_when_deeper_than_L=round(floor, 2))
    for name, (lo, hi) in FORM_LINES.items():
        P = np.array(lines[name]["sampled_curve"], float)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        t = np.arange(0, s[-1], 1.0)
        Q = np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]
        T = np.gradient(ndi.gaussian_filter1d(Q, 5, axis=0), axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        N = np.c_[-T[:, 1], T[:, 0]]
        if N[len(N) // 2, 1] < 0:
            N = -N                                                  # plus is down, toward his undercarriage
        off = np.arange(lo, hi + 0.01, 0.5)
        X = Q[:, None, :] + off[None, :, None] * N[:, None, :]
        pr = sample(Ls, X)
        pr[~at_pixel(ok, X)] = np.nan
        C = at_pixel(near_cut, X)
        V = np.array([valley(pr[i], off, C[i]) for i in range(len(Q))])
        sm = np.stack([ndi.median_filter(np.nan_to_num(V[:, k], nan=0.0 if k == 0 else np.nanmedian(V[:, k])),
                                         FORM_ALONG_PX, mode="nearest") for k in range(3)], 1)
        keep = sm[:, 0] > floor
        for i in np.nonzero(keep)[0]:
            o = np.arange(sm[i, 1], sm[i, 2] + 0.01, 0.5)
            pts = Q[i] + o[:, None] * N[i]
            c, r = np.floor(pts[:, 0]).astype(int), np.floor(pts[:, 1]).astype(int)
            g = (c >= 0) & (c < W) & (r >= 0) & (r < H)
            mask[r[g], c[g]] = True
        parts = []
        for sl in np.array_split(np.arange(len(Q)), 8):
            parts.append(dict(around_px=[round(float(Q[sl, 0].mean())), round(float(Q[sl, 1].mean()))],
                              depth_L=round(float(np.median(sm[sl, 0])), 1),
                              across_px=[round(float(np.median(sm[sl, 1])), 1), round(float(np.median(sm[sl, 2])), 1)],
                              kept_share=round(float(keep[sl].mean()), 2)))
        report[name] = dict(length_px=int(len(Q)), kept_share=round(float(keep.mean()), 3), by_eighth=parts)
    mask = ndi.binary_closing(mask, structure=np.ones((3, 3)), iterations=2) & ok
    return mask, report


# ---------------------------------------------------------------------------------------------- shared rules
def dark_marks(L, Lm, region, inside_px=HOCK_INSIDE_PX):
    """His peets' dark marks (the hock rule): compact cores well inside the region, HOCK_DARK darker than the fur
    around them, each one's edge half way between its core and that fur. Returns the marks and one dict per mark."""
    inside = ndi.distance_transform_edt(region)
    core_k = region & (L < Lm - HOCK_DARK) & (inside >= inside_px)
    lab_k, n_k = ndi.label(core_k, structure=np.ones((3, 3), int))
    size_k = ndi.sum(core_k, lab_k, range(1, n_k + 1))
    marks = np.zeros(L.shape, bool)
    found, cores, dist = [], [], []
    for i in np.nonzero(size_k >= HOCK_MIN_PX)[0] + 1:
        c = lab_k == i
        level = float(np.median(L[c]))
        dc = ndi.distance_transform_edt(~c)
        near = dc <= HOCK_REACH_PX
        half = region & near & ((L < (level + Lm) / 2) | c)
        lab_h, _ = ndi.label(half, structure=np.ones((3, 3), int))
        k = np.unique(lab_h[c]); k = k[k > 0]
        mk = np.isin(lab_h, k)
        marks |= mk
        cores.append(c); dist.append(dc)
        found.append(dict(core_px=int(c.sum()), core_L=round(level, 1), _mask=mk))
    # where two marks' soft edges reach over each other (e.g. along a dark fringe), each pixel belongs to the mark
    # whose core is nearest: a spot is only its own pixels, so no spot's decision silently covers another's
    if len(found) > 1:
        nearest = np.argmin(np.stack([np.where(d["_mask"], dc, np.inf) for d, dc in zip(found, dist)]), axis=0)
        for j, d in enumerate(found):                                  # (among the marks that reach that pixel)
            d["_mask"] = d["_mask"] & ((nearest == j) | cores[j])
    for d in found:
        ys_, xs_ = np.nonzero(d["_mask"])
        d.update(at_px=[round(float(xs_.mean()) + 0.5, 1), round(float(ys_.mean()) + 0.5, 1)],
                 px_before_growing=int(d["_mask"].sum()))
    return marks, found


def ear_skin(a_s, L, region, inner, him, white_a=None):
    """Skin showing inside an ear (see EAR_CORE_A): the pinkest core (whole, wherever it found in region reaches),
    its edge half way to the ear fur around it (a ring around the core, not the search box: lesson 46), within
    EAR_REACH_PX of the core; the brighter hairs over it left as fur. That ear fur is itself a little pink where his
    thin skin glows through it, so given his white fur's a* (white_a), the faint pink beside the skin (at least half
    way from his white fur to the skin, joined to the skin) is returned too, as candidates to decide one by one.
    Returns the skin, the faint pink beside it, and what was measured (with "_hairs": the hairs over it, a mask, to
    pop before saving)."""
    pinkest = him & (a_s >= EAR_CORE_A)
    lab_c, _ = ndi.label(pinkest, structure=np.ones((3, 3), int))
    k = np.unique(lab_c[region & pinkest]); k = k[k > 0]
    core = np.isin(lab_c, k)
    if core.sum() < EAR_CORE_MIN_PX:
        return np.zeros(L.shape, bool), np.zeros(L.shape, bool), dict(
            skin_px=0, pinkest_a=round(float(a_s[region].max()), 2) if region.any() else None)
    dc = ndi.distance_transform_edt(~core)
    away = him & (dc > EAR_FUR_AWAY_PX) & (dc <= EAR_FUR_AWAY_PX + EAR_FUR_RING_PX) & (inner > EDGE_PX + 2)
    level, fur = float(np.median(a_s[core])), float(np.median(a_s[away]))
    lab_h, _ = ndi.label(him & (dc <= EAR_REACH_PX) & (a_s >= (level + fur) / 2), structure=np.ones((3, 3), int))
    k = np.unique(lab_h[core]); k = k[k > 0]
    pink = np.isin(lab_h, k)
    Lc, Lf = float(np.median(L[core])), float(np.median(L[away]))
    hair = pink & (L > (Lc + Lf) / 2) if Lf > Lc else np.zeros_like(pink)
    skin = pink & ~hair
    faint = np.zeros_like(skin)
    if white_a is not None and white_a < fur:
        lab_f, _ = ndi.label(him & (dc <= EAR_REACH_PX) & (a_s >= (level + white_a) / 2), structure=np.ones((3, 3), int))
        k = np.unique(lab_f[skin]); k = k[k > 0]
        faint = np.isin(lab_f, k) & ~pink & ~(L > (Lc + Lf) / 2 if Lf > Lc else np.zeros_like(pink))
    return skin, faint, dict(core_px=int(core.sum()), core_a=round(level, 2), ear_fur_a=round(fur, 2),
                             his_white_fur_a=None if white_a is None else round(float(white_a), 2),
                             core_L=round(Lc, 1), ear_fur_L=round(Lf, 1),
                             hairs_over_it_left_as_fur_px=int(hair.sum()), skin_px=int(skin.sum()), _hairs=hair)


def nose_pixels(a, L, Lm):
    """His nose's pink Y and its dark lines (the anchor's rule)."""
    return ((a > NOSE_LINE_A) & (L < Lm - NOSE_LINE_DARK)) | (a > NOSE_CORE_A)


def philtrum_seed(H, W, nose_centre, philtrum_bottom, corners=()):
    """Little squares along his philtrum (nose to lips) and, where given, along each lip line to its corner."""
    seed = np.zeros((H, W), bool)
    for a0, a1 in [(nose_centre, philtrum_bottom)] + [(philtrum_bottom, c) for c in corners]:
        a0, a1 = np.asarray(a0, float), np.asarray(a1, float)
        for t in np.linspace(0, 1, 40):
            p = a0 + t * (a1 - a0)
            seed[int(p[1]) - 3:int(p[1]) + 4, int(p[0]) - 3:int(p[0]) + 4] = True
    return seed


def mouth_rule(L, Lm, zone, seed):
    """His mouth: its dark core (MOUTH_DARK darker than the fur around it) joined to the philtrum seed; its edge
    half way between that core and the fur around it. Returns the mouth, its core and the core's lightness."""
    dark = zone & (L < Lm - MOUTH_DARK)
    lab_m, _ = ndi.label(dark)
    keep = np.unique(lab_m[seed & dark])
    core = np.isin(lab_m, keep[keep > 0])
    if not core.any():
        return np.zeros(L.shape, bool), core, None
    level = float(np.median(L[core]))
    half = zone & ((L < (level + Lm) / 2) | core)
    lab_h, _ = ndi.label(half, structure=np.ones((3, 3), int))
    keep = np.unique(lab_h[core | (seed & half)])
    return np.isin(lab_h, keep[keep > 0]), core, level


def pink_nose_fur(a, him, el, dn, plain, near_px):
    """The pink fur around his nose (owner: "It needs to maintain its pinkish nose identity"): pinker (a*, lightly
    smoothed) than his plain fur away from his nose almost ever is (NOSE_FUR_PCT), joined to his nose, within near_px
    of it. Fur: the light comes out, its pink is kept."""
    a_thr = float(np.percentile(a[plain], NOSE_FUR_PCT))
    a_s = smooth_inside(a, him & ~np.isin(el, NOT_TOUCHED), 3.0)
    pinkish = him & (el == FUR) & (a_s > a_thr) & (dn < near_px)
    lab_n, _ = ndi.label(pinkish | (el == NOSE), structure=np.ones((3, 3), int))
    k = np.unique(lab_n[el == NOSE]); k = k[k > 0]
    nose_fur = np.isin(lab_n, k) & pinkish
    return ndi.binary_closing(nose_fur, iterations=2) & (el == FUR), a_thr


def anchor_elements(rgb=None):
    """Every pixel of him in the anchor, as one element (see NAMES), plus the approved part it lies in."""
    rgb = np.asarray(Image.open(ANCHOR).convert("RGB")) if rgb is None else rgb
    H, W = rgb.shape[:2]
    him = vd.him_mask(H, W)
    reg = regions()
    Lab = lab(rgb)
    L, a = Lab[..., 0], Lab[..., 1]
    C = np.hypot(Lab[..., 1], Lab[..., 2])
    lm = json.loads((ROOT / "data/strands/landmarks.json").read_text())["landmarks"]
    el = np.where(him, FUR, 0).astype(np.uint8)
    grow = lambda m, n=EYE_GROW_PX: ndi.binary_dilation(m, iterations=n) & him    # noqa: E731
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    measured = {}

    # flags: anything darker, brighter or more colourful than the fur around it (shown, not decided silently)
    Lm = local_median(L, him)
    fur_C99 = np.percentile(C[him & (reg != 0)], 99)
    flag_dark = him & (L < Lm - FLAG_DARK_L)
    flag_bright = him & (L > Lm + FLAG_BRIGHT_L)
    flag_col = him & (C > fur_C99 + FLAG_C)
    el[flag_col] = FLAG_COLOUR
    el[flag_bright] = FLAG_BRIGHT
    el[flag_dark] = FLAG_DARK

    # his hock marks (owner, 2026-12-08: "I believe the little dark marks on his peets are probably his hocks? Err
    # on the side of caution. Don't mess with them"): compact dark spots well inside his peets; each one's edge half
    # way between its core and the fur around it
    peets = np.isin(reg, (6, 8))
    hock, marks = dark_marks(L, Lm, peets)
    for d in marks:
        mk = d.pop("_mask")
        d["peet"] = REGION_NAMES[int(np.bincount(reg[mk]).argmax())]
    marks = [{k: d[k] for k in ("at_px", "peet", "core_px", "core_L", "px_before_growing")} for d in marks]
    el[grow(hock) & peets] = HOCK
    measured["hock_marks"] = marks

    # ear insides: skin showing inside his ears (pink; none shows in the anchor: its ears' pinkest is a* 4.4)
    inner = ndi.distance_transform_edt(him)
    ear_in, _, measured["ear_insides"] = ear_skin(smooth_inside(a, him, 3.0), L, reg == 5, inner, him)
    measured["ear_insides"].pop("_hairs", None)
    el[ear_in] = EAR_INSIDE
    # his ears' darker zones: the other photos' rule (none here: the darkest is 8 L* below the fur around it)
    import light_spots
    Ls = smooth_inside(L, him, EAR_MARK_SMOOTH_PX)
    _, found = dark_marks(Ls, local_median(Ls, him), (reg == 5) & him & (inner > EDGE_PX) & ~ear_in, inside_px=1)
    measured["ear_marks"] = []
    for d in found:
        mk = d.pop("_mask")
        d["decision"], d["why"], d["decided_by"] = light_spots.decide("anchor", "ear mark", d["at_px"]) or \
            ("not touched", "not yet looked at one by one", None)
        if d["decision"] == "not touched":
            el[grow(mk) & ~ear_in] = EAR_MARK
        measured["ear_marks"].append(d)

    # nose: the pink Y and its dark lines, around the middle of the Y
    nc = np.array(lm["nose_y_centre"]["at_px"])
    near_nose = np.hypot(xx - nc[0], yy - nc[1]) < NOSE_RADIUS_PX
    pink = near_nose & him & nose_pixels(a, L, Lm)
    lab_p, _ = ndi.label(pink)
    keep = np.unique(lab_p[pink & (np.hypot(xx - nc[0], yy - nc[1]) < 40)])
    nose = np.isin(lab_p, keep[keep > 0])
    el[grow(nose)] = NOSE

    # mouth: the split of his lip (the philtrum line, nose to lips) and his mouth. Its dark core is joined to the
    # philtrum; its edge is half way between that core and the fur around it (where a soft dark edge sits).
    pb = np.array(lm["philtrum_bottom"]["at_px"])
    cl, cr = np.array(lm["mouth_corner_his_left"]["at_px"]), np.array(lm["mouth_corner_his_right"]["at_px"])
    poly = [nc + [-12, 0], nc + [12, 0], [cl[0] + 10, cl[1] - 12], [cl[0] + 10, cl[1] + 18],
            [pb[0], pb[1] + 40], [cr[0] - 10, cr[1] + 18], [cr[0] - 10, cr[1] - 12]]
    zone = polygon_mask(H, W, poly) & him
    seed = philtrum_seed(H, W, nc, pb)                              # along the philtrum, nose to lips
    mouth, core, level = mouth_rule(L, Lm, zone, seed)
    el[grow(mouth) & ~(el == NOSE)] = MOUTH
    measured["mouth"] = dict(core_px=int(core.sum()), core_L=round(level, 1), edge="half way between the core "
                             "and the fur around it (L* 31 px median)", px_before_growing=int(mouth.sum()))

    # eye rings and lashes: the precision-protocol rule (darker than 130, joined to the eye's dark core)
    grey = rgb.astype(float).mean(2)
    ring = np.zeros((H, W), bool)
    for (x0, y0, x1, y1) in EYE_BOXES.values():
        g = grey[y0:y1, x0:x1]
        d = g < RING_DARK
        lab_r, _ = ndi.label(d, structure=np.ones((3, 3), int))
        core_r = np.unique(lab_r[(g < RING_CORE) & d]); core_r = core_r[core_r > 0]
        ring[y0:y1, x0:x1] = np.isin(lab_r, core_r)
    eyes = np.zeros((H, W), bool)
    for k in ("eye_his_right", "eye_his_left"):
        eyes |= polygon_mask(H, W, lm[k]["outline_px"])
    eyes = grow(eyes, 1)
    to_eye = ndi.distance_transform_edt(~eyes)
    ring |= flag_dark & (to_eye <= LASH_PX)                       # his lashes, not joined to the mark
    el[grow(ring)] = RING

    # eyes and their shine (in the eye, and the wet rim's bright edge right beside it)
    el[eyes] = EYE
    shine = (eyes & (L > SHINE_L)) | (flag_bright & (to_eye <= EYE_RIM_PX))
    el[shine] = SHINE

    # his form: the darker seam along the approved head line (neck) and fold line, measured, not assumed
    ok = him & ~np.isin(el, NOT_TOUCHED) & (inner > EDGE_PX + 2)
    lines = json.loads((ROOT / "data/lines/body_parts_lines.json").read_text())
    form, measured["form"] = form_seams(L, ok, ok & (el == FUR) & (inner > 50), lines, np.isin(el, NOT_TOUCHED))
    el[form & np.isin(el, (FUR, FLAG_DARK))] = FORM

    # the pink fur around his nose (owner, 2026-12-08: "the pale pink is fine as long as it doesn't get pulled to his
    # average fur color. It needs to maintain its pinkish nose identity"): fur, but its own element, so its pink is
    # kept: pinker than his head fur almost ever is (away from his nose), joined to his nose
    dn = np.hypot(xx - nc[0], yy - nc[1])
    plain = (reg == 1) & (el == FUR) & (dn > NOSE_FUR_FAR_PX)
    nose_fur, a_thr = pink_nose_fur(a, him, el, dn, plain, NOSE_FUR_PX)
    el[nose_fur] = NOSE_FUR
    ear_fur = (reg == 5) & him & (el == FUR)                          # his approved ears' fur (owner, 2026-12-10)
    el[ear_fur] = EAR_FUR
    measured["ear_fur_px"] = int(ear_fur.sum())
    measured["pink_fur_around_his_nose"] = dict(
        pinker_than_a=round(a_thr, 2), rule=f"a* (lightly smoothed) above the {NOSE_FUR_PCT}th percentile of his head "
        f"fur more than {NOSE_FUR_FAR_PX} px from his nose, joined to his nose, within {NOSE_FUR_PX} px",
        px=int(nose_fur.sum()), a_median=round(float(np.median(a[nose_fur])), 2) if nose_fur.any() else None)

    # whiskers and wisps over him, then his edge (part background): last, they win
    el[strand_mask(H, W) & him] = STRAND
    el[him & (inner <= EDGE_PX)] = EDGE
    return dict(rgb=rgb, him=him, reg=reg, el=el, Lab=Lab, local_L=Lm, inner=inner, measured=measured)


def counts(el, m=None):
    m = np.ones(el.shape, bool) if m is None else m
    return {NAMES[k]: int(((el == k) & m).sum()) for k in NAMES if ((el == k) & m).any()}


def tint(rgb, el, alpha=0.55):
    out = rgb.astype(float).copy()
    for k, c in TINT.items():
        if c is None:
            continue
        m = el == k
        out[m] = (1 - alpha) * out[m] + alpha * np.array(c, float)
    return out.astype(np.uint8)


def pixel_grid(rgb, el, box, scale=12):
    """One square per photo pixel (precision protocol §5): the photo, the element outlines on top, a grid."""
    x0, y0, x1, y1 = box
    crop = rgb[y0:y1, x0:x1]
    e = el[y0:y1, x0:x1]
    big = np.repeat(np.repeat(crop, scale, 0), scale, 1).copy()
    eb = np.repeat(np.repeat(e, scale, 0), scale, 1)
    edge = np.zeros(eb.shape, bool)
    edge[:-1] |= eb[:-1] != eb[1:]; edge[:, :-1] |= eb[:, :-1] != eb[:, 1:]
    edge = ndi.binary_dilation(edge)
    for k, c in TINT.items():
        if c is not None:
            big[edge & (eb == k)] = c
    big[::scale] = (big[::scale] * 0.85).astype(np.uint8)
    big[:, ::scale] = (big[:, ::scale] * 0.85).astype(np.uint8)
    im = Image.fromarray(big)
    dr = ImageDraw.Draw(im)
    for r in range(0, y1 - y0, 10):
        dr.text((2, r * scale + 1), str(y0 + r), fill=(255, 0, 0))
    for c in range(0, x1 - x0, 10):
        dr.text((c * scale + 1, 2), str(x0 + c), fill=(255, 0, 0))
    return im


def legend(width, keys):
    im = Image.new("RGB", (width, 22 * ((len(keys) + 2) // 3) + 6), "white")
    dr = ImageDraw.Draw(im)
    for i, k in enumerate(keys):
        x, y = 8 + (i % 3) * (width // 3), 6 + (i // 3) * 22
        c = TINT[k] or (235, 235, 235)
        dr.rectangle([x, y, x + 14, y + 14], fill=c, outline=(0, 0, 0))
        dr.text((x + 20, y + 2), NAMES[k], fill=(0, 0, 0))
    return im


def stack(*ims, bg="white"):
    w = max(i.width for i in ims); h = sum(i.height for i in ims)
    out = Image.new("RGB", (w, h), bg); y = 0
    for i in ims:
        out.paste(i, (0, y)); y += i.height
    return out


def l0_anchor_pictures(A):
    IMG.mkdir(parents=True, exist_ok=True)
    rgb, el, him = A["rgb"], A["el"], A["him"]
    ys, xs = np.nonzero(him)
    y0, y1, x0, x1 = ys.min() - 20, ys.max() + 20, xs.min() - 20, xs.max() + 20
    t = tint(rgb, el)
    side = np.hstack([rgb[y0:y1, x0:x1], np.full((y1 - y0, 8, 3), 255, np.uint8), t[y0:y1, x0:x1]])
    keys = [k for k in NAMES if (el == k).any()]
    stack(Image.fromarray(side), legend(side.shape[1], keys)).save(IMG / "l0_anchor_elements.png")
    crops = dict(eyes_and_rings=(250, 330, 800, 520), nose_and_mouth=(440, 680, 660, 900),
                 neck_seam=(130, 620, 980, 1120), ears=(280, 180, 820, 420), peets=(230, 1060, 830, 1260))
    for name, (a0, b0, a1, b1) in crops.items():
        a1, b1 = min(a1, rgb.shape[1]), min(b1, rgb.shape[0])
        sc = 2 if name != "neck_seam" else 1
        pair = np.hstack([rgb[b0:b1, a0:a1], np.full((b1 - b0, 6, 3), 255, np.uint8), t[b0:b1, a0:a1]])
        Image.fromarray(pair.repeat(sc, 0).repeat(sc, 1)).save(IMG / f"l0_anchor_{name}.png")
    lm = json.loads((ROOT / "data/strands/landmarks.json").read_text())["landmarks"]
    grids = {"his_right_eye": lm["eye_his_right"]["at_px"], "his_left_eye": lm["eye_his_left"]["at_px"],
             "nose": lm["nose_y_centre"]["at_px"], "mouth": lm["philtrum_bottom"]["at_px"]}
    for i, mk in enumerate(A["measured"].get("hock_marks", [])):
        grids[f"hock_mark_{i + 1}"] = mk["at_px"]
    for name, (cx, cy) in grids.items():
        r = 34 if "eye" in name else (22 if "hock" in name else 30)
        box = (int(cx - r), int(cy - r * 1.4), int(cx + r), int(cy + r * 1.4)) if "eye" in name else \
            (int(cx - r * 1.6), int(cy - r), int(cx + r * 1.6), int(cy + r))
        pixel_grid(rgb, el, box).save(IMG / f"l0_grid_{name}.png")


# ---------------------------------------------------------------------------------------------- his flat maps
# Owner, 2026-12-08: "decompress his model from being 3D, into being a flat texture map"; and, seeing it built
# from all the photos put together: "I don't like that you're building the map from all the parts put together like
# that, since there are aforementioned holes and large imperfections. I'd rather you just did it for each image at
# a time." So: one flat map per photo, from that photo's own pixels only (its own placement in the room, nothing
# merged, conformed or filled from another photo), all on the same grid so they can be laid side by side.
MAP_DEG = 0.125                     # the maps' cells: about 0.2 mm at his side, about one anchor pixel each
MAP_FILL_CELLS = 2                  # a crack no pixel landed in takes the nearest pixel within this many cells
MAP_HEAD_ON = 0.5                   # cos of the angle the camera saw the cell at: above this, seen head-on enough
ROUND_PX = 1000                     # the round maps of his top and underneath, this many px across
ROUND_MIN_SHARE = 0.25              # a photo gets a round map of a pole when it sees at least this share of its cap


# Where to look in each other photo, chosen by looking at full-resolution crops (like EYE_BOXES; the measured rules
# decide inside them). Boxes are (x0, y0, x1, y1) in the photo's pixels; points (x, y). Owner, 2026-12-08: "this
# entire thing needs to operate on an entirely case by case basis". Not listed: what a photo does not show (03 and 07
# see his nose only edge-on at their outline; 09's ears and 05's show their backs; 04, 05 and 06 show no peets).
# Lesson 46: a box must not decide where a part ends. 08's first peet, 10's first peet and 04's ear were made bigger
# (2026-12-08) where the rule found the same spot or skin carrying on past them; see also BOX_CUTS_NAMED.
PHOTO_FEATURES = {
    "17": dict(eyes=[(290, 220, 375, 345), (685, 160, 810, 315)], nose=(440, 265, 620, 375),
               mouth=(430, 330, 640, 515), philtrum_bottom=(530, 440), mouth_corners=[(460, 500), (595, 480)]),
    "08": dict(eyes=[(535, 340, 655, 500)], nose=(335, 625, 445, 710), mouth=(335, 680, 445, 805),
               philtrum_bottom=(393, 737), mouth_corners=[(378, 748), (418, 755)], ears=[(595, 145, 705, 325)],
               peets=[(228, 912, 435, 1105), (535, 1055, 705, 1150)]),
    "03": dict(eyes=[(691, 385, 905, 545)], ears=[(485, 135, 675, 385)],
               peets=[(630, 1035, 790, 1125), (755, 995, 860, 1065)]),
    "07": dict(eyes=[(285, 335, 472, 495)], ears=[(545, 165, 745, 417)], peets=[(295, 925, 425, 1075)]),
    "09": dict(eyes=[(295, 925, 405, 1085), (625, 910, 745, 1085)], nose=(465, 1160, 550, 1255),
               mouth=(490, 1160, 522, 1250), philtrum_bottom=(505, 1225)),       # from above: the top of his cleft
    "10": dict(nose=(515, 215, 655, 300), mouth=(505, 285, 665, 365), philtrum_bottom=(582, 327),
               mouth_corners=[(530, 362), (634, 356)],
               peets=[(295, 555, 485, 788), (615, 555, 825, 765), (265, 855, 485, 1065), (645, 855, 845, 1065)]),
    "04": dict(eyes=[(725, 305, 855, 425)], ears=[(465, 185, 655, 353)]),
    "06": dict(ears=[(285, 185, 442, 352), (475, 175, 645, 332)]),
    "05": dict(ears=[(365, 105, 545, 305), (605, 115, 785, 305)]),
}


def box_mask(H, W, box):
    m = np.zeros((H, W), bool)
    x0, y0, x1, y1 = box
    m[y0:y1, x0:x1] = True
    return m


def outline_gaps(key, L, mask, inner, sensitive):
    """The background showing through gaps in his fur where his outline runs across them (lesson 48: his outline in
    these photos closes gaps up to about 12 px): inside the outline, deeper than his edge band, as dark as most of the
    background next to him (its 90th percentile of L*), and joined to it. Only where that background is dark enough to
    tell apart from him. Each spot on his eyes, ears and peets (sensitive: their boxes) is decided one by one in
    tools/light_spots.py (kind "outline gap"); on his furry sides, the background. Returns the background pixels and
    one dict per spot listed."""
    import light_spots
    out = ~mask
    dout = ndi.distance_transform_edt(out)
    bg = L[(dout > GAP_BG_FROM_PX) & (dout <= GAP_BG_TO_PX)]
    if not bg.size or np.median(bg) >= GAP_DARK_BG_L:
        return np.zeros(mask.shape, bool), []
    thr = float(np.percentile(bg, 90))
    dark = mask & (L <= thr) & (inner <= GAP_DEPTH_PX)
    ring = out & (dout <= 1.5)
    lab_, _ = ndi.label(dark | ring, structure=np.ones((3, 3), int))
    k = np.unique(lab_[ring]); k = k[k > 0]
    deep = np.isin(lab_, k) & dark & (inner > EDGE_PX)
    pieces, n = ndi.label(deep, structure=np.ones((3, 3), int))
    gap, spots = np.zeros(mask.shape, bool), []
    for i in range(1, n + 1):
        c = pieces == i
        on_sensitive = bool((c & sensitive).any())
        if c.sum() < GAP_MIN_PX and not on_sensitive:
            gap |= c                                                   # a few pixels on his sides: the background
            continue
        ys, xs = np.nonzero(c)
        decision, why, by = light_spots.decide(key, "outline gap", (xs.mean() + 0.5, ys.mean() + 0.5)) or \
            ("background", "not yet looked at one by one" if on_sensitive else
             "on his furry side: the background, by the rule", None)
        if decision == "background":
            gap |= c
        spots.append(dict(at_px=[round(float(xs.mean()) + 0.5, 1), round(float(ys.mean()) + 0.5, 1)],
                          px=int(c.sum()), deepest_px=round(float(inner[c].max()), 1), sensitive=on_sensitive,
                          decision=decision, why=why, decided_by=by))
    return gap, spots


def photo_elements(key, m, fur_C99, his_px_anchor, features=None):
    """Another photo's own elements, case by case: the anchor's rules inside the places PHOTO_FEATURES names.
    Differences from the anchor, because these photos have no approved landmarks or part outlines: a peet's mark is
    measured inside its box; his eye, its ring and lashes are one element (in the anchor their split came from
    approved outlines; darkness alone does not reproduce it: tested on the anchor, overlap 0.3-0.8, his glossy eyes
    reflect the room), its shine inside it (tested: no rule on darkness alone told his glints from pale gaps
    between his lashes; eye shine is for his finer details, owner 2026-12-08); the mouth is joined along the
    philtrum and each lip line to its corner. Returns the element map and what was measured."""
    import light_spots
    rgb, mask, inner = m["rgb"], m["mask"], m["inner"]
    H, W = mask.shape
    f = PHOTO_FEATURES.get(key, {}) if features is None else features
    Lab = lab(rgb)
    L, a = Lab[..., 0], Lab[..., 1]
    Lm = local_median(L, mask)
    C = np.hypot(Lab[..., 1], Lab[..., 2])
    el = np.where(mask, FUR, 0).astype(np.uint8)
    grow = lambda x, n=EYE_GROW_PX: ndi.binary_dilation(x, iterations=n) & mask   # noqa: E731
    measured = {}

    # flags: anything darker, brighter or more colourful than the fur around it (shown, not decided silently)
    flag_dark = mask & (L < Lm - FLAG_DARK_L)
    flag_bright = mask & (L > Lm + FLAG_BRIGHT_L)
    el[mask & (C > fur_C99 + FLAG_C)] = FLAG_COLOUR
    el[flag_bright] = FLAG_BRIGHT
    el[flag_dark] = FLAG_DARK

    # the background showing through gaps in his fur at his outline (lesson 48): left out like his edge, unless the
    # spot catalogue says a spot is him
    sensitive = np.zeros((H, W), bool)
    for b in f.get("eyes", []) + f.get("ears", []) + f.get("peets", []):
        sensitive |= box_mask(H, W, b)
    gap, measured["outline_gaps"] = outline_gaps(key, L, mask, inner, sensitive)

    # his peets (a Sensitive Bnuy Area): every dark spot on them, near their edges too (nails, toes), is a candidate,
    # decided one by one in tools/light_spots.py (kind "peet spot"); undecided ones stay not touched (caution)
    marks = []
    for b in f.get("peets", []):
        bm = box_mask(H, W, b) & mask & ~gap
        _, found = dark_marks(L, Lm, bm & (inner > EDGE_PX), inside_px=1)
        for d in found:
            mk = d.pop("_mask")
            ys, xs = np.nonzero(mk)
            d["decision"], d["why"], d["decided_by"] = light_spots.decide(key, "peet spot", d["at_px"]) or \
                ("not touched", "not yet looked at one by one", None)
            if d["decision"] == "not touched":
                el[grow(mk) & bm] = HOCK
            elif d["decision"] == "background":
                gap |= mk
            marks.append({k: d[k] for k in ("at_px", "core_px", "core_L", "px_before_growing", "decision", "why",
                                            "decided_by")})
    if "peets" in f:
        measured["hock_marks"] = marks

    # his ears (a Sensitive Bnuy Area; owner, 2026-12-09: "treat his ears with extra special care, and do everything
    # on a case by case basis"). The skin showing inside them: each piece decided one by one (kind "ear skin"); the
    # furry bits of his ears stay fur. Their darker grey-brown zones ("that little brown spot is probably just there
    # for the same reason he has the little eye marks"): found by the peets' half-way rule on lightly smoothed
    # lightness, each decided one by one (kind "ear mark"); undecided ones stay not touched (caution).
    if "ears" in f:
        a_s = smooth_inside(a, mask, 3.0)
        Ls = smooth_inside(L, mask, EAR_MARK_SMOOTH_PX)
        Lms = local_median(Ls, mask)
        # his white fur's pink (a*) in this photo: the middle of all of him well inside his outline (no box takes
        # part, lesson 46; his eyes, ears, nose and peets are too small a share of him to move it)
        white_a = float(np.median(a_s[mask & (inner > 20)]))
        measured["ear_insides"], measured["ear_marks"] = [], []
        for b in f["ears"]:
            skin, faint, d = ear_skin(a_s, L, box_mask(H, W, b) & mask, inner, mask, white_a)
            d.pop("_hairs", None)
            for kind, cand, name in (("ear skin", skin, "pieces"), ("ear faint pink", faint, "faint_pink_beside_it")):
                pieces, n_p = ndi.label(cand, structure=np.ones((3, 3), int))
                d[name] = []
                for j in range(1, n_p + 1):
                    pc = pieces == j
                    ys, xs = np.nonzero(pc)
                    at = [round(float(xs.mean()) + 0.5, 1), round(float(ys.mean()) + 0.5, 1)]
                    big = int(pc.sum()) >= EAR_SKIN_MIN_PX
                    dec, why, by = light_spots.decide(key, kind, at) or \
                        ("not touched", "not yet looked at one by one", None)
                    if dec == "not touched":
                        el[pc] = EAR_INSIDE
                    if big:
                        d[name].append(dict(at_px=at, px=int(pc.sum()), decision=dec, why=why, decided_by=by))
                    else:                                              # bits between the hairs: counted, by decision
                        sm = d.setdefault(f"small_{name}", {})
                        sm[dec] = sm.get(dec, 0) + 1
            measured["ear_insides"].append(dict(box=list(b), **d))
            bm = box_mask(H, W, b) & mask & ~gap & (el != EAR_INSIDE)
            _, found = dark_marks(Ls, Lms, bm & (inner > EDGE_PX), inside_px=1)
            for d in found:
                mk = d.pop("_mask")
                d["decision"], d["why"], d["decided_by"] = light_spots.decide(key, "ear mark", d["at_px"]) or \
                    ("not touched", "not yet looked at one by one", None)
                if d["decision"] == "not touched":
                    el[grow(mk) & ~(el == EAR_INSIDE)] = EAR_MARK
                elif d["decision"] == "background":
                    gap |= mk
                measured["ear_marks"].append(dict(box=list(b), **{k: d[k] for k in (
                    "at_px", "core_px", "core_L", "px_before_growing", "decision", "why", "decided_by")}))

    # nose: the anchor's rule, the parts reaching the middle half of its box
    nose = np.zeros((H, W), bool)
    if "nose" in f:
        x0, y0, x1, y1 = b = f["nose"]
        pink = box_mask(H, W, b) & mask & nose_pixels(a, L, Lm)
        mid = box_mask(H, W, (x0 + (x1 - x0) // 4, y0 + (y1 - y0) // 4, x1 - (x1 - x0) // 4, y1 - (y1 - y0) // 4))
        lab_p, _ = ndi.label(pink)
        k = np.unique(lab_p[pink & mid]); k = k[k > 0]
        nose = np.isin(lab_p, k)
        el[grow(nose)] = NOSE
        measured["nose"] = dict(px_before_growing=int(nose.sum()))

    # mouth: the anchor's rule, joined along his philtrum and lip lines
    if "mouth" in f and nose.any():
        nc = np.array([float(v.mean()) for v in np.nonzero(nose)][::-1]) + 0.5
        seed = philtrum_seed(H, W, nc, f["philtrum_bottom"], f.get("mouth_corners", ()))
        mouth, core, level = mouth_rule(L, Lm, box_mask(H, W, f["mouth"]) & mask, seed)
        el[grow(mouth) & ~(el == NOSE)] = MOUTH
        measured["mouth"] = dict(core_px=int(core.sum()), core_L=None if level is None else round(level, 1),
                                 px_before_growing=int(mouth.sum()))

    # eye, ring and lashes (the precision-protocol rule: darker than RING_DARK, joined to a core darker than
    # RING_CORE; dark hairs within LASH_PX are lashes), with the shine inside it
    grey = rgb.astype(float).mean(2)
    for b in f.get("eyes", []):
        bm = box_mask(H, W, b) & mask
        d = bm & (grey < RING_DARK)
        lab_r, _ = ndi.label(d, structure=np.ones((3, 3), int))
        k = np.unique(lab_r[(grey < RING_CORE) & d]); k = k[k > 0]
        mark = np.isin(lab_r, k)
        filled = ndi.binary_fill_holes(mark)                         # its shine: the bright holes inside it (a glint
        #                                                              open to the fur outside stays a flag: 17's right eye)
        lashes = flag_dark & bm & (ndi.distance_transform_edt(~filled) <= LASH_PX)
        # his eye's shine where it looks joined to the fur: the bright pixels inside his eye's own shape (owner,
        # 2026-12-09, 17: "brighter than the other side due to that one side being closer to the light, which is the
        # same reason it looks like it joins the fur")
        yy_, xx_ = np.mgrid[-6:7, -6:7]
        shape = ndi.binary_fill_holes(ndi.binary_closing(filled | lashes, structure=xx_ ** 2 + yy_ ** 2 <= 36))
        # each bright piece inside its shape, decided one by one (kind "eye shine"): only real glints join his eye
        cand = flag_bright & shape & bm & ~(filled | lashes)
        pieces, n_p = ndi.label(cand, structure=np.ones((3, 3), int))
        shine, shine_spots = np.zeros((H, W), bool), []
        for j in range(1, n_p + 1):
            pc = pieces == j
            ys, xs = np.nonzero(pc)
            dec, why, by = light_spots.decide(key, "eye shine", (xs.mean() + 0.5, ys.mean() + 0.5)) or \
                ("not touched", "not yet looked at one by one", None)
            if dec == "not touched":
                shine |= pc
            shine_spots.append(dict(at_px=[round(float(xs.mean()) + 0.5, 1), round(float(ys.mean()) + 0.5, 1)],
                                    px=int(pc.sum()), decision=dec, why=why, decided_by=by))
        el[grow(filled | lashes) & bm] = EYE_AND_RING
        el[shine] = EYE_AND_RING
        measured.setdefault("eyes", []).append(dict(box=list(b), dark_px=int(mark.sum()),
                                                    holes_inside_px=int((filled & ~mark).sum()),
                                                    lashes_px=int((lashes & ~filled).sum()),
                                                    shine_joined_to_the_fur_px=int(shine.sum()),
                                                    bright_pieces_inside_its_shape=shine_spots))

    # the pink fur around his nose: this photo's own measure of his plain fur's pink (its light and camera)
    if nose.any():
        scale = float(np.sqrt(mask.sum() / his_px_anchor))           # rough: by his size in the photo
        yy, xx = np.mgrid[0:H, 0:W] + 0.5
        nc = [float(v.mean()) + 0.5 for v in np.nonzero(nose)]
        dn = np.hypot(xx - nc[1], yy - nc[0])
        far = NOSE_FUR_FAR_PX * scale
        elsewhere = np.zeros((H, W), bool)
        for b in f.get("ears", []) + f.get("peets", []):
            elsewhere |= box_mask(H, W, b)
        plain = (el == FUR) & (dn > far) & (inner > 20) & ~elsewhere
        nose_fur, a_thr = pink_nose_fur(a, mask, el, dn, plain, far)
        el[nose_fur] = NOSE_FUR
        measured["pink_fur_around_his_nose"] = dict(pinker_than_a=round(a_thr, 2), within_px=round(far),
                                                    px=int(nose_fur.sum()))
    if key in ear_lines.EAR_LINES:                                    # his ears' fur, up to each ear's base line
        ears = np.any(list(ear_lines.ear_regions(key, mask).values()), 0)
        el[ears & (el == FUR)] = EAR_FUR
        measured["ear_fur_px"] = int((el == EAR_FUR).sum())

    el[gap & ~np.isin(el, NOT_TOUCHED)] = EDGE                       # where they overlap, a mark wins (caution)
    el[mask & (inner <= EDGE_PX)] = EDGE
    return el, measured


# Where a box still changes what the rule finds (lesson 46), named so it is never silent: (photo, kind, which box): a
# bigger box, and why. A test fails on any box that changes the result and is not named here.
BOX_CUTS_NAMED = {
    ("08", "peets", 0): ((188, 872, 475, 1145), "above the box his outline runs up his side, not his peet: a bigger box "
                         "finds more of the blanket between his hair tips there (looked at: (220, 877)); where his "
                         "peet ends is chosen by looking"),
}
# His ears (2026-12-10, his ears' pass; lesson 50): the skin's edge is measured against the ear fur in a ring around it,
# so no ear box decides it any more. His ears' darker zones at the bottom of the boxes ran on past them (03: the crease
# and dark hairs at his ear's base, 5-6 px; 07: the darker zone at his ear's base and the dark where his ear opens;
# 06: the pink spot at his ear's base, joined to its skin by bits between the hairs, and the grey at the base of his
# far ear): the same things, so those boxes were made taller (07's 10 px wider) and each zone is decided whole.
# Decided 2026-12-09 under the Sensitive Bnuy Area laws (the owner left these to me: METHOD §3): in each I could not
# tell, so caution: the box was made bigger, so the rule decides and the part stays not touched: 06's ear (a dark
# brownish-pink slit at its base), 03's ear (a pinkish parting below the skin), the folds by 03's and 07's eyes (soft
# grey; his ring may run on along them), the streak above 09's lashes (his lashes, seen from above).
BOX_CHECK_PX = 40                   # cut_off_by_boxes runs each photo's rules again with every box this much bigger
BOX_KINDS = {"eyes": ("eye", (EYE_AND_RING,)), "ears": ("ear", (EAR_INSIDE, EAR_MARK)), "peets": ("peet", (HOCK,)),
             "nose": ("nose", (NOSE,)), "mouth": ("mouth", (MOUTH,))}
STOPPED_BY_ITS_BOX = ("nose", "mouth")   # on purpose: as the anchor's nose is stopped by its circle (NOSE_RADIUS_PX:
#                                          past it his pink fur runs on down his philtrum); 09's mouth box is narrow
#                                          to keep it off his outline


def cut_off_by_boxes(key, m, fur_C99, his_px_anchor, el):
    """Lesson 46: a search box must never be what decides where a part ends; the rule inside it must. Runs the
    photo's rules again with every box BOX_CHECK_PX bigger: a part found inside a box that then carries on past the
    box's edge was cut off by it; any pixel inside the box that comes out differently with the bigger box was hidden
    or measured differently because of the box. Returns, per box, how many pixels carry on past its edge or differ
    inside it: his eyes, ears and peets must be 0 unless named in BOX_CUTS_NAMED (STOPPED_BY_ITS_BOX are stopped by
    their boxes on purpose)."""
    f = PHOTO_FEATURES.get(key, {})
    H, W = m["mask"].shape
    d = BOX_CHECK_PX
    big = lambda b: (max(b[0] - d, 0), max(b[1] - d, 0), min(b[2] + d, W), min(b[3] + d, H))   # noqa: E731
    g = {k: ([big(b) for b in v] if k in ("eyes", "ears", "peets") else big(v) if k in ("nose", "mouth") else v)
         for k, v in f.items()}
    el_big, _ = photo_elements(key, m, fur_C99, his_px_anchor, features=g)
    out = {}
    for kind, (_, codes) in BOX_KINDS.items():
        for b in (f.get(kind, []) if kind in ("eyes", "ears", "peets") else [f[kind]] if kind in f else []):
            bm = box_mask(H, W, b)
            n = 0
            for code in codes:
                parts, _ = ndi.label(el_big == code, structure=np.ones((3, 3), int))
                k = np.unique(parts[(el == code) & bm]); k = k[k > 0]
                past = np.isin(parts, k) & ~bm                         # carries on past the box's edge
                inside = bm & ((el == code) != (el_big == code))       # hidden by it, or measured differently
                n += int(past.sum() + inside.sum())
            out[box_name(kind, b)] = n
    return out


def box_name(kind, b):
    """How a box is named in l0.json's cut_off_by_its_box_px."""
    return f"{BOX_KINDS[kind][0]} {list(b)}" + (" (stopped by its box on purpose)" if kind in STOPPED_BY_ITS_BOX else "")


def photo_points(key, box, centre, moves):
    """One photo's own pixels in the room: its placement (the anchor's approved one; the others fitted to his box at
    their labelled angle corrected by their marks (pixel_models.place, tools/lineup.py), then their small stage A
    move, all rigid). Each pixel also at four quarter-pixel points (from its neighbours)
    so the map has no pinholes; every point keeps the pixel it came from."""
    import pixel_models as px
    import seam_optimizer as so
    m = px.load(key)
    pl = px.place(m, box)
    X = px.room(m, pl)
    seen = m["seen"]
    if key != "anchor" and key in moves:
        X = so.move(X.reshape(-1, 3), np.asarray(moves[key][:7], float), centre).reshape(X.shape)
    X = so.bent(X, so.load_bends().get(key), centre)              # its body's gentle bend, if it is lined up
    gy = np.zeros_like(X); gx = np.zeros_like(X)
    both_y = seen[2:] & seen[:-2]; both_x = seen[:, 2:] & seen[:, :-2]
    gy[1:-1][both_y] = (X[2:][both_y] - X[:-2][both_y]) / 2
    gx[:, 1:-1][both_x] = (X[:, 2:][both_x] - X[:, :-2][both_x]) / 2
    ids = np.flatnonzero(seen)
    pts, pid = [X[seen]], [ids]
    for dy, dx in ((-0.25, -0.25), (-0.25, 0.25), (0.25, -0.25), (0.25, 0.25)):
        pts.append((X + dy * gy + dx * gx)[seen]); pid.append(ids)
    return m, np.concatenate(pts), np.concatenate(pid)


def photo_map(key, box, centre, moves):
    """One photo's flat map: per cell, the photo pixel it shows (the outermost point in that direction, as seen
    from outside him) and how head-on the photo saw it. -1: this photo does not see that part of him."""
    import pixel_models as px
    m, X, pid = photo_points(key, box, centre, moves)
    f = int(round(px.CELL_DEG / MAP_DEG))
    R, C = int(round(180 / MAP_DEG)), int(round(360 / MAP_DEG))
    r, row, col = px.to_cells(X, centre)
    row = np.clip((row * f).astype(int), 0, R - 1)
    col = np.clip((col * f).astype(int), 0, C - 1) % C
    cell = row * C + col
    pix = outermost(cell, r, pid, R * C)
    pix = pix.reshape(R, C)
    landed = int((pix >= 0).sum())
    filled = fill_cracks(pix)
    return m, pix, dict(cells_a_pixel_landed_in=landed, cracks_filled=filled), (X, pid, r)


def outermost(cell, r, pid, n):
    """Per cell the point farthest from the centre (the surface seen from outside him): the pixel it came from."""
    order = np.lexsort((r, cell))
    last = np.r_[cell[order][1:] != cell[order][:-1], True]
    out = np.full(n, -1, np.int64)
    out[cell[order][last]] = pid[order][last]
    return out


def fill_cracks(pix, mode="wrap"):
    """A cell no pixel landed in, inside the photo's own surface (at least half its neighbourhood filled), takes the
    nearest pixel within MAP_FILL_CELLS. Nothing is filled from another photo. Returns how many were filled."""
    have = pix >= 0
    d, (ii, jj) = ndi.distance_transform_edt(~have, return_indices=True)
    crack = ~have & (d <= MAP_FILL_CELLS) & \
        (ndi.uniform_filter(have.astype(float), 2 * MAP_FILL_CELLS + 1, mode=mode) >= 0.5)
    pix[crack] = pix[ii[crack], jj[crack]]
    return int(crack.sum())


def map_area(R):
    return np.cos(np.radians(90 - (np.arange(R) + 0.5) * 180 / R))[:, None]


def map_layers(m, pix, el_px):
    """The photo's colour, elements and head-on-ness, laid out on its flat map."""
    seen = pix >= 0
    H, W = m["mask"].shape
    flat_rgb = m["rgb"].reshape(-1, 3)
    flat_el = el_px.reshape(-1)
    flat_cos = m["cos"].reshape(-1)
    rgb = np.zeros(pix.shape + (3,), np.uint8)
    el = np.zeros(pix.shape, np.uint8)
    cos = np.full(pix.shape, np.nan)
    rgb[seen] = flat_rgb[pix[seen]]
    el[seen] = flat_el[pix[seen]]
    cos[seen] = flat_cos[pix[seen]]
    return rgb, el, cos


def head_on_colours(cos):
    """Grazing (red) to head-on (green), by the cos of the angle the camera saw each cell at."""
    c = np.clip(np.nan_to_num(cos), 0, 1)[..., None]
    lo, mid, hi = np.array([200, 30, 30.]), np.array([240, 200, 40.]), np.array([40, 170, 60.])
    out = np.where(c < 0.5, lo + (mid - lo) * (c / 0.5), mid + (hi - mid) * ((c - 0.5) / 0.5))
    return out.astype(np.uint8)


def round_pix(X, pid, r, centre, which):
    """An equal-area (Lambert azimuthal) round map of his top or underneath, straight from the photo's own points
    (not resampled from the flat map, whose cells get very thin near the poles): the pole in the middle, his
    equator at the rim (rings every 30 deg), his front at the bottom of the picture either way. Seen from above,
    his left is on the right; seen from below (looking up at his underneath), his left is on the left."""
    n = ROUND_PX
    d = (X - centre) / np.maximum(r, 1e-9)[:, None]
    up = d[:, 1] if which == "top" else -d[:, 1]
    theta = np.arccos(np.clip(up, -1, 1))
    keep = theta <= np.pi / 2
    az = np.arctan2(d[:, 0], d[:, 2])
    rho = 2 * np.sin(theta / 2)
    sx = 1 if which == "top" else -1
    x, y = sx * rho * np.sin(az), rho * np.cos(az)
    u = np.clip(((x / np.sqrt(2)) * n / 2 + n / 2).astype(int), 0, n - 1)
    v = np.clip(((y / np.sqrt(2)) * n / 2 + n / 2).astype(int), 0, n - 1)
    pix = outermost((v * n + u)[keep], r[keep], pid[keep], n * n).reshape(n, n)
    vv, uu = np.mgrid[0:n, 0:n] + 0.5
    inside = np.hypot(uu - n / 2, vv - n / 2) <= n / 2
    pix[~inside] = -1
    fill_cracks(pix, mode="constant")
    pix[~inside] = -1
    return pix, inside


def round_picture(m, el_px, pix, inside, which, title):
    n = ROUND_PX
    rgb, el, cos = map_layers(m, pix, el_px)
    empty = pix < 0
    chk = ((np.indices((n, n)).sum(0) // 8) % 2).astype(bool)
    bg = np.where(chk, 205, 225).astype(np.uint8)[..., None].repeat(3, -1)
    tiles = []
    for a in (rgb, tint(rgb, el), head_on_colours(cos)):
        im = np.where(empty[..., None], bg, a)
        im[~inside] = 255
        pim = Image.fromarray(im.astype(np.uint8))
        dr = ImageDraw.Draw(pim)
        for deg in (30, 60, 90):
            rr_ = 2 * np.sin(np.radians(deg) / 2) / np.sqrt(2) * n / 2
            dr.ellipse([n / 2 - rr_, n / 2 - rr_, n / 2 + rr_, n / 2 + rr_], outline=(120, 120, 120))
        dr.text((n / 2 - 14, n - 14), "front", fill=(0, 0, 0))
        dr.text((n / 2 - 14, 2), "back", fill=(0, 0, 0))
        lr = ("his right", "his left") if which == "top" else ("his left", "his right")
        dr.text((2, n / 2), lr[0], fill=(0, 0, 0))
        dr.text((n - 56, n / 2), lr[1], fill=(0, 0, 0))
        tiles.append(pim)
    out = Image.new("RGB", (len(tiles) * (n + 8), n + 24), "white")
    ImageDraw.Draw(out).text((4, 4), title, fill=(0, 0, 0))
    for i, t in enumerate(tiles):
        out.paste(t, (i * (n + 8), 24))
    return out


def map_panel(a, rows, cols, R, C, label):
    """A crop of a flat map with its grid (every 30 deg up and down, every 45 deg around) and labels."""
    crop = a[rows][:, cols]
    h, w = crop.shape[:2]
    im = Image.new("RGB", (w + 56, h + 40), "white")
    im.paste(Image.fromarray(crop), (50, 20))
    dr = ImageDraw.Draw(im)
    names = {-180: "behind", -90: "his right", 0: "front", 90: "his left", 180: "behind"}
    for k in range(-180, 181, 45):
        c = (k + 180) / 360 * C
        hit = np.nonzero(np.abs(((cols - c + C / 2) % C) - C / 2) < 0.5)[0]
        for x in hit[:1]:
            dr.line([(50 + x, 20), (50 + x, 20 + h)], fill=(40, 40, 40) if k % 90 == 0 else (255, 255, 255))
            dr.text((52 + x, 6), f"{k:+d} {names.get(k, '')}", fill=(0, 0, 0))
    for e in range(90, -91, -30):
        y = int((90 - e) / 180 * R) - rows.start
        if 0 <= y < h:
            dr.line([(50, 20 + y), (50 + w, 20 + y)], fill=(40, 40, 40) if e == 0 else (255, 255, 255))
            dr.text((4, 14 + y), f"{e:+d}", fill=(0, 0, 0))
    dr.text((50, 24 + h), label, fill=(0, 0, 0))
    return im


def photo_map_sheet(key, m, pix, rgb, el, cos, path):
    """In context (the photo itself) and close up (its flat map at full size): colour, elements, how head-on."""
    R, C = pix.shape
    seen = pix >= 0
    occ_c = np.nonzero(seen.any(0))[0]
    gaps = np.diff(np.r_[occ_c, occ_c[0] + C])                       # the widest empty stretch around him
    k = int(np.argmax(gaps))
    c0, width = (occ_c[k] + gaps[k]) % C, C - gaps[k] + 1
    cols = (np.arange(-20, width + 20) + c0) % C
    occ_r = np.nonzero(seen.any(1))[0]
    rows = slice(max(occ_r.min() - 20, 0), min(occ_r.max() + 21, R))
    empty = ~seen
    chk = ((np.indices((R, C)).sum(0) // 8) % 2).astype(bool)
    bg = np.where(chk, 205, 225).astype(np.uint8)[..., None].repeat(3, -1)
    colour = np.where(empty[..., None], bg, rgb)
    elements = np.where(empty[..., None], bg, tint(rgb, el))
    head_on = np.where(empty[..., None], bg, head_on_colours(cos))
    ys, xs = np.nonzero(m["mask"])
    only_him = np.where(m["mask"][..., None], m["rgb"], 255).astype(np.uint8)   # never the room behind him
    ph = only_him[max(ys.min() - 10, 0):ys.max() + 11, max(xs.min() - 10, 0):xs.max() + 11]
    pim = Image.fromarray(ph)
    s = min(1.0, 700 / pim.height)
    pim = pim.resize((int(pim.width * s), int(pim.height * s)), Image.LANCZOS)
    panels = [map_panel(a, rows, cols, R, C, lab_) for a, lab_ in (
        (colour, f"{key}: its own flat map, its own pixels only (grey checks: this photo does not see it)"),
        (elements, f"{key}: elements" + (" (the anchor element map)" if key == "anchor" else
                                         " (its own element map, case by case; flags show what to look at)")),
        (head_on, f"{key}: how head-on this photo saw each cell (red: edge-on, stretched; green: head-on)"))]
    keys_present = [k_ for k_ in NAMES if (el[seen] == k_).any()]
    w = max(max(p.width for p in panels), pim.width)
    head = Image.new("RGB", (w, pim.height + 24), "white")
    ImageDraw.Draw(head).text((4, 4), f"{key}: {path}  (in context: the photo, only him, reduced to fit)", fill=(0, 0, 0))
    head.paste(pim, (0, 24))
    stack(head, *panels[:2], legend(w, keys_present), panels[2]).save(IMG / f"l0_map_{key}.png")


OUTLINE = {EYE_AND_RING: (95, 65, 255), SHINE: (0, 210, 255), NOSE: (255, 0, 140), MOUTH: (255, 140, 0),
           EAR_INSIDE: (255, 0, 255), HOCK: (0, 170, 170), NOSE_FUR: (0, 190, 0)}


def photo_features_picture(key, m, el):
    """Each place looked at in this photo, at full resolution and up: the photo (only him) | each element's outline
    over it. The precision-protocol check, for the owner."""
    f = PHOTO_FEATURES.get(key, {})
    if not f:
        return
    rgb = np.where(m["mask"][..., None], m["rgb"], 255).astype(np.uint8)        # never the room behind him
    H, W = el.shape
    places = [(f"eye {i + 1}", b) for i, b in enumerate(f.get("eyes", []))]
    if "nose" in f:
        bs = [f["nose"]] + ([f["mouth"]] if "mouth" in f else [])
        places.append(("nose and mouth", (min(b[0] for b in bs) - 25, min(b[1] for b in bs) - 25,
                                          max(b[2] for b in bs) + 25, max(b[3] for b in bs) + 25)))
    places += [(f"ear {i + 1}", b) for i, b in enumerate(f.get("ears", []))]
    places += [(f"peet {i + 1}", b) for i, b in enumerate(f.get("peets", []))]
    panels = []
    for name, (x0, y0, x1, y1) in places:
        x0, y0, x1, y1 = max(x0 - 10, 0), max(y0 - 10, 0), min(x1 + 10, W), min(y1 + 10, H)
        sc = 3 if max(x1 - x0, y1 - y0) <= 230 else 2
        ph = np.kron(rgb[y0:y1, x0:x1], np.ones((sc, sc, 1), np.uint8))
        over = ph.copy()
        for code, col in OUTLINE.items():
            mk = np.kron((el[y0:y1, x0:x1] == code).astype(np.uint8), np.ones((sc, sc), np.uint8)).astype(bool)
            over[mk & ~ndi.binary_erosion(mk)] = col
        both = np.concatenate([ph, np.full((ph.shape[0], 6, 3), 255, np.uint8), over], 1)
        im = Image.new("RGB", (both.shape[1], both.shape[0] + 18), "white")
        im.paste(Image.fromarray(both), (0, 18))
        ImageDraw.Draw(im).text((2, 3), f"{key} {name}: x {x0}-{x1}, y {y0}-{y1}, shown x{sc} (photo | outlines)",
                                fill=(0, 0, 0))
        panels.append(im)
    rows, row, w = [], [], 0
    for im in panels:                                                  # rows no wider than about 2000 px
        if row and w + im.width > 2000:
            rows.append(row); row, w = [], 0
        row.append(im); w += im.width + 10
    rows.append(row)
    keys = [k for k in OUTLINE if (el == k).any()]
    width = max(sum(i.width + 10 for i in r) for r in rows)
    leg = Image.new("RGB", (width, 20 * len(keys) + 26), "white")
    d = ImageDraw.Draw(leg)
    import pixel_models as px
    d.text((4, 4), f"{key}: {px.PHOTOS[key]['path']}  outlines, each element's own colour:", fill=(0, 0, 0))
    for i, k in enumerate(keys):
        d.rectangle([6, 24 + 20 * i, 26, 38 + 20 * i], outline=OUTLINE[k], width=3)
        d.text((34, 25 + 20 * i), NAMES[k], fill=(0, 0, 0))
    ims = [leg]
    for r in rows:
        im = Image.new("RGB", (sum(i.width + 10 for i in r), max(i.height for i in r) + 8), "white")
        x = 0
        for i in r:
            im.paste(i, (x, 0)); x += i.width + 10
        ims.append(im)
    stack(*ims).save(IMG / f"l0_features_{key}.png")


def flat_maps(A):
    """Every real photo's own flat map (the anchor and data/photos/by_angle; 02 is held out of the model and has no
    placement yet)."""
    import pixel_models as px
    box = px.his_box()
    centre = np.asarray(box["centre_cm"])
    moves = json.loads((CACHE / "stage_a_moves.json").read_text())["moves"] \
        if (CACHE / "stage_a_moves.json").exists() else {}
    fur_C99 = np.percentile(np.hypot(A["Lab"][..., 1], A["Lab"][..., 2])[A["him"] & (A["reg"] != 0)], 99)
    his_px_anchor = int(A["him"].sum())
    report = dict(cell_deg=MAP_DEG, rows="straight up (row 0) to straight down",
                  columns="from behind him (-180), his right (-90), his front (0), his left (+90), to behind (+180)",
                  centre_cm=[round(float(v), 3) for v in centre], photos={})
    for key in px.PHOTOS:
        m, pix, rep, (X, pid, r) = photo_map(key, box, centre, moves)
        el_px = np.zeros(m["mask"].shape, np.uint8)
        measured = None
        if key == "anchor":
            el_px[A["him"]] = A["el"][A["him"]]
        else:
            el_px, measured = photo_elements(key, m, fur_C99, his_px_anchor)
            measured["cut_off_by_its_box_px"] = cut_off_by_boxes(key, m, fur_C99, his_px_anchor, el_px)
            np.savez_compressed(CACHE / f"l0_elements_{key}.npz", el=el_px)
            photo_features_picture(key, m, el_px)
        rgb, el, cos = map_layers(m, pix, el_px)
        R, C = pix.shape
        area = map_area(R) * np.ones((1, C))
        seen = pix >= 0
        tot = area.sum()
        photo_map_sheet(key, m, pix, rgb, el, cos, px.PHOTOS[key]["path"])
        rounds = {}
        E = 90 - (np.arange(R) + 0.5) * MAP_DEG
        for which, cap in (("top", E >= 45), ("underneath", E <= -45)):
            capm = cap[:, None] & np.ones((1, C), bool)
            share = float(area[capm & seen].sum() / area[capm].sum())
            rounds[which] = round(share, 3)
            if share >= ROUND_MIN_SHARE:
                rp, inside = round_pix(X, pid, r, centre, which)
                round_picture(m, el_px, rp, inside, which,
                              f"{key}: his {which}, from this photo's own points (equal-area, pole in the middle, "
                              "rings every 30 deg): colour | elements | how head-on").save(
                    IMG / f"l0_round_{which}_{key}.png")
        np.savez_compressed(CACHE / f"l0_map_{key}.npz", pix=pix, cos=cos.astype(np.float32))
        report["photos"][key] = dict(
            photo=px.PHOTOS[key]["path"], his_pixels=int(m["mask"].sum()),
            share_of_all_directions_percent=round(float(100 * area[seen].sum() / tot), 2),
            of_that_seen_head_on_percent=round(float(100 * area[seen & (cos > MAP_HEAD_ON)].sum()
                                                     / max(area[seen].sum(), 1e-9)), 1),
            his_pixels_shown=int(len(np.unique(pix[seen]))), pole_caps_seen=rounds,
            elements_in_the_photo=counts(el_px, m["mask"]),
            elements_on_its_map={NAMES[k]: int((el[seen] == k).sum()) for k in NAMES if (el[seen] == k).any()},
            **({} if measured is None else dict(where_looked=PHOTO_FEATURES.get(key, {}), measured=measured)), **rep)
        print(f"  {key}: {report['photos'][key]['share_of_all_directions_percent']}% of directions, "
              f"{report['photos'][key]['of_that_seen_head_on_percent']}% of that head-on", flush=True)
    return report


# ---------------------------------------------------------------------------------------------- his white
ANCHOR_PX_PER_CM = 54.3             # measured: neighbouring anchor pixels on his face are 0.0184 cm apart (median)
WHITE_SIGMA_CM = 0.5                # how lit his fur is: its lightness over about this much (single hairs averaged)
WHITE_TOP_PCT = 5                   # his most directly lit normal fur: the brightest this share of it
WHITE_TRIM_PCT = (10, 90)           # his white: the mean (linear light) of those, between these lightness percentiles


def to_linear(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(v):
    v = np.clip(np.asarray(v, float), 0, 1)
    return 255.0 * np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def most_lit_white(rgb, fur, sigma_px):
    """The owner's rule (2026-12-08): his white is the average colour of the parts of him that look the most
    directly lit, never assumed pure white. Returns the white (sRGB 0-255), its spread, and the pixels used."""
    L = lab(rgb)[..., 0]
    Lb = smooth_inside(L, fur, sigma_px)
    top = fur & (Lb >= np.percentile(Lb[fur], 100 - WHITE_TOP_PCT))
    lo, hi = np.percentile(L[top], WHITE_TRIM_PCT)
    use = top & (L >= lo) & (L <= hi)
    lin = to_linear(rgb[use])
    white = to_srgb(lin.mean(0))
    Lab_w = lab(white[None, None] )[0, 0]
    labs = lab(rgb[use][None])[0]
    layers = {}
    for name, q in (("bluer / more lavender (10% by b*)", 10), ("middle", 50), ("warmer (90% by b*)", 90)):
        sel = labs[:, 2] <= np.percentile(labs[:, 2], q) if q < 50 else (
            labs[:, 2] >= np.percentile(labs[:, 2], q) if q > 50 else
            np.abs(labs[:, 2] - np.median(labs[:, 2])) <= np.std(labs[:, 2]) / 4)
        layers[name] = [int(round(v)) for v in to_srgb(to_linear(rgb[use][sel]).mean(0))]
    return dict(srgb=[int(round(v)) for v in white], hex="#%02x%02x%02x" % tuple(int(round(v)) for v in white),
                lab=[round(float(v), 1) for v in Lab_w], linear=[round(float(v), 4) for v in lin.mean(0)],
                pixels=int(use.sum()), layers_as_photographed=layers), use


def photo_fur(key):
    """Another photo's normal fur: its own element map's plain fur (written by flat_maps), away from his edge."""
    import pixel_models as px
    m = px.load(key)
    el = np.load(CACHE / f"l0_elements_{key}.npz")["el"]
    return m, (el == FUR) & (m["inner"] > EDGE_PX + 2)


def his_white(A):
    """His white from the anchor (the master), and the same measurement in every other real photo: those differ
    by each photo's light and camera (exposure and white balance), which the light step fits; the anchor's
    defines his true white."""
    import pixel_models as px
    fur = (A["el"] == FUR) & (A["inner"] > 20)
    W, use = most_lit_white(A["rgb"], fur, WHITE_SIGMA_CM * ANCHOR_PX_PER_CM)
    W["where"] = {REGION_NAMES.get(int(r), "other"): int((use & (A["reg"] == r)).sum())
                  for r in np.unique(A["reg"][use])}
    per = {}
    for k in [k for k in px.PHOTOS if k != "anchor"]:
        m, f = photo_fur(k)
        scale = ANCHOR_PX_PER_CM * np.sqrt(m["mask"].sum() / A["him"].sum())   # rough: by his size in the photo
        w, u = most_lit_white(m["rgb"], f, WHITE_SIGMA_CM * scale)
        per[k] = dict(photo=px.PHOTOS[k]["path"], srgb=w["srgb"], lab=w["lab"], pixels=w["pixels"])
    return dict(rule="his most directly lit normal fur in the anchor: the brightest %d%% of his fur by its "
                     "lightness over %.1f cm, then the mean in linear light between the %d%% and %d%% by lightness"
                     % (WHITE_TOP_PCT, WHITE_SIGMA_CM, *WHITE_TRIM_PCT),
                his_white=W, same_measurement_in_the_other_photos=per), use


def white_picture(A, Wd, use):
    rgb = A["rgb"]
    ys, xs = np.nonzero(A["him"])
    y0, y1, x0, x1 = ys.min() - 10, ys.max() + 10, xs.min() - 10, xs.max() + 10
    shown = rgb.astype(float).copy()
    shown[~use & A["him"]] = shown[~use & A["him"]] * 0.45 + 255 * 0.0
    edge = use & ~ndi.binary_erosion(use)
    shown[ndi.binary_dilation(edge)] = (230, 0, 160)
    left = Image.fromarray(shown[y0:y1, x0:x1].astype(np.uint8))
    h = left.height
    panel = Image.new("RGB", (560, h), "white")
    dr = ImageDraw.Draw(panel)
    w = Wd["his_white"]
    dr.text((10, 8), "his white (the anchor's most directly lit fur, magenta outline):", fill=(0, 0, 0))
    dr.rectangle([10, 28, 270, 228], fill=tuple(w["srgb"]), outline=(0, 0, 0))
    dr.text((280, 40), f"sRGB {w['srgb']}  {w['hex']}", fill=(0, 0, 0))
    dr.text((280, 58), f"L* a* b* {w['lab']}", fill=(0, 0, 0))
    dr.text((280, 76), f"{w['pixels']} pixels", fill=(0, 0, 0))
    y = 250
    dr.text((10, y), "its layers, as photographed:", fill=(0, 0, 0)); y += 18
    for name, c in w["layers_as_photographed"].items():
        dr.rectangle([10, y, 110, y + 40], fill=tuple(c), outline=(0, 0, 0))
        dr.text((120, y + 12), f"{name}: {c}", fill=(0, 0, 0)); y += 48
    y += 10
    dr.text((10, y), "the same measurement in the other photos (their own light and camera):", fill=(0, 0, 0))
    y += 18
    for i, (k, v) in enumerate(Wd["same_measurement_in_the_other_photos"].items()):
        cx, cy = 10 + (i % 3) * 180, y + (i // 3) * 70
        dr.rectangle([cx, cy, cx + 60, cy + 50], fill=tuple(v["srgb"]), outline=(0, 0, 0))
        dr.text((cx + 66, cy + 6), k, fill=(0, 0, 0))
        dr.text((cx + 66, cy + 22), str(v["srgb"]), fill=(0, 0, 0))
    out = Image.new("RGB", (left.width + panel.width, h), "white")
    out.paste(left, (0, 0)); out.paste(panel, (left.width, 0))
    out.save(IMG / "l0_his_white.png")


# ---------------------------------------------------------------------------------------------- the review sheet


SPOTS_REVIEW = ROOT / "docs/images/review/2026-12-09_spots_peets_eyes.png"


def spots_review():
    """The review sheet for his peets and eyes, spot by spot (Sensitive Bnuy Areas, METHOD §3): every decision in
    tools/light_spots.py, numbered on the pictures as in the text. From the cached element maps and l0.json."""
    import review_sheet as rs
    from light_spots import MATCH_PX
    import pixel_models as px
    el = {k: np.load(CACHE / f"l0_elements_{k}.npz")["el"] for k in PHOTO_FEATURES}
    meas = {k: v["measured"] for k, v in json.loads((OUT / "l0.json").read_text())["flat_maps"]["photos"].items()
            if k in PHOTO_FEATURES}
    TEAL, ORANGE, VIOLET, YELLOW = (0, 170, 170), (255, 120, 0), (95, 65, 255), (255, 200, 0)

    def peets(key, labels):
        inner = px.load(key)["inner"]
        bg = (el[key] == EDGE) & (inner > EDGE_PX)
        spots = meas[key].get("hock_marks", []) + [g for g in meas[key].get("outline_gaps", []) if g["sensitive"]]
        # one number per place: spots found by both rules (a gap in his outline and a mark on his peet), or pieces of
        # one thing, within MATCH_PX of each other and decided the same, share a number and a line
        groups = []
        for d in sorted(spots, key=lambda d: (d["at_px"][1], d["at_px"][0])):
            for g in groups:
                if g[0]["decision"] == d["decision"] and any(
                        np.hypot(d["at_px"][0] - e["at_px"][0], d["at_px"][1] - e["at_px"][1]) <= MATCH_PX for e in g):
                    g.append(d); break
            else:
                groups.append([d])
        lines, nums = [], []
        for n, g in enumerate(groups, 1 + labels):
            whys = [e["why"] for e in g if "deepest_px" not in e] + [e["why"] for e in g if "deepest_px" in e]
            why = "; also ".join(dict.fromkeys(whys))                  # its mark's reason first, each reason once
            lines.append(f"{n} ({int(g[0]['at_px'][0])}, {int(g[0]['at_px'][1])}): {g[0]['decision'].upper()}, {why}")
            for b in PHOTO_FEATURES[key]["peets"]:
                inb = [e["at_px"] for e in g if b[0] <= e["at_px"][0] < b[2] and b[1] <= e["at_px"][1] < b[3]]
                if inb:                                                # at a point on the spot itself
                    nums.append((float(inb[0][0]), float(inb[0][1]), n))
        views = [rs.view(key, b, [(el[key] == HOCK, TEAL, "on his peet: not touched"),
                                  (bg, ORANGE, "the background showing through his fur: left out, like his edge")],
                         scale=3, label=f"{key}, peet {i + 1}:", context=(i == 0),
                         numbers=[n for n in nums if b[0] <= n[0] < b[2] and b[1] <= n[1] < b[3]])
                 for i, b in enumerate(PHOTO_FEATURES[key]["peets"])]
        return views, lines

    v08, l08 = peets("08", 0)
    v03, l03 = peets("03", 0)
    v07, l07 = peets("07", len(l03))
    eyes, elines = [], []
    for key in ("17", "08", "03", "07", "09", "04"):
        for i, b in enumerate(PHOTO_FEATURES[key]["eyes"]):
            pieces = meas[key]["eyes"][i]["bright_pieces_inside_its_shape"]
            if not pieces:
                continue
            x0, y0, x1, y1 = b
            eye = np.zeros(el[key].shape, bool)
            eye[y0:y1, x0:x1] = el[key][y0:y1, x0:x1] == EYE_AND_RING
            yy_, xx_ = np.mgrid[-6:7, -6:7]
            shape = ndi.binary_fill_holes(ndi.binary_closing(eye, structure=xx_ ** 2 + yy_ ** 2 <= 36))
            pale = (el[key] == FLAG_BRIGHT) & shape & ~eye
            eyes.append(rs.view(key, b, [(eye, VIOLET, "his eye, its shine, ring and lashes: not touched"),
                                         (pale, YELLOW, "pale fur inside his eye's shape: left as fur")],
                                scale=2 if key != "17" else 4, plain=(key == "17"), context=False,
                                label=f"{key}, eye {i + 1}:"))
            dec = {(p["decision"], p["why"]) for p in pieces}
            elines += [f"{key}, eye {i + 1}: {d.upper()}, {w}" for d, w in sorted(dec)]
    seven = [("06", (346, 221, 467, 365), EAR_INSIDE, "7a) 06's ear"), ("03", (497, 300, 665, 397), EAR_INSIDE,
             "7b) 03's ear"), ("03", (666, 404, 775, 502), EYE_AND_RING, "7c) 03's eye"),
             ("07", (415, 366, 511, 456), EYE_AND_RING, "7d) 07's eye"), ("09", (645, 885, 743, 975), EYE_AND_RING,
             "7e) 09's eye")]
    sev = [rs.view(k, b, [(el[k] == c, VIOLET if c == EYE_AND_RING else (255, 0, 255),
                           "his eye, ring and lashes: not touched" if c == EYE_AND_RING else
                           "his ear's skin: not touched")], scale=3,
                   label=f"{t}:", context=False) for k, b, c, t in seven]
    items = [
        dict(title="08's peets: the blanket taken out, his marks kept", views=v08,
             ask="Each numbered spot, with what I decided and why (the same number on the pictures). Orange: the "
                 "blanket showing through his fur, now left out like his edge (your answer about the first one). "
                 "Teal: on his peet, not touched.\n" + "\n".join(l08) + "\nYour spot (5) is kept as you said. For the "
                 "record: measured, its darkest bit has the colour of his own fur in deep shade rather than the "
                 "blanket's; that dark, right beside his fur, colour cannot settle it, so your call stands. If you "
                 "look again and see a shadowed fold of him there, tell me.\nTell me any number you see differently."),
        dict(title="03's and 07's peets", views=v03 + v07,
             ask="The same, for 03 (from his right) and 07 (from his left). 07's peet had no marks before: the rule "
                 "only looked well inside a peet, assuming darker bits at its edge were shade; it now looks near the "
                 "edges too (nails, toes).\n" + "\n".join(l03 + l07) + "\nTell me any number you see differently."),
        dict(title="His eyes: the shine in 17, and pale bits left as fur", views=eyes,
             ask="17's right eye: its shine is now part of his eye (your answer). Elsewhere the same rule also found "
                 "pale bits inside his eyes' shapes; I looked at each: they are pale fur between his lashes and "
                 "along his rims, not glints, so they stay fur (yellow).\n" + "\n".join(elines)),
        dict(title="Item 7, decided with caution", views=sev,
             ask="You left these to me. In each I could not tell, so by the new law (when unsure, not touched) each "
                 "box was made bigger and the part stays not touched: 7a) the slit at 06's ear base, 7b) the parting "
                 "below 03's ear skin, 7c) and 7d) the folds by 03's and 07's eyes, 7e) the streak above 09's "
                 "lashes. Tell me if any should be fur."),
    ]
    return rs.build("Please look at these: his peets and eyes, spot by spot", [
        "First pass, not yet verified by you. check.py does not exist, so nothing here is claimed to match.",
        "Photos used, each on its own: by_angle 08, 03, 07 (peets), 17, 08, 03, 07, 09, 04 (eyes), 06, 03, 07, 09 "
        "(item 7). Every decision is in tools/light_spots.py with its reason. 10's 45 paw marks are all kept, as you "
        "said. His ears are next, with the same care.",
        "In each close-up: outlined on the photo | the same without lines; the small picture of him shows where it "
        "is (red box)."], items, SPOTS_REVIEW)


EARS_REVIEW = ROOT / "docs/images/review/2026-12-10_ears.png"


def ears_review():
    """The review sheet for his ears, spot by spot (Sensitive Bnuy Areas, METHOD §3): his ear skin with the faint
    pink at its edge, and his ears' darker zones, each decision in tools/light_spots.py numbered on the pictures as in
    the text; then the question of his ears' fur colour. From the cached element maps and l0.json."""
    import review_sheet as rs
    from light_spots import MATCH_PX
    import pixel_models as px
    keys = ("08", "03", "07", "04", "06", "05")
    el = {k: np.load(CACHE / f"l0_elements_{k}.npz")["el"] for k in keys}
    meas = {k: v["measured"] for k, v in json.loads((OUT / "l0.json").read_text())["flat_maps"]["photos"].items()
            if k in keys}
    MAGENTA, BLUE, BROWN, GREY, YELLOW = (255, 0, 255), (0, 150, 255), (170, 85, 0), (90, 90, 90), (255, 200, 0)
    skin_views, skin_lines, mark_views, mark_lines, n = [], [], [], [], 0
    fur_rows, pending = [], []

    def numbered(entries):
        """Lines for (number, label, size, decision, why): numbers sharing a decision and reason on one line."""
        out, seen = [], {}
        for num, label, size, dec, why in entries:
            seen.setdefault((dec, why), []).append((num, label, size))
        for (dec, why), v in seen.items():
            nums = ", ".join(str(q) for q, _, _ in v)
            if len({lb for _, lb, _ in v}) == 1:
                sizes = [sz for _, _, sz in v if sz]
                labels = v[0][1] + (": " + ", ".join(sizes) if sizes else "")
            else:
                labels = "; ".join(lb + (f", {sz}" if sz else "") for _, lb, sz in v)
            out.append(f"{nums} ({labels}): {dec.upper()}, {why}")
        return out
    for key in keys:
        m = px.load(key)
        mask, inner = m["mask"], m["inner"]
        H, W = mask.shape
        Lab = lab(m["rgb"])
        a_s = smooth_inside(Lab[..., 1], mask, 3.0)
        white_a = float(np.median(a_s[mask & (inner > 20)]))
        bg = (el[key] == EDGE) & (inner > EDGE_PX)
        two = len(PHOTO_FEATURES[key]["ears"]) > 1
        for i, b in enumerate(PHOTO_FEATURES[key]["ears"]):
            name_ = f"{key}, ear {i + 1}" if two else key
            skin, faint, dd = ear_skin(a_s, Lab[..., 0], box_mask(H, W, b) & mask, inner, mask, white_a)
            kept = el[key] == EAR_INSIDE
            hairs = dd.get("_hairs", np.zeros_like(skin)) & np.isin(el[key], (FUR, EAR_FUR))
            d = meas[key]["ear_insides"][i]
            if skin.any():
                nums, entries = [], []
                for kind, name in (("skin", "pieces"), ("faint pink", "faint_pink_beside_it")):
                    for e in d.get(name, []):
                        n += 1
                        nums.append((e["at_px"][0], e["at_px"][1], n))
                        entries.append((n, f"{name_}, {kind}", f"{e['px']} px", e["decision"], e["why"]))
                skin_lines += numbered(entries)
                small = {**{f"skin: {k}": v for k, v in d.get("small_pieces", {}).items()},
                         **{f"faint pink: {k}": v for k, v in d.get("small_faint_pink_beside_it", {}).items()}}
                if small:
                    skin_lines.append(f"   {name_}, bits under 15 px between the hairs: " + ", ".join(
                        f"{v} {k}" for k, v in small.items()))
                skin_views.append(rs.view(key, b, [(kept & skin, MAGENTA, "his ear's pink skin: not touched"),
                                                   (kept & faint, BLUE, "the faint pink at its soft edge: not "
                                                                        "touched"),
                                                   (hairs, YELLOW, "brighter hairs over his skin: fur (your rule: "
                                                                   "'the actual furry bits of his ears are still "
                                                                   "furs')")],
                                          scale=3, label=f"{name_}:", context=True, numbers=nums))
            # his ears' darker zones: one number per place (marks near each other decided the same share it),
            # numbered after all the skin
            marks = [e for e in meas[key]["ear_marks"] if e["box"] == list(b)]
            groups = []
            for e in sorted(marks, key=lambda e: (e["at_px"][1], e["at_px"][0])):
                for g in groups:
                    if g[0]["decision"] == e["decision"] and g[0]["why"] == e["why"] and any(
                            np.hypot(e["at_px"][0] - q["at_px"][0], e["at_px"][1] - q["at_px"][1]) <= 2 * MATCH_PX
                            for q in g):
                        g.append(e); break
                else:
                    groups.append([e])
            if groups:
                pending.append((key, b, name_, groups, kept, bg))
            # his ear's fur against the head fur right beside it, in about the same light (the question in item 3)
            ear_fur = box_mask(H, W, b) & np.isin(el[key], (FUR, EAR_FUR)) & (inner > EDGE_PX + 2)
            any_ear = np.zeros((H, W), bool)
            for bb in PHOTO_FEATURES[key]["ears"]:
                any_ear |= box_mask(H, W, bb)
            far = ndi.distance_transform_edt(~box_mask(H, W, b))
            beside = (el[key] == FUR) & (inner > 20) & ~any_ear & (far > 10) & (far <= 60)
            if ear_fur.sum() > 200 and beside.sum() > 200:
                fur_rows.append((name_, [round(float(np.median(Lab[..., c][ear_fur])), 1) for c in range(3)],
                                 [round(float(np.median(Lab[..., c][beside])), 1) for c in range(3)],
                                 np.median(m["rgb"][ear_fur], 0), np.median(m["rgb"][beside], 0)))
    for key, b, name_, groups, kept, bg in pending:
        nums, entries = [], []
        for g in groups:
            n += 1
            entries.append((n, name_, "", g[0]["decision"], g[0]["why"]))
            nums.append((g[0]["at_px"][0], g[0]["at_px"][1], n))
        mark_lines += numbered(entries)
        mark_views.append(rs.view(key, b, [(el[key] == EAR_MARK, BROWN, "his ears' darker marking: not touched"),
                                           (kept, MAGENTA, "his ear's pink skin: not touched"),
                                           (bg, GREY, "the background showing between his hair tips: left out, "
                                                      "like his edge")],
                                  scale=3, label=f"{name_}:", context=True, numbers=nums))
    fur_text = "; ".join(f"{nm}: L* {e[0]:.0f} against {w[0]:.0f}, a* {e[1]:+.1f} against {w[1]:+.1f}"
                         for nm, e, w, _, _ in fur_rows)
    sw = []
    for nm, _, _, ce, cw in [r for r in fur_rows if r[0] in ("03", "05, ear 1")]:
        sw += [rs.swatch(ce, f"{nm}: his ear's fur (middle)"), rs.swatch(cw, f"{nm}: the head fur beside it")]
    items = [
        dict(title="His ears' pink skin, now measured against the fur right around it", views=skin_views,
             ask="Your words: 'The flesh is thinner, the fur is wispier.' The edge of his ear skin was set half way "
                 "between the skin's pink and the fur in its search box; a bigger box took in whiter head fur and "
                 "moved the edge, so the box was deciding (lesson 46). It is now measured against the ear fur in a "
                 "ring around the skin, which is itself a little pink: his thin skin glows through his wispy ear fur. "
                 "That made the skin's edge a little tighter, so the paler pink at its soft edge (blue) is now found "
                 "too, and I looked at each piece of it: all of it is his skin seen through the hairs, kept like the "
                 "skin.\nOne thing moved the other way, and you should know: the line between his skin and a "
                 "brighter hair over it (half way between their lightness) is now measured against that same ear "
                 "fur, which is greyer than the box's fur was, so it came down a little. 331 pixels that were kept "
                 "as skin are now hairs over it, so fur (08: 150, 03: 149, 04: 32; on average 0.6 L* brighter "
                 "than the line; yellow, with every other hair over his skin). If you would rather the "
                 "hairs right at that line stay with the skin, tell me.\n" + "\n".join(skin_lines) +
                 "\nTell me any number you see differently."),
        dict(title="His ears' darker grey-brown marking, spot by spot", views=mark_views,
             ask="Your words: 'that little brown spot is probably just there for the same reason he has the little "
                 "eye marks.' The peets' rule (a core clearly darker than the fur around it, its edge half way) now "
                 "looks over each ear, outside the skin. Every darker zone it found is listed, one number per place, "
                 "with what I decided and why. All of it is kept as photographed (brown), except where the dark "
                 "brown background shows between his white hair tips at his outline (grey: left out, like his edge; "
                 "I looked at each up close). Some of the darker zones inside his ear's fold (06) may be partly "
                 "shade rather than marking; when unsure, not touched. At the bottom of four ears the darker zones "
                 "ran on past their search boxes (03, 07, both of 06's), so those boxes were made taller and each "
                 "zone decided whole. That brought in the dark pinkish-brown spot at the base of 06's near ear, "
                 "which was only flagged 'darker' before: it is as pink as his ear skin and joined to it by bits "
                 "between the hairs, so it is now his ear skin (likely where his ear opens), not touched.\n" +
                 "\n".join(mark_lines) +
                 "\nIn the front photo the same rule finds nothing on his ears (the darkest zone is 8 L* darker than "
                 "the fur around it, short of the 10 it needs).\nTell me any number you see differently."),
        dict(title="Question: should his ears' fur keep its own colour?", swatches=sw,
             ask="His ears' fur (outside the skin and the marking) is darker (except in 08) and a little pinker than "
                 "the head fur right beside it, which is in about the same light (" + fur_text + "). Darker could be partly "
                 "shade on his ear; pinker is not something shade does (his thin skin glowing through, or the fur's "
                 "own colour). As things stand the light step would treat it as his white fur: the darkness taken "
                 "out as shade, the pink pulled toward his white. Two ways:\n"
                 "a) Like the pink fur around his nose: his ears' fur becomes its own part; the light comes out of "
                 "it, its own colour is kept. My recommendation: your 'little brown spot' answer suggests his ears' "
                 "colour is his own, not the light's.\n"
                 "b) Leave it as his white fur: the light step decides how much of its darkness is shade.\n"
                 "Nothing is lost either way before the light step (L1) runs."),
    ]
    return rs.build("Please look at these: his ears, spot by spot", [
        "First pass, not yet verified by you. check.py does not exist, so nothing here is claimed to match.",
        "Photos used, each on its own: by_angle 08, 03, 07, 04, 06 (his ear skin), 03, 07, 04, 06, 05 (his ears' "
        "darker zones), and the front photo's ears. Every decision is in tools/light_spots.py with its reason.",
        "In each close-up: outlined on the photo | the same without lines; the small picture of him shows where it "
        "is (red box)."], items, EARS_REVIEW)


def main(argv) -> int:
    if argv and argv[0] == "spots":                                    # only the spot sheet, from the caches
        print(spots_review())
        return 0
    if argv and argv[0] == "ears":                                     # only the ears' sheet, from the caches
        print(ears_review())
        return 0
    if not argv or argv[0] != "l0":
        print(__doc__)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    A = anchor_elements()
    np.savez_compressed(CACHE / "l0_anchor_elements.npz", el=A["el"], reg=A["reg"])
    l0_anchor_pictures(A)
    doc = dict(about=__doc__.split("\n\n")[0], status="L0 first pass, for the owner's review",
               photo=str(ANCHOR.relative_to(ROOT)), his_pixels=int(A["him"].sum()),
               elements=counts(A["el"]), measured=A["measured"],
               elements_by_part={REGION_NAMES[r]: counts(A["el"], A["reg"] == r) for r in REGION_NAMES})
    doc["flat_maps"] = flat_maps(A)
    Wd, use = his_white(A)
    white_picture(A, Wd, use)
    doc["his_white"] = Wd
    (OUT / "l0.json").write_text(json.dumps(doc, indent=1))
    print(json.dumps(doc["elements"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
