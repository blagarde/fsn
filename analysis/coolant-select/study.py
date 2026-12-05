"""Coolant down-select: Al, Pb, Li-7, Ca, Na (reference) and He (7 MPa) on one reference core.

Reference core: (U,Pu)N pins, fuel radius 3 mm, 0.5 mm Mo cladding, fuel fraction 0.40, Mo reflector
30 cm, 1,000 MWth, sized by the core-thermal model's design mode (core.solve_for_power: heat-path limit,
then critical Pu fraction). Two coolant bands: 1,200 -> 1,500 K and 1,500 -> 1,800 K.

Per coolant and band:
  thermal   core volume, power density and its limit, coolant flow and velocity, core pressure drop and
            pumping power, peak fuel temperature, pressure needed to keep the coolant liquid (db vapour pressure)
  neutronics (one-group, this script) Pu fraction, conversion ratio, Doppler, coolant density coefficient,
            full coolant void; OpenMC infinite-medium nominal / voided check in neutronics.py
  chemistry  wall metals and ceramics that survive the coolant at the outlet temperature, and what the coolant
            does to liquid U and Pu after a breach (docs/data/*compatibility*.md screens, E3-E4)
Writes results/study.json. Run: /opt/mamba/envs/nuc/bin/python study.py [UN|UPu]
"""
import dataclasses
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "analysis" / "core-thermal"))
import cases as CS  # noqa: E402
import core  # noqa: E402

from htfbr_data import compat, db, thermo  # noqa: E402
from htfbr_data.miedema import Miedema  # noqa: E402

COOLANTS = {  # key in props.coolants(): (screen element, max velocity m/s)
    "Al": ("Al", 6.0), "Pb": ("Pb", 3.0), "Li7": ("Li", 10.0), "Ca": ("Ca", 6.0), "Na": ("Na", 8.0), "He70": (None, 60.0),
}
FUELS = {
    # (U,Pu)N pins: 3 mm fuel radius, 0.5 mm Mo cladding; cap ~3 MW/m2 peak at the cladding
    "UN": {"bands": [(1200.0, 1500.0), (1500.0, 1800.0)], "q3_cap": 350.0,
           "spec": dict(fuel="UPuN", shape="cylinder", a_mm=3.0, wall_mm=0.5, wall="Mo", f_fuel=0.40, h_gap=None,
                        nu_fuel=1.0, T_fuel_limit=2200.0)},
    # liquid U-Pu in 10 mm-radius W tubes (R/A-family style), convecting (Nu 10); bands kept above the U-Pu solidus
    # (~1,350-1,400 K) so no fuel freezes on the wall; cap rescaled to the same ~3 MW/m2 peak wall flux
    "UPu": {"bands": [(1400.0, 1700.0), (1500.0, 1800.0)], "q3_cap": 135.0,
            "spec": dict(fuel="UPu_liquid", shape="cylinder", a_mm=10.0, wall_mm=1.5, wall="W", f_fuel=0.45, h_gap=None,
                         nu_fuel=10.0, T_fuel_limit=2373.0)},
}
FUEL = sys.argv[1] if len(sys.argv) > 1 else "UN"
BANDS = FUELS[FUEL]["bands"]
Q3_CAP = FUELS[FUEL]["q3_cap"]
WALL_METALS = ["W", "Re", "Mo", "Ta", "Nb", "V", "Cr", "Ti", "Zr", "Hf", "Fe", "Ni"]


def chemistry(con, m, el, T):
    if el is None:
        return {"metals_ok": WALL_METALS, "ceramics_ok": "all (inert gas)", "with_U": "inert", "with_Pu": "inert"}
    ok = [s for s in WALL_METALS if s != el and compat.classify(m, con, s, el, T)["class"] in ("resists", "slight")]
    Tq = 2000.0 if T > 1650 else 1500.0
    cer = [r[0] for r in con.execute("SELECT ceramic FROM ceramic_reaction WHERE liquid=? AND T_K=? AND verdict='resists'", (el, Tq))]
    def fuel(f):
        from htfbr_data.ingest.mp import stable_compounds
        mp = stable_compounds(con, (el, f)) or []
        if mp:
            return "compounds (" + ", ".join(c["formula"] for c in mp[:2]) + ")"
        tc = m.consolute_T(el, f)
        h, _ = m.dH_min(el, f)
        if h <= compat.DH_REACT:
            return f"compounds likely (Miedema {h:.0f} kJ/mol)"
        return f"immiscible below {tc:.0f} K" if tc > 0 else "miscible"
    return {"metals_ok": ok, "ceramics_ok": cer, "with_U": fuel("U"), "with_Pu": fuel("Pu")}


def pressure_bar(con, el, T):
    if el is None:
        return 70.0
    p, _ = thermo.vapor_pressure_bar(con, el, T)
    return p


def main():
    con = db.connect()
    m = Miedema(con)
    base = dataclasses.replace(CS.CASES["UN-Pb"], reflector=("Mo", 10.0, 30.0), **FUELS[FUEL]["spec"])
    res = []
    for key, (el, vmax) in COOLANTS.items():
        for T_in, T_out in BANDS:
            spec = dataclasses.replace(base, name=f"{key} {T_in:.0f}-{T_out:.0f}", coolant=key, T_in=T_in, T_out=T_out, v_max=vmax)
            try:
                # equal footing: cap the core-average power density so the peak wall heat flux stays near 3 MW/m2
                # (cladding and Al-side ceramic barrier limit); otherwise the coolant velocity cap decides
                st = core.solve_for_power(dataclasses.replace(spec, q3_cap_MW_m3=Q3_CAP), 1000.0)
            except Exception as exc:  # noqa: BLE001
                res.append({"coolant": key, "T_in": T_in, "T_out": T_out, "error": f"{type(exc).__name__}: {exc}"})
                continue
            row = {"coolant": key, "T_in": T_in, "T_out": T_out, "pu": st.pu, "V_m3": st.V_m3, "fissile_t": st.fissile_kg / 1e3,
                   "q3_MW_m3": st.q3_max_MW_m3, "limit": st.limit, "T_fuel_max_K": st.T_fuel_max_K,
                   "m_dot_kg_s": st.m_dot_kg_s, "vol_flow_m3_s": st.vol_flow_m3_s, "v_m_s": st.velocity_m_s,
                   "dp_bar": st.dp_core_bar, "pumping_pct": 100 * st.pumping_core_MW / st.P_MW, "cr": st.cr_core,
                   "q2_wall_peak_MW_m2": st.q2_wall_max_MW_m2, "R_cm": st.R_m * 100, "H_cm": st.H_m * 100,
                   "T_fuel_avg_K": st.T_fuel_avg_K,
                   "doppler_pcm": st.doppler_K_D_pcm, "coolant_density_pcm_K": st.coolant_density_pcm_per_K,
                   "void_pcm_onegroup": st.coolant_void_pcm, "beta_pcm": st.beta_eff * 1e5,
                   "p_vapour_bar_at_outlet": pressure_bar(con, el, T_out),
                   "absorption_mb": compat.absorption_mb(con, el) if el else 0.0,
                   "chemistry": chemistry(con, m, el, T_out)}
            res.append(row)
            print(f"{key:5s} {T_in:.0f}-{T_out:.0f}: V {st.V_m3:.1f} m3, q3 {st.q3_max_MW_m3:.0f} MW/m3 ({st.limit}), Pu {st.pu:.3f}, "
                  f"pump {row['pumping_pct']:.2f} %, p_vap {row['p_vapour_bar_at_outlet']:.2g} bar, void {st.coolant_void_pcm:.0f} pcm, "
                  f"metals {row['chemistry']['metals_ok']}", flush=True)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / ("study.json" if FUEL == "UN" else f"study_{FUEL}.json")).write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
