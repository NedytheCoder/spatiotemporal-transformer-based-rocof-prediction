# RoCoF prediction per bus (MSc project)

Predicts the worst 500 ms RoCoF (rate of change of frequency) at 16 PMU buses after a trip, updated from 0 to 500 ms
as readings arrive, with five quantiles (10, 20, 50, 80, 90%). The grid is an IEEE 39-bus case calibrated to the
All-Island (Ireland) system, simulated in ANDES at four SNSP levels (75, 80, 95, 100%). The report is in `report/`.

## Where the data is

The `data/` folder (about 1.6 GB) is **not in this repository**. It is too large for GitHub (two files are over
100 MB). Only the executed notebooks inside it are kept here.

- Full copy of `data/` on Zenodo: https://doi.org/10.5281/zenodo.24341052
- It is one zip (`data resources for the RoCoF project.zip`, about 800 MB) holding the whole `data/` folder. Unzip it
  so that the folder sits at `rocof_prediction/data/`.

Without the copy, `data/` has to be rebuilt:

| Folder in `data/` | What it is | How to get it back |
|---|---|---|
| `nordic_fingrid`, `gb_events`, `gb_gc0105_system_incidents`, `ireland_frequency_0.1s`, `ireland_eirgrid_trip_reports`, `ireland_case_sources`, `iberia_2021-07-24_separation`, `western_australia_2020-01-10_UFLS`, `reference_documents` | Real recordings and reports published by grid operators | Download again from the sources named in the matching analysis notebooks and in `high_snsp_design.md`. The files may have moved, so keep the data copy. |
| `simulated` | Step 2–4 ANDES runs (three governor settings) | `simulated_dataset.ipynb` |
| `high_snsp` | The four SNSP levels and the distance table | `high_snsp_first_test.py`, `high_snsp_dataset.py`, `distance_table.py` |
| `training` | Trained models and test results | The training notebooks (below) |
| `stress_set`, `stress_set_v3` | Events that breach 1 Hz/s | `stress_set.ipynb`, `stress_set_v3.ipynb` |

Every simulation uses a fixed seed, so a rerun gives the same trips. Simulations take many hours. Retrained models can
differ slightly on another computer or library version.

## Setup

Python 3.14 with [uv](https://docs.astral.sh/uv/):

```
uv sync
```

Run every script and notebook from the project folder (`rocof_prediction/`). Notebooks are run with "Run All" in VS Code.

## Order to run

**1. Check the simulator against real grids (steps 1–4)**

| Step | Files | What it does |
|---|---|---|
| Real data | `nordic_fingrid_analysis.ipynb`, `gb_gc_analysis.ipynb`, `gb_events_analysis.ipynb` | Reads the real recordings |
| 1 | `andes_verification.ipynb` | Checks ANDES against the swing equation |
| 2 | `simulated_dataset.ipynb`, then `andes_validation_step2.ipynb` | Simulates trips, compares them with the real grids |
| 3 | `andes_validation_step3.ipynb`, `nordic_fingrid_andes.ipynb` | Compares the spread between buses with Iberia; compares with the Nordic grid |
| 4 | `step4_training_data.ipynb`, `step4_training.ipynb`, `step4_irish_test.ipynb` | Trains a first model, tests it on real Nordic and Irish trips |

The grid case is `ieee39_ireland.xlsx` (changes listed in `ieee39_ireland_changes.md`). The `_gov_off` and
`_gov_realistic` files are its governor variants.

**2. Make the SNSP level data**

```
.venv/Scripts/python.exe high_snsp_first_test.py
.venv/Scripts/python.exe high_snsp_dataset.py 75 1 x2      # see the top of the file for each level's command
.venv/Scripts/python.exe high_snsp_dataset.py 80 10 x2
.venv/Scripts/python.exe high_snsp_dataset.py 95 20 x2
.venv/Scripts/python.exe high_snsp_dataset.py 100 88 x2
.venv/Scripts/python.exe distance_table.py
```

Then `level75_checks.py`, `level80_checks.py`, `level95_checks.py` and `level100_checks.py` check each level. Their
figures are saved in `figures/`.

**3. Train and test the models**

| Order | Notebook | What it does |
|---|---|---|
| 1 | `spatiotemporal_training.ipynb` | First transformer (v1) |
| 2 | `baselines.ipynb` | Baselines B1–B4 and the published methods P1–P3 |
| 3 | `spatiotemporal_v2.ipynb` | Main model (v2) |
| 4 | `spatiotemporal_v2_tests.ipynb` | Unseen level, unseen places, noise, data size |
| 5 | `stress_set.ipynb` | First stress set (seed 500) |
| 6 | `spatiotemporal_v3.ipynb` | Post-hoc version (v3, output scaled by the swing RoCoF) |
| 7 | `stress_set_v3.ipynb` | Second stress set (seed 600) |

Shared code: `training_views.py` (turns a simulation into model inputs).

**4. Report**

`report/figures/make_figures.py` and `report/figures/make_result_figures.py` draw the report figures. The report
(`report/main.tex`) is compiled on Overleaf (IEEE conference template).

## Other files

- `high_snsp_design.md`: the design log. Every setting, its source or "Assumption", and every decision.
- `old/`: earlier notebooks kept for history (`transformer.ipynb`, `high_snsp_training.ipynb`). They read from `data/`,
  so move one back to the project folder before running it.
