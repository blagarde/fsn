"""Materials Project: computed (DFT, 0 K) formation energies and convex-hull distances per chemical system.

For each chemical system (e.g. "Pb-U") all MP entries made of exactly those elements are fetched
(the API's `chemsys` filter); responses are cached as artifacts. A compound with energy above hull
<= 25 meV/atom is taken to exist (evidence E4: computed, 0 K, no entropy). The API key is injected by
the session's network proxy (environment secret), never stored here.
"""
from __future__ import annotations

import itertools
import json
import sqlite3

from ..db import ingest_run
from ..fetch import fetch

SOURCE_ID = "materials_project"
API = "https://api.materialsproject.org/materials/summary/"
FIELDS = "material_id,formula_pretty,formation_energy_per_atom,energy_above_hull,theoretical,nelements"
HULL_TOL = 0.025  # eV/atom
SCHEMA = """
CREATE TABLE IF NOT EXISTS mp_entry (
    chemsys TEXT NOT NULL,
    material_id TEXT NOT NULL,
    formula TEXT,
    e_form_ev_atom REAL,
    e_hull_ev_atom REAL,
    theoretical INTEGER,
    artifact_id INTEGER REFERENCES artifact (artifact_id),
    PRIMARY KEY (chemsys, material_id)
);
CREATE TABLE IF NOT EXISTS mp_system (
    chemsys TEXT PRIMARY KEY,
    n_entries INTEGER,
    artifact_id INTEGER REFERENCES artifact (artifact_id)
);
"""


def chemsys(elements) -> str:
    return "-".join(sorted(elements))


def systems_from_targets(targets: dict) -> list[str]:
    c = targets["compat"]
    out = set()
    for s in c["solids"]:
        for l in c["liquids"]:
            if s != l:
                out.add(chemsys((s, l)))
    for a, b in itertools.combinations(sorted(set(c["liquids"])), 2):
        out.add(chemsys((a, b)))
    return sorted(out)


def ingest(con: sqlite3.Connection, systems: list[str], refresh: bool = False) -> int:
    con.executescript(SCHEMA)
    n = 0
    with ingest_run(con, "materials_project") as info:
        for cs in systems:
            cs = chemsys(cs.split("-"))
            if not refresh and con.execute("SELECT 1 FROM mp_system WHERE chemsys=?", (cs,)).fetchone():
                continue
            url = f"{API}?chemsys={cs}&_fields={FIELDS}&_limit=1000"
            artifact_id, path = fetch(con, SOURCE_ID, url, refresh=refresh)
            data = json.loads(path.read_text())["data"]
            con.execute("DELETE FROM mp_entry WHERE chemsys=?", (cs,))
            for d in data:
                con.execute("INSERT OR REPLACE INTO mp_entry VALUES (?,?,?,?,?,?,?)",
                            (cs, d["material_id"], d["formula_pretty"], d.get("formation_energy_per_atom"),
                             d.get("energy_above_hull"), int(bool(d.get("theoretical"))), artifact_id))
                n += 1
            con.execute("INSERT OR REPLACE INTO mp_system VALUES (?,?,?)", (cs, len(data), artifact_id))
            con.commit()
        info["rows"] = n
    return n


def stable_compounds(con: sqlite3.Connection, elements) -> list[dict]:
    """Compounds of exactly these elements on or near the MP hull, most stable first. None if not fetched."""
    cs = chemsys(elements)
    if not con.execute("SELECT 1 FROM mp_system WHERE chemsys=?", (cs,)).fetchone():
        return None
    rows = con.execute("SELECT formula, e_form_ev_atom, e_hull_ev_atom, material_id FROM mp_entry "
                       "WHERE chemsys=? AND e_hull_ev_atom <= ? ORDER BY e_form_ev_atom", (cs, HULL_TOL)).fetchall()
    return [{"formula": r[0], "e_form": r[1], "e_hull": r[2], "id": r[3]} for r in rows]
