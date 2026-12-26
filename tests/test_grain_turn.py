"""Step 4, his grain turned at every join (tools/grain_turn.py): its chart, angles, averaging and pieces, round the
middle of the grid and near its top, where the grid's cells are hundreds of times finer than a pixel."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import fine_surface as fs  # noqa: E402
import grain_turn as gt  # noqa: E402

R_CM = 5.5


def made_up(rows, L=None):
    """A made-up sphere of his size, full width, with rows (r0, r1) on him."""
    R, C = rows[1] + 2, fs.shape()[1]
    keep = np.zeros((R, C), bool)
    keep[rows[0]:rows[1]] = True
    fine = dict(own=np.where(keep, 3, -1).astype(np.int8), keep=keep, r=np.full((R, C), R_CM, np.float32),
                rgb_photo=np.full((R, C, 3), 200, np.uint8), rgb_fullbright=np.full((R, C, 3), 210, np.uint8),
                centre=np.zeros(3))
    return fine, gt.Window(fine, np.zeros((R, C), bool), rows)


def test_wrap_and_smoothstep():
    assert np.allclose(np.degrees(gt.wrap(np.radians([0, 91, -100, 180]))), [0, -89, 80, 0])
    assert np.allclose(gt.smoothstep(np.array([-1, 0, 0.5, 1, 2])), [0, 0, 0.5, 1, 1])


def test_smooth_on_keeps_a_constant():
    rng = np.random.default_rng(0)
    P = rng.uniform(0, 5, (400, 3))
    P[200:] = P[0] + rng.normal(0, 0.01, (200, 3))      # many points in one spot count once, still a constant
    v = np.full((400, 2), 3.5)
    assert np.allclose(gt.smooth_on(P, v, 1.0), 3.5)


def test_spots_and_chart():
    """A cell's own place gives back its own cell; the chart's directions are unit and at right angles; a step round
    him is a mm long (also through the wrap)."""
    for rows in ((10, 40), (1420, 1460)):
        fine, W_ = made_up(rows)
        h, w = W_.shape
        rr, cc = np.array([5, 12, 20, 25]), np.array([0, 17, 2880, w - 1])
        f = W_.spots(W_.X[rr, cc])
        assert np.allclose(f[:, 0], rr, atol=1e-6)
        assert np.allclose((f[:, 1] - cc + w / 2) % w - w / 2, 0, atol=1e-6)
        assert np.allclose(np.linalg.norm(W_.ehat, axis=-1), 1, atol=1e-5)
        assert np.allclose((W_.ehat * W_.shat).sum(-1), 0, atol=1e-5)
        step = np.linalg.norm(W_.X[rr, (cc + 1) % w] - W_.X[rr, cc], axis=1)
        assert np.allclose(step, W_.a[rr, cc], rtol=1e-3)


def test_gauss_keeps_a_constant():
    fine, W_ = made_up((1420, 1460))
    x = np.full(W_.shape, 2.0)
    assert np.allclose(W_.gauss_mm(x, 1.0), 2.0, atol=1e-4)
    m = np.zeros(W_.shape, bool)
    m[10:30, 100:400] = True
    assert np.allclose(W_.nconv(x, m, 0.5)[15:25, 150:350], 2.0, atol=1e-4)


def test_grain_follows_straight_stripes_everywhere():
    """Stripes straight in the room (0.6 mm apart): the grain read along them, round the middle and at the top of
    the grid alike (where the grid's own directions turn right round)."""
    for rows in ((8, 40), (1420, 1460)):
        fine, W_ = made_up(rows)
        n3 = np.array([1.0, 0.0, 0.3])
        n3 /= np.linalg.norm(n3)
        L = (60 + 15 * np.cos(2 * np.pi * (W_.X @ n3) / 0.6)).astype(np.float32)
        th, coh = W_.grain(L, W_.keep, 0.5)
        t3 = np.cos(th)[..., None] * W_.ehat + np.sin(th)[..., None] * W_.shat
        nrm = np.cross(W_.ehat, W_.shat)
        g = n3 - (nrm @ n3)[..., None] * nrm                 # the stripes' gradient along his surface
        gn = np.linalg.norm(g, axis=-1)
        ok = (coh > 0.5) & (gn > 0.3)
        ok[:4] = ok[-4:] = False
        assert ok.sum() > 1000
        across = np.abs((t3 * g).sum(-1))[ok] / gn[ok]        # the grain runs along the stripes, not across
        assert np.median(across) < np.sin(np.radians(5))


def test_pieces_turn_whole():
    """A piece is rigid on his surface: distances between its cells' spots are the distances between its cells, and
    it turns by its angle; round the middle and near the top of the grid alike."""
    for rows, seed in (((8, 60), (30, 100)), ((1420, 1460), (20, 2000))):
        fine, W_ = made_up(rows)
        PC = gt.Pieces(W_)
        PC.add(seed, np.radians(30), 3)
        Xs = W_.X[seed]
        near = np.linalg.norm(W_.X - Xs, axis=-1) < 1.2
        rr, cc = np.nonzero(near)
        sel = np.linspace(0, len(rr) - 1, 50).astype(int)
        rr, cc = rr[sel], cc[sel]
        f = PC.spots(0, rr, cc, np.zeros((1, 2)))[0]
        d = fs.dirs_of(f[:, 0] + W_.r0, f[:, 1])
        Xf = (W_.centre + R_CM * d) * 10
        D0 = np.linalg.norm(W_.X[rr, cc][:, None] - W_.X[rr, cc][None], axis=-1)
        D1 = np.linalg.norm(Xf[:, None] - Xf[None], axis=-1)
        assert np.allclose(D0, D1, atol=0.01)
        e, s = W_.ehat[seed].astype(float), W_.shat[seed].astype(float)
        v0, v1 = W_.X[rr, cc] - Xs, Xf - Xs
        ang = np.arctan2(v1 @ s, v1 @ e) - np.arctan2(v0 @ s, v0 @ e)
        big = np.linalg.norm(v0, axis=1) > 0.3
        assert np.allclose(np.degrees((ang[big] + np.pi) % (2 * np.pi) - np.pi), -30, atol=1.0)


def test_edge_pairs_wrap_round_him():
    keep = np.ones((3, 8), bool)
    E = np.zeros((3, 8), bool)
    E[1, 7] = True
    pairs = list(gt.edge_pairs(keep, E, 3, 8))
    pr, pc, qr, qc, st = pairs[0]
    assert st == (0, 1) and set(zip(pc.tolist(), qc.tolist())) == {(6, 7), (7, 0)}


def test_parameters_fixed():
    assert (gt.BAND_MM, gt.ALONG_MM, gt.ACROSS_MM, gt.OVERLAP, gt.SHIFT_MM, gt.REACH_MM) == (5.0, 3.0, 1.0, 1.35, 1.0, 2.0)
    assert (gt.CROSS_MM, gt.ACROSS_COST, gt.MIX_MM, gt.GRAD_MM) == (1.0, 3.0, 1.0, 0.08)
    assert len(gt.PAIRS) == 10 and ("04", "05") in gt.PAIRS and ("03", "10") not in gt.PAIRS
    assert "03|10" in gt.LEFT_AS_BUILT
