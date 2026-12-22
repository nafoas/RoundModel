"""Line the photos up on the model by his nose, mouth, eyes and ear bases (owner, 2026-12-16: "Line them up"; used
for 08, 09, 03 and 07 only, owner 2026-12-22: "Line those four up").

Found 2026-12-15 (tools/registration_check.py): each photo is placed by its labelled angle and his outline fitted
to his box (pixel_models.fit_to_box; owner's method of 2026-12-04, no landmarks), and that put 08, 09 and 10's nose
and eyes 31-47 deg from where the front photo puts them. Everything that matches a spot of him between photos (the
build, the most directly lit map, the shared colour) went by those placements.

The line-up: one rigid move per photo (a turn about his box centre and a small shift; his size stays what his box
gave), on top of the box fit and before the seam optimizer's stage A, chosen so the photo's marks land on the same
marks already placed. In a chain (owner, 2026-12-04: "each photo is placed against the already-placed photo it
shares the most with, starting from the anchor"):
  1. the photos that show two or more of his face marks (nose, mouth, eyes): onto the front photo's;
  2. his ear bases: the front photo sees only his ear tips over his head, so his ear bases are measured on the photos
     placed in step 1 that see them (from above and the front three-quarter), and the photos that show only one eye
     or only his ears are placed by those (and their eye) next.
A mark is the median room point of its pixels at least INNER_PX inside his outline (depth right at his edge is
unreliable); an ear's base is the fifth of its pixels nearest his centre (chosen at the box fit). The move pays for
its size (TURN_DEG, SHIFT_CM), so a photo with few marks only moves as much as they ask.

Kept only if his body agrees too (the check the marks do not control): a photo's line-up is kept only if its
surface then lies on the surface of the photos placed before it at least as closely as at its box fit (median gap
where both see him head-on). Where his marks and his body disagree, it is him: he holds his head differently in
that photo, and no rigid move can match both; that photo keeps its box fit, and the seam optimizer places it by its
body as before. He moves between photos, so a mark landing within a centimetre or so is him, not the placement. His
peets are a check, never fitted: the front photo sees their toes and 10 their soles, so they are not the same marks.

Tried first (2026-12-16) and dropped: (1) letting the marks also resize him: no better, and his size is his
biology; (2) turning only the photo's labelled angle and fitting his outline to his box again at the new angle:
worse everywhere (his outline at a slant does not centre where the box's does).

The front photo never moves. Measuring and placing only: nothing of any photo is traced or cut out.

Usage: python tools/lineup.py [--picture: redraw only] -> data/scene/overlay/lineup.json (read by pixel_models.place:
       every tool that places a photo), docs/images/overlay/lineup.png (each photo's marks before and after)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light  # noqa: E402
import pixel_models as px  # noqa: E402
import seam_optimizer as so  # noqa: E402

FACE = ("nose", "mouth", "eye_left", "eye_right")
EARS = ("ear_left", "ear_right")
WEIGHT = {"nose": 1.0, "mouth": 1.0, "eye_left": 1.0, "eye_right": 1.0, "ear_left": 0.5, "ear_right": 0.5}
MARK_CM = 0.5          # how closely a mark is asked to land (sigma): his marks are a few mm across
USE = ("08", "09", "03", "07")   # the photos lined up (owner, 2026-12-22: "Line those four up"): the rest keep the
                                 # place their body gives them (17: its body disagrees; 10: lined up by its face, it
                                 # leaves his underside, he is mid-roll in it; 04, 06, 05: by his ear bases, which
                                 # 08 and 09 put 4.8-6.3 cm apart, they leave his back)
TURN_DEG = 45.0        # the move's own cost, each as much as one mark MARK_CM off: a 45 deg turn (his round body
SHIFT_CM = 1.0         # cannot tell how he is turned; his marks can), a 1 cm shift (his box set where he is)
HEAD_ON = 0.5          # the body check: cells both photos see at least this head-on (cos)
MIN_CELLS = 500        # ...and at least this many of them, else there is nothing to check against
INNER_PX = light.EDGE_PX + 6
EAR_BASE_SHARE = 0.2
MIN_PX = 40
OUT = px.LINEUP


def boxed(k, box):
    """A photo's pixel model, its placement before the line-up (the box fit; the anchor as approved), room points."""
    m = px.load(k)
    pl = px.anchor_placement(m) if k == "anchor" else px.fit_to_box(m, box)
    return m, pl, px.room(m, pl)


def elements(k):
    return np.load(px.CACHE / ("l0_anchor_elements.npz" if k == "anchor" else f"l0_elements_{k}.npz"))["el"]


def marks_of(k, m, X, centre):
    """Each mark this photo shows: name -> (its pixels' camera points, pixel count). Chosen once, at the placement
    given (sides are his: room X against his centre; an ear's base: the fifth of its pixels nearest his centre)."""
    el = elements(k)
    ok = m["mask"] & m["measured"] & np.isfinite(X).all(-1) & (m["inner"] > INNER_PX)
    out = {}

    def blobs(els, close):
        s = ok & np.isin(el, els)
        lab, n = ndi.label(ndi.binary_closing(s, iterations=close) & ok)
        if not n:
            return []
        sizes = ndi.sum(s, lab, range(1, n + 1))
        return [((lab == j + 1) & s, int(sizes[j])) for j in np.argsort(-sizes) if sizes[j] >= MIN_PX]

    for name, els in (("nose", (light.NOSE,)), ("mouth", (light.MOUTH,))):
        b = blobs(els, 3)
        if b:
            out[name] = (m["P"][b[0][0]], b[0][1])
    for sel, n in blobs((light.EYE, light.EYE_AND_RING), 3)[:2]:
        name = "eye_left" if np.median(X[sel], 0)[0] > centre[0] else "eye_right"
        if name not in out:
            out[name] = (m["P"][sel], n)
    for sel, n in blobs((light.EAR_INSIDE, light.EAR_FUR, light.EAR_MARK), 5)[:2]:
        P, Xs = m["P"][sel], X[sel]
        d = np.linalg.norm(Xs - centre, axis=1)
        near = d <= np.quantile(d, EAR_BASE_SHARE)
        name = "ear_left" if Xs[near].mean(0)[0] > centre[0] else "ear_right"
        if name not in out:
            out[name] = (P[near], int(near.sum()))
    return out


def at(marks, pl):
    """The marks' room points under a placement: the median of their pixels."""
    return {n: np.median(P @ pl["M"].T + pl["shift"], 0) for n, (P, _) in marks.items()}


def peets_of(k, m, X):
    el = elements(k)
    s = m["mask"] & np.isfinite(X).all(-1) & (el == light.HOCK)
    lab, n = ndi.label(ndi.binary_closing(s, iterations=8))
    if not n:
        return []
    sizes = ndi.sum(s, lab, range(1, n + 1))
    return [m["P"][(lab == j + 1) & s] for j in np.argsort(-sizes)[:4] if sizes[j] >= MIN_PX]


def kabsch(P, Q, w, centre):
    a, b = P - centre, Q - centre
    U, _, Vt = np.linalg.svd((b * w[:, None]).T @ a)
    D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    from scipy.spatial.transform import Rotation
    return Rotation.from_matrix(U @ D @ Vt).as_rotvec()


def fit(P, Q, w, centre):
    """The rigid move (turn, shift) taking marks P onto Q, paying for its own size."""
    def res(q):
        d = (so.move(P, np.r_[q, 0.0], centre) - Q) / MARK_CM * np.sqrt(w)[:, None]
        return np.r_[d.ravel(), q[:3] / np.radians(TURN_DEG), q[3:6] / SHIFT_CM]
    starts = [np.zeros(6)]
    if len(P) >= 2:                                              # also from the best turn of the marks themselves
        starts.append(np.r_[kabsch(P, Q, w, centre), np.zeros(3)])
    return min((least_squares(res, q0) for q0 in starts), key=lambda r: r.cost).x


def gap(grid, earlier):
    """How closely one photo's surface lies on the surface of the photos placed before it: per cell the first of
    them (in the chain's order) that sees it head-on; the median gap (cm) and how many cells, both head-on."""
    r, cos = grid
    ref = np.full(r.shape, np.nan)
    for rj, cj in earlier:
        take = np.isnan(ref) & np.isfinite(rj) & (cj > HEAD_ON)
        ref[take] = rj[take]
    both = np.isfinite(r) & (cos > HEAD_ON) & np.isfinite(ref)
    n = int(both.sum())
    return (float(np.median(np.abs(r - ref)[both])) if n >= MIN_CELLS else None), n


def angle(p, q, centre):
    u, v = p - centre, q - centre
    return float(np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))))


def main(argv=()) -> int:
    box = px.his_box()
    centre = np.asarray(box["centre_cm"])
    if "--picture" in argv:                                      # redraw from the numbers already measured
        doc = json.loads(OUT.read_text())
        mk = doc["marks_room_cm"]
        before = {k: {n: np.asarray(v["box_fit"]) for n, v in ms.items()} for k, ms in mk.items()}
        after = {k: {n: np.asarray(v["now"]) for n, v in ms.items()} for k, ms in mk.items()}
        kept = {k: v["kept"] for k, v in doc["photos"].items()}
        ref = {n: np.asarray(v) for n, v in doc["lined_up_to_room_cm"].items()}
        picture(before, after, kept, centre, ref, ROOT / "docs/images/overlay/lineup.png")
        return 0
    keys = list(px.PHOTOS)
    models, marks, peets, before, after, pls, boxpl = {}, {}, {}, {}, {}, {}, {}
    for k in keys:
        m, pl, X = boxed(k, box)
        models[k], pls[k], boxpl[k] = m, pl, pl
        marks[k] = marks_of(k, m, X, centre)
        peets[k] = peets_of(k, m, X)
        before[k] = at(marks[k], pl)
        after[k] = dict(before[k])
        print(f"  {k}: " + ", ".join(f"{n} ({v[1]} px)" for n, v in marks[k].items()), flush=True)
    grid = lambda k, pl: tuple(px.on_grid(models[k], pl, centre)[i] for i in (0, 2))
    placed = [grid("anchor", pls["anchor"])]                     # the photos placed so far, in the chain's order
    ref = {n: before["anchor"][n] for n in FACE if n in before["anchor"]}
    first = [k for k in keys if k != "anchor" and sum(n in marks[k] for n in FACE) >= 2]
    then = [k for k in keys if k != "anchor" and k not in first]
    rep, kept = {}, {}

    def place(k, use):
        names = [n for n in use if n in marks[k] and n in ref]
        P = np.array([before[k][n] for n in names]); Q = np.array([ref[n] for n in names])
        w = np.array([WEIGHT[n] for n in names])
        q = fit(P, Q, w, centre) if names else np.zeros(6)
        lined = px.moved(boxpl[k], q, centre)
        g_box, g_line = grid(k, boxpl[k]), grid(k, lined)
        (d0, n0), (d1, n1) = gap(g_box, placed), gap(g_line, placed)
        keep = k in USE and bool(names) and d1 is not None and (d0 is None or d1 <= d0)
        kept[k] = keep
        pls[k] = lined if keep else boxpl[k]
        placed.append(g_line if keep else g_box)
        lined_marks = at(marks[k], lined)
        after[k] = lined_marks if keep else dict(before[k])
        rep[k] = dict(
            photo=px.PHOTOS[k]["path"], placed_by=names, kept=keep, chosen_by_the_owner=k in USE,
            move=[round(float(v), 5) for v in q],
            turn_deg=round(float(np.degrees(np.linalg.norm(q[:3]))), 1),
            turn_axis=[round(float(v), 3) for v in q[:3] / max(np.linalg.norm(q[:3]), 1e-12)],
            shift_mm=round(float(np.linalg.norm(q[3:6])) * 10, 1),
            body_gap_to_the_photos_placed_before_mm=dict(
                box_fit=None if d0 is None else round(d0 * 10, 1), box_fit_cells=n0,
                lined_up=None if d1 is None else round(d1 * 10, 1), lined_up_cells=n1),
            marks={n: dict(box_fit_cm=round(float(np.linalg.norm(before[k][n] - ref[n])), 2),
                           box_fit_deg=round(angle(before[k][n], ref[n], centre), 1),
                           lined_up_cm=round(float(np.linalg.norm(lined_marks[n] - ref[n])), 2),
                           lined_up_deg=round(angle(lined_marks[n], ref[n], centre), 1)) for n in names})
        print(f"  {k}: by {names}: turn {rep[k]['turn_deg']} deg, shift {rep[k]['shift_mm']} mm; marks " +
              ", ".join(f"{n} {v['box_fit_cm']}->{v['lined_up_cm']} cm" for n, v in rep[k]["marks"].items()) +
              f"; body gap {rep[k]['body_gap_to_the_photos_placed_before_mm']}; {'KEPT' if keep else 'not kept'}",
              flush=True)

    for k in first:                                              # 1. by his face
        place(k, FACE)
    ear_ref, ear_from = {}, {}                                   # 2. his ear bases, from the photos lined up by face
    for n in EARS:
        pts = {k: after[k][n] for k in first if kept[k] and n in after[k]}
        if pts:
            ear_ref[n] = np.median(np.array(list(pts.values())), 0)
            ear_from[n] = {k: round(float(np.linalg.norm(p - ear_ref[n])), 2) for k, p in pts.items()}
    ref.update(ear_ref)
    for k in then:
        place(k, FACE + EARS)
    # check, never fitted: his peets' marks against the front photo's (toes vs soles: not the same marks)
    A = np.array([np.median(P @ pls["anchor"]["M"].T + pls["anchor"]["shift"], 0) for P in peets["anchor"]])
    for k in keys:
        if k == "anchor" or not peets[k] or not len(A):
            continue
        dist = lambda pl: [round(float(np.linalg.norm(A - np.median(P @ pl["M"].T + pl["shift"], 0), axis=1).min()), 1)
                           for P in peets[k]]
        rep[k]["peet_marks_to_the_nearest_front_photo_peet_mark_cm"] = dict(box_fit=dist(boxpl[k]), now=dist(pls[k]))
    doc = dict(about=__doc__.split("\n\n")[0], status="first pass, not yet verified by the owner",
               applied=False,
               applied_to=[k for k in USE if kept.get(k)],
               chosen_by_the_owner="2026-12-22: \"Line those four up\" (08, 09, 03, 07); the others keep the place "
                                   "their body gives them. All lined up (2026-12-16) left 16% of his surface "
                                   "uncovered (1.75% before): 10, lined up by its face, leaves his underside (he is "
                                   "mid-roll in it), and 04, 06, 05, placed by his ear bases (08 and 09 put them "
                                   "4.8-6.3 cm apart), leave his back",
               not_applied_because="built on (2026-12-22, docs/images/overlay/lineup_builds.png), the four put parts "
                                   "of him in the wrong place: 09 (turned 47 deg, shifted 5.6 cm by marks it barely "
                                   "shows from above) leaves a long strip off his head and the front photo's eye on "
                                   "his back; 08 (turned 36 deg) one of his ears sticking straight back. Without 09, "
                                   "08's ear stays; 03 and 07 alone are clean but were only 2-3 cm off, and the seams "
                                   "came out a little looser. Cause: one rigid move per photo cannot match both his "
                                   "face and his body when he turned his head; the plan's way (docs/MORE_PHOTOS.md "
                                   "section 3) is his head first, then each ear and peet, then his body bent gently",
               settings=dict(mark_cm=MARK_CM, turn_deg=TURN_DEG, shift_cm=SHIFT_CM, head_on_cos=HEAD_ON,
                             min_cells=MIN_CELLS, inner_px=INNER_PX, ear_base_share=EAR_BASE_SHARE, weights=WEIGHT),
               front_photo_marks={n: [round(float(v), 2) for v in p] for n, p in before["anchor"].items()},
               ear_bases_from_the_photos_lined_up_by_face={n: [round(float(v), 2) for v in p] for n, p in ear_ref.items()},
               ear_bases_each_of_those_photos_cm_from_them=ear_from,
               order=dict(by_his_face=first, then_with_his_ear_bases=then), photos=rep,
               marks_room_cm={k: {n: dict(box_fit=[round(float(v), 3) for v in before[k][n]],
                                          now=[round(float(v), 3) for v in after[k][n]]) for n in before[k]}
                              for k in keys},
               lined_up_to_room_cm={n: [round(float(v), 3) for v in p] for n, p in ref.items()})
    OUT.write_text(json.dumps(doc, indent=1))
    picture(before, after, kept, centre, ref, ROOT / "docs/images/overlay/lineup.png")
    return 0


SHAPE = {"nose": "circle", "mouth": "circle", "eye_left": "square", "eye_right": "square", "ear_left": "diamond",
         "ear_right": "diamond"}


def picture(before, after, kept, centre, ref, path):
    """His marks on the model from the front, his left, the top and his right: before the line-up (left half) and
    after (right half). Each photo in its colour; black: where they are lined up to."""
    import review_sheet as rs
    D = px.cell_dirs()
    r = np.load(px.CACHE / "optimized.npz")["r"]
    hv = np.isfinite(r)
    pts = centre + r[hv][:, None] * D[hv]
    R, C = r.shape
    views = ("front", "his left", "top", "his right")
    rows = []
    for when in ("before", "after"):
        panels = []
        for view in views:
            right, up, fwd = px.view_axes(**px.VIEWS[view])
            dd = (pts - centre) @ fwd
            shade = (215 + 30 * dd / np.abs(dd).max()).clip(0, 255)
            img = Image.fromarray(px.view_render(pts, np.repeat(shade[:, None], 3, 1).astype(np.uint8),
                                                 px.VIEWS[view], centre=centre))
            d = ImageDraw.Draw(img)
            n = img.width
            items = [("ref", nm, p) for nm, p in ref.items()]
            for k, ms in (after if when == "after" else before).items():
                if k == "anchor":
                    continue
                for nm, p in ms.items():
                    items.append((k, nm, p))
            for k, nm, p in items:
                _, row, colf = px.to_cells(p[None], centre)
                i, j = int(np.clip(row[0], 0, R - 1)), int(np.clip(colf[0], 0, C - 1))
                if not np.isfinite(r[i, j]):
                    continue
                s = centre + r[i, j] * D[i, j]
                if (s - centre) @ fwd > 0.5:                         # the far side from this view
                    continue
                x, y = n / 2 + (s - centre) @ right * 24, n / 2 - (s - centre) @ up * 24
                col = (0, 0, 0) if k == "ref" else tuple(px.COLOURS[k])
                rad = 10 if k == "ref" else 7
                if SHAPE[nm] == "circle":
                    d.ellipse([x - rad, y - rad, x + rad, y + rad], outline=col, width=3, fill=None if k == "ref" else col)
                elif SHAPE[nm] == "square":
                    d.rectangle([x - rad, y - rad, x + rad, y + rad], outline=col, width=3, fill=None if k == "ref" else col)
                else:
                    d.polygon([(x, y - rad), (x + rad, y), (x, y + rad), (x - rad, y)], outline=col,
                              fill=None if k == "ref" else col)
                if k != "ref":
                    d.text((x + 9, y - 9), k + ("" if kept.get(k) else "*"), fill=col, font=rs.font(15))
            d.text((6, 4), f"{view}, {when}", fill=(0, 0, 0), font=rs.font(20))
            panels.append(img.resize((420, 420), Image.LANCZOS))
        row = Image.new("RGB", (4 * 424, 424), "white")
        for i, p in enumerate(panels):
            row.paste(p, (i * 424, 0))
        rows.append(row)
    head = 88
    out = Image.new("RGB", (4 * 424, head + 2 * 424 + 10), "white")
    dr = ImageDraw.Draw(out)
    for i, t in enumerate(("His marks on the model, each photo in its colour: circles his nose and mouth, squares his "
                           "eyes, diamonds his ear bases.",
                           "Black outlines: where they are lined up to (the front photo's nose, mouth and eyes; his "
                           "ear bases from the photos lined up by his face).",
                           "Top row: each photo fitted to his box (before). Bottom row: lined up. * not lined up: "
                           "its body disagreed (his pose).")):
        dr.text((6, 4 + 27 * i), t, fill=(0, 0, 0), font=rs.font(18))
    out.paste(rows[0], (0, head)); out.paste(rows[1], (0, head + 434))
    out.save(path)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
