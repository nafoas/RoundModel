"""His peets from photo 10 (belly up), made bigger to fit the rest of him. The `whole` way, with photo 10 for his belly
(seam_optimizer's default), is IN HIS MODEL, TENTATIVELY (owner, 2026-12-24: "Apply tentatively"; MORE_PHOTOS,
"Pinned: his belly and peets"). The first trial below was not applied.

Started as their own parts: TRIAL, NOT APPLIED
(owner, 2026-12-24: "I say we shouldn't overcomplicate it that much. Let's just try rescaling his little peets until
they fit the rest of his anatomy, then it will equal the same thing anyways").

Why (the Bnuy Belly Audit, tools/belly_audit.py): photo 10's camera is placed too close, so its peets came out too
small (his front peets 4.8 cm apart where the front photo's are 5.8) and 4 cm behind the front photo's: from the
side he had three sets of peets. His peets are a Sensitive Bnuy Area.

On photo 10's points as placed for his model (placed, moved and bent as the build does):
- his peets in photo 10: the four outlines drawn by eye in the audit (belly_audit.PADS; rough, for the owner to
  review), his seen pixels inside each;
- one size for all four: the front photo's front peets' distance apart over photo 10's (their middles, across him);
- each pair made that much bigger about its own middle (his front peets together, his back peets together);
- his front peets then moved, as a pair, to the front photo's: their middles across him the same and their front
  ends together (one set of front peets, no gap); up and down kept (their soles where photo 10 has them);
- his back peets stay where photo 10 has them (the front photo cannot see them);
- the rest of photo 10 (his belly) stays where it is.
In the build (seam_optimizer --peets-trial) his peets come from the fewest photos, the front photo and 10 (owner,
2026-12-20, for his ears: "Sensitive Bnuy Areas should have as few masters as possible"): other photos' points where
10's peets now are, are dropped. The front photo is never touched.

Usage: python tools/seam_optimizer.py --reuse-a --peets-trial (the trial build); python tools/peets_part.py BEFORE.npz
AFTER.npz (its pictures).

That first trial made him worse (cut away from photo 10's belly, its front peets no longer touched him and the build
took most of them out). Second trial, `whole` (owner, 2026-12-24: "Move all of photo 10"; seam_optimizer
--whole-10-trial): photo 10's front peets, nose and mouth all sit about 3.5 cm behind the front photo's, so all of
photo 10 is moved as one piece, by the same rule (its front peets' middles across him and front ends at the front
photo's), and its peets are made bigger where they are, the same size as before, all four about one middle (the fur
between them with them), fading out over FADE_CM into the fur round them, so nothing is cut from him (4 cm: 0.02% of his
fur squeezed below 0.7 of its spacing across him, 4.9% along him, in front of his front peets; 3 cm: 0.7% and 6.4%). (First built
with each pair about its own middle and a 1.5 cm fade: that squeezed 6% of his fur to below 0.7 of its spacing.)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import belly_audit as ba  # noqa: E402
import pixel_models as px  # noqa: E402

KEY = "10"
FRONT_REGIONS = {"his right": 6, "his left": 8}      # the front photo's front peets (the approved peet parts)
OUT = ROOT / "data/scene/overlay/peets_part.json"
FADE_CM = 4.0        # whole: how far beyond his peets its being made bigger fades out (no cut, no seam)


def selection(m):
    """Photo 10's peets: its seen pixels of him inside each outline drawn by eye (belly_audit.PADS)."""
    H, W = m["mask"].shape
    yy, xx = np.mgrid[:H, :W]
    return {n: m["seen"] & m["mask"] & (((xx - cx) / a) ** 2 + ((yy - cy) / b) ** 2 <= 1)
            for n, (cx, cy, a, b) in ba.PADS.items()}


def front_photo_peets(master, placement):
    """The front photo's front peets in his room: each one's middle and its front end (97.5% along +Z)."""
    reg = np.load(px.CACHE / "l0_anchor_elements.npz")["reg"]
    X = px.room(master, placement)
    out = {}
    for side, r in FRONT_REGIONS.items():
        P = X[(reg == r) & master["seen"]]
        P = P[np.isfinite(P).all(1)]
        out[side] = dict(middle=P.mean(0), front=float(np.percentile(P[:, 2], 97.5)))
    return out


def _stats(P):
    return dict(middle=P.mean(0), front=float(np.percentile(P[:, 2], 97.5)),
                wide=float(np.percentile(P[:, 0], 97.5) - np.percentile(P[:, 0], 2.5)),
                long=float(np.percentile(P[:, 2], 97.5) - np.percentile(P[:, 2], 2.5)))


def fade_weights(m, X):
    """whole: how much of his peets' being made bigger each pixel of photo 10 takes: all of it across the area holding
    all four peets (their outlines and the fur between them), nothing beyond FADE_CM from it, a smooth (cosine) fall
    between, by distance in the picture. One area, so the fur between his peets grows with them (none squeezed)."""
    from scipy import ndimage as ndi
    from skimage.morphology import convex_hull_image
    H, W = m["mask"].shape
    yy, xx = np.mgrid[:H, :W]
    d = np.linalg.norm(np.diff(X, axis=1), axis=-1)
    both = m["mask"][:, 1:] & m["mask"][:, :-1]
    cm_per_px = float(np.nanmedian(d[both]))
    pads = np.zeros((H, W), bool)
    for cx, cy, a, b in ba.PADS.values():
        pads |= ((xx - cx) / a) ** 2 + ((yy - cy) / b) ** 2 <= 1
    area = convex_hull_image(pads)
    dist = ndi.distance_transform_edt(~area) * cm_per_px
    w = np.where(dist <= FADE_CM, 0.5 * (1 + np.cos(np.pi * np.minimum(dist, FADE_CM) / FADE_CM)), 0.0)
    return w, cm_per_px


def placed(Xk, m, master, master_placement, how="peets"):
    """Photo 10's points with its peets made bigger and its front peets moved to the front photo's (module doc).
    how="peets": the first trial (only its peets, cut out and moved); how="whole": all of photo 10 moved."""
    sel = selection(m)
    front = [n for n in sel if "front" in n]           # image left = his right, image right = his left
    back = [n for n in sel if "back" in n]
    ok = np.isfinite(Xk).all(-1)
    st = {n: _stats(Xk[s & ok]) for n, s in sel.items()}
    fp = front_photo_peets(master, master_placement)
    apart_front_photo = abs(fp["his left"]["middle"][0] - fp["his right"]["middle"][0])
    apart_10 = abs(st[front[1]]["middle"][0] - st[front[0]]["middle"][0])
    S = float(apart_front_photo / apart_10)
    X = Xk.copy()
    if how == "whole":
        w, cpp = fade_weights(m, Xk)
        c = np.mean([st[n]["middle"] for n in sel], 0)        # one middle for all four peets
        X = X + w[..., None] * (S - 1) * (Xk - c)
    else:
        for pair in (front, back):
            c = np.mean([st[n]["middle"] for n in pair], 0)
            for n in pair:
                X[sel[n]] = c + S * (Xk[sel[n]] - c)
    st2 = {n: _stats(X[s & ok]) for n, s in sel.items()}
    target_x = (fp["his left"]["middle"][0] + fp["his right"]["middle"][0]) / 2
    target_front = (fp["his left"]["front"] + fp["his right"]["front"]) / 2
    shift = np.array([target_x - np.mean([st2[n]["middle"][0] for n in front]), 0.0,
                      target_front - np.mean([st2[n]["front"] for n in front])])
    if how == "whole":
        X = X + shift                                       # all of photo 10, as one piece
    else:
        for n in front:
            X[sel[n]] = X[sel[n]] + shift
    st3 = {n: _stats(X[s & ok]) for n, s in sel.items()}
    r2 = lambda v: [round(float(x), 2) for x in np.atleast_1d(v)]
    rep = dict(
        how=how, size=round(S, 4), front_photo_front_peets_apart_cm=round(float(apart_front_photo), 2),
        photo10_front_peets_apart_cm=dict(before=round(float(apart_10), 2),
                                          after=round(float(abs(st3[front[1]]["middle"][0] - st3[front[0]]["middle"][0])), 2)),
        front_peets_moved_cm=r2(shift), **({"all_of_photo_10_moved_cm": r2(shift), "fade_cm": FADE_CM}
                                           if how == "whole" else {}),
        front_photo_front_ends_z=r2([fp["his right"]["front"], fp["his left"]["front"]]),
        peets={n: dict(before=dict(middle=r2(st[n]["middle"]), front_z=r2(st[n]["front"]), wide=r2(st[n]["wide"]),
                                   long=r2(st[n]["long"])),
                       after=dict(middle=r2(st3[n]["middle"]), front_z=r2(st3[n]["front"]), wide=r2(st3[n]["wide"]),
                                  long=r2(st3[n]["long"])),
                       pixels=int(sel[n].sum())) for n in sel})
    union = np.zeros(m["mask"].shape, bool)
    for s in sel.values():
        union |= s
    return X, union, rep


def pictures(before_npz, after_npz, tag="2026-12-24_peets_trial"):
    """Before and after, his peets from each side and from underneath, the model and tinted by the photo each piece
    comes from (on top of the model, rule 6), crops at 2x."""
    import review_sheet as rs
    import seam_optimizer as so
    from PIL import Image, ImageDraw
    master = px.load("anchor")
    A, Lc, _ = so.fullbright_of("anchor", master)
    drawn, _ = so.fullbright_master(master, (A, Lc))
    X_m = px.room_points_of(master)
    col_m = np.asarray(drawn["colour"], float)[master["seen"]]
    crops = {"his left": (300, 780, 1100, 1060), "his right": (150, 780, 950, 1060), "underneath": None}
    names = {"anchor": "front photo", "10": "10 (belly up)", "03": "03 (his right)", "07": "07 (his left)"}
    big = rs.font(22, True)
    paths = []
    for vname, crop in crops.items():
        tiles = []
        for when, path in (("before", before_npz), ("after (trial)", after_npz)):
            z = np.load(path)
            keys, centre = list(z["keys"]), z["centre"]
            X_low, rgb_low = so.lower_points(z["own"], z["r"], z["lab"], centre)
            have = (z["own"] > 0) & np.isfinite(z["r"]) & np.isfinite(z["lab"][..., 0])
            X = np.concatenate([X_m, X_low])
            col = np.concatenate([col_m, rgb_low])
            who = np.concatenate([np.zeros(len(X_m), int), z["own"][have]])
            pal = np.array([px.COLOURS[k] for k in keys], float)
            for lab, c in (("the model", col), ("tinted by the photo each piece comes from", 0.45 * col + 0.55 * pal[who])):
                im = px.view_render(X, np.clip(c, 0, 255).astype(np.uint8), px.VIEWS[vname], px_per_cm=48, centre=centre)
                if crop is None:                                    # underneath: his peets' half, found on the image
                    ys, xs = np.nonzero((im < 250).any(-1))
                    crop = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
                t = Image.fromarray(im).crop(crop)
                if vname != "underneath":
                    t = t.resize((t.width * 2, t.height * 2), Image.LANCZOS)
                ImageDraw.Draw(t).text((8, 6), f"{vname}, {when}: {lab}" + ("" if vname == "underneath" else " (2x)"),
                                       fill=(0, 0, 0), font=big)
                tiles.append(t)
        leg = Image.new("RGB", (max(t.width for t in tiles), 44), "white")
        d = ImageDraw.Draw(leg)
        for i, k in enumerate(keys):
            d.rectangle([10 + i * 158, 12, 30 + i * 158, 32], fill=px.COLOURS[k])
            d.text((36 + i * 158, 12), names.get(k, k), fill=(0, 0, 0), font=rs.font(16))
        sheet = Image.new("RGB", (leg.width, sum(t.height for t in tiles) + 44 + 12 * len(tiles)), "white")
        sheet.paste(leg, (0, 0))
        y = 44
        for t in tiles:
            sheet.paste(t, (0, y))
            y += t.height + 12
        p = px.IMG / f"{tag}_{vname.replace(' ', '_')}.png"
        sheet.save(p)
        paths.append(p)
    return paths


def outlines_picture(path=None):
    """Photo 10, him only on white, with the outlines whose pixels were moved."""
    from PIL import Image, ImageDraw
    m = px.load(KEY)
    sel = selection(m)
    img = np.where(m["mask"][..., None], m["rgb"], 255).astype(np.uint8).copy()
    from scipy import ndimage as ndi
    for n, s in sel.items():
        img[s & ~ndi.binary_erosion(s, iterations=2)] = (255, 120, 0) if "front" in n else (0, 160, 255)
    t = Image.fromarray(img[480:1240, 230:970])
    ImageDraw.Draw(t).text((8, 6), "photo 10, him only: the peets made bigger (front orange, back blue)", fill=(0, 0, 0))
    p = path or px.IMG / "2026-12-24_peets_trial_outlines.png"
    t.save(p)
    return p


if __name__ == "__main__":
    tag = sys.argv[3] if len(sys.argv) > 3 else "2026-12-24_peets_trial"
    print(pictures(Path(sys.argv[1]), Path(sys.argv[2]), tag=tag), "" if len(sys.argv) > 3 else outlines_picture())
