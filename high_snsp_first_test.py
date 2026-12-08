# Running the first short test of the high-SNSP steps, one trip each at 75, 80, 95 and 100% SNSP, and checking the power flow, calm, RoCoF, line loading, grid-forming model and battery
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import andes

case = "ieee39_ireland_gov_realistic.xlsx"      
out_dir = "data/high_snsp/first_test/"
nominal_hz = 50
event_time = 1.0       
end_time = 6.0          
solver_step = 0.005     
save_step = 0.01           
n_pmu = 16            

# synchronous units (case Edits 3 and 4) and condensers
h_sync = 7.5          
unit_pmax = {1: 464, 2: 285, 3: 386, 4: 397, 5: 402, 6: 431, 7: 408, 8: 339, 9: 463, 10: 444}   # MW
min_stable = 0.40    
lcis1 = 10963 / 6      
lcis2 = 14000 / 3       

# wind and solar plants: one for each IEEE generator, sized like the IEEE dispatch of that generator (MW,
# ieee39_full.xlsx in ANDES), so the lines carry roughly what they were built for.
plant_sites = {3: 436, 6: 646, 10: 725, 19: 652, 20: 508, 22: 687, 23: 580, 27: 322, 29: 765, 1: 574}
link_buses = {"EWIC": 14, "MOYLE": 23, "GREENLINK": 25, "CELTIC": 15}
battery_bus = 7

# grid-forming inverters (high_snsp_design.md, settings 5-7)
h_gfm = 5.0             
test_gfm_droop = 0.04     
gfm_loading = 0.8      

# FFR battery (setting 9)
ffr_trigger_hz = 49.9  
ffr_full_hz = 49.6     
ffr_lag = 0.15         

# the steps (high_snsp_design.md, sections 2 and 4). Links are loads in MW: negative = import, positive = export.
steps = {
    # 75 (2024, today): 7 units, Moneypoint. EWIC and Moyle import as in today's case; Greenlink is not used, as it started in April 2025 (R11)
    75: {"snsp": 0.75, "demand_scale": 1.0,
         "units": [2, 3, 4, 5, 6, 7, 8], "slack_unit": 6,
         "condensers": {10: 4000},
         "links": {"EWIC": -500, "MOYLE": -400},
         "gfm_buses": [], "ffr_mw": 0.4 * 500, "trip": "EWIC"},
    80: {"snsp": 0.80, "demand_scale": 1.0,
         "units": [2, 3, 4, 5, 6, 7, 8], "slack_unit": 6,
         "condensers": {10: 4000},                                
         "links": {"EWIC": -500, "MOYLE": -400, "GREENLINK": -500},
         "gfm_buses": [], "ffr_mw": 0.4 * 500, "trip": "EWIC"},      
    95: {"snsp": 0.95, "demand_scale": 6580 / 5856,
         "units": [2, 3, 8], "slack_unit": 3,
         "condensers": {10: 4000, 1: lcis1, 4: lcis1, 5: lcis1, 6: lcis1, 7: lcis1, 9: lcis1},
         "links": {"EWIC": 500, "MOYLE": 500, "GREENLINK": 500, "CELTIC": -700},
         "gfm_buses": [20, 10], "gfm_share": 0.2, "ffr_mw": 0.7 * 700, "trip": "CELTIC"},
    100: {"snsp": 1.0, "demand_scale": 1.0,
          "units": [], "slack_unit": None,
          "condensers": {10: 4000, 1: lcis1, 4: lcis1, 5: lcis1, 6: lcis1, 7: lcis1, 9: lcis1, 2: lcis2, 3: lcis2, 8: lcis2},
          "links": {"CELTIC": -700},
          "gfm_buses": [20, 10, 29], "gfm_share": 0.4, "ffr_mw": 0.7 * 700, "trip": "CELTIC"},
}
# grid-forming share 20% and 40%: inside 0-20% and 30-50%. FFR 70%: inside 60-80%. Test settings.

# GENCLS is the grid-forming model used. REGCV1 and REGF2 are run once at step 100 to show why not (the first run
# of this test
runs = [(75, None), (80, None), (95, "GENCLS"), (100, "GENCLS"), (100, "REGCV1"), (100, "REGF2")]



# Reading the bus voltages of the original IEEE 39-bus power flow, used as the plants' voltage set-points
def ieee_bus_voltages():
    ss = andes.load(andes.get_case("ieee39/ieee39_full.xlsx"), no_output=True, default_config=True)
    ss.PFlow.run()
    return dict(zip(ss.Bus.idx.v, ss.Bus.v.v))


# Writing the case file for one run and returning its path and the planned balance
def build_case(step, gfm_model):
    s = steps[step]
    sheets = pd.read_excel(case, sheet_name=None)
    bus_vn = dict(zip(sheets["Bus"]["idx"], sheets["Bus"]["Vn"]))
    bus_v = ieee_bus_voltages()

    # demand: the 19 IEEE loads, scaled. The old wind and link rows are dropped and the links added again
    pq = sheets["PQ"]
    pq = pq[pq["idx"].str.startswith("PQ_")].copy()
    pq[["p0", "q0"]] = pq[["p0", "q0"]] * s["demand_scale"]
    demand_mw = pq["p0"].sum() * 100
    links = [{"idx": name, "u": 1, "name": name, "bus": link_buses[name], "Vn": bus_vn[link_buses[name]], "p0": mw / 100, "q0": 0.0, "vmax": 1.2, "vmin": 0.8, "owner": 1} for name, mw in s["links"].items()]
    sheets["PQ"] = pd.concat([pq, pd.DataFrame(links)], ignore_index=True)
    imports = -sum(mw for mw in s["links"].values() if mw < 0)
    exports = sum(mw for mw in s["links"].values() if mw > 0)

    # the balance: synchronous units get (1 - SNSP) of demand plus exports, inverters the rest
    sync_mw = (1 - s["snsp"]) * (demand_mw + exports)
    inverter_mw = demand_mw + exports - imports - sync_mw
    pmax_online = sum(unit_pmax[u] for u in s["units"])
    dispatch = {u: sync_mw * unit_pmax[u] / pmax_online for u in s["units"]}
    for u, mw in dispatch.items():
        if mw < min_stable * unit_pmax[u] - 0.5:
            raise ValueError(f"step {step}: unit {u} at {mw:.0f} MW is below its minimum stable output")

    # synchronous units: online units keep their data, condensers run at 0 MW with no governor, the rest are removed
    gens = pd.concat([sheets["PV"], sheets["Slack"].drop(columns="a0")], ignore_index=True)
    genrou = sheets["GENROU"]
    keep = list(s["units"]) + list(s["condensers"])
    gens = gens[gens["idx"].isin(keep)].copy()
    genrou = genrou[genrou["gen"].isin(keep)].copy()
    for u, mw in dispatch.items():
        gens.loc[gens["idx"] == u, "p0"] = mw / 100
    for u, mvas in s["condensers"].items():
        gens.loc[gens["idx"] == u, ["p0", "pmax", "Sn"]] = [0.0, 0.0, mvas / h_sync]
        genrou.loc[genrou["gen"] == u, ["Sn", "M"]] = [mvas / h_sync, 2 * h_sync]
    unit_inertia = (h_sync * genrou.loc[genrou["gen"].isin(s["units"]), "Sn"]).sum()
    sheets["GENROU"] = genrou
    sheets["TGOV1NDB"] = sheets["TGOV1NDB"][sheets["TGOV1NDB"]["syn"].isin(["GENROU_" + str(u) for u in s["units"]])]
    sheets["IEEEX1"] = sheets["IEEEX1"][sheets["IEEEX1"]["syn"].isin(genrou["idx"])]
    sheets["IEEEST"] = sheets["IEEEST"][sheets["IEEEST"]["avr"].isin(sheets["IEEEX1"]["idx"])]

    # inverter plants: grid-forming on gfm_buses, grid-following on the others, and one FFR battery
    gfm_mw = s.get("gfm_share", 0.0) * inverter_mw
    gfl_mw = inverter_mw - gfm_mw
    new_gens, regca1, reeca1, regcv1, regf2, pll2, gencls, gfm_droop = [], [], [], [], [], [], [], []
    gfm_weight = sum(w for b, w in plant_sites.items() if b in s["gfm_buses"])
    gfl_weight = sum(plant_sites.values()) - gfm_weight
    for bus in list(plant_sites) + [battery_bus]:
        is_battery = bus == battery_bus
        is_gfm = bus in s["gfm_buses"]
        if is_battery:
            name, mw, sn = "BAT", 0.0, s["ffr_mw"]
        elif is_gfm:
            name, mw = "INV_" + str(bus), gfm_mw * plant_sites[bus] / gfm_weight
            sn = mw / gfm_loading
        else:
            name, mw = "INV_" + str(bus), gfl_mw * plant_sites[bus] / gfl_weight
            sn = mw
        new_gens.append({"idx": name, "u": 1, "name": name, "Sn": sn, "Vn": bus_vn[bus], "bus": bus, "p0": mw / 100, "q0": 0.0, "pmax": 999.0, "pmin": 0.0, "qmax": 999.0, "qmin": -999.0, "v0": bus_v[bus], "vmax": 1.4, "vmin": 0.6, "ra": 0.0, "xs": 0.1})
        if is_gfm and gfm_model == "GENCLS":
            # a virtual synchronous machine in its simplest form
            gencls.append({"idx": "GFM_" + str(bus), "u": 1, "bus": bus, "gen": name, "Sn": sn, "Vn": bus_vn[bus], "fn": nominal_hz, "D": 0.0, "M": 2 * h_gfm, "ra": 0.0, "xd1": 0.2})
            gfm_droop.append({"idx": "GFMGOV_" + str(bus), "u": 1, "syn": "GFM_" + str(bus), "R": test_gfm_droop, "VMAX": 1.0, "VMIN": 0.0, "T1": 0.05, "T2": 1.0, "T3": 1.0, "Dt": 0.0})
        elif is_gfm and gfm_model == "REGCV1":
            # VSG: M dw/dt = Pref - kw dw - Pe - D dw (M, D, kw on the device base)
            regcv1.append({"idx": "GFM_" + str(bus), "u": 1, "bus": bus, "gen": name, "Sn": sn, "fn": nominal_hz, "M": 2 * h_gfm, "D": 0.0, "kw": 1 / test_gfm_droop, "kv": 0.0})
        elif is_gfm and gfm_model == "REGF2":
            # EPRI VSM: mf, wdrp and dd act on the 100 MVA system base, so they are scaled by the rating here
            regf2.append({"idx": "GFM_" + str(bus), "u": 1, "bus": bus, "gen": name, "Sn": sn, "fn": nominal_hz, "mf": 2 * h_gfm * sn / 100, "wdrp": test_gfm_droop * 100 / sn, "dd": 0.11 * sn / 100, "pll": "PLL_" + str(bus)})
            pll2.append({"idx": "PLL_" + str(bus), "u": 1, "bus": bus, "fn": nominal_hz})
        else:
            # grid-following: constant P and Q, no frequency response (no headroom: assumption, setting 8)
            regca1.append({"idx": "REGCA1_" + name, "u": 1, "bus": bus, "gen": name, "Sn": sn, "Lvplsw": 0})
            reeca1.append({"idx": "REECA1_" + name, "u": 1, "reg": "REGCA1_" + name, "PFFLAG": 0, "VFLAG": 0, "QFLAG": 0, "PFLAG": 0, "PQFLAG": 1, "PMAX": 1.0, "PMIN": 0.0})

    # which generator is the slack: an online unit, or the first grid-forming plant at step 100
    gens = pd.concat([gens, pd.DataFrame(new_gens)], ignore_index=True)
    slack = s["slack_unit"] if s["slack_unit"] is not None else "INV_" + str(s["gfm_buses"][0])
    sheets["Slack"] = gens[gens["idx"] == slack].assign(a0=0.0)
    sheets["PV"] = gens[gens["idx"] != slack]

    sheets["REGCA1"] = pd.DataFrame(regca1)
    sheets["REECA1"] = pd.DataFrame(reeca1)
    if gencls:
        sheets["GENCLS"] = pd.DataFrame(gencls)
        sheets["TGOV1N"] = pd.DataFrame(gfm_droop)
    if regcv1:
        sheets["REGCV1"] = pd.DataFrame(regcv1)
    if regf2:
        sheets["REGF2"] = pd.DataFrame(regf2)
        sheets["PLL2"] = pd.DataFrame(pll2)

    # the battery's plant controller gives the FFR: P rises by Dup x (frequency drop past the trigger), in pu.
    drop_to_full = (ffr_trigger_hz - ffr_full_hz) / nominal_hz
    sheets["BusFreq"] = pd.concat([sheets["BusFreq"], pd.DataFrame([{
        "idx": "BusFreq_BAT", "u": 1, "name": "BusFreq_BAT", "bus": battery_bus, "Tf": 0.02, "Tw": 0.02,
        "fn": nominal_hz}])], ignore_index=True)
    sheets["REPCA1"] = pd.DataFrame([{
        "idx": "REPCA1_BAT", "u": 1, "ree": "REECA1_BAT", "busf": "BusFreq_BAT", "VCFlag": 0, "RefFlag": 0,
        "Fflag": 1, "PLflag": 0, "Rc": 0.0, "Xc": 0.0, "Kpg": 1.0, "Kig": 0.0, "Tg": ffr_lag,
        "fdbd1": -(nominal_hz - ffr_trigger_hz) / nominal_hz, "fdbd2": (nominal_hz - ffr_trigger_hz) / nominal_hz,
        "femax": 999.0, "femin": -999.0, "Pmax": s["ffr_mw"] / 100, "Pmin": 0.0,
        "Dup": s["ffr_mw"] / 100 / drop_to_full, "Ddn": 0.0}])

    # the trip: the link is switched off at event_time
    sheets["Toggler"] = pd.DataFrame([{"idx": "Toggler_1", "u": 1, "name": "Toggler_1", "model": "PQ", "dev": s["trip"], "t": event_time}])

    name = f"step{step}" + ("" if gfm_model is None else "_" + gfm_model)
    path = out_dir + "case_" + name + ".xlsx"
    with pd.ExcelWriter(path) as writer:
        for sheet, df in sheets.items():
            df = df.drop(columns="uid", errors="ignore")
            df.insert(0, "uid", range(len(df)))
            df.to_excel(writer, sheet_name=sheet, index=False)

    gfm_rating = gfm_mw / gfm_loading
    info = {"run": name, "step": step, "gfm_model": gfm_model, "demand_mw": demand_mw, "exports_mw": exports,
            "imports_mw": imports, "planned_sync_mw": sync_mw, "planned_inverter_mw": inverter_mw,
            "planned_gfm_mw": gfm_mw, "ffr_mw": s["ffr_mw"], "trip": s["trip"], "trip_mw": -s["links"][s["trip"]],
            "inertia_sync_mws": unit_inertia + sum(s["condensers"].values()),
            "inertia_gfm_mws": h_gfm * gfm_rating}
    return path, info


# Returning the active power into each line at its bus1 end, in MW
def line_flows_mw(ss):
    return line_flows(ss)[0]


# Computing each line's active power at its bus1 end and the larger apparent power of its two ends, with the ANDES line equations
def line_flows(ss):
    line = ss.Line
    v = np.array(ss.Bus.v.v)
    a = np.array(ss.Bus.a.v)
    i1 = ss.Bus.idx2uid(line.bus1.v)
    i2 = ss.Bus.idx2uid(line.bus2.v)
    v1, v2, angle = v[i1], v[i2], a[i1] - a[i2] - np.array(line.phi.v)
    ghk, bhk = np.array(line.ghk.v), np.array(line.bhk.v)
    gh, bh, itap = np.array(line.gh.v), np.array(line.bh.v), np.array(line.itap.v)
    p1 = v1 ** 2 * (gh + ghk) * itap ** 2 - v1 * v2 * (ghk * np.cos(angle) + bhk * np.sin(angle)) * itap
    q1 = -v1 ** 2 * (bh + bhk) * itap ** 2 - v1 * v2 * (ghk * np.sin(angle) - bhk * np.cos(angle)) * itap
    p2 = v2 ** 2 * (gh + ghk) - v1 * v2 * (ghk * np.cos(angle) - bhk * np.sin(angle)) * itap
    q2 = -v2 ** 2 * (bh + bhk) + v1 * v2 * (ghk * np.sin(angle) + bhk * np.cos(angle)) * itap
    on = ss.config.mva * np.array(line.u.v)
    return p1 * on, np.maximum(np.hypot(p1, q1), np.hypot(p2, q2)) * on


# Line ratings: rateA (MVA) of the IEEE 39-bus case as published with MATPOWER (case39.m, "line flow limits ... from
# [4]", the PSERC TC Calculator data).
ratings_file = "../raw_sources/MATPOWER_case39_IEEE_39_bus_claude.m"


# Reading each line's rateA in MVA from the MATPOWER file, in both bus orders
def line_ratings():
    with open(ratings_file) as file:
        text = file.read()
    block = text.split("mpc.branch = [")[1].split("];")[0]
    ratings = {}
    for row in block.strip().splitlines():
        values = row.strip().rstrip(";").split()
        bus1, bus2, rate_a = int(values[0]), int(values[1]), float(values[5])
        ratings[(bus1, bus2)] = ratings[(bus2, bus1)] = rate_a
    return ratings


# Tabulating every line's MW, MVA, rating and loading
def line_loading(ss, ratings):
    p, s = line_flows(ss)
    table = pd.DataFrame({"bus1": ss.Line.bus1.v, "bus2": ss.Line.bus2.v, "mw": p, "mva": s, "transformer": np.array(ss.Line.trans.v) == 1})
    table["rating_mva"] = [ratings[(b1, b2)] for b1, b2 in zip(table["bus1"], table["bus2"])]
    table["loading"] = table["mva"] / table["rating_mva"]
    return table.sort_values("loading", ascending=False)


# Finding the largest line flow in a case file from a power flow only
def heaviest_line_mw(path):
    ss = andes.load(path, no_output=True, default_config=True)
    ss.PFlow.run()
    return np.abs(line_flows_mw(ss)).max()


# Working out the line loading of a reference case from a power flow only
def reference_loading(path, ratings):
    ss = andes.load(path, setup=False, no_output=True, default_config=True)
    ss.PQ.config.pq2z = 0
    ss.PQ.config.p2p = 1
    ss.PQ.config.p2z = 0
    ss.setup()
    ss.PFlow.run()
    return line_loading(ss, ratings)


# Running the power flow and a 6 s simulation and returning the check results and the traces for the figure
def run_case(path, info, ieee_heaviest):
    result = {}
    ss = andes.load(path, setup=False, no_output=True, default_config=True)
    ss.config.freq = nominal_hz
    ss.PQ.config.pq2z = 0     
    ss.PQ.config.p2p = 1
    ss.PQ.config.p2z = 0
    ss.setup()

    # 1 and 4: power flow, SNSP and line flows
    ss.PFlow.run()
    result["power_flow_ok"] = bool(ss.PFlow.converged)
    if not result["power_flow_ok"]:
        return result, None
    p_mw = dict(zip(ss.PV.idx.v + ss.Slack.idx.v, 100 * np.append(ss.PV.p.v, ss.Slack.p.v)))
    inverter_mw = sum(mw for g, mw in p_mw.items() if str(g).startswith("INV_"))
    sync_mw = sum(mw for g, mw in p_mw.items() if g in steps[info["step"]]["units"])
    result["sync_mw"] = sync_mw
    result["inverter_mw"] = inverter_mw
    result["snsp_after_power_flow"] = (inverter_mw + info["imports_mw"]) / (info["demand_mw"] + info["exports_mw"])
    result["losses_mw"] = sum(p_mw.values()) + info["imports_mw"] - info["demand_mw"] - info["exports_mw"]
    result["bus_v_min"] = min(ss.Bus.v.v)
    result["bus_v_max"] = max(ss.Bus.v.v)
    result["heaviest_line_mw"] = np.abs(line_flows_mw(ss)).max()
    result["heaviest_line_vs_ieee"] = result["heaviest_line_mw"] / ieee_heaviest
    loading = line_loading(ss, line_ratings())
    loading.to_csv(out_dir + "lines_" + info["run"] + ".csv", index=False)
    over = loading[loading["loading"] > 1]
    result["highest_line_loading"] = loading["loading"].iloc[0]
    result["lines_over_rating"] = len(over)
    result["lines_over_rating_list"] = "; ".join(f"{b1}-{b2} {l:.0%}" for b1, b2, l in zip(over["bus1"], over["bus2"], over["loading"]))

    # 1: the simulation
    ss.TDS.config.tf = end_time
    ss.TDS.config.criteria = 0
    ss.TDS.config.tstep = solver_step
    try:
        ss.TDS.run()
    except Exception as error:         
        result["error"] = repr(error)
        return result, None
    result["exit_code"] = ss.exit_code
    if ss.exit_code != 0 or ss.dae.ts.t[-1] < end_time - 0.01:
        result["reached_s"] = ss.dae.ts.t[-1]
        return result, None

    # frequencies on a 10 ms grid: centre of inertia of the spinning machines, and the 16 PMU buses
    t = np.array(ss.dae.ts.t)
    grid = np.round(np.arange(0, end_time, save_step), 2)
    omega = ss.dae.ts.x[:, ss.GENROU.omega.a]
    m = np.array(ss.GENROU.M.v)
    if info["gfm_model"] == "GENCLS": 
        omega = np.column_stack([omega, ss.dae.ts.x[:, ss.GENCLS.omega.a]])
        m = np.append(m, ss.GENCLS.M.v)
    coi = np.interp(grid, t, nominal_hz * (omega * m).sum(axis=1) / m.sum())
    bus_f = nominal_hz * ss.dae.ts.y[:, ss.BusFreq.f.a[:n_pmu]]
    bus_f = np.column_stack([np.interp(grid, t, bus_f[:, b]) for b in range(n_pmu)])
    trip_row = int(round(event_time / save_step))

    # 2: calm before the trip (the first 0.1 s is skipped, while the meters' filters settle)
    before = slice(int(0.1 / save_step), trip_row)
    result["drift_before_trip_mhz"] = 1000 * max(np.abs(coi[before] - nominal_hz).max(), np.abs(bus_f[before] - nominal_hz).max())

    # 3: RoCoF over 500 ms against the swing equation
    k = np.arange(1, 51)
    result["coi_rocof_500ms"] = (coi[trip_row + 50] - coi[trip_row]) / 0.5
    labels = (np.abs(bus_f[trip_row + k] - bus_f[trip_row + k - 50]) / 0.5).max(axis=0)
    result["bus_label_min"] = labels.min()
    result["bus_label_max"] = labels.max()
    result["swing_rocof_sync_only"] = info["trip_mw"] * nominal_hz / (2 * info["inertia_sync_mws"])
    result["swing_rocof_with_gfm"] = info["trip_mw"] * nominal_hz / (
        2 * (info["inertia_sync_mws"] + info["inertia_gfm_mws"]))
    result["coi_lowest_hz"] = coi[trip_row:].min()
    result["bus_v_min_after_trip"] = ss.dae.ts.y[int(np.searchsorted(t, event_time)):, ss.Bus.v.a].min()

    # 6 and 5: battery and grid-forming output (MW) after the trip
    def output_mw(model, idx_list):
        cols = [model.Pe.a[model.idx.v.index(i)] for i in idx_list]
        return np.interp(grid, t, 100 * ss.dae.ts.y[:, cols].sum(axis=1))
    battery = output_mw(ss.REGCA1, ["REGCA1_BAT"])
    result["battery_mw_at_500ms"] = battery[trip_row + 50]
    gfm = None
    if info["gfm_model"] is not None:
        model = getattr(ss, info["gfm_model"])
        gfm = output_mw(model, model.idx.v)
        result["gfm_extra_mw_at_100ms"] = gfm[trip_row + 10] - gfm[trip_row]
        result["gfm_extra_mw_at_500ms"] = gfm[trip_row + 50] - gfm[trip_row]

    traces = {"t": grid, "coi": coi, "bus_f": bus_f, "battery": battery, "gfm": gfm}
    return result, traces


def plot_run(name, traces, result):
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.5))
    ax = axes[0]
    ax.plot(traces["t"], traces["bus_f"], color="lightgray", linewidth=0.8)
    ax.plot(traces["t"], traces["coi"], color="black", linewidth=2, label="centre of inertia")
    ax.axvline(event_time, color="red", linestyle="--", label="trip")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Frequency (Hz)")
    ax.set_title(f"{name}: frequency (grey: the 16 PMU buses)")
    ax.legend()
    ax = axes[1]
    ax.plot(traces["t"], traces["battery"], label="FFR battery")
    if traces["gfm"] is not None:
        ax.plot(traces["t"], traces["gfm"] - traces["gfm"][int(round(event_time / save_step))], label="grid-forming plants, change from before the trip")
    ax.axvline(event_time, color="red", linestyle="--")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("MW")
    ax.set_title("Battery and grid-forming output")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir + name + ".png", dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(out_dir, exist_ok=True)
    andes.config_logger(stream_level=40)     

    ieee_heaviest = heaviest_line_mw(andes.get_case("ieee39/ieee39_full.xlsx"))
    print(f"heaviest line in the original IEEE 39-bus case: {ieee_heaviest:.0f} MW")
    for label, path in [("original IEEE 39-bus case", andes.get_case("ieee39/ieee39_full.xlsx")), ("today's Irish case (SNSP 48.8%)", case)]:
        table = reference_loading(path, line_ratings())
        over = table[table["loading"] > 1]
        print(f"{label}: highest loading {table['loading'].iloc[0]:.0%}, lines over their rating: " + (", ".join(f"{b1}-{b2} {l:.0%}" for b1, b2, l in zip(over["bus1"], over["bus2"], over["loading"])) or "none"))

    rows = []
    for step, gfm_model in runs:
        path, info = build_case(step, gfm_model)
        result, traces = run_case(path, info, ieee_heaviest)
        rows.append({**info, **result})
        if traces is not None:
            plot_run(info["run"], traces, result)
        print(info["run"], {key: (round(value, 3) if isinstance(value, float) else value) for key, value in result.items()})

    summary = pd.DataFrame(rows)
    summary.to_csv(out_dir + "summary.csv", index=False)
    print(summary.set_index("run").T.to_string())
