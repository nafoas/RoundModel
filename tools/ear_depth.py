"""His ears' depth in the front photo, from the side photos (owner, 2026-12-23: "yes, but no changing his anchor, and
it all still needs to 1:1 agree with the anchor exactly").

Why: one front view cannot see how deep an ear goes. The front photo's measured depth for his ears runs along its own
line of sight, leaning them 63 deg (his right) and 34 deg (his left) back with frayed edges; the side photos, which see
each ear side-on, show them nearly upright (front edges: his right ear 8 deg back in 03, his left 10 deg back in 07).

Status: tried 2026-12-23, NOT applied (ear_depth.npz "applied" 0: the front photo loads exactly as approved). Alone it
made his ears worse from the sides: the ear seen from the sides had been the front photo's own streak, and stood up it
is seen edge-on, while 03's and 07's ears are not there to fill it (placed by his body they land about 2 cm too far
out and 1.3-1.6 cm too low, so the build pulls them into his head). See docs/DECISIONS.md.

What: every front-photo ear pixel keeps its place in the front picture and its colour. Only its distance from the
front camera changes: it slides along its own line of sight. So from the front camera the model is the photo, pixel
for pixel (the master check), and the front photo and its approved depth file are not changed; the new distances are
a separate file, applied when the front photo is loaded (pixel_models.load).

How, for each ear (his right from 03, his left from 07):
  - the side photo is placed by his face (tools/lineup.py: his head first), and its ear pixels seen head-on (not
    streaks) give the ear's front edge: at each height in the room (Y, 1 mm steps) how far forward the ear reaches
    (room Z), smoothed. The side photos show each ear about 2 cm deep front to back; the front photo sees its front
    face, so its pixels go to the front edge (in the middle, the side photo's ear would hide them from the front);
  - the front photo's ear base: its lowest ear rows in the picture, where the ear meets his head; the base keeps its
    own place, and the front edge is followed relative to it (he holds his ears a little differently in each photo:
    the shape is taken, not the exact place);
  - each front-photo ear pixel is moved along its line of sight to where its forward/back position matches the
    front edge at its height. The change grows from nothing at the base to all of it RAMP of the way up the ear, so
    the ear stays joined to his head with no step.
The ear across its width follows the same edge (one front view and one side view cannot measure its cup): smooth,
gentle, no added detail. Measuring only: nothing of any photo is traced or cut out to make his shape.

Usage: python tools/ear_depth.py [--apply] -> data/scene/overlay/ear_depth.npz (factor: new distance / old, 1 away
from his ears; applied: 0 or 1) and ear_depth.json (the numbers).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

OUT = ROOT / "data/scene/overlay/ear_depth.npz"
SIDES = {"ear_right": "03", "ear_left": "07"}      # the one side photo that sees each ear whole and side-on
GOOD_COS = 0.5          # a side-photo ear pixel seen head-on enough to trust its depth
BIN_CM = 0.1            # the profile in 1 mm steps of height
SMOOTH_BINS = 2.0       # ...smoothed this much (bins)
MIN_PER_BIN = 20        # a step with fewer pixels than this is filled from its neighbours
FRONT_Q = 0.9           # the ear's front edge at a height: this quantile of its points' Z (robust to stray points)
INSET_CM = 0.05         # a side photo's ear sits this far inside the front photo's ear outline (never on its edge)
BASE_ROWS = 0.15        # the ear's base: its lowest rows in the front picture, this share of its height
RAMP = 0.3              # the change grows from nothing at the base to all of it this share of the way up the ear


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def side_profile(k, side, centre, box):
    """The ear's front edge from photo k placed by his face: room heights Y (cm, 1 mm steps) and how far forward the
    ear's front edge is at each (room Z, cm: the FRONT_Q quantile of its ear points there, smoothed), and the
    numbers."""
    import pixel_models as px
    import parts
    lu = json.loads(px.LINEUP.read_text())
    m = px.load(k)
    pl = px.moved(px.fit_to_box(m, box), np.asarray(lu["photos"][k]["move"], float), centre)
    X = px.room(m, pl)
    el = parts.elements(k)
    e = [e for e in parts.ears(el, m["mask"], X, centre) if e["name"] == side][0]
    s = e["sel"] & np.isin(el, parts.EAR_ELS) & m["seen"] & (np.asarray(m["cos"]) > GOOD_COS)
    P = X[s]
    edges = np.arange(np.quantile(P[:, 1], 0.02), np.quantile(P[:, 1], 0.98) + BIN_CM, BIN_CM)
    idx = np.digitize(P[:, 1], edges) - 1
    n = len(edges) - 1
    zf, zm, deep = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n):
        v = P[idx == i, 2]
        if len(v) >= MIN_PER_BIN:
            zf[i], zm[i] = np.quantile(v, FRONT_Q), np.median(v)
            deep[i] = np.quantile(v, FRONT_Q) - np.quantile(v, 1 - FRONT_Q)
    ok = np.isfinite(zf)
    y = edges[:-1] + BIN_CM / 2
    zf = ndi.gaussian_filter1d(np.interp(y, y[ok], zf[ok]), SMOOTH_BINS, mode="nearest")
    zm = ndi.gaussian_filter1d(np.interp(y, y[ok], zm[ok]), SMOOTH_BINS, mode="nearest")
    lean = lambda z: round(float(np.degrees(np.arctan2(-(z[-1] - z[0]), y[-1] - y[0]))), 1)   # + = leaning back
    return y, zf, dict(photo=k, pixels=int(s.sum()), room_heights_cm=[round(float(y[0]), 2), round(float(y[-1]), 2)],
                       lean_deg_back=dict(front_edge=lean(zf), middle=lean(zm)),
                       front_to_back_cm=round(float(np.nanmedian(deep)), 2))


def slide(C, U, t0, miss, lo=-6.0, hi=6.0, steps=60):
    """Distance along each line of sight (C + t U) where miss(X) = 0 (bisection around the old distance t0; where
    there is no such point within [t0 + lo, t0 + hi], the old distance is kept). Returns (t, solved)."""
    def f(t):
        return miss(C + t[:, None] * U)
    a, b = t0 + lo, t0 + hi
    fa, fb = f(a), f(b)
    ok = np.sign(fa) != np.sign(fb)
    for _ in range(steps):
        mid = (a + b) / 2
        fm = f(mid)
        left = np.sign(fm) == np.sign(fa)
        a = np.where(left, mid, a); fa = np.where(left, fm, fa)
        b = np.where(left, b, mid)
    return np.where(ok, (a + b) / 2, t0), ok


def solve(C, U, t0, base, y, zf, lo=-6.0, hi=6.0, steps=60):
    """Distance along each line of sight where the point's Z matches the ear's front edge at its height, taken
    relative to the front photo's own ear base: Z = zb + zf(Y) - zf(yb), with zb the base's own Z (so the ear stays
    joined to his head as the front photo has it)."""
    yb, zb = base
    return slide(C, U, t0, lambda X: X[:, 2] - (zb + np.interp(X[:, 1], y, zf) - np.interp(yb, y, zf)), lo, hi, steps)


def front_outline_across(master, side, centre):
    """How far out to his side the front photo's ear reaches at each height (room cm), from its pixels that lower
    photos may stand behind (inside his outline, clear of the edge that carries the white background), with its
    ear depth as loaded: heights Y (1 mm steps) and X, INSET_CM in from the outermost (the 2% quantile)."""
    import pixel_models as px
    import parts
    X = px.room(master, px.anchor_placement(master))
    inside = ndi.binary_erosion(master["mask"], iterations=1) & master["seen"]
    if master.get("cover") is not None:
        inside &= master["cover"] >= 1.0
    e = [e for e in parts.ears(parts.elements("anchor"), master["mask"], X, centre) if e["name"] == side][0]
    F = X[e["sel"] & inside]
    edges = np.arange(F[:, 1].min(), F[:, 1].max() + BIN_CM, BIN_CM)
    idx = np.digitize(F[:, 1], edges) - 1
    out = -1.0 if side == "ear_right" else 1.0                  # his right is -X, his left +X
    x = np.full(len(edges) - 1, np.nan)
    for i in range(len(x)):
        v = F[idx == i, 0]
        if len(v) >= MIN_PER_BIN:
            x[i] = np.quantile(v, 0.02 if out < 0 else 0.98)
    ok = np.isfinite(x)
    y = edges[:-1] + BIN_CM / 2
    x = ndi.gaussian_filter1d(np.interp(y, y[ok], x[ok]), SMOOTH_BINS, mode="nearest") - out * INSET_CM
    return y, x


def side_ear(k, side, sel, master, centre, box, base):
    """Photo k's ear (its pixels `sel`) placed for the model (owner, 2026-12-23: "Yes, as long as it all adds up to a
    1:1 pixel adherence to the master front bnuy angle"): placed by his face (tools/lineup.py), moved front to back
    as one piece so its front edge meets the front photo's ear at its base, then each pixel slides along its own
    line of sight (it keeps its look from its own camera) to where the front photo's ear reaches out to his side at
    its height. Returns room points (H, W, 3; NaN off the ear) and a report."""
    import pixel_models as px
    lu = json.loads(px.LINEUP.read_text())
    m = px.load(k)
    pl = px.moved(px.fit_to_box(m, box), np.asarray(lu["photos"][k]["move"], float), centre)
    X = px.room(m, pl)
    C = np.asarray(pl["shift"], float)
    y, zf, rep = side_profile(k, side, centre, box)
    yb, zb = base
    dz = float(zb - np.interp(yb, y, zf))
    X = X + np.array([0.0, 0.0, dz]); C = C + np.array([0.0, 0.0, dz])   # the camera moves with it: the same look
    ya, xa = front_outline_across(master, side, centre)
    P = X[sel]
    t0 = np.linalg.norm(P - C, axis=1)
    U = (P - C) / t0[:, None]
    t, ok = slide(C, U, t0, lambda Q: Q[:, 0] - np.interp(Q[:, 1], ya, xa))
    out = np.full(X.shape, np.nan)
    out[sel] = C + t[:, None] * U
    moved = np.abs(t - t0)
    rep.update(pixels=int(sel.sum()), moved_front_to_back_cm=round(dz, 2), solved_share=round(float(ok.mean()), 3),
               slid_along_its_sight_cm=dict(median=round(float(np.median(moved)), 2),
                                            p95=round(float(np.quantile(moved, 0.95)), 2)),
               front_photo_ear_reaches_x_cm=[round(float(xa.min()), 2), round(float(xa.max()), 2)])
    return out, rep


def compute():
    import pixel_models as px
    import parts
    box = px.his_box()
    centre = np.asarray(box["centre_cm"])
    m = px.load("anchor", ear_depth=False)
    pl = px.anchor_placement(m)
    X = px.room(m, pl)
    C = np.asarray(pl["shift"], float)
    el = parts.elements("anchor")
    factor = np.ones(m["P"].shape[:2], np.float32)
    report = {}
    for e in parts.ears(el, m["mask"], X, centre):
        side = e["name"]
        y, zf, rep = side_profile(SIDES[side], side, centre, box)
        sel = e["sel"] & m["seen"]
        rows = np.nonzero(sel)[0]
        r_top, r_low = rows.min(), rows.max()
        base = sel & (np.arange(sel.shape[0])[:, None] >= r_low - BASE_ROWS * (r_low - r_top))
        yb, zb = np.median(X[base][:, 1]), np.median(X[base][:, 2])
        ys, xs = np.nonzero(sel)
        P = X[ys, xs]
        t0 = np.linalg.norm(P - C, axis=1)
        U = (P - C) / t0[:, None]
        t1, ok = solve(C, U, t0, (yb, zb), y, zf)
        up = (r_low - ys) / max(r_low - r_top, 1)                # 0 at the base row, 1 at the top of the ear
        w = smoothstep(up / RAMP)
        t = (1 - w) * t0 + w * t1
        factor[ys, xs] = (t / t0).astype(np.float32)
        moved = np.abs(t - t0)
        rep.update(front_pixels=int(sel.sum()), solved_share=round(float(ok.mean()), 3),
                   base_room_cm=[round(float(yb), 2), round(float(zb), 2)],
                   moved_along_sight_cm=dict(median=round(float(np.median(moved)), 2),
                                             p95=round(float(np.quantile(moved, 0.95)), 2),
                                             max=round(float(moved.max()), 2)))
        report[side] = rep
        print(f"  {side}: {rep}", flush=True)
    return factor, report


def main(argv=()) -> int:
    factor, report = compute()
    applied = "--apply" in argv
    np.savez_compressed(OUT, factor=factor, applied=np.int8(applied))
    doc = dict(about=__doc__.split("\n\n")[0], applied=applied,
               status="first pass, not yet verified by the owner", sides=SIDES,
               settings=dict(good_cos=GOOD_COS, front_q=FRONT_Q, bin_cm=BIN_CM, smooth_bins=SMOOTH_BINS, base_rows=BASE_ROWS, ramp=RAMP),
               ears=report)
    OUT.with_suffix(".json").write_text(json.dumps(doc, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
