"""Measure one photo of Prince that is not the anchor (docs/MORE_PHOTOS.md §9, steps 2-3). Nothing is placed yet.

For each photo, the same way as the anchor was measured:
- HIS OUTLINE, FOR MEASURING ONLY (CLAUDE.md rule 1: it is never made into the model). The same rule as the
  anchor's body edge (tools/body_outline.py, gentle sides): how much of each pixel is him, relative to the solid
  fur right next to it and to the background right next to it (here a dark blanket, so the photo's shadows are
  allowed for: shadowed fur is measured against shadowed fur); the 50% level; anything narrower than a 9 px disk
  removed (single hairs, whiskers); holes filled; smoothed to 2 px RMS. His outermost 4 px count as not seen.
- HIS SURFACE: MoGe-2 in the photo's own camera (its own lens; the picture's centre straight ahead), nothing
  invented (tools/visible_depth.py). Its size is the model's own guess until the photo is placed: the size comes
  from his biology then (MORE_PHOTOS §3.4).
- WHAT IT SEES WELL: the quality score (MORE_PHOTOS §4): the size of one of its pixels on his surface (distance /
  lens / cos of the viewing angle), smaller is better.
- THE LANDMARKS IT SHARES WITH THE ANCHOR, named the same, each found by a rule (or said to be not visible).

Usage: python tools/photo_measure.py [--measure]   (--measure reruns MoGe-2; ~10 min on this machine's CPU)
  -> data/scene/photos/<photo>.json, data/scene/photos/<photo>_moge2.png, docs/images/space/photo_<photo>_*.png
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import body_outline as bo  # noqa: E402
import edge_tiles as et  # noqa: E402
import his_variation as hv  # noqa: E402
import visible_depth as vd  # noqa: E402

OUT = ROOT / "data/scene/photos"
IMG = ROOT / "docs/images/space"
CACHE = ROOT / ".cache"          # MoGe-2's raw output (large; not committed: see .gitignore)
SOLID_R = bo.SOLID_R_SIDES       # 9 px: as the anchor's furry sides
SIDE_RMS = bo.SIDE_RMS           # 2 px
INNER, OUTER = 14, 14            # px inside / outside the rough outline where solid fur / background are read
RING = (20, 60)                  # px outside a first rough outline: the background next to him
FOOTPRINT_EDGE_ON = 80.0         # deg: steeper than this the photo sees him edge-on (its score is not used)

BELLY = "data/photos/by_angle/10_underneath/10_bottom_up.webp"
# Rough boxes (x0, y0, x1, y1): only WHERE TO LOOK, read off the photo.
PHOTOS = {
    BELLY: dict(
        nose_box=(500, 200, 660, 320),
        not_visible={
            "eyes": "only slivers of their lower edges at the top of his head (as on 17_from_below_da_boss)",
            "ears": "behind his head",
            "peet_bottoms": "the anchor's peet bottoms are where his front peets meet the floor; here he is on "
                            "his back",
        },
        sees="his underside, the anchor's blind side: chin from below, all four peets' undersides, belly",
    ),
}


def rough(L, level):
    """Rough body (only to say where solid fur and background are read; not his outline)."""
    return ndi.binary_fill_holes(et.largest(L > level))


def local(values, where):
    """Local mean of `values` over the pixels `where`, filled outwards at growing scales (as body_outline.coverage)."""
    est = None
    for s in (20, 40, 80):
        num = ndi.gaussian_filter(np.where(where, values, 0.0), s)
        den = ndi.gaussian_filter(where.astype(float), s)
        e = np.where(den > 1e-4, num / np.maximum(den, 1e-9), np.nan)
        est = e if est is None else np.where(np.isnan(est), e, est)
    return np.nan_to_num(est, nan=float(np.median(values[where])))


def background_level(L):
    """The brightest background next to him: the 99.9th percentile of a ring 20-60 px outside a first rough outline
    (Otsu), with strands (whiskers, hairs) removed first as for the anchor (grey opening, r = 4). Anything brighter
    is him (or one of his hairs). Otsu alone cut through his shadowed fur (between his hind peets: 2026-12-04)."""
    from skimage.filters import threshold_otsu
    first = rough(L, threshold_otsu(L))
    dout = ndi.distance_transform_edt(~first)
    ring = (dout > RING[0]) & (dout < RING[1])
    return float(np.percentile(ndi.grey_opening(L, footprint=et.disk(bo.STRAND_R))[ring], 99.9))


def coverage(rgb):
    """0..1: how much of each pixel is him, between the background next to it and the solid fur next to it."""
    L = rgb.astype(float).mean(-1)
    body = ndi.binary_fill_holes(et.largest(ndi.binary_opening(L > background_level(L), et.disk(6))))
    fur = local(L, ndi.binary_erosion(body, et.disk(INNER)))
    bg = local(L, ~ndi.binary_dilation(body, et.disk(OUTER)))
    a = np.clip((L - bg) / np.maximum(fur - bg, 25.0), 0, 1)
    return a, body


def outline(rgb):
    """His outline for measuring: (curve (N, 2) in px, mask (H, W), coverage)."""
    from matplotlib.path import Path as MP
    a, body = coverage(rgb)
    curve = bo._curve(bo.solid_body(a, SOLID_R), 0, SIDE_RMS)
    H, W = a.shape
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    mask = MP(curve).contains_points(np.c_[xx.ravel(), yy.ravel()]).reshape(H, W)
    return curve, mask, a


def run_moge2(path, rerun=False):
    """MoGe-2's points (cm, its own camera), its lens, its normals; cached in .cache/ (not committed)."""
    CACHE.mkdir(exist_ok=True)
    f = CACHE / f"moge2_{Path(path).stem}.npz"
    if rerun or not f.exists():
        import torch
        from moge.model.v2 import MoGeModel
        img = Image.open(ROOT / path).convert("RGB")
        model = MoGeModel.from_pretrained(vd.MODELS["moge2"]).eval()
        t = torch.tensor(np.asarray(img, dtype=np.float32) / 255.0).permute(2, 0, 1)
        with torch.no_grad():
            o = model.infer(t, use_fp16=False)
        np.savez_compressed(f, points=o["points"].numpy().astype(np.float32), intrinsics=o["intrinsics"].numpy(),
                            mask=o["mask"].numpy().astype(bool), normal=o["normal"].numpy().astype(np.float32))
    z = np.load(f)
    H, W = z["points"].shape[:2]
    K = np.array(z["intrinsics"], float) * np.array([[W], [H], [1.0]])    # its lens in pixels (x right, y down)
    return dict(P=z["points"].astype(float) * 100.0, N=z["normal"].astype(float),
                focal_px=float(z["intrinsics"][0, 0] * W), K=K, valid=z["mask"])


def footprint(P, N):
    """Size of one pixel on his surface (cm): distance / lens / cos(viewing angle); and the viewing angle (deg)."""
    d = np.linalg.norm(P, axis=-1)
    ray = P / d[..., None]
    n = N / np.linalg.norm(N, axis=-1, keepdims=True)
    cos = np.abs((ray * n).sum(-1))
    return d, np.degrees(np.arccos(np.clip(cos, 0, 1))), cos


def main(argv) -> int:
    path = BELLY
    cfg = PHOTOS[path]
    stem = Path(path).stem
    img = Image.open(ROOT / path).convert("RGB"); rgb = np.asarray(img); H, W = rgb.shape[:2]
    curve, mask, a = outline(rgb)
    seen = vd.inside_band(mask)                                 # outermost 4 px: not seen
    m = run_moge2(path, rerun="--measure" in argv)
    P, N = m["P"], m["N"]
    dist, angle, cos = footprint(P, N)
    cm_per_px = np.where(seen & (angle < FOOTPRINT_EDGE_ON), dist / m["focal_px"] / np.maximum(cos, 1e-6), np.nan)
    # landmarks shared with the anchor
    nose_px, pinker = hv.find_nose(rgb, cfg["nose_box"])
    x0, y0, x1, y1 = cfg["nose_box"]
    grown, _ = hv.find_nose(rgb, (x0 - 40, y0 - 40, x1 + 40, y1 + 40))
    lms = {"nose_y_centre": dict(at_px=np.round(nose_px, 2).tolist(), found=bool(pinker >= hv.NOSE_FOUND),
                                 pinker_than_box_middle=round(pinker, 1),
                                 moved_when_box_grown_40px=round(float(np.hypot(*(grown - nose_px))), 2),
                                 how="the pinkest spot of his nose (CIELAB a*, smoothed 4 px), as on every photo "
                                     "(tools/his_variation.py); on the anchor it lands on nose_y_centre",
                                 at_camera_cm=np.round(vd.point_near(P, nose_px), 3).tolist())}
    OUT.mkdir(parents=True, exist_ok=True)
    a16 = np.where(mask & np.isfinite(dist), np.clip(np.round(dist * 100), 1, 65535), 0).astype(np.uint16)
    Image.fromarray(a16).save(OUT / f"{stem}_moge2.png")
    fp = cm_per_px[np.isfinite(cm_per_px)]
    doc = dict(
        about=__doc__.split("\n\n")[0], photo=path, sees=cfg["sees"],
        outline=dict(rule=f"as the anchor's furry sides: 50% coverage against the fur and the background next to "
                          f"it, anything narrower than a {SOLID_R} px disk removed, holes filled, {SIDE_RMS} px RMS; "
                          f"for MEASURING only (rule 1)", sampled_curve=np.round(curve[::4], 2).tolist(),
                     area_px=int(mask.sum()), bbox_px=[float(curve[:, 0].min()), float(curve[:, 1].min()),
                                                       float(curve[:, 0].max()), float(curve[:, 1].max())]),
        surface=dict(model=vd.MODELS["moge2"], file=f"data/scene/photos/{stem}_moge2.png",
                     units="16-bit: distance from the model's camera to each pixel of him, in 0.01 of the model's "
                           "own cm; 0 = not him",
                     lens_px=round(m["focal_px"], 2), principal_point="the picture's centre (as the model assumes)",
                     size="the model's own guess; set from his biology when the photo is placed",
                     distance_cm=dict(nearest=round(float(np.nanmin(np.where(seen, dist, np.nan))), 2),
                                      median=round(float(np.nanmedian(np.where(seen, dist, np.nan))), 2),
                                      farthest=round(float(np.nanmax(np.where(seen, dist, np.nan))), 2))),
        quality=dict(rule="size of one pixel on his surface = distance / lens / cos(viewing angle) (MORE_PHOTOS §4); "
                          f"outermost {vd.EDGE_INSET_PX} px and steeper than {FOOTPRINT_EDGE_ON:.0f} deg: not seen",
                     cm_per_px=dict(best=round(float(fp.min()), 4), median=round(float(np.median(fp)), 4),
                                    p90=round(float(np.percentile(fp, 90)), 4)),
                     seen_fraction=round(float(np.isfinite(cm_per_px).sum() / mask.sum()), 3)),
        landmarks_shared_with_anchor=lms, not_visible=cfg["not_visible"])
    (OUT / f"{stem}.json").write_text(json.dumps(doc, indent=1))
    pictures(stem, img, curve, mask, a, P, cm_per_px, lms)
    print(json.dumps({k: doc[k] for k in ("surface", "quality", "landmarks_shared_with_anchor")}, indent=1))
    return 0


def pictures(stem, img, curve, mask, a, P, cm_per_px, lms):
    """(1) his measuring outline and landmarks on the photo, (2) edge crops at 3x, (3) the quality map,
    (4) his surface from the side and from above (the model's own camera)."""
    font = ImageFont.load_default()
    im = img.copy(); d = ImageDraw.Draw(im)
    d.line([tuple(p) for p in curve] + [tuple(curve[0])], fill=(255, 60, 60), width=2)
    for k, v in lms.items():
        x, y = v["at_px"]; d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=(0, 255, 255), width=2)
        d.text((x + 9, y - 6), k, fill=(0, 255, 255), font=font)
    im.save(IMG / f"photo_{stem}_outline.png")
    # edge crops at 3x: the edge drawn as a thin line on top of the photo
    crops = [("top (his chin)", (380, 140, 780, 300)), ("his right side", (130, 420, 330, 760)),
             ("his left side", (800, 420, 1000, 760)), ("between his hind peets", (380, 1020, 780, 1220)),
             ("his right hind peet", (220, 980, 520, 1220)), ("his left hind peet", (640, 980, 940, 1220))]
    s = 3; tiles = []
    for name, (x0, y0, x1, y1) in crops:
        t = img.crop((x0, y0, x1, y1)).resize(((x1 - x0) * s, (y1 - y0) * s), Image.LANCZOS)
        dt = ImageDraw.Draw(t)
        c = (curve - [x0, y0]) * s
        dt.line([tuple(p) for p in c] + [tuple(c[0])], fill=(255, 60, 60), width=1)
        dt.rectangle([0, 0, 8 * len(name) + 10, 16], fill=(0, 0, 0)); dt.text((4, 3), name, fill=(255, 255, 255), font=font)
        tiles.append(t)
    Wt = max(t.width for t in tiles); rows = [tiles[i:i + 2] for i in range(0, len(tiles), 2)]
    sheet = Image.new("RGB", (2 * Wt + 10, sum(max(t.height for t in r) + 10 for r in rows)), (255, 255, 255))
    yo = 0
    for r in rows:
        for i, t in enumerate(r):
            sheet.paste(t, (i * (Wt + 10), yo))
        yo += max(t.height for t in r) + 10
    sheet.save(IMG / f"photo_{stem}_edges.png")
    # quality map
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(13, 8))
    ax[0].imshow(img); ax[0].set_title("photo"); ax[0].axis("off")
    ax[1].imshow(np.asarray(img.convert("L")), cmap="gray", alpha=0.5)
    rel = cm_per_px / np.nanmin(cm_per_px)
    q = ax[1].imshow(rel, cmap="viridis_r", vmin=1, vmax=np.nanpercentile(rel, 99))
    ax[1].set_title("how sharply this photo sees each part of him: size of one of its pixels on him\n"
                    "(1 = its sharpest; 2 = half as sharp). Blank: not seen (outermost 4 px, or nearly edge-on)",
                    fontsize=9)
    ax[1].axis("off"); fig.colorbar(q, ax=ax[1], fraction=0.035)
    fig.tight_layout(); fig.savefig(IMG / f"photo_{stem}_quality.png", dpi=90); plt.close(fig)
    # surface: side and top, in the model's own camera (x right, y down, z away)
    seen = vd.inside_band(mask)
    Q = P[seen][::7]
    fig, ax = plt.subplots(1, 3, figsize=(16, 6.5))
    c = Q[:, 2]
    ax[0].scatter(Q[:, 0], -Q[:, 1], c=c, s=0.3, cmap="turbo"); ax[0].set_title("as the camera sees him")
    ax[1].scatter(-Q[:, 2], -Q[:, 1], c=c, s=0.3, cmap="turbo")
    ax[1].set_title("from the picture's right side (camera on the right)")
    ax[2].scatter(Q[:, 0], -Q[:, 2], c=c, s=0.3, cmap="turbo"); ax[2].set_title("from the top of the picture (camera below)")
    for x in ax:
        x.set_aspect("equal"); x.grid(alpha=0.3)
    ax[0].set_xlabel("across"); ax[1].set_xlabel("toward the camera"); ax[2].set_xlabel("across")
    ax[2].set_ylabel("toward the camera")
    fig.suptitle("his measured surface (MoGe-2, its own camera), outermost 4 px left out. Units: the model's own "
                 "guess at size (no size cues here); his real size comes from his biology when the photo is placed")
    fig.tight_layout(); fig.savefig(IMG / f"photo_{stem}_surface.png", dpi=90); plt.close(fig)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
