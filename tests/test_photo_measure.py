"""Measuring a photo that is not the anchor (tools/photo_measure.py -> data/scene/photos/)."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import photo_measure as pm  # noqa: E402

DOC = ROOT / "data/scene/photos/10_bottom_up.json"


def load():
    return json.loads(DOC.read_text())


def test_outline_reaches_the_true_edge_in_shadow():
    """A bright disk whose lower half is in deep shadow, on a dark background: the measuring outline must follow
    the disk's own edge all round, shadow included (a single brightness threshold cut 30 px into his shadowed fur
    between his hind peets)."""
    rng = np.random.default_rng(0)
    H = W = 420; cy = cx = 210; R = 130
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    r = np.hypot(xx - cx, yy - cy)
    fur = 200 - 135 * np.clip((yy - cy + R) / (2 * R), 0, 1) ** 2          # 200 at the top, 65 at the bottom
    L = np.where(r < R, fur, 12.0) + rng.normal(0, 2, (H, W))
    rgb = np.repeat(np.clip(L, 0, 255)[..., None], 3, -1).astype(np.uint8)
    curve, mask, _ = pm.outline(rgb)
    err = np.hypot(curve[:, 0] - cx, curve[:, 1] - cy) - R
    # within the gentle spline's own allowance (2 px RMS, as on the anchor's furry sides), shadow included
    assert np.sqrt(np.mean(err ** 2)) <= pm.SIDE_RMS + 0.5 and np.abs(err).max() < 4.0
    shadow = curve[:, 1] > cy + 0.7 * R                                     # fur darker than 95 here
    assert shadow.sum() > 50 and np.abs(err[shadow]).max() < 4.0


def test_belly_photo_outline_is_for_measuring_and_reaches_his_shadowed_fur():
    doc = load()
    assert "MEASURING only" in doc["outline"]["rule"]
    c = np.array(doc["outline"]["sampled_curve"])
    near = c[(np.abs(c[:, 0] - 575) < 2.5) & (c[:, 1] > 1000)]
    assert len(near) and near[:, 1].max() > 1145          # the fur ends ~1157 here; the threshold cut at 1128


def test_belly_photo_nose_is_found_and_box_independent():
    nose = load()["landmarks_shared_with_anchor"]["nose_y_centre"]
    assert nose["found"] and nose["moved_when_box_grown_40px"] <= 1.0


def test_belly_photo_says_what_it_cannot_see():
    doc = load()
    assert {"eyes", "ears"} <= set(doc["not_visible"])
    assert doc["quality"]["seen_fraction"] > 0.9
    assert (ROOT / doc["surface"]["file"]).exists()
