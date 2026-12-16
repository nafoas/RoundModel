"""His peets' colour check (tools/peets_colour.py): measuring only. Synthetic, fast."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light  # noqa: E402
import peets_colour as pc  # noqa: E402


def _photo(size=200):
    mask = np.ones((size, size), bool)
    el = np.full((size, size), light.FUR)
    el[92:108, 92:108] = light.HOCK                                  # a mark on his peet, 16 x 16 px
    inner = np.full((size, size), 100.0)
    return dict(mask=mask, inner=inner), el


def test_his_peets_are_the_fur_round_the_marks_on_them_and_his_white_is_further_out():
    m, el = _photo()
    cpp = 0.05                                                       # 20 px per cm
    peet, ring = pc.peet_zones("10", m, el, cpp)
    yy, xx = np.mgrid[:200, :200]
    d_mark = np.hypot(np.clip(np.abs(yy - 99.5) - 8, 0, None), np.clip(np.abs(xx - 99.5) - 8, 0, None)) * cpp
    assert not (peet & (el == light.HOCK)).any()                     # the mark itself is never his white
    assert (d_mark[peet] <= pc.PEET_CM + cpp).all()
    assert not (peet & ring).any()
    assert ring.any() and (d_mark[ring] >= pc.RING_CM[0] - 2 * cpp).all()


def test_a_photo_with_too_little_of_the_marks_is_left_out():
    m, el = _photo()
    el[el == light.HOCK] = light.FUR
    el[99:101, 99:101] = light.HOCK                                  # 4 px
    assert pc.peet_zones("10", m, el, 0.05) == (None, None)


def test_the_cream_scale_is_one_scale_for_every_photo():
    him = np.ones((1, 3), bool)
    img = pc.cream_image(np.array([[0.0, pc.CREAM_MAX, -pc.CREAM_MAX]]), him)
    white, cream, blue = img[0].astype(int)
    assert abs(white - white.mean()).max() <= 1                      # b* 0: grey-white
    assert cream[0] > cream[2] + 100                                 # yellow
    assert blue[2] > blue[0] + 100                                   # bluer than white
