# Simulating the level 75, 80, 95 and 100 datasets, drawing each trip's settings, simulating every version and saving the labels and traces
import gc
import os
import sys
import time
import numpy as np
import pandas as pd
import andes
from high_snsp_first_test import (case, nominal_hz, event_time, solver_step, save_step, n_pmu, h_sync, unit_pmax, min_stable,
                                  lcis1, lcis2, plant_sites, link_buses, battery_bus, ieee_bus_voltages, line_ratings,
                                  line_loading)

end_time = 2.6          # s. The labels need 0.5 s after the trip and the saved window 1.5 s (A6); the test ran 6 s
window = 50             # 500 ms = 50 rows of 10 ms
max_draws = 100         # draws allowed per trip before giving up on it

unit_ids = list(range(1, 11))
n_online = 7
moneypoint_mws = 4000   # MW·s (R19)

# the levels (sections 2 and 4). Links are loads in MW: negative = import, positive = export. Greenlink imports from
# level 80, as it started in April 2025 (R11). At 75 and 80, 7 units rotate and Moneypoint sits at the site of a unit
# that is off; at 95 the 3 smallest units run, with Moneypoint and LCIS Phase 1 at the other sites; at 100 no units,
# and LCIS Phase 2 is added. Rounds of all conditions: A5
levels = {
    75: {"snsp": 0.75, "demand_scale": 1.0, "links": {"EWIC": -500, "MOYLE": -400}, "units": "rotate",
         "gfm_share": (0.0, 0.0), "ffr_share": (0.0, 0.75), "rounds": 1, "rising": False},
    80: {"snsp": 0.80, "demand_scale": 1.0, "links": {"EWIC": -500, "MOYLE": -400, "GREENLINK": -500},
         "units": "rotate", "gfm_share": (0.0, 0.0), "ffr_share": (0.0, 0.75), "rounds": 5, "rising": False},
    95: {"snsp": 0.95, "demand_scale": 6580 / 5856,
         "links": {"EWIC": 500, "MOYLE": 500, "GREENLINK": 500, "CELTIC": -700}, "units": [2, 3, 8],
         "condensers": {10: moneypoint_mws, 1: lcis1, 4: lcis1, 5: lcis1, 6: lcis1, 7: lcis1, 9: lcis1},
         "gfm_share": (0.0, 0.2), "ffr_share": (0.6, 0.8), "rounds": 10, "rising": True},
    100: {"snsp": 1.0, "demand_scale": 1.0,
          "links": {"EWIC": 500, "MOYLE": 500, "GREENLINK": 500, "CELTIC": -700}, "units": [],
          "condensers": {10: moneypoint_mws, 1: lcis1, 4: lcis1, 5: lcis1, 6: lcis1, 7: lcis1, 9: lcis1,
                         2: lcis2, 3: lcis2, 8: lcis2},
          "gfm_share": (0.3, 0.5), "ffr_share": (0.6, 0.8), "rounds": 44, "rising": True},
}
link_bus = dict(link_buses, CELTIC=26)  # Celtic at bus 26, not 15 as in the first test (section 6, item 7)

# offshore wind farm at 95 and 100 (section 3.3, section 6 item 7): 700 MW at bus 15; a trip loses 450-700 MW of it
offshore_bus = 15
offshore_mw = 700.0
offshore_trip_mw = (450.0, 700.0)

# FFR battery: each range is drawn uniformly (settings 9 and 15); the volume range is per level
ffr_trigger_hz = (49.8, 49.985) # R5
ffr_full_below_hz = (0.0, 0.3)  # full volume this far below the trigger (R5)
ffr_lag_s = (0.15, 2.0)         # R4 p. 7, as the lag of the battery's plant controller (as in the test)
min_full_below_hz = 0.01        # a static response (0 Hz) is taken as full volume within 0.01 Hz, so the gain is finite
battery_min_mva = 10.0          # our choice: with 1 MVA, a 0.5 MW FFR draw failed at start-up (level 80, trip 22)
# rising frequency (95, 100; section 6 item 3): the FFR device (batteries and links) charges or exports more from
# 50.2 Hz, full volume 0.3 Hz above that (R5 §9.2; Grid Code OC.4.3.4.2.6), with the same volume as for falling
ffr_high_trigger_hz = 50.2
ffr_high_full_above_hz = 0.3

# wind and solar plants (setting 16)
converter_lag_s = 0.02  # REGC_A Tg, typical value (WECC solar guideline 2019, Table 9). The ANDES default is 0.1 s
vc_slope = (0.04, 0.07) # Grid Code slope 2-7% (PPM1.6.2.3); 2-3% made the voltage control unstable in this case
vc_q_span = 0.66        # one slope moves Q from +0.33 to -0.33 of the plant's MW (Grid Code glossary, "Slope")
vc_lag_s = 0.4          # s: 90% of the Q response in 0.98 s, the slowest the Grid Code allows (PPM1.6.2.4)
vc_filter_s = 0.02      # voltage measurement filter (WECC wind guideline 2014, p. 15)
# their turn-down when frequency rises (95, 100; setting 8): 4% droop past 15 mHz, no upward headroom
plant_droop = 0.04
plant_deadband_hz = 0.015
plant_droop_lag_s = (0.15, 5.5) # FFR fast end (R4 p. 7) to the Grid Code's slowest, 60% in 5 s (PPM1.5.3.3)

# grid-forming plants (95, 100): each range is drawn uniformly, one value per trip for all of them
gfm_h_s = (3.0, 10.0)           # setting 6
gfm_droop = (0.02, 0.10)        # setting 11
gfm_droop_lag_s = (0.03, 5.0)   # setting 12
gfm_xd1 = (0.2, 0.5)            # setting 13, on the plant's own rating
gfm_loading = (0.8, 1.0)        # setting 14: output / rating

unit_versions = [("breaker", "off"), ("breaker", "realistic"), ("turbine", "off"), ("turbine", "realistic")]

base = pd.read_excel(case, sheet_name=None)
bus_vn = dict(zip(base["Bus"]["idx"], base["Bus"]["Vn"]))
base_loads = base["PQ"][base["PQ"]["idx"].str.startswith("PQ_")]
unit_bus = dict(zip(base["GENROU"]["gen"], base["GENROU"]["bus"]))
unit_sn = dict(zip(base["GENROU"]["gen"], base["GENROU"]["Sn"]))
pmu_buses = list(base["BusFreq"]["bus"][:n_pmu])


# Working out the settings of one level and its MW balance, with exports counted in the SNSP denominator
def level_settings(level):
    lv = dict(levels[level], level=level)
    lv["demand_mw"] = base_loads["p0"].sum() * 100 * lv["demand_scale"]
    lv["imports_mw"] = -sum(mw for mw in lv["links"].values() if mw < 0)
    lv["exports_mw"] = sum(mw for mw in lv["links"].values() if mw > 0)
    lv["sync_mw"] = (1 - lv["snsp"]) * (lv["demand_mw"] + lv["exports_mw"])
    lv["inverter_mw"] = lv["demand_mw"] + lv["exports_mw"] - lv["imports_mw"] - lv["sync_mw"]
    unit_trips = unit_ids if lv["units"] == "rotate" else lv["units"]
    lv["trips"] = ([("unit", u) for u in unit_trips] + [("link", name) for name in lv["links"]]
                   + ([("offshore", "OFFSHORE")] if lv["rising"] else []))
    lv["governors"] = ["off", "realistic"] if lv["units"] == "rotate" or lv["units"] else ["none"]
    lv["out"] = f"data/high_snsp/level{level}/"
    return lv


# Listing the trip type and governor setting of each run of one trip
def versions(kind, lv):
    if kind == "unit":
        return unit_versions
    return [(kind, g) for g in lv["governors"]]


# Drawing unit outputs that add up to the synchronous MW, each between its minimum stable output and its rating
def draw_outputs(rng, online, sync_mw):
    pmax = np.array([unit_pmax[u] for u in online], dtype=float)
    low = min_stable * pmax
    spare = max(sync_mw - low.sum(), 0.0)
    while True:
        out = low + rng.dirichlet(np.ones(len(online))) * spare
        if (out <= pmax).all():
            return {u: float(mw) for u, mw in zip(online, out)}


# Sharing the wind and solar MW between the plants by site weight, less the offshore farm at 95 and 100
def plant_mw(lv):
    total = lv["inverter_mw"] - (offshore_mw if lv["rising"] else 0.0)
    return {bus: total * w / sum(plant_sites.values()) for bus, w in plant_sites.items()}


# Drawing every setting that the versions of one trip share, with the plant settings from their own generator
def draw_trip(rng, plant_rng, trip, lv):
    kind, which = trip
    if lv["units"] == "rotate":
        while True:
            if kind == "unit":
                # the tripped unit is online, with 6 others picked at random from the other 9 (setting 2)
                others = [u for u in unit_ids if u != which]
                online = [which] + [int(u) for u in rng.choice(others, n_online - 1, replace=False)]
            else:
                online = [int(u) for u in rng.choice(unit_ids, n_online, replace=False)]
            # only sets where every unit can run at its minimum stable output or more (setting 2). At 75 every set
            # can; at 80, 107 of the 120 sets can
            if min_stable * sum(unit_pmax[u] for u in online) <= lv["sync_mw"]:
                break
    else:
        online = list(lv["units"])
    online = sorted(online)
    off = [u for u in unit_ids if u not in online]
    output = draw_outputs(rng, online, lv["sync_mw"]) if online else {}
    if lv["units"] == "rotate":
        condensers = {int(rng.choice(off)): moneypoint_mws}  # Moneypoint at the site of a unit that is off (section 4)
    else:
        condensers = dict(lv["condensers"])
    if kind == "unit":
        trip_mw = output[which]
    elif kind == "link":
        trip_mw = abs(lv["links"][which])
    else:
        trip_mw = None                                      # drawn below
    draw = {"online": online, "condensers": condensers, "output": output,
            "ffr_share": rng.uniform(*lv["ffr_share"]), "ffr_trigger_hz": rng.uniform(*ffr_trigger_hz),
            "ffr_full_below_hz": rng.uniform(*ffr_full_below_hz), "ffr_lag_s": rng.uniform(*ffr_lag_s),
            "vc_slope": plant_rng.uniform(*vc_slope), "gfm_buses": []}
    if lv["rising"]:
        # which plants are grid-forming: in a random order, each one that keeps the share at or under the drawn
        # share; every plant keeps its MW (setting 5, section 6 item 7)
        mw = plant_mw(lv)
        draw["gfm_share_drawn"] = rng.uniform(*lv["gfm_share"])
        share = 0.0
        for bus in rng.permutation(list(plant_sites)):
            if share + mw[bus] / lv["inverter_mw"] <= draw["gfm_share_drawn"]:
                draw["gfm_buses"].append(int(bus))
                share += mw[bus] / lv["inverter_mw"]
        # if that falls short of the level's range (plants come in steps of 5-11%), add the smallest plants left that
        # keep the share inside it
        for bus in sorted([b for b in plant_sites if b not in draw["gfm_buses"]], key=lambda b: mw[b]):
            if share >= lv["gfm_share"][0]:
                break
            if share + mw[bus] / lv["inverter_mw"] <= lv["gfm_share"][1]:
                draw["gfm_buses"].append(bus)
                share += mw[bus] / lv["inverter_mw"]
        draw["gfm_share"] = share
        draw.update({"gfm_h_s": rng.uniform(*gfm_h_s), "gfm_droop": rng.uniform(*gfm_droop),
                     "gfm_droop_lag_s": rng.uniform(*gfm_droop_lag_s), "gfm_xd1": rng.uniform(*gfm_xd1),
                     "gfm_loading": rng.uniform(*gfm_loading), "plant_droop_lag_s": rng.uniform(*plant_droop_lag_s),
                     "offshore_trip_mw": rng.uniform(*offshore_trip_mw)})
        if kind == "offshore":
            trip_mw = draw["offshore_trip_mw"]
    draw["trip_mw"] = trip_mw
    # the slack covers the line losses: the biggest unit online that does not trip, or with no units (100) the
    # biggest grid-forming plant (our choice)
    candidates = [u for u in online if not (kind == "unit" and u == which)]
    if candidates:
        draw["slack"] = max(candidates, key=lambda u: unit_pmax[u])
    else:
        draw["slack"] = "INV_" + str(max(draw["gfm_buses"], key=lambda b: plant_sites[b]))
    return draw


# Adding the converter, electrical and plant controller rows of one grid-following plant part
def grid_following(name, bus, sn, gammap, draw, lv, regca1, reeca1, repca1):
    regca1.append({"idx": "REGCA1_" + name, "u": 1, "bus": bus, "gen": name.split("#")[0], "Sn": sn, "Lvplsw": 0,
                   "Tg": converter_lag_s, "gammap": gammap, "gammaq": gammap})
    reeca1.append({"idx": "REECA1_" + name, "u": 1, "reg": "REGCA1_" + name, "PFFLAG": 0, "VFLAG": 0,
                   "QFLAG": 0, "PFLAG": 0, "PQFLAG": 1, "PMAX": 1.0, "PMIN": 0.0})
    # plant-level voltage control (WECC solar guideline 2019, Table 3: REPC refflag 1, REEC qflag 0): Q moves by
    # vc_q_span x MW for a voltage change of one slope (gain on the 100 MVA base), after a lag
    row = {"idx": "REPCA1_" + name, "u": 1, "ree": "REECA1_" + name, "VCFlag": 0, "RefFlag": 1,
           "Fflag": 0, "PLflag": 0, "Tfltr": vc_filter_s, "Kp": vc_q_span / draw["vc_slope"] * sn / 100,
           "Ki": 0.0, "Tft": 0.0, "Tfv": vc_lag_s, "Vfrz": 0.0, "Kc": 0.0, "dbd1": 0.0, "dbd2": 0.0}
    if lv["rising"]:
        # P falls by Ddn x (frequency rise past the deadband), down to zero, after the drawn lag. Dup = 0: no headroom
        row.update({"Fflag": 1, "busf": "BusFreq_PLANT_" + str(bus), "Kpg": 1.0, "Kig": 0.0,
                    "Tg": draw["plant_droop_lag_s"], "fdbd1": -plant_deadband_hz / nominal_hz,
                    "fdbd2": plant_deadband_hz / nominal_hz, "femax": 999.0, "femin": -999.0,
                    "Pmax": 0.0, "Pmin": -sn / 100, "Ddn": sn / 100 / plant_droop, "Dup": 0.0})
    repca1.append(row)


# Writing the case file of one trip for one governor setting
def build_case(trip, draw, governors, path, lv):
    sheets = {name: df.copy() for name, df in base.items()}
    kind, which = trip

    # demand: the 19 IEEE loads (scaled at 95); the old wind and link rows are dropped and the level's links added
    loads = base_loads.copy()
    loads[["p0", "q0"]] = loads[["p0", "q0"]] * lv["demand_scale"]
    links = [{"idx": name, "u": 1, "name": name, "bus": link_bus[name], "Vn": bus_vn[link_bus[name]],
              "p0": mw / 100, "q0": 0.0, "vmax": 1.2, "vmin": 0.8, "owner": 1} for name, mw in lv["links"].items()]
    sheets["PQ"] = pd.concat([loads, pd.DataFrame(links)], ignore_index=True)

    # synchronous units: online units at their drawn output, condensers at 0 MW, the rest removed
    units, condensers = draw["online"], draw["condensers"]
    gens = pd.concat([sheets["PV"], sheets["Slack"].drop(columns="a0")], ignore_index=True)
    genrou = sheets["GENROU"]
    gens = gens[gens["idx"].isin(units + list(condensers))].copy()
    genrou = genrou[genrou["gen"].isin(units + list(condensers))].copy()
    for u, mw in draw["output"].items():
        gens.loc[gens["idx"] == u, "p0"] = mw / 100
    for site, mws in condensers.items():
        gens.loc[gens["idx"] == site, ["p0", "pmax", "Sn"]] = [0.0, 0.0, mws / h_sync]
        genrou.loc[genrou["gen"] == site, ["Sn", "M"]] = [mws / h_sync, 2 * h_sync]
    sheets["GENROU"] = genrou
    governed = ["GENROU_" + str(u) for u in units] if governors == "realistic" else []
    tgov = sheets["TGOV1NDB"][sheets["TGOV1NDB"]["syn"].isin(governed)].copy()
    if lv["rising"]:
        # a unit turns down only to its minimum stable output (OC.4.3.4.1.8(c), section 6 item 3); VMIN is on its MVA
        tgov["VMIN"] = [min_stable * unit_pmax[int(s.split("_")[1])] / unit_sn[int(s.split("_")[1])] for s in tgov["syn"]]
    sheets["TGOV1NDB"] = tgov
    sheets["IEEEX1"] = sheets["IEEEX1"][sheets["IEEEX1"]["syn"].isin(genrou["idx"])]
    sheets["IEEEST"] = sheets["IEEEST"][sheets["IEEEST"]["avr"].isin(sheets["IEEEX1"]["idx"])]

    # wind and solar plants: grid-following, or grid-forming at the drawn sites (95, 100); the offshore farm (95, 100);
    # the FFR battery
    bus_v = bus_voltages
    ffr_mw = draw["ffr_share"] * draw["trip_mw"]
    new_gens, regca1, reeca1, repca1, gencls, gfm_gov, busfreq = [], [], [], [], [], [], []
    for bus, mw in plant_mw(lv).items():
        name = "INV_" + str(bus)
        is_gfm = bus in draw["gfm_buses"]
        sn = mw / draw["gfm_loading"] if is_gfm else mw
        new_gens.append({"idx": name, "u": 1, "name": name, "Sn": sn, "Vn": bus_vn[bus], "bus": bus,
                         "p0": mw / 100, "q0": 0.0, "pmax": 999.0, "pmin": 0.0, "qmax": 999.0, "qmin": -999.0,
                         "v0": bus_v[bus], "vmax": 1.4, "vmin": 0.6, "ra": 0.0, "xs": 0.1})
        if is_gfm:
            # a virtual synchronous machine in its simplest form: a voltage source behind a reactance with the swing
            # equation (M = 2H), plus a droop with a lag (section 4, ANDES models)
            gencls.append({"idx": "GFM_" + str(bus), "u": 1, "bus": bus, "gen": name, "Sn": sn, "Vn": bus_vn[bus],
                           "fn": nominal_hz, "D": 0.0, "M": 2 * draw["gfm_h_s"], "ra": 0.0, "xd1": draw["gfm_xd1"]})
            gfm_gov.append({"idx": "GFMGOV_" + str(bus), "u": 1, "syn": "GFM_" + str(bus), "R": draw["gfm_droop"],
                            "VMAX": 1.0, "VMIN": 0.0, "T1": draw["gfm_droop_lag_s"], "T2": 1.0, "T3": 1.0, "Dt": 0.0})
        else:
            grid_following(name, bus, sn, 1.0, draw, lv, regca1, reeca1, repca1)
            if lv["rising"]:
                busfreq.append(bus)
    if lv["rising"]:
        # one 700 MW farm with two grid-following parts: the part a trip loses, and the rest (if any) that stays
        name = "OFFSHORE"
        new_gens.append({"idx": name, "u": 1, "name": name, "Sn": offshore_mw, "Vn": bus_vn[offshore_bus],
                         "bus": offshore_bus, "p0": offshore_mw / 100, "q0": 0.0, "pmax": 999.0, "pmin": 0.0,
                         "qmax": 999.0, "qmin": -999.0, "v0": bus_v[offshore_bus], "vmax": 1.4, "vmin": 0.6,
                         "ra": 0.0, "xs": 0.1})
        lost = draw["offshore_trip_mw"]
        stays = offshore_mw - lost
        if stays < 1.0:
            lost, stays = offshore_mw, 0.0
        grid_following("OFFSHORE#TRIP", offshore_bus, lost, lost / offshore_mw, draw, lv, regca1, reeca1, repca1)
        if stays > 0:
            grid_following("OFFSHORE#STAY", offshore_bus, stays, stays / offshore_mw, draw, lv, regca1, reeca1, repca1)
        busfreq.append(offshore_bus)

    # the battery, rated for its FFR volume, but at least battery_min_mva so it can carry the few Mvar it holds before
    # the trip (-2.7 to +5.6 Mvar in the level 75 and 80 cases). The FFR MW is capped by the plant controller's Pmax
    name, sn = "BAT", max(ffr_mw, battery_min_mva)
    new_gens.append({"idx": name, "u": 1, "name": name, "Sn": sn, "Vn": bus_vn[battery_bus], "bus": battery_bus,
                     "p0": 0.0, "q0": 0.0, "pmax": 999.0, "pmin": 0.0, "qmax": 999.0, "qmin": -999.0,
                     "v0": bus_v[battery_bus], "vmax": 1.4, "vmin": 0.6, "ra": 0.0, "xs": 0.1})
    regca1.append({"idx": "REGCA1_BAT", "u": 1, "bus": battery_bus, "gen": name, "Sn": sn, "Lvplsw": 0,
                   "Tg": converter_lag_s})
    reeca1.append({"idx": "REECA1_BAT", "u": 1, "reg": "REGCA1_BAT", "PFFLAG": 0, "VFLAG": 0, "QFLAG": 0,
                   "PFLAG": 0, "PQFLAG": 1, "PMAX": 1.0, "PMIN": -1.0 if lv["rising"] else 0.0})

    gens = pd.concat([gens, pd.DataFrame(new_gens)], ignore_index=True)
    sheets["Slack"] = gens[gens["idx"] == draw["slack"]].assign(a0=0.0)
    sheets["PV"] = gens[gens["idx"] != draw["slack"]]
    sheets["REGCA1"] = pd.DataFrame(regca1)
    sheets["REECA1"] = pd.DataFrame(reeca1)
    if gencls:
        sheets["GENCLS"] = pd.DataFrame(gencls)
        sheets["TGOV1N"] = pd.DataFrame(gfm_gov)

    # the battery's plant controller gives the FFR: P rises by Dup x (frequency drop past the trigger), up to the
    # volume. At 75 and 80 Ddn = 0 (no rising-frequency trips); at 95 and 100 P falls (charging) by Ddn x (rise past
    # 50.2 Hz), down to minus the same volume
    trigger = draw["ffr_trigger_hz"]
    drop_to_full = max(draw["ffr_full_below_hz"], min_full_below_hz) / nominal_hz
    freq_rows = [{"idx": "BusFreq_BAT", "u": 1, "name": "BusFreq_BAT", "bus": battery_bus, "Tf": 0.02, "Tw": 0.02,
                  "fn": nominal_hz}]
    freq_rows += [{"idx": "BusFreq_PLANT_" + str(b), "u": 1, "name": "BusFreq_PLANT_" + str(b), "bus": b, "Tf": 0.02,
                   "Tw": 0.02, "fn": nominal_hz} for b in busfreq]
    sheets["BusFreq"] = pd.concat([sheets["BusFreq"], pd.DataFrame(freq_rows)], ignore_index=True)
    battery = {"idx": "REPCA1_BAT", "u": 1, "ree": "REECA1_BAT", "busf": "BusFreq_BAT", "VCFlag": 0, "RefFlag": 0,
               "Fflag": 1, "PLflag": 0, "Rc": 0.0, "Xc": 0.0, "Kpg": 1.0, "Kig": 0.0, "Tg": draw["ffr_lag_s"],
               "fdbd1": -(nominal_hz - trigger) / nominal_hz, "fdbd2": (nominal_hz - trigger) / nominal_hz,
               "femax": 999.0, "femin": -999.0, "Pmax": ffr_mw / 100, "Pmin": 0.0,
               "Dup": ffr_mw / 100 / drop_to_full, "Ddn": 0.0}
    if lv["rising"]:
        battery.update({"fdbd1": -(ffr_high_trigger_hz - nominal_hz) / nominal_hz, "Pmin": -ffr_mw / 100,
                        "Ddn": ffr_mw / 100 / (ffr_high_full_above_hz / nominal_hz)})
    sheets["REPCA1"] = pd.DataFrame(repca1 + [battery])

    # the trip at event_time: a unit's breaker opens, a link stops, or part of the offshore farm is lost. A turbine
    # trip is set when the case is loaded
    model, dev = {"unit": ("GENROU", "GENROU_" + str(which)), "link": ("PQ", which),
                  "offshore": ("REGCA1", "REGCA1_OFFSHORE#TRIP")}[kind]
    sheets["Toggler"] = pd.DataFrame([{"idx": "Toggler_1", "u": 1, "name": "Toggler_1", "model": model, "dev": dev,
                                       "t": event_time}])

    with pd.ExcelWriter(path) as writer:
        for sheet, df in sheets.items():
            df = df.drop(columns="uid", errors="ignore")
            df.insert(0, "uid", range(len(df)))
            df.to_excel(writer, sheet_name=sheet, index=False)
    return ffr_mw


def load(path):
    ss = andes.load(path, setup=False, no_output=True, default_config=True)
    ss.config.freq = nominal_hz
    ss.PQ.config.pq2z = 0       # constant-power loads, as in simulated_dataset.ipynb
    ss.PQ.config.p2p = 1
    ss.PQ.config.p2z = 0
    return ss


# Running the power flow before the trip and reporting convergence, the highest line loading, overloaded lines and losses
def check_lines(path, ratings, lv):
    ss = load(path)
    ss.setup()
    ss.PFlow.run()
    if not ss.PFlow.converged:
        return False, np.nan, "power flow did not converge", np.nan
    table = line_loading(ss, ratings)
    over = table[table["loading"] > 1]
    p_mw = 100 * np.append(ss.PV.p.v, ss.Slack.p.v)
    losses = p_mw.sum() + lv["imports_mw"] - lv["exports_mw"] - lv["demand_mw"]
    return True, table["loading"].iloc[0], "; ".join(f"{b1}-{b2} {l:.0%}" for b1, b2, l in
                                                    zip(over["bus1"], over["bus2"], over["loading"])), losses


# Running one simulation and returning its results, centre-of-inertia trace and bus traces
def run_version(path, trip, trip_type, governors):
    kind, which = trip
    ss = load(path)
    tripped = "GENROU_" + str(which) if kind == "unit" else None
    if trip_type == "turbine":
        # as in simulated_dataset.ipynb: the breaker stays closed, the turbine power drops to zero at the trip, and
        # the tripped unit's governor is switched off (it cannot bring back steam that is gone)
        ss.Toggle.u.v[0] = 0
        ss.add("Alter", {"idx": "TurbineTrip", "t": event_time, "model": "GENROU", "dev": tripped,
                         "src": "tm0", "attr": "v", "method": "=", "amount": 0.0})
        if tripped in ss.TGOV1NDB.syn.v:
            ss.TGOV1NDB.R.v[ss.TGOV1NDB.syn.v.index(tripped)] = 1e6
    ss.setup()
    ss.PFlow.run()
    result = {}
    if not ss.PFlow.converged:
        result["error"] = "power flow did not converge"
        return result, None, None
    ss.TDS.config.tf = end_time
    ss.TDS.config.criteria = 0
    ss.TDS.config.tstep = solver_step
    try:
        ss.TDS.init()
        # REECA1 fixes the lowest active current at 0 (Ipmin in reeca1.py), which stops the battery charging. Where it
        # responds to rising frequency (95, 100: Ddn > 0), the limit is lifted after start-up
        if ss.REPCA1.Ddn.v[ss.REPCA1.idx.v.index("REPCA1_BAT")] > 0:
            ss.REECA1.Ipmin.v[ss.REECA1.idx.v.index("REECA1_BAT")] = -999.0
        ss.TDS.run()
    except Exception as error:
        result["error"] = repr(error)
        return result, None, None
    t = np.array(ss.dae.ts.t)
    result["exit_code"] = ss.exit_code
    if ss.exit_code != 0 or t[-1] < end_time - 0.01:
        result["error"] = f"stopped at {t[-1]:.2f} s"
        return result, None, None

    # frequencies on a 10 ms grid: centre of inertia of the machines still connected (units, condensers and the
    # grid-forming plants' virtual machines), and the 16 PMU buses
    grid = np.round(np.arange(0, end_time, save_step), 2)
    omega = ss.dae.ts.x[:, ss.GENROU.omega.a]
    m = np.array(ss.GENROU.M.v)
    connected = np.array([not (trip_type == "breaker" and g == tripped) for g in ss.GENROU.idx.v])
    omega, m = omega[:, connected], m[connected]
    if ss.GENCLS.n:
        omega = np.column_stack([omega, ss.dae.ts.x[:, ss.GENCLS.omega.a]])
        m = np.append(m, ss.GENCLS.M.v)
    coi = np.interp(grid, t, nominal_hz * (omega * m).sum(axis=1) / m.sum())
    bus_f = nominal_hz * ss.dae.ts.y[:, ss.BusFreq.f.a[:n_pmu]]
    bus_f = np.column_stack([np.interp(grid, t, bus_f[:, b]) for b in range(n_pmu)])

    # checks: calm before the trip (the first 0.1 s is skipped, while the meters' filters settle), the battery, and
    # for a turbine trip that the tripped unit's turbine power really went to zero
    trip_row = int(round(event_time / save_step))
    before = slice(int(0.1 / save_step), trip_row)
    result["drift_before_trip_mhz"] = 1000 * max(np.abs(coi[before] - nominal_hz).max(),
                                                 np.abs(bus_f[before] - nominal_hz).max())
    battery = np.interp(grid, t, 100 * ss.dae.ts.y[:, ss.REGCA1.Pe.a[ss.REGCA1.idx.v.index("REGCA1_BAT")]])
    result["battery_mw_at_500ms"] = battery[trip_row + window]

    # wind and solar plants in the 500 ms after the trip: how far their MW dips (the voltage dip lowers it), the lowest
    # bus voltage, and the largest reactive power as a share of the plant's MW (Grid Code minimum: 0.33, PPM1.6.3).
    # The offshore part that trips is left out (its output stops at the trip)
    y = ss.dae.ts.y
    plants = [i for i, name in enumerate(ss.REGCA1.idx.v)
              if name != "REGCA1_BAT" and not (kind == "offshore" and name == "REGCA1_OFFSHORE#TRIP")]
    first, last = np.searchsorted(t, event_time), np.searchsorted(t, event_time + window * save_step)
    plant_mw_now = 100 * y[:, np.array(ss.REGCA1.Pe.a)[plants]].sum(axis=1)
    result["plant_mw_dip"] = plant_mw_now[first - 1] - plant_mw_now[first:last + 1].min()
    result["plant_mw_change_at_500ms"] = np.interp(event_time + window * save_step, t, plant_mw_now) - plant_mw_now[first - 1]
    v = y[first:last + 1][:, ss.Bus.v.a]
    result["lowest_voltage_pu"] = v.min()
    result["lowest_voltage_bus"] = ss.Bus.idx.v[int(np.argmin(v.min(axis=0)))]
    result["highest_voltage_pu"] = v.max()
    q_share = y[first:last + 1][:, np.array(ss.REGCA1.Qe.a)[plants]] / (np.array(ss.REGCA1.Sn.v)[plants] / 100)
    result["plant_q_share_max"] = np.abs(q_share).max()
    if trip_type == "turbine":
        tm = ss.dae.ts.y[:, ss.GENROU.tm.a[ss.GENROU.idx.v.index(tripped)]]
        result["tripped_turbine_mw_at_100ms"] = 100 * np.interp(event_time + 0.1, t, tm)

    # labels: the 500 ms rolling RoCoF R(t) = (f(t) - f(t - 500 ms)) / 0.5 for t = 10 ... 500 ms after the trip
    # (as in simulated_dataset.ipynb); the label is its largest size, and the time it happens
    k = np.arange(1, window + 1)
    r500_coi = np.abs(coi[trip_row + k] - coi[trip_row + k - window]) / (window * save_step)
    r500_bus = np.abs(bus_f[trip_row + k] - bus_f[trip_row + k - window]) / (window * save_step)
    result["coi_rocof_500ms"] = (coi[trip_row + window] - coi[trip_row]) / (window * save_step)
    result["coi_lowest_hz"] = coi[trip_row:].min()
    result["coi_highest_hz"] = coi[trip_row:].max()
    result["max_abs_rocof500ms_coi"] = r500_coi.max()
    result["time_of_max_rocof500ms_coi_ms"] = (np.argmax(r500_coi) + 1) * 10
    for b, bus in enumerate(pmu_buses):
        result[f"max_abs_rocof500ms_bus{bus}"] = r500_bus[:, b].max()
        result[f"time_of_max_rocof500ms_bus{bus}_ms"] = (np.argmax(r500_bus[:, b]) + 1) * 10
    del ss
    return result, coi, bus_f


def save(out, rows, drops, coi_traces, bus_traces):
    pd.DataFrame(rows).to_csv(out + "events.csv", index=False)
    pd.DataFrame(drops).to_csv(out + "drops.csv", index=False)
    np.save(out + "coi_frequency_traces.npy", np.array(coi_traces))
    np.save(out + "bus_frequency_traces.npy", np.array(bus_traces))


bus_voltages = None

if __name__ == "__main__":
    level = int(sys.argv[1]) if len(sys.argv) > 1 else 75
    lv = level_settings(level)
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else lv["rounds"]
    out = lv["out"] if len(sys.argv) <= 3 else lv["out"][:-1] + "_" + sys.argv[3] + "/"
    os.makedirs(out + "cases", exist_ok=True)
    andes.config_logger(stream_level=40)        # only real errors
    bus_voltages = ieee_bus_voltages()
    ratings = line_ratings()
    rng = np.random.default_rng(level)          # the seed is the level
    plant_rng = np.random.default_rng(level + 1)
    n_rows = int(round(end_time / save_step))
    rows, drops, coi_traces, bus_traces = [], [], [], []
    start = time.time()

    # every round has one trip of each kind; the rounds differ only in the drawn settings
    schedule = [(round_no, trip) for round_no in range(rounds) for trip in lv["trips"]]
    for trip_id, (round_no, trip) in enumerate(schedule):
        kind, which = trip
        paths = {g: out + f"cases/trip{trip_id:03d}_{kind}_{which}_governors_{g}.xlsx" for g in lv["governors"]}
        check_path = paths[lv["governors"][-1]]

        # draw until the power flow before the trip has no line over its rating (section 6, item 2)
        for attempt in range(max_draws):
            draw = draw_trip(rng, plant_rng, trip, lv)
            ffr_mw = build_case(trip, draw, lv["governors"][-1], check_path, lv)
            converged, highest, over, losses = check_lines(check_path, ratings, lv)
            if converged and highest <= 1:
                break
            drops.append({"trip_id": trip_id, "trip_kind": kind, "trip_device": which, "attempt": attempt,
                          "units_online": " ".join(map(str, draw["online"])), "highest_line_loading": highest,
                          "lines_over_rating": over})
        else:
            print(f"trip {trip_id} ({kind} {which}): no draw passed the line check in {max_draws} tries", flush=True)
            continue
        for g in lv["governors"][:-1]:
            build_case(trip, draw, g, paths[g], lv)
        n_dropped = sum(d["trip_id"] == trip_id for d in drops)

        # the shared settings, for every version of this trip. Inertia: units, condensers and grid-forming H x rating
        trip_bus = {"unit": unit_bus.get(which), "link": link_bus.get(which), "offshore": offshore_bus}[kind]
        gfm_mws = sum(draw["gfm_h_s"] * plant_mw(lv)[b] / draw["gfm_loading"] for b in draw["gfm_buses"])
        inertia = h_sync * sum(unit_sn[u] for u in draw["online"]) + sum(draw["condensers"].values()) + gfm_mws
        inertia_left = inertia - (h_sync * unit_sn[which] if kind == "unit" else 0.0)
        shared = {"level": level, "round": round_no, "trip_id": trip_id, "trip_kind": kind, "trip_device": which,
                  "trip_bus": trip_bus,
                  "trip_slot": pmu_buses.index(trip_bus) if trip_bus in pmu_buses else -1,
                  "trip_mw": draw["trip_mw"], "inertia_mws": inertia, "inertia_left_mws": inertia_left,
                  "swing_rocof": draw["trip_mw"] * nominal_hz / (2 * inertia_left),
                  "units_online": " ".join(map(str, draw["online"])), "slack_unit": draw["slack"],
                  "condenser_site": " ".join(map(str, draw["condensers"])) if lv["rising"] else
                  list(draw["condensers"])[0],
                  **{f"output_mw_unit{u}": draw["output"].get(u, 0.0) for u in unit_ids},
                  "ffr_share": draw["ffr_share"], "ffr_mw": ffr_mw, "ffr_trigger_hz": draw["ffr_trigger_hz"],
                  "ffr_full_below_hz": draw["ffr_full_below_hz"], "ffr_lag_s": draw["ffr_lag_s"],
                  "vc_slope": draw["vc_slope"], "converter_lag_s": converter_lag_s, "vc_lag_s": vc_lag_s,
                  "draws_dropped": n_dropped, "highest_line_loading": highest, "losses_mw": losses,
                  "snsp": (lv["inverter_mw"] + lv["imports_mw"]) / (lv["demand_mw"] + lv["exports_mw"])}
        if lv["rising"]:
            shared.update({"gfm_share_drawn": draw["gfm_share_drawn"], "gfm_share": draw["gfm_share"],
                           "gfm_buses": " ".join(map(str, sorted(draw["gfm_buses"]))), "gfm_inertia_mws": gfm_mws,
                           "gfm_h_s": draw["gfm_h_s"], "gfm_droop": draw["gfm_droop"],
                           "gfm_droop_lag_s": draw["gfm_droop_lag_s"], "gfm_xd1": draw["gfm_xd1"],
                           "gfm_loading": draw["gfm_loading"], "plant_droop_lag_s": draw["plant_droop_lag_s"],
                           "offshore_trip_mw": draw["offshore_trip_mw"]})

        for trip_type, governors in versions(kind, lv):
            result, coi, bus_f = run_version(paths[governors], trip, trip_type, governors)
            run = len(rows)
            rows.append({"run": run, **shared, "trip_type": trip_type, "governors": governors, **result})
            coi_traces.append(coi if coi is not None else np.full(n_rows, np.nan))
            bus_traces.append(bus_f if bus_f is not None else np.full((n_rows, n_pmu), np.nan))
            label = result.get("max_abs_rocof500ms_coi", np.nan)
            print(f"run {run:3d}  trip {trip_id:3d} {kind} {which:<9} {trip_type:<8} governors {governors:<9} "
                  f"MW lost {draw['trip_mw']:5.0f}  dropped draws {n_dropped:2d}  "
                  f"COI label {label:.3f} Hz/s  swing {shared['swing_rocof']:.3f}  "
                  f"{result.get('error', 'ok')}  ({time.time() - start:.0f} s)", flush=True)
            gc.collect()
        save(out, rows, drops, coi_traces, bus_traces)

    print(f"done: {len(rows)} runs, {len(drops)} draws dropped, {time.time() - start:.0f} s", flush=True)
