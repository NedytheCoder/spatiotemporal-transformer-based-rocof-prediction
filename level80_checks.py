# Running the basic checks on level 80 and comparing it with level 75, where the same MW lost should give about the same RoCoF
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

pmu_buses = [30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 3, 5, 6, 13, 16, 26]
labels = [f"max_abs_rocof500ms_bus{b}" for b in pmu_buses]


# Adding each run's label over swing and its bus-to-grid ratios, with the tripped unit's own bus kept apart
def add_ratios(df):
    df = df.copy()
    coi = df["max_abs_rocof500ms_coi"]
    tripped, highest = [], []
    for i in range(len(df)):
        row = df.iloc[i]
        own = f"max_abs_rocof500ms_bus{int(row['trip_bus'])}"
        tripped.append(row[own] if own in labels else np.nan)
        highest.append(max(row[c] for c in labels if c != own))
    df["coi_ratio"] = coi / df["swing_rocof"]
    df["highest_other_ratio"] = np.array(highest) / coi
    df["tripped_bus_ratio"] = np.array(tripped) / coi
    df["highest_other_label"] = highest
    df["per_100mw"] = coi / df["trip_mw"] * 100
    return df


def spread(values):
    values = pd.Series(values).dropna()
    return f"{values.min():.2f} / {values.median():.2f} / {values.max():.2f}"


level75 = add_ratios(pd.read_csv("data/high_snsp/level75/events.csv"))
level80 = add_ratios(pd.read_csv("data/high_snsp/level80/events.csv"))
drops80 = pd.read_csv("data/high_snsp/level80/drops.csv") if open("data/high_snsp/level80/drops.csv").read().strip() \
    else pd.DataFrame()

# B2 checks on level 80 

print("B2 CHECKS, LEVEL 80\n")
errors = level80["error"].notna().sum() if "error" in level80 else 0
print(f"runs {len(level80)}, failed {errors}, drift before the trip at most {level80['drift_before_trip_mhz'].max():.1f} mHz")
print(f"draws dropped for a line over its rating: {len(drops80)} (trips {level80['trip_id'].nunique()}); highest line before the trip {spread(level80.groupby('trip_id')['highest_line_loading'].first())}")
print(f"turbine trips: tripped turbine at 100 ms at most {level80['tripped_turbine_mw_at_100ms'].abs().max():.1e} MW")
print(f"SNSP {level80['snsp'].unique().round(4)}; rounds {sorted(level80['round'].unique())}")

# C2: level 80 against level 75 (min / median / max)

print("\nLEVEL 80 AGAINST LEVEL 75 (min / median / max)\n")
rows = []
for name, df in [("level 75", level75), ("level 80", level80)]:
    for trip_type in ["breaker", "turbine", "link"]:
        part = df[df["trip_type"] == trip_type]
        rows.append({"data": name, "trip type": trip_type, "runs": len(part), "MW lost": spread(part["trip_mw"]), "inertia left (GW s)": spread(part["inertia_left_mws"] / 1000), "COI label": spread(part["max_abs_rocof500ms_coi"]), "COI label / swing": spread(part["coi_ratio"]), "COI label per 100 MW": spread(part["per_100mw"]), "highest other bus / COI": spread(part["highest_other_ratio"]), "tripped bus / COI": spread(part["tripped_bus_ratio"]) if trip_type != "link" else "-", "plant MW dip": spread(part["plant_mw_dip"]), "lowest voltage (pu)": spread(part["lowest_voltage_pu"]), "plant Q / MW, largest": spread(part["plant_q_share_max"])})
pd.set_option("display.width", 250)
print(pd.DataFrame(rows).T.to_string(header=False))

for name, df in [("level 75", level75), ("level 80", level80)]:
    off = df[df["governors"] == "off"]["max_abs_rocof500ms_coi"].values
    on = df[df["governors"] == "realistic"]["max_abs_rocof500ms_coi"].values
    breaker = df[df["trip_type"] == "breaker"].sort_values(["governors", "run"])["max_abs_rocof500ms_coi"].values
    turbine = df[df["trip_type"] == "turbine"].sort_values(["governors", "run"])["max_abs_rocof500ms_coi"].values
    print(f"{name}: realistic / off governors {spread(on / off)}, turbine / breaker {spread(turbine / breaker)}, labels {df[labels].min().min():.3f}-{df[labels].max().max():.3f} Hz/s, highest away from the tripped bus {df['highest_other_label'].max():.3f}, runs over 1 Hz/s at any bus {(df[labels].max(axis=1) > 1).sum()}")

# "same units online" is tested through label / swing: the units are drawn at random, so the two levels share almost
# no set of units, but the swing estimate takes the inertia of whichever units are online

# figure

fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
ax = axes[0]
for name, df, colour in [("level 75", level75, "tab:blue"), ("level 80", level80, "tab:red")]:
    for trip_type, marker in [("breaker", "o"), ("turbine", "^"), ("link", "s")]:
        part = df[df["trip_type"] == trip_type]
        ax.scatter(part["swing_rocof"], part["max_abs_rocof500ms_coi"], s=18, marker=marker, color=colour, alpha=0.6, label=f"{name}, {trip_type}")
top = max(level75["swing_rocof"].max(), level80["swing_rocof"].max()) * 1.05
ax.plot([0, top], [0, top], color="grey", lw=1, ls="--", label="label = swing")
ax.set_xlabel("swing RoCoF, MW lost x 50 / (2 x inertia left) (Hz/s)")
ax.set_ylabel("worst 500 ms RoCoF, centre of inertia (Hz/s)")
ax.set_title("Level 80 against level 75: grid-wide")
ax.legend(fontsize=7)

ax = axes[1]
for name, df, colour in [("level 75", level75, "tab:blue"), ("level 80", level80, "tab:red")]:
    part = df[df["trip_type"] != "link"]
    ax.scatter(part["trip_mw"], part["highest_other_label"], s=18, color=colour, alpha=0.6, label=f"{name}: highest bus away from the trip")
    ax.scatter(part["trip_mw"], part[labels].max(axis=1), s=18, color=colour, marker="x", alpha=0.6, label=f"{name}: highest bus, tripped bus included")
ax.axhline(1.0, color="black", lw=1, ls=":", label="1 Hz/s alarm")
ax.set_xlabel("MW lost (unit trips)")
ax.set_ylabel("worst 500 ms RoCoF at a bus (Hz/s)")
ax.set_title("Per-bus labels, unit trips")
ax.legend(fontsize=7)
fig.tight_layout()
fig.savefig("figures/level80_checks.png", dpi=130)
print("\nsaved figures/level80_checks.png")
