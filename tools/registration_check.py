"""Do the photos line up on the model? (2026-12-15, found while sharing his colour between photos.)

Every photo is placed in his room (pixel_models.place: fit to his box at its labelled angle corrected by its
marks, tools/lineup.py; then stage_a's moves), and everything that compares
photos spot by spot (the build, most_direct_light.py, recolour.py all) goes by where that placement puts each pixel,
as a direction from his centre on the build's grid. This checks that placement with marks every photo shows plainly:
his nose and his eyes (the element maps, light.NOSE, EYE, EYE_AND_RING). Each photo's mark should land where the
front photo's does (the front photo is the master: it is exact from its own camera). He moves his head between
photos, so a few degrees apart is him; tens of degrees is the placement. Measuring only: nothing is moved here.

Usage: python tools/registration_check.py [--picture: redraw only] -> data/scene/registration_check.json,
       docs/images/light/registration_check.png (where each photo's nose and eyes land on the model)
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

MARKS = {"nose": (light.NOSE,), "eye": (light.EYE, light.EYE_AND_RING)}
MIN_PX = 50


def landmarks(k):
    """Each plain mark of one photo: its kind and the median room point of its pixels (largest two per kind)."""
    S = F.surface(k)
    m = S["m"]
    el = np.load(px.CACHE / ("l0_anchor_elements.npz" if k == "anchor" else f"l0_elements_{k}.npz"))["el"]
    ok = m["mask"] & np.isfinite(S["X"]).all(-1)
    out = []
    for kind, els in MARKS.items():
        s = ok & np.isin(el, els)
        lab, n = ndi.label(ndi.binary_closing(s, iterations=3))
        if not n:
            continue
        sizes = ndi.sum(s, lab, range(1, n + 1))
        for j in np.argsort(-sizes)[: 1 if kind == "nose" else 2]:
            if sizes[j] >= MIN_PX:
                out.append((kind, np.median(S["X"][(lab == j + 1) & s], 0), int(sizes[j])))
    return out


def angle(a, b, centre):
    u, v = a - centre, b - centre
    return float(np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))))


def main(argv=()) -> int:
    centre = np.asarray(px.his_box()["centre_cm"])
    if "--picture" in argv:                                           # redraw from the numbers already measured
        doc = json.loads((ROOT / "data/scene/registration_check.json").read_text())
        marks = {"anchor": [(r["mark"], np.asarray(r["room_cm"]), 0) for r in doc["front_photo_marks"]]}
        for k, rows in doc["photos"].items():
            marks[k] = [(r["mark"].split(" ")[0], np.asarray(r["room_cm"]), r["pixels"]) for r in rows]
        picture(marks, centre, ROOT / "docs/images/light/registration_check.png")
        return 0
    marks = {k: landmarks(k) for k in px.PHOTOS}
    ref = marks["anchor"]
    side = lambda p: "his left" if p[0] > centre[0] else "his right"
    rep = {}
    for k, ms in marks.items():
        if k == "anchor":
            continue
        rows = []
        for kind, p, n in ms:
            same = [q for kk, q, _ in ref if kk == kind and (kind == "nose" or side(q) == side(p))]
            if not same:
                continue
            q = min(same, key=lambda q: angle(p, q, centre))
            rows.append(dict(mark=kind if kind == "nose" else f"eye ({side(p)})", pixels=n,
                             degrees_from_the_front_photos=round(angle(p, q, centre), 1),
                             cm_from_the_front_photos=round(float(np.linalg.norm(p - q)), 1),
                             room_cm=[round(float(v), 1) for v in p]))
        rep[k] = rows
    doc = dict(about=__doc__.split("\n\n")[0], status="measured 2026-12-15; nothing moved",
               photos_used={k: px.PHOTOS[k]["path"] for k in px.PHOTOS},
               front_photo_marks=[dict(mark=kind, room_cm=[round(float(v), 1) for v in p]) for kind, p, _ in ref],
               photos=rep)
    (ROOT / "data/scene/registration_check.json").write_text(json.dumps(doc, indent=1))
    picture(marks, centre, ROOT / "docs/images/light/registration_check.png")
    for k, rows in rep.items():
        print(k, "; ".join(f"{r['mark']} {r['degrees_from_the_front_photos']:.0f} deg, "
                           f"{r['cm_from_the_front_photos']:.1f} cm" for r in rows))
    return 0


def picture(marks, centre, path):
    """The model from the front and from his left, light grey; each photo's nose (circle) and eyes (square) where its
    placement puts them on the model, in its colour; the front photo's in black."""
    import review_sheet as rs
    D = px.cell_dirs()
    r = np.load(px.CACHE / "optimized.npz")["r"]
    hv = np.isfinite(r)
    pts = centre + r[hv][:, None] * D[hv]
    R, C = r.shape
    panels = []
    for view in ("front", "his left", "top", "underneath"):
        right, up, fwd = px.view_axes(**px.VIEWS[view])
        shade = (215 + 30 * ((pts - centre) @ fwd) / np.abs((pts - centre) @ fwd).max()).clip(0, 255)
        img = Image.fromarray(px.view_render(pts, np.repeat(shade[:, None], 3, 1).astype(np.uint8),
                                             px.VIEWS[view], centre=centre))
        d = ImageDraw.Draw(img)
        n = img.width
        for k, ms in marks.items():
            col = (0, 0, 0) if k == "anchor" else tuple(px.COLOURS[k])
            for kind, p, _ in ms:
                _, row, colf = px.to_cells(p[None], centre)
                i, j = int(np.clip(row[0], 0, R - 1)), int(np.clip(colf[0], 0, C - 1))
                if not np.isfinite(r[i, j]):
                    continue
                s = centre + r[i, j] * D[i, j]                          # on the model, along the mark's direction
                if (s - centre) @ fwd > 0.5:                             # on the far side from this view (the
                    continue                                             # view looks along fwd: far is +fwd)
                x = n / 2 + (s - centre) @ right * 24
                y = n / 2 - (s - centre) @ up * 24
                rad = 9 if k == "anchor" else 7
                box = [x - rad, y - rad, x + rad, y + rad]
                (d.ellipse if kind == "nose" else d.rectangle)(box, outline=col, width=3,
                                                               fill=None if k == "anchor" else col)
                d.text((x + 9, y - 9), "front" if k == "anchor" else k, fill=col, font=rs.font(15))
        d.text((6, 4), view, fill=(0, 0, 0), font=rs.font(18))
        panels.append(img.resize((416, 416), Image.LANCZOS))
    head = 40
    out = Image.new("RGB", (4 * 420, 416 + head), "white")
    ImageDraw.Draw(out).text((6, 8), "where each photo's placement puts his nose (circle) and eyes (square) on the "
                             "model; black: the front photo's", fill=(0, 0, 0), font=rs.font(18))
    for i, p in enumerate(panels):
        out.paste(p, (i * 420, head))
    out.save(path)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
