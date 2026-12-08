# Loading the v2 model and predicting the worst 500 ms RoCoF at each PMU for one trip, with timings
# Run from the project folder:  .venv/Scripts/python.exe demo_script.py
# Model code copied unchanged from spatiotemporal_v2.ipynb (cells 1, 4 and 5)
import os
import sys
import time
import numpy as np
import torch
from torch import nn 

sys.path.insert(0, os.getcwd())
import training_views as tv

quantile_levels = [0.1, 0.2, 0.5, 0.8, 0.9]
target_scale = 0.3
slope_scale = 0.3
distance_scale = 0.05
d_model = 64
layers = 3
heads = 4
alarm = 1.0
weights = "data/training/spatiotemporal_v2/v2_main.pt"


def shape_values(tokens):
    change = tokens[:, 0]
    times = tokens[:, 1]
    slots = tokens[:, 2].astype(int)
    last_slope = np.zeros(len(tokens))
    average_slope = np.zeros(len(tokens))
    worst = np.zeros(len(tokens))
    for slot in np.unique(slots):
        mine = np.nonzero(slots == slot)[0]
        c = change[mine]
        t = times[mine]
        average = np.where(t > 0, c / np.maximum(t, 1e-9), 0.0)
        back = np.minimum(np.searchsorted(t, t - 0.1 - 1e-4), len(t) - 1)
        has_back = np.abs(t[back] - (t - 0.1)) < 1e-4
        last_slope[mine] = np.where(has_back, (c - c[back]) / 0.1, average)
        average_slope[mine] = average
        worst[mine] = np.maximum.accumulate(np.abs(c)) / 0.5
    return np.column_stack([last_slope, average_slope, worst])


def make_view(sample, rng, **settings):
    view = tv.andes_view(sample, rng, **settings)
    slots = view["tokens"][:, 2].astype(int)
    token_distance = sample["distance"][view["buses"][slots]]
    tokens = np.column_stack([view["tokens"], token_distance])
    view["tokens"] = np.column_stack([tokens, shape_values(tokens)]).astype(np.float32)
    view["pmu_distance"] = sample["distance"][view["buses"]]
    return view


class RoCoFModelV2(nn.Module):
    def __init__(self):
        super().__init__()
        self.token_in = nn.Linear(7, d_model)
        self.slot = nn.Embedding(16, d_model)
        self.context_in = nn.Linear(2, d_model)
        layer = nn.TransformerEncoderLayer(d_model, heads, 2 * d_model, dropout=0.1, batch_first=True)
        self.encoder = nn.TransformerEncoder(layer, layers)
        self.head = nn.Sequential(nn.Linear(2 * d_model, d_model), nn.GELU(), nn.Linear(d_model, len(quantile_levels)))

    def forward(self, tokens, token_mask, context, newest):
        slots = tokens[..., 2].long()
        x = torch.stack([tokens[..., 0] / 0.1, tokens[..., 1] / 0.5, tokens[..., 3], tokens[..., 4] / distance_scale, tokens[..., 5] / slope_scale, tokens[..., 6] / slope_scale, tokens[..., 7] / slope_scale], dim=-1)
        x = self.token_in(x) + self.slot(slots)
        c = self.context_in(torch.stack([context[:, 0] / 0.3, context[:, 1] / 0.1], dim=-1)).unsqueeze(1)
        mask = torch.cat([torch.ones_like(token_mask[:, :1]), token_mask], dim=1)
        h = self.encoder(torch.cat([c, x], dim=1), src_key_padding_mask=~mask)
        summary, h = h[:, 0], h[:, 1:]
        per_pmu = torch.gather(h, 1, newest.unsqueeze(-1).expand(-1, -1, d_model))
        out = self.head(torch.cat([per_pmu, summary.unsqueeze(1).expand(-1, newest.shape[1], -1)], dim=-1))
        steps = nn.functional.softplus(out[..., 1:])
        return torch.cat([out[..., :1], out[..., :1] + torch.cumsum(steps, dim=-1)], dim=-1)


def newest_tokens(views, max_pmus):
    newest = np.zeros((len(views), max_pmus), dtype=np.int64)
    for i, v in enumerate(views):
        slots = v["tokens"][:, 2].astype(int)
        for slot in range(len(v["targets"])):
            newest[i, slot] = np.nonzero(slots == slot)[0][-1]
    return newest


def predict_one(model, view):
    b = tv.pad_batch([view])
    newest = newest_tokens([view], b["targets"].shape[1])
    with torch.no_grad():
        pred = model(torch.tensor(b["tokens"]), torch.tensor(b["token_mask"]), torch.tensor(b["context"]), torch.tensor(newest))
    return pred.numpy()[0] * target_scale


# 1. Loading the model
model = RoCoFModelV2()
if os.path.exists(weights):
    model.load_state_dict(torch.load(weights))
    print("loaded", weights)
else:
    print("NOTE:", weights, "not found (download data/ from Zenodo). Using untrained weights: timings are real, predictions are not.")
model.eval()

# 2. One trip: a made-up 400 MW loss at 16 PMUs, shaped like an ANDES trace (201 rows, 10 ms)
rng = np.random.default_rng(0)
t = 0.01 * (np.arange(tv.n_rows) - tv.trip_row)
fall = np.clip(t, 0, None)
bus_f = 50 - np.outer(0.6 * fall, rng.uniform(0.9, 1.3, 16))
sample = {"bus_f": bus_f, "bus_f_turbine": bus_f, "has_turbine": True, "trip_slot": 3, "trip_mw": 400.0, "inertia_left": 20000.0, "distance": rng.uniform(0.0, 0.1, 16)}

# 3. Predicting at three moments after the trip, with all 16 PMUs
for now in (0.0, 0.25, 0.5):
    view = make_view(sample, np.random.default_rng(1), now=now, kind="pmu", trip_type="breaker")
    while len(view["buses"]) < 16:                     # andes_view picks 1-16 PMUs at random; keep a 16-PMU view
        view = make_view(sample, rng, now=now, kind="pmu", trip_type="breaker")
    q = predict_one(model, view)
    print(f"now = {int(now * 1000)} ms, {len(view['tokens'])} tokens; first PMU (bus slot {view['buses'][0]}): 10/20/50/80/90% = {np.round(q[0], 3)} Hz/s, alarm = {bool(q[0, 3] > alarm)}")

# 4. Timing one prediction (model only, and with the input preparation), after a warm-up
for threads in (torch.get_num_threads(), 1):
    torch.set_num_threads(threads)
    for now in (0.1, 0.5):
        view = make_view(sample, np.random.default_rng(1), now=now, kind="pmu", trip_type="breaker")
        while len(view["buses"]) < 16:
            view = make_view(sample, rng, now=now, kind="pmu", trip_type="breaker")
        b = tv.pad_batch([view])
        args = (torch.tensor(b["tokens"]), torch.tensor(b["token_mask"]), torch.tensor(b["context"]), torch.tensor(newest_tokens([view], 16)))
        with torch.no_grad():
            for _ in range(20):
                model(*args)
            runs = []
            for _ in range(200):
                s = time.perf_counter(); model(*args); runs.append(time.perf_counter() - s)
        seed = next(k for k in range(1000) if len(make_view(sample, np.random.default_rng(k), now=now, kind="pmu", trip_type="breaker")["buses"]) == 16)
        full = []
        for _ in range(100):
            s = time.perf_counter()
            v = make_view(sample, np.random.default_rng(seed), now=now, kind="pmu", trip_type="breaker")
            predict_one(model, v)
            full.append(time.perf_counter() - s)
        print(f"{threads:2d} CPU threads, now = {int(now * 1000)} ms ({len(view['tokens'])} tokens): model {np.median(runs) * 1000:.1f} ms median ({np.percentile(runs, 95) * 1000:.1f} ms slowest 5%), with input preparation {np.median(full) * 1000:.1f} ms")
