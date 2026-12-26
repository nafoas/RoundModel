"""One definition (tools/one_definition.py): the blur and its undoing on a small made-up picture."""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import one_definition as od  # noqa: E402


def _stripes():
    rng = np.random.default_rng(3)
    y, x = np.mgrid[0:96, 0:96]
    img = 150 + 40 * np.sin(x / 1.6 + 0.3 * y / 1.6) + rng.normal(0, 4, (96, 96))
    rgb = np.repeat(img[..., None], 3, -1)
    seen = np.zeros((96, 96), bool)
    seen[8:88, 8:88] = True
    return rgb, seen


def _detail(img, seen):
    d = ndi.gaussian_filter(img[..., 0], 0.7) - ndi.gaussian_filter(img[..., 0], 2.5)
    return float((d[seen] ** 2).mean())


def test_blur_softens_and_keeps_outside():
    rgb, seen = _stripes()
    out = od.blur(rgb, seen, 1.0)
    assert _detail(out, seen) < _detail(rgb, seen)
    assert np.array_equal(out[~seen], rgb[~seen])


def test_unblur_undoes_a_known_blur():
    rgb, seen = _stripes()
    soft = od.blur(rgb, seen, 0.6)
    back = od.unblur(soft, seen, 0.6)
    inner = ndi.binary_erosion(seen, iterations=8)
    assert abs(_detail(back, inner) - _detail(rgb, inner)) < abs(_detail(soft, inner) - _detail(rgb, inner))
    assert np.array_equal(back[~seen], soft[~seen])
    assert back.min() >= 0 and back.max() <= 255


def test_no_filter_at_zero():
    rgb, seen = _stripes()
    assert np.array_equal(od.blur(rgb, seen, 0.0), rgb)
    assert np.array_equal(od.unblur(rgb, seen, 0.0), rgb)


def test_parameters_fixed():
    assert od.TOL == 0.01 and od.RL_ITER == 15 and od.RL_MAX_PX == 0.65
    assert od.CLEAR_CELLS == 6
