"""Holes step two's list: the owner's order of fill sources, and owner-guided whenever anything sensitive (or unsure)
is beside a hole."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import holes_two_list as h2


def test_fill_source_follows_the_owners_order():
    assert h2.fill_source(0.95, 50.0, 10.0).startswith("his mirror")
    assert h2.fill_source(0.5, 50.0, 10.0).startswith("his own neighbouring fur (mirror only")
    assert h2.fill_source(0.0, 50.0, 10.0).startswith("his own neighbouring fur (the mirror is a hole")
    assert h2.fill_source(0.5, 5.0, 10.0).startswith("other rabbits")
    assert h2.fill_source(0.0, 0.0, 0.0).startswith("other rabbits")


def test_anything_beside_it_makes_it_owner_guided():
    assert h2.how_of([]) == "by rule"
    assert h2.how_of(["his ears"]).startswith("owner-guided")
    assert "unsure" in h2.how_of(["unsure: the fur around is dark (L* 53), a shadow or a mark"])
    assert "Sensitive" in h2.how_of(["unsure: dark", "his ears"])


def test_back_peet_band_is_both_sides_underneath():
    assert h2.beside_back_peet(-58, 124) and h2.beside_back_peet(-56, -121)
    assert not h2.beside_back_peet(-89, 0) and not h2.beside_back_peet(-58, 30) and not h2.beside_back_peet(58, 124)
