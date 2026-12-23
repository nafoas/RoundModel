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
    front edge at its height, starting from the base's own Z, so the ear stays joined to his head (no ramp: a ramp
    kept the base's old fanned-out depth). This flat sheet, following the front edge back to his rounded ear tip
    (it leans back about 35 and 26 degrees over the ear's own height), is the flat plate seen from the top. So
    (SHELL_FRONT) the front photo's ear goes onto the front half of a curved shell instead, growing in from
    CURVE_FROM to CURVE_FULL of its height (where it meets his head, the curve carved his head), 03's and 07's ears
    left flat out at its outer edge (SHELL_SIDE, putting them on the shell too, tore his ears seen from the sides: off).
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
RAMP = 0.0              # no ramp (owner 2026-12-23, tidy): a ramp from the base kept the base's old fanned-out depth,
                        # flat plates from the top; the whole ear follows the front edge (from its base Z, so joined)
TOP_Q = 0.99            # an ear's top: this quantile of its heights
SHELL_FRONT = True      # the front photo's ear on the front half of a curved shell (see shell), owner 2026-12-23
                        # ("Would this change the anchor bnuy? If no, then go ahead"): trial, NOT applied
CURVE_FROM = 0.35       # the front ear's curve grows in from this share of its height (none below: where his ear
CURVE_FULL = 0.75       # meets his head, curving it carved his head, holes) to all of it at this share (owner
                        # 2026-12-23: "a synthesis that gives the benefits of both")
SHELL_SIDE = False      # 03's and 07's ears on the same shell: tried 2026-12-23, made his ears worse from the sides
                        # (torn into pieces, the pink inside showing from behind); off
FIT_ROUNDS = 4          # rounds to settle the side ear's lowering against the front ear's top


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def side_profile(k, side, centre, box, lower=0.0, back=False):
    """The ear's front edge from photo k placed by his face (and lowered `lower` cm as one piece): room heights Y
    (cm, 1 mm steps) and how far forward the ear's front edge is at each (room Z, cm: the FRONT_Q quantile of its ear
    points there, smoothed), and the numbers (with the ear's top: TOP_Q of its heights). With back=True also its back
    edge (the 1 - FRONT_Q quantile): y, zf, zk, report."""
    import pixel_models as px
    import parts
    lu = json.loads(px.LINEUP.read_text())
    m = px.load(k)
    pl = px.moved(px.fit_to_box(m, box), np.asarray(lu["photos"][k]["move"], float), centre)
    X = px.room(m, pl) - np.array([0.0, lower, 0.0])
    el = parts.elements(k)
    e = [e for e in parts.ears(el, m["mask"], X, centre) if e["name"] == side][0]
    s = e["sel"] & np.isin(el, parts.EAR_ELS) & m["seen"] & (np.asarray(m["cos"]) > GOOD_COS)
    P = X[s]
    edges = np.arange(np.quantile(P[:, 1], 0.02), np.quantile(P[:, 1], 0.98) + BIN_CM, BIN_CM)
    idx = np.digitize(P[:, 1], edges) - 1
    n = len(edges) - 1
    zf, zm, zk, deep = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n):
        v = P[idx == i, 2]
        if len(v) >= MIN_PER_BIN:
            zf[i], zm[i], zk[i] = np.quantile(v, FRONT_Q), np.median(v), np.quantile(v, 1 - FRONT_Q)
            deep[i] = zf[i] - zk[i]
    ok = np.isfinite(zf)
    y = edges[:-1] + BIN_CM / 2
    zf = ndi.gaussian_filter1d(np.interp(y, y[ok], zf[ok]), SMOOTH_BINS, mode="nearest")
    zm = ndi.gaussian_filter1d(np.interp(y, y[ok], zm[ok]), SMOOTH_BINS, mode="nearest")
    zk = ndi.gaussian_filter1d(np.interp(y, y[ok], zk[ok]), SMOOTH_BINS, mode="nearest")
    lean = lambda z: round(float(np.degrees(np.arctan2(-(z[-1] - z[0]), y[-1] - y[0]))), 1)   # + = leaning back
    rep = dict(photo=k, pixels=int(s.sum()), room_heights_cm=[round(float(y[0]), 2), round(float(y[-1]), 2)],
               top_cm=float(np.quantile(P[:, 1], TOP_Q)), lowered_cm=round(float(lower), 3),
               lean_deg_back=dict(front_edge=lean(zf), middle=lean(zm)),
               front_to_back_cm=round(float(np.nanmedian(deep)), 2))
    return (y, zf, zk, rep) if back else (y, zf, rep)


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


def front_across(F, side):
    """How far across the front photo's ear reaches at each height, from its room points F: heights Y (1 mm steps),
    its outer edge (the 2% quantile out to his side, INSET_CM in) and its inner edge (the 2% quantile toward his
    middle), smoothed."""
    edges = np.arange(F[:, 1].min(), F[:, 1].max() + BIN_CM, BIN_CM)
    idx = np.digitize(F[:, 1], edges) - 1
    out = -1.0 if side == "ear_right" else 1.0                  # his right is -X, his left +X
    xo, xi = np.full(len(edges) - 1, np.nan), np.full(len(edges) - 1, np.nan)
    for i in range(len(xo)):
        v = F[idx == i, 0]
        if len(v) >= MIN_PER_BIN:
            xo[i], xi[i] = np.quantile(v, 0.02 if out < 0 else 0.98), np.quantile(v, 0.98 if out < 0 else 0.02)
    ok = np.isfinite(xo)
    y = edges[:-1] + BIN_CM / 2
    sm = lambda a: ndi.gaussian_filter1d(np.interp(y, y[ok], a[ok]), SMOOTH_BINS, mode="nearest")
    return y, sm(xo) - out * INSET_CM, sm(xi)


def shell(side, y, zf, zk, ya, xo, xi, dz, grow=None):
    """His ear as one curved shell, open to his side (03 and 07 see the pink inside from the side; the front photo
    sees the white outside): at each height a half ellipse from the front rim (outer edge, front edge) round the
    inner edge (half way back) to the back rim (outer edge, back edge). Its width across from the front photo, its
    depth front to back from the side photo (moved dz). With grow (a weight per height, 0 to 1) the front half is
    that much curved: 0 is the flat sheet at the front edge, 1 the whole curve. Returns (z_of(Y, X) for the front
    half, x_of(Y, Z))."""
    def at(Y):
        f, k = np.interp(Y, y, zf) + dz, np.interp(Y, y, zk) + dz
        o, i = np.interp(Y, ya, xo), np.interp(Y, ya, xi)
        return (f + k) / 2, np.maximum((f - k) / 2, 1e-3), o, i
    def z_of(Y, X):
        zm, b, o, i = at(Y)
        u = np.clip((X - o) / np.where(np.abs(i - o) < 1e-3, 1e-3, i - o), 0.0, 1.0)
        g = 1.0 if grow is None else grow(Y)
        return zm + b - g * b * (1.0 - np.sqrt(1.0 - u * u))          # zm + b is the front edge
    def x_of(Y, Z):
        zm, b, o, i = at(Y)
        w = np.clip((Z - zm) / b, -1.0, 1.0)
        return o + (i - o) * np.sqrt(1.0 - w * w)
    return z_of, x_of


def front_inside(master):
    """The front photo's pixels that lower photos may stand behind: inside his outline, clear of the edge that
    carries the white background, seen, fully covered."""
    inside = ndi.binary_erosion(master["mask"], iterations=1) & master["seen"]
    if master.get("cover") is not None:
        inside &= master["cover"] >= 1.0
    return inside


def front_outline_across(master, side, centre):
    """The front photo's ear across at each height (room cm), from its pixels that lower photos may stand behind,
    with its ear depth as loaded: (Y, outer edge X, inner edge X); see front_across."""
    import pixel_models as px
    import parts
    X = px.room(master, px.anchor_placement(master))
    e = [e for e in parts.ears(parts.elements("anchor"), master["mask"], X, centre) if e["name"] == side][0]
    return front_across(X[e["sel"] & front_inside(master)], side)


def side_ear(k, side, sel, master, centre, box, base, lower=0.0):
    """Photo k's ear (its pixels `sel`) placed for the model (owner, 2026-12-23: "Yes, as long as it all adds up to a
    1:1 pixel adherence to the master front bnuy angle"): placed by his face (tools/lineup.py), moved front to back
    as one piece so its front edge meets the front photo's ear at its base (and lowered `lower` cm, so it is no
    taller than the front photo's ear, which decides his outline; see compute), then each pixel slides along its own
    line of sight (it keeps its look from its own camera) to where the front photo's ear reaches out to his side at
    its height (with SHELL_SIDE, onto the ear's shell instead; off). Returns room points (H, W, 3; NaN off the ear) and a
    report."""
    import pixel_models as px
    lu = json.loads(px.LINEUP.read_text())
    m = px.load(k)
    pl = px.moved(px.fit_to_box(m, box), np.asarray(lu["photos"][k]["move"], float), centre)
    down = np.array([0.0, lower, 0.0])
    X = px.room(m, pl) - down
    C = np.asarray(pl["shift"], float) - down                     # the camera moves with it: the same look
    y, zf, zk, rep = side_profile(k, side, centre, box, lower, back=True)
    yb, zb = base
    dz = float(zb - np.interp(yb, y, zf))
    X = X + np.array([0.0, 0.0, dz]); C = C + np.array([0.0, 0.0, dz])   # the camera moves with it: the same look
    ya, xo, xi = front_outline_across(master, side, centre)
    if SHELL_SIDE:
        _, x_of = shell(side, y, zf, zk, ya, xo, xi, dz)         # its profile moved with it
    else:
        x_of = lambda Y, Z: np.interp(Y, ya, xo)                 # out to where the front photo's ear reaches
    P = X[sel]
    t0 = np.linalg.norm(P - C, axis=1)
    U = (P - C) / t0[:, None]
    t, ok = slide(C, U, t0, lambda Q: Q[:, 0] - x_of(Q[:, 1], Q[:, 2]))
    out = np.full(X.shape, np.nan)
    out[sel] = C + t[:, None] * U
    moved = np.abs(t - t0)
    rep.update(pixels=int(sel.sum()), moved_front_to_back_cm=round(dz, 2), solved_share=round(float(ok.mean()), 3),
               slid_along_its_sight_cm=dict(median=round(float(np.median(moved)), 2),
                                            p95=round(float(np.quantile(moved, 0.95)), 2)),
               front_photo_ear_reaches_x_cm=[round(float(xo.min()), 2), round(float(xo.max()), 2)])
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
        sel = e["sel"] & m["seen"]
        rows = np.nonzero(sel)[0]
        r_top, r_low = rows.min(), rows.max()
        base = sel & (np.arange(sel.shape[0])[:, None] >= r_low - BASE_ROWS * (r_low - r_top))
        yb, zb = np.median(X[base][:, 1]), np.median(X[base][:, 2])
        ys, xs = np.nonzero(sel)
        P = X[ys, xs]
        t0 = np.linalg.norm(P - C, axis=1)
        U = (P - C) / t0[:, None]
        up = (r_low - ys) / max(r_low - r_top, 1)                # 0 at the base row, 1 at the top of the ear
        w = smoothstep(up / RAMP) if RAMP > 0 else np.ones(len(ys))
        inside = front_inside(m)[ys, xs]
        t = t0.copy()
        # The side photo's ear may stand taller than the front photo's (he holds his ears differently); the front
        # photo decides his outline, so a taller side ear is lowered as one piece (its shape kept) until its top
        # meets the front photo's ear top. The front ear's top moves a little with its depth: settled in turn.
        lower = 0.0
        for _ in range(FIT_ROUNDS):
            y, zf, zk, rep = side_profile(SIDES[side], side, centre, box, lower, back=True)
            dz = float(zb - np.interp(yb, y, zf))
            ya, xo, xi = front_across((C + t[:, None] * U)[inside], side)     # across, at its depth so far
            if SHELL_FRONT:
                y_lo, y_hi = np.quantile((C + t[:, None] * U)[:, 1], [0.02, 0.98])
                grow = lambda Y: smoothstep(((Y - y_lo) / (y_hi - y_lo) - CURVE_FROM) / (CURVE_FULL - CURVE_FROM))
                z_of, _ = shell(side, y, zf, zk, ya, xo, xi, dz, grow)
                t1, ok = slide(C, U, t0, lambda Q: Q[:, 2] - z_of(Q[:, 1], Q[:, 0]))
            else:
                t1, ok = solve(C, U, t0, (yb, zb), y, zf)
            t = (1 - w) * t0 + w * t1
            front_top = float(np.quantile((C + t[:, None] * U)[:, 1], TOP_Q))
            lower = max(0.0, lower + rep["top_cm"] - front_top)
        Pn = C + t[:, None] * U
        lo_, hi_ = np.quantile(Pn[:, 1], [0.02, 0.98])
        zlo, zhi = np.interp([lo_, hi_], y, zf)
        b_base = float(np.interp(yb, y, (zf - zk) / 2))
        rep.update(front_photo_ear_top_cm=round(front_top, 2), top_cm=round(rep["top_cm"], 2),
                   front_edge_lean_over_its_ear_deg=round(float(np.degrees(np.arctan2(zlo - zhi, hi_ - lo_))), 1),
                   shell_half_depth_at_base_cm=round(b_base, 2),
                   across_cm=dict(outer=[round(float(xo.min()), 2), round(float(xo.max()), 2)],
                                  inner=[round(float(xi.min()), 2), round(float(xi.max()), 2)]))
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
               settings=dict(good_cos=GOOD_COS, front_q=FRONT_Q, bin_cm=BIN_CM, smooth_bins=SMOOTH_BINS, base_rows=BASE_ROWS, ramp=RAMP,
                             top_q=TOP_Q),
               ears=report)
    OUT.with_suffix(".json").write_text(json.dumps(doc, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
