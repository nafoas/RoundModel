import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from front_strands_pilot import keep_averages  # noqa: E402


def test_each_patch_keeps_its_exact_average():
    rng = np.random.default_rng(3)
    group = rng.integers(0, 50, 2000)
    base8 = rng.integers(20, 236, (50, 3))[group]          # one colour per front pixel
    noise = rng.normal(0, 6, (2000, 3))
    mean = np.stack([np.bincount(group, weights=noise[:, c], minlength=50) for c in range(3)], 1) / np.bincount(
        group, minlength=50)[:, None]
    new = base8 + noise - mean[group]                      # strands laid on, 0 on average in each patch
    out = keep_averages(base8, new, group)
    for c in range(3):
        assert np.array_equal(np.bincount(group, weights=out[:, c], minlength=50),
                              np.bincount(group, weights=base8[:, c], minlength=50))
    assert np.abs(out - new).max() <= 1.5                  # each point stays next to what it was given


def test_refuses_colours_that_do_not_average_back():
    import pytest
    group = np.zeros(10, int)
    with pytest.raises(ValueError):
        keep_averages(np.full((10, 3), 100), np.full((10, 3), 120.0), group)
