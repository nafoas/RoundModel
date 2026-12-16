"""His peets' colour in every photo that shows them: where the photos disagree, and why (owner, 2026-12-16: "show me
what is wrong with the peets"). His peets are a Sensitive Bnuy Area: this only measures and shows; nothing here
changes him.

Per photo that shows his peets:
- his peets: on the front photo, its drawn peets (light_fit.PEETS); on the others, his white fur within PEET_CM of
  the marks on his peets (light.HOCK). His white next to them: his fur RING_CM away from them;
- how cream (b*, smoothed over SMOOTH_CM) his peets are, and how much creamier than his white next to them, in the
  photo itself (no light model), in its Fullbright (its light taken out), and in the shared colour (recolour.py all);
- the light the Fullbright took out there: how bright against the photo's brightest light on him (1 = brightest),
  and how blue (its blue over its red; 1 = white light);
- which photos the shared colour takes his peets' colour from.
Picture: per photo, his peets reduced to fit, then one peet at full size (1:1): the photo (him only, on white) | its
Fullbright | the shared colour | how cream, on one scale for every photo (white: b* 0; yellow: CREAM_MAX), his peets
outlined.

Usage: python tools/peets_colour.py -> data/scene/light/peets_colour.json, docs/images/light/peets_colour.png
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light  # noqa: E402
import light_fit as F  # noqa: E402
import pixel_models as px  # noqa: E402
import recolour as RC  # noqa: E402

PEET_CM = 1.0          # his peets: his white fur this close to the marks on them
RING_CM = (1.5, 3.0)   # his white next to them
SMOOTH_CM = 0.3        # how cream: his fur's colour, not single hairs
CREAM_MAX = 16.0       # the picture's scale: b* 0 (white) to this (deep cream)
MIN_MARK_PX = 200
CROP_CM = 2.0          # the crop: his peets and this much round them
PANEL = 260
FULL = 380             # the full-size crop round one peet (1:1)


def peet_zones(k, m, el, cm_per_px):
    fur = m["mask"] & (el == light.FUR) & (m["inner"] > light.EDGE_PX)
    if k == "anchor":
        reg = np.load(px.CACHE / "l0_anchor_elements.npz")["reg"]
        peet = fur & np.isin(reg, tuple(F.PEETS.values()))
    else:
        hock = m["mask"] & (el == light.HOCK)
        if hock.sum() < MIN_MARK_PX:
            return None, None
        peet = fur & (ndi.distance_transform_edt(~hock) * cm_per_px <= PEET_CM)
    d = ndi.distance_transform_edt(~peet) * cm_per_px
    ring = fur & ~peet & (d >= RING_CM[0]) & (d <= RING_CM[1])
    return peet, ring


def cream(lin, him, cm_per_px):
    return RC.broad_lab(lin, him, SMOOTH_CM / cm_per_px)[..., 2]


def measure():
    keys = list(px.PHOTOS)
    src, tgt, fine, P, have, centre, surf = RC.broad_all(keys)
    T, who, _ = RC.shared_colour(keys, src, fine, P, have)
    out, pics = {}, {}
    for k in keys:
        S = surf.get(k) or F.surface(k)
        m, cpp = S["m"], S["cm_per_px"]
        el = np.load(px.CACHE / ("l0_anchor_elements.npz" if k == "anchor" else f"l0_elements_{k}.npz"))["el"]
        peet, ring = peet_zones(k, m, el, cpp)
        if peet is None or peet.sum() < MIN_MARK_PX:
            continue
        him = m["mask"]
        photo = light.to_linear(m["rgb"].astype(float))
        A = RC.true_linear(k)
        A2 = np.load(px.CACHE / f"l3_recoloured_{k}.npz")["true"].astype(float)
        Lc = RC.anchor_light() if k == "anchor" else np.load(px.CACHE / f"l3_true_{k}.npz")["light"].astype(float)
        okx = him & np.isfinite(S["X"]).all(-1)
        Wp = np.moveaxis(RC.on_pixels(np.moveaxis(who, 0, -1), S["X"], okx, centre), -1, 0)
        b = {name: cream(x, him, cpp) for name, x in (("photo", photo), ("Fullbright", A), ("shared colour", A2))}
        r1 = lambda v: round(float(v), 1)
        lum = Lc @ F.LUMA
        out[k] = dict(
            photo=px.PHOTOS[k]["path"], peet_pixels=int(peet.sum()), white_next_to_them_pixels=int(ring.sum()),
            how_cream_b={name: dict(peets=r1(np.median(v[peet])), white_next_to_them=r1(np.median(v[ring])),
                                    peets_creamier_by=r1(np.median(v[peet]) - np.median(v[ring])))
                         for name, v in b.items()},
            light_taken_out=dict(
                peets=dict(brightness=round(float(np.median(lum[peet])), 2),
                           blue_over_red=round(float(np.median(Lc[peet][:, 2] / np.maximum(Lc[peet][:, 0], 1e-9))), 2)),
                white_next_to_them=dict(brightness=round(float(np.median(lum[ring])), 2),
                                        blue_over_red=round(float(np.median(Lc[ring][:, 2] /
                                                                            np.maximum(Lc[ring][:, 0], 1e-9))), 2))),
            shared_colour_takes_his_peets_colour_from={kk: round(float(Wp[i][peet].mean()), 2)
                                                       for i, kk in enumerate(keys) if Wp[i][peet].mean() >= 0.03},
            peets_room_cm=[round(float(v), 2) for v in np.median(S["X"][peet & okx], 0)])
        pics[k] = dict(him=him, photo=m["rgb"], A=A, A2=A2, b=b["shared colour"], peet=peet, ring=ring, cpp=cpp)
        print(k, json.dumps({x: out[k][x] for x in ("how_cream_b", "light_taken_out",
                                                    "shared_colour_takes_his_peets_colour_from")}), flush=True)
    return out, pics


def cream_image(b, him):
    t = np.clip(b / CREAM_MAX, 0, 1)
    lo, hi = np.array([245.0, 245, 245]), np.array([230.0, 175, 40])
    rgb = lo + t[..., None] * (hi - lo)
    rgb = np.where((b < 0)[..., None], lo + np.clip(-b / CREAM_MAX, 0, 1)[..., None] * (np.array([90.0, 140, 230]) - lo),
                   rgb)
    return np.where(him[..., None], rgb, 255).astype(np.uint8)


def outline(img, sel, colour):
    edge = sel & ~ndi.binary_erosion(sel, iterations=2)
    img = img.copy()
    img[edge] = colour
    return img


def picture(rep, pics, path):
    import review_sheet as rs
    rows = []
    for k, p in pics.items():
        him = p["him"]
        ys, xs = np.nonzero(p["peet"])
        pad = int(CROP_CM / p["cpp"])
        H, W = him.shape
        y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + pad)
        x0, x1 = max(0, xs.min() - pad), min(W, xs.max() + pad)
        sl = (slice(y0, y1), slice(x0, x1))
        photo = np.where(him[..., None], p["photo"], 255).astype(np.uint8)        # him only, on white
        panels = [photo, RC.show(p["A"], him), RC.show(p["A2"], him),
                  outline(outline(cream_image(p["b"], him), p["peet"], (200, 30, 30)), p["ring"], (40, 90, 200))]
        s = PANEL / max(y1 - y0, x1 - x0)
        size = (max(1, int((x1 - x0) * s)), max(1, int((y1 - y0) * s)))
        row = Image.new("RGB", (4 * (PANEL + 8) + 520, PANEL + 34), "white")
        d = ImageDraw.Draw(row)
        d.text((4, 4), f"{k} ({px.PHOTOS[k]['path'].split('/')[-1]}), x {x0}-{x1}, y {y0}-{y1}, "
                       f"{'enlarged' if s > 1 else 'reduced'} {s:.2f}x", fill=(0, 0, 0), font=rs.font(15))
        for i, im in enumerate(panels):
            row.paste(Image.fromarray(im[sl]).resize(size, Image.LANCZOS if s < 1 else Image.NEAREST),
                      (i * (PANEL + 8), 30))
        r = rep[k]
        c = r["how_cream_b"]
        lt = r["light_taken_out"]
        lines = [f"how cream (b*): peets | white next to them | creamier by",
                 *[f"  {n:13s} {v['peets']:+5.1f} | {v['white_next_to_them']:+5.1f} | {v['peets_creamier_by']:+5.1f}"
                   for n, v in c.items()],
                 f"light taken out at his peets: {lt['peets']['brightness']:.2f} of the brightest,",
                 f"  blue/red {lt['peets']['blue_over_red']:.2f} (next to them {lt['white_next_to_them']['brightness']:.2f},"
                 f" {lt['white_next_to_them']['blue_over_red']:.2f})",
                 "shared colour from: " + ", ".join(f"{kk} {v:.0%}" for kk, v in
                                                     r["shared_colour_takes_his_peets_colour_from"].items())]
        for i, t in enumerate(lines):
            d.text((4 * (PANEL + 8) + 6, 34 + 22 * i), t, fill=(0, 0, 0), font=rs.font(15))
        rows.append(row)
        lab, n = ndi.label(p["peet"])                            # full size (1:1): round the biggest peet
        big = lab == 1 + int(np.argmax(ndi.sum(p["peet"], lab, range(1, n + 1))))
        cy, cx = (int(np.median(v)) for v in np.nonzero(big))
        h = FULL // 2
        fy0, fx0 = int(np.clip(cy - h, 0, H - FULL)), int(np.clip(cx - h, 0, W - FULL))
        fs = (slice(fy0, fy0 + FULL), slice(fx0, fx0 + FULL))
        full = Image.new("RGB", (4 * (FULL + 8) + 10, FULL + 30), "white")
        ImageDraw.Draw(full).text((4, 4), f"{k} at full size (1:1), x {fx0}-{fx0 + FULL}, y {fy0}-{fy0 + FULL}",
                                  fill=(0, 0, 0), font=rs.font(15))
        for i, im in enumerate(panels):
            full.paste(Image.fromarray(im[fs]), (i * (FULL + 8), 30))
        rows.append(full)
    head = Image.new("RGB", (max(r.width for r in rows), 60), "white")
    d = ImageDraw.Draw(head)
    d.text((4, 4), "His peets in every photo that shows them, each reduced to fit, then one peet at full size: the photo "
                   "(him only) | its Fullbright | the shared colour | how cream (shared colour; white b* 0, yellow 16)",
           fill=(0, 0, 0), font=rs.font(16))
    d.text((4, 30), "Red outline: his peets (front photo: its drawn peets; others: fur within 1 cm of the marks on his "
                    "peets). Blue outline: his white 1.5-3 cm from them.", fill=(0, 0, 0), font=rs.font(16))
    out = Image.new("RGB", (head.width, head.height + sum(r.height for r in rows)), "white")
    out.paste(head, (0, 0))
    y = head.height
    for r in rows:
        out.paste(r, (0, y)); y += r.height
    out.save(path)


def main(argv=()) -> int:
    rep, pics = measure()
    doc = dict(about=__doc__.split("\n\n")[0], status="measuring only; first pass, not yet verified by the owner",
               settings=dict(peet_cm=PEET_CM, ring_cm=RING_CM, smooth_cm=SMOOTH_CM), photos=rep)
    (ROOT / "data/scene/light/peets_colour.json").write_text(json.dumps(doc, indent=1))
    picture(rep, pics, F.IMG / "peets_colour.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
