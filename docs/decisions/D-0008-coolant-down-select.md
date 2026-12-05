# D-0008: Coolant down-select: lead as reference above 1,500 K; aluminium conditional

- **Date:** 2026-12-05
- **Status:** proposed (awaiting approval by the project lead)
- **Affects:** [A1](../designs/A1.md), [A2](../designs/A2.md), [A3](../designs/A3.md), [R1](../designs/R1.md), [R2](../designs/R2.md), [R3](../designs/R3.md), [X1](../designs/X1.md)–[X3](../designs/X3.md), [pressure cooker](../studies/boiling-pressure-cooker.md); [coolant down-select study](../studies/coolant-down-select.md)

## Context

The [metal](../data/compatibility-matrix.md) and [ceramic](../data/ceramic-compatibility.md) compatibility screens found two things:
- **Liquid aluminium forms compounds with every candidate wall metal**, so only TiB2, ZrB2, TiC and AlN can face it, and those dissolve above ~1,770–1,950 K.
- **Aluminium also forms compounds with liquid U and Pu.**

The [down-select study](../studies/coolant-down-select.md) compared Al, Pb, Li-7, Ca, Na and He on one reference 1 GWth core for pressure, core size, pumping, OpenMC void worth, absorption, breeding and surviving wall materials.

## Decision (proposed)

1. **Lead is the reference liquid coolant for outlets above ~1,500 K.** It is used with W, Mo or Re walls, and the fuel always sits behind a wall.
2. **Calcium is the coolant or carrier wherever it may meet the fuel**: direct contact, boiling caps, breach tolerance. Lithium-7 is the alternate.
3. **Aluminium becomes conditional.** It is retained only if TiB2, ZrB2 or TiC show acceptable dissolution rates in flowing Al at the target temperature ([Q-030](../open-questions.md), [Q-036](../open-questions.md)).
4. **Helium stays the coolant of the radiatively coupled family.**
5. **Sodium remains out** ([D-0001](D-0001-no-sodium-branch.md)).

## Consequences

- **R2 (Pb in Mo panels) would replace R1 (Al in AlN panels) as the R-family reference.** A2 and A1 become conditional designs, and the A family is kept as the "if the ceramics hold" branch.
- **Pb cores are larger at a 3 m/s velocity cap with nitride pins** (6.9 against 2.9 m³ at 1 GWth, about twice the fissile inventory). With liquid U–Pu in 10 mm tubes the penalty mostly disappears (8.3 against 7.4 m³, 3.9 t fissile, the same as the others). In both cases Pb breeds best and has the lowest void worth among the liquid metals (OpenMC: +2,600 to +3,000 pcm, against +7,200 for Al and Li-7 with liquid fuel).
- **Void worth is positive for every liquid-metal coolant** (+2,700 to +6,300 pcm), so all liquid-cooled designs need a void-prevention argument or a leakier geometry ([Q-064](../open-questions.md)).
- **What would make us revisit:** ceramic dissolution tests passing at 1,900 K or above (which revives Al); evidence that W, Mo or Re mass transfer in Pb above 1,600 K is fast; better Ca property data; the U–Pb conflict being resolved.
