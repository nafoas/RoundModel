"""His little world's navy blanket (tools/blanket.py)."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import blanket as B                                                   # noqa: E402
import light_fit as F                                                 # noqa: E402

NAVY = dict(reflectance=[0.007, 0.009, 0.017])


def flat(height=0.0, bump=None):
    """A test surface: flat at `height`, optionally a 2 cm high block (x0, x1, z0, z1)."""
    xs = np.arange(-30, 30.01, B.CELL_CM)
    zs = np.arange(-40, 22.01, B.CELL_CM)
    h = np.full((len(zs), len(xs)), float(height))
    if bump is not None:
        X, Z = np.meshgrid(xs, zs)
        x0, x1, z0, z1 = bump
        h[(X >= x0) & (X <= x1) & (Z >= z0) & (Z <= z1)] = 2.0
    return dict(xs=xs, zs=zs, h=h)


def test_in_his_world_the_fill_from_below_is_the_blankets_glow():
    """Its lamp and fill from above stay as given; from below, the blanket glows by its own colour under that same
    light, whatever the light brought from below before."""
    p = F.studio(30, -30, main=(0.82, 0.92, 1.05), above=(0.4, 0.42, 0.48), below=(0.05, 0.05, 0.05), wrap=0.9)
    w = B.in_his_world(p, NAVY)
    assert np.allclose(w[:9], p[:9])
    on_floor = np.asarray(p[3:6]) * (np.cos(np.radians(30)) + 0.9) / 1.9 + np.asarray(p[6:9])
    assert np.allclose(w[9:12], np.asarray(NAVY["reflectance"]) * on_floor)
    assert w[11] > w[10] > w[9]                                       # navy
    w2 = B.in_his_world(F.studio(30, -30, main=(1.64, 1.84, 2.1), above=(0.8, 0.84, 0.96), wrap=0.9), NAVY)
    assert np.allclose(w2[9:12], 2 * w[9:12])                         # twice the light, twice the glow


def test_rays_land_where_the_surface_is():
    """A ray straight down lands on the floor, or on top of a block; a ray going up never lands; one along the
    floor toward the block lands on its face."""
    s = flat(0.0, bump=(4, 6, -1, 1))
    P0 = np.array([[0.0, 5.0, 0.0], [5.0, 5.0, 0.0], [0.0, 3.0, 0.0], [0.0, 1.0, 0.0]])
    D = np.array([[0, -1.0, 0], [0, -1.0, 0], [0, 1.0, 0], [1.0, 0, 0]])
    t = B.march(s, P0, D)
    assert abs(t[0] - 5.0) < 0.01 and abs(t[1] - 3.0) < 0.01
    assert np.isinf(t[2])
    assert 3.4 < t[3] < 4.1                                           # the block's face at x = 4 (cell size 0.5)


def test_a_flat_blanket_glows_on_each_spot_by_how_much_of_it_the_spot_faces():
    """An even, flat, wide blanket: a spot facing straight down sees all of it, sideways about half, straight up
    none; the light it gets is that share of the blanket's glow."""
    s = flat(0.0)
    glow = np.ones(s["h"].shape + (3,)) * [0.01, 0.02, 0.04]
    X = np.array([[0.0, 5.0, 0.0]] * 3)
    N = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    E, share = B.glow_on_him(s, glow, X, N)
    assert share[0] == 1.0 and share[2] == 0.0
    assert abs(share[1] - 0.5) < 0.06                                 # a few low rays reach past the edge
    assert np.allclose(E, share[:, None] * [0.01, 0.02, 0.04])


def test_a_raised_fold_beside_him_glows_on_him_more_than_a_flat_blanket():
    """The same spot facing sideways sees more blanket when a fold rises beside it."""
    X, N = np.array([[0.0, 1.0, 0.0]]), np.array([[1.0, 0.0, 0.0]])
    s0, s1 = flat(0.0), flat(0.0, bump=(2, 4, -3, 3))
    glow = np.ones(s0["h"].shape + (3,)) * 0.02
    _, a = B.glow_on_him(s0, glow, X, N)
    _, b = B.glow_on_him(s1, glow, X, N)
    assert b[0] > a[0] + 0.1


def test_his_round_body_shades_the_blanket_near_him_only():
    """Right beside him the blanket sees less of the sky (his body is in the way); far away, all of it. A low lamp
    from behind him throws his shadow in front of him, not behind."""
    near = np.array([[0.0, 0.0, B.BODY["centre"][2] + B.BODY["axes"][2] + 0.5]])
    far = np.array([[0.0, 0.0, 60.0]])
    sky = B.hemisphere()
    assert B.body_blocks(near, sky).mean() > 0.2
    assert B.body_blocks(far, sky).mean() < 0.02
    d = F.direction(80, 180)                                          # low, from behind him
    front = np.array([[0.0, 0.0, 12.0]])
    back = np.array([[0.0, 0.0, -20.0]])
    assert B.body_blocks(front, d[None]).all() and not B.body_blocks(back, d[None]).any()


def test_the_blanket_is_measured_never_traced():
    """Its records keep numbers and its shape only: no picture, no outline, no colour per point. Every cell says
    whether it was measured or inferred, and under him it is flat at his peet bottoms."""
    doc = B.load()
    assert "colour_linear" in doc and len(doc["colour_linear"]) == 3
    assert doc["colour_linear"][2] > doc["colour_linear"][0]          # blue over red: navy
    assert all(set(v) <= {"pixels", "median_srgb", "p10_srgb", "p90_srgb", "mean_linear"}
               for v in doc["measured_around_him"].values())
    raw = json.loads(B.SURFACE.read_text())
    assert not any(k in raw for k in ("rgb", "srgb", "colour", "colours", "glow", "image", "outline"))
    s = B.surface()
    assert set(np.unique(s["kind"])) <= {"m", "u", "f"}
    assert s["h"].shape == s["kind"].shape == (len(s["zs"]), len(s["xs"]))
    assert (s["kind"] == "m").sum() > 500
    assert np.all(s["h"][s["kind"] == "u"] == 0.0)
    X, Z = np.meshgrid(s["xs"], s["zs"])
    under = (np.abs(X) < 1) & (np.abs(Z + 4.5) < 1)                   # right under him: inferred
    assert (s["kind"][under] == "u").all()
