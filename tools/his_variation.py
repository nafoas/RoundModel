"""How much a measurement of Prince wobbles, measured from him: the yardstick for comparing photos.

Owner, 2026-11-19: "We need to determine how to determine objectivity from a little fluffy creature that moves a
lot." Method (owner: "Yes", 2026-11-19; history in docs/DECISIONS.md lessons 32-34 and docs/PROGRESS.md):
- Only RIGID measures: his skull does not change between moments, so any difference in a rigid measure between
  photos is the measuring, not him.
- The anchor, 01_front and 18_staring_at_boss are ONE moment (owner: three shots in quick succession). Their spread
  is the measuring's own wobble when nothing changed; the tolerance is twice it (2 standard deviations, 95%).
- Photos from OTHER moments test whether the measure is pose-proof: each one that can be measured must land inside
  the tolerance. With fewer than 3 of them the test is weak, and is reported as weak.

The measure: the distance between his eyes / the distance from the middle of his eyes to his nose, both in 3D from
that photo's measured depth (MoGe-2, its own camera; the ratio has no units, so each photo's scale cancels).
- Eyes: the plain oval fitted to each eye's edge (tools/landmarks.py measure_eye, the same way on every photo; the
  anchor's owner-guided top is not used here, so all photos are treated alike). A fit more than 3 px off ran into
  something else (e.g. the dark couch behind his head): rejected.
- Nose: the pinkest spot of his nose (CIELAB a*, smoothed over 4 px: on the anchor this lands on the Y-centre
  landmark placed earlier, 0.5 px away). Growing its box by 40 px does not move it on any photo. Found when it is
  at least 7.5 pinker than the middle of its box (visible noses: 10.5-18.8; hidden, head lowered: 3.3-4.7).
- Rough boxes only say where to look; the fits measure.
Not usable here: 17 (from below: his eyes show only as slivers at the edge of his head).

PERSPECTIVE, ACCOUNTED FOR (owner, 2026-12-04: "I think it's a perspective thing ... It could also just be him
sniffing ... it should be accounted for somehow, as to avoid the problem of this process breaking every time he
does a thing"): the depth model wobbles far more toward the camera than across the picture (measured on the three
same-moment shots), so each photo's expected wobble follows from which way its eyes-to-nose line points. Beyond
that it is HIM (a part that moved: his nose sniffing, his eyes turning) or a mis-found point: flagged with the part
named, shown to the owner, never a stop.

RESULT (2026-12-03): same-moment wobble 4.9% (flat on the picture the points wobble only 0.6%: the rest is the depth
model), so the tolerance is 9.7%. Head raised (12): inside, but 12's right eye is partly hidden behind his raised
head. Head lowered: the pinkness rule calls 13 and 14 "nose hidden", but on 13 the point is plainly on his nose's
Y (his nose is pale there, not pink), so that rule is wrong for 13; 13 and 14 sit at +21% and +42%, far outside.
REGROUPED (2026-12-15): the owner says 01_front is another moment (the same stare, another time), so the anchor's own
moment is the anchor and 18 only (data/photos/index.json; `--regroup` recomputes from the saved measurements): wobble
6.8%, tolerance 13.6%; 01_front, now another moment, is inside it. Two shots are a thin base; asked whether 18 is
the anchor's moment too, the owner said "I think so" (2026-12-15).
So the measure is NOT shown to be pose-proof: with his head lowered it jumps, either because his pale, tucked nose
is found less reliably or because the depth model reads that pose differently. Shown, not hidden (rule 8).

Usage: python tools/his_variation.py -> data/scene/his_variation.json, docs/images/space/his_variation_eyes.png
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import landmarks as lmk  # noqa: E402
import visible_depth as vd  # noqa: E402

PHOTOS = "data/photos/by_angle/01_front/"
ANCHOR = "data/photos/anchor_front.webp"
# Rough boxes (x0, y0, x1, y1): only WHERE TO LOOK, read off the photos. His right eye is on the picture's left.
EYE_BOXES = {
    ANCHOR: lmk.EYE_BOXES,
    PHOTOS + "01_front.webp": {"eye_his_right": (320, 350, 430, 470), "eye_his_left": (680, 345, 790, 465)},
    PHOTOS + "18_staring_at_boss.webp": {"eye_his_right": (318, 352, 428, 470), "eye_his_left": (662, 348, 772, 466)},
    PHOTOS + "11_looking_up_slight.webp": {"eye_his_right": (332, 200, 412, 302), "eye_his_left": (624, 200, 704, 302)},
    PHOTOS + "12_looking_up_more.webp": {"eye_his_right": (344, 180, 424, 284), "eye_his_left": (668, 172, 748, 276)},
    PHOTOS + "13_looking_down_slight.webp": {"eye_his_right": (300, 585, 410, 700), "eye_his_left": (687, 577, 797, 693)},
    PHOTOS + "14_looking_down_more.webp": {"eye_his_right": (279, 696, 389, 816), "eye_his_left": (673, 671, 783, 791)},
}
NOSE_BOXES = {
    ANCHOR: (460, 640, 640, 800),
    PHOTOS + "01_front.webp": (500, 590, 660, 740),
    PHOTOS + "18_staring_at_boss.webp": (490, 580, 650, 730),
    PHOTOS + "11_looking_up_slight.webp": (420, 300, 600, 450),
    PHOTOS + "12_looking_up_more.webp": (460, 260, 620, 400),
    PHOTOS + "13_looking_down_slight.webp": (480, 920, 650, 1060),
    PHOTOS + "14_looking_down_more.webp": (490, 980, 660, 1120),
}
def same_moment():
    """The photos of the anchor's own moment, as data/photos/index.json records them (the owner's word: 2026-11-19
    three shots in quick succession; 2026-12-15 01_front is another moment, the same stare another time)."""
    idx = json.loads((ROOT / "data/photos/index.json").read_text())
    return {"anchor_front"} | {Path(e["file"]).stem for e in idx["measuring_photos"] if e.get("same_moment_as_anchor")}


SAME_MOMENT = same_moment()
FIT_OK_PX = 3.0       # an eye fit further off than this ran into something else: rejected
NOSE_SMOOTH_PX = 4.0  # the pinkest spot, smoothed over 4 px (lands on the anchor's Y-centre landmark)
NOSE_FOUND = 7.5      # pinker than the box's middle by at least this (the gap: visible 10.5-18.8, hidden 3.3-4.7)
SPREAD = 2.0          # tolerance = 2 standard deviations of the same-moment wobble (95%: the usual convention)
WEAK_BELOW = 3        # fewer other-moment photos than this: the pose-proof test is weak
OUT = ROOT / "data/scene/his_variation.json"


def find_nose(rgb, box):
    """His nose: the pinkest spot (CIELAB a*, smoothed) in the box; (point, how much pinker than the box's middle)."""
    from scipy import ndimage as ndi
    from skimage import color
    x0, y0, x1, y1 = box
    s = ndi.gaussian_filter(color.rgb2lab(rgb[y0:y1, x0:x1])[..., 1], NOSE_SMOOTH_PX)
    j = np.unravel_index(np.argmax(s), s.shape)
    return np.array([x0 + j[1] + 0.5, y0 + j[0] + 0.5]), float(s[j] - np.median(s))


def measure(path):
    """Both eyes and his nose in one photo, in 3D from that photo's own depth (its own units)."""
    img = Image.open(ROOT / path).convert("RGB")
    rgb = np.asarray(img); lum = rgb.astype(float).mean(-1)
    eyes = {k: lmk.measure_eye(lum, box) for k, box in EYE_BOXES[path].items()}
    nose_px, pinker = find_nose(rgb, NOSE_BOXES[path])
    r = vd.run_moge2(img)
    H, W = lum.shape
    cam = vd.model_camera(r["focal_px"], W, H)
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    P = cam.ray_camera(np.c_[xx.ravel(), yy.ravel()]).reshape(H, W, 3) * r["distance_m"][..., None] * 100.0
    EL, ER = vd.point_near(P, eyes["eye_his_left"]["centre"]), vd.point_near(P, eyes["eye_his_right"]["centre"])
    N = vd.point_near(P, nose_px)
    spacing = float(np.linalg.norm(EL - ER)); to_nose = float(np.linalg.norm(N - (EL + ER) / 2))
    fits_ok = all(e["rms_px"] <= FIT_OK_PX for e in eyes.values())
    res = dict(same_moment_as_anchor=Path(path).stem in SAME_MOMENT,
               eyes={k: dict(centre_px=np.round(e["centre"], 2).tolist(), fit_rms_px=round(e["rms_px"], 2),
                             kept=round(e["kept_fraction"], 2)) for k, e in eyes.items()},
               nose=dict(at_px=nose_px.tolist(), pinker_than_box_middle=round(pinker, 1), found=pinker >= NOSE_FOUND),
               eye_fits_ok=fits_ok, spacing=round(spacing, 3), eyes_to_nose=round(to_nose, 3),
               ratio=round(spacing / to_nose, 4), units="the photo's own depth units (cancel in the ratio)",
               points_camera=dict(eye_his_left=np.round(EL, 4).tolist(), eye_his_right=np.round(ER, 4).tolist(),
                                  nose=np.round(N, 4).tolist(),
                                  frame="the photo's own camera: x right, y down, z away from the camera"))
    res["measured"] = bool(fits_ok and res["nose"]["found"])
    return res, eyes, nose_px


def picture(results, found):
    """Each photo: its eye ovals (green) and the pinkest spot of its nose (red cross), on the photo."""
    font = ImageFont.load_default(size=24)
    tiles = []
    for path, (eyes, nose) in zip(results, found):
        im = Image.open(ROOT / path).convert("RGB"); d = ImageDraw.Draw(im)
        for e in eyes.values():
            d.line([tuple(p) for p in np.vstack([e["outline"], e["outline"][:1]])], fill=(0, 220, 110), width=2)
        d.line([(nose[0] - 12, nose[1]), (nose[0] + 12, nose[1])], fill=(255, 30, 30), width=3)
        d.line([(nose[0], nose[1] - 12), (nose[0], nose[1] + 12)], fill=(255, 30, 30), width=3)
        xs = [e["centre"][0] for e in eyes.values()] + [nose[0]]; ys = [e["centre"][1] for e in eyes.values()] + [nose[1]]
        t = im.crop((int(min(xs)) - 90, int(min(ys)) - 90, int(max(xs)) + 90, int(max(ys)) + 90))
        t = t.resize((560, int(560 * t.height / t.width)))
        r = results[path]
        why = "" if r["measured"] else (" (eye fit rejected)" if not r["eye_fits_ok"] else " (nose hidden)")
        dd = ImageDraw.Draw(t); dd.rectangle([0, 0, 560, 34], fill=(255, 255, 255))
        dd.text((6, 4), f"{Path(path).stem}: {r['ratio']:.3f}{why}", fill=(0, 0, 0), font=font)
        tiles.append(t)
    h = max(t.height for t in tiles); cols = 3
    out = Image.new("RGB", (560 * cols, h * ((len(tiles) + cols - 1) // cols)), "white")
    for i, t in enumerate(tiles):
        out.paste(t, ((i % cols) * 560, (i // cols) * h))
    out.save(ROOT / "docs/images/space/his_variation_eyes.png")


def main(argv=()) -> int:
    results, found = {}, []
    if "--regroup" in argv:                   # the saved measurements, regrouped by index.json's moments (no rerun)
        results = json.loads(OUT.read_text())["per_photo"]
        for path, r in results.items():
            r["same_moment_as_anchor"] = Path(path).stem in SAME_MOMENT
            r.pop("perspective", None)
    else:
        for path in EYE_BOXES:
            res, eyes, nose = measure(path)
            results[path] = res; found.append((eyes, nose))
            print(Path(path).stem, "ratio", res["ratio"], "measured", res["measured"], "eye fits",
                  {k: v["fit_rms_px"] for k, v in res["eyes"].items()}, "nose pinker",
                  res["nose"]["pinker_than_box_middle"])
    same = np.array([r["ratio"] for p, r in results.items() if r["same_moment_as_anchor"] and r["measured"]])
    mean, sd = float(same.mean()), float(same.std(ddof=1))
    tol = SPREAD * sd
    others = {Path(p).stem: r["ratio"] for p, r in results.items() if not r["same_moment_as_anchor"] and r["measured"]}
    inside = {k: bool(abs(v - mean) <= tol) for k, v in others.items()}
    pale = {Path(p).stem: dict(ratio=r["ratio"], off_percent=round(100 * (r["ratio"] - mean) / mean, 1),
                               inside_tolerance=bool(abs(r["ratio"] - mean) <= tol))
            for p, r in results.items() if not r["same_moment_as_anchor"] and r["eye_fits_ok"] and not r["nose"]["found"]}
    # perspective: the nose's offset from the middle of his eyes (in eye spacings), split into the part along the
    # camera's line of sight and the part across the picture; their wobble on the same-moment shots
    def split(r):
        q = r["points_camera"]; EL, ER, N = (np.array(q[k]) for k in ("eye_his_left", "eye_his_right", "nose"))
        v = (N - (EL + ER) / 2) / np.linalg.norm(EL - ER); ray = N / np.linalg.norm(N)
        dep = float(v @ ray); lat = float(np.linalg.norm(v - dep * ray))
        return dep, lat
    sm = [split(r) for r in results.values() if r["same_moment_as_anchor"] and r["measured"]]
    dep_sd = float(np.std([a for a, _ in sm], ddof=1)); lat_sd = float(np.std([b for _, b in sm], ddof=1))
    for path, r in results.items():
        dep, lat = split(r); n = float(np.hypot(dep, lat)); uz = abs(dep) / n
        exp = r["ratio"] * float(np.hypot(uz * dep_sd, np.sqrt(1 - uz * uz) * lat_sd)) / n
        r["perspective"] = dict(toward_camera_share=round(uz, 3), expected_wobble_percent=round(100 * exp / mean, 1),
                                change_percent=round(100 * (r["ratio"] - mean) / mean, 1),
                                within=bool(abs(r["ratio"] - mean) <= SPREAD * exp))
    doc = dict(
        about=__doc__.split("\n\n")[0], method=__doc__.split("\n\n")[1].replace("\n", " "),
        perspective=dict(
            depth_wobble_eye_spacings=round(dep_sd, 4), picture_wobble_eye_spacings=round(lat_sd, 4),
            ratio=round(dep_sd / lat_sd, 1),
            reading=("the depth model wobbles far more toward the camera than across the picture. Head raised (11, 12): "
                     "the nose line points almost at the camera (95%), so a wider expected wobble, and both are within it. "
                     "Head lowered (13, 14): the line runs across the picture (19-26% toward the camera), a tighter expected "
                     "wobble (4.0%), and they are 5-10x outside: not the measuring but him (his nose moving, sniffing; his "
                     "eyes turning toward the camera) or a mis-found point"),
            policy=("each check's tolerance is 2x its own expected wobble from its geometry; beyond it: flagged with the "
                    "part named and shown to the owner, never a stop; parts that move (his nose) are not used as fixed "
                    "checks and carry their own measured give")),
        measure="distance between his eyes / from the middle of his eyes to his nose, both in 3D (no units)",
        per_photo=results,
        same_moment=dict(photos=sorted(SAME_MOMENT), n=len(same), ratios=np.round(same, 4).tolist(),
                         mean=round(mean, 4), wobble_sd=round(sd, 4), wobble_percent=round(100 * sd / mean, 2)),
        tolerance=dict(ratio=round(tol, 4), percent=round(100 * tol / mean, 2),
                       is_=f"{SPREAD:g} x the same-moment wobble (95%)"),
        other_moments=dict(measured=others, inside_tolerance=inside,
                           not_measured={Path(p).stem: ("eye fit rejected" if not r["eye_fits_ok"] else "nose hidden")
                                         for p, r in results.items() if not r["same_moment_as_anchor"] and not r["measured"]},
                           also_not_usable={"17_from_below_da_boss": "his eyes show only as slivers at the edge of his head"},
                           nose_called_hidden_but_shown=pale,
                           checked_by_eye=("13: the nose point is plainly on his nose's Y (pale, not pink): the pinkness rule "
                                           "is wrong there. 12: his right eye is partly hidden behind his raised head, so its "
                                           "oval covers only part of it")),
        pose_proof=dict(passed=(bool(others) and all(inside.values()) and all(v["inside_tolerance"] for v in pale.values())),
                        established=False,
                        why=("head raised (12): inside; head lowered (13, 14): far outside, and 13's nose point is right. "
                             "Not settled whether the nose point or the depth model causes it"),
                        photos_tested=len(others),
                        weak=len(others) < WEAK_BELOW,
                        note=f"fewer than {WEAK_BELOW} other-moment photos could be measured: a weak test" if len(others) < WEAK_BELOW else ""))
    OUT.write_text(json.dumps(doc, indent=1))
    if found:
        picture(results, found)
    print(json.dumps({k: doc[k] for k in ("same_moment", "tolerance", "other_moments", "pose_proof")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
