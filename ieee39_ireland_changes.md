# `ieee39_ireland.xlsx`: IEEE 39-bus case calibrated to the Irish (All-Island) power system

`ieee39_ireland.xlsx` is a copy of ANDES's `ieee39/ieee39_full.xlsx` (ANDES 2.0.0), edited by hand.
The original file inside ANDES is unchanged. The notebook `simulated_dataset.ipynb` loads this copy.

**What was calibrated, and what was not.**
The IEEE 39-bus **network** (buses, lines, transformers) stays as it is: it is a stand-in, not a map of Ireland.
The parts that set RoCoF and nadir are made Irish:

- the nominal frequency
- the size and inertia of the synchronous units
- how much of the demand is met by wind and HVDC imports (which add no inertia)
- the governor settings

For RoCoF over 500 ms these matter much more than the network layout.

---

## Sources

| # | Source | Where |
|---|---|---|
| S1 | Hurtado, Jafarian, Kërçi, Tweed, Val Escudero, Kennedy, Milano, *Stability Assessment of Low-Inertia Power Systems: A System Operator Perspective* (EirGrid + UCD). Data for June 2023 | `../raw_sources/Low Inertia power system stability accessement All-island.pdf` |
| S2 | S. Tweed (EirGrid), *Inertia Management on the Power Systems of Ireland and Northern Ireland*, G-PST Future of Inertia Summit, 11–12 March 2024 | `researched_datasets/ireland_case_sources/EirGrid_GPST_Inertia_Management_2024.pdf` ([online](https://globalpst.org/wp-content/uploads/EIRGRID-G-PST-Inertia-Management-on-the-Power-Systems-of-Ireland-and-Northern-Ireland.pdf)) |
| S3 | EirGrid & SONI, *All-Island Transmission System Performance Report 2024* (April 2025) | `researched_datasets/ireland_case_sources/AllIsland_Transmission_System_Performance_Report_2024.pdf` ([online](https://www.eirgrid.ie/sites/default/files/publications/All-Island-Transmission-System-Performance-Report-2024.pdf)) |
| S4 | EirGrid & SONI, *Operational Constraints Update* v1.82, May 2019 | `researched_datasets/ireland_case_sources/EirGrid_Operational_Constraints_Update_2019.pdf` ([online](https://cms.eirgrid.ie/sites/default/files/publications/OperationalConstraintsUpdateVersion1_82_May_2019.pdf)) |
| S5 | SONI Grid Code, RoCoF modification text (CC5.3.2, CC5.3.3, CC.S1.2.4.2) | `researched_datasets/ireland_case_sources/SONI_RoCoF_Grid_Code_modifications.pdf` ([online](https://www.Soni.Ltd.uk/media/documents/Operations/Grid-Code/RoCoF-Grid-Code-modifications-clean.pdf)) |
| S6 | EirGrid Grid Code modification MPID278, clause CC.7.3.6.1 (reactive power capability) | `researched_datasets/ireland_case_sources/EirGrid_GridCode_MPID278_Reactive_Power_CC7361.pdf` ([online](https://www.eirgrid.ie/sites/default/files/publications/MPID278_Correction_of_Reactive_Power_CC_7_3_6_1.pdf)) |
| S7 | Wikipedia: *List of power stations in the Republic of Ireland* (unit table, 2017 data) and *List of power stations in Northern Ireland* | [RoI](https://en.wikipedia.org/wiki/List_of_power_stations_in_the_Republic_of_Ireland), [NI](https://en.wikipedia.org/wiki/List_of_power_stations_in_Northern_Ireland) |
| S8 | P. Kundur, *Power System Stability and Control*, McGraw-Hill 1994, chapter 4 (typical synchronous machine parameters). It is reference [15] in S1 | textbook |
| S9 | EirGrid Grid Code, Version 12 (issue date 13/03/2023), OC.4.3.4.1.10 *Frequency Sensitive Mode* and Table OC.4.3.4.1.10(a) | [online](https://cms.eirgrid.ie/sites/default/files/publications/GridCode.pdf) |
| S10 | TGOV1 typical values (R 0.05, T1 0.5 s, T2 2.5 s, T3 7.5 s, Dt 0), GridKit model documentation (ORNL), block diagram from PowerWorld | [online](https://gridkit.readthedocs.io/en/latest/GridKit/Model/PhasorDynamics/Governor/Tgov1/README.html) |
| S11 | T. Overbye, ECEN 667 Lecture 13 (Texas A&M, 2021), slide 3: TGOV1 values in a 2015 US Eastern Interconnection model (T1 below 0.5 s, T3 about 7 s on average, T2/T3 about 0.34 on average) | [online](https://overbye.engr.tamu.edu/wp-content/uploads/sites/146/2021/10/ECEN667_2021_Lect13.pdf) |
| S12 | M. Thompson, D. Finney, *Antimotoring Protection With Dependability-Biased Characteristic*, SEL, 13th Int. Conf. on Developments in Power System Protection (DPSP), Edinburgh, 2016: "During a manual shutdown and some abnormal operating condition (non-fault) trips, the generator is often allowed to intentionally motor to avoid overspeed when the generator breaker opens. The reverse power relay is used to confirm that the steam valves are fully closed [...] This process is known as sequential tripping." | [online](https://selinc.com/api/download/113973) |

### Irish facts used

| Fact | Value | Source |
|---|---|---|
| Nominal frequency | 50 Hz | S5 CC5.3.2 |
| RoCoF limit | ±1 Hz/s, measured over a **rolling 500 ms** | S1 Table I and §II-B; S5 CC5.3.3 |
| Minimum inertia (2023) | 23 GW·s = 23,000 MVA·s | S1 Table I; S2 slide 2; S4 §3.4.1 |
| Minimum large synchronous units online | 7 | S1 Table I; S2 slide 2 |
| SNSP limit (2023) | 75% | S1 Table I; S2 slide 2 |
| Largest generator loss | "approx. 450 MW / 4000 MVA.s" | S2 slide 2 |
| Interconnectors (HVDC, no inertia) | Moyle ±500 MW (LCC), EWIC ±500 MW (VSC) | S2 slide 1 |
| Interconnector import limits | EWIC 504 MW, Moyle 442 MW | S4 §3.4.2, §3.4.3 |
| Demand range 2024 | 3,095 MW (min) to 7,148 MW (peak) | S3 §2.1, Table 2 |
| Peak wind 2024 | 4,631 MW | S3 §3.3 |
| Transmission voltages | 400, 220, 110 kV (Ireland); 275, 110 kV (Northern Ireland) | S3 §3.1 |
| Frequency limits for checking | nadir 49.0 Hz, zenith 51.0 Hz; first under-frequency load shedding at 48.85 Hz | S2 slide 2; S3 §4.3.1 |
| Primary reserve (POR) | delivered within 5 s, kept to 15 s; 75% of the largest infeed | S4 §2 |

---

## Every edit

### Edit 1: nominal frequency 60 Hz → 50 Hz

| Sheet | Column | Before | After |
|---|---|---|---|
| GENROU | `fn` | 60 | 50 |
| Line | `fn` | 60 | 50 |
| Shunt | `fn` | 60 | 50 |
| BusFreq | `fn` | 60 | 50 |

**Why:** the Irish system runs at a nominal 50 Hz (S5 CC5.3.2). IEEE 39 is a 60 Hz North American case.
In GENROU, `fn` converts speed into rotor-angle change (2π·fn), so it changes the dynamics.
ANDES also has a system-wide `freq` setting that cannot be stored in the xlsx, so the notebook sets
`ss.config.freq = 50`.

### Edit 2: voltage labels 345 kV → 400 kV and 138 kV → 110 kV

| Sheet | Column | Before | After |
|---|---|---|---|
| Bus | `Vn` | 345 / 138 | 400 / 110 |
| Line | `Vn1`, `Vn2` | 345 / 138 | 400 / 110 |
| PQ, Shunt, Slack | `Vn` | 345 / 138 | 400 / 110 |
| GENROU (GENROU_10 only, it sits on a transmission bus) | `Vn` | 345 | 400 |

**Why:** Ireland's transmission backbone is 400 kV and 220 kV, with 110 kV below it. There is no 345 kV or 138 kV
(S3 §3.1). The impedances in the file are per unit, so this edit **does not change the simulation**.
It only makes the labels match Ireland. Generator terminal voltages (12.5–34.5 kV) are unchanged.

### Edit 3: the 10 generators become 10 Irish large synchronous units

| idx (bus) | Before (IEEE) | After (Irish unit) | MW rating | Sn = MW ÷ 0.85 (MVA) |
|---|---|---|---|---|
| 1 (30) | Gen 1, 1040 MVA | GI4 Great Island CCGT | 464 | 545.9 |
| 2 (31) | Gen 2, 836 MVA | MP1 Moneypoint (coal) | 285 | 335.3 |
| 3 (32) | Gen 3, 843.7 MVA | TYC Tynagh CCGT | 386 | 454.1 |
| 4 (33) | Gen 4, 1174.8 MVA | HN2 Huntstown 2 CCGT | 397 | 467.1 |
| 5 (34) | Gen 5, 1080.2 MVA | DB1 Dublin Bay CCGT | 402 | 472.9 |
| 6 (35) | Gen 6, 1085.7 MVA | AD2 Aghada CCGT | 431 | 507.1 |
| 7 (36) | Gen 7, 1025.2 MVA | C30 Coolkeeragh CCGT (Northern Ireland) | 408 | 480.0 |
| 8 (37) | Gen 8, 970.2 MVA | HNC Huntstown 1 CCGT | 339 | 398.8 |
| 9 (38) | Gen 9, 1684.1 MVA | PBC Poolbeg CCGT | 463 | 544.7 |
| 10 (39, slack) | "New England/New York equivalent", 1199 MVA | WG1 Whitegate CCGT | 444 | 522.4 |

Columns changed:

- PV and Slack sheets: `name`, `Sn`, `pmax` (= MW ÷ 100), `qmax`, `qmin`, `p0`, `q0`
- GENROU sheet: `name`, `Sn`

**Why these units:**

- **Which units:** they are the units the TSOs count as "large" units for the minimum-units-online
  constraints (S4 §3.4.2 and §3.4.3: AD2, DB1, GI4, HNC, HN2, MP1–3, PBA/PBB, TYC, WG1, C30 …).
- **Ratings:** taken from S7.
- **Fleet date:** the fleet is the one running in June 2023, the month S1 studied.
  Moneypoint stopped burning coal in 2025, so a case for 2025 onwards would swap MP1 out.

**Why Sn = MW ÷ 0.85:** the Grid Code requires each unit to deliver its rated MW at 0.85 power factor lagging
(S6 CC.7.3.6.1), so the alternator MVA rating is MW ÷ 0.85. Per-unit MVA ratings of Irish units are not published.

**Why `qmax` = MW × tan(acos 0.85) and `qmin` = −MW × tan(acos 0.93):** these are the Grid Code limits of
0.85 lagging and 0.93 leading at rated MW (S6 CC.7.3.6.1).
ANDES does not enforce Q limits in the power flow by default, so this is mostly documentation.

**Why `p0` = 75% of the rating:**

- This one is **our assumption**: each unit runs at part load, so it has room to give primary reserve.
- Together the 10 units have about 1,000 MW of headroom. The POR requirement is 75% of the largest infeed,
  roughly 380 MW for a 504 MW EWIC import (S4 §2), so there is more than enough.
- The slack unit (Whitegate) settles at 331 MW, which is also about 75%.

**Total synchronous capacity:** 4,019 MW. The IEEE case had 10 units of about 1,000 MVA each.

### Edit 4: inertia constant `M` (= 2H) → 15.0 s for every unit (H = 7.5 s)

| Sheet | Column | Before | After |
|---|---|---|---|
| GENROU | `M` | 4.86 – 8.40 for gens 1–9; **100.0** for gen 10 | 15.0 for all |

**Why:**

- **Calibration point:** EirGrid says the largest generator is "approx. 450 MW / 4000 MVA.s" (S2).
  That is 4000 ÷ (450 ÷ 0.85) = **7.5 s** of H on the unit's MVA rating.
- **Same H for every unit:** EirGrid does not publish H for individual units. Inertia is calculated as
  "Unit MVA rating × H constant", summed over online units (S2), so one EirGrid-calibrated H is the honest choice.
- **GENROU_10:** M = 100 (H = 50 s) stood for the huge New York system tied to New England. Ireland is its own
  synchronous area, joined to Great Britain only by HVDC (Moyle, EWIC; S2), which adds no inertia.
  So this unit is now an ordinary Irish unit.

**Checks against EirGrid:**

| | This case | EirGrid |
|---|---|---|
| Largest unit (GI4, 464 MW) | 7.5 × 545.9 = **4,094 MVA·s** | "approx. 450 MW / 4000 MVA.s" (S2) |
| All 10 units online | **35,462 MVA·s** | |
| 7 average-sized units (the minimum) | about **24,800 MVA·s** | floor 23,000 MVA·s, "generally results in a requirement for at least 7 large synchronous units" (S2) |

The notebook then scales `M` so that each run's total inertia lands between the **23,000 MVA·s floor**
and the 35,462 MVA·s of the full case.

### Edit 5: GENROU_5 (Dublin Bay) machine data → the same as GENROU_4

| Sheet | Columns | Before | After |
|---|---|---|---|
| GENROU (GENROU_5) | `ra, xl, xd1, xd, xq, xd2, xq1, xq2, Td10, Td20, Tq10, Tq20` | xd = 6.70, xq = 6.20, xd' = 1.32, xl = 0.54 … | GENROU_4's values: xd = 2.62, xq = 2.58, xd' = 0.436, xl = 0.295 … |

**Why:**

- **The values are untypical:** generator 5 in the IEEE data has synchronous reactances of 6.7 / 6.2 pu, far above the
  usual range for large turbo-generators (about 1.0–2.3 pu; S8 ch. 4).
- **The edit was needed:** after Edit 3 made the unit Irish-sized, our tests showed it **losing synchronism**
  (voltage at bus 34 fell to 0.26 pu, and ANDES stopped) for trips of 400 MW and above.
  Real Irish units ride through these trips.
- **Why GENROU_4:** it is a unit of similar size whose data is typical, so we reuse it.
  After this edit every test trip up to 464 MW finished, with all bus voltages at or above 0.86 pu.

### Edit 6: governors (TGOV1N)

| Sheet | Column | Before | After |
|---|---|---|---|
| TGOV1N | `R` (droop) | 0.05 | 0.0471 |
| TGOV1N | `VMAX` (maximum turbine output) | 1.01 / 1.05 | 0.85 |

**Why R:**

- The Grid Code asks for a **4% droop** for gas turbine units (S5 CC.S1.2.4.2).
  EirGrid uses 4% as the default for wind too, and testing uses 4% as the reference.
- Droop is defined on the unit's MW rating. ANDES works on the machine's MVA rating, so
  R = 0.04 ÷ 0.85 = 0.0471.

**Why VMAX:** VMAX is also on the MVA rating, so the old 1.05 would let a turbine reach 1.05 × MW ÷ 0.85,
which is 124% of its MW rating. 0.85 caps each turbine at exactly its rated MW.

### Edit 7: wind and HVDC imports added as negative constant-power loads (6 new rows in the PQ sheet)

| idx | Bus | p0 (pu) | MW | Represents |
|---|---|---|---|---|
| EWIC | 16 | −5.0 | 500 import | East–West Interconnector (VSC HVDC, to Wales) |
| MOYLE | 21 | −4.0 | 400 import | Moyle Interconnector (LCC HVDC, to Scotland) |
| WIND_1 … WIND_4 | 3, 4, 8, 15 | −4.9 each | 1,960 in total | wind farms |

**Why:**

- **Getting the generation mix right:**
  - Irish demand is met largely by wind and HVDC imports, which add **no inertia** and (by default) no governor response.
  - Without these rows, ten 400 MW units could not supply the 5,856 MW of IEEE load.
  - A negative constant-power load is the simplest way to model a source with no inertia.
- **Check against Irish limits:**
  - EWIC 500 MW is within its 504 MW import limit, and Moyle 400 MW is within its 442 MW limit (S4).
  - 1,960 MW of wind is below the 2024 peak of 4,631 MW (S3).
  - SNSP = 2,860 ÷ 5,856 = **48.8%**, inside the 75% limit (S1, S2).
- **How the wind total was set:** it was chosen so that the slack unit settles near 75% load.
- **Bus choice:** the bus choice is ours, because the network is not a map of Ireland. All six use `Vn` = 400 kV and q0 = 0.

### Edit 8: the trip event (Toggler) is switched on

| Sheet | Column | Before | After |
|---|---|---|---|
| Toggler | `u` (in service) | 0 | 1 |
| Toggler | `t` (time) | 12 | 1.0 |

**Why:** each simulation needs one generator trip at t = 1 s. The notebook picks *which* generator by
changing `dev`. This is a simulation setting, not an Irish fact.

### Edit 9: 6 more PMUs (frequency meters) at network buses (6 new rows in the BusFreq sheet)

| Sheet | idx | bus | Tf, Tw | fn |
|---|---|---|---|---|
| BusFreq | BusFreq_11 | 3 | 0.02 s | 50 |
| BusFreq | BusFreq_12 | 5 | 0.02 s | 50 |
| BusFreq | BusFreq_13 | 6 | 0.02 s | 50 |
| BusFreq | BusFreq_14 | 13 | 0.02 s | 50 |
| BusFreq | BusFreq_15 | 16 | 0.02 s | 50 |
| BusFreq | BusFreq_16 | 26 | 0.02 s | 50 |

The filter settings are copied from the 10 existing meters.

**Why:** the 10 meters that ship with the IEEE 39-bus case sit at the generator buses 30–39. Each of those is a
dead end behind its transformer, so a PMU there also "sees" (can calculate the voltage of) only one neighbour,
two for bus 39: **21 of 39 buses** covered. A PMU measures its own bus voltage and the current on every connected line,
so the voltage at every neighbouring bus can be calculated; a bus is "covered" if it has a PMU or is next to one.
An integer program on this case's 46 lines and transformers (scratch script, not kept in the project) found that
**6 more PMUs** cover all 39 buses with the 10 kept. Buses 3, 5, 6, 13, 16, 26 are one such set; others exist.
With no PMUs fixed, the minimum is 13.

Real grids put PMUs at transmission substations, chosen for the job they do: extra-high-voltage substations,
interconnections, large plants and major load centres (NASPI; Dominion, FirstEnergy and FPL deployments;
NPCC asks for at least one disturbance recorder per 3,000 MW of peak load). All IEEE 39-bus network buses are
transmission buses, so these 6 are transmission PMUs. Where EirGrid's own PMUs are is not public (not found).

---

### Two governor variants (separate files, made from this one)

`ieee39_ireland.xlsx` itself is unchanged. Two copies differ only in the governors, so the dataset can be
made three ways (`GOVERNOR_MODE` in `simulated_dataset.ipynb`):

| File | Governors |
|---|---|
| `ieee39_ireland.xlsx` | `TGOV1N` as above: valve time constant `T1` = 0.05 s, no deadband |
| `ieee39_ireland_gov_off.xlsx` | the `TGOV1N` sheet removed: mechanical power stays at its starting value |
| `ieee39_ireland_gov_realistic.xlsx` | `TGOV1N` sheet replaced by `TGOV1NDB` (same model with a deadband), with the sourced values below |

**Why:** with `T1` = 0.05 s and no deadband, the governors add about 170 MW within 500 ms of a 370 MW trip
(at 23,000 MW·s), which makes the 500 ms RoCoF about 20% milder than with no governors (−0.39 vs −0.49 Hz/s).
Real governors give little in the first 500 ms. With the first realistic settings (`T1` = 0.5 s, `T2` = 1 s,
`T3` = 2.1 s) they added about 70 MW (−0.46 Hz/s); the sourced `T2`/`T3` below give a little less.

**Realistic governor values and their sources** (October 2026; `T2`/`T3` were 1 s / 2.1 s from the IEEE 39-bus file before):

| Setting | Value | Source |
|---|---|---|
| Droop `R` | 4% on MW rating (0.0471 on MVA base, see Edit 6) | S9 OC.4.3.4.1.10(b): "The default Governor Droop setting shall be 4%" |
| Deadband `dbL`/`dbU` | ±0.0003 pu = ±15 mHz | S9 OC.4.3.4.1.10(a) and Table OC.4.3.4.1.10(a): deadband plus insensitivity "cannot exceed a value of +/- 15 mHz". We use the largest allowed value |
| Valve time constant `T1` | 0.5 s | S10 typical value; S11: below 0.5 s in a real (US) model |
| Turbine lead-lag `T2` / `T3` | 2.5 s / 7.5 s (`T2`/`T3` = 0.33) | S10 typical values; S11: `T3` about 7 s and `T2`/`T3` about 0.34 on average |
| Turbine damping `Dt` | 0 | S10 typical value; S11: zero in about 80% of units |

**Limit:** TGOV1 is a steam turbine model, and most Irish units are gas turbines (CCGT/OCGT), which can respond
faster. No Irish turbine-governor parameters are published. In the first 500 ms the governors add little either way.

**Why separate files and not `u = 0`:** switching the governors off with `u = 0` in code makes ANDES report an
initialization failure (exit code 1) for the parked governors, and the dataset loop throws those runs away.

## Kept on purpose

- **Total demand: 5,856 MW (19 IEEE loads).** This lies inside the 2024 Irish range of 3,095–7,148 MW (S3), close to a
  winter evening, so the IEEE loads are kept. The notebook makes all loads **constant power** (`p2p = 1`).
- **Exciters (IEEEX1) and stabilisers (IEEEST):** no Irish data is published, and they barely affect the
  frequency in the first seconds.
- **Network (Line sheet impedances):** this is a stand-in, as explained at the top.
- **ACEc:** this is only a measurement block; there is no AGC in this case.

## Checks after the edits

These are short test runs (10 s each), using `ss.config.freq = 50` and constant-power loads.

| Check | Result | Irish reference |
|---|---|---|
| Power flow | converges; bus voltages 1.007–1.089 pu | |
| Trip GI4, 464 MW, at 35,462 MVA·s | RoCoF (500 ms) **−0.33 Hz/s**; nadir **49.64 Hz** at about 2.4 s after the trip | lowest frequency in 2024: **49.593 Hz**, after an EWIC trip (~500 MW) followed by Moyle (S3 §4.3.1, §5.4.4) |
| 20 random trips (163–430 MW, inertia 23.4–34.6 GVA·s) | all finished. RoCoF −0.14 to −0.35 Hz/s; nadir 49.68–49.87 Hz | inside the ±1 Hz/s limit and above the 49.0 Hz nadir limit (S1, S2) |
| Swing-equation formula (MW × 50 ÷ 2E) | simulated 500 ms RoCoF is 0–13% below the formula; governors start in the first 0.5 s | EirGrid: at the 23 GVA·s floor, losing 450 MW / 4000 MVA·s gives a theoretical RoCoF below 0.6 Hz/s (S2). The formula gives 450 × 50 ÷ (2 × 19,000) = 0.59 Hz/s using the inertia left after the trip |

## Limits of this calibration

- The network is IEEE's, not Ireland's. Local effects such as the North–South tie-line splitting the system are not modelled.
  S1 notes these drive many real RoCoF problems.
- Wind and HVDC give no fast frequency response (FFR) here. In Ireland, FFR from about 150 ms exists (S2), so real nadirs are a bit better.
  It is left out on purpose for the Nordic test (step 4); it will be added from a documented source when the data for the Irish grid is built.
- Loads are constant power, so they do not react to frequency. In the first 500 ms the frequency moves only about 0.1 Hz, so the effect is small.
- **Two trip types** (`TRIP_TYPE` in `simulated_dataset.ipynb`), each trip simulated both ways:
  - *breaker trip*: the breaker opens, so the generator's power and inertia are gone at once (faults, generator protection);
  - *turbine trip*: the turbine power drops to zero but the breaker stays closed (sequential tripping after non-fault
    trips, S12), so the rotor keeps feeding the grid as it slows down and its inertia stays. The tripped unit's governor
    is switched off (droop made huge). The breaker stays closed for the whole 10 s run; in a real plant the reverse
    power relay opens it later. That does not matter for the first 500 ms.
  - The steam does not stop at once either. That is added when the training views are made (`training_views.py`,
    run-down 0–0.4 s from the IEEE 1973 steam model), on top of the turbine-trip curve. A 10-trip check
    (October 2026) found this matches ANDES with the run-down simulated inside it to within 2%. Started from a
    breaker-trip curve instead, the labels came out 11–34% too high.
  - **Share of the two types: half and half, an assumption.** No published split of generator trips into turbine-side
    and electrical causes was found: ENTSO-E's incident reports (ICS 2024, Table 3.17) only give "technical equipment"
    etc., and NERC GADS cause codes have no ready-made split. The Nordic trips are not used to set it.
    EirGrid's own trip reports sort Irish trips into Direct Trip / Fast Wind-down / Slow Wind-down, but by the average
    rate of MW loss (>= 15, 3–15 and 1–3 MW/s; EirGrid *Harmonised Other System Charges Methodology Statement*, from
    1 October 2018, section 3). A 300 MW unit lost within 0.4 s is about 750 MW/s, so breaker and turbine trips are
    both "Direct Trips"; the categories cannot split them. Wind-down trips (output falling over tens of seconds or
    more) give no sudden RoCoF and are outside what this dataset models. In the 2018–2026 reports, about 120 trips are
    Direct, 45 Fast and 21 Slow Wind-down (rough count).
- One H for all units, because unit-level H is not public.
- Only generator trips are simulated. Tripping EWIC or Moyle (500 MW) would be the next event type to add,
  since those are Ireland's largest infeeds (S2). An interconnector or wind farm trip loses power at once but no
  inertia, so it is neither of the two trip types above. Not needed for the Nordic test (all generator trips);
  to be added for the Irish build.
