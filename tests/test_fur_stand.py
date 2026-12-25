"""The strand geometry in tools/fur_stand.py: a strand seen by two cameras is recovered from their picture lines alone;
a flat strand comes out flat, and both cameras put it at the same place on the surface; a standing one does not."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import fur_stand as fs

X = np.zeros((1, 3))
N = np.array([[0.0, 0.0, 1.0]])
CAMS = (np.array([0.0, -30.0, 30.0]), np.array([30.0, 5.0, 10.0]))   # not in one plane with the strand


def _seen(h, cam, junk):
    """Any direction in the camera's plane through h (what the photo's own lift could give)."""
    ray = X[0] - cam
    return (h + junk * ray / np.linalg.norm(ray))[None]


def test_a_standing_strand_is_recovered_from_two_pictures():
    h = np.array([1.0, 0.0, 1.0]) / np.sqrt(2)
    na = fs.plane_normal(X, CAMS[0], _seen(h, CAMS[0], 0.4))
    nb = fs.plane_normal(X, CAMS[1], _seen(h, CAMS[1], -0.7))
    g, s = fs.strand_from_two(na, nb)
    assert s[0] > 0.3
    assert abs(abs((g[0] * h).sum()) - 1) < 1e-9
    assert abs(fs.elevation_deg(g, N)[0] - 45.0) < 1e-6
    # lying flat would put it in two different places on the surface
    fa, fb = fs.flat_on_surface(na, N), fs.flat_on_surface(nb, N)
    assert np.degrees(np.arccos(abs((fa * fb).sum()))) > 10


def test_a_flat_strand_comes_out_flat_and_the_same_from_both():
    h = np.array([0.6, 0.8, 0.0])
    na = fs.plane_normal(X, CAMS[0], _seen(h, CAMS[0], 0.3))
    nb = fs.plane_normal(X, CAMS[1], _seen(h, CAMS[1], 0.9))
    g, _ = fs.strand_from_two(na, nb)
    assert fs.elevation_deg(g, N)[0] < 1e-6
    fa, fb = fs.flat_on_surface(na, N), fs.flat_on_surface(nb, N)
    assert abs(abs((fa * fb).sum()) - 1) < 1e-9 and abs(abs((fa[0] * h).sum()) - 1) < 1e-9


def test_line_difference_is_between_lines():
    assert fs.line_diff_deg(0.0, np.pi) < 1e-9
    assert abs(fs.line_diff_deg(0.0, np.pi / 2) - 90) < 1e-9
    assert abs(fs.line_diff_deg(np.radians(170), np.radians(10)) - 20) < 1e-9


def test_fan_centre_finds_where_lines_spread_from():
    H, W = 400, 500
    yy, xx = np.mgrid[0:H, 0:W]
    theta = np.arctan2(yy - 130.0, xx - 310.0)          # lines out of (310, 130)
    mask = np.ones((H, W), bool)
    fx, fy, c = fs.fan_centre(theta, mask, mask, min_px=40, n=5000)
    assert abs(fx - 310) <= 4 and abs(fy - 130) <= 4 and c < 1e-3


def test_many_photos_planes_give_the_strand_and_say_how_clearly():
    h = np.array([0.0, -0.6, 0.8])
    S = np.zeros((3, 3))
    cams = (np.array([0.0, -30.0, 30.0]), np.array([30.0, 5.0, 10.0]), np.array([-20.0, 10.0, 25.0]))
    for cam, junk in zip(cams, (0.3, -0.5, 0.8)):
        n = fs.plane_normal(X, cam, _seen(h, cam, junk))[0]
        S += np.outer(n, n)
    g, cond, resid = fs.strands_from_planes(S[None], np.array([3]), N)
    assert abs(abs((g[0] * h).sum()) - 1) < 1e-9 and (g[0] * N[0]).sum() > 0      # tip outward
    assert cond[0] > fs.MAP_COND and resid[0] < 1e-9
    one = fs.plane_normal(X, cams[0], _seen(h, cams[0], 0.3))[0]
    _, cond1, _ = fs.strands_from_planes(np.outer(one, one)[None], np.array([1]), N)
    assert cond1[0] < 1e-9                                       # one photo alone says nothing
