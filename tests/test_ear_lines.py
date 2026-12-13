"""Where each of his ears ends (tools/ear_lines.py): the curves drawn by looking must each cut off exactly one ear,
from a point on that ear, without leaking into the rest of him or sharing a pixel with his other ear."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import ear_lines as E  # noqa: E402
import pixel_models as px  # noqa: E402


def test_a_smooth_curve_passes_through_its_points_and_closes_when_asked():
    pts = [(10, 10), (40, 12), (60, 40), (30, 60), (10, 10)]
    c = E._smooth(pts)
    for p in pts:
        assert np.min(np.hypot(*(c - p).T)) < 1e-6
    assert np.allclose(c[0], c[-1])                                   # closed: back where it started
    d = np.hypot(*np.diff(c, axis=0).T)
    assert d.max() < 3                                                # sub-pixel samples, never a jump


def test_an_open_curve_across_a_disc_cuts_off_its_cap():
    H = W = 120
    yy, xx = np.mgrid[:H, :W]
    disc = (xx - 60) ** 2 + (yy - 60) ** 2 < 50 ** 2
    E.EAR_LINES["_t"] = dict(curves=[[(0, 22), (60, 20), (119, 22)]], ears={"cap": (60, 15)})   # about 5% of it
    try:
        regs = E.ear_regions("_t", disc)
    finally:
        del E.EAR_LINES["_t"]
    cap = regs["cap"]
    assert cap[15, 60] and not cap[60, 60]
    assert not (cap & (yy > 23)).any()                                # stops at the line


def test_a_curve_that_does_not_close_is_caught():
    H = W = 120
    yy, xx = np.mgrid[:H, :W]
    disc = (xx - 60) ** 2 + (yy - 60) ** 2 < 50 ** 2
    E.EAR_LINES["_t"] = dict(curves=[[(0, 22), (60, 20)]], ears={"cap": (60, 15)})   # ends in the middle of him
    try:
        try:
            E.ear_regions("_t", disc)
            raise AssertionError("a leaking curve was not caught")
        except ValueError:
            pass
    finally:
        del E.EAR_LINES["_t"]


def test_every_ear_line_cuts_off_one_ear_from_its_point():
    for key, spec in E.EAR_LINES.items():
        mask = px.load(key)["mask"]
        regs = E.ear_regions(key, mask)
        assert set(regs) == set(spec["ears"])
        for name, (x, y) in spec["ears"].items():
            r = regs[name]
            assert r[y, x], (key, name)                               # the ear holds its own point
            assert not (r & ~mask).any(), (key, name)                 # only him
            assert 0.005 < r.sum() / mask.sum() < E.MAX_SHARE, (key, name)
        names = list(regs)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                assert not (regs[names[i]] & regs[names[j]]).any(), (key, names[i], names[j])
        H, W = mask.shape
        for c in spec["curves"]:
            if tuple(c[0]) == tuple(c[-1]):
                continue
            others = E.curve_mask(H, W, [o for o in spec["curves"] if o is not c])
            for x, y in (c[0], c[-1]):                                # ends off him, or across another curve
                near = others[max(int(y) - 8, 0):int(y) + 9, max(int(x) - 8, 0):int(x) + 9].any()
                assert not mask[int(y), int(x)] or near, (key, (x, y))


def test_every_photo_with_ear_lines_is_described_on_the_sheet():
    assert set(E.VIEWS) == set(E.EAR_LINES)
    for where, says in E.VIEWS.values():
        assert where and says and "px" not in says                    # said in terms of him, not the photo file


def test_each_ear_stops_at_the_notch_where_his_outline_stops_being_ear():
    # owner, 2026-12-13: 07's lobe and 05's middle are not ear; 03's bump is the same (lesson 52)
    for key, notches in E.CUT_AT_NOTCH.items():
        s = np.vstack([E._smooth(c) for c in E.EAR_LINES[key]["curves"]])
        for x, y in notches:
            assert np.hypot(s[:, 0] - x, s[:, 1] - y).min() < 2, (key, (x, y))
    mask = px.load("07")["mask"]
    ear = E.ear_regions("07", mask)["his left ear"]
    assert not ear[385:415, 690:715].any()                            # the lobe behind his ear
    mask = px.load("05")["mask"]
    regs = E.ear_regions("05", mask)
    assert not any(r[200:280, 530:585].any() for r in regs.values())  # the back of his head between his ears


def test_the_shaded_flares_past_a_small_notch_stay_ear():
    for key, (x, y), box, _ in E.KEPT_FLARES:
        regs = E.ear_regions(key, px.load(key)["mask"])
        assert any(r[y - 3:y + 4, x - 3:x + 4].any() for r in regs.values()), (key, (x, y))
