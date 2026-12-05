"""OpenMC check of coolant void worth on the down-select cores (study.py results, 1,200 -> 1,500 K band).

Homogenised core (core-thermal region: fuel, Mo cladding, coolant) in a cylinder of the design-mode size,
30 cm Mo reflector, at the design-mode Pu fraction; k_eff nominal and with the coolant removed (density x 1e-6).
Also the coolant's share of all absorptions (nominal). Writes results/void_openmc.json.
"""
import dataclasses, json, os, sys, tempfile
from pathlib import Path
import openmc
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "analysis" / "core-thermal"))
import cases as CS, core  # noqa: E401,E402
import neutronics as N  # noqa: E402

XS = ROOT / "data" / "openmc" / "cross_sections.xml"
import importlib.util as _u
_spec = _u.spec_from_file_location("cs_study", HERE / "study.py"); _st = _u.module_from_spec(_spec)
FUEL = sys.argv[1] if len(sys.argv) > 1 else "UN"
sys.argv = [sys.argv[0], FUEL]
_spec.loader.exec_module(_st)
SUFFIX = "" if FUEL == "UN" else f"_{FUEL}"
T_OUT0 = _st.FUELS[FUEL]["bands"][0][1]
rows = [r for r in json.loads((HERE / "results" / f"study{SUFFIX}.json").read_text()) if r.get("T_out") == T_OUT0 and "pu" in r]

def keff(spec, row, cool_df):
    T_c = 0.5 * (row["T_in"] + row["T_out"])
    reg = core.region(spec, row["T_fuel_avg_K"], T_c, cool_density_factor=cool_df)
    mix = openmc.Material.mix_materials([m for _, m, _, _ in reg.parts], [f for _, _, f, _ in reg.parts], "vo")
    mix.temperature = max(1350.0, min(2100.0, row['T_fuel_avg_K']))
    coolant_nucs = set(reg.parts[1][1].get_nuclide_atom_densities()) if len(reg.parts) > 1 else set()
    refl = N.element_material("Mo", 10.0); refl.temperature = 1350.0
    R, H, t = row["R_cm"], row["H_cm"], 30.0
    c0, z0, z1 = openmc.ZCylinder(r=R), openmc.ZPlane(-H/2), openmc.ZPlane(H/2)
    c1 = openmc.ZCylinder(r=R + t, boundary_type="vacuum"); zb = openmc.ZPlane(-H/2 - t, boundary_type="vacuum"); zt = openmc.ZPlane(H/2 + t, boundary_type="vacuum")
    core_r = -c0 & +z0 & -z1
    geom = openmc.Geometry([openmc.Cell(fill=mix, region=core_r), openmc.Cell(fill=refl, region=(-c1 & +zb & -zt) & ~core_r)])
    st = openmc.Settings(); st.particles, st.batches, st.inactive = 20000, 60, 20
    st.source = openmc.IndependentSource(space=openmc.stats.Box((-R/2, -R/2, -H/4), (R/2, R/2, H/4)))
    st.temperature = {"method": "interpolation", "default": 1350.0}; st.output = {"tallies": False, "summary": False}
    tal = openmc.Tally(name="abs"); tal.filters = [openmc.CellFilter([geom.root_universe.cells[min(geom.root_universe.cells)]])]
    tal.nuclides = sorted(mix.get_nuclide_atom_densities()); tal.scores = ["absorption"]
    model = openmc.Model(geom, openmc.Materials([mix, refl]), st, tallies=openmc.Tallies([tal]))
    model.materials.cross_sections = str(XS)
    with tempfile.TemporaryDirectory() as tmp:
        cwd = os.getcwd(); os.chdir(tmp)
        try:
            with openmc.StatePoint(model.run(threads=int(os.environ.get("OMP_THREADS", "4")), output=False)) as f:
                k = f.keff; t_ = f.get_tally(name="abs")
                tot = float(t_.mean.sum())
                share = sum(float(t_.get_values(nuclides=[n]).ravel()[0]) for n in coolant_nucs if n in tal.nuclides) / tot if tot else 0
                return float(k.nominal_value), float(k.std_dev), share
        finally:
            os.chdir(cwd)

out = {}
base = dataclasses.replace(CS.CASES["UN-Pb"], reflector=("Mo", 10.0, 30.0), **_st.FUELS[FUEL]["spec"])
for row in rows:
    spec = dataclasses.replace(base, coolant=row["coolant"], T_in=row["T_in"], T_out=row["T_out"], pu=row["pu"])
    k0, s0, share = keff(spec, row, 1.0)
    k1, s1, _ = keff(spec, row, 1e-6)
    w = 1e5 * (1 / k0 - 1 / k1)
    out[row["coolant"]] = {"k_nominal": k0, "k_voided": k1, "void_worth_pcm": w, "sd_pcm": 1e5 * (s0**2 + s1**2) ** 0.5,
                           "coolant_absorption_share": share, "R_cm": row["R_cm"], "H_cm": row["H_cm"], "pu": row["pu"]}
    print(row["coolant"], out[row["coolant"]], flush=True)
    (HERE / "results" / f"void_openmc{SUFFIX}.json").write_text(json.dumps(out, indent=1))
