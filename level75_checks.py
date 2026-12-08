# Checking the level 75 labels against the step 4 data and, as a rough range, against the real Irish trips of 2014-2017
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

nominal_hz = 50
pmu_buses = [30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 3, 5, 6, 13, 16, 26]
labels = [f"max_abs_rocof500ms_bus{b}" for b in pmu_buses]


# Adding each run's label over swing and its bus-to-grid ratios, with the tripped unit's own bus kept apart
def add_bus_ratios(df):
    df = df.copy()
    coi = df["max_abs_rocof500ms_coi"]
    tripped, highest, lowest = [], [], []
    for i in range(len(df)):
        row = df.iloc[i]
        own = f"max_abs_rocof500ms_bus{int(row['trip_bus'])}"
        others = [row[c] for c in labels if c != own]
        tripped.append(row[own] if own in labels else np.nan)
        highest.append(max(others))
        lowest.append(min(others))
    df["tripped_bus_ratio"] = np.array(tripped) / coi
    df["highest_other_ratio"] = np.array(highest) / coi
    df["lowest_other_ratio"] = np.array(lowest) / coi
    df["highest_other_label"] = highest
    df["coi_ratio"] = coi / df["swing_rocof"]
    return df


def spread(values):
    return f"{values.min():.2f} / {values.median():.2f} / {values.max():.2f}"


# the data 

level = pd.read_csv("data/high_snsp/level75/events.csv")
level = add_bus_ratios(level)

parts = []
for governors in ["off", "realistic"]:
    for trip_type, folder_end in [("breaker", ""), ("turbine", "_turbine")]:
        folder = f"data/simulated/governor_{governors}{folder_end}/"
        events = pd.read_csv(folder + "andes_events.csv").copy()
        initial = pd.read_csv(folder + "andes_initial_conditions.csv")
        # inertia left after the trip, as in step4_training_data.ipynb
        tripped_inertia = [initial.loc[i, f"inertia_mws_gen{int(g)}"] for i, g in enumerate(events["trip_generator"])]
        events["inertia_left_mws"] = events["inertia_mws"] - np.array(tripped_inertia)
        events["swing_rocof"] = events["trip_mw"] * nominal_hz / (2 * events["inertia_left_mws"])
        events["trip_type"] = trip_type
        events["governors"] = governors
        parts.append(events)
step4 = pd.concat(parts, ignore_index=True)
step4 = add_bus_ratios(step4)

real = pd.read_csv("data/training/step4/irish_test.csv")
real = real[real["complete"] & real["kind"].isin(["generator", "interconnector"])].copy()

# check 1: level 75 against step 4

print("CHECK 1: level 75 against the step 4 data (min / median / max)\n")
rows = []
for name, df in [("step 4", step4), ("level 75", level)]:
    for trip_type in ["breaker", "turbine", "link"]:
        part = df[df["trip_type"] == trip_type]
        if len(part) == 0:
            continue
        rows.append({"data": name, "trip type": trip_type, "runs": len(part), "MW lost": spread(part["trip_mw"]), "inertia left (GW s)": spread(part["inertia_left_mws"] / 1000), "swing RoCoF": spread(part["swing_rocof"]), "COI label": spread(part["max_abs_rocof500ms_coi"]), "COI label / swing": spread(part["coi_ratio"]), "highest other bus / COI": spread(part["highest_other_ratio"]), "lowest other bus / COI": spread(part["lowest_other_ratio"]), "tripped bus / COI": spread(part["tripped_bus_ratio"].dropna()) if trip_type != "link" else "-"})
table1 = pd.DataFrame(rows)
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 20)
print(table1.T.to_string(header=False))

print("\nAll labels (Hz/s): step 4", round(step4[labels].min().min(), 3), "-", round(step4[labels].max().max(), 3), "  level 75", round(level[labels].min().min(), 3), "-", round(level[labels].max().max(), 3))
print("Highest label away from the tripped bus: step 4", round(step4["highest_other_label"].max(), 3),"  level 75", round(level["highest_other_label"].max(), 3))

# governors: realistic / off for the same trip (both data sets list the versions of a trip in the same order)
for name, df in [("step 4", step4), ("level 75", level)]:
    off = df[df["governors"] == "off"]["max_abs_rocof500ms_coi"].values
    on = df[df["governors"] == "realistic"]["max_abs_rocof500ms_coi"].values
    print(f"Realistic / off governors, COI label, {name}: {spread(pd.Series(on / off))}")

# turbine / breaker for the same trip
for name, df in [("step 4", step4), ("level 75", level)]:
    b = df[df["trip_type"] == "breaker"].sort_values(["governors", "run"])
    t = df[df["trip_type"] == "turbine"].sort_values(["governors", "run"])
    for what in ["max_abs_rocof500ms_coi"]:
        print(f"Turbine / breaker, COI label, {name}: {spread(pd.Series(t[what].values / b[what].values))}")

# check 2: the real Irish trips of 2014-2017

print("\nCHECK 2: real Irish trips 2014-2017 (one meter in Dublin, 100 ms) as a rough range\n")
real["per_100mw"] = real["label"] / real["mw"] * 100
real["effective_inertia_gws"] = real["mw"] * nominal_hz / (2 * real["label"]) / 1000
rows = []
for kind in ["generator", "interconnector"]:
    part = real[real["kind"] == kind]
    rows.append({"data": f"real {kind} trips", "trips": len(part), "MW lost": spread(part["mw"]), "label": spread(part["label"]), "label per 100 MW": spread(part["per_100mw"]), "MW x 50 / (2 x label), GW s": spread(part["effective_inertia_gws"])})
for name, df, kinds in [("step 4", step4[step4["governors"] == "realistic"], ["breaker", "turbine"]), ("level 75", level[level["governors"] == "realistic"], ["breaker", "turbine", "link"])]:
    for trip_type in kinds:
        part = df[df["trip_type"] == trip_type]
        # the Dublin meter is not at the tripped unit, so the simulated value is the centre of inertia
        label = part["max_abs_rocof500ms_coi"]
        rows.append({"data": f"{name} {trip_type} (COI)", "trips": len(part), "MW lost": spread(part["trip_mw"]), "label": spread(label), "label per 100 MW": spread(label / part["trip_mw"] * 100), "MW x 50 / (2 x label), GW s": spread(part["trip_mw"] * nominal_hz / (2 * label) / 1000)})
table2 = pd.DataFrame(rows)
print(table2.to_string(index=False))
print("\nInertia left in the model (GW s): step 4", spread(step4["inertia_left_mws"] / 1000), "  level 75", spread(level["inertia_left_mws"] / 1000))

# figure 

fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
ax = axes[0]
for name, df, colour in [("step 4", step4, "tab:blue"), ("level 75", level, "tab:red")]:
    for trip_type, marker in [("breaker", "o"), ("turbine", "^")]:
        part = df[df["trip_type"] == trip_type]
        ax.scatter(part["swing_rocof"], part["max_abs_rocof500ms_coi"], s=12 if name == "step 4" else 30, marker=marker, color=colour, alpha=0.35 if name == "step 4" else 0.9, label=f"{name}, {trip_type}")
part = level[level["trip_type"] == "link"]
ax.scatter(part["swing_rocof"], part["max_abs_rocof500ms_coi"], s=40, marker="s", color="tab:red", label="level 75, link")
top = max(step4["swing_rocof"].max(), level["swing_rocof"].max()) * 1.05
ax.plot([0, top], [0, top], color="grey", lw=1, ls="--", label="label = swing")
ax.set_xlabel("swing RoCoF, MW lost x 50 / (2 x inertia left) (Hz/s)")
ax.set_ylabel("worst 500 ms RoCoF, centre of inertia (Hz/s)")
ax.set_title("Check 1: the same physics in both data sets")
ax.legend(fontsize=8)

ax = axes[1]
gen = real[real["kind"] == "generator"]
ic = real[real["kind"] == "interconnector"]
ax.scatter(gen["mw"], gen["label"], color="black", marker="x", s=40, label="real Irish generator trips (Dublin meter)")
ax.scatter(ic["mw"], ic["label"], color="black", marker="s", facecolors="none", s=40, label="real Irish link trips")
part = step4[step4["governors"] == "realistic"]
ax.scatter(part["trip_mw"], part["max_abs_rocof500ms_coi"], s=10, color="tab:blue", alpha=0.25, label="step 4 (COI)")
part = level[level["governors"] == "realistic"]
ax.scatter(part["trip_mw"], part["max_abs_rocof500ms_coi"], s=30, color="tab:red", label="level 75 (COI)")
ax.set_xlabel("MW lost")
ax.set_ylabel("worst 500 ms RoCoF (Hz/s)")
ax.set_title("Check 2: real trips 2014-2017, a rough range")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig("figures/level75_checks.png", dpi=130)
print("\nsaved figures/level75_checks.png")
