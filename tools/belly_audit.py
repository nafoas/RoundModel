"""The Bnuy Belly Audit (owner, 2026-12-23): measuring only, nothing here changes him. His peets are a Sensitive
Bnuy Area.

Owner: "look at his peets- they are really not aligned well, like, at all ... You have his front peets from the front
photo- and then you just have a gap, then his front peets from the underneath photo, then his back peets ... The
solution is to do a Bnuy Belly Audit ... roughly approximate how many pixels long and wide his little peets are in
total, and then, after that, approximate how long his little peets from the front image are, then, take his little
peets from the belly up image, and line them up such that they fit the size and shape of his peets as a whole, whilst
making sure Anchor Bnuy Angle stays 1:1 identical."

- Photo 10 (belly up) is the only photo that shows his whole peets (03 and 07 show only the tips of his front peets
  under his chest fluff; 17 none). Each peet is outlined BY EYE as an ellipse (PADS, image px): a rough measure,
  as asked, shown on the picture for the owner to check. Size in cm on 10's own surface as placed in the build
  (its box fit and stage A move): the 2.5-97.5% extent along the peet's own longest direction, then across it.
- The front photo: its drawn front peets (the owner's approved peet line: .cache/l0_anchor_elements.npz regions 6, 8),
  measured the same way on its approved surface.
- Where each lands in his model's room (+Z his forward).
Pictures: docs/images/overlay/belly_audit_sides.png (his peets from both sides, the model and the same tinted by the
photo each piece comes from), belly_audit_photo10.png, belly_audit_front.png.

Usage: python tools/belly_audit.py -> data/scene/overlay/belly_audit.json and the pictures.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light  # noqa: E402
import pixel_models as px  # noqa: E402
import seam_optimizer as so  # noqa: E402

OUT = ROOT / "data/scene/overlay/belly_audit.json"
PADS = {  # photo 10, by eye (image px): centre x, centre y, half-width, half-height
    "front peet, image left (his right)": (405, 660, 88, 95), "front peet, image right (his left)": (755, 645, 88, 95),
    "back peet, image left (his right)": (390, 1025, 92, 155), "back peet, image right (his left)": (785, 1015, 95, 155)}
FRONT_PEETS = {6: "cream peet (his right)", 8: "grey peet (his left)"}


def size(P):
    """A piece's size (cm): its extent (2.5-97.5%) along its own longest direction, then across it, then its thinnest."""
    P = P - P.mean(0)
    _, V = np.linalg.eigh(np.cov(P.T))
    q = P @ V[:, ::-1]
    return [round(float(e), 2) for e in np.percentile(q, 97.5, 0) - np.percentile(q, 2.5, 0)]


def where(X):
    lo, hi = np.percentile(X, 2.5, 0), np.percentile(X, 97.5, 0)
    return dict(centre=[round(float(v), 2) for v in X.mean(0)], X=[round(float(lo[0]), 2), round(float(hi[0]), 2)],
                Y=[round(float(lo[1]), 2), round(float(hi[1]), 2)], Z=[round(float(lo[2]), 2), round(float(hi[2]), 2)])


def ellipse(shape, cx, cy, a, b):
    yy, xx = np.mgrid[:shape[0], :shape[1]]
    return ((xx - cx) / a) ** 2 + ((yy - cy) / b) ** 2 <= 1


def measure():
    box = px.his_box()
    centre = np.asarray(box["centre_cm"])
    moves = json.loads((px.CACHE / "stage_a_moves.json").read_text())["moves"]
    out = {}
    m = px.load("10")
    X = so.move(px.room(m, px.place(m, box)).reshape(-1, 3), np.asarray(moves["10"], float), centre).reshape(m["P"].shape)
    for name, (cx, cy, a, b) in PADS.items():
        sel = ellipse(X.shape, cx, cy, a, b) & m["mask"] & np.isfinite(X).all(-1)
        out[f"10 {name}"] = dict(px_wide=2 * a, px_long=2 * b, size_cm_along_then_across=size(X[sel])[:2],
                                 room=where(X[sel]))
    a = px.load("anchor")
    Xa = px.room(a, px.anchor_placement(a))
    reg = np.load(px.CACHE / "l0_anchor_elements.npz")["reg"]
    for r, name in FRONT_PEETS.items():
        sel = (reg == r) & a["mask"] & np.isfinite(Xa).all(-1)
        ys, xs = np.nonzero(sel)
        out[f"front photo {name}"] = dict(px_wide=int(np.ptp(xs) + 1), px_high=int(np.ptp(ys) + 1),
                                          size_cm_along_then_across=size(Xa[sel])[:2], room=where(Xa[sel]))
    return out


def camera_back(d, key="10"):
    """Photo `key` with its camera pulled back by d (its own depth units) along its view and its lens narrowed to
    match, so every pixel stays where it is from its own camera; then fitted to his box as usual (no line-up move).
    Measuring only (owner, 2026-12-24: "maybe the bottom up photo is just incorrectly scaled")."""
    m = px.load(key)
    P, K = m["P"], m["K"]
    H, W = m["mask"].shape
    yy, xx = np.mgrid[:H, :W]
    zc = float(np.nanmedian(P[..., 2][m["seen"]]))
    f2 = K[0, 0] * (zc + d) / zc
    z = P[..., 2] + d
    P2 = np.stack([(xx + 0.5 - K[0, 2]) / f2 * z, (yy + 0.5 - K[1, 2]) / f2 * z, z], -1)
    m2 = dict(m, P=P2, K=np.array([[f2, 0, K[0, 2]], [0, f2, K[1, 2]], [0, 0, 1]]))
    pl = px.fit_to_box(m2, px.his_box())
    return m2, pl, f2, (zc + d) * pl["scales"]["forward"]


def camera_distance_test(ds=(0, 25, 50, 75, 100, 150, 200, 300, 600)):
    """How photo 10's peets and nose come out as its camera is put farther away (the picture unchanged)."""
    m = px.load("10")
    el = np.load(px.CACHE / "l0_elements_10.npz")["el"]
    H, W = m["mask"].shape
    yy, xx = np.mgrid[:H, :W]
    pads = {n: ((xx - cx) / a) ** 2 + ((yy - cy) / b) ** 2 <= 1 for n, (cx, cy, a, b) in PADS.items()}
    nose = el == light.NOSE
    out = []
    for d in ds:
        m2, pl, f2, cam = camera_back(d)
        X = px.room(m2, pl)
        ok = np.isfinite(X).all(-1)
        c = {n: X[v & ok].mean(0) for n, v in pads.items()}
        fr, bk = [n for n in pads if "front" in n], [n for n in pads if "back" in n]
        wide = lambda x: float(np.percentile(x, 97.5) - np.percentile(x, 2.5))
        out.append(dict(pulled_back=d, lens_px=round(float(f2), 1), camera_to_his_middle_cm=round(float(cam), 1),
                        front_peets_apart_cm=round(float(abs(c[fr[0]][0] - c[fr[1]][0])), 2),
                        back_peets_apart_cm=round(float(abs(c[bk[0]][0] - c[bk[1]][0])), 2),
                        front_peet_widths_cm=[round(wide(X[pads[n] & ok][:, 0]), 2) for n in fr],
                        nose_cm=round(wide(X[nose & ok][:, 0]), 2)))
        print(out[-1], flush=True)
    return out


def pictures(res):
    import review_sheet as rs
    z = np.load(px.CACHE / "optimized.npz")
    keys, centre = list(z["keys"]), z["centre"]
    master = px.load("anchor")
    A, Lc, _ = so.fullbright_of("anchor", master)
    drawn, _ = so.fullbright_master(master, (A, Lc))
    X_low, rgb_low = so.lower_points(z["own"], z["r"], z["lab"], centre)
    have = (z["own"] > 0) & np.isfinite(z["r"]) & np.isfinite(z["lab"][..., 0])
    X_m = px.room_points_of(master)
    X = np.concatenate([X_m, X_low])
    col = np.concatenate([np.asarray(drawn["colour"], float)[master["seen"]], rgb_low])
    who = np.concatenate([np.zeros(len(X_m), int), z["own"][have]])
    pal = np.array([px.COLOURS[k] for k in keys], float)
    tint = 0.45 * col + 0.55 * pal[who]                            # tinted on top of the model (rule 6)
    big = rs.font(22, True)
    tiles = []
    for vname, crop in (("his left", (300, 780, 1100, 1060)), ("his right", (150, 780, 950, 1060))):
        for lab, c in (("the model", col), ("tinted by the photo each piece comes from", tint)):
            im = px.view_render(X, np.clip(c, 0, 255).astype(np.uint8), px.VIEWS[vname], px_per_cm=48, centre=centre)
            t = Image.fromarray(im).crop(crop)
            t = t.resize((t.width * 2, t.height * 2), Image.LANCZOS)
            ImageDraw.Draw(t).text((8, 6), f"{vname}: {lab} (2x)", fill=(0, 0, 0), font=big)
            tiles.append(t)
    names = {"anchor": "front photo", "10": "10 (belly up)", "03": "03 (his right)", "07": "07 (his left)"}
    leg = Image.new("RGB", (1600, 44), "white")
    d = ImageDraw.Draw(leg)
    for i, k in enumerate(keys):
        d.rectangle([10 + i * 158, 12, 30 + i * 158, 32], fill=px.COLOURS[k])
        d.text((36 + i * 158, 12), names.get(k, k), fill=(0, 0, 0), font=rs.font(16))
    sheet = Image.new("RGB", (1600, sum(t.height for t in tiles) + 44 + 12 * len(tiles)), "white")
    sheet.paste(leg, (0, 0))
    y = 44
    for t in tiles:
        sheet.paste(t, (0, y))
        y += t.height + 12
    sheet.save(px.IMG / "belly_audit_sides.png")
    m10 = px.load("10")                                            # him only, on white (no background)
    im = np.where(m10["mask"][..., None], m10["rgb"], 255).astype(np.uint8)
    t10 = Image.fromarray(im[480:1240, 230:970])
    d = ImageDraw.Draw(t10)
    for name, (cx, cy, a, b) in PADS.items():
        x0, y0 = cx - 230, cy - 480
        d.ellipse([x0 - a, y0 - b, x0 + a, y0 + b], outline=(255, 120, 0) if "front" in name else (0, 160, 255),
                  width=4)
        d.text((x0 - a, y0 + b + 4), f"{2 * a} x {2 * b} px", fill=(0, 0, 0), font=rs.font(20, True))
    d.text((8, 6), "photo 10 (belly up), him only, full size", fill=(0, 0, 0), font=big)
    t10.save(px.IMG / "belly_audit_photo10.png")
    reg = np.load(px.CACHE / "l0_anchor_elements.npz")["reg"]
    img = np.where(master["mask"][..., None], master["rgb"], 255).astype(np.uint8)
    for r, c in ((6, (255, 120, 0)), (8, (0, 160, 255))):
        sel = reg == r
        img[sel & ~ndi.binary_erosion(sel, iterations=3)] = c
    ta = Image.fromarray(img[1040:1265, 210:840])
    ta = ta.resize((ta.width * 2, ta.height * 2), Image.LANCZOS)
    d = ImageDraw.Draw(ta)
    d.text((8, 6), "front photo, his front peets as drawn (2x)", fill=(0, 0, 0), font=big)
    for r, xx in ((6, 60), (8, 760)):
        v = res[f"front photo {FRONT_PEETS[r]}"]
        d.text((xx, 380), f"{v['px_wide']} x {v['px_high']} px", fill=(0, 0, 0), font=rs.font(22, True))
    ta.save(px.IMG / "belly_audit_front.png")


def main() -> int:
    res = measure()
    for k, v in res.items():
        print(k, v, flush=True)
    OUT.write_text(json.dumps(dict(
        about="Bnuy Belly Audit (owner, 2026-12-23), measuring only: his peets in photo 10 (outlined by eye) and the "
              "front photo (its drawn peets), sizes in cm on each photo's own surface as placed, and where each lands "
              "in his model's room (+Z his forward, cm).", peets=res), indent=1))
    test = camera_distance_test()
    doc = json.loads(OUT.read_text())
    doc["camera_distance_test"] = dict(
        about="Photo 10 with its camera put farther away, the picture unchanged from its own camera (owner, 2026-12-24: "
              "\"maybe the bottom up photo is just incorrectly scaled\"). The front photo, for comparison: camera 33.4 cm "
              "from his middle (lens 1795 px), front peets 5.77 cm apart, 3.43-3.46 cm wide with their fluff, nose "
              "1.41 cm.", rows=test)
    OUT.write_text(json.dumps(doc, indent=1))
    pictures(res)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
