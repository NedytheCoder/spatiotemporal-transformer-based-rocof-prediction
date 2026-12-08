# Design note: simulating the Irish grid at 75, 80, 95 and 100% SNSP (draft)

**Status:** draft for review. First test done at all four levels (section 6); the plan for the datasets is in section 7.
Decided in October 2026: exports at 100 (section 4), units online rotate (setting 2), governors kept (section 3.1),
runs: 44 at 75, 230 at 80, 220 at 95 and 220 at 100, more later if needed (section 7, A5).
Level 75 data made (44 runs, section 6 item 5). After its first run, the wind and solar plants got the WECC converter
lag and Grid Code voltage control (setting 16), and the 44 runs were made again. Level 75 checks all done (section 6,
items 5 and 6). Level 80 data made (230 runs) and checked (section 7, C1 and C2).
**28 October 2026:** levels 95 and 100 made and checked (D1, D2, E1, E2). Training plan revised (section 8): main model
a spatio-temporal transformer (distance from each PMU to the trip), trained on the four levels only, each doubled
(88, 460, 440 and 440 runs, being simulated).

**Goal:** build the training data for the real project, the worst 500 ms RoCoF at each bus on the Irish-calibrated
IEEE 39-bus case, for the levels Ireland is moving to: 80% now, 95% by 2030, close to 100% by 2035 (R1).
75%, today's level, is kept as a **small baseline**: it is the only level close to the real Irish trips (2014–2017),
so it links the new data to the real-data checks of steps 2–4.

**Rule kept from step 4:** every setting comes from a source or is written down as an assumption, and is fixed before
any testing. Settings marked **Assumption** have no direct source; where possible they are swept over a range, and
the reasoning behind the range is given.

---

## Sources

New sources for this note (R1–R33). S1–S12 are the sources already listed in `ieee39_ireland_changes.md`.
Files are in `../raw_sources/`.

| # | Source | Where |
|---|---|---|
| R1 | EirGrid & SONI, *Operational Policy Roadmap 2025–2035*, March 2025. Its timelines take precedence over earlier roadmaps (footnote, p. 35) | `EirGrid_SONI_Operational_Policy_Roadmap_2025_2035_claude.pdf` ([online](https://www.eirgrid.ie/sites/default/files/publications/EirGrid-SONI-Operational-Policy-Roadmap-2025-2035.pdf)) |
| R2 | EirGrid & SONI, *Operational Policy Roadmap 2023–2030*, December 2022. Background only; superseded by R1 | `EirGrid_SONI_Operational_Policy_Roadmap_2023_2030_claude.pdf` ([online](https://cms.eirgrid.ie/sites/default/files/publications/Operational-Policy-Roadmap-2023-to-2030.pdf)) |
| R3 | EirGrid & SONI / SEMO, *System Non-Synchronous Penetration: Calculation Update*, Rev. 1.0, September 2025 | `SEMO_SNSP_Calculation_Update_2025_claude.pdf` ([online](https://www.sem-o.com/sites/semo/files/2025-09/SNSP%20Calculation%20Update%20V1.0_SEMO.pdf)) |
| R4 | EirGrid & SONI, *DS3 System Services: Current System Services Volume Requirements Information Paper*, July 2024 | `EirGrid_DS3_System_Services_Volume_Requirements_Information_Paper_claude.pdf` ([online](https://cms.eirgrid.ie/sites/default/files/publications/DS3_System_Services_Current_System_Services_Volume_Requirements_Information_Paper.pdf)) |
| R5 | EirGrid & SONI, *Operating Reserve Test Procedure* (battery, volume capped), rev. 2.0, 12 November 2019: FFR definition and trigger range | `SONI_DS3_Battery_OR_Test_Procedure_Template_Vol_Capped_claude.docx` ([online](https://cms.soni.ltd.uk//sites/default/files/2024-09/Battery-OR-test-procedure-template-Vol-Capped.docx)) |
| R6 | MIGRATE project (EU Horizon 2020), *The Massive InteGRATion of power Electronic devices*, project brochure, December 2019 | `MIGRATE_Project_Brochure_Massive_Integration_Power_Electronic_Devices_claude.pdf` ([online](https://www.eles.si/Portals/0/MEDNARODNI%20PROJEKTI/MIGRATE/19109_MIGRATE-Brosura.pdf)) |
| R7 | AEMO, *Voluntary Specification for Grid-forming Inverters*, May 2023 | `AEMO_Voluntary_Specification_Grid-forming_Inverters_2023_claude.pdf` ([online](https://www.aemo.com.au/-/media/files/initiatives/primary-frequency-response/2023/gfm-voluntary-spec.pdf)) |
| R8 | National Grid ESO, *GC0137 Final Modification Report: GB Grid Forming Capability*, 19 October 2021 | `NGESO_GC0137_Final_Modification_Report_Grid_Forming_2021_claude.pdf` ([online](https://www.neso.energy/document/215141/download)) |
| R9 | A. Ulbig, T. Borsche, G. Andersson, *Impact of Low Rotational Inertia on Power System Stability and Operation*, IFAC World Congress 2014 (arXiv:1312.6435) | `Ulbig_Borsche_Andersson_Impact_of_Low_Rotational_Inertia_IFAC_2014_arXiv_1312.6435_claude.pdf` ([online](https://arxiv.org/abs/1312.6435)) |
| R10 | National Grid ESO, *Technical Report on the events of 9 August 2019*, September 2019 | `NGESO_Technical_Report_9_August_2019_Power_Disruption_claude.pdf` ([online](https://www.ofgem.gov.uk/sites/default/files/docs/eso_technical_report_-_final.pdf)) |
| R11 | pv magazine, *Irish and UK grids linked via 500 MW subsea HVDC cable* (Greenlink), 18 April 2025 | [online](https://www.pv-magazine.com/2025/04/18/irish-uk-grids-linked-via-500-mw-greenlink-interconnector-subsea-cables-2/) |
| R12 | EirGrid & SONI, *All-Island Grid Forming Strategy*, February 2026 | `EirGrid_SONI_All-Island_Grid_Forming_Strategy_February_2026_claude.pdf` ([online](https://cms.eirgrid.ie/sites/default/files/publications/Grid-Forming-Strategy-February-2026.pdf)) |
| R13 | EirGrid, Grid Code modification proposal MPID349, *Non-Mandatory Grid Forming Requirements for HVDC Units*, 10 June 2026 | `EirGrid_MPID349_Non-Mandatory_Grid-Forming_Requirements_HVDC_claude.pdf` ([online](https://cms.eirgrid.ie/sites/default/files/publications/MPID349_Grid_Forming_Requirements_for_HVDC.pdf)) |
| R14 | SEM Committee, *Low Carbon Inertia Services (LCIS) Procurement Phase 2: Decision Paper*, SEM-26-011, 6 March 2026 | `SEM-26-011_LCIS_Procurement_Phase_2_Decision_Paper_2026_claude.pdf` ([online](https://www.semcommittee.com/files/semcommittee/2026-03/sem-26-011-lcis-procurement-phase-2-decision-paper.pdf)) |
| R15 | EirGrid & SONI, *LCIS Procurement Phase 2: Recommendations Paper*, 9 December 2025. Background to R14 | `EirGrid_SONI_LCIS_Phase_2_Recommendations_Paper_2025_claude.pdf` ([online](https://cms.eirgrid.ie/sites/default/files/publications/SOEF-Operations-LCIS-Phase-2-Recommendations-Paper-Requirements-and-Procurement-Approach.pdf)) |
| R16 | M. Hurtado, T. Kërçi, S. Tweed, E. Kennedy, N. Kamaluddin, F. Milano (EirGrid + UCD), *Analysis of Wind Energy Curtailment in the Ireland and Northern Ireland Power Systems*, February 2023 (arXiv:2302.07143) | `Analysis_Wind_Energy_Curtailment_Ireland_Northern_Ireland_arXiv_2302.07143_claude.pdf` ([online](https://arxiv.org/abs/2302.07143)) |
| R17 | CEPA & Ramboll for CRU and UR, *Best New Entrant Study 2022/23*, SEM-23-016a, 20 February 2023 | `SEM-23-016a_CEPA_Ramboll_Best_New_Entrant_Study_2023_claude.pdf` ([online](https://www.semcommittee.com/files/semcommittee/media-files/SEM-23-016a%20CEPA.Ramboll%20BNE_Decision%202023.pdf)) |
| R18 | CRU and UR, *Best New Entrant Study 2022*, SEM-22-076a, 18 October 2022 | `SEM-22-076a_Best_New_Entrant_Net_CONE_Report_2022_claude.pdf` ([online](https://www.semcommittee.com/files/semcommittee/media-files/SEM-22-076a%20BNE-Net%20CONE%20Report.pdf)) |
| R19 | ESB, *Minister Ryan welcomes ESB's €50m investment in synchronous compensator at Moneypoint*, press release, 4 November 2022 | `ESB_Moneypoint_Synchronous_Compensator_Press_Release_2022_claude.html` ([online](https://esb.ie/news---insights/press-releases/article/2022/11/04/minister-ryan-welcomes-esb-s-50m-investment-in-synchronous-compensator-at-moneypoint)) |
| R20 | G. M. Tina, G. Maione, C. Ventura, *Evaluation of the Impact of Grid Forming Inverter Penetration on Frequency Transients in Systems with a High Percentage of Renewables*, Smart Grids and Sustainable Energy 11:1 (2026), open access | `Tina_Maione_Ventura_GFM_Penetration_Frequency_Transients_SGSE_2026_claude.pdf` ([online](https://doi.org/10.1007/s40866-025-00318-5)) |
| R21 | Marine Ireland Industry Network, *Codling, Dublin Array, NISA and Sceirde Rocks land support deals in ORESS-1*, 11 May 2023 (Ireland's first offshore wind auction) | `Marine_Ireland_ORESS_1_Provisional_Results_May_2023_claude.html` ([online](https://marine-ireland.ie/node/1108)) |
| R22 | MATPOWER, `case39.m`, power flow data for the 39-bus New England system: line ratings (rateA, MVA) "added line flow limits ... from [4]", the PSERC TC Calculator data | `MATPOWER_case39_IEEE_39_bus_claude.m` ([online](https://github.com/MATPOWER/matpower/blob/master/data/case39.m)) |
| R23 | WECC Modeling and Validation Work Group, *Solar Photovoltaic Power Plant Modeling and Validation Guideline*, 9 December 2019: typical values of the generic models (`REGC_A`, `REEC_A`, `REPC_A`) and their control flags | `WECC_Solar_PV_Plant_Modeling_and_Validation_Guideline_2019_claude.pdf` ([online](https://www.wecc.org/sites/default/files/documents/meeting/2024/Solar%20PV%20Plant%20Modeling%20and%20Validation%20Guidline.pdf)) |
| R24 | WECC, *Wind Plant Dynamic Modeling Guidelines*, April 2014 (adopted 8 May 2014): example parameters of a wind plant with the same generic models | `WECC_Wind_Plant_Dynamic_Modeling_Guidelines_2014_claude.pdf` ([online](https://www.wecc.org/sites/default/files/documents/meeting/2024/WECC%20Wind%20Plant%20Dynamic%20Modeling%20Guidelines.pdf)) |
| R25 | EirGrid & SONI, *Summary of Studies on Rate of Change of Frequency events on the All-Island System*, August 2012: a trip of EWIC at full export | `EirGrid_SONI_Summary_of_Studies_on_RoCoF_Events_2012_claude.pdf` ([online](https://cms.eirgrid.ie/sites/default/files/publications/Summary-of-Studies-on-Rate-of-Change-of-Frequency-events-on-the-All-Island-System.pdf)) |
| R26 | EirGrid & SONI, *2022 – System Services Proven Technology Types*: which technologies may provide each DS3 service | `EirGrid_DS3_System_Services_Proven_Technology_Types_2022_claude.pdf` ([online](https://cms.eirgrid.ie/sites/default/files/publications/DS3-System-Services-Proven-Technology-Types.pdf)) |
| R27 | SEM Committee, *DS3 System Services Procurement Design*, decision paper SEM-14-108, December 2014 | `SEM-14-108_DS3_System_Services_Procurement_Design_Decision_2014_claude.pdf` ([online](https://www.semcommittee.com/files/semcommittee/media-files/SEM-14-108%20DS3%20System%20Services%20Decision%20Paper.pdf)) |
| R28 | EirGrid & SONI, *System Services 2030 – Indicative Portfolio Capability Analysis*, December 2021 | `EirGrid_SONI_System_Services_2030_Indicative_Volumes_2021_claude.pdf` ([online](https://cms.eirgrid.ie/sites/default/files/publications/System-Services-Indicative-2030-Volumes.pdf)) |
| R29 | SONI, *System Services Reserve Test Report template: Interconnector* (FFR, POR, SOR, TOR1, TOR2), rev. 3.0, 12 November 2019 | `SONI_DS3_Interconnector_Reserve_Test_Report_Template_claude.docx` ([online](https://cms.soni.ltd.uk//sites/default/files/2024-09/Interconnector-Reserve-test-report-template.docx)) |
| R30 | SONI, *Operating Reserve Test Procedure: Wind Farm Power Station (WFPS)* (FFR, POR, SOR, TOR1), test template: frequency response ramp rate "As fast as technically possible. 60% of its expected Active Power response within 5 seconds" | `SONI_DS3_WFPS_Operating_Reserve_Test_Procedure_Template_claude.docx` ([online](https://cms.soni.ltd.uk//sites/default/files/2024-09/WFPS-OR-test-procedure-template.docx)) |
| R31 | Commission Regulation (EU) 2016/631, *Requirements for Generators* (RfG), Articles 13(2)(e) and 15(2)(d): the delay before a frequency response starts must be "as short as possible"; over 2 s it must be justified | `EU_RfG_2016-631_Article_13_legislation_gov_uk_claude.html`, `..._Article_15_...` ([online](https://www.legislation.gov.uk/eur/2016/631/article/13)) |

| R32 | X. Chen, Z. Chen, X. Han, Y. Liu, *A Method of Frequency Features Prediction of Post-disturbance Power System Based on XGBoost Algorithm*, 2020 IEEE IAS Industrial and Commercial Power System Asia Technical Conference, pp. 1535–1539: XGBoost on the New England 39-bus system (3,000 runs, MATLAB PST), RoCoF test MAE 0.0042 Hz/s | `A_Method_of_Frequency_Features_Prediction_of_Post-disturbance_Power_System_Based_on_XGBoost_Algorithm.pdf` |
| R33 | A. Jawad, S. M. R. Arnab, M. R. Uddin, Nahid-Al-Masood, *Prediction of Frequency Response of Power Grid: An Ensemble Learning Based Approach*, ICT-PEP 2023 ([doi](https://doi.org/10.1109/ICT-PEP60152.2023.10351151)): KNN, random forest and XGBoost combined by a neural network, IEEE 39-bus (1,996 runs, PowerFactory), RoCoF test MAE 0.0027 Hz/s; RoCoF taken as MW lost × f ÷ 2H (eq. 2) | `Prediction_of_Frequency_Response_of_Power_Grid_An_Ensemble_Learning_Based_Approach.pdf` |

The ANDES models are described in the ANDES 2.0.0 documentation and code. `REGF2` cites D. Ramasubramanian (EPRI),
*Proposal for suite of generic grid forming (GFM) positive sequence models*.

---

## 1. Words used in this note

| Word | Meaning | Source |
|---|---|---|
| **Level** | One of the four SNSP values simulated here: 75, 80, 95 and 100% (section 2). Called "steps" in earlier versions of this note; "step" now means only the validation steps 1–4 (step 4 data: `data/simulated/`) | (this note) |
| **SNSP** | System Non-Synchronous Penetration: non-synchronous generation (wind, solar, battery discharge, HVDC imports) ÷ demand (including battery charging and HVDC exports), × 100 | R3 p. 2; R1 p. 29 |
| **MUON** | Minimum number of large conventional (synchronous) units that must be online. Today 7 all-island (4 in Ireland, 3 in Northern Ireland) | R1 pp. 13, 29 |
| **Inertia floor** | The lowest total spinning energy allowed online: 23 GVA·s (= 23,000 MVA·s) all-island | R1 pp. 13, 35 |
| **Minimum stable output** | The lowest output a gas unit can run at steadily: "generally in the range 40% – 50%" of its rating | R17 p. 16; R18 p. 21 |
| **LCIS** | Low Carbon Inertia Services: EirGrid and SONI's contracts for synchronous condensers, which add inertia without burning fuel | R1 p. 18; R14 |
| **Grid-following (GFL)** | Inverter that measures the grid and follows it. Gives no inertia by itself; any frequency response comes after a measurement delay | R7 p. 14 |
| **Grid-forming (GFM)** | Inverter that acts as a voltage source and sets its own frequency. Its inertial response is immediate, with no measurement needed | R1 p. 20; R7 p. 14; R6 p. 9 |
| **FFR** | Fast Frequency Response: extra MW within 2 s of a frequency event, kept for at least 8 s | R5; R4 p. 7 |
| **LSI / reference incident** | Largest single infeed: the biggest single loss the system is planned for. EirGrid is replacing it with a "reference incident" | R4 p. 7; R1 p. 43 |

---

## 2. The four levels

Each level is a point on EirGrid and SONI's timeline (R1 p. 35; values marked "~" are R1's own indicative values).

| Level | When | SNSP | MUON (all-island) | Inertia floor | Synchronous condensers | Biggest interconnector | FFR volume | Grid-forming share | Runs |
|---|---|---|---|---|---|---|---|---|---|
| **75** | 2024 (today) | 75% | 7 | 23 GVA·s | 4 GVA·s | 500 MW | no set minimum | 0% | 44 (small baseline) |
| **80** | 2025 | 80% | 7 | 23 GVA·s | 4 GVA·s | 500 MW | no set minimum | 0% | 230 |
| **95** | 2030 | ~95% | ~3 | not set after 2027 | ~15 GVA·s | 700 MW (Celtic) | 60–80% of the trip | 0–20% | 220 |
| **100** | 2035 | ~100% | ~0 | not set after 2027 | ~29–33 GVA·s | 700 MW | 60–80% of the trip | 30–50% | 220 |

Where each column comes from:

- **SNSP:** 75% in 2024 (R1 p. 4); 80% trials in 2025, ~95% in 2030, ~100% in 2035 (R1 p. 35). R1's stated aim:
  "the ability to operate up to 95% SNSP by 2030 and close to 100% SNSP by 2035" (R1 p. 27).
  R1 p. 34: "In early 2025 a trial to increase the SNSP limit 80%, will be initiated".
- **MUON:** 7 all-island today (R1 p. 13); ~3 in 2030 and ~0 in 2035 (R1 p. 35). R1's aim: "three or less conventional
  generation units by 2030 and the ability to operate with no conventional generation units online by 2035" (R1 p. 27).
- **Inertia floor:** "2025–2027: Maintain the All-Island 23 GWs inertia floor" (R1 p. 36). After 2027 it is to be
  reviewed, with a move to regional floors (R1 pp. 27, 35); no number is given. For levels 95 and 100 this note sets
  **no floor**: the inertia is simply what the units and condensers online give. **Assumption.**
- **Synchronous condensers:**
  - 4 GVA·s today: the Moneypoint synchronous condenser, "capable of providing 4000MWs (mega-watt seconds) of inertia"
    (R19), which R1 counts as "4 GVA.s of low-carbon synchronous condensers" (R1 p. 34).
  - LCIS Phase 1: 10,963 MVA·s in six devices, to connect by 2027 (R1 pp. 18, 34). Moneypoint was built in 2022, before
    Phase 1 was awarded, so the two add up: about **15 GVA·s** by 2030.
  - LCIS Phase 2: a target of 14,000 MVA·s, with a maximum of 18,000 MVA·s (R14 p. 2). Its longstop date is Q4 2031
    (R14 p. 9), so it counts for 2035 only: **29–33 GVA·s** at level 100.
  - Each device: between 900 and 4,000 MVA·s (R14 p. 3).
- **Interconnectors:** Moyle and EWIC ±500 MW (S2), Greenlink 500 MW from 2025 (R11; R1 p. 5),
  and Celtic 700 MW to France in 2027 (R1 pp. 9, 35).
- **FFR volume:** today there is "no set minimum requirement for FFR" (R4 p. 11, footnote 16). From 2027 H1 the
  target is 60–80% of the reference incident (R1 p. 44).
- **Grid-forming share:** see setting 5 in section 3.2.
- **Runs:** 75: one run per condition, 44 runs. 80: 230, 95: 220, 100: 220 (section 7, A5). More are added later if
  the model needs more data.
- **RoCoF limit:** 1 Hz/s for every level. R1 keeps it at least to 2028, then reviews it (R1 pp. 27, 36).

---

## 3. Settings for each run

Within a level, each simulated trip draws its settings at random from these ranges.

### 3.1 Settings already used (kept)

| Setting | Value | Source |
|---|---|---|
| Network | IEEE 39-bus, Irish calibration | `ieee39_ireland_changes.md` |
| H of each synchronous unit | 7.5 s (M = 15 s) | `ieee39_ireland_changes.md` Edit 4; S8 |
| Governors on the synchronous units still online | off and realistic (4% droop, ±15 mHz, TGOV1 0.5 / 2.5 / 7.5 s): every trip at 75, 80 and 95 is run with both, all other settings the same, as in step 4 (kept, October 2026). In the step 4 data, realistic governors lowered the labels by about 2% (at most 4%) | S9, S10, step 2 |
| Generator trip type | breaker and turbine (run-down 0–0.4 s): every unit trip is run as both, as in step 4. In the step 4 data, turbine labels were 0.89 × the breaker ones (median), down to 0.45 × next to the unit | Assumption (step 4) |
| Meter noise | 0.5–1.2 mHz | step 4 |

### 3.2 New settings

| # | Setting | Value or range | Source |
|---|---|---|---|
| 1 | **SNSP** | the level's value | R1 p. 35 |
| 2 | **Synchronous units online** | exactly the level's MUON, or more if the inertia floor needs it (75, 80: 7 units). **Which 7 rotates** (decided October 2026): in a unit trip, the tripped unit is online with 6 others drawn at random from the other 9 (at 80, only sets where every unit runs at 40% or more); in the other trips all 7 are drawn at random. So trips come from all 10 unit sites, as in step 4 | MUON: R1 p. 35. Running at the minimum: in 2020–2021, MUON was the main cause of wind curtailment "80% of the time" (R16 p. 1), so at high wind the system runs at the MUON limit |
| 3 | **Output of each unit online** | at least its minimum stable output, 40–50% of its rating | R17 p. 16 ("generally in the range 40% – 50%"); R18 p. 21 ("Minimum gas turbine load 40%"). These are for a new gas plant, used here for all units. **Assumption** |
| 4 | **Inertia** | no longer scaled. It is the sum of H × MVA of the units online, plus the condensers | follows from 2 and the level table |
| 5 | **Grid-forming share** of inverter capacity | 75, 80: 0%. 95: 0–20%. 100: 30–50% | 75, 80: "non-synchronous resources are not yet providing inertia" (R1 p. 42). 95: mandatory grid-forming comes only for new large wind and solar plants within 3 years of the EU RfG 2.0 code (expected 2026), so about 2029, and "will not apply retrospectively" (R12 pp. 21, 24). Capacity grows from 10.2 GW (2025) to 18.6 GW (2030) (R12 p. 5); if it grows evenly, plants connected in 2029–2030 are about 3.4 GW, about 18% of 2030 capacity. Hence 0–20%. **Assumption** (the arithmetic). 100: a stable 100% system on an Irish test model "requires that approximately 30% of converters are equipped with grid forming controls" (R6 p. 9); a 50% share gives a frequency drop with "a similar Nadir" to a synchronous-only system (R20 p. 1). **How:** the share is set by which wind and solar plants are grid-forming; each plant keeps its MW, so the share does not move power between buses (decided October 2026, section 6 item 7). It comes in steps of one plant (5.5–13% each) |
| 6 | **Grid-forming virtual inertia** H | 3–10 s | Lower end: EirGrid's grid-forming rule for HVDC asks for "an equivalent inertia constant (Heq) of at least 3MW / MVA" (R13 p. 5); R20 also uses 3 s (R20 p. 7). Upper end: the typical synchronous-machine range, "2–10 s" (R9 §II). R7 p. 14: grid-forming inertia "may be set in a range wider than that of synchronous machines" |
| 7 | **Grid-forming damping** | damping ratio at least 0.4 | R13 p. 5 |
| 8 | **Grid-following frequency response** (wind and solar) | 4% droop, ±15 mHz deadband; response lag drawn from **0.15–5.5 s** (decided October 2026) | Grid Code PPM1.5.3.1–3 (S9, pp. 374–376). Lag, slow end: at least 60% of the response within 5 s (PPM1.5.3.3; also R30), and a lag of 5.5 s gives exactly 60% at 5 s. Fast end: the plants should respond "as fast as technically possible" (R30) with as short a delay as possible (R31); wind and solar are proven fast frequency response providers (R26), and 0.15 s is the fast end of that service (R4 p. 7), the same fast end as the FFR battery (setting 9). A drawn range, as no source gives the real Irish fleet's speed. The output can only rise if the plant has headroom (it follows "Available Active Power"), so this mainly acts on over-frequency. No upward headroom: **Assumption** |
| 9 | **FFR** (batteries, HVDC, demand) | volume: 75, 80: 0–75% of the trip; 95, 100: 60–80% of the trip. Full response between 150 ms and 2 s. Trigger 49.8–49.985 Hz | Volume: R4 p. 11; R1 p. 44. Speed: "providers are currently required to provide their full FFR capability within 2 seconds", with an incentive for response "as quickly as 150 ms" (R4 p. 7). Trigger range: R5. The 75, 80 volume range: **Assumption** (no minimum today) |
| 10 | **Demand** | 75, 80: 5,856 MW (as in the case now). 95: 6,580 MW plus 1,500 MW of exports. 100: 5,856 MW plus 1,500 MW of exports (section 4) | `ieee39_ireland_changes.md` Edit 7; Irish range 3,095–7,148 MW (S3) |
| 11 | **Grid-forming droop** | 2–10%, default 4% | The Irish Grid Code droop for wind and solar plants: "settable by the TSO in a range from 2% to 10% and defaulting to 4%" (PPM1.5.3.1, S9 p. 374). EirGrid says grid-forming and grid-following plants "may follow the same droop characteristics" (R12 p. 12) |
| 12 | **Grid-forming droop speed** (lag `T1` of the droop) | 0.03–5 s | Fast end: in GB's grid-forming rule, control-based active power has "a 5 Hz limit on the bandwidth" (R8 p. 19); a 5 Hz bandwidth is a lag of 1 ÷ (2π × 5) ≈ 0.03 s. Slow end: the Grid Code asks wind and solar plants for 60% of the droop response within 5 s (PPM1.5.3.3, S9 p. 376). The range is wide and matters inside 500 ms, so it is swept |
| 13 | **Grid-forming reactance** (`xd1`, on the plant's own rating) | 0.2–0.5 pu | EirGrid's grid-forming rule for HVDC: the "Grid Forming Effective Impedance … shall be within the range of [0.2 to 0.5] in per unit" (R13 p. 5). It includes transformers and cables, as `xd1` does here. Using an HVDC rule for wind and solar plants: **Assumption** |
| 14 | **Grid-forming loading** (output ÷ rating) | 80–100% | 100%: EirGrid will not ask for "oversizing of converters or provision of additional energy beyond inherent energy storage of the plant" (R12 p. 21), so a plant may run at its rating. Below 100%: AEMO says a grid-forming plant needs "a buffer between its output and any limit" to give its full inertial response (R7 p. 20), but gives no size. The 80% end: **Assumption**. In `GENCLS` the loading only sets the rating, so the inertia (H × rating); the model has no current limit |
| 15 | **FFR full-response point** | full volume at 0–0.3 Hz below the trigger | 0 Hz: a "static" response gives "its entire response at one single trigger point" (R5, "Static response capability requirements"). 0.3 Hz: the trajectory used in EirGrid's battery FFR test, trigger 49.8 Hz, "Trajectory (Underfrequency) 0.3 Hz" (R5 §9.2, test parameters) |
| 16 | **Wind and solar plants: converter lag and voltage control** (added October 2026, section 6 item 5) | converter lag (`REGCA1` `Tg`) 0.02 s. Voltage control: slope 4–7%, Q response reaching 90% in 0.98 s, no deadband, voltage filter 0.02 s | Lag: "tg: Inverter current regulator lag time constant ... 0.02" (R23 Table 9, p. 60; also R24 p. 15); the ANDES default of 0.1 s has no source. Voltage control: every plant needs "a continuously-variable and continuously-acting Voltage Regulation System" with a voltage mode (PPM1.6.2.1–2, S9 pp. 387–388), modelled as plant-level voltage control (`REPCA1` with `RefFlag` 1 and `REECA1` with `QFLAG` 0, R23 Table 3, p. 29). Slope: settable "between 2 to 7 %" (PPM1.6.2.3, S9 p. 389); one slope moves Q from +0.33 to −0.33 of the plant's MW (S9 glossary, "Voltage Regulation System Slope Setting", p. 454). **2–3% is left out:** with these slopes the plants' voltage control was unstable after some unit trips here (section 6 item 5); real plants are tuned at their site to be stable. Speed: "90 % of its steady-state Reactive Power response within 1 second" (PPM1.6.2.2(c), S9 p. 388; PPM1.6.2.4, p. 390). The slowest allowed is used (lag 0.4 s): with 0.2 s and a 2–4% slope the control was unstable after a unit 4 trip. Deadband: optional, "subject to agreement with TSO" (S9 p. 389), so none. Filter: R24 p. 15. Drawn per trip: the slope. One slope for all plants in a run: **Assumption** |

Other notes on the grid-forming settings:
- **H (setting 6):** R20 found that 5 s "causes stability problems" for its grid-forming model at high voltage, so it used 3 s (R20 p. 7). That was a different model (IEEE 14-bus); the first test here ran stably at 5 s. If runs near the top of the 3–10 s range fail, that is a known limit, not a bug.
- **Battery location** (bus 7) and the **placement** of plants and links are our choice (case Edit 7, section 6 item 2).

### 3.3 What trips

| Event | Size | Levels | Source |
|---|---|---|---|
| Synchronous unit (breaker or turbine trip) | its output at the time | 75, 80, 95 | step 4 |
| Interconnector at full import (frequency falls) | 500 MW (EWIC; Moyle 400 MW, under its 442 MW import limit, S4; Greenlink from level 80, as it started in April 2025, R11) at 75 and 80; 700 MW (Celtic) at 95 and 100. At 95 and 100 only Celtic imports (section 4) | all | S2; R11; R1 p. 9. It takes MW but no inertia |
| Interconnector at full export (frequency rises) | 500 MW (EWIC, Moyle, Greenlink) | 95, 100 | S2; R11; section 6, item 3 |
| Offshore wind farm | 450–700 MW | 95, 100 | Ireland's first offshore wind auction: Codling 1,300 MW, Dublin Array 824 MW, North Irish Sea Array 500 MW, Sceirde Rocks 450 MW (R21); large offshore wind from about 2028 (R1 p. 35). Top capped at the biggest interconnector, as reserves are planned for the largest single infeed (R4 pp. 12–13). A real wind farm loss of this size: Hornsea, 737 MW, GB 9 August 2019 (R10 pp. 10, 14). **The farm runs at 700 MW before the trip, and a trip loses 450–700 MW of it** (decided October 2026, section 6 item 7): farms can be bigger than one loss, like Codling and Dublin Array (R21), and the rest stays connected. One trip losing part of a farm, as one of its connections: **Assumption** |

The GB 2019 event lost 1,481 MW in total by adding several trips together (R10 pp. 10, 14); that would be a separate
stress case, not part of the main data. A trip of a grid-forming plant (losing its virtual inertia too) has no real
example yet and is left out for now.

---

## 4. How a level is built in the model

**Units online.** The case's 10 units are 285–464 MW (Pmax), so their minimum stable output (40%) is 114–186 MW.

| Level | Units | Which | Their output | Synchronous MW needed by SNSP (demand 5,856 MW) |
|---|---|---|---|---|
| 75 | 7 | any 7, rotating (setting 2) | ~209 MW each on average (about 52%) | 1,464 |
| 80 | 7 | any 7 where each is at least 40%, rotating (setting 2) | ~167 MW each on average (about 42%) | 1,171 |
| 95 | 3 | the 3 smallest (285, 339, 386 MW) | at least 404 MW together | 293 |
| 100 | 0 | – | – | 0 |

**At 95% the units cannot run that low.** Three units at minimum output give 404 MW, but 95% SNSP at 5,856 MW of
demand leaves only 293 MW for them. R3 counts exports and battery charging in the SNSP denominator (R3 p. 2), which is
how high SNSP is reached in practice: 404 MW is 5% of 8,080 MW, so about **2,200 MW of extra demand** is needed.

**Chosen: a mix of exports and higher demand.** This keeps Celtic importing, so the 700 MW import trip stays in level
95. The other options were exports on all four links (then no link imports, so an interconnector trip makes frequency
rise) and battery charging (no source for the 2030 battery fleet size).

| Part of the balance at level 95 | MW | Source |
|---|---|---|
| Demand | 6,580 (all loads scaled by 1.124) | inside the Irish range 3,095–7,148 MW (S3). Even scaling: **Assumption** |
| Exports on Moyle, EWIC and Greenlink | 3 × 500 = 1,500 | link sizes: S2, R11. Exports count in the SNSP denominator (R3 p. 2) |
| **SNSP denominator** | **8,080** | |
| Synchronous units (3 smallest at 40%) | 404 = 5% of 8,080 | section 3.2, setting 3 |
| Celtic import | 700 | R1 p. 9 |
| Wind and solar | 6,976 | the rest of the balance; inside the 18.6 GW of 2030 inverter capacity (R12 p. 5) |

SNSP = (6,976 + 700) ÷ 8,080 = 95%. Importing from France on Celtic while exporting to Great Britain at the same time is
possible when prices differ, but no source shows it at high SNSP: **Assumption**. Whether the 39-bus network can carry
6,976 MW of wind and solar without overloading lines was checked in the first test: it can, with the plants and links
placed as in section 6, item 2 (highest line loading 99%).

**At 100: exports, as at 95 (decided October 2026).** With no units online, SNSP is 100% whatever the links do, so
the choice only sets which link trips exist at 100. Four options were looked at: exports as at 95, links off, mixed
directions, and a random flow in each run. Exports were chosen because:
- **At high wind the links mostly export.** In 2021, while wind was being curtailed, the two links to Great Britain
  exported about 85% and 82% of the time (R16 pp. 4–5). In three real snapshots from March 2024, the links imported
  734 and 980 MW at 37% and 43% SNSP, and were close to zero (−38 MW, a slight export) at 71% SNSP (R4 p. 15).
- **Same link setup as 95,** so the comparison of 95 and 100 (section 7, E2) changes only the units, condensers and
  grid-forming plants.
- **Both kinds of link trip stay at 100:** the Celtic import (frequency falls) and the three exports (frequency rises).

| Part of the balance at level 100 | MW | Source |
|---|---|---|
| Demand | 5,856 | setting 10 |
| Exports on Moyle, EWIC and Greenlink | 3 × 500 = 1,500 | S2, R11 |
| Celtic import | 700 | R1 p. 9 |
| Wind and solar (30–50% of it grid-forming, setting 5) | about 6,700, with about 40 MW of line losses | the rest of the balance: about 36% of the 18.6 GW of 2030 capacity (R12 p. 5). The real 71% snapshot had 3,316 MW of wind and solar (R4 p. 15), about a third of the 10.2 GW of 2025 (R12 p. 5) |

As at 95, Celtic importing from France while the other links export to Great Britain has no source: **Assumption**.
The first test ran 100 with these three links off (5,179 MW of wind and solar), so the export case must still be
checked against the line ratings (section 7, step A1).

**Inertia and a first look at RoCoF** (H = 7.5 s for each unit):

| Level | Unit inertia | + condensers | Total | Swing RoCoF, biggest interconnector lost |
|---|---|---|---|---|
| 75, 80 | 7 units: ~24,800 MVA·s | 4,000 | ~28,800 MVA·s | 500 MW → 0.43 Hz/s |
| 95 | 3 smallest: ~8,900 MVA·s | ~15,000 | ~23,900 MVA·s | 700 MW → 0.73 Hz/s |
| 100 | 0 | ~29,000–33,000 | ~29,000–33,000 MVA·s | 700 MW → 0.53–0.60 Hz/s |

These use the swing equation (MW lost × 50 ÷ (2 × inertia)), before any grid-forming inertia or FFR. Two points:
- **Level 95 has the lowest inertia**, not level 100, because the LCIS Phase 2 condensers arrive between 2030 and 2035.
- The grid-wide RoCoF stays below 1 Hz/s, but the **local** RoCoF next to a trip was 1.3–2.7 times the grid value in
  step 3. At level 95 that gives about 0.9–2 Hz/s at the buses near the trip, so the per-bus alarm will be tested.

**ANDES models** (all in the installed ANDES 2.0.0):

| Part | ANDES model | Note |
|---|---|---|
| Wind and solar, grid-following | `REGCA1` + `REECA1` + `REPCA1` (WECC generic renewable models; `REPCA1` is the plant's voltage control, setting 16) | replaces today's negative-load wind. The low-voltage power logic is switched off (`Lvplsw` = 0): with the ANDES default (`Brkpt` = 1.0 pu) it cut every plant from 411 to about 90 MW at the first dip below 1.0 pu, and voltage collapsed (first test). The plant's MW is kept constant. The voltage control is a pure slope (gain = 0.66 ÷ slope, no integral part): `REPCA1` can only apply a slope through a measured line (`Kc` acts on the line's Q), and the plants are not connected through one |
| Grid-forming inverter | `GENCLS` + `TGOV1N`: a virtual synchronous machine in its simplest form, a voltage source behind a reactance with the swing equation (M = 2H) and a fast droop | Chosen after the first test (section 6). `REGCV1` with its default controller gains lost step with the condensers: its output fell by 1,600 MW after the trip and frequency fell to 46.4 Hz. `REGF2` stopped at 1.26 s; in its source (`regf2.py`, `regf1.py`) the frequency is pulled back to its reference and moves with power only at a power limit, so it is not inertia. No source gives controller gains that would fix `REGCV1`. Representing a VSM by a synchronous-machine model: **Assumption** |
| Battery for FFR | `REGCA1` + `REECA1` + `REPCA1` (plant controller with frequency response: deadband, then `Dup` for falling frequency) | `ESD1` was planned, but in its source (`pvd1.py`) the frequency deadband has its upper edge fixed at 999 Hz, so it only responds to **rising** frequency. Rated for its FFR volume, but at least 10 MVA (our choice): the battery holds bus 7 at its set voltage before the trip (−2.7 to +5.6 Mvar in the level 75 and 80 cases), and at 1 MVA a 0.5 MW FFR draw went over the battery's current limit at start-up (level 80, trip 22). The FFR MW stays capped at the drawn volume by the plant controller's `Pmax`; the change left every other level 75 and 80 run exactly as it was. At 95 and 100 it also charges when frequency rises past 50.2 Hz: `REECA1` fixes the lowest active current at 0 (`Ipmin` in `reeca1.py`), so the script lifts that limit for the battery after start-up. Without this the battery never charged |
| Synchronous condenser | `GENROU` at 0 MW, no governor | a generator with no turbine. Placed at the sites of units that are off, one model per site (it may stand for more than one device). Same H as the units, 7.5 s, so its rating is MVA·s ÷ 7.5: **Assumption** |
| Interconnector | negative constant-power load (as now), tripped by the Toggler | no inertia, as in S2 |
| Offshore wind farm (95, 100) | one 700 MW generator at bus 15 driven by two `REGCA1` parts sharing its output (`gammap`): the part a trip loses (450–700 MW) and the rest | the trip switches off the losing part's `REGCA1`, which stops its injection at once (checked: the RoCoF then matches the swing estimate). Switching off the generator itself, or stepping down its power reference, did not work or took about 100 ms |

---

## 5. Limits to state

- **No real trip recordings at any level, 75% included.** Ireland ran "up to 75% of instantaneous generation" from
  non-synchronous sources in 2024 (R1 p. 4), but the public Irish trips used in step 4 are from 2014–2017
  (performance reports and the 0.1 s recordings in `data/ireland_frequency_0.1s`), when SNSP was lower. So every level
  can only be checked against physics and published studies; the 2014–2017 trips give a rough range only.
- **The grid-forming settings drive levels 95 and 100.** Their share and H are partly assumptions (settings 5 and 6), so
  results there depend on them and must be reported as a range.
- **ANDES is a phasor (RMS) simulator.** EirGrid is building electromagnetic transient (EMT) modelling for grid-forming
  studies (R1 p. 20). Fast inverter control effects are not captured here.
- **The levels are indicative.** R1 calls its future values "indicative" (R1 p. 35, footnote 1).
- **Minimum stable output** comes from a new-plant study (R17, R18), not from the existing Irish units.
- **No reactive power limit on the wind and solar plants.** The Grid Code asks for at least ±0.33 of the plant's rating
  (PPM1.6.3, S9 p. 390). Here the plant's rating is its MW output, and to hold the IEEE bus voltages (section 6,
  item 2) some plants already give up to 0.68 × their MW before the trip, so a ±0.33 limit cannot be applied without
  redoing the voltage set-points. In the level 75 data the largest value in the 500 ms after a trip is 0.70 × MW,
  almost all of it there before the trip. Real plants usually run below their rating, so their limit in Mvar is
  larger than 0.33 × their output.

## 6. Open items before simulating

1. **First test: done** (`high_snsp_first_test.py`, October 2026; results in `data/high_snsp/first_test/`). One trip
   each at levels 75, 80, 95 and 100. The test used one value per setting, each now inside a sourced range in
   section 3.2: grid-forming H 5 s (setting 6), 4% droop (11), droop lag 0.05 s (12), 0.2 pu reactance (13), 80%
   loading (14); FFR trigger 49.9 Hz and 0.15 s lag (9), full at 49.6 Hz (15), 40% of the trip at level 80 (9) and 70%
   at 95 and 100 (9); the battery at bus 7 (our choice). The dataset draws them from the ranges.

   Results after the plants and links were moved (item 2):

   | Level | Runs 6 s | Drift before trip | 500 ms RoCoF, centre of inertia | Per-bus labels | Swing estimate (with grid-forming H) | Lowest f |
   |---|---|---|---|---|---|---|
   | 75 | yes | 0 mHz | 0.49 Hz/s | 0.44–0.48 | 0.46 | 49.44 Hz |
   | 80 | yes | 0 mHz | 0.48 Hz/s | 0.43–0.48 | 0.46 | 49.44 Hz |
   | 95 | yes | 0 mHz | 0.47 Hz/s | 0.42–0.46 | 0.54 | 49.65 Hz |
   | 100 | yes | 0 mHz | 0.36 Hz/s | 0.32–0.42 | 0.42 | 49.69 Hz |

   The grid-forming plants give 290–320 MW within 100 ms of the trip. The battery starts once frequency passes
   49.9 Hz (about 0.3 s after the trip), so it adds little inside the 500 ms window (23–55 MW at 500 ms). No bus reaches
   the 1 Hz/s alarm. `REGCV1` again fails (lowest f 45.7 Hz) and `REGF2` again stops early (1.29 s).
2. **Lines over their rating: fixed.** With the IEEE line ratings (R22, rateA), the first placement (plants at buses
   3, 4, 8, 15, 20, 24, 27, 28, all the same size; links at EWIC 16, Moyle 21, Greenlink 23, Celtic 25) put lines
   around bus 16 over their rating: level 80 up to 126%, level 95 up to 186%. The new placement (our choice, case Edit 7),
   found by power-flow checks over a few hundred layouts:

   - **Plants:** one per IEEE generator, sized like that generator's IEEE dispatch, because the lines were built to carry
     power from those places. Most sit on the network side of the generator's transformer; buses 1, 3, 6, 10, 19, 20,
     22, 23, 27, 29.
   - **Links:** EWIC 14, Moyle 23, Greenlink 25, Celtic 15.
   - **Grid-forming plants:** buses 20 and 10 at level 95; 20, 10 and 29 at level 100.
   - **Plant voltage set-points:** the bus voltages of the original IEEE case (1.00–1.07 pu). At 1.0 pu, the plant at
     bus 19 had to absorb about 900 Mvar against its neighbouring generator, and the run would not start.

   | Case | Highest loading | Lines over their rating |
   |---|---|---|
   | Original IEEE 39-bus | 98% | none |
   | Today's Irish case (SNSP 48.8%) | 68% | none |
   | Level 75 | 105% | 16–17 105%, 4–14 105% (item 4) |
   | Level 80 | 92% | none |
   | Level 95 | 99% | none |
   | Level 100 | 95% | none |

   Bus voltages before the trip are 1.00–1.07 pu, as in the original IEEE case. Level 95 is close to its limit, so
   when the dataset varies demand or wind around these points, some cases will put a line over its rating. **Decision:
   those cases are dropped**, because an operator would not run the grid that way. The check uses the power flow
   before the trip only (lines may go over briefly after a trip; that is real). The number dropped is recorded per
   level, so a level that loses many cases can be spotted. Line loadings
   are written to `data/high_snsp/first_test/lines_<run>.csv`.
3. **Trips of exporting links: included (decided October 2026).** At levels 95 and 100, a trip of a link that is exporting
   (500 MW on EWIC, Moyle or Greenlink) makes the frequency rise. That is a real event, and the target is the size of
   the RoCoF (|RoCoF|) in either direction, so these trips go into the data. Two things must be modelled first, as
   the test only modelled falling frequency:
   - **Wind and solar plants turn down when frequency rises.** The Grid Code droop (setting 8: 4%, ±15 mHz deadband,
     60% of the response within 5 s) acts mainly on over-frequency, because a plant can always reduce its output. The
     test ran them at constant output; the dataset adds the droop for rising frequency only (no upward headroom,
     setting 8).
   - **The FFR device also responds to high frequency** (batteries charge, links export more or import less), from
     **50.2 Hz** (decided October 2026). EirGrid's battery FFR test has a high-frequency trigger of 50.2 Hz and an
     over-frequency trajectory of 0.3 Hz (R5 §9.2, test parameters); links must respond above 50.2 Hz (OC.4.3.4.2.6,
     S9 p. 198). As for falling frequency (setting 9), one device stands for batteries and links together. This
     replaces an earlier mirror of the falling-frequency trigger range (50.015–50.2 Hz), which had no source.

   **Every way the grid pushes back on rising frequency** (looked up October 2026, for A2). An export trip at level 95
   makes frequency rise by roughly 0.25 Hz in 500 ms (swing estimate, section 4), so anything that starts at 50.2 Hz
   acts only at the very end of the label window.

   | Response | What the rules say | In the model now |
   |---|---|---|
   | Inertia of units, condensers and grid-forming plants | physics: they absorb the surplus at once | yes |
   | Grid-forming droop | settings 11 and 12, acts both ways | yes |
   | Synchronous units turn down | governor droop 4%, ±15 mHz (setting in 3.1); from 50.2 Hz a 2–12% droop (default 4%), "down to Minimum Load" (OC.4.3.4.1.7–8, S9 pp. 190–191) | yes, but `VMIN` lets them go to 10% of their rating. At level 95 they already run at their 40% minimum, so by the Grid Code they have no room to turn down: `VMIN` to be set at the minimum |
   | Wind and solar turn down | droop 4% (2–12%) outside the deadband; at least 60% of the response within 5 s and all within 15 s; no added delays (PPM1.5.3.1–3, 1.5.3.9, S9 pp. 374–379); output to zero by FE, 50.5–52 Hz (Table PPM 1.2, p. 377); from 50.2 Hz a 2–12% droop (PPM1.5.3.11, p. 379) | no (A2) |
   | Links export more or import less | links must be able to respond with a ±15 mHz deadband and 4% droop (0.1–12%) both ways, starting within 0.5 s and in full within 10 s (Table OC.4.3.4.2.2, S9 pp. 196–197); from 50.2 Hz "as fast as inherently technically feasible" (p. 197); above 50.2 Hz they must decrease imports or increase exports (OC.4.3.4.2.6, p. 198). The TSO may switch this off (OC.4.3.4.2.8, p. 199). **In practice:** HVDC links are a proven technology for FFR, POR, SOR and TOR1 (R26); EWIC "can provide system services" and is paid for them, so the TSOs buy that much less from others (R27 p. 28); EirGrid's 2030 study counts Moyle, EWIC, Greenlink and Celtic as reserve providers (R28 p. 12); SONI has a reserve test for links with a separate limit for over-frequency response (R29). These are paid reserves for falling frequency; no source says whether the 15 mHz droop is switched on. | falling frequency: yes, inside the FFR device (setting 9 already counts "batteries, HVDC, demand"). Rising frequency: no (A2) |
   | Batteries charge | high-frequency trigger 50.2 Hz, 0.3 Hz trajectory (R5 §9.2) | no (A2) |
   | TSO measures outside the paid services | "wind farm APC (Active Power Control), holding foot-room on conventional generators and over-frequency generation tripping" (R4 p. 11) | APC is the wind droop above; foot-room is the units' room to turn down; tripping acts only at high frequencies the 500 ms window does not reach. Not modelled |
   | Demand | motors take a little more power at higher frequency; there is no paid service, only positive reserves are bought (R4 p. 11) | no: constant-power loads (step 4) |
4. **Level 75: two lines 5% over their rating.** The 75% case runs (6 s, exit code 0, no drift before the trip, RoCoF
   0.49 Hz/s against 0.46 Hz/s from the swing equation), but lines 16–17 and 4–14 are at 105% before the trip. The
   placement in item 2 was searched at levels 80, 95 and 100 only. At 75 the units produce more (1,464 MW against
   1,171 MW) and Greenlink is not there, so more power flows from EWIC (bus 14) into the network. Under the rule in
   item 2 this case would be dropped, so it must be fixed before the 75% data is made (section 7, step A1).
   **Gone with rotating units (October 2026):** the overloads came from always running units 2–8 at outputs in
   proportion to their size. With the units and outputs drawn at random (settings 2 and 3), 1 draw out of 13 was
   dropped in the level 75 data (line 6–11 at 103%), and the 12 kept trips have their highest line at 85–99%.
5. **Level 75 data: made, and the wind and solar plants fixed (October 2026).** `high_snsp_dataset.py`, 44 runs (A5),
   results in `data/high_snsp/level75/`.
   - **First run** (plants as in the first test: ANDES converter lag `Tg` 0.1 s, constant Q; results kept in
     `data/high_snsp/level75_old_plants/`): breaker trips came out up to 1.44 × the swing estimate (unit 2, 118 MW),
     while turbine and link trips were at 0.85–1.04 ×. Cause: when a unit's breaker opens, its voltage support goes
     too, and voltages nearby drop (bus 31 to 0.87 pu). A plant's MW is voltage × current, so the plants lost about
     90 MW for a moment, and with a 0.1 s lag they were slow to recover; the grid lost about 118 + 90 MW, not 118.
     In a turbine trip the unit stays connected and holds the voltage, so this does not happen.
   - **Fix:** setting 16, the WECC converter lag (0.02 s) and the Grid Code voltage control.
   - **Stability test of the voltage control** (4 trips: units 2, 4 and 9 by breaker, EWIC): with slopes of 2–3%, or a
     lag of 0.2 s with slopes up to 4%, the plants' voltage controls pushed against each other and voltages
     oscillated or collapsed (some runs stopped; after the unit 4 trip, voltage fell to 0.6 pu). With slopes of 4–7%
     and a lag of 0.3–0.4 s all 4 trips were stable, at 1.00–1.05 × the swing estimate. Hence the 4–7% and 0.4 s of
     setting 16.
   - **Second run** (same 12 trips, the same draws except the new slope):

     | Check | First run | Second run |
     |---|---|---|
     | Runs that finished, drift before the trip | 44 of 44, 0 mHz | 44 of 44, 0 mHz |
     | Centre-of-inertia RoCoF ÷ swing estimate: breaker trips | 0.98–1.44 | **0.98–1.05** |
     | Same, turbine trips (swing estimate without the tripped unit's H; it stays connected) | 0.85–1.04 | 0.86–0.99 |
     | Same, link trips | 0.95–1.03 | 0.94–0.99 |
     | Highest bus ÷ centre of inertia, without the tripped unit's own bus: breaker | 0.97–2.52 (median 1.36) | 0.98–2.76 (median 1.51) |
     | Same, turbine / link | 0.93–1.33 / 1.01–1.12 | 0.92–1.30 / 1.04–1.13 |
     | Plant MW lost for a moment after a breaker trip | up to about 90 MW | 1–60 MW, back within 5 MW of the start in 0.06–0.08 s |
     | Lowest bus voltage in the 500 ms after a trip | 0.87 pu | 0.89 pu (bus 31, unit 2 breaker trip) |
     | Labels, all buses | 0.094–0.961 Hz/s | 0.092–0.909 Hz/s |
     | Highest label away from the tripped unit's bus | 0.596 Hz/s | 0.536 Hz/s |
     | Realistic ÷ off governors (centre of inertia) | about 0.98 | 0.976–0.997 |

     The local ÷ grid ratio of 0.98–2.76 is close to the 1.3–2.7 of step 3. No bus reaches the 1 Hz/s alarm; the
     highest is the tripped unit's own bus in the unit 9 breaker trip (0.91 Hz/s). The run takes about 11 s per run
     (7 min 51 s for the 44).
6. **Level 75 against the step 4 data and the real Irish trips (October 2026).** `level75_checks.py`; figure
   `figures/level75_checks.png`. Values are median (lowest–highest).
   - **Against the step 4 data** (today's Irish case: 300 trips, each run 4 ways, `data/simulated/`):

     | | Step 4 | Level 75 |
     |---|---|---|
     | MW lost, unit trips | 292 (144–463) | 195 (118–314) |
     | Inertia left after the trip | 20.6–32.4 GW·s | 24.7–29.6 GW·s |
     | Centre-of-inertia label ÷ swing estimate: breaker | 1.02 (0.96–1.10) | 1.01 (0.98–1.05) |
     | Same, turbine | 0.92 (0.88–0.97) | 0.89 (0.86–0.99) |
     | Turbine ÷ breaker label, same trip | 0.90 (0.85–0.96) | 0.89 (0.85–0.96) |
     | Realistic ÷ off governors, same trip | 0.98 (0.96–1.00) | 0.99 (0.98–1.00) |
     | Highest bus ÷ centre of inertia, without the tripped unit's bus: breaker | 1.12 (0.94–2.06) | 1.51 (0.98–2.76) |
     | Same, turbine | 1.11 (0.94–1.33) | 1.05 (0.92–1.30) |
     | Tripped unit's bus ÷ centre of inertia: breaker | 2.67 (1.69–5.24) | 3.08 (2.15–4.51) |
     | Labels, all buses | 0.095–2.04 Hz/s | 0.092–0.91 Hz/s |

     - **Same physics:** the grid-wide ratios (label ÷ swing, turbine ÷ breaker, governors) match step 4 to within
       about 0.03.
     - **Lower labels because the trips are smaller, not because of inertia.** Level 75 units run from 40% of their
       rating with the rest split at random (setting 3), so the median trip is 195 MW against step 4's 292 MW (drawn at
       50–100% of the rating). The inertia is about the same: 7 units and Moneypoint give 24.7–29.6 GW·s, inside the
       range of step 4, which scaled all 10 units between the 23 GW·s floor and full.
     - **Wider local spread** (highest bus ÷ centre of inertia, median 1.51 against 1.12). In the trips of units 4, 6
       and 10 the highest label was at the terminal bus of a nearby unit that was off (units 5, 7 and 1): 2.71, 1.74
       and 1.58 × the centre of inertia. With no machine there, nothing holds that bus's frequency. In step 4 all 10
       units were always online. This is the expected effect of fewer units online; the top value, 2.76, is at the
       upper end of the 1.3–2.7 measured in step 3.
   - **Against the real Irish trips of 2014–2017** (rough range only: one meter in Dublin, 100 ms values, no inertia
     published; `data/training/step4/irish_test.csv`). Compared per MW lost, with the simulated label at the centre of
     inertia (the Dublin meter is not at the tripped unit) and realistic governors:

     | | Trips | MW lost | Label per 100 MW lost (Hz/s) | MW lost × 50 ÷ (2 × label) |
     |---|---|---|---|---|
     | Real generator trips | 21 | 180–477 | 0.06 (0.00–0.11) | 44 GW·s (from 22.5) |
     | Real link trips | 4 | 220–500 | 0.05 (0.05–0.06) | 48 (39–54) GW·s |
     | Level 75 (unit and link trips) | 22 | 118–500 | 0.08–0.10 | 24–31 GW·s |
     | Step 4 | 600 | 144–463 | 0.07–0.13 | 20–35 GW·s |

     The real trips fell about 35% slower per MW than level 75 (median 0.06 against 0.09–0.10 Hz/s per 100 MW); only
     the steepest real trips (0.11) reach the level 75 range. That is the expected direction: SNSP was lower in
     2014–2017 (section 5), so more units were online, and the loads in the model have no inertia of their own
     (constant power, as in step 4). The 0.00 is 05/06/2016 (label 0.02 Hz/s), the trip flagged in step 4b. So level 75
     sits at the steep end of the real range, as a grid with less inertia should.
7. **Levels 95 and 100: lines with the links exporting, and the offshore farm's bus (October 2026, power flow only,
   rateA as in item 2).** Search scripts in the scratchpad. **Decided October 2026:** Celtic at bus 26, offshore farm at bus 15 running at 700 MW (a trip loses 450–700 MW of it, section 3.3), and the grid-forming share set by which plants are grid-forming.
   - **Level 100 is over its line ratings as decided in section 4, whatever the offshore bus.** With the grid-forming
     MW put on the grid-forming plants only (buses 20, 10 and 29, as in the first test), line 16–19 reaches 109% at a
     30% share and 130% at 50%. With the grid-forming share not moving any MW, line 2–25 reaches 148%: Greenlink
     exports 500 MW at bus 25 while unit 8 next to it is off (it runs at level 95, which stays at 85%).
   - **Free to move:** Celtic (used only at 95 and 100, so no data changes) and the offshore farm. EWIC, Moyle and
     Greenlink stay, as the level 75 and 80 data use them. All 16 free buses for Celtic × 15 for the offshore farm ×
     both levels × 450 and 700 MW were tried, with the grid-forming share not moving any MW.
   - **Best layout: Celtic at bus 26, offshore farm at bus 15.** Level 100: 92–99% for 450–700 MW. Level 95: 98.9%
     at 700 MW, but 100.1–100.4% (line 25–26, 591 MW on a 600 MVA rating) below about 530 MW, so those draws would
     be dropped. Without the offshore farm both levels are over (112%, 116%): the farm feeds the exports locally.
   - **It needs the grid-forming share to be set by which plants are grid-forming**, each plant keeping its MW, so
     the share does not move power between buses. The share then comes in steps of one plant (5.5–13% each).
   - **With the farm always at 700 MW before the trip**, every draw fits: level 95 98.9%, level 100 99.0%. A bigger
     farm does not fit: at level 100 line 14–15, next to the farm, rises with its size and is at 99% at 700 MW.

---

## 7. Plan: from the 75% data to the 100% data

Each part is done in order; a part starts only when the one before has passed its checks.

### A. Before any dataset (once)

| # | What | Why |
|---|---|---|
| A1 | **Fix the level 75 line overloads. Done (October 2026) without a new search:** rotating units removed them (section 6, item 4). Levels 95 and 100 with exports: checked, level 100 was over; fixed by the layout in section 6, item 7 (decided October 2026). | The base case of the baseline level is over its line ratings, so most 75% runs would be dropped by the rule in item 2, and the ones kept would lean towards lighter flows. |
| A2 | **Model the response to rising frequency** (item 3): over-frequency droop on the wind and solar plants, and a high-frequency trigger on the battery. The full list of responses is in item 3: batteries and links respond to rising frequency through the FFR device from 50.2 Hz (item 3, decided October 2026), as they do to falling frequency (setting 9). Wind and solar turn down with a lag drawn from 0.15–5.5 s (setting 8, decided October 2026). The units' lower limit is set at their minimum stable output, as the Grid Code says (item 3). | Exporting-link trips at 95% and 100% are in the data. Without these responses the frequency would rise with nothing pushing back, which no real grid does. |
| A3 | **Model every trip type in section 3.3:** unit trips (breaker or turbine, as in step 4), interconnector trips (import and export), and the offshore wind farm trip (a separate 450–700 MW wind plant switched off) at 95 and 100. | The test only tripped links. The model must see every kind of event it will meet, and the unit trips link the new data to step 4. |
| A4 | **The 100% balance. Settled (October 2026):** EWIC, Moyle and Greenlink export 500 MW each and Celtic imports 700 MW, as at 95 (section 4). | Otherwise the 100% data has only one kind of link trip. The test ran 100 with these links off, so this goes into the A1 line check. |
| A5 | **Number of runs. Settled (October 2026).** Level 75: **one run per condition, 44 runs**: which unit trips (10, setting 2) × trip type (breaker, turbine) × governors (off, realistic) = 40, plus the 2 links (EWIC, Moyle) × governors = 4. The versions of one trip (trip type, governors) share every other drawn setting, so the 44 runs are 12 different trips. Levels 80, 95 and 100: **about 220 each** (5 × 44), in whole rounds of the conditions below so every condition appears equally often: **80: 230** (5 rounds of 46; 220 is not a whole number of rounds), **95: 220** (10 rounds of 22), **100: 220** (44 rounds of 5). That is 714 runs in all; the 670 still to make take about 2 h at 11 s per run (levels 95 and 100 have more models, so maybe longer). They are 65, 80 and 220 different trips. More runs are added later if a learning curve (half the data against all of it) shows the model still gains from more. **Doubled on 28 October 2026 (section 8, F1): 88, 460, 440 and 440 runs**, in `data/high_snsp/level<level>_x2/`. Conditions at each level: 80: 46 (10 units × 2 × 2, 3 imports × 2); 95: 22 (3 units × 2 × 2, Celtic × 2, 3 exports × 2, offshore wind × 2); 100: 5 (Celtic, 3 exports, offshore wind; no units, so no governors or trip types). Settings with a range (unit outputs, FFR, grid-forming) are drawn at random in every run and are not conditions. | One run per condition at 75 covers every kind of event once. The multiple sets how much each level counts in training and the run time. |
| A6 | **Write the dataset code** (`high_snsp_dataset.py`). For each run: draw every setting in section 3.2 at random (fixed seed), build the case, run the power flow, drop the run if a line is over its rating (and count it), simulate, compute the per-bus labels (worst 500 ms rolling RoCoF, 0–500 ms after the trip), and save. Same format as the step 4 data (16 PMUs, 0.5 s before to 1.5 s after the trip, 10 ms), plus the level, the MW lost, the inertia (units, condensers and grid-forming H), the swing RoCoF, and every drawn setting. | Same format, so `training_views.py` and the transformer work unchanged. A fixed seed makes every run repeatable, and saving the settings lets results be explained afterwards (for example, which grid-forming settings give the steepest RoCoF). |
| A7 | **Pilot: about 20 runs per level**, all four levels, then check them as in B2. | Finds crashes, start-up failures (like the 900 Mvar one in item 2), high drop rates and odd labels in minutes, before a run of hours. |

### B. Level 75: the baseline

| # | What | Why |
|---|---|---|
| B1 | **Generate the 75% data: 44 runs** (A5). **Done (October 2026), section 6 item 5.** 7 units online, rotating (setting 2), Moneypoint, EWIC and Moyle importing, no grid-forming, FFR 0–75% of the trip. | It is the level closest to today's grid, and the same kind of grid as the step 4 training data (7 units, no grid-forming), so it links the new data to the data already validated. Every later level is compared with it. |
| B2 | **Check the 75% data. Done (October 2026), all pass:** drift, swing estimate, local ÷ grid and runs dropped (section 6 item 5); against the step 4 data and the 2014–2017 Irish trips (section 6 item 6). The full list: no drift before the trip; centre-of-inertia RoCoF against the swing equation (as in step 1); local ÷ grid RoCoF against the 1.3–2.7 of step 3; label spread against the step 4 data; number of runs dropped; the 2014–2017 Irish trips as a rough range only. | An error in the baseline would carry into every comparison after it. |

### C. Level 80

| # | What | Why |
|---|---|---|
| C1 | **Generate the 80% data** (runs: A5). 7 units at lower output (rotating, each at 40% or more), Greenlink added (1,400 MW of imports). **Done (October 2026):** `high_snsp_dataset.py 80` (5 rounds, 230 runs, 65 trips; `80 1` runs the first round only, as in the pilot), results in `data/high_snsp/level80/`. 107 of the 120 sets of 7 units can all run at 40% or more; the units then run at 40–42% of their rating. The first full run lost one trip (4 runs) at start-up to the battery's 1 MVA minimum rating (section 4, ANDES models); with 10 MVA all 230 runs finish. Run time varied with the computer's load: 4–17 s per run (16 min for the 230 in the end). | The smallest change from 75: the same units and no grid-forming, so for the same units online any difference comes from the SNSP rise alone. |
| C2 | **Check 80 against 75:** for the same MW lost and the same units online the RoCoF should be about the same (same inertia); unit trips are smaller (lower output). Plus the B2 checks. **Done, all pass (October 2026),** `level80_checks.py`, figure `figures/level80_checks.png`. B2 checks: 230 of 230 finished, no drift, no draw dropped (highest line 77–96%). Against 75 (median, lowest–highest): centre-of-inertia label ÷ swing 1.00 (0.97–1.05) breaker, 0.89 (0.85–0.99) turbine, 0.99 (0.95–1.02) links, against 1.01, 0.89 and 0.96 at 75; turbine ÷ breaker 0.88 against 0.89; governors 0.98–1.00 at both. Unit trips are smaller, 116–209 MW (median 173) against 118–314 (195). Inertia left 23.8–26.8 GW·s against 24.7–26.8 (the sets that pass the 40% rule lean to smaller units), so a little more RoCoF per MW at the top (breaker: 0.09–0.11 Hz/s per 100 MW against 0.09–0.10). Highest bus ÷ centre of inertia (breaker, tripped bus left out) 0.96–2.89, median 1.32; tripped bus 2.04–4.64. Labels 0.085–0.915 Hz/s; **no run reaches 1 Hz/s at any bus at 75 or 80**, so the alarm cases can only come from levels 95 and 100. "Same units online" is tested through label ÷ swing, since random draws share almost no set of units between the levels. | Shows that the model reacts to a higher SNSP the way the physics says it should. |

### D. Level 95

| # | What | Why |
|---|---|---|
| D1 | **Generate the 95% data** (runs: A5). 3 units, Moneypoint and LCIS Phase 1, grid-forming 0–20%, FFR 60–80% of the trip, exports, rising-frequency trips, offshore wind trips. **Code ready, pilot done (October 2026):** `high_snsp_dataset.py 95` (10 rounds, 220 runs). Pilot, round 1 (22 runs, 8 trips): all finished, no drift, no draw dropped; centre-of-inertia label ÷ swing 1.00–1.03 (breaker), 0.88–0.99 (turbine), 0.90–1.00 (links: the export trips are lower, as wind and solar turn down, by a median 69 MW at 500 ms), 0.97–0.98 (offshore); highest bus 0.98 Hz/s (Celtic trip); grid-forming share 0–17%. **Full run done (October 2026):** 220 of 220 finished (80 trips), no drift, no draw dropped, 34 min (run alongside level 100). Centre-of-inertia label ÷ swing (lowest / median / highest): units 0.86 / 0.98 / 1.03, links 0.83 / 0.96 / 1.00, offshore 0.85 / 0.97 / 1.01; the lowest are runs where fast responses add or remove power inside the 500 ms (D2). Grid-forming share 0–18%, inertia left 20.5–35.4 GW·s. Highest bus 0.98 Hz/s (bus 26, Celtic); 16 runs over 0.9 Hz/s at some bus, **none over 1 Hz/s**. | The level with the lowest inertia (section 4), so the one where the 1 Hz/s alarm matters most; and the first with grid-forming plants. |
| D2 | **Check the 95% data:** the B2 checks, with the swing estimate including the grid-forming H; how much the RoCoF changes with the grid-forming settings (share, H, droop speed); that the battery and the wind plants push back in rising-frequency trips; number dropped (lines are at 99% in the base case). **Done (October 2026),** `level95_checks.py`, figure `figures/level95_checks.png`. B2: 220 of 220 finished, no drift, no draw dropped (highest line 83–86%), turbine check passes, governors 0.99–1.00. Swing estimate (lowest / median / highest): with the grid-forming H 0.90 / 1.00 / 1.03 (breaker), 0.86 / 0.91 / 0.99 (turbine), 0.83 / 0.96 / 1.00 (links), 0.85 / 0.97 / 1.01 (offshore); with it left out the median falls to 0.79–0.86, so **the grid-forming H must be counted as inertia**. Grid-forming settings: once its H is counted, the share explains nothing more (label ÷ swing median 0.96–0.97 in every 5% band, Spearman 0.01); H, droop and xd1 at most 0.18; droop lag 0.30 in falling trips (a fast droop lowers the RoCoF a little). The low ratios come from the fast responses inside the 500 ms: the battery's FFR in falling trips (Spearman −0.64 with battery MW at 500 ms) and the wind and solar droop in rising trips (0.83 with its lag; plants turned down in 60 of 60 export trips, median 45–65 MW, up to 209 MW). The battery's rising trigger (50.2 Hz) is reached 390–820 ms after the trip, so it charges only after the 500 ms (at most 0.6 MW at 500 ms): in the label window the push-back is the wind and solar. Labels 0.07–0.98 Hz/s, 16 runs over 0.9 Hz/s, none over 1 Hz/s; highest bus 0.97–0.98 Hz/s, bus 26 in Celtic trips. Against 80 the RoCoF per 100 MW is the same (0.08–0.10 Hz/s), and the unit trips are smaller (114–154 MW). | The grid-forming settings are partly assumptions (section 5), so their effect must be shown and reported as a range. |

### E. Level 100

| # | What | Why |
|---|---|---|
| E1 | **Generate the 100% data** (runs: A5). No units, all LCIS condensers, grid-forming 30–50% (one of them is the slack), FFR 60–80%, EWIC, Moyle and Greenlink exporting and Celtic importing (section 4). **Code ready, pilot done (October 2026):** `high_snsp_dataset.py 100` (44 rounds, 220 runs). Pilot, 4 rounds (20 runs): all finished, no drift, no draw dropped; label ÷ swing 0.87–1.01; highest bus 0.86 Hz/s; grid-forming share 30–49%; inertia left 37–57 GW·s (condensers plus grid-forming H). The first pilot let the share fall to 27%; plants are now added until it reaches the range. **Full run done (October 2026):** 220 of 220 finished, no drift, no draw dropped, 31 min. Label ÷ swing (lowest / median / highest): links 0.79 / 0.98 / 1.01, offshore 0.80 / 0.99 / 1.01 (lowest again where fast responses act inside the 500 ms, E2). Grid-forming share 30–49%, inertia left 35.8–64.8 GW·s. Centre-of-inertia label at most 0.47 Hz/s; highest bus 0.90 Hz/s (bus 26), **none over 1 Hz/s**. | The level with the most assumptions and the furthest from any real data. It relies on the grid-forming model checked at 95. |
| E2 | **Check the 100% data:** the B2 checks; against 95, the RoCoF for the same trip should be lower (more inertia, section 4). **Done, passes (October 2026),** `level100_checks.py`, figure `figures/level100_checks.png`. B2: 220 of 220 finished, no drift, no draw dropped (highest line 94–97%). Same trips against 95 (links and offshore, 95 with governors off only): inertia left median 44–49 against 27–29 GW·s; centre-of-inertia label per 100 MW **0.56–0.65 times level 95** for every trip (EWIC 0.25 against 0.42 Hz/s median, Celtic 0.36 against 0.60). Label ÷ swing median 0.95–1.00 (0.57–0.64 with the grid-forming H left out). Fast responses as at 95: battery MW at 500 ms −0.49 (falling trips), wind and solar droop lag 0.57 (rising), plus the grid-forming droop lag 0.57 (falling) and 0.32 (rising), which matters more here as the plants make up 30–49%. Rising trips are slower (50.2 Hz reached after 610–1,540 ms, never in 3 runs), so the plants turn down less by 500 ms (median 16–21 MW). The local spread is wider than at 95 (highest bus ÷ centre of inertia median 1.05–2.13 against 0.97–1.59), probably because with no units the inertia sits only at the condenser and grid-forming sites (not tested). Highest bus 0.90 Hz/s (bus 26, Celtic); none over 1 Hz/s. | Confirms the order of the levels found in section 4 and in the test. |

## 8. Training plan (revised 28 October 2026; the first plan's code written, never finished)

**What changed on 28 October 2026 (decided by the user).** The first plan (kept below as "first plan") trained on the
step 4 data and the four levels together, with no position input. Its training was stopped three times by Claude Code
for low memory and once by the user, and saved nothing. It is replaced by the plan in the table: the **main model is
a spatio-temporal transformer** that knows how far each PMU is from the trip, trained on the **four levels only**,
with **twice the runs**. The step 4 models (trained in `step4_training.ipynb`) stay as they are and keep one job: the
test on real Nordic and Irish trips. The report is IEEE LaTeX and follows the structure of the user's nadir paper
(`nadir_report_ieee.pdf`: research question and sub-questions, ablations, baselines, error analysis). That paper is
unpublished, so it is a template only and is **never cited**.

The stress set (section 3.3) comes **after** training: the main data has no run over 1 Hz/s at any bus (D2, E2), so a
model trained first and then tested on the stress set gives an honest test of the alarm on events it has never seen.

| # | What | Why |
|---|---|---|
| F1 | **Data: the four levels only, each doubled.** 75: 88 runs, 80: 460, 95: 440, 100: 440 (1,428 runs). Made with `high_snsp_dataset.py <level> <2 x rounds> x2`, saved in `data/high_snsp/level<level>_x2/`. The seed is the level, so each new folder starts with the old runs and adds the same number of new draws; the first half is checked against the old folder before use. **Made and checked (28 October 2026):** 88, 460, 440 and 440 runs, all finished, no drift; the first half of each folder equals the old one (labels within 1e-12 Hz/s); one draw redrawn (level 75). No centre-of-inertia label over 1 Hz/s (highest 0.73, level 95); per-bus labels over 1 Hz/s only at the tripped bus 38 in two level 75 breaker runs (1.15 Hz/s, COI 0.27); away from the tripped place at most 0.54-0.74 Hz/s. The step 4 data is **not** in this training. | The main model is about the future grid. On the levels alone the training set was small (302 samples, 126 for the level 100 test), so the runs are doubled (A5: simulation is cheap, about 30 min per 220 runs). Decided by the user. |
| F2 | **Split by trip, within each level:** 80% training, 20% held out, fixed seed, as before. All versions of one trip go to the same side. | As before: versions of one trip share every drawn setting. |
| F3 | **Extra test: level 100 held out completely.** A second training on levels 75–95 only, tested on all 440 level 100 runs. Nothing is chosen or tuned on it. | Level 100 has the most assumptions and no real data (E1). Decided by the user. |
| F4 | **Target (unchanged): the worst 500 ms rolling RoCoF at each bus in the first 500 ms after the trip.** One fixed answer per bus per trip; the model guesses it again at every "now" (0–500 ms) with more data. In step 4, 85% of the bus labels are reached at 500 ms; 13% at 10–50 ms (the tripped bus in every breaker trip, and buses close to it: the frequency jumps at the trip); 2% at 200–400 ms. Whether the worst has already passed at "now" is reported from the labels in the error analysis, not as a model output. | Matches the 500 ms window of the EirGrid RoCoF limit and of steps 1–4. A "next 500 ms from now" target was considered and not chosen (Decided by the user). |
| F5 | **Main model: the step 4 transformer with the swing RoCoF (model A) plus a distance input.** Each token gets a fifth value: the **electrical distance from its PMU to the tripped place** (unit, link or offshore farm bus, `trip_bus` in `events.csv`). One fixed table, computed once from the line data of `ieee39_ireland.xlsx` (full network, all lines in service), **Assumption**: the units online change it a little from run to run. **Built (28 October 2026):** `distance_table.py` → `data/high_snsp/electrical_distance.csv` (39 × 39). d(i, j) = \|Z_ii + Z_jj − 2 Z_ij\|, with Z the pseudo-inverse of the admittance matrix of the lines and transformers (series r + jx only, taps taken as 1, 100 MVA base); this needs no ground reference, so generators, loads and line charging are left out (**Assumption**). Range 0.002–0.128 pu. Check on the saved levels (tripped bus left out): bus label ÷ centre-of-inertia label falls with distance, Spearman −0.30 (75), −0.31 (80), −0.17 (95), −0.20 (100); median ratio 1.06 / 1.01 / 0.96 / 0.96 within 0.03 pu of the trip against 0.92–0.93 beyond 0.09 pu. A real but modest effect: distance to the trip explains only part of the spread between buses. The distance is never blanked. Outputs, quantiles and the 1 Hz/s alarm on the 80% quantile as before. | The step 4 model knows *when* each reading was taken but not *where*: its PMU slot is a random number per view, and its only place information is "at the tripped bus or not". So "spatio-temporal" was weak. Distance encodes space the way time is already encoded. Distance, not a bus number or (x, y) position: the case has no coordinates (all 0), frequency spreads along the lines, not by map distance, and a fixed bus label is easy to memorise. |
| F6 | **Ablations** (one seed each at first, more if time allows): (a) the main model **without distance**, (b) the main model **without the swing RoCoF** (model B). Same data, same split. | (a) shows whether knowing "where" helps; (b) whether the swing input helps, as in step 4. |
| F7 | **Held-out trip place test.** One training with every trip of one unit and every Celtic trip left out, tested on those trips. | There are only about 14 trip places (10 units, 4 links, the offshore farm), and the held-out trips of F2 happen at the same places as the training trips. So a model that memorised places would also score well on F2. This test shows whether the model reads the signals or remembers the places. If it fails, record frequency at all 39 buses (more distances per trip) and simulate again. |
| F8 | **Baselines B1–B4 (decided 28 October 2026, replacing "re-run Chen and Jawad as published"):** each answers one question with exactly the transformer's samples, split, labels, test views, noise and ±10% input errors. **B1 swing equation** (no training, one grid-wide value). **B2 relay so far** (no training): the larger of the worst 500 ms reading measured so far and the average RoCoF since the trip; the reference for time saved. **B3 static XGBoost** (the approach of Chen 2020 / Jawad 2023 on our inputs): swing RoCoF, distance, at the tripped bus, time step. **B4 anytime XGBoost:** B3 plus hand-made PMU features up to "now" (latest change, average slope, last-100 ms slope, worst so far; number of PMUs, mean and largest change across PMUs). B3 and B4: 5 quantiles (XGBoost quantile loss), label ÷ swing, 20 random views per training trip, Chen's settings (160 trees, depth 5, learning rate 0.1), untuned. **Plus P1-P3 (decided 28 October 2026): the published methods as faithful as our data allows**, next to B1-B4: **P1 Chen 2020** (XGBoost reg:gamma, 160 trees, depth 5, rate 0.1, gamma 0; Pearson screening, threshold 0.1 = Assumption; min-max; one model per bus; inputs: total load, P of each unit before/after, inertia per machine site, shortfall per source and total; missing: bus V and angle before/after, generator Q); **P2 Jawad 2023** (KNN k=5 distance, RF 100/depth 5/min split 2, XGBoost 100/depth 3/rate 0.1 -> network with 8 hidden layers, width 64 = Assumption; min-max on inputs and labels; inputs: dispatch and reserve per unit, total inertia, loss size); **P3 Kilembe 2025** (one MLP per bus, 3x100 ReLU, alpha 0.001, 1,000 iterations = the values their grid search chose, not re-searched; StandardScaler; inputs: demand, wind/solar output, unit set points, tripped unit, unit ratings). Ours for all: labels, per-bus target, split by trip, +-10% on MW lost and inertia where they are inputs (dispatch known). Code: `baselines.ipynb` (xgboost 3.4.1 and scikit-learn 1.9.1 added to the project); `training_views.py` views now also return `mw` and `inertia` (draws unchanged). Smoke test with 2 draws per trip: every cell runs, about 1 min. | Re-running Chen and Jawad as published would compare different information (no PMU data), different targets (one grid-wide value; Jawad's RoCoF is the swing formula of its own inputs) and no "now", so a gap would not measure the method. B4 is the fair test of attention: same information, no attention. Chen and Jawad are cited as the origin of B3; their printed errors are discussed, not compared. |
| F9 | **Real trips:** the step 4 models A and B stay the test on the real Nordic and Irish trips (results already in `data/training/step4/`). The main model is not run on them: their meters are not at our buses, so they have no distance. Steps 1–3 and `nordic_fingrid_andes.ipynb` stay the evidence that ANDES behaves like a real grid. | No tuning on the real trips (step 4 rule). |
| F10 | **Report per level** on the held-out trips: error, how often the label is under the 80% quantile (should be about 80%), false alarms; and per "now" (0–500 ms), per inertia, rising against falling frequency. | The levels differ (D2, E2), so one average would hide a level the model does badly on. |
| F11 | **Noise sweep, at test time only:** PMU noise 0, 1, 5 and 10 mHz on the held-out trips, no retraining. Training noise stays as in `training_views.py` (meter 0.5–1.2 mHz, measured on the Nordic and Irish recorders; PMU 1 mHz, **Assumption**). | Shows how accuracy falls with measurement noise. |
| F12 | **Stress set and use in operation** (after training): double trips, north–south split, inertia below the policy floor (section 3.3). Alarm precision and recall, and **time saved**: when the alarm (80% quantile over 1 Hz/s) fires, against when the measured 500 ms RoCoF first shows more than 1 Hz/s (the earliest a RoCoF relay can act). The use is next to automatic actions only (protection, FFR, battery triggers): in 0–500 ms there is no time for a person to act. | The alarm cannot be tested on the main data (no run over 1 Hz/s). |
| F13 | **Learning curve:** train on half of the training trips and on all of them; if the error still falls clearly, make more runs. | Settles whether the doubled runs are enough. |
| F14 | **Literature search: done (28 October 2026, web search; paywalled IEEE Xplore / ScienceDirect full texts and Chinese-language papers only partly read).** No paper found that uses a transformer (or any attention model) to predict **per-bus** RoCoF from **PMU data as it arrives**, and none with **quantile** (uncertainty) outputs for RoCoF. Closest work: (1) **per-bus RoCoF, but before the trip:** Kilembe, Hamilton, Papadopoulos, IJEPES 170 (2025) 110885 (one MLP per bus and metric, 500 ms RoCoF, modified IEEE 39-bus, operating-point inputs; saved as `Kilembe_..._IJEPES_2025_claude.pdf`); Tuo and Li, arXiv:2208.08028 (2022) (DNN, highest nodal RoCoF, IEEE 24-bus, for unit commitment). (2) **per-bus from measurements, nadir only:** Chamorro et al., ISIE 2020 (NAR ANN, Nordic 32, needs frequency at every bus). (3) **attention and RoCoF, system level:** Yan et al., Entropy 27(11):1145 (2025) (MLP-GRU-attention with a physics loss, WAMS snapshots, one system RoCoF and nadir, IEEE 39-bus). (4) **transformers near the problem:** frequency stability classification or index with a Vision Transformer (Liu et al., Entropy 2022; a Chinese ViT paper, 39-bus); Temporal Fusion Transformer frequency forecasting in normal operation (ACM e-Energy 2024); transformers for transient stability, post-fault voltage (glassoformer, arXiv:2201.09145), generator dynamics (arXiv:2512.20970) and PMU anomaly detection (BiGAN, arXiv:2509.25612). (5) **system-level learned RoCoF/nadir:** Chen 2020 (XGBoost), Jawad 2023 (ensemble), ZHAW ANN with pre-disturbance data (2025), Jiang, Li, Van Hentenryck DNN for FCOPF (arXiv:2502.15641), CNN (Lin 2019/2021), ConvLSTM nadir (Chen 2021), deep RNN nadir (Chalmers thesis). **Novelty claim to use:** the combination, not "first transformer for RoCoF": per-bus worst 500 ms RoCoF, from PMU data as it arrives (anytime), with attention over PMUs and time plus electrical distance, quantile outputs for an alarm, and a simulation model validated against real trips. "To our knowledge" wording; a check in Scopus / IEEE Xplore with college access is still advised. | A claim of "first" needs a search, not an impression. The attention-based system-level RoCoF paper (3) rules out "first attention model for RoCoF". |
| F15 | **Running the training:** the user runs the notebook in VS Code ("Run All"), not as a Claude Code background job, which is stopped when memory is low. The notebook prints one line per epoch and saves the best model as it goes, so a stopped run loses little. | Three runs were lost to the memory stop. |

**First plan (October 2026, replaced; kept for the record).** Data: step 4 (300 trips, 1,200 runs) and the four levels
(377 trips, 714 runs), split by trip 80/20; models A and B as in step 4, no position input; level 100 held-out test; the
real trips with the new models. Code: `high_snsp_training.ipynb` (main training 908 samples, held out 226; level 100
test: training 732, held out 182, tested on 220). `training_views.andes_view` was changed then to take links and the
offshore farm as breaker trips (`has_turbine` False); that change stays. The old notebook is kept as the record of
the first plan.

**Code for the new plan (28 October 2026):** `spatiotemporal_training.ipynb`, six trainings (main, no distance, no
swing, no level 100, no trips at unit 8 or Celtic, half data), results per level, "now", distance band and rising
frequency, the noise sweep, and the "worst already passed" table; output in `data/training/spatiotemporal/`. Model and
training settings as step 4; the token gets a fifth value, the distance (÷ 0.05). A checkpoint is saved after every
epoch and a stopped training carries on from it; a finished training is loaded, not retrained. `training_views.py`:
each view now also returns `buses` (which PMU each slot is) and `pad_batch` takes 4 or 5 values per token; the random
draws are unchanged, so step 4 views are identical. Smoke test (old level folders, tiny sets, 2 epochs): every cell
runs, and a training stopped mid-epoch carries on from the last checkpoint. Baselines (F8) come in a separate notebook.

**Checks before coding: done (October 2026),** with a read-only script on the saved data (not kept in the project).
Done for the first plan; items 1–4 hold for the doubled data too (same script, same seeds). Item 5 was about the step 4
data, which the new plan leaves out.

1. **Window: passes.** The level traces run 0–2.6 s with the trip at 1.0 s (row 100), the same trip row as step 4,
   so rows 50–250 give the step 4 window (201 rows, 0.5 s before to 1.5 s after). On the cut traces
   `training_views.pmu_labels` gives back the labels in `events.csv` exactly (largest difference 1e-16 Hz/s) at all four
   levels; no gaps, flat before the trip. The bus frequency jumps in the first 10 ms after a breaker, link or offshore
   trip (up to 0.37 Hz at the tripped bus, median 0.07–0.15 Hz at the others); step 4 has the same jump (up to 0.80 Hz),
   so the data match. Turbine trips have no jump.
2. **Turbine trips: pass.** `high_snsp_dataset.py` makes them as `simulated_dataset.ipynb` does (breaker kept closed,
   turbine power set to zero at the trip, the tripped unit's governor switched off), so the 0–0.4 s run-down of
   `training_views.py` applies unchanged. Every unit trip has a breaker and a turbine run for each governor setting
   (20, 100 and 60 pairs at 75, 80 and 95); turbine power at 100 ms at most 4e-8 MW; turbine ÷ breaker 0.89–0.92 (step 4:
   0.89). **For the code:** links and the offshore farm have no turbine version, and `andes_view` picks "turbine" at
   random for every sample, so those trips must always be taken as breaker trips.
3. **Rising frequency: new, as expected.** 60 of 220 runs at 95 and 132 of 220 at 100 (10% of all runs); in all of them
   every PMU is going up at 500 ms, and no falling run has a PMU going up. Step 4 has none. Rising labels at most
   0.61 Hz/s. The labels and the meter label take the size of the change, so they work unchanged; the model sees
   positive frequency changes for the first time. Reported apart in F6.
4. **Tripped bus: passes.** Slot −1 (no PMU at the trip) for EWIC (bus 14), the offshore farm (15), Moyle (23) and
   Greenlink (25); every other slot matches its bus (Celtic, bus 26, slot 15; units, slots 0–9). Step 4 trips are units
   only (slots 0–8).
5. **Weighting: Assumption kept, no weighting at first.** Share of the 1,914 runs: step 4 62.7% (300 trips), level 75
   2.3% (12), level 80 12.0% (65), level 95 11.5% (80), level 100 11.5% (220). So today's grid is most of the data;
   F6 (per-level results) shows whether a level then does badly. *(First plan only; in the new plan the shares of the
   1,428 runs are 75: 6%, 80: 32%, 95: 31%, 100: 31%, still without weighting, **Assumption**.)*
