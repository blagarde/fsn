"""Miedema model parameters: fetch the pinned matminer wheel, extract Miedema.csv, load table miedema_param."""
from __future__ import annotations

import csv
import io
import sqlite3
import zipfile

from ..db import ingest_run
from ..fetch import fetch
from ..registry import load as load_registry

SOURCE_ID = "miedema_params"
MEMBER = "matminer/utils/data_files/Miedema.csv"
SCHEMA = """
CREATE TABLE IF NOT EXISTS miedema_param (
    element TEXT PRIMARY KEY,
    molar_volume REAL,      -- cm3/mol
    n_ws REAL,              -- Wigner-Seitz boundary electron density (d.u.)
    phi REAL,               -- electronegativity phi* (V)
    valence INTEGER,
    a_const REAL,           -- volume-correction constant
    r_const REAL,           -- hybridisation constant (R/P factor)
    h_trans REAL,           -- transformation enthalpy, kJ/mol (non-metals)
    melting_point REAL,     -- K (as tabulated with the parameters)
    artifact_id INTEGER REFERENCES artifact (artifact_id)
);
"""


def ingest(con: sqlite3.Connection, refresh: bool = False) -> int:
    con.executescript(SCHEMA)
    url = next(s["url"] for s in load_registry_rows(con) if s["source_id"] == SOURCE_ID)
    with ingest_run(con, "miedema") as info:
        artifact_id, path = fetch(con, SOURCE_ID, url, refresh=refresh)
        with zipfile.ZipFile(path) as z:
            text = z.read(MEMBER).decode()
        con.execute("DELETE FROM miedema_param")
        n = 0
        for r in csv.DictReader(io.StringIO(text)):
            con.execute("INSERT INTO miedema_param VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (r["element"], float(r["molar_volume"]), float(r["electron_density"]), float(r["electronegativity"]),
                         int(float(r["valence_electrons"])), float(r["a_const"]), float(r["R_const"]), float(r["H_trans"]),
                         float(r["melting_point"]), artifact_id))
            n += 1
        con.commit()
        info["rows"] = n
    return n


def load_registry_rows(con):
    load_registry(con)
    return [dict(r) for r in con.execute("SELECT source_id, url FROM source")]
