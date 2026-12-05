"""Ceramic screen calibration (D-0006 P6): known-good pairs must not be rejected; known reactions must be caught.
Reads table ceramic_reaction (filled by `htfbr-data ceramics`); skipped if it has not been computed."""
import sqlite3

import pytest

from htfbr_data.db import ROOT


@pytest.fixture(scope="module")
def rows():
    con = sqlite3.connect(ROOT / "data" / "htfbr.sqlite")
    try:
        r = con.execute("SELECT ceramic, liquid, T_K, verdict FROM ceramic_reaction").fetchall()
    except sqlite3.OperationalError:
        pytest.skip("ceramic_reaction not computed (htfbr-data ceramics)")
    if not r:
        pytest.skip("ceramic_reaction empty")
    return {(c, l, T): v for c, l, T, v in r}


@pytest.mark.parametrize("ceramic,liquid", [
    ("CaF2", "U"),    # CAL-06: molten U under CaF2 slag (metallothermic production)
    ("Y2O3", "U"),    # yttria crucibles and coatings for melting uranium
    ("ThO2", "U"),    # thoria crucibles for uranium
    ("TiB2", "Al"),   # TiB2 cathodes wetted by molten Al in aluminium smelting
])
def test_known_good_not_rejected(rows, ceramic, liquid):
    assert rows[(ceramic, liquid, 1500.0)] not in ("reacts", "conflict")


@pytest.mark.parametrize("ceramic,liquid", [
    ("ZrN", "Al"),    # A-family CALPHAD: liquid Al converts ZrN to AlN (Zr dissolves)
    ("Al2O3", "Ca"),  # calciothermic reduction of alumina
    ("SiO2", "Al"),   # aluminothermic reduction of silica
    ("Al2O3", "U"),   # alumina is attacked by molten uranium
])
def test_known_reactions_caught(rows, ceramic, liquid):
    assert rows[(ceramic, liquid, 1500.0)] == "reacts"
