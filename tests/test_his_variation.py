"""How much a measurement of him wobbles (tools/his_variation.py -> data/scene/his_variation.json)."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(p):
    return json.loads((ROOT / p).read_text())


def test_the_anchors_moment_is_as_the_owner_said():
    """Owner, 2026-11-19: the anchor and 18_staring_at_boss are shots of one moment; 2026-12-15: 01_front is another
    moment (the same stare, another time). The yardstick takes its moments from index.json."""
    idx = load("data/photos/index.json")
    same = {e["file"].split("/")[-1] for e in idx["measuring_photos"] if e.get("same_moment_as_anchor")}
    assert same == {"18_staring_at_boss.webp"}
    doc = load("data/scene/his_variation.json")
    assert set(doc["same_moment"]["photos"]) == {"anchor_front", "18_staring_at_boss"}
    assert doc["same_moment"]["n"] == 2
    assert "01_front" in doc["other_moments"]["measured"]


def test_tolerance_is_twice_the_same_moment_wobble():
    doc = load("data/scene/his_variation.json")
    assert doc["tolerance"]["ratio"] == pytest.approx(2 * doc["same_moment"]["wobble_sd"], abs=2e-4)


def test_what_could_not_be_measured_is_left_out_and_said_so():
    doc = load("data/scene/his_variation.json")
    per = {p.split("/")[-1][:-5]: r for p, r in doc["per_photo"].items()}
    assert not per["11_looking_up_slight"]["eye_fits_ok"]                     # an eye fit ran into the couch
    assert not per["13_looking_down_slight"]["nose"]["found"] and not per["14_looking_down_more"]["nose"]["found"]
    assert set(doc["other_moments"]["measured"]) == {"01_front", "12_looking_up_more"}   # 01: another moment (owner)
    assert doc["pose_proof"]["weak"] is (doc["pose_proof"]["photos_tested"] < 3)  # one photo: said to be weak


def test_the_nose_point_lands_on_the_anchors_nose_landmark():
    doc = load("data/scene/his_variation.json")
    lm = load("data/strands/landmarks.json")["landmarks"]
    nose = doc["per_photo"]["data/photos/anchor_front.webp"]["nose"]["at_px"]
    assert abs(nose[0] - lm["nose_y_centre"]["at_px"][0]) <= 1 and abs(nose[1] - lm["nose_y_centre"]["at_px"][1]) <= 1


def test_unfavourable_results_are_shown_not_hidden():
    """Rule 8: the head-lowered photos, called 'nose hidden' by the pinkness rule, are still reported, and the
    measure is not claimed to be pose-proof."""
    doc = load("data/scene/his_variation.json")
    pale = doc["other_moments"]["nose_called_hidden_but_shown"]
    assert {"13_looking_down_slight", "14_looking_down_more"} <= set(pale)
    assert doc["pose_proof"]["established"] is False
    if not all(v["inside_tolerance"] for v in pale.values()):
        assert doc["pose_proof"]["passed"] is False


def test_perspective_is_measured_and_used():
    """Owner, 2026-12-04: account for perspective. The depth model wobbles more toward the camera than across the
    picture, and each photo's expected wobble follows its own geometry."""
    doc = load("data/scene/his_variation.json")
    per = doc["perspective"]
    assert per["depth_wobble_eye_spacings"] > per["picture_wobble_eye_spacings"]
    ph = {p.split("/")[-1][:-5]: r["perspective"] for p, r in doc["per_photo"].items()}
    assert ph["12_looking_up_more"]["expected_wobble_percent"] > ph["13_looking_down_slight"]["expected_wobble_percent"]
    for r in ph.values():
        assert r["within"] == (abs(r["change_percent"]) <= 2 * r["expected_wobble_percent"] + 0.2)
