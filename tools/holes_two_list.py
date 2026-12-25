"""Regularizer holes step two, the list only (nothing filled): every hole left, its size and place, whether his mirror there has
surface (he is not a mirror everywhere), his own fur around it (which photos made it, its colour and grain), and what
each would be filled with in the owner's order: his average colour, the colour around it, then texture and grain;
from his mirror where the mirror is filled, else his own neighbouring fur, else other rabbits."""
import json
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from scipy import ndimage as ndi
import pixel_models as px
import who_makes_what as wmw

OUT = Path(__file__).resolve().parent.parent / "data/scene/overlay/holes_two_list.json"

def fill_source(mirror_have, fur_around_mm2, mm2):
    """The owner's order: his mirror where it is filled, else his own neighbouring fur, else other rabbits."""
    if mirror_have >= 0.9:
        return "his mirror (filled there)"
    if fur_around_mm2 > 0 and fur_around_mm2 >= mm2:
        return ("his own neighbouring fur (the mirror is a hole too)" if mirror_have < 0.1
                else "his own neighbouring fur (mirror only partly filled)")
    return "other rabbits (not enough of his own fur around)"


def how_of(beside):
    """By rule only when nothing sensitive is beside it; when unsure, owner-guided (Sensitive Bnuy Area rule)."""
    if not beside:
        return "by rule"
    if all(b.startswith("unsure") for b in beside):
        return "owner-guided: unsure what the dark is, so left alone until the owner looks"
    return "owner-guided: borders a Sensitive Bnuy Area, which stays exactly as it is"


def beside_back_peet(up, rnd):
    """By his anatomy, written down (precision protocol): underneath at 50-65 deg below level and 110-135 deg round
    each side is where his back feet lie while he sits (photo 10's back peets were left out: another pose)."""
    return -65 <= up <= -50 and 110 <= abs(rnd) <= 135


def main():
    h = np.load(px.CACHE / "holes_one.npz"); hole = h["hole"]
    z = np.load(os.environ.get("MODEL_DIR", str(px.CACHE)) + "/optimized.npz"); keys = [str(k) for k in z["keys"]]
    own, r, lab = z["own"], z["r"].astype(float), z["lab"].astype(float)
    area = wmw.cell_area(np.where(np.isfinite(r), r, h["r_fill"]))      # cm2 per cell
    have = (own >= 0) & np.isfinite(r)
    D = px.cell_dirs()
    R, C = hole.shape
    mir_col = (C - 1) - np.arange(C)                     # round deg -> -round deg (cols symmetric about the front)
    # check the mirror column map: a cell's direction x flips sign, y and z stay
    d0 = D[300, 200]; d1 = D[300, mir_col[200]]
    assert abs(d0[0] + d1[0]) < 1e-6 and abs(d0[1] - d1[1]) < 1e-6 and abs(d0[2] - d1[2]) < 1e-6, (d0, d1)
    # Sensitive Bnuy Areas on his grid: his ears and photo 10's peets (as the build keeps them), and the cells where the
    # front photo shows an element that is never touched (eyes, eye rings, nose, mouth, hocks...)
    import light
    MD = os.environ.get("MODEL_DIR", str(px.CACHE))
    wmw_ = np.load(MD + "/who_makes_what.npz"); pg = np.load(MD + "/placed_grids.npz")
    sens = {"his ears": wmw_["ears"], "his peets": pg["peets_10"]}
    A = px.load("anchor"); projA = px.camera_of(A, px.anchor_placement(A))
    E = np.load(px.CACHE / "l0_anchor_elements.npz")["el"]
    fc = (own == 0) & np.isfinite(r)
    ys0, xs0 = np.nonzero(fc)
    Xc = np.asarray(z["centre"], float) + r[ys0, xs0, None] * D[ys0, xs0]
    u0, v0, _ = projA(Xc)
    ok0 = np.isfinite(u0) & np.isfinite(v0)
    ui = np.clip(np.nan_to_num(u0).astype(int), 0, E.shape[1] - 1); vi = np.clip(np.nan_to_num(v0).astype(int), 0, E.shape[0] - 1)
    eyeish = np.zeros_like(hole)
    eyeish[ys0[ok0], xs0[ok0]] = np.isin(E[vi[ok0], ui[ok0]], light.NOT_TOUCHED)
    sens["an element never touched in the front photo (eye, eye ring, nose, mouth, ear inside or mark, hock)"] = eyeish
    labh, n = ndi.label(hole, np.ones((3, 3)))
    # join across the wrap
    for y in range(R):
        a, b = labh[y, 0], labh[y, C - 1]
        if a and b and a != b:
            labh[labh == b] = a
    ids = [i for i in np.unique(labh) if i]
    rows = []
    for i in ids:
        m = labh == i
        mm2 = float(area[m].sum() * 100)
        if mm2 < 1.0:
            continue
        d = D[m].mean(0); d /= np.linalg.norm(d)
        up = float(np.degrees(np.arcsin(d[1]))); rnd = float(np.degrees(np.arctan2(d[0], d[2])))
        mm = np.zeros_like(m); ys, xs = np.nonzero(m); mm[ys, mir_col[xs]] = True
        mirror_have = float((area[mm & have].sum()) / max(area[mm].sum(), 1e-12))
        ring = ndi.binary_dilation(m, np.ones((3, 3)), iterations=12) & ~m & have    # about 3 mm of his own fur around
        by = {keys[k]: round(float(area[ring & (own == k)].sum() * 100), 1) for k in np.unique(own[ring]) if k >= 0}
        lab_ring = np.nanmedian(lab[ring], 0) if ring.any() else [np.nan] * 3
        near = ndi.binary_dilation(m, np.ones((3, 3)), iterations=12)          # about 3 mm around it
        beside = [nm for nm, sm in sens.items() if (near & sm).any()]
        if beside_back_peet(up, rnd):
            beside.append("his back peet (by anatomy: where his back foot lies while he sits; not in his model yet)")
        if ring.any() and np.nanmedian(lab[ring][:, 0]) < 60 and not beside:
            beside.append(f"unsure: the fur around is dark (L* {np.nanmedian(lab[ring][:, 0]):.0f}), a shadow or a mark")
        src = fill_source(mirror_have, float(area[ring].sum() * 100), mm2)
        rows.append(dict(mm2=round(mm2, 1), up_deg=round(up), round_deg=round(rnd), mirror_filled_share=round(mirror_have, 2),
                         fur_around_mm2_by_photo=by, colour_around_lab=[round(float(v), 1) for v in lab_ring],
                         fill_from=src, beside_sensitive=beside,
                         how=how_of(beside)))
    rows.sort(key=lambda t: -t["mm2"])
    tot = sum(t["mm2"] for t in rows)
    print(f"holes listed: {len(rows)}, {tot:.1f} mm2")
    for t in rows[:14]:
        print(t)
    by_rule = round(sum(t["mm2"] for t in rows if not t["beside_sensitive"]), 1)
    OUT.write_text(json.dumps(dict(
        about="Regularizer holes step two, the list only (nothing filled): every hole left, what each would be filled with "
              "(owner's order: his average colour, the colour around, then texture and grain; from his mirror where it is "
              "filled, else his own neighbouring fur, else other rabbits), and which border a Sensitive Bnuy Area "
              "(owner-guided: the area itself stays exactly as it is).",
        status="first pass, not yet verified by the owner", his_average_colour_lab=[79.05, 2.02, 3.24],
        holes_mm2=round(tot, 1), by_rule_mm2=by_rule, owner_guided_mm2=round(tot - by_rule, 1), holes=rows), indent=1) + "\n")
    print(f"by rule {by_rule} mm2, owner-guided {tot - by_rule:.1f} mm2")


if __name__ == "__main__":
    main()
