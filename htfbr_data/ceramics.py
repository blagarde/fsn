"""Ceramic / liquid-metal reactivity screen (materials method rules R1 exchange and R2 dissolution).

Two independent estimates per (ceramic, liquid metal) pair:

  Materials Project hull (E4, DFT 0 K)  Build the phase diagram of all elements of the pair from MP
      formation energies (every sub-system, ternary compounds included), then the interfacial reaction
      energy: the most negative reaction energy over all mixing ratios of ceramic and liquid
      (pymatgen InterfacialReactivity), with the products at that point. Catches exchange, dissolution
      into intermetallics and ternary compounds; no temperature or liquid entropy.
  NIST-JANAF exchange (E3, at temperature)  Where the ceramic M_aX_b and a product L_cX_d of the liquid metal
      are both in JANAF: dG per mole of X for  M_aX_b + liquid L -> L_cX_d + M  at T. Ignores the released
      metal dissolving in the liquid (which only helps the reaction), so it can miss reactions but not
      invent them.

Verdicts (provisional thresholds, calibrated by tests/test_ceramics.py):
  JANAF:  dG < -40 kJ/mol X -> reacts; > +40 -> resists; else marginal  (the +-40 kJ margin of rule R1)
  MP:     E_rxn < -0.06 eV/atom -> reacts; > -0.02 -> resists; else marginal
  Combined: JANAF verdict where it exists (higher evidence), MP otherwise; "conflict" when one says reacts and
  the other resists.

Needs pymatgen (nuc environment). Results go to table ceramic_reaction; `htfbr-data docs` renders
docs/data/ceramic-compatibility.md from that table without pymatgen.
"""
from __future__ import annotations

import itertools
import json
import sqlite3

from .db import utcnow
from .ingest import mp as MP

SCHEMA = """
CREATE TABLE IF NOT EXISTS ceramic_reaction (
    ceramic TEXT NOT NULL,
    liquid TEXT NOT NULL,
    T_K REAL NOT NULL,
    mp_e_rxn_ev_atom REAL,     -- most negative interfacial reaction energy (0 K), eV/atom of mixture
    mp_x_ceramic REAL,         -- mixing fraction (ceramic) at that point
    mp_products TEXT,          -- JSON list of product formulas at that point
    mp_verdict TEXT,
    janaf_product TEXT,        -- liquid-metal compound used in the exchange check
    janaf_dg_kj_per_x REAL,    -- exchange dG per mole of anion at T (negative: the liquid reduces the ceramic)
    janaf_verdict TEXT,
    verdict TEXT NOT NULL,
    evidence TEXT NOT NULL,
    note TEXT,
    computed_at TEXT NOT NULL,
    PRIMARY KEY (ceramic, liquid, T_K)
);
"""
MARGIN_KJ = 40.0
MP_REACT, MP_RESIST = -0.06, -0.02
ANIONS = ("O", "N", "C", "B", "F", "Si")
# Liquid-metal compounds tried in the JANAF exchange check, by anion (condensed phases JANAF tabulates).
JANAF_PRODUCTS = {
    "Al": {"O": "Al2O3", "N": "AlN", "C": "Al4C3", "F": "AlF3"},
    "Ca": {"O": "CaO", "F": "CaF2"},
    "Mg": {"O": "MgO", "F": "MgF2"},
    "Li": {"O": "Li2O", "F": "LiF"},
    "Na": {"F": "NaF"},
    "Be": {"O": "BeO"},
    "Ti": {"O": "TiO2", "N": "TiN", "C": "TiC", "B": "TiB2"},
    "Zr": {"O": "ZrO2", "N": "ZrN", "C": "ZrC", "B": "ZrB2"},
    "Si": {"O": "SiO2", "N": "Si3N4", "C": "SiC"},
}


def _elements(formula: str) -> list[str]:
    from .chem import parse_formula
    return sorted(parse_formula(formula))


def ensure_mp(con, elements) -> None:
    systems = ["-".join(c) for n in range(2, len(elements) + 1) for c in itertools.combinations(sorted(elements), n)]
    MP.ingest(con, systems)


def phase_diagram(con, elements):
    from pymatgen.analysis.phase_diagram import PDEntry, PhaseDiagram
    from pymatgen.core import Composition, Element
    entries = [PDEntry(Composition(el), 0.0) for el in elements]
    systems = ["-".join(c) for n in range(2, len(elements) + 1) for c in itertools.combinations(sorted(elements), n)]
    q = "SELECT formula, e_form_ev_atom FROM mp_entry WHERE chemsys IN (%s) AND e_form_ev_atom IS NOT NULL" % ",".join("?" * len(systems))
    for formula, e in con.execute(q, systems):
        c = Composition(formula)
        entries.append(PDEntry(c, e * c.num_atoms))
    return PhaseDiagram(entries)


def mp_reaction(con, ceramic: str, liquid: str) -> dict:
    from pymatgen.analysis.interface_reactions import InterfacialReactivity
    from pymatgen.core import Composition
    els = sorted(set(_elements(ceramic)) | {liquid})
    ensure_mp(con, els)
    pd = phase_diagram(con, els)
    ir = InterfacialReactivity(Composition(ceramic), Composition(liquid), pd, norm=True, use_hull_energy=True)
    best = min(ir.get_kinks(), key=lambda k: k[2])
    _, x, e, rxn, _ = best
    products = [str(c.reduced_formula) for c in rxn.products] if e < 0 else []
    return {"e_rxn": float(e), "x": float(x), "products": products}


def janaf_exchange(con, ceramic: str, liquid: str, T: float) -> tuple[str | None, float | None]:
    """dG (kJ per mole of anion) for ceramic + liquid -> liquid compound + metal, at T; (None, None) if not tabulated."""
    from . import thermo
    from .chem import parse_formula
    comp = parse_formula(ceramic)
    anions = [a for a in comp if a in ANIONS]
    if len(anions) != 1 or liquid not in JANAF_PRODUCTS:
        return None, None
    X = anions[0]
    prod = JANAF_PRODUCTS[liquid].get(X)
    if prod is None:
        return None, None
    def g(f):
        sid = thermo.find_species(con, f, "cr") or thermo.find_species(con, f, "cr,l")
        return thermo.interp(con, sid, "dfG", T) if sid else None
    gc, gp = g(ceramic), g(prod)
    if gc is None or gp is None:
        return prod, None
    return prod, gp / parse_formula(prod)[X] - gc / comp[X]


def verdict_mp(e):
    return "reacts" if e < MP_REACT else "resists" if e > MP_RESIST else "marginal"


def verdict_janaf(dg):
    return "reacts" if dg < -MARGIN_KJ else "resists" if dg > MARGIN_KJ else "marginal"


def screen(con: sqlite3.Connection, ceramics: list[str], liquids: list[str], temperatures: list[float]) -> int:
    con.executescript(SCHEMA)
    n = 0
    for cer in ceramics:
        for liq in liquids:
            if liq in _elements(cer):
                continue
            try:
                m = mp_reaction(con, cer, liq)
            except Exception as exc:  # noqa: BLE001
                m = {"e_rxn": None, "x": None, "products": [], "error": f"{type(exc).__name__}: {exc}"}
            for T in temperatures:
                prod, dg = janaf_exchange(con, cer, liq, T)
                vm = verdict_mp(m["e_rxn"]) if m["e_rxn"] is not None else None
                vj = verdict_janaf(dg) if dg is not None else None
                note = m.get("error", "")
                metals = [e for e in _elements(cer) if e not in ANIONS]
                via_intermetallic = vm == "reacts" and any(
                    liq in _elements(p) and any(mm in _elements(p) for mm in metals) and not any(a in _elements(p) for a in ANIONS)
                    for p in m["products"])
                if via_intermetallic and vj in ("resists", "marginal"):
                    verdict, evidence = "reacts", "E4 (MP: driven by an intermetallic of the released metal, which the JANAF exchange omits)"
                elif vj and vm and {vj, vm} == {"reacts", "resists"}:
                    verdict, evidence = "conflict", "E3 vs E4"
                    note = (note + " JANAF and MP disagree").strip()
                elif vj:
                    verdict, evidence = vj, "E3 (JANAF exchange at T)"
                elif vm:
                    verdict, evidence = vm, "E4 (MP hull, 0 K)"
                else:
                    verdict, evidence = "unknown", "-"
                con.execute("INSERT OR REPLACE INTO ceramic_reaction VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (cer, liq, T, m["e_rxn"], m["x"], json.dumps(m["products"]), vm, prod, dg, vj, verdict,
                             evidence, note, utcnow()))
                n += 1
            con.commit()
    return n


# Handbook melting or decomposition temperatures, K (APPROX; shown with "~" where JANAF has no melting row).
TMELT_APPROX = {"Y2O3": 2700, "ThO2": 3640, "CaO": 2890, "HfO2": 3030, "ZrO2": 2990, "MgO": 3100, "BeO": 2780,
                "UO2": 3120, "Al2O3": 2345, "SiO2": 1996, "AlN": 3070, "ZrN": 3230, "TiN": 3220, "HfN": 3580,
                "UN": 3120, "BN": 3240, "Si3N4": 2170, "TiB2": 3500, "ZrB2": 3520, "HfB2": 3650, "TiC": 3340,
                "ZrC": 3690, "HfC": 4200, "NbC": 3880, "TaC": 4150, "WC": 3060, "SiC": 3000, "UC": 2780,
                "CaF2": 1691, "MgF2": 1536, "LiF": 1121}

SYMBOL = {"resists": "●", "marginal": "○", "reacts": "✗", "conflict": "?", "unknown": "·"}


def page(con: sqlite3.Connection, cfg: dict) -> str | None:
    try:
        rows = con.execute("SELECT * FROM ceramic_reaction").fetchall()
    except sqlite3.OperationalError:
        return None
    if not rows:
        return None
    cols = [d[0] for d in con.execute("SELECT * FROM ceramic_reaction LIMIT 1").description]
    data = {(r[0], r[1], r[2]): dict(zip(cols, r)) for r in rows}
    cers = [c for c in cfg["ceramics"] if any(k[0] == c for k in data)]
    liqs = cfg["liquids"]
    L = ["<!-- Generated by `htfbr-data docs` from table ceramic_reaction (computed by `htfbr-data ceramics`, nuc environment); do not edit. "
         "Ceramics, liquids and temperatures: config/targets.yaml `compat`. -->", "",
         "# Ceramic compatibility with liquid metals (heuristic screen)", "",
         "Does a **ceramic** (row) survive contact with a **liquid metal** (column)? Two estimates per pair "
         "([method](../framework/materials-selection.md#chemical-stability-and-how-we-screen-it)):", "",
         "- **NIST-JANAF exchange at temperature** *(E3)*: ΔG per mole of anion for ceramic + liquid → liquid's compound + "
         "released metal, against the ±40 kJ margin of rule R1. Used where JANAF has both compounds. It ignores the released "
         "metal dissolving in the liquid, so it can miss a reaction but not invent one.",
         "- **Materials Project convex hull** *(E4, 0 K)*: the most negative interfacial reaction energy over all mixing ratios, "
         "from the full phase diagram of the pair's elements, ternary compounds included. Reacts below −0.06 eV/atom, "
         "resists above −0.02.", "",
         "The JANAF verdict is used where it exists. **Legend:** ● resists · ○ marginal · ✗ reacts · ? the two methods disagree · "
         "· no data. Borides assume B-11-enriched boron (natural boron is a neutron poison). Melting points: JANAF *(db)*, or "
         "handbook values marked ~ *(approx.)*, some of them decomposition temperatures (nitrides, SiC). Metal absorption: "
         "natural-element non-fission absorption, U-235 fission-spectrum average *(db)*.", ""]
    from . import thermo
    from .chem import Z_OF, parse_formula

    def tmelt(c):
        try:
            t, how = thermo.melting_point_K(con, c)
        except Exception:  # noqa: BLE001
            return "—"
        if t:
            return f"{t:.0f}"
        return f"~{TMELT_APPROX[c]}" if c in TMELT_APPROX else "—"

    def absorb(c):
        out = []
        for el in parse_formula(c):
            if el in ANIONS or el == "B":
                continue
            r = con.execute("SELECT value_b FROM v_xs_natural WHERE z=? AND mt=101 AND weighting_id='watt_u235'", (Z_OF[el],)).fetchone()
            if r:
                out.append(f"{el} {1e3 * r[0]:.0f}")
        return ", ".join(out) or "—"
    for T in cfg["temperatures_K"]:
        L += [f"## At {T:.0f} K ({T - 273.15:.0f} °C)", "",
              "| Ceramic ↓ / liquid → | Melts (K) | Metal absorption (mb) | " + " | ".join(liqs) + " |",
              "| --- | --- | --- | " + " | ".join("---" for _ in liqs) + " |"]
        for c in cers:
            cells = []
            for l in liqs:
                r = data.get((c, l, T))
                cells.append("—" if r is None else SYMBOL[r["verdict"]])
            L.append(f"| {c} | {tmelt(c)} | {absorb(c)} | " + " | ".join(cells) + " |")
        L.append("")
    # ceramics that survive both the fuel and the coolant
    Tm = cfg["temperatures_K"][-1]
    both = [c for c in cers if all(data.get((c, l, Tm), {}).get("verdict") == "resists" for l in ("U", "Pu", "Al"))]
    solid = [c for c in both if TMELT_APPROX.get(c, 0) > Tm + 300]
    L += [f"**Resist liquid U, Pu and Al at {Tm:.0f} K:** " + (", ".join(both) or "none") + ". Of these, solid with "
          f"≥ 300 K margin at {Tm:.0f} K: **" + (", ".join(solid) or "none") + "**. Then check neutron absorption "
          "(Hf is a strong absorber; Be and C moderate) and kinetics.", ""]
    T0 = cfg["temperatures_K"][-1]
    L += [f"## Details at {T0:.0f} K: ceramics in contact with the fuel and the coolant", "",
          "| Ceramic | Liquid | Verdict | JANAF ΔG (kJ/mol anion) | MP reaction energy (eV/atom) | MP products | Evidence |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for c in cers:
        for l in ("U", "Pu", "Al", "Ca"):
            r = data.get((c, l, T0))
            if r is None:
                continue
            dg = f"{r['janaf_dg_kj_per_x']:+.0f} (→ {r['janaf_product']})" if r["janaf_dg_kj_per_x"] is not None else "—"
            e = f"{r['mp_e_rxn_ev_atom']:+.3f}" if r["mp_e_rxn_ev_atom"] is not None else "—"
            prods = ", ".join(json.loads(r["mp_products"])) or "none"
            L.append(f"| {c} | {l} | {SYMBOL[r['verdict']]} {r['verdict']} | {dg} | {e} | {prods} | {r['evidence']} |")
    L += ["", "Thermodynamics says whether a reaction can happen, not how fast; a ● ceramic can still dissolve slowly (the "
          "Al-facing barriers do, above ~1,770–1,950 K: [aluminium study](../studies/aluminium-coolant.md)). Materials Project "
          "energies are 0 K DFT with ±0.03–0.05 eV/atom typical error; actinide compounds (GGA+U) are less certain.", ""]
    return "\n".join(L)
