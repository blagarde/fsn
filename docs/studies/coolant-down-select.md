# Study: coolant down-select (Al, Pb, Li-7, Ca, Na, He)

**Status:** first comparison (2026-12-05), with nitride pins and with liquid U–Pu fuel. Should aluminium remain the reference coolant, given the [compatibility screens](../data/compatibility-matrix.md)? Code: [`analysis/coolant-select/`](../../analysis/coolant-select/) (`study.py` thermal and chemistry, `neutronics.py` OpenMC void worth). Proposed outcome: [D-0008](../decisions/D-0008-coolant-down-select.md) (awaiting approval).

## Basis

- **Reference core:** (U,Pu)N pins (fuel radius 3 mm, 0.5 mm Mo cladding, fuel fraction 0.40), Mo reflector 30 cm, 1,000 MWth.
- **Sizing:** design mode of the [core-thermal model](core-thermal.md): sized at the heat-path limit, then given its critical Pu fraction.
- **Equal footing:** core-average power density is capped at 350 MW/m³, about 2.4–2.6 MW/m² peak at the cladding and below the ~4 MW/m² Al-side ceramic barrier limit. Coolant velocity is capped per coolant: Pb 3, Al and Ca 6, Na 8, Li 10, He 60 m/s.
- **Two coolant bands:** 1,200 → 1,500 K and 1,500 → 1,800 K.
- **Properties:** heat capacity and boiling or vapour data are *(db)* (JANAF). Density, viscosity and conductivity are handbook correlations *(approx.)*, sparse for Ca ([Q-050](../open-questions.md)).

## Results

At the 1,500 → 1,800 K band:

| | Al | Pb | Li-7 | Ca | Na | He 7 MPa |
| --- | --- | --- | --- | --- | --- | --- |
| Pressure to stay liquid at 1,800 K *(db)* | 0.001 bar | 0.28 bar | 3.0 bar | 1.2 bar | **33 bar** | 70 bar (gas) |
| Core volume / Pu fraction / fissile | 2.9 m³ / 15% / 1.6 t | 6.9 m³ / 12.5% / 3.2 t | 2.9 m³ / 15.5% / 1.6 t | 2.9 m³ / 14.6% / 1.5 t | 2.9 m³ / 14.5% / 1.5 t | **115 m³** / 10.8% / **45 t** |
| What limits power density | cap | velocity (3 m/s) | cap | cap | cap | velocity, pumping |
| Coolant flow, core pumping | 2,830 kg/s, 0.01% | 23,900 kg/s, 0.06% | 810 kg/s, ~0% | 3,820 kg/s, 0.04% | 2,320 kg/s, 0.02% | 640 kg/s, **3.5%** |
| Coolant void worth, OpenMC (finite core) | **+6,240 pcm** | +3,020 | **+6,280** | +2,770 | +2,730 | +340 |
| Coolant share of absorptions, OpenMC | 0.5% | 0.9% | 0.03% | **2.8%** (Ca 147 mb) | 0.1% | 0 |
| Conversion ratio, core only (one-group) | 1.04 | 1.23 | 1.02 | 1.04 | 1.07 | 1.42 |
| Wall metals that survive it at 1,800 K (E4) | **none** | W, Re, Mo | 11 (W, Mo, Nb, Ta, V, Cr, Ti, Zr, Hf, Fe, Re) | 10 (W, Mo, Nb, Ta, Re …) | 12 | all |
| Ceramics that resist it at 2,000 K (E3–E4) | 9 | 31 (all) | 21 | 16 | 28 | all |
| If it meets liquid U and Pu (breach) | **compounds** (UAl2, PuAl2) | **compounds** (PuPb3; U–Pb flagged) | immiscible | immiscible | immiscible | inert |
| Other | Al-side ceramic barriers dissolve above ~1,770–1,950 K | Heavy; Bi impurity → Po-210 | Li-7 enrichment; tritium | Reduces many oxides; sparse data | Boils: out above ~1,500 K ([D-0001](../decisions/D-0001-no-sodium-branch.md)) | Huge core, pumping |

At 1,200 → 1,500 K the ranking is the same. Na still needs 9 bar, and Li 0.45 bar.

**Correction to earlier numbers:**
- **The one-group model gets coolant void worth wrong** for these cores: −1,790 pcm for Pb where OpenMC finds +3,020, and +2,310 for Al against +6,240.
- **What changes:** the void figures in the [core-thermal study](core-thermal.md) (for example "UN / Pb −1,310 pcm") are superseded. Void worths must come from transport ([Q-064](../open-questions.md)).
- **Every liquid-metal coolant has a positive void worth** in a compact fast core of this kind. Only gas is near zero.

## Rerun with liquid U–Pu fuel (R- and A-family style)

The same comparison with the fuel the affected designs actually use (`python study.py UPu`, `python neutronics.py UPu`):
- **Pins:** liquid U–Pu (Pu fraction set by criticality) in W tubes of 10 mm fuel radius with a 1.5 mm wall, fuel fraction 0.45, convecting fuel (Nu 10).
- **Fuel limit:** 2,373 K.
- **Equal footing:** power density capped at 135 MW/m³, about 3 MW/m² peak at the tube wall.
- **Coolant band:** 1,400 → 1,700 K, kept above the U–Pu solidus so no fuel freezes on the wall. The 1,500 → 1,800 K band gives the same picture.

| | Al | Pb | Li-7 | Ca | Na | He 7 MPa |
| --- | --- | --- | --- | --- | --- | --- |
| Core volume / Pu fraction / fissile | 7.4 m³ / 10.8% / 4.1 t | 8.3 m³ / 9.0% / 3.9 t | 7.4 m³ / 11.2% / 4.3 t | 7.4 m³ / 9.4% / 3.6 t | 7.4 m³ / 10.2% / 3.9 t | 119 m³ / 7.4% / 46 t |
| Coolant void worth, OpenMC (finite core) | **+7,280 pcm** | **+2,610** | **+7,150** | +2,930 | +3,210 | +310 |
| Coolant share of absorptions, OpenMC | 0.4% | 0.6% | 0.02% | 1.9% | 0.1% | 0 |
| Conversion ratio, core only (one-group) | 1.31 | **1.42** | 1.29 | 1.34 | 1.34 | 1.66 |
| Peak fuel / peak wall flux | 1,775 K / 3.3 MW/m² | 1,800 K / 2.9 | 1,773 K / 3.1 | 1,790 K / 3.0 | 1,796 K / 3.1 | 1,729 K / 0.2 |
| Core pumping | ~0% | 0.02% | ~0% | 0.01% | ~0% | 1.1% |

OpenMC k_eff of these model-sized cores is 0.95–1.04, the usual ±5,000 pcm of the one-group sizing.

**What changes with liquid fuel:**
- **Lead's core-size penalty mostly disappears** (8.3 against 7.4 m³). The wider tubes make the power-density cap, not lead's 3 m/s velocity limit, the binding constraint.
- **Lead keeps the lowest void worth of the liquids (+2,600 pcm) and the best breeding (CR 1.42).**
- **Calcium is a close second** (void +2,900, CR 1.34), with a 1.9% absorption share.
- **Aluminium and lithium-7 have void worths 2.5–3× larger** (+7,200 pcm).
- The ranking is the same as with nitride pins, so the proposed [D-0008](../decisions/D-0008-coolant-down-select.md) holds for the designs it would affect, and somewhat more strongly.

## Reading

1. **Aluminium's one strength is unique: it is liquid at 1,800 K with no pressure.** Lead is the only other low-absorption liquid metal that comes close (0.28 bar). But no metal wall survives aluminium, so every wetted surface must be TiB2, ZrB2, TiC or AlN, and those dissolve above ~1,770–1,950 K. Aluminium also forms compounds with the fuel if a wall breaks, and has the largest void worth with Li-7.
2. **Lead is the best all-round high-temperature coolant on these criteria:**
   - **Pressure:** essentially none (0.28 bar at 1,800 K).
   - **Walls:** W, Mo or Re without a ceramic barrier, and every ceramic screened.
   - **Breeding:** the highest of the liquids (CR 1.23), from a harder spectrum and larger core.
   - **Void worth:** moderate, +3,000 pcm.
   - **The price:** a larger core (6.9 m³ at 3 m/s) with twice the fissile inventory, a heavy coolant, and reaction with the fuel on contact. Lead suits designs where a wall always separates fuel and coolant: R2, X1.
3. **Calcium and lithium-7 are the coolants that tolerate meeting the fuel.** Both are immiscible with liquid U and Pu, and both suit many refractory metals.
   - **Calcium:** needs only 1.2 bar at 1,800 K and has half Li-7's void worth. But it absorbs 2.8% of neutrons (a breeding penalty), reduces many oxides, and its properties are poorly known.
   - **Lithium-7:** absorbs almost nothing. But it needs 3 bar at 1,800 K, has the largest void worth (+6,300 pcm), needs isotope enrichment and produces tritium.
   - **The best use for either:** where fuel contact is designed in, as a direct-contact carrier ([X3](../designs/X3.md)) or as the boiling cap of the [pressure cooker](boiling-pressure-cooker.md).
4. **Sodium is out above ~1,500 K** (9–33 bar), which confirms D-0001.
5. **Helium removes chemistry and void worth but needs ~40× the core volume** and 3.5% pumping power in a pin core. Its natural home is radiative coupling, where the coolant never touches the fuel and the core is large anyway ([R3](../designs/R3.md)).

## Proposed decision

See [D-0008](../decisions/D-0008-coolant-down-select.md):
- **lead** as the reference liquid coolant above 1,500 K, with W, Mo or Re walls and fuel always behind a wall;
- **calcium** (with Li-7 as the alternate) wherever the coolant may meet the fuel;
- **aluminium** demoted to conditional, pending the ceramic dissolution tests ([Q-030](../open-questions.md), [Q-036](../open-questions.md));
- **helium** kept for the radiative family.

## Limits

- One reference geometry. Void worths and breeding depend strongly on core size and shape; the Pb core is larger because of its velocity cap.
- Homogenised OpenMC cores, with no blanket and no burnup.
- Chemistry verdicts are E3–E4 screens; kinetics and mass transfer in a hot loop are not assessed.
- Liquid-metal transport properties are approximate *(approx.)*, especially Ca.
