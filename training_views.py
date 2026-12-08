# Turning one simulated or real trip into the tokens, context and labels the model sees, with new noise, PMUs and now each time
import numpy as np
import pandas as pd

nominal_hz = 50

# rows of the saved ANDES window (see step4_training_data.ipynb): 10 ms steps from 0.5 s before to 1.5 s after the trip
rows_before = 50
trip_row = rows_before        
n_rows = 201

# the real meter: one value every 100 ms
meter_step = 0.1
meter_before = 5               
meter_after = 6         

# how often each kind of view is made
share_meter_views = 0.5        

# noise (Hz). Each meter view gets a noise size between noise_meter (measured on the real Nordic meter
noise_meter = 0.0005
noise_meter_max = 0.0012
noise_pmu = 0.001              
input_error = 0.10             

# two kinds of trip (see simulated_dataset.ipynb, trip_type):

share_turbine_trips = 0.5
run_down_max = 0.4


def swing_rocof(mw_lost, inertia_mws):
    return mw_lost * nominal_hz / (2 * inertia_mws)


# Slowing each bus's frequency change after the trip as if the lost power ran down with time constant tau instead of vanishing at once
def run_down(bus_f, tau):
    if tau <= 0:
        return bus_f
    a = 1 - np.exp(-0.01 / tau)
    slow = bus_f.copy()
    for k in range(trip_row + 1, len(bus_f)):
        slow[k] = slow[k - 1] + a * (bus_f[k] - slow[k - 1])
    return slow


# Computing each bus's label, the largest 500 ms RoCoF ending 10 to 500 ms after the trip
def pmu_labels(bus_f):
    k = np.arange(1, 51)
    return (np.abs(bus_f[trip_row + k] - bus_f[trip_row + k - 50]) / 0.5).max(axis=0)


# Computing the 500 ms RoCoF a real 100 ms meter would report, after a 5-value rolling median
def meter_label(frequency):
    smooth = pd.Series(frequency).rolling(5, center=True, min_periods=1).median().values
    k0 = meter_before
    ends = np.arange(k0, k0 + 5)
    return np.abs(smooth[ends] - smooth[ends - 5]).max() / 0.5


# Turning the frequency seen up to now into one token per PMU and time
def tokens_for(frequency, times, at_tripped, baseline, now):
    keep = times <= now + 1e-9
    n_pmus, n_kept = frequency.shape[1], keep.sum()
    change = (frequency[keep] - np.asarray(baseline)).T          # one row per PMU, one column per kept time
    rows = np.column_stack([change.ravel(), np.tile(times[keep], n_pmus), np.repeat(np.arange(n_pmus), n_kept), np.repeat(np.asarray(at_tripped, dtype=float), n_kept)])
    return rows.astype(np.float32).reshape(-1, 4)


# Making one random meter or PMU view of a simulated trip, with its trip type, run-down, noise, input errors and now
def andes_view(sample, rng, now=None, kind=None, tau=None, trip_type=None):
    if kind is None:
        kind = "meter" if rng.random() < share_meter_views else "pmu"
    if trip_type is None:
        trip_type = "turbine" if rng.random() < share_turbine_trips else "breaker"
        # links and the offshore farm have no turbine, so they are always breaker trips (high_snsp_design.md, 8)
        if not sample.get("has_turbine", True):
            trip_type = "breaker"
    if tau is None:
        tau = rng.uniform(0, run_down_max) if trip_type == "turbine" else 0.0
    bus_f = run_down(sample["bus_f_turbine"] if trip_type == "turbine" else sample["bus_f"], tau)

    # MW lost and inertia as an operator would know them: about ±10% off
    mw = sample["trip_mw"] * rng.uniform(1 - input_error, 1 + input_error)
    inertia = sample["inertia_left"] * rng.uniform(1 - input_error, 1 + input_error)
    swing = swing_rocof(mw, inertia)

    if kind == "meter":
        # one PMU, never the tripped generator's own bus (the real meter is not at the generator)
        choices = [b for b in range(16) if b != sample["trip_slot"]]
        bus = rng.choice(choices)
        # the meter's clock is not lined up with the trip: its first value after the trip is 10 to 100 ms later
        first_after = trip_row + rng.integers(1, 11)
        rows = first_after + 10 * np.arange(-meter_before, meter_after + 1)
        f = bus_f[rows, bus] + rng.normal(0, rng.uniform(noise_meter, noise_meter_max), len(rows))
        label = meter_label(f)
        times = meter_step * np.arange(-meter_before, meter_after + 1)
        if now is None:
            now = meter_step * rng.integers(0, 6)          # 0, 0.1, ... 0.5 s
        after = times >= 0
        tokens = tokens_for(f[after, None], times[after], [0], [f[~after].mean()], now)
        return {"tokens": tokens, "context": np.array([swing, meter_step], dtype=np.float32), "targets": np.array([label], dtype=np.float32), "swing": swing, "now": now, "trip_type": trip_type, "tau": tau,"buses": np.array([bus]), "mw": mw, "inertia": inertia}

    # pmu view: 1 to 16 PMUs at 10 ms, in a random order. Labels from the run-down trace, before the noise.
    n_pmus = rng.integers(1, 17)
    buses = rng.permutation(16)[:n_pmus]
    labels = pmu_labels(bus_f)[buses]
    f = bus_f[:, buses] + rng.normal(0, noise_pmu, (n_rows, n_pmus))
    baseline = f[:trip_row + 1].mean(axis=0)              # the 0.5 s before the trip
    times = 0.01 * (np.arange(n_rows) - trip_row)
    if now is None:
        now = 0.01 * rng.integers(0, 51)                   # 0, 0.01, ... 0.5 s
    after = (times >= 0) & (times <= 0.5 + 1e-9)
    at_tripped = (buses == sample["trip_slot"]).astype(float)
    tokens = tokens_for(f[after], times[after], at_tripped, baseline, now)
    return {"tokens": tokens, "context": np.array([swing, 0.01], dtype=np.float32), "targets": labels.astype(np.float32), "swing": swing, "now": now, "trip_type": trip_type, "tau": tau, "buses": buses, "mw": mw, "inertia": inertia}


# Making the view of a real 100 ms meter trip from its values 0.5 s before to 0.6 s after, with the swing RoCoF or 0
def real_meter_view(f, now, swing):
    times = meter_step * np.arange(-meter_before, meter_after + 1)
    after = times >= 0
    tokens = tokens_for(f[after, None], times[after], [0], [f[~after].mean()], now)
    return {"tokens": tokens, "context": np.array([swing, meter_step], dtype=np.float32), "targets": np.array([meter_label(f)], dtype=np.float32), "swing": swing, "now": now}


# Making the view of a real Nordic trip with its own swing RoCoF
def nordic_view(trip, now):
    return real_meter_view(trip["f"], now, swing_rocof(trip["mw_lost"], trip["inertia_mws"]))


# Stacking views of different sizes into arrays, with masks that mark the real entries
def pad_batch(views):
    n = len(views)
    max_tokens = max(1, max(len(v["tokens"]) for v in views))
    max_pmus = max(len(v["targets"]) for v in views)
    width = views[0]["tokens"].shape[1]                    # 4 values per token, 5 with the distance
    tokens = np.zeros((n, max_tokens, width), dtype=np.float32)
    token_mask = np.zeros((n, max_tokens), dtype=bool)
    targets = np.zeros((n, max_pmus), dtype=np.float32)
    target_mask = np.zeros((n, max_pmus), dtype=bool)
    for i, v in enumerate(views):
        tokens[i, :len(v["tokens"])] = v["tokens"]
        token_mask[i, :len(v["tokens"])] = True
        targets[i, :len(v["targets"])] = v["targets"]
        target_mask[i, :len(v["targets"])] = True
    return {"tokens": tokens, "token_mask": token_mask,
            "context": np.stack([v["context"] for v in views]),
            "targets": targets, "target_mask": target_mask,
            "swing": np.array([v["swing"] for v in views], dtype=np.float32),
            "now": np.array([v["now"] for v in views], dtype=np.float32)}
