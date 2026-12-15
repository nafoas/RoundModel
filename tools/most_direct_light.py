"""Which photo lights each spot of him most directly (owner, 2026-12-15).

Owner: "colorize things based on their color in the photo where that area is the most directly colorized. For
example, his peets and belly in the bottom-up one, directly in shine, are probably the most earnest and direct
depiction of his actual peets and belly color. If they are, then recolorize other shots of them to match it, and do
similar things for other body parts when they are the best lit."

For every photo, each spot of him it really sees (pixel_models: its measured pixels) gets how direct its light is
there: the main light's share of all the light falling on it (light_fit.direct_share: that photo's fitted 12-number
light on his shape smoothed over 2 cm). A spot counts for a photo only if its camera sees it at most 60 deg off
head-on (a grazing view is no direct depiction). On the build's grid (the same placements as the model), each spot
then names the photo whose light there is most direct. Measuring only: nothing is recoloured here.

Usage: python tools/most_direct_light.py            (--picture: redraw the map only; --sheet: the owner's review sheet)
       -> data/scene/light/most_direct_light.json, docs/images/light/most_direct_light_map.png
          (+ .cache/most_direct_light.npz: per photo and grid cell, the share and the view)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light_fit as F  # noqa: E402
import pixel_models as px  # noqa: E402

SEEN_COS = F.MOST_DIRECT["seen_cos"]
NAMES = {"anchor": "the anchor (front)", "17": "17 from below", "08": "08 front 3/4 his left",
         "03": "03 his right side", "07": "07 his left side", "09": "09 top", "10": "10 underneath",
         "04": "04 back 3/4 his right", "06": "06 back 3/4 his left", "05": "05 back",
         "none": "no photo sees it within 60 deg"}
NONE_GREY = (190, 190, 190)


def measure():
    l2 = json.loads((F.OUT / "l2.json").read_text())["photos"]
    centre = np.asarray(px.his_box()["centre_cm"])
    keys = list(px.PHOTOS)
    R, C = px.grid_shape()
    share = np.full((len(keys), R, C), np.nan)
    view = np.full((len(keys), R, C), np.nan)
    for i, k in enumerate(keys):
        S = F.surface(k)
        p = np.asarray(list(l2[k]["light"].values()), float)
        D = F.direct_share(p, F.shape_normals(S, F.SHAPE_CM))
        seen = S["m"]["measured"] & S["good"] & np.isfinite(D)
        X, (v, c) = px.dense(S["X"], seen, np.dstack([D, S["cos"]]), S["cos"])
        _, vv, _ = px.splat(X, centre, v, c)
        share[i], view[i] = vv[..., 0], vv[..., 1]
        print(f"  {k}: direct share on him, median {np.nanmedian(D[seen]):.3f}", flush=True)
    ok = np.isfinite(share) & (view >= SEEN_COS)
    best = np.where(ok.any(0), np.where(ok, share, -1).argmax(0), -1)
    return keys, share, view, best


def areas_report(keys, best):
    R, C = best.shape
    D = px.cell_dirs()
    w = np.cos(np.radians(90 - (np.arange(R) + 0.5) * px.CELL_DEG))[:, None] * np.ones((R, C))
    areas = {"top of his head (up)": D[..., 1] > 0.8, "his face and chest (front)": D[..., 2] > 0.8,
             "underneath (belly, peets)": D[..., 1] < -0.8, "his back": D[..., 2] < -0.8,
             "his left side": D[..., 0] > 0.8, "his right side": D[..., 0] < -0.8}
    out = {}
    for name, a in areas.items():
        tot = w[a & (best >= 0)].sum()
        out[name] = {keys[j]: round(float(w[a & (best == j)].sum() / tot), 2) for j in range(len(keys))
                     if (a & (best == j)).any()}
    return out


def picture(keys, share, best, path):
    centre = np.asarray(px.his_box()["centre_cm"])
    D = px.cell_dirs()
    r_model = np.load(px.CACHE / "optimized.npz")["r"]               # drawn on the model's surface
    have = np.isfinite(r_model)               # every spot of the model is drawn: a spot no photo sees head-on enough
    pts = centre + r_model[have][:, None] * D[have]                   # is grey (left out, the view showed through it)
    pal = np.array([px.COLOURS[k] for k in keys] + [NONE_GREY], np.uint8)
    b = best[have]
    bs = np.take_along_axis(share, np.maximum(best, 0)[None], 0)[0][have]
    grey = (np.clip(bs, 0, 1)[:, None] * 255).astype(np.uint8).repeat(3, 1)
    grey[b < 0] = (235, 200, 200)
    rows = []
    for colours, title in ((pal[np.where(b < 0, len(keys), b)], "which photo lights each spot of him most directly"),
                           (grey, "how direct its light is there (white: all direct, black: all fill; "
                                  "pink: no photo sees it within 60 deg of head-on)")):
        row = Image.new("RGB", (6 * 304, 324), "white")
        ImageDraw.Draw(row).text((6, 4), title, fill=(0, 0, 0))
        for i, v in enumerate(("front", "his left", "back", "his right", "top", "underneath")):
            im = Image.fromarray(px.view_render(pts, colours, px.VIEWS[v], centre=centre)).resize((300, 300),
                                                                                                   Image.LANCZOS)
            ImageDraw.Draw(im).text((6, 4), v, fill=(0, 0, 0))
            row.paste(im, (i * 304, 22))
        rows.append(row)
    leg = Image.new("RGB", (6 * 304, 50), "white")
    d = ImageDraw.Draw(leg)
    for i, k in enumerate(keys + ["none"]):
        x, y = 8 + (i % 6) * 300, 6 + (i // 6) * 22
        d.rectangle([x, y, x + 14, y + 14], fill=tuple(int(c) for c in pal[i]))
        d.text((x + 20, y + 1), NAMES[k], fill=(0, 0, 0))
    sheet = Image.new("RGB", (6 * 304, 2 * 324 + 50), "white")
    sheet.paste(rows[0], (0, 0)); sheet.paste(rows[1], (0, 324)); sheet.paste(leg, (0, 648))
    sheet.save(path)


ZONES_10 = {"his chin and muzzle": (420, 200, 720, 330), "his chest": (470, 380, 670, 520),
            "his belly between his front peets": (500, 560, 640, 850)}    # 10's pixels (x0, y0, x1, y1), his fur in them


def peets_picture(path, keys=("10", "08", "07", "03"), half=70, scale=4):
    """His peets in each photo that shows their marks, 4x: the marks outlined | the photo | the Fullbright. And the
    peet fur within 40 px of the marks: photo and Fullbright L*, b*, and the light taken out there."""
    import light
    from scipy import ndimage as ndi
    rows, rep = [], {}
    for k in keys:
        m = px.load(k)
        el = np.load(px.CACHE / f"l0_elements_{k}.npz")["el"]
        hk = m["mask"] & (el == light.HOCK)
        near = ndi.binary_dilation(hk, iterations=40) & m["mask"] & (el == light.FUR) & ~hk
        z = np.load(px.CACHE / f"l3_true_{k}.npz")
        t = np.clip(np.round(light.to_srgb(np.clip(z["true"], 0, None))), 0, 255).astype(np.uint8)
        lt, lp = light.lab(t), light.lab(m["rgb"])
        lum = z["light"] @ F.LUMA
        rep[k] = dict(photo_L=round(float(np.median(lp[near][:, 0])), 1), photo_b=round(float(np.median(lp[near][:, 2])), 1),
                      fullbright_L=round(float(np.median(lt[near][:, 0])), 1),
                      fullbright_b=round(float(np.median(lt[near][:, 2])), 1),
                      light_taken_out=round(float(np.median(lum[near])), 2),
                      light_blue_over_red=round(float(np.median(z["light"][near][:, 2] / z["light"][near][:, 0])), 2))
        ys, xs = np.nonzero(hk)
        cy, cx = int(np.median(ys)), int(np.median(xs))
        y0, x0 = max(cy - half, 0), max(cx - half, 0)
        y1, x1 = y0 + 2 * half, x0 + 2 * half
        ph = np.where(m["mask"][..., None], m["rgb"], 255).astype(np.uint8)
        tb = np.where(m["mask"][..., None], t, 255).astype(np.uint8)
        po = ph.copy(); po[hk & ~ndi.binary_erosion(hk)] = (255, 0, 0)
        tiles = [Image.fromarray(np.kron(a[y0:y1, x0:x1], np.ones((scale, scale, 1), np.uint8))) for a in (po, ph, tb)]
        r = rep[k]
        cap = (f"{NAMES[k]}: his peet marks outlined | the photo | the Fullbright. Peet fur near the marks: photo L* "
               f"{r['photo_L']}, b* {r['photo_b']:+} -> Fullbright L* {r['fullbright_L']}, b* {r['fullbright_b']:+}; "
               f"light taken out there {r['light_taken_out']} (blue/red {r['light_blue_over_red']})")
        import review_sheet as rs
        w = 3 * tiles[0].width + 40
        probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
        th = rs._text(probe, (0, 0), cap, 18, w) + 10
        row = Image.new("RGB", (w, tiles[0].height + th), "white")
        rs._text(ImageDraw.Draw(row), (4, 4), cap, 18, w)
        for i, ti in enumerate(tiles):
            row.paste(ti, (i * (ti.width + 20), th))
        rows.append(row)
    W = max(r.width for r in rows)
    im = Image.new("RGB", (W, sum(r.height + 12 for r in rows)), "white")
    y = 0
    for r in rows:
        im.paste(r, (0, y)); y += r.height + 12
    im.save(path)
    return rep


def review_sheet(path):
    """The owner's review sheet for this step (METHOD 8): the face question, the warmth, and the Fullbright crops."""
    import light
    import review_sheet as rs
    z = np.load(px.CACHE / "most_direct_light.npz")
    keys, best = list(z["keys"]), z["best"]
    centre = np.asarray(px.his_box()["centre_cm"])
    m = px.load("anchor")
    X = px.room(m, px.anchor_placement(m))
    ok = m["mask"] & np.isfinite(X).all(-1)
    _, row, col = px.to_cells(np.where(ok[..., None], X, centre + 1.0), centre)
    b = best[np.clip(row.astype(int), 0, best.shape[0] - 1), np.clip(col.astype(int), 0, best.shape[1] - 1)]
    b = np.where(ok, b, -2)
    marks = [(b == keys.index(k), tuple(px.COLOURS[k]), f"here {NAMES[k]} lights him more directly than the front "
              f"photo") for k in ("03", "07", "17", "10", "08", "09") if (b == keys.index(k)).any()]
    face = np.zeros(b.shape, bool); face[300:720, 330:790] = True
    shares = {k: (b[face & ok] == keys.index(k)).mean() for k in keys}
    shares["none"] = (b[face & ok] == -1).mean()
    face_txt = ", ".join(f"{NAMES[k]} {v:.0%}" for k, v in sorted(shares.items(), key=lambda t: -t[1]) if v >= 0.02)

    m10 = px.load("10")
    el = np.load(px.CACHE / "l0_elements_10.npz")["el"]
    fur = m10["mask"] & (el == light.FUR) & (m10["inner"] > 25)
    true = light.to_srgb(np.clip(np.load(px.CACHE / "l3_true_10.npz")["true"], 0, None))
    lab = light.lab(true)
    zmarks, nums = [], []
    for (name, (x0, y0, x1, y1)), colr in zip(ZONES_10.items(), ((255, 140, 0), (0, 160, 255), (200, 0, 200))):
        zm = np.zeros(fur.shape, bool); zm[y0:y1, x0:x1] = True; zm &= fur
        zmarks.append((zm, colr, name))
        ys_, xs_ = np.nonzero(zm)                                     # the label on his fur, never on his nose
        i_ = np.argmin((ys_ - (y0 + y1) / 2) ** 2 + (xs_ - (x0 + x1 * 3) / 4) ** 2)
        nums.append((int(xs_[i_]), int(ys_[i_]), f"b* {np.median(lab[zm][:, 2]):+.1f}"))
    whites = json.loads((F.OUT / "l3_other_photos.json").read_text())["photos"]
    sw = [rs.swatch((204, 198, 197), "your approved white: the front photo's forehead (b* +1.2)")] + [
        rs.swatch(whites[k]["his_white_srgb"], f"{NAMES[k]}: its brightest-lit white (b* "
                  f"{light.lab(np.array([[whites[k]['his_white_srgb']]], np.uint8))[0, 0, 2]:+.1f})")
        for k in ("09", "10", "05", "03")]
    items = [
        dict(title="His face: keep the front photo's approved colour there?",
             ask="Most directly lit = where a photo's main (direct) light makes up the most of the light on him, "
                 "counting only spots its camera sees at most 60 deg off head-on. The map below shows the pick for "
                 "every spot. Underneath goes to 10 (99%), as you said; his top to 09 (92%); his back to 05 and 04; "
                 "his left side to 07; his right side to 03. The front photo's light is about 88% soft daylight, so "
                 "by this measure other photos light some of his front more directly. Outlined on the front photo, "
                 "the spots another photo would colour: on his face (box 1a: " + face_txt + "), the outer sides of "
                 "his face (03, 07), and a strip along the top of his forehead and around the top of his left "
                 "eye (09); below it (1b), a band under his mouth (17) "
                 "and his lower chest and front peets (10). Spots no photo sees within 60 deg keep the front "
                 "photo's colour.\n"
                 "A) His head from the front (forehead, eyes, cheeks, muzzle, the band under his mouth) keeps the "
                 "front photo's approved Fullbright colour; the rule everywhere else, so his lower chest and front "
                 "peets take 10's colour, as you asked. Suggested: it is the approved anchor, and his eyes, nose "
                 "and mouth are Sensitive Bnuy Areas. B) The rule on his head too: the outer sides of his face from "
                 "03 and 07, the top of his forehead and around his left eye from 09, the band under his mouth from 17. Either way only colour "
                 "broader than about 2 cm moves; every hair and mark stays, and from the front camera he stays the "
                 "photo exactly.",
             views=[rs.view("anchor", (330, 300, 790, 720), marks, scale=1, label="1a, his face"),
                    rs.view("anchor", (230, 700, 880, 1300), marks, scale=1, label="1b, his chest and front peets")],
             pictures=[(F.IMG / "most_direct_light_map.png", "The picks on the model (grey: no photo sees the spot "
                        "within 60 deg yet). The blue patches inside the underneath view are the inside of his top "
                        "seen through holes in his underneath: 9.8% of it has no surface yet (the holes step).")]),
        dict(title="His white: the same white all over, or creamier underneath and on top?",
             ask="Each photo's Fullbright white is where its light on him is brightest, as his forehead is in the "
                 "front photo. In the photos that light him most directly, that white comes out warmer than your "
                 "approved forehead (b* +1.2): 09's top of his head +4.4, 10 underneath +6.0, 05's back +4.3, "
                 "03's right side +3.2, 07's left side +4.3. In every photo the direct light is a warm lamp and the "
                 "soft light is cool daylight, and each photo has its own camera, so some of that warmth is the "
                 "photo's. Some may be him: in 10 his belly reads +4.9 against his chin's +3.2 (same photo, same "
                 "light taken out). I cannot match the photos to the front photo on the fur they share: the front "
                 "photo's chest still carries the navy blue (b* -5.7, your open blanket question), and matching on "
                 "it would carry that blue into 10.\n"
                 "A) The same white all over: each best-lit photo's brightest white is set to your approved forehead "
                 "white, and everything that photo shows relative to it stays (his cream peets, his greys, his belly "
                 "a little creamier than his chin in 10). Suggested: it keeps 'his white in the photo is just his "
                 "white', never pulled toward beige. B) His underside, top and back really are creamier than his "
                 "forehead: each part takes its best-lit photo's colour as it is (about b* +4 to +6 there).",
             views=[rs.view("10", (380, 160, 760, 880), zmarks, scale=1, numbers=nums,
                            label="2, photo 10 (from underneath), its Fullbright measured in these zones:")],
             swatches=sw),
        dict(title="The Fullbright Bnuy on the other photos: his peets, and two photos at full size",
             ask="The same method as your approved front-photo pass, on all nine: only the light comes out, every "
                 "hair kept. Relit with its own light, each gives back its photo pixel for pixel. Fine detail rises "
                 "a little in every photo, as in the approved pass; the broad shading drops by 20-56% (front photo: "
                 "56%). Left in, for the recolouring to fix: the lavender under him in the photos from the front, "
                 "sides and back (lighter, not gone), and warm bands along his outline that are in the photos "
                 "themselves. Each row: the photo | his Fullbright colour | that colour under the photo's light again.",
             pictures=[(F.IMG / "l3_peets_by_photo.png", "His peets (a Sensitive Bnuy Area) in every photo that shows "
                        "their marks, 4x. 10 lights them best: their fur b* +9.0, about 3 b* creamier than 10's own "
                        "white (+6.0), so his peets really are cream. 08 (+9.1) and 07 (+11.2) agree. 03 comes out "
                        "+13.9, too yellow: its peet sits in dim light from below that the fit makes very blue, and "
                        "taking it out over-corrects. Colouring his peets from 10 fixes exactly this."),
                       (F.IMG / "l3_10_crops.png", "10, from underneath: his belly, peets, nose and mouth"),
                       (F.IMG / "l3_05_crops.png", "05, from behind: the cool shadow side turns cream; the lavender "
                        "under him gets lighter but stays")]),
    ]
    return rs.build("The Fullbright Bnuy on every photo, and which photo colours each part", [
        "Photos used: the anchor (front), 17, 08, 03, 07, 09, 10, 04, 06, 05 (data/photos/index.json). "
        "Expressions: not used.",
        "First pass, not yet verified. check.py does not exist yet."], items, path)


def main(argv) -> int:
    if "--sheet" in argv:
        print(json.dumps(peets_picture(F.IMG / "l3_peets_by_photo.png")))
        print(review_sheet(ROOT / "docs/images/review/2026-12-15_most_direct_light.png"))
        return 0
    if "--picture" in argv:                                            # redraw from the last measurement
        z = np.load(px.CACHE / "most_direct_light.npz")
        picture(list(z["keys"]), z["share"], z["best"], F.IMG / "most_direct_light_map.png")
        return 0
    keys, share, view, best = measure()
    np.savez_compressed(px.CACHE / "most_direct_light.npz", keys=np.array(keys), share=share, view=view, best=best)
    rep = areas_report(keys, best)
    doc = dict(about="Which photo lights each spot of him most directly (tools/most_direct_light.py; owner "
                     "2026-12-15): per spot, the photo whose fitted light there is most direct (the main light's "
                     "share of all its light), among the photos that see it at most 60 deg off head-on.",
               status="first pass, measuring only; for the owner's review",
               share_of_each_area_by_photo=rep)
    (F.OUT / "most_direct_light.json").write_text(json.dumps(doc, indent=1))
    picture(keys, share, best, F.IMG / "most_direct_light_map.png")
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
