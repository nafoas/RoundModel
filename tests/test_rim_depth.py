"""tools/rim_depth.py: the front photo's rim slides only along its own lines of sight, onto the surface beside it."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import pixel_models as px  # noqa: E402
import rim_depth as rd  # noqa: E402


def test_a_line_of_sight_meets_a_round_surface_where_it_enters_it_and_passes_closest_where_it_misses():
    centre = np.zeros(3)
    R, C = px.grid_shape()
    Rk = np.full((R, C), 5.0)                                   # a ball of radius 5 cm round his centre
    C0 = np.array([0.0, 0.0, 20.0])                             # the camera in front
    # line 1: aimed 2 cm off his centre, now 1 cm short of where it enters the ball -> slides 1 cm away
    d1 = np.array([2.0, 0.0, -20.0]); d1 /= np.linalg.norm(d1)
    t_in = float(-(C0 @ d1) - np.sqrt((C0 @ d1) ** 2 - (C0 @ C0 - 25.0)))
    # line 2: aimed 6 cm off his centre, misses the ball: passes closest 1 cm outside it
    d2 = np.array([6.0, 0.0, -20.0]); d2 /= np.linalg.norm(d2)
    t_cl = float(-(C0 @ d2))
    u = np.stack([d1, d2]); t0 = np.array([t_in - 1.0, t_cl - 0.5])
    shift, gap, meets = rd._search(C0, u, t0, Rk, centre)
    assert meets[0] and abs(shift[0] - 1.0) < 0.03 and gap[0] == 0.0
    assert not meets[1] and abs(shift[1] - 0.5) < 0.03
    closest = np.linalg.norm(C0 + (t_cl) * d2)
    assert abs(gap[1] - (closest - 5.0)) < 0.01


def test_the_rim_only_slides_away_from_the_front_camera():
    assert rd.AWAY_ONLY
    centre = np.zeros(3)
    R, C = px.grid_shape()
    Rk = np.full((R, C), 5.0)
    C0 = np.array([0.0, 0.0, 20.0])
    d = np.array([2.0, 0.0, -20.0]); d /= np.linalg.norm(d)
    t_in = float(-(C0 @ d) - np.sqrt((C0 @ d) ** 2 - (C0 @ C0 - 25.0)))
    shift, gap, meets = rd._search(C0, d[None], np.array([t_in + 0.5]), Rk, centre)   # already inside: never nearer
    assert shift[0] >= 0.0
