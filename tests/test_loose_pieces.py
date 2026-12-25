"""tools/loose_pieces.py: every loose piece classified by the rules fixed before looking; the front photo's own pieces
and anything by his ears or peets are never removed."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import pixel_models as px  # noqa: E402
import loose_pieces as lp  # noqa: E402


def test_specks_are_classified_and_the_front_photo_and_his_ears_are_never_removed():
    R, C = px.grid_shape()
    keys = ["anchor", "17", "08", "03"]
    own = np.full((R, C), 3, np.int8)                          # photo 03 everywhere
    r = np.full((R, C), 8.0)
    placed = {f"r_{k}": np.full((R, C), np.nan, np.float32) for k in keys}
    placed["r_03"][:] = 8.0
    # a front-photo speck (F), a speck of 08 that meets 03's surface where 03 has one (A1),
    # a speck of 08 standing 1 cm off (A2), and a speck of 08 beside his ears (K)
    own[100:200, 600:900] = 0                                  # the front photo's main part
    own[500:600, 600:900] = 2                                  # 08's main part
    own[300:303, 100:103] = 0
    own[300:303, 400:403] = 2
    own[300:303, 700:703] = 2; r[300:303, 700:703] = 9.0
    own[300:303, 1000:1003] = 2; r[300:303, 1000:1003] = 9.0
    keep = np.zeros((R, C), bool); keep[300:303, 1006:1010] = True
    pieces, cls_map, hand_to = lp.classify(dict(own=own, r=r), placed, keep, keys)
    by_place = {tuple(p["cell"]): p["cls"] for p in pieces}
    assert by_place[(301, 101)] == "F"
    assert by_place[(301, 401)] == "A1" and (hand_to[300:303, 400:403] == 3).all()
    assert by_place[(301, 701)] == "A2" and (cls_map[300:303, 700:703] == 4).all()
    assert by_place[(301, 1001)] == "K"
    # the main piece of 03 is not listed; the front photo's speck and the ears' speck are never marked removed
    assert not (cls_map[300:303, 100:103] == 4).any() and not (cls_map[300:303, 1000:1003] == 4).any()
