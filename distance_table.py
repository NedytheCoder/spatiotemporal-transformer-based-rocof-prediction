# Computing the electrical distance between every pair of buses from the network impedance and saving it as a bus-by-bus table
import numpy as np
import pandas as pd

case = "ieee39_ireland_gov_realistic.xlsx"
pmu_buses = [30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 3, 5, 6, 13, 16, 26]
# trip places in high_snsp_dataset.py: units 1-10 at buses 30-39, the links, the offshore wind farm
trip_places = {**{f"unit {u}": 29 + u for u in range(1, 11)}, "EWIC": 14, "MOYLE": 23, "GREENLINK": 25, "CELTIC": 26, "OFFSHORE": 15}

lines = pd.read_excel(case, sheet_name="Line")
buses = sorted(pd.read_excel(case, sheet_name="Bus")["idx"])
n = len(buses)
row = {bus: k for k, bus in enumerate(buses)}

# admittance matrix of the lines and transformers (series part only)
y_bus = np.zeros((n, n), dtype=complex)
for line in lines.itertuples():
    y = 1 / complex(line.r, line.x)
    i, j = row[line.bus1], row[line.bus2]
    y_bus[i, i] += y
    y_bus[j, j] += y
    y_bus[i, j] -= y
    y_bus[j, i] -= y

z_bus = np.linalg.pinv(y_bus)
d = np.abs(np.diag(z_bus)[:, None] + np.diag(z_bus)[None, :] - 2 * z_bus)

table = pd.DataFrame(d, index=buses, columns=buses)
table.to_csv("data/high_snsp/electrical_distance.csv")

print("electrical distance from each trip place to each PMU bus (per unit, 100 MVA)\n")
places = pd.DataFrame({name: table.loc[bus, pmu_buses] for name, bus in trip_places.items()}).T
places.columns = [f"bus {b}" for b in pmu_buses]
pd.set_option("display.width", 250)
print(places.round(3).to_string())
print(f"\nsmallest distance between two different buses {d[d > 0].min():.4f}, largest {d.max():.4f}")
print("saved data/high_snsp/electrical_distance.csv")
