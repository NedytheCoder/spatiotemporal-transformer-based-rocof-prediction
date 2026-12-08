# Running the basic checks on level 100 and comparing the same link and offshore trips with level 95, where the RoCoF should be lower
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

pmu_buses = [30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 3, 5, 6, 13, 16, 26]
labels = [f"max_abs_rocof500ms_bus{b}" for b in pmu_buses]
trip_row = 100              
step_ms = 10
ffr_high_trigger_hz = 50.2  
devices = ["EWIC", "MOYLE", "GREENLINK", "CELTIC", "OFFSHORE"]


# Adding each run's label over swing, with and without the grid-forming H, and the highest bus against the grid
def add_ratios(df):
    df = df.copy()
    coi = df["max_abs_rocof500ms_coi"]
    df["coi_ratio"] = coi / df["swing_rocof"]
    df["coi_ratio_no_gfm"] = coi / (df["trip_mw"] * 50 / (2 * (df["inertia_left_mws"] - df["gfm_inertia_mws"])))
    df["highest_label"] = df[labels].max(axis=1)
    df["highest_ratio"] = df["highest_label"] / coi
    df["per_100mw"] = coi / df["trip_mw"] * 100
    df["rising"] = df["coi_highest_hz"] > 50.001
    return df


def spread(values):
    values = pd.Series(values).dropna()
    if len(values) == 0:
        return "-"
    return f"{values.min():.2f} / {values.median():.2f} / {values.max():.2f}"


level95 = add_ratios(pd.read_csv("data/high_snsp/level95/events.csv"))
level100 = add_ratios(pd.read_csv("data/high_snsp/level100/events.csv"))
# level 95 runs each link and offshore trip with governors off and realistic; the units' governors barely matter
# (realistic / off 0.99-1.00), so only the "off" runs are kept, one per trip
level95_same = level95[(level95["trip_kind"] != "unit") & (level95["governors"] == "off")]
drops100 = pd.read_csv("data/high_snsp/level100/drops.csv") if open("data/high_snsp/level100/drops.csv").read().strip() \
    else pd.DataFrame()
coi_traces = np.load("data/high_snsp/level100/coi_frequency_traces.npy")

# B2 checks on level 100

print("B2 CHECKS, LEVEL 100\n")
failed = (level100["exit_code"] != 0).sum()
print(f"runs {len(level100)}, failed {failed}, drift before the trip at most {level100['drift_before_trip_mhz'].max():.1e} mHz")
print(f"draws dropped for a line over its rating: {len(drops100)} (trips {level100['trip_id'].nunique()}); highest line before the trip {spread(level100['highest_line_loading'])}")
print(f"SNSP {level100['snsp'].unique().round(4)}; rounds {level100['round'].nunique()}; governors {level100['governors'].unique().tolist()}")
print(f"grid-forming share {spread(level100['gfm_share'])} (drawn {spread(level100['gfm_share_drawn'])}), inertia left {spread(level100['inertia_left_mws'] / 1000)} GW s")
print(f"labels {level100[labels].min().min():.3f}-{level100[labels].max().max():.3f} Hz/s, runs over 0.9 Hz/s at any bus {(level100['highest_label'] > 0.9).sum()}, over 1 Hz/s {(level100['highest_label'] > 1).sum()}")

# E2: level 100 against level 95, trip by trip (min / median / max)

print("\nLEVEL 100 AGAINST LEVEL 95, SAME TRIPS (min / median / max)\n")
rows = []
for device in devices:
    for name, df in [("level 95", level95_same), ("level 100", level100)]:
        part = df[df["trip_device"] == device]
        rows.append({"trip": device, "data": name, "runs": len(part), "MW lost": spread(part["trip_mw"]), "inertia left (GW s)": spread(part["inertia_left_mws"] / 1000), "grid-forming share": spread(part["gfm_share"]), "COI label": spread(part["max_abs_rocof500ms_coi"]), "COI label per 100 MW": spread(part["per_100mw"]), "COI label / swing": spread(part["coi_ratio"]), "same, grid-forming H left out": spread(part["coi_ratio_no_gfm"]), "highest bus": spread(part["highest_label"]), "highest bus / COI": spread(part["highest_ratio"]), "plant MW change at 500 ms": spread(part["plant_mw_change_at_500ms"]), "lowest voltage (pu)": spread(part["lowest_voltage_pu"]), "highest voltage (pu)": spread(part["highest_voltage_pu"])})
pd.set_option("display.width", 250)
print(pd.DataFrame(rows).T.to_string(header=False))

print("\nmedian COI label per 100 MW, level 100 / level 95 (below 1 = lower RoCoF at 100, as expected):")
for device in devices:
    a = level100[level100["trip_device"] == device]["per_100mw"].median()
    b = level95_same[level95_same["trip_device"] == device]["per_100mw"].median()
    print(f"  {device:>9}: {a / b:.2f}")

# fast responses, as in level95_checks.py

print("\nFAST RESPONSES AGAINST COI LABEL / SWING (Spearman)\n")
fast = ["battery_mw_at_500ms", "plant_mw_change_at_500ms", "plant_droop_lag_s", "ffr_lag_s", "gfm_share", "gfm_h_s", "gfm_droop", "gfm_droop_lag_s"]
for direction, part in level100.groupby("rising"):
    print(f"{'rising' if direction else 'falling'} frequency, runs {len(part)}")
    print(part[fast + ["coi_ratio"]].corr(method="spearman")["coi_ratio"].drop("coi_ratio").round(2).to_string())

# rising-frequency trips (exports)

print("\nRISING-FREQUENCY TRIPS (exports)\n")
rising = level100[level100["rising"]]
cross_ms = []
for i in rising.index:
    above = np.where(coi_traces[i] > ffr_high_trigger_hz)[0]
    cross_ms.append((above[0] - trip_row) * step_ms if len(above) else np.nan)
rising = rising.assign(cross_ms=cross_ms)
for device, part in rising.groupby("trip_device"):
    print(f"{device:>9}: runs {len(part)}, plant MW change at 500 ms {spread(part['plant_mw_change_at_500ms'])}, highest COI {part['coi_highest_hz'].max():.3f} Hz, {ffr_high_trigger_hz} Hz reached after {spread(part['cross_ms'])} ms (never in {part['cross_ms'].isna().sum()} runs)")
print(f"plants turned down in {(rising['plant_mw_change_at_500ms'] < 0).sum()} of {len(rising)} rising trips")

# figure

fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
ax = axes[0]
positions, data, ticks = [], [], []
for k, device in enumerate(devices):
    for j, (name, df, colour) in enumerate([("95", level95_same, "tab:blue"), ("100", level100, "tab:red")]):
        values = df[df["trip_device"] == device]["max_abs_rocof500ms_coi"]
        box = ax.boxplot(values, positions=[k * 3 + j], widths=0.8, patch_artist=True)
        box["boxes"][0].set_facecolor(colour)
    ticks.append(k * 3 + 0.5)
ax.set_xticks(ticks, devices)
ax.set_ylabel("worst 500 ms RoCoF, centre of inertia (Hz/s)")
ax.set_title("Same trips: level 95 (blue) against level 100 (red)")

ax = axes[1]
for name, df, colour in [("level 95", level95_same, "tab:blue"), ("level 100", level100, "tab:red")]:
    ax.scatter(df["swing_rocof"], df["max_abs_rocof500ms_coi"], s=18, color=colour, alpha=0.6, label=name)
top = max(level95_same["swing_rocof"].max(), level100["swing_rocof"].max()) * 1.05
ax.plot([0, top], [0, top], color="grey", lw=1, ls="--", label="label = swing")
ax.set_xlabel("swing RoCoF, MW lost x 50 / (2 x inertia left) (Hz/s)")
ax.set_ylabel("worst 500 ms RoCoF, centre of inertia (Hz/s)")
ax.set_title("Links and offshore: grid-wide")
ax.legend(fontsize=7)
fig.tight_layout()
fig.savefig("figures/level100_checks.png", dpi=130)
print("\nsaved figures/level100_checks.png")
