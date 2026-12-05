"""Check Miedema liquid mixing enthalpies against assessed CALPHAD liquids in our databases.

For every binary whose LIQUID phase is assessed (table calphad_system, liquid = 1) and whose elements have
Miedema parameters: CALPHAD HM_MIX of the liquid at x = 0.5 and 1,500 K (pycalphad) vs Miedema dH_mix(0.5).
Writes results/miedema_vs_calphad.json. Run: /opt/mamba/envs/nuc/bin/python validate_miedema.py
"""
import json
import sqlite3
from pathlib import Path

from pycalphad import Database, calculate, variables as v

from htfbr_data.db import ROOT
from htfbr_data.miedema import Miedema

con = sqlite3.connect(ROOT / "data" / "htfbr.sqlite")
m = Miedema(con)
rows = con.execute("SELECT s.db_id, s.system, a.local_path FROM calphad_system s JOIN calphad_db d USING (db_id) "
                   "JOIN artifact a ON a.artifact_id = d.artifact_id "
                   "WHERE s.order_n = 2 AND s.liquid = 1 AND d.loads_ok = 1").fetchall()
out, seen = [], set()
for db_id, system, path in rows:
    a, b = system.split("-")
    if a not in m._p or b not in m._p or system in seen or {a, b} & {"C", "B", "N", "O", "H", "P", "S"}:
        continue  # Miedema is a metal-metal model
    try:
        dbf = Database(str(path))
        if "LIQUID" not in dbf.phases:
            continue
        comps = [c for c in dbf.elements if c.upper() in (a.upper(), b.upper(), "VA")]
        res = calculate(dbf, comps, "LIQUID", T=1500.0, P=101325, N=1, output="HM_MIX", pdens=200)
        X = res.X.sel(component=a.upper()).values.ravel()
        H = res.HM_MIX.values.ravel()
        i = abs(X - 0.5).argmin()
        h_cal = float(H[i]) / 1000.0
    except Exception as e:  # noqa: BLE001
        print(system, db_id, "skipped:", str(e)[:80])
        continue
    h_mie = m.dH_chem(a, b, 0.5, "liquid")
    seen.add(system)
    out.append({"system": system, "db": db_id, "calphad_kJ_mol": h_cal, "miedema_kJ_mol": h_mie,
                "same_sign": (h_cal > 0) == (h_mie > 0) or abs(h_cal) < 1.0 and abs(h_mie) < 1.0})
    print(f"{system:8s} {db_id:20s} CALPHAD {h_cal:+7.1f}  Miedema {h_mie:+7.1f}")
Path(__file__).with_name("results").mkdir(exist_ok=True)
(Path(__file__).with_name("results") / "miedema_vs_calphad.json").write_text(json.dumps(out, indent=1))
ok = sum(r["same_sign"] for r in out)
print(f"sign agreement {ok}/{len(out)}")
