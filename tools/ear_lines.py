"""Where each of his ears ends, in every photo that shows an ear (owner, 2026-12-10: his ears' fur keeps its own
colour, "the ear fur should be answered differently"; so where his ear fur ends must be decided, and never by a search
box: lesson 46).

Each ear is cut off from the rest of him by curves drawn by looking at full-resolution close-ups (lightness
contrast-stretched to see the folds), following the owner's rule for the front photo's ears (2026-11-09): "the ears
go down to the base, that's what we include. So cut it off right as you get to the flat part" (about 3 px below the
crease, where there is one), and "down to where the outline turns into the head's side". A curve runs from outside
his outline to outside it again (or closes on itself, for an ear lying inside his outline); an ear is the part of him
on the far side of the curves, found from a point on that ear. Curves are judgment calls: INFERRED, for the owner's
review, and used for nothing until approved. The front photo's ears are the owner-approved ear part (not here).

    python tools/ear_lines.py   -> the review sheet (docs/images/review/), checked against the photos
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

STATUS = "inferred: drawn by looking 2026-12-12, for the owner's review; used for nothing until approved"
LINE_PX = 1.5                   # a curve cuts his outline this wide (drawn at 4x, then each pixel it touches)
MAX_SHARE = 0.12                # an ear is never more than this share of him: a curve that does not close is caught

# photo -> dict(curves=[[(x, y), ...], ...], ears={name: a point on that ear}, notes={name: what the curve follows})
EAR_LINES = {
    "08": dict(
        curves=[[(582, 198), (592, 212), (603, 245), (618, 280), (640, 312), (665, 330), (690, 328), (708, 318)],
                [(390, 250), (402, 256), (440, 256), (480, 252), (510, 246), (522, 232)]],
        ears={"his left ear (right of the photo)": (650, 200), "his right ear (left of the photo)": (470, 190)}),
    "03": dict(
        curves=[[(487, 293), (506, 322), (525, 352), (555, 380), (590, 402), (625, 404), (652, 385), (675, 350),
                 (692, 312), (703, 293), (714, 281)]],
        ears={"his right ear": (560, 200)}),
    "07": dict(
        curves=[[(562, 255), (567, 280), (560, 320), (552, 360), (560, 398), (585, 425), (630, 436), (680, 433),
                 (707, 418), (714, 411)]],
        ears={"his left ear": (640, 260)}),
    "04": dict(
        curves=[[(511, 190), (500, 215), (493, 250), (495, 290), (505, 325), (525, 348), (560, 355), (600, 352),
                 (630, 340), (640, 300), (632, 262), (625, 240), (624, 230)],
                [(458, 333), (470, 345), (495, 349), (515, 347), (530, 353)]],
        ears={"his right ear (the near one)": (550, 240), "his left ear (behind)": (487, 262)}),
    "06": dict(
        curves=[[(285, 352), (300, 355), (340, 360), (380, 358), (415, 352), (437, 338), (447, 310), (450, 275),
                 (444, 240), (433, 216), (430, 200)],
                [(508, 184), (512, 220), (525, 260), (540, 300), (560, 335), (600, 347), (622, 354), (632, 350)]],
        ears={"his left ear (the near one)": (400, 240), "his right ear (the far one)": (560, 220)}),
    "05": dict(
        curves=[[(333, 300), (360, 305), (400, 305), (450, 300), (500, 295), (548, 290), (600, 295), (650, 300),
                 (700, 305), (740, 305), (775, 296)],
                [(552, 190), (550, 220), (548, 250), (548, 297)]],
        ears={"his left ear": (420, 200), "his right ear": (680, 200)}),
    "09": dict(
        curves=[[(420, 627), (400, 640), (395, 680), (393, 720), (385, 750), (380, 770), (395, 790), (420, 796),
                 (450, 792), (480, 780), (495, 760), (495, 730), (490, 700), (470, 660), (445, 632), (420, 627)],
                [(650, 640), (625, 648), (600, 665), (578, 688), (562, 715), (555, 745), (560, 775), (580, 800),
                 (615, 812), (660, 812), (695, 800), (710, 760), (705, 700), (690, 655), (650, 640)]],
        ears={"his right ear (left of the photo)": (440, 700), "his left ear (right of the photo)": (640, 740)}),
}


def _smooth(points, n=24):
    """A smooth curve through the points (Catmull-Rom), n samples per span: sub-pixel, never a pixel staircase."""
    p = np.asarray(points, float)
    closed = len(p) > 3 and np.allclose(p[0], p[-1])
    q = np.vstack([p[-2], p, p[1]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        p0, p1, p2, p3 = q[i - 1], q[i], q[i + 1], q[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(q[-2])
    return np.asarray(out)


def curve_mask(H, W, curves):
    """Every pixel a curve passes through (drawn at 4x, LINE_PX wide)."""
    img = Image.new("L", (W * 4, H * 4), 0)
    d = ImageDraw.Draw(img)
    for c in curves:
        d.line([tuple(v) for v in _smooth(c) * 4], fill=255, width=max(1, int(round(LINE_PX * 4))), joint="curve")
    return (np.asarray(img) > 0).reshape(H, 4, W, 4).any((1, 3))


def ear_regions(key, mask):
    """Each ear in photo key: the part of him (mask) the curves cut off, found from its point; the curve's own pixels
    go to the ear beside them. Raises if a curve does not close (an ear would be more than MAX_SHARE of him)."""
    spec = EAR_LINES[key]
    H, W = mask.shape
    cut = curve_mask(H, W, spec["curves"])
    lab_, _ = ndi.label(mask & ~cut)                                   # 4-connected: a diagonal line still cuts
    out, taken = {}, np.zeros((H, W), bool)
    for name, (x, y) in spec["ears"].items():
        k = lab_[int(y), int(x)]
        if k == 0:
            raise ValueError(f"{key}: the point on {name} is not on him or lies on a curve")
        ear = lab_ == k
        if ear.sum() > MAX_SHARE * mask.sum():
            raise ValueError(f"{key}: {name} is {ear.sum() / mask.sum():.0%} of him: a curve does not close")
        ear |= ndi.binary_dilation(ear) & cut & mask & ~taken            # the curve's pixels beside it
        taken |= ear
        out[name] = ear
    return out


SHEET = ROOT / "docs/images/review/2026-12-12_ear_bases.png"
LEFT, RIGHT, APPROVED = (255, 0, 255), (0, 150, 255), (0, 160, 0)
VIEWS = {                       # how each photo sees him, and what each line follows (said in terms of him)
    "08": ("from the front, three-quarter from his left",
           "His left ear (right of the photo): the line runs down the inner side of the ear, just inside its pale "
           "rim, then along its base just below the shading. His right ear (left of the photo): the base runs just "
           "below the soft shaded line where the ear meets his head."),
    "03": ("his right side",
           "The line runs just outside the back rim of the ear, along its bottom just below the crease, and up its "
           "front to where the outline turns into his head."),
    "07": ("his left side",
           "The line runs down the front of the ear and along its base just below the crease. It takes in the "
           "lobe behind the ear (question 4)."),
    "04": ("from behind, three-quarter from his right",
           "His right ear (the near one): along its back rim, and along its base below the fluffy white hairs over "
           "its bottom (those hairs are counted as ear). His left ear (behind): down to the notch where the outline "
           "turns into his head. The two ears part along the near ear's pale rim (the rim goes with the near ear)."),
    "06": ("from behind, three-quarter from his left",
           "His left ear (the near one): its inner edge starts at the notch where the ear meets the flat top of his "
           "head and follows where the shading of the ear's back fades; its base runs just below where the ear's "
           "darker streaks end, from where the outline turns into the side of his head. His right ear (the far "
           "one): from where the outline starts to rise off the top of his head, down to its base."),
    "05": ("from straight behind",
           "Each base runs where the streaky ear fur gives way to bright fluff, from where the outline turns into "
           "the sides of his head. Between his ears the line runs down the crease below the V (question 5)."),
    "09": ("from above, lying flat, his ears lying back",
           "Each ear is a closed loop around the raised ear, at the edge of the shading the ear casts, and just "
           "below the crease where it meets his head."),
}


def _view(key, mask, regs, rs, margin=30, label=""):
    """One photo: each ear outlined in its side's colour, boxed to the ears (photo pixels), close-up about 760 px."""
    ys, xs = np.nonzero(np.any(list(regs.values()), 0))
    H, W = mask.shape
    box = (max(xs.min() - margin, 0), max(ys.min() - margin, 0), min(xs.max() + margin, W), min(ys.max() + margin, H))
    sc = int(max(1, min(3, round(760 / (box[2] - box[0])))))
    marks = [(r, LEFT if n.startswith("his left") else RIGHT, "his left ear" if n.startswith("his left") else
              "his right ear") for n, r in regs.items()]
    return rs.view(key, box, marks, scale=sc, label=label)


def review():
    """The review sheet: every ear's base line on each photo, then the owner's questions. Returns the paths."""
    import pixel_models as px
    import review_sheet as rs
    import light
    regs, masks = {}, {}
    for key in EAR_LINES:
        masks[key] = px.load(key)["mask"]
        regs[key] = ear_regions(key, masks[key])
    anchor = light.regions() == 5
    a_view = rs.view("anchor", (330, 180, 735, 340), [(anchor & px.load("anchor")["mask"], APPROVED,
                                                     "both ears in the front photo, approved 2026-11-11")],
                     scale=2, label="For comparison (approved):")

    def views(keys):
        return [_view(k, masks[k], regs[k], rs, label=f"{k}, {VIEWS[k][0]}:") for k in keys]

    def says(keys):
        return "\n".join(f"{k} ({VIEWS[k][0]}): {VIEWS[k][1]}" for k in keys)

    answer = ("If one is right, nothing to do. If one should move, tell me the photo, which ear, and which way "
              "(higher or lower on him, further in or out), and I'll redraw it and show you again.")
    items = [
        dict(title="His ears from the front and the sides (08, 03, 07): is each line where his ear fur ends?",
             ask="Your rule for the front photo: \"the ears go down to the base, that's what we include. So cut it "
                 "off right as you get to the flat part\", down to where the outline turns into the head's side. "
                 "I drew each line by looking, the same way. Where a coloured outline runs along his edge it is his "
                 "own outline; where it crosses him it is the line I drew.\n" + says(("08", "03", "07")) + "\n"
                 + answer,
             views=[a_view] + views(("08", "03", "07"))),
        dict(title="His ears from behind (04, 06, 05): is each line where his ear fur ends?",
             ask=says(("04", "06", "05")) + "\n" + answer, views=views(("04", "06", "05"))),
        dict(title="His ears from above (09): are these his ears?",
             ask="Here his ears lie back on his head, inside his outline, so no line meets his edge. "
                 + VIEWS["09"][1] + " His left ear looks bigger in this photo even after I pulled its inner side in "
                 "to the ear's ridge (about a quarter wider); I take that to be how he was lying.\n"
                 + answer, views=views(("09",))),
        dict(title="07, his left side: the lobe behind his ear",
             ask="Behind his ear, below a notch in his outline, a lobe sticks out backwards. Its fur flows on from "
                 "the lower part of the ear, so I counted it as his ear (the back of the ear's base, flaring out). "
                 "It could instead be (a) the tip of his other ear showing behind, or (b) the top of his head. "
                 "Which is it? If (a) or (b), I'll cut it off at the notch.",
             views=[rs.view("07", (600, 330, 740, 445), [(regs["07"]["his left ear"], LEFT, "his left ear")], scale=4,
                            label="The lobe:")]),
        dict(title="05, from behind: the fur between his ears",
             ask="Below the V between his ears, a soft darker crease runs straight down. I took it as the backs of "
                 "his two ears meeting, and split them there, so all of that fur is ear. But in 06 there is a "
                 "stretch of flat head about half an ear wide between his ears, so the middle here could be the "
                 "back of his head instead. "
                 "If it's his head, I'll start each ear's inner edge at the small bump on his outline either side of "
                 "the V and run it down to the base.",
             views=[_view("05", masks["05"], regs["05"], rs, label="Between his ears:") | dict(
                 box=(470, 160, 630, 310), scale=4)]),
    ]
    lines = ["Photos used: 08, 03, 07, 04, 06, 05, 09 (real photos of him), and the front photo's approved ear part "
             "for comparison. 17 and 10 show no ear.",
             "Status: first pass, not yet verified by you. Every line here is inferred (drawn by looking at "
             "full-resolution close-ups) and used for nothing until you approve it. Only he is shown.",
             "After you approve: his ear fur becomes its own part (light out, its own colour kept, as you decided), "
             "and the ears never looked at spot by spot yet (08's right ear, 04's far ear, both ears in 09) get that "
             "pass."]
    return rs.build("Where his ears end: one line at each ear's base", lines, items, SHEET)


def main(argv) -> int:
    import pixel_models as px
    for key in EAR_LINES:
        m = px.load(key)
        regs = ear_regions(key, m["mask"])
        print(key, {n: int(r.sum()) for n, r in regs.items()})
    if "--sizes" not in argv:
        print("\n".join(review()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
