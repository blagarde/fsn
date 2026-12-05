"""The heuristic compatibility screen must reproduce known behaviour (D-0006 principle P6, calibration cases)."""
import sqlite3

import pytest

from htfbr_data import compat
from htfbr_data.db import ROOT
from htfbr_data.miedema import Miedema


@pytest.fixture(scope="module")
def con():
    c = sqlite3.connect(ROOT / "data" / "htfbr.sqlite")
    try:
        Miedema(c)
    except Exception:
        pytest.skip("miedema_param not loaded (htfbr-data miedema)")
    return c


@pytest.mark.parametrize("solid,liquid,T", [
    ("Fe", "Na", 800.0), ("Cr", "Na", 800.0), ("Ni", "Na", 800.0),     # CAL-01 316 SS in sodium
    ("Fe", "Pb", 800.0), ("Cr", "Pb", 800.0),                           # CAL-03 T91 in lead
    ("Nb", "Li", 1350.0),                                               # CAL-04 Nb-1Zr in lithium
])
def test_known_good_pairs_not_rejected(con, solid, liquid, T):
    r = compat.classify(Miedema(con), con, solid, liquid, T)
    assert r["class"] not in ("compounds", "conflict"), r


@pytest.mark.parametrize("solid,liquid", [("Ni", "Al"), ("Ti", "Al"), ("Fe", "Al"), ("Zr", "Al")])
def test_known_aluminides_found(con, solid, liquid):
    assert compat.classify(Miedema(con), con, solid, liquid, 1500.0)["class"] == "compounds"


@pytest.mark.parametrize("a,b", [("U", "Ca"), ("U", "Mg"), ("Fe", "Pb"), ("W", "Cu")])
def test_known_immiscible_liquids(con, a, b):
    """U-Ca (calciothermic reduction), U-Mg (pyroprocessing), Fe-Pb, W-Cu are immiscible well above 2,000 K."""
    assert Miedema(con).consolute_T(a, b) > 2000.0
