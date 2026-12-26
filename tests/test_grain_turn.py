"""Step 4's grain-turning trial (tools/grain_turn.py): its chart, angles and averaging."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import grain_turn as gt  # noqa: E402


def test_wrap_and_smoothstep():
    assert np.allclose(np.degrees(gt.wrap(np.radians([0, 91, -100, 180]))), [0, -89, 80, 0])
    assert np.allclose(gt.smoothstep(np.array([-1, 0, 0.5, 1, 2])), [0, 0, 0.5, 1, 1])


def test_smooth_on_keeps_a_constant():
    rng = np.random.default_rng(0)
    P = rng.uniform(0, 5, (200, 3))
    v = np.full((200, 2), 3.5)
    assert np.allclose(gt.smooth_on(P, v, 1.0), 3.5)


def test_chart_steps_round_trip():
    """mm along his surface -> cell steps -> mm gives the same mm, on a small made-up piece of him."""
    h, w = 40, 60
    fine = dict(own=np.zeros((h, w), np.int8), keep=np.ones((h, w), bool),
                rgb_photo=np.full((h, w, 3), 200, np.uint8), rgb_fullbright=np.full((h, w, 3), 210, np.uint8),
                r=np.full((h, w), 4.0, np.float32), centre=np.zeros(3))
    W_ = gt.Window(fine, np.zeros((h, w), bool), (10, 30), np.arange(5, 50))
    rr, cc = np.array([3, 10, 15]), np.array([4, 20, 40])
    e, s = np.array([0.3, -0.2, 0.05]), np.array([0.1, 0.25, -0.4])
    dr, dc = W_.to_cells(e, s, rr, cc)
    e2, s2 = W_.to_mm(dr, dc, rr, cc)
    assert np.allclose(e, e2) and np.allclose(s, s2)
    # unit directions of the chart are unit and at right angles
    assert np.allclose(np.linalg.norm(W_.ehat, axis=-1), 1) and np.allclose(np.linalg.norm(W_.shat, axis=-1), 1)
    assert np.allclose((W_.ehat * W_.shat).sum(-1), 0, atol=1e-9)


def test_parameters_fixed():
    assert (gt.BAND_MM, gt.ALONG_MM, gt.ACROSS_MM, gt.OVERLAP, gt.SHIFT_MM, gt.REACH_MM) == (5.0, 3.0, 1.0, 1.35, 1.0, 2.0)
    assert gt.PAIRS == [("04", "05")]
