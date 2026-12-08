# Running the basic checks on level 95, the swing estimate with the grid-forming H, the effect of the grid-forming settings and the push-back in rising-frequency trips
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

pmu_buses = [30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 3, 5, 6, 13, 16, 26]
labels = [f"max_abs_rocof500ms_bus{b}" for b in pmu_buses]
trip_row = 100             
step_ms = 10
ffr_high_trigger_hz = 50.2  


# Adding each run's label over swing, with and without the grid-forming H, and its bus-to-grid ratios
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
    # the same estimate with the grid-forming H left out: should sit further from 1 when grid-forming plants run
    df["coi_ratio_no_gfm"] = coi / (df["trip_mw"] * 50 / (2 * (df["inertia_left_mws"] - df["gfm_inertia_mws"])))
    df["highest_other_ratio"] = np.array(highest) / coi
    df["tripped_bus_ratio"] = np.array(tripped) / coi
    df["highest_other_label"] = highest
    df["per_100mw"] = coi / df["trip_mw"] * 100
    df["rising"] = df["coi_highest_hz"] > 50.001
    return df

def spread(values):
    values = pd.Series(values).dropna()
    if len(values) == 0:
        return "-"
    return f"{values.min():.2f} / {values.median():.2f} / {values.max():.2f}"

level95 = add_ratios(pd.read_csv("data/high_snsp/level95/events.csv"))
level80 = add_ratios(pd.read_csv("data/high_snsp/level80/events.csv").assign(gfm_inertia_mws=0.0, coi_highest_hz=50.0))
drops95 = pd.read_csv("data/high_snsp/level95/drops.csv") if open("data/high_snsp/level95/drops.csv").read().strip() \
    else pd.DataFrame()
coi_traces = np.load("data/high_snsp/level95/coi_frequency_traces.npy")

# B2 checks on level 95

print("B2 CHECKS, LEVEL 95\n")
failed = (level95["exit_code"] != 0).sum()
print(f"runs {len(level95)}, failed {failed}, drift before the trip at most {level95['drift_before_trip_mhz'].max():.1e} mHz")
print(f"draws dropped for a line over its rating: {len(drops95)} (trips {level95['trip_id'].nunique()}); highest line before the trip {spread(level95.groupby('trip_id')['highest_line_loading'].first())}")
print(f"turbine trips: tripped turbine at 100 ms at most {level95['tripped_turbine_mw_at_100ms'].abs().max():.1e} MW")
print(f"SNSP {level95['snsp'].unique().round(4)}; rounds {sorted(level95['round'].unique())}")
print(f"grid-forming share {spread(level95.groupby('trip_id')['gfm_share'].first())}, inertia left {spread(level95['inertia_left_mws'] / 1000)} GW s")

# level 95 against level 80, by trip type (min / median / max)

print("\nLEVEL 95 AGAINST LEVEL 80 (min / median / max)\n")
rows = []
for name, df in [("level 80", level80), ("level 95", level95)]:
    for trip_type in ["breaker", "turbine", "link", "offshore"]:
        part = df[df["trip_type"] == trip_type]
        if len(part) == 0:
            continue
        rows.append({"data": name, "trip type": trip_type, "runs": len(part), "MW lost": spread(part["trip_mw"]), "inertia left (GW s)": spread(part["inertia_left_mws"] / 1000), "COI label": spread(part["max_abs_rocof500ms_coi"]), "COI label / swing": spread(part["coi_ratio"]), "same, grid-forming H left out": spread(part["coi_ratio_no_gfm"]), "COI label per 100 MW": spread(part["per_100mw"]), "highest other bus / COI": spread(part["highest_other_ratio"]), "tripped bus / COI": spread(part["tripped_bus_ratio"]), "plant MW change at 500 ms": spread(part["plant_mw_change_at_500ms"]) if name == "level 95" else "-", "lowest voltage (pu)": spread(part["lowest_voltage_pu"]), "plant Q / MW, largest": spread(part["plant_q_share_max"])})
pd.set_option("display.width", 250)
print(pd.DataFrame(rows).T.to_string(header=False))

off = level95[level95["governors"] == "off"].sort_values("trip_id")["max_abs_rocof500ms_coi"].values
on = level95[level95["governors"] == "realistic"].sort_values("trip_id")["max_abs_rocof500ms_coi"].values
breaker = level95[level95["trip_type"] == "breaker"].sort_values(["governors", "trip_id"])["max_abs_rocof500ms_coi"].values
turbine = level95[level95["trip_type"] == "turbine"].sort_values(["governors", "trip_id"])["max_abs_rocof500ms_coi"].values
print(f"\nlevel 95: realistic / off governors {spread(on / off)}, turbine / breaker {spread(turbine / breaker)}, labels {level95[labels].min().min():.3f}-{level95[labels].max().max():.3f} Hz/s, runs over 0.9 Hz/s at any bus {(level95[labels].max(axis=1) > 0.9).sum()}, over 1 Hz/s {(level95[labels].max(axis=1) > 1).sum()}")

# Spearman correlation (rank, so a curve counts as well as a line) of label / swing with each drawn setting, over the runs with grid-forming plants. The swing estimate already takes the grid-forming H, so what is left is the effect of how fast the plants add power (droop and its lag) inside the 500 ms.

print("\nGRID-FORMING SETTINGS AGAINST COI LABEL / SWING (runs with grid-forming plants)\n")
gfm = level95[level95["gfm_share"] > 0]
settings = ["gfm_share", "gfm_h_s", "gfm_droop", "gfm_droop_lag_s", "gfm_xd1", "gfm_loading"]
print(f"runs with grid-forming plants: {len(gfm)} of {len(level95)}")
print(gfm[settings + ["coi_ratio"]].corr(method="spearman")["coi_ratio"].drop("coi_ratio").round(2).to_string())

# the fast responses that act inside the 500 ms, for comparison: the battery's FFR in falling trips, the wind and solar droop in rising trips (unit turbine trips left out: their lower ratio comes from the turbine, not from these)
print("\nFAST RESPONSES AGAINST COI LABEL / SWING (Spearman; turbine trips left out)\n")
fast = ["battery_mw_at_500ms", "plant_mw_change_at_500ms", "plant_droop_lag_s", "ffr_lag_s", "gfm_droop_lag_s"]
for direction, part in level95[level95["trip_type"] != "turbine"].groupby("rising"):
    print(f"{'rising' if direction else 'falling'} frequency, runs {len(part)}")
    print(part[fast + ["coi_ratio"]].corr(method="spearman")["coi_ratio"].drop("coi_ratio").round(2).to_string())

print("\nCOI label / swing by grid-forming share (min / median / max)")
bands = pd.cut(level95["gfm_share"], [-0.001, 0.0001, 0.05, 0.10, 0.15, 0.20], right=True, labels=["0%", "0-5%", "5-10%", "10-15%", "15-20%"])
for band, part in level95.groupby(bands, observed=True):
    print(f"  {band:>7}: runs {len(part):3d}, label / swing {spread(part['coi_ratio'])}")

# rising-frequency trips (exports): the battery and the wind and solar plants should push back

print("\nRISING-FREQUENCY TRIPS (exports)\n")
rising = level95[level95["rising"]]
cross_ms = []
for i in rising.index:
    above = np.where(coi_traces[i] > ffr_high_trigger_hz)[0]
    cross_ms.append((above[0] - trip_row) * step_ms if len(above) else np.nan)
rising = rising.assign(cross_ms=cross_ms)
for device, part in rising.groupby("trip_device"):
    print(f"{device:>9}: runs {len(part)}, plant MW change at 500 ms {spread(part['plant_mw_change_at_500ms'])}, battery MW at 500 ms {spread(part['battery_mw_at_500ms'])}, highest COI {part['coi_highest_hz'].max():.3f} Hz, {ffr_high_trigger_hz} Hz reached after {spread(part['cross_ms'])} ms")
print(f"plants turned down in {(rising['plant_mw_change_at_500ms'] < 0).sum()} of {len(rising)} rising trips")

# figure

fig, axes = plt.subplots(1, 3, figsize=(17, 4.8))
ax = axes[0]
for trip_type, marker in [("breaker", "o"), ("turbine", "^"), ("link", "s"), ("offshore", "D")]:
    part = level95[level95["trip_type"] == trip_type]
    points = ax.scatter(part["swing_rocof"], part["max_abs_rocof500ms_coi"], s=20, marker=marker, c=part["gfm_share"] * 100, cmap="viridis", vmin=0, vmax=20, label=trip_type)
top = level95["swing_rocof"].max() * 1.05
ax.plot([0, top], [0, top], color="grey", lw=1, ls="--", label="label = swing")
fig.colorbar(points, ax=ax, label="grid-forming share (%)")
ax.set_xlabel("swing RoCoF, MW lost x 50 / (2 x inertia left) (Hz/s)")
ax.set_ylabel("worst 500 ms RoCoF, centre of inertia (Hz/s)")
ax.set_title("Level 95: grid-wide")
ax.legend(fontsize=7)

ax = axes[1]
ax.scatter(gfm["gfm_droop_lag_s"], gfm["coi_ratio"], s=20, c=gfm["gfm_share"] * 100, cmap="viridis", vmin=0, vmax=20)
ax.set_xscale("log")
ax.set_xlabel("grid-forming droop lag (s)")
ax.set_ylabel("COI label / swing")
ax.set_title("Grid-forming plants: how fast they add power")

ax = axes[2]
for trip_type, marker in [("breaker", "o"), ("turbine", "^"), ("link", "s"), ("offshore", "D")]:
    part = level95[level95["trip_type"] == trip_type]
    ax.scatter(part["trip_mw"], part[labels].max(axis=1), s=20, marker=marker, alpha=0.6, label=trip_type)
ax.axhline(1.0, color="black", lw=1, ls=":", label="1 Hz/s alarm")
ax.set_xlabel("MW lost")
ax.set_ylabel("worst 500 ms RoCoF, highest bus (Hz/s)")
ax.set_title("Per-bus labels, highest bus")
ax.legend(fontsize=7)
fig.tight_layout()
fig.savefig("figures/level95_checks.png", dpi=130)
print("\nsaved figures/level95_checks.png")
