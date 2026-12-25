"""Step 0b part 5: the loose pieces of his model, classified (owner, 2026-12-24: "weird dots of random photos that
aren't connected, or other floating bits ... either removed entirely, or connected via hole filling").

Every separate piece of each photo's part, besides its main piece: the photo's own cells, neighbours joined only where
their surfaces step 3 mm or less (STEP_CM, as counted when the step was planned). Each one listed with its size, its
place and what touches it, and classified by criteria fixed before looking:
  F   the front photo's own pieces: never changed (the front photo stays 1:1);
  K   in his ears or photo 10's peets, or within NEAR_KEEP_CELLS of them (Sensitive Bnuy Areas): kept, each listed;
  A1  a speck of one photo inside another photo's part, where that photo has a surface at its cells: handed to it;
  A2  floating: at FLOAT_SHARE or more of its border nothing touches it, or what touches it is more than 3 mm away:
      removed entirely (left empty for the hole filling, steps 3 and 5);
  B   it meets the surface around it (3 mm or less) on at least MEET_SHARE of its border, but a hole or another part
      splits it from its photo's main piece: kept, and fixed in the blends (step 4) and the hole filling.
Only A1 and A2 change his model, and only when the build is given the list (`removed` cells are kept empty by
seam_optimizer.owners_of, like the ears' empty cells; A1 cells are handed to the photo around them). The list carries
the fingerprint of the build it was measured on; the build ignores it if his model was built from other photos since.

Usage: python tools/loose_pieces.py [--apply] -> data/scene/overlay/loose_pieces.json (every piece, its class and
reason) and .cache/loose_pieces.npz (the cells; applied 0 or 1).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

STEP_CM = 0.3           # neighbouring cells of one photo belong to one piece if their surfaces step this much or less
NEAR_KEEP_CELLS = 8     # within this many cells of his ears or photo 10's peets: K
FLOAT_SHARE = 0.6       # A2: at least this share of its border touches nothing, or a surface more than STEP_CM away
MEET_SHARE = 0.4        # A1/B: at least this share of its border meets the surface around it
HAND_SHARE = 0.6        # A1: at least this share of what touches it is one other photo ...
HAND_HAVE = 0.9         # ... which has a surface at this share of its cells or more
OUT_JSON = ROOT / "data/scene/overlay/loose_pieces.json"


def _components(own, r, k):
    R, C = own.shape
    m = own == k
    idx = -np.ones((R, C), np.int64)
    idx[m] = np.arange(m.sum())
    rows, cols = [], []
    for dy, dx in ((0, 1), (1, -1), (1, 0), (1, 1)):          # 8-neighbours, wrapping round his middle
        a = idx[:R - dy, :]
        b = np.roll(idx, -dx, 1)[dy:, :]
        ra, rb = r[:R - dy, :], np.roll(r, -dx, 1)[dy:, :]
        ok = (a >= 0) & (b >= 0) & (np.abs(ra - rb) <= STEP_CM)
        rows.append(a[ok]); cols.append(b[ok])
    n = int(m.sum())
    A = coo_matrix((np.ones(sum(len(x) for x in rows)), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
    nc, labs = connected_components(A, directed=False)
    out = -np.ones((R, C), np.int64)
    out[m] = labs
    return out, nc


def classify(z, placed, keepc, keys):
    """Every loose piece of his model `z` (own, r): its class and reason. Returns (pieces, class map, handed-to map)."""
    import pixel_models as px
    import who_makes_what as wmw
    own, r = z["own"], z["r"].astype(float)
    R, C = own.shape
    pad = NEAR_KEEP_CELLS + 4
    d_keep = ndi.distance_transform_edt(~np.concatenate([keepc[:, -pad:], keepc, keepc[:, :pad]], 1))[:, pad:-pad]
    area = wmw.cell_area(r) * 100.0                                # mm2
    D = px.cell_dirs()
    code = {"F": 1, "K": 2, "A1": 3, "A2": 4, "B": 5}
    cls_map = np.zeros((R, C), np.int8)
    hand_to = -np.ones((R, C), np.int8)
    pieces = []
    for k in range(len(keys)):
        if not (own == k).any():
            continue
        lab, nc = _components(own, r, k)
        a_piece = np.bincount(lab[lab >= 0], weights=np.nan_to_num(area[lab >= 0]), minlength=nc)
        main = int(np.argmax(a_piece))
        objs = ndi.find_objects(lab + 1)
        for j in range(nc):
            if j == main:
                continue
            m = lab == j
            rr, cc = np.nonzero(m)
            mm = np.concatenate([m[:, -1:], m, m[:, :1]], 1)
            ring = (ndi.binary_dilation(mm, np.ones((3, 3), bool)) & ~mm)[:, 1:-1]
            _, (iy, ix) = ndi.distance_transform_edt(~mm, return_indices=True)
            iy = iy[:, 1:-1][ring]; ix = (ix[:, 1:-1][ring] - 1) % C
            ring_r, ring_own = r[ring], own[ring]
            step = np.abs(ring_r - r[iy, ix])
            nothing = (ring_own < 0) | ~np.isfinite(ring_r)
            meets = ~nothing & (step <= STEP_CM)
            far = ~nothing & (step > STEP_CM)
            same = ring_own == k
            others = ring_own[~nothing & ~same]
            around = int(np.bincount(others).argmax()) if len(others) else -1
            around_has = bool(around >= 0 and np.isfinite(placed[f"r_{keys[around]}"][rr, cc]).mean() >= HAND_HAVE)
            f_meet = float(meets.mean()) if len(meets) else 0.0
            f_float = float((nothing | far).mean()) if len(meets) else 1.0
            near_keep = bool(d_keep[rr, cc].min() <= NEAR_KEEP_CELLS)
            if k == 0:
                c, why = "F", "the front photo's own pixels: never changed"
            elif near_keep:
                c, why = "K", "in or beside his ears or photo 10's peets (Sensitive Bnuy Area): kept as it is"
            elif around_has and f_meet >= MEET_SHARE and len(others) and (others == around).mean() >= HAND_SHARE:
                c, why = "A1", f"a speck inside {keys[around]}'s part, which has a surface there: handed to {keys[around]}"
            elif f_float >= FLOAT_SHARE:
                c, why = "A2", (f"floating: {round(100 * float(nothing.mean()))}% of its border touches nothing, "
                                f"{round(100 * float(far.mean()))}% a surface more than 3 mm away: removed")
            else:
                c, why = "B", (f"meets the surface around it on {round(100 * f_meet)}% of its border: kept, for the blends "
                               "and the hole filling")
            cls_map[m] = code[c]
            if c == "A1":
                hand_to[m] = around
            d = D[rr, cc].mean(0); d /= np.linalg.norm(d)
            pieces.append(dict(photo=keys[k], cls=c, why=why, cells=int(m.sum()), mm2=round(float(np.nansum(area[m])), 2),
                               up_deg=round(float(np.degrees(np.arcsin(d[1]))), 1),
                               round_deg=round(float(np.degrees(np.arctan2(d[0], d[2]))), 1),
                               cell=[int(np.median(rr)), int(np.median(cc))],
                               border=dict(meets=round(f_meet, 2), nothing=round(float(nothing.mean()), 2),
                                           far=round(float(far.mean()), 2)),
                               around=keys[around] if around >= 0 else None, around_has_surface=around_has))
    pieces.sort(key=lambda p: -p["mm2"])
    return pieces, cls_map, hand_to


def map_fingerprint(lab):
    import hashlib
    return hashlib.sha1(np.ascontiguousarray(lab).astype(np.int16).tobytes()).hexdigest()


def for_build(lab, keep_empty, placed_from):
    """The map and its empty cells with the loose pieces applied, if the list is applied and was measured on a build
    from the same placed photos and the same map; else unchanged. Returns (lab, keep_empty, report)."""
    import pixel_models as px
    path = px.CACHE / "loose_pieces.npz"
    if not path.exists():
        return lab, keep_empty, "no list"
    z = np.load(path)
    if not int(z["applied"]):
        return lab, keep_empty, "not applied"
    if str(z["placed_from"]) != placed_from or str(z["map_from"]) != map_fingerprint(lab):
        return lab, keep_empty, "measured on other placed photos or another map: ignored (run tools/loose_pieces.py again)"
    removed, hand = z["removed"], z["hand_to"]
    lab = np.where(hand >= 0, hand, lab)
    lab = np.where(removed, -1, lab)
    return lab, keep_empty | removed, dict(removed_cells=int(removed.sum()), handed_cells=int((hand >= 0).sum()))


def main(argv=()) -> int:
    import pixel_models as px
    import fine_surface as fs
    z = np.load(px.CACHE / "optimized.npz")
    g = np.load(px.CACHE / "placed_grids.npz")
    w = np.load(px.CACHE / "who_makes_what.npz")
    keys = [str(k) for k in z["keys"]]
    keepc = w["ears"] | (g["peets_10"] if "peets_10" in g.files else False)
    pieces, cls_map, hand_to = classify(z, g, keepc, keys)
    summary = {}
    for p in pieces:
        s = summary.setdefault(p["cls"], dict(pieces=0, mm2=0.0))
        s["pieces"] += 1; s["mm2"] = round(s["mm2"] + p["mm2"], 2)
    applied = "--apply" in argv
    built_from = fs.fingerprint(z["own"], z["r"])
    removed = cls_map == 4
    old = px.CACHE / "loose_pieces.npz"
    if old.exists():                                   # measured again on a model already built with the list: the
        o = np.load(old)                               # pieces it removed are gone from it, so they are carried over
        if str(o["map_from"]) == map_fingerprint(w["own"]) and str(o["placed_from"]) == str(g["placed_from"]):
            removed |= o["removed"]
    np.savez_compressed(px.CACHE / "loose_pieces.npz", removed=removed, hand_to=hand_to, applied=np.int8(applied),
                        measured_on=built_from, placed_from=str(g["placed_from"]) if "placed_from" in g.files else "",
                        map_from=map_fingerprint(w["own"]))
    doc = dict(about=__doc__.split("\n\n")[0], applied=applied, status="first pass, not yet verified by the owner",
               settings=dict(step_cm=STEP_CM, near_keep_cells=NEAR_KEEP_CELLS, float_share=FLOAT_SHARE,
                             meet_share=MEET_SHARE, hand_share=HAND_SHARE, hand_have=HAND_HAVE),
               classes=dict(F="the front photo's own: never changed", K="his ears or peets: kept",
                            A1="a speck handed to the photo around it", A2="floating: removed",
                            B="kept: for the blends and the hole filling"),
               summary=summary, measured_on=built_from,
               pieces=[p for p in pieces if p["cls"] != "F"])          # the front photo's own: counted only (never changed)
    OUT_JSON.write_text("{\n" + ",\n".join(f" {json.dumps(k)}: {json.dumps(v)}" for k, v in doc.items() if k != "pieces")
                        + ',\n "pieces": [\n' + ",\n".join("  " + json.dumps(p) for p in doc["pieces"]) + "\n ]\n}\n")
    print(json.dumps(summary), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
