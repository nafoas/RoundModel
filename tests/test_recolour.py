"""The recolouring (tools/recolour.py): each part coloured from the photo that lights it most directly, colour only.
Synthetic, fast."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light_fit as F  # noqa: E402
import recolour as rc  # noqa: E402


def test_the_broad_field_is_sampled_smoothly_and_wraps_round_him():
    R, C = int(180 / rc.COARSE_DEG), int(360 / rc.COARSE_DEG)
    const = np.full((R, C, 3), 0.7)
    rows, cols = np.array([100.0, 400.0]), np.array([3.0, 1438.0])          # fine cells, two at the seam behind him
    assert np.allclose(rc.sample(const, rows, cols), 0.7)
    ramp = np.zeros((R, C, 1)); ramp[:, 0] = 1.0                            # only the first column behind him
    a = rc.sample(ramp, np.array([360.0]), np.array([0.5]))                  # at the very seam: half from each side
    assert 0.4 < a[0, 0] < 0.6


def test_only_his_colour_moves_never_his_brightness():
    """Owner: "colorize"; shade his own body casts is his (2026-12-08). The factor keeps luminance at 1."""
    f = np.array([[1.3, 1.0, 0.8], [0.9, 1.1, 1.2]])
    g = f / (f @ F.LUMA)[:, None]
    assert np.allclose(g @ F.LUMA, 1.0)
    white = np.array([0.6, 0.58, 0.57])
    assert np.allclose((white * g) @ F.LUMA / (white @ F.LUMA), 1.0, atol=0.03)


def test_the_gaussian_is_one_at_a_point_and_falls_with_distance():
    P = np.array([[0, 0, 0], [rc.BROAD_CM, 0, 0], [10, 0, 0]], float)
    G = rc.gauss(P, rc.BROAD_CM)
    assert np.allclose(np.diag(G), 1.0)
    assert abs(G[0, 1] - np.exp(-0.5)) < 1e-5 and G[0, 2] < 1e-5


def _line_of_spots(n=161, step_cm=0.25):
    """Spots along a line on a coarse grid of one row: x from -20 to +20 cm, each of area 1."""
    P = np.zeros((1, n, 3)); P[0, :, 0] = (np.arange(n) - n // 2) * step_cm
    return P, np.ones((1, n), bool), np.ones((1, n))


def _votes(x, parts):
    """parts: (colour, where, vote) per photo -> gather's num and per."""
    num = np.zeros((1, x.size, 3)); per = np.zeros((len(parts), 1, x.size))
    for i, (colour, where, vote) in enumerate(parts):
        per[i, 0, where] = vote
        num[0, where] += vote * rc.chroma(np.asarray(colour, float))
    return num, per


def test_a_spot_no_photo_lights_directly_takes_its_colour_from_well_lit_spots_round_it():
    """Owner 2026-12-15: "never a harsh break". On his front's lower sides the first try took the colour of 03,
    which has no direct light there (share 0.00): a spot no photo lights directly now gathers its colour from the
    directly lit spots round it."""
    P, have, one = _line_of_spots()
    x = P[0, :, 0]
    cream, blue = [1.08, 0.99, 0.80], [0.95, 1.0, 1.15]
    vote_b = (0.05 / rc.LIT_SHARE) ** rc.DIRECT_POWER              # B: 5% of its light direct, all of his right half
    num, per = _votes(x, [(cream, x < 0, 1.0), (blue, x >= 0, vote_b)])
    T, who, near = rc.gather(P, have, num, per, one)
    far = np.argmin(np.abs(x - 5.0))                                # 5 cm past the last directly lit spot
    assert who[0, 0, far] > 0.85 and near[0, far] < 0.1 and near[0, 0] > 0.95
    assert np.abs(T[0, far] - rc.chroma(np.array(cream))).max() < 0.15 * np.abs(np.subtract(cream, blue)).max()


def test_the_shared_colour_never_jumps():
    """Two photos lighting two halves directly, in different colours: the hand-over is gradual (BROAD_CM)."""
    P, have, one = _line_of_spots()
    x = P[0, :, 0]
    num, per = _votes(x, [([1.08, 0.99, 0.80], x < 0, 1.0), ([0.95, 1.0, 1.15], x >= 0, 1.0)])
    T, _, _ = rc.gather(P, have, num, per, one)
    step = np.abs(np.diff(T[0, :, 2])).max()                 # the most blue changes between spots 0.25 cm apart
    total = abs(T[0, -1, 2] - T[0, 0, 2])
    assert step < 0.15 * total                               # a hard edge would put all of it in one step


def test_a_photo_with_no_direct_light_on_a_spot_has_no_vote_there():
    """The cause of the lower sides' blue, at the root: 03 sees them well but only soft light reaches them."""
    w = np.array([0.0, 0.01, 0.10, 0.15, 0.40]) ** rc.DIRECT_POWER
    lit = w ** (1 / rc.DIRECT_POWER)
    vote = np.clip(lit / rc.LIT_SHARE, 0, 1) ** rc.DIRECT_POWER
    assert vote[0] == 0 and vote[1] < 1e-4 and 0.1 < vote[2] < 0.3 and vote[3] == 1 and vote[4] == 1


def test_every_photo_comes_out_in_the_same_shared_colour():
    """Owner: "photos influence his color variation in other photos": after recolouring, each photo's broad colour
    has the shared colour's hue, whatever its own was; its brightness stays its own."""
    rng = np.random.default_rng(3)
    T = rc.chroma(rng.uniform(0.8, 1.2, (4, 5, 3)))
    for _ in range(3):
        own = rng.uniform(0.3, 0.9, (4, 5, 3))
        out = own * rc.factor_for(T, own)
        assert np.allclose(rc.chroma(out), T, atol=1e-9)


def test_filling_holes_never_makes_up_a_zero():
    """The cause of photo 10's dark patches (2026-12-15): cells with no valued neighbour were filled with 0."""
    a = np.full((20, 40, 3), np.nan)
    a[3, 5] = [1.1, 1.0, 0.9]
    a[15, 30] = [0.9, 1.0, 1.1]
    f = rc.fill_coarse(a)
    assert np.isfinite(f).all()
    assert f.min() >= 0.9 - 1e-9 and f.max() <= 1.1 + 1e-9
