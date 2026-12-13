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
                 (688, 320), (691, 296), (687, 279), (682, 267), (682, 256)]],
        ears={"his right ear": (560, 200)}),
    "07": dict(
        curves=[[(562, 255), (567, 280), (560, 320), (552, 360), (560, 398), (585, 425), (615, 435), (640, 433),
                 (648, 413), (660, 392), (671, 378), (678, 369), (690, 358)]],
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
        curves=[[(333, 300), (360, 305), (400, 305), (450, 300), (490, 296), (510, 290), (517, 268), (518, 240),
                 (516, 212), (513, 190), (513, 172)],
                [(775, 296), (740, 305), (700, 305), (650, 300), (615, 295), (602, 288), (597, 265), (598, 235),
                 (602, 208), (606, 190), (606, 172)]],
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


def ear_regions(key, mask, curves=None):
    """Each ear in photo key: the part of him (mask) the curves cut off, found from its point; the curve's own pixels
    go to the ear beside them. Raises if a curve does not close (an ear would be more than MAX_SHARE of him)."""
    spec = EAR_LINES[key]
    H, W = mask.shape
    cut = curve_mask(H, W, spec["curves"] if curves is None else curves)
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


SHEET = ROOT / "docs/images/review/2026-12-13_ear_bases_fixed.png"
LEFT, RIGHT, APPROVED, FIRST = (255, 0, 255), (0, 150, 255), (0, 160, 0), (255, 190, 0)
VIEWS = {                       # how each photo sees him, and what each line follows (said in terms of him)
    "08": ("from the front, three-quarter from his left",
           "His left ear (right of the photo): the line runs down the inner side of the ear, just inside its pale "
           "rim, then along its base just below the shading. His right ear (left of the photo): the base runs just "
           "below the soft shaded line where the ear meets his head."),
    "03": ("his right side",
           "The line runs just outside the back rim of the ear, along its bottom just below the crease, and up its "
           "front to the notch where his outline stops being ear (the bump of smooth fur in front of it is his "
           "head, like 07's lobe)."),
    "07": ("his left side",
           "The line runs down the front of the ear, along its base just below the crease, and up to the notch "
           "behind the ear along where the ear's streaky fur ends: the lobe behind it is not ear (owner)."),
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
           "the sides of his head. Each ear's inner edge runs from the notch beside the V straight down to its "
           "base, where the ear's coarser fur ends: the fur between them is the back of his head (owner)."),
    "09": ("from above, lying flat, his ears lying back",
           "Each ear is a closed loop around the raised ear, at the edge of the shading the ear casts, and just "
           "below the crease where it meets his head."),
}


# Owner, 2026-12-13, of the first sheet: "everything seems sensible except 4 and 5, both of which you made his ears
# extend down into parts of his anatomy they shouldn't be" (07's lobe behind his ear; the middle between his ears in
# 05). An ear ends at the notch where his outline stops being ear; past it, only what carries on the ear's own shaded
# fur stays (like the front photo's approved "shaded flare below its hook"), never a bump of fur like his head's
# (lesson 52). The lines as first shown, for the sheet that shows the fix:
FIRST_DRAWN = {
    "07": [[(562, 255), (567, 280), (560, 320), (552, 360), (560, 398), (585, 425), (630, 436), (680, 433),
            (707, 418), (714, 411)]],
    "05": [[(333, 300), (360, 305), (400, 305), (450, 300), (500, 295), (548, 290), (600, 295), (650, 300),
            (700, 305), (740, 305), (775, 296)],
           [(552, 190), (550, 220), (548, 250), (548, 297)]],
    "03": [[(487, 293), (506, 322), (525, 352), (555, 380), (590, 402), (625, 404), (652, 385), (675, 350),
            (692, 312), (703, 293), (714, 281)]],
}
CUT_AT_NOTCH = {                # the notches (deepest point of his outline there) each line now passes through
    "07": [(676, 369)],         # behind his ear: the lobe below it is not ear (owner)
    "05": [(513, 181), (606, 183)],   # either side of the V: the fur between is the back of his head (owner)
    "03": [(681, 266)],         # in front of his ear: the bump after it is smooth fur like his head's (same cause)
}
KEPT_FLARES = [                 # past a small notch, the ear's own shaded fur running on to where his outline turns
    ("06", (304, 333), (275, 310, 325, 370), "06, the front of his near ear's base"),   # into his head: kept
    ("05", (379, 284), (345, 265, 405, 325), "05, the outer base of his left ear"),
    ("05", (732, 284), (710, 260, 770, 325), "05, the outer base of his right ear"),
    ("04", (471, 322), (440, 305, 495, 355), "04, the outer base of his far ear"),
    ("06", (616, 349), (600, 325, 645, 370), "06, the back of his far ear's base"),
]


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
    """The sheet for the owner's answer to the first one: each ear line redrawn (first drawn in yellow, now in its
    side's colour; the notch it now stops at numbered), then the flares checked for the same cause and kept."""
    import pixel_models as px
    import review_sheet as rs
    masks = {k: px.load(k)["mask"] for k in ("07", "05", "03", "06", "04")}

    def colour(name):
        return (LEFT, "his left ear") if name.startswith("his left") else (RIGHT, "his right ear")

    def fixed(key, box, scale, label):
        old = ear_regions(key, masks[key], FIRST_DRAWN[key])
        new = ear_regions(key, masks[key])
        marks = [(r, FIRST, "first drawn (2026-12-12)") for r in old.values()]
        marks += [(r, *colour(n)) for n, r in new.items()]
        nums = [(x, y, "notch") for x, y in CUT_AT_NOTCH[key]]
        return rs.view(key, box, marks, scale=scale, label=label, numbers=nums)

    regs = {k: ear_regions(k, masks[k]) for k in ("06", "05", "04")}
    flares = []
    for key, (x, y), box, label in KEPT_FLARES:
        r = next(r for r in regs[key].values() if r[y, x] or r[y - 3:y + 4, x - 3:x + 4].any())
        n = next(n for n, q in regs[key].items() if q is r)
        flares.append(rs.view(key, box, [(r, *colour(n))], scale=5, label=label + ":", numbers=[(x, y, "notch")]))
    items = [
        dict(title="07: the lobe behind his ear is no longer ear (your answer to 4)",
             ask="The line now stops at the notch behind his ear and runs down from it along where the ear's streaky "
                 "fur ends, to the base you approved. Yellow: where it ran before, around the lobe.",
             views=[fixed("07", (540, 240, 740, 450), 3, "07, his left side:")]),
        dict(title="05: the fur between his ears is the back of his head (your answer to 5)",
             ask="Each ear's inner edge now starts at the notch on his outline beside the V (where the ear's own edge "
                 "ends; the bump between them is his head) and runs straight down to its base, along where the "
                 "ear's coarser fur ends. The back of his head between them is about half an ear wide, as in 06. "
                 "Yellow: the split I had down the crease, and the base that ran under his head.",
             views=[fixed("05", (330, 120, 790, 330), 2, "05, from straight behind:")]),
        dict(title="03: the same mistake in front of his ear, fixed the same way. Keep it?",
             ask="Checking every place a line meets his outline for the same cause, I found one more: in 03, in front "
                 "of his ear, past the notch where the ear's outline ends, a small bump of smooth, lighter fur like "
                 "his head's (the ear's fur is streaky and greyer), the same shape as 07's lobe. You had passed this "
                 "one, so I am showing it rather than slipping it in: I cut it at the notch, like 07. If you'd "
                 "rather it stayed ear, say so and it goes back.",
             views=[fixed("03", (590, 230, 740, 420), 3, "03, his right side:")]),
        dict(title="Checked and kept: small flares at five ear bases",
             ask="These are the other places where a line meets his outline just past a small notch. In each, the "
                 "fur past the notch is the ear's own shaded fur running on down to where his outline turns into his "
                 "head, like the shaded flare below the hook you approved in the front photo (2026-11-11), not a "
                 "separate bump like 07's lobe. So I kept them as ear. If any should go, tell me which and I'll cut "
                 "it at its notch. (Every other place a line meets his outline is right at the corner where the "
                 "ear's edge turns into his head.)",
             views=flares),
    ]
    lines = ["Photos used: 07, 05, 03, 06, 04 (real photos of him, shown); the re-check also looked at 08. Your "
             "answer: \"everything seems sensible except 4 and 5, both of which you made his ears extend down into "
             "parts of his anatomy they shouldn't be\".",
             "Cause: where a part could be read either way, I gave it to the ear (07's lobe because its fur flowed "
             "on from the ear; 05's middle because a crease looked like two ears meeting), instead of stopping at "
             "the notch where his outline stops being ear. Every place a line meets his outline re-checked.",
             "Status: the fix, first pass, not yet verified by you. All the lines are still inferred and used for "
             "nothing until you approve. Only he is shown."]
    return rs.build("Where his ears end: the lobe and the middle fixed", lines, items, SHEET)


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
