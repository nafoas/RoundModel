"""His peets on the front photo's Fullbright, kept exactly as far from his forehead as they are in the photo (owner,
2026-12-18: "Measure the RGB difference between his shiny peets from his front angle, and another angle in direct
illumination- his forehead, or something, from the same immutable anchor bnuy image. Figure out the RGB difference.
Then, apply that to the too shiny area of his peets in the Fullbright Bnuy version. That way, they will be exactly the
same distance from each other before and after, so his peets won't be any brighter relative to him than they were
before. Since they are artificially brightened. Then, see if that helps his underside angle.").

FIRST PASS, NOT APPLIED: the approved Fullbright (.cache/l3_first_look_anchor.npz) is not changed; the shifted one is
kept apart (.cache/l3_anchor_peets_shifted.npz) until the owner decides. His peets are a Sensitive Bnuy Area.

On the anchor (data/photos/anchor_front.webp), each peet on its own (his peets are two parts, like his ears):
- its white fur (light_fit.PEETS, the same fur light_fit measures) and his forehead's (light_fit.forehead): the mean
  colour of each, sRGB 0-255 per channel, in the photo and in the Fullbright; the peet's offset is the photo's
  difference minus the Fullbright's, so after it the peet is exactly the photo's distance from his forehead;
- the offset is added to every pixel of the peet: its fur, the marks on it, its edge and flagged pixels, so each keeps
  its exact distance to every other (every hair and mark kept; a mark left out would come out lighter against the fur
  it sits in). In sRGB carried past white: the Fullbright has colour past full white on his right peet, and clipped
  there its hairs would be lost;
- beyond the peet the offset fades out over FADE_CM (Gaussian) on him, so no edge appears that the photo lacks; where
  the peet meets the photo's background nothing is faded;
- a pixel the offset would take below black is set just above black (counted and shown);
- the light is updated (the photo over the new colour), so relit he is still the photo exactly.
Then each photo that shows his peets: its peets against its own white (the anchor: his forehead; the others: where
their light on him is brightest, light_fit "its brightest light"), in the photo and in its Fullbright, to see whether
the front's peets now agree better with the photo from underneath (10).

Usage: python tools/peets_shift.py -> data/scene/light/peets_shift.json, docs/images/light/peets_shift.png,
.cache/l3_anchor_peets_shifted.npz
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

FADE_CM = 0.3                  # the offset fades out beyond each peet over this (sigma); 0.15 left a hard dark line
                               # along the top of his left peet (looked at 2x, 2026-12-21)
FLOOR = 1e-5                   # just above black (linear): where the offset would go below it
OTHERS = ("10", "07", "08", "03")   # the other photos that show his peets; 10 is from underneath
UNDERSIDE = "10"
CROP = (230, 1060, 820, 1270)  # his peets on the anchor (x0, y0, x1, y1), shown at full size
ZOOM = {"his right peet": (240, 1080, 480, 1250), "his left peet": (560, 1100, 800, 1260)}   # shown at 2x
OUT_JSON = ROOT / "data/scene/light/peets_shift.json"
OUT_IMG = F.IMG / "peets_shift.png"
OUT_CACHE = px.CACHE / "l3_anchor_peets_shifted.npz"


def srgb_ext(v):
    """Linear light to sRGB 0-255, carried past white (above 1 stays above 255)."""
    v = np.maximum(np.asarray(v, float), 0)
    return 255.0 * np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def lin_ext(c):
    """sRGB 0-255 (past white allowed) to linear light; below 0 gives 0."""
    c = np.maximum(np.asarray(c, float), 0) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def fade(peet, him, cm_per_px, fade_cm=None):
    """How much of a peet's offset each pixel takes: 1 on the peet, fading (Gaussian, sigma fade_cm) on the rest of
    him, 0 off him."""
    fade_cm = FADE_CM if fade_cm is None else fade_cm
    d = ndi.distance_transform_edt(~peet) * cm_per_px
    return np.where(peet, 1.0, np.exp(-d ** 2 / (2 * fade_cm ** 2))) * him


def offset(photo, fb, peet_fur, white):
    """The photo's (peet - white) minus the Fullbright's: mean colour, sRGB, per channel."""
    d_photo = photo[peet_fur].mean(0) - photo[white].mean(0)
    d_fb = fb[peet_fur].mean(0) - fb[white].mean(0)
    return d_photo, d_fb, d_photo - d_fb


def shifted(A, weight_offsets):
    """The Fullbright A (linear) with each (weight, offset) added in sRGB; returns the new colour (linear; exactly A
    wherever no offset reaches), where it would have gone below black, and where it changed."""
    add = np.zeros(A.shape)
    for w, o in weight_offsets:
        add = add + w[..., None] * np.asarray(o, float)
    touched = (np.abs(add) >= 0.01).any(-1)          # a hundredth of a level: no change
    s = srgb_ext(A[touched]) + add[touched]
    below = np.zeros(A.shape[:2], bool)
    below[touched] = (s < 0).any(-1)
    A2 = A.copy()
    A2[touched] = np.maximum(lin_ext(s), FLOOR)
    return A2, below, touched


def lab_of(srgb):
    return light.lab(np.clip(np.asarray(srgb, float), 0, 255)[None, None])[0, 0]


def against(img, peet, white):
    """A peet against its photo's white: mean colours, their difference (sRGB), and L*, b* differences."""
    P, W = img[peet].mean(0), img[white].mean(0)
    lp, lw = lab_of(P), lab_of(W)
    r1 = lambda v: round(float(v), 1)
    return dict(peet_srgb=[r1(v) for v in P], white_srgb=[r1(v) for v in W], peet_minus_white=[r1(v) for v in P - W],
                L_minus_white=r1(lp[0] - lw[0]), b_minus_white=r1(lp[2] - lw[2]), peet_lab=[r1(v) for v in lp])


def anchor():
    S = F.surface("anchor")
    m, cpp = S["m"], S["cm_per_px"]
    him, rgb = m["mask"], m["rgb"].astype(float)
    z = np.load(px.CACHE / "l0_anchor_elements.npz")
    el, reg = z["el"], z["reg"]
    A = np.load(px.CACHE / "l3_first_look_anchor.npz")["true"].astype(float)
    fb = srgb_ext(A)
    fur = him & (el == light.FUR) & (m["inner"] > light.EDGE_PX)
    fh = F.forehead(el, fur)
    peets, wo, rep = {}, [], {}
    for name, r in F.PEETS.items():
        p = him & (reg == r)
        d_photo, d_fb, o = offset(rgb, fb, p & fur, fh)
        w = fade(p, him, cpp)
        wo.append((w, o))
        peets[name] = dict(peet=p, fur=p & fur, w=w)
        rep[name] = dict(pixels=int(p.sum()), white_fur_pixels=int((p & fur).sum()),
                         elements_shifted={light_name(e): int(n) for e, n in zip(*np.unique(el[p], return_counts=True))},
                         photo_minus_forehead=[round(float(v), 1) for v in d_photo],
                         fullbright_minus_forehead=[round(float(v), 1) for v in d_fb],
                         offset_added=[round(float(v), 1) for v in o],
                         fullbright_past_full_white_before=int((A[p] > 1).any(-1).sum()))
    A2, below, touched = shifted(A, wo)
    fb2 = srgb_ext(A2)
    I = light.to_linear(rgb)
    L2 = np.where(him[..., None], I / np.maximum(A2, 1e-6), 1.0)
    back = np.round(light.to_srgb(A2 * L2)).astype(np.uint8)
    for name, pz in peets.items():
        p, pf = pz["peet"], pz["fur"]
        ring = fur & ~p & (ndi.distance_transform_edt(~p) * cpp <= 1.0)
        rep[name].update(
            after_minus_forehead=[round(float(v), 1) for v in fb2[pf].mean(0) - fb2[fh].mean(0)],
            past_full_white_after=int((A2[p] > 1).any(-1).sum()),
            below_black=int((below & p).sum()),
            against_his_fur_within_1cm=dict(
                photo=[round(float(v), 1) for v in rgb[pf].mean(0) - rgb[ring].mean(0)],
                fullbright=[round(float(v), 1) for v in fb[pf].mean(0) - fb[ring].mean(0)],
                shifted=[round(float(v), 1) for v in fb2[pf].mean(0) - fb2[ring].mean(0)]))
    beyond = touched & ~np.any([pz["peet"] for pz in peets.values()], 0)
    rep_all = dict(
        peets=rep, fade_cm=FADE_CM,
        his_pixels_changed=int(touched.sum()),
        changed_beyond_his_peets=dict(pixels=int(beyond.sum()),
                                      regions={light.REGION_NAMES.get(int(k), str(int(k))): int(n)
                                               for k, n in zip(*np.unique(reg[beyond], return_counts=True))}),
        below_black_set_just_above=int((below & him).sum()),
        relit_identical_to_the_photo=int(((back == m["rgb"]).all(-1) & him).sum()), pixels_of_him=int(him.sum()),
        forehead_unchanged=bool(np.array_equal(A2[fh], A[fh])),
        unchanged_beyond_the_fade=bool(np.array_equal(A2[~touched], A[~touched])))
    both = np.any([pz["fur"] for pz in peets.values()], 0)
    sides = dict(photo=rgb, fullbright=fb, shifted=fb2)
    vs = {nm: {**{pn: against(img, pz["fur"], fh) for pn, pz in peets.items()}, "both peets": against(img, both, fh)}
          for nm, img in sides.items()}
    return dict(S=S, A=A, A2=A2, L2=L2, below=below, touched=touched, peets=peets, fh=fh, rep=rep_all, vs=vs)


ELEMENTS = {light.FUR: "fur", light.EDGE: "edge (his outermost px)", light.HOCK: "the marks on his peets",
            light.FLAG_DARK: "flagged dark", light.FLAG_BRIGHT: "flagged bright", light.FLAG_COLOUR: "flagged colour",
            light.STRAND: "whiskers and wisps", light.FORM: "form"}


def light_name(e):
    return ELEMENTS.get(int(e), f"element {int(e)}")


def other(k):
    """A photo's peets (peets_colour.peet_zones: its fur within 1 cm of the marks on his peets) against its own
    white (where its light on him is brightest), in the photo and its Fullbright."""
    import peets_colour as PC
    S = F.surface(k)
    m = S["m"]
    el = np.load(px.CACHE / f"l0_elements_{k}.npz")["el"]
    c = np.load(px.CACHE / f"l3_true_{k}.npz")
    peet, _ = PC.peet_zones(k, m, el, S["cm_per_px"])
    if peet is None:
        return None
    fb = srgb_ext(c["true"].astype(float))
    white = c["brightest"]
    return dict(S=S, peet=peet, fb=fb, vs=dict(photo=against(m["rgb"].astype(float), peet, white),
                                               fullbright=against(fb, peet, white)),
                light_at_peets=round(float(np.median((c["light"][peet] @ F.LUMA))), 2),
                fullbright_past_full_white=int((c["true"][peet] > 1).any(-1).sum()))


def gap(a, b):
    """How far apart two photos have his peets against their own white: mean of the three channels' differences
    (sRGB levels), and the L*, b* differences."""
    r1 = lambda v: round(float(v), 1)
    return dict(srgb=r1(np.abs(np.subtract(a["peet_minus_white"], b["peet_minus_white"])).mean()),
                L=r1(a["L_minus_white"] - b["L_minus_white"]), b=r1(a["b_minus_white"] - b["b_minus_white"]))


def show(srgb, him):
    return np.where(him[..., None], np.clip(np.round(srgb), 0, 255), 255).astype(np.uint8)


def picture(R, others, path):
    import review_sheet as rs
    S = R["S"]
    him, rgb = S["m"]["mask"], S["m"]["rgb"]
    panels = [show(rgb, him), show(srgb_ext(R["A"]), him), show(srgb_ext(R["A2"]), him)]
    names = ["the photo (him only)", "the Fullbright now (approved)", "the Fullbright with the shift (first pass)"]
    marks = panels[2].copy()
    edge = R["touched"] & ~ndi.binary_erosion(R["touched"], iterations=2)
    for pz in R["peets"].values():
        pe = pz["peet"] & ~ndi.binary_erosion(pz["peet"], iterations=2)
        marks[pe] = (200, 30, 30)
    marks[edge] = (40, 90, 200)
    marks[R["below"] & him] = (255, 0, 255)
    past = him & (R["A2"] > 1).any(-1) & R["touched"]
    marks[past] = (255, 150, 0)
    rows = []
    f15, f18 = rs.font(15), rs.font(18)

    def strip(arrs, labels, box, scale, title):
        x0, y0, x1, y1 = box
        ims = [Image.fromarray(a[y0:y1, x0:x1]) for a in arrs]
        if scale != 1:
            ims = [i.resize((i.width * scale, i.height * scale), Image.NEAREST) for i in ims]
        row = Image.new("RGB", (sum(i.width for i in ims) + 10 * (len(ims) - 1), ims[0].height + 52), "white")
        d = ImageDraw.Draw(row)
        d.text((4, 4), title, fill=(0, 0, 0), font=f18)
        x = 0
        for i, t in zip(ims, labels):
            d.text((x + 4, 28), t, fill=(0, 0, 0), font=f15)
            row.paste(i, (x, 52)); x += i.width + 10
        return row

    rows.append(strip(panels, names, CROP, 1, f"His peets on the front photo at full size (1:1), x {CROP[0]}-{CROP[2]}, "
                                              f"y {CROP[1]}-{CROP[3]}"))
    for nm, box in ZOOM.items():
        rows.append(strip(panels, names, box, 2, f"{nm}, enlarged 2x (x {box[0]}-{box[2]}, y {box[1]}-{box[3]})"))
    shiny = panels[1].copy()
    on_peets = np.any([pz["peet"] for pz in R["peets"].values()], 0)
    shiny[on_peets & (R["A"] > 1).any(-1)] = (255, 150, 0)
    rows.append(strip([shiny, marks], ["the Fullbright now: orange = past full white (shown flat white)",
                                       "with the shift: red peets, blue fade's reach, magenta below black"], CROP, 1, "Where it is past white, and where the shift "
                                                                       "goes (full size)"))
    sw = Image.new("RGB", (1790, 300), "white")
    d = ImageDraw.Draw(sw)
    d.text((4, 4), "Each photo's peets (left square) beside its own white (right square), mean colours; L*, b*: the peets "
                   "minus the white. The anchor: each peet, his forehead. The others: their peets, where their light is "
                   "brightest.",
           fill=(0, 0, 0), font=f15)
    items = [(f"anchor {side}, {pn.split()[1]}", R["vs"][key][pn]) for pn in F.PEETS
             for side, key in (("photo", "photo"), ("Fullbright now", "fullbright"), ("with the shift", "shifted"))]
    for k, o in others.items():
        items += [(f"{k} photo", o["vs"]["photo"]), (f"{k} Fullbright", o["vs"]["fullbright"])]
    x, y = 4, 34
    for label, v in items:
        if x + 240 > sw.width:
            x, y = 4, y + 130
        d.rectangle((x, y, x + 60, y + 60), fill=tuple(int(c) for c in np.clip(v["peet_srgb"], 0, 255)))
        d.rectangle((x + 62, y, x + 122, y + 60), fill=tuple(int(c) for c in np.clip(v["white_srgb"], 0, 255)))
        d.text((x, y + 64), label, fill=(0, 0, 0), font=f15)
        d.text((x, y + 84), f"L* {v['L_minus_white']:+.1f}, b* {v['b_minus_white']:+.1f}", fill=(0, 0, 0), font=f15)
        x += 250
    rows.append(sw.crop((0, 0, sw.width, y + 110)))
    u = others.get(UNDERSIDE)
    if u is not None:
        m = u["S"]["m"]
        uh = m["mask"]
        lab, n = ndi.label(u["peet"])
        big = lab == 1 + int(np.argmax(ndi.sum(u["peet"], lab, range(1, n + 1))))
        cy, cx = (int(np.median(v)) for v in np.nonzero(big))
        H, W = uh.shape
        half = 290
        y0, x0 = int(np.clip(cy - half, 0, H - 2 * half)), int(np.clip(cx - half, 0, W - 2 * half))
        box = (x0, y0, x0 + 2 * half, y0 + 2 * half)
        rows.append(strip([show(m["rgb"], uh), show(u["fb"], uh)], ["the photo (him only)", "its Fullbright"], box, 1,
                          f"The photo from underneath (10): one peet at full size (1:1), x {box[0]}-{box[2]}, "
                          f"y {box[1]}-{box[3]}"))
    W = max(r.width for r in rows)
    out = Image.new("RGB", (W, sum(r.height + 20 for r in rows)), "white")
    y = 0
    for r in rows:
        out.paste(r, (0, y)); y += r.height + 20
    out.save(path)


def main(argv=()) -> int:
    R = anchor()
    others = {}
    for k in OTHERS:
        o = other(k)
        if o is not None:
            others[k] = o
    under = others[UNDERSIDE]["vs"]["fullbright"]
    compare = {}
    for pn in (*F.PEETS, "both peets"):
        compare[pn] = dict(fullbright_now=gap(R["vs"]["fullbright"][pn], under),
                           with_the_shift=gap(R["vs"]["shifted"][pn], under),
                           photos_themselves=gap(R["vs"]["photo"][pn], others[UNDERSIDE]["vs"]["photo"]))
    doc = dict(
        about=__doc__.split("\n\n")[0], status="first pass, NOT applied: the approved Fullbright is unchanged; "
                                               "not yet verified by the owner",
        photos=dict(anchor=px.PHOTOS["anchor"]["path"], **{k: px.PHOTOS[k]["path"] for k in others}),
        anchor=R["rep"], anchor_peets_against_his_forehead=R["vs"],
        others={k: dict(vs=o["vs"], light_at_peets=o["light_at_peets"],
                        fullbright_past_full_white=o["fullbright_past_full_white"]) for k, o in others.items()},
        front_against_underneath=dict(
            about="the front's peets against his forehead, minus the underside photo's (10) peets against its own "
                  "white, both in their Fullbright (the last: both photos as they are). srgb: mean of the three "
                  "channels' differences, 0-255; L, b: L*, b*. 0 = they agree.", **compare))
    OUT_JSON.write_text(json.dumps(doc, indent=1))
    np.savez_compressed(OUT_CACHE, true=R["A2"].astype(np.float32), light=R["L2"].astype(np.float32))
    picture(R, others, OUT_IMG)
    print(json.dumps(dict(anchor=R["rep"], front_against_underneath=compare), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
