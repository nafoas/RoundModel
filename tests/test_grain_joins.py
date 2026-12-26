"""Step 4's join measure (tools/grain_joins.py): strand angles have no head or tail."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import grain_joins as gj  # noqa: E402


def test_wrap_treats_a_strand_as_headless():
    d = np.radians([0, 10, 89, 91, 170, 180, -100, 270])
    out = np.degrees(gj.wrap(d))
    assert np.allclose(out, [0, 10, 89, -89, -10, 0, 80, 90], atol=1e-9)


def test_parameters_fixed():
    assert gj.GRAIN_MM == 1.0 and gj.JOIN_MM == 1.5 and gj.MIN_CELLS == 200 and gj.COH_MIN == 0.05
