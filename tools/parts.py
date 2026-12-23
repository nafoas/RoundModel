"""His rigid parts first, then his body (docs/MORE_PHOTOS.md section 3, "rigid parts first"; owner, 2026-12-22:
"Build the plan's way").

Found 2026-12-22 (lesson 67): lining a photo up by his face moves the whole photo as one stiff piece. Where he
turned his head, or where a part of the photo was measured at the wrong depth, that puts other parts of him in the
wrong place: 08's ears stuck straight back (their measured depth leans back toward the couch behind them; the
photo shows them upright), and 09's rump sat 1.5 cm or more outside where the other photos put him.

The plan, step by step, for a photo lined up by his face (tools/lineup.py: step 1, its camera from his face):
  2. each ear on its own (this file): turned about its own base so it points the way he holds it in the front
     photo (the home pose is the front photo's pose: MORE_PHOTOS section 2). Its base stays where his head puts it;
     the turn grows from nothing at the base to all of it RAMP of the way up the ear, so the ear stays joined to his
     head. His ears' own shape is kept: a turn, nothing stretched.
     His peets are NOT placed on their own yet: the only marks on them in these photos are the small dark marks
     "probably his hocks", which land 2-6 cm from the front photo's; too unsure to place a peet by (when unsure,
     leave it). They go with his body.
  3. his body last (seam_optimizer.bend_body): the gentlest bend that makes the photo agree with the photos placed
     before it, where both see him head-on.

An ear is the ear elements of the photo's own element map (light.py: the ears' fur, inside and marks), measured
earlier; its base the fifth of its pixels nearest his centre, its tip the fifth farthest (as tools/lineup.py).
Measuring and placing only: nothing of any photo is traced or cut out to make his shape.

Found 2026-12-23, before turning anything: the front photo cannot say how far back he leans his ears. Its depth
along its own line of sight decides the lean, and there it puts them 63 deg (his right) and 34 deg (his left) back;
the side photos, which see the lean directly, show them nearly upright (03: his right ear 3 deg forward; 07: his
left 8 deg back). Turning every photo's ears to the front photo's lean would tip the good side views' ears back.
So the turns are MEASURED ONLY and not applied: how he holds his ears is the owner's call (owner-guided).

Usage: python tools/parts.py -> data/scene/overlay/parts.json (each lined-up photo's ears: base, how far it would
       turn). Not read by anything yet.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light  # noqa: E402

OUT = ROOT / "data/scene/overlay/parts.json"
EAR_ELS = (light.EAR_INSIDE, light.EAR_FUR, light.EAR_MARK)
BASE_SHARE = 0.2      # an ear's base: the fifth of its pixels nearest his centre (as tools/lineup.py)
TIP_SHARE = 0.2       # its tip: the fifth farthest
RAMP = 0.3            # the turn grows from nothing at the base to all of it this share of the ear's length up
GROW_PX = 4           # the ear's rim (its outermost pixels, partly background in the element map) goes with it
CLOSE_PX = 5          # an ear's pieces joined across small gaps (its marks, its inside)
MIN_EAR_PX = 300      # a smaller piece is not an ear


def elements(k):
    return np.load(ROOT / ".cache" / ("l0_anchor_elements.npz" if k == "anchor" else f"l0_elements_{k}.npz"))["el"]


def ears(el, mask, X, centre):
    """The photo's ears: up to two, each dict(name: his side, sel: its pixels, base, tip: room cm). His side by the
    room x of its base against his centre (+X is his left)."""
    ok = mask & np.isfinite(X).all(-1)
    s = ok & np.isin(el, EAR_ELS)
    lab, n = ndi.label(ndi.binary_closing(s, iterations=CLOSE_PX) & mask)
    if not n:
        return []
    sizes = ndi.sum(s, lab, range(1, n + 1))
    out = []
    for j in np.argsort(-sizes)[:2]:
        if sizes[j] < MIN_EAR_PX:
            continue
        sel = ndi.binary_dilation(lab == j + 1, iterations=GROW_PX) & ok
        P = X[sel & s]
        d = np.linalg.norm(P - centre, axis=1)
        base = P[d <= np.quantile(d, BASE_SHARE)].mean(0)
        tip = P[d >= np.quantile(d, 1 - TIP_SHARE)].mean(0)
        name = "ear_left" if base[0] > centre[0] else "ear_right"
        if any(e["name"] == name for e in out):                  # two pieces on one side: the larger is the ear
            continue
        out.append(dict(name=name, sel=sel, base=base, tip=tip))
    return out


def turn_between(a, b):
    """The smallest turn (rotation vector) that takes direction a to direction b."""
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    ax = np.cross(a, b)
    s, c = np.linalg.norm(ax), float(np.clip(a @ b, -1, 1))
    if s < 1e-12:
        return np.zeros(3)
    return ax / s * np.arctan2(s, c)


def ear_bend(X, sel, base, tip, rotvec):
    """How far each pixel of an ear moves (room cm, (N, 3) for X[sel]) when the ear is turned by `rotvec` about its
    base: nothing at the base, all of the turn from RAMP of its length up; below its base (his head) nothing."""
    from scipy.spatial.transform import Rotation
    R = Rotation.from_rotvec(rotvec).as_matrix()
    axis = tip - base
    L = np.linalg.norm(axis)
    P = X[sel]
    s = ((P - base) @ axis) / (L * L)                             # 0 at the base, 1 at the tip
    w = np.clip(s / RAMP, 0.0, 1.0)
    w = w * w * (3 - 2 * w)                                      # smooth: no crease where the turn starts
    return w[:, None] * ((P - base) @ R.T + base - P)


def home_ears(centre):
    """The front photo's ears in the room (its approved placement): the home pose."""
    import pixel_models as px
    m = px.load("anchor")
    X = px.room(m, px.anchor_placement(m))
    return {e["name"]: e for e in ears(elements("anchor"), m["mask"], X, centre)}


def bend(k, m, X, centre, plan):
    """The ears' bend for photo k placed at X (room cm): (H, W, 3) cm, zero away from its ears. `plan`: this photo's
    entry in parts.json (each ear's base, tip and turn), recomputed here only to find the same pixels again."""
    out = np.zeros(X.shape)
    for e in ears(elements(k), m["mask"], X, centre):
        p = plan.get(e["name"])
        if p is None:
            continue
        out[e["sel"]] = ear_bend(X, e["sel"], e["base"], e["tip"], np.asarray(p["turn"], float))
    return out


def main(argv=()) -> int:
    import pixel_models as px
    lu = json.loads(px.LINEUP.read_text())
    box = px.his_box()
    centre = np.asarray(box["centre_cm"])
    home = home_ears(centre)
    doc = dict(about=__doc__.split("\n\n")[0], status="measured only, NOT applied: the front photo's ear lean is uncertain (owner to decide)",
               settings=dict(base_share=BASE_SHARE, tip_share=TIP_SHARE, ramp=RAMP, grow_px=GROW_PX),
               home_ears={n: dict(base=[round(float(v), 3) for v in e["base"]], tip=[round(float(v), 3) for v in e["tip"]],
                                  length_cm=round(float(np.linalg.norm(e["tip"] - e["base"])), 2))
                          for n, e in home.items()},
               photos={})
    for k in lu.get("applied_to", []):
        if not lu["photos"].get(k, {}).get("kept"):
            continue
        m = px.load(k)
        pl = px.moved(px.fit_to_box(m, box), np.asarray(lu["photos"][k]["move"], float), centre)
        X = px.room(m, pl)
        rep = {}
        for e in ears(elements(k), m["mask"], X, centre):
            h = home.get(e["name"])
            if h is None:
                continue
            q = turn_between(e["tip"] - e["base"], h["tip"] - h["base"])
            d = ear_bend(X, e["sel"], e["base"], e["tip"], q)
            rep[e["name"]] = dict(base=[round(float(v), 3) for v in e["base"]],
                                  tip=[round(float(v), 3) for v in e["tip"]],
                                  turn=[round(float(v), 5) for v in q],
                                  turned_deg=round(float(np.degrees(np.linalg.norm(q))), 1),
                                  length_cm=round(float(np.linalg.norm(e["tip"] - e["base"])), 2),
                                  base_from_home_base_cm=round(float(np.linalg.norm(e["base"] - h["base"])), 2),
                                  pixels=int(e["sel"].sum()),
                                  moved_cm=dict(median=round(float(np.median(np.linalg.norm(d, axis=1))), 2),
                                                max=round(float(np.linalg.norm(d, axis=1).max()), 2)))
            print(f"  {k} {e['name']}: {rep[e['name']]}", flush=True)
        doc["photos"][k] = rep
    OUT.write_text(json.dumps(doc, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
