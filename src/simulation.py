"""Annual 15-minute simulation of scenarios S0-S3 plus metrics, billing and ride-through statistics."""
import numpy as np, pandas as pd
from .common import load_config, design_limit_kva
from .data_generation import build_all
from .ev_dlm import dlm_cap_kw, run_dlm
from .ems_rule_based import run_rule_based
from .ems_optimised import run_optimised, degradation_cost_rs_per_kwh
from .battery_model import equivalent_full_cycles, degradation_fraction

DT = 0.25

class Context:
    def __init__(self, sysp=None, tar=None, data=None):
        self.sysp, self.tar = (sysp, tar) if sysp else load_config()
        self.d = data or build_all(save=False)
        s, d = self.sysp, self.d
        self.idx = d["idx"]; b = d["building"]
        self.s_design = design_limit_kva(s["network"])
        self.s_hard = s["network"]["hard_limit_kva"]
        cap = dlm_cap_kw(b.building_kw.values, b.building_kvar.values, self.s_design - 0.01, s["ev"]["connected_kw"])
        self.ev_kw, self.ev_summary = run_dlm(d["sessions"], cap, s["ev"])
        self.ev_cap = cap
        self.load = b.building_kw.values + self.ev_kw
        self.q = b.building_kvar.values + self.ev_kw * np.tan(np.arccos(0.99))
        self.pv = d["pv"].values
        self.price = d["tariff"].price_rs_kwh.values
        self.is_peak = d["tariff"].is_peak.values; self.is_off = d["tariff"].is_offpeak.values
        self.months = self.idx.month.values

    def bcfg(self, **kw):
        c = dict(self.sysp["bess"]); c.update(kw); return c

def bill(ctx, grid_kw, extra_q=0.0):
    t = ctx.tar["tariff"]
    s_kva = np.hypot(grid_kw, ctx.q)
    energy = float(np.sum(grid_kw * ctx.price) * DT)
    demand = 0.0; monthly_peak = []
    floor = t["billing_demand_floor_fraction"] * t["contract_demand_kva"]
    for m in range(1, 13):
        sel = ctx.months == m
        pk = float(s_kva[sel].max()); monthly_peak.append(pk)
        demand += max(pk, floor) * t["demand_rs_per_kva_month"]
    return dict(energy_cost=energy, demand_cost=demand, total_cost=energy + demand,
                peak_kva=float(s_kva.max()), monthly_peak_kva=monthly_peak, s_kva=s_kva)

def metrics(ctx, name, res, capacity_kwh=0.0, pv_on=True):
    s = ctx.sysp
    grid = res["grid_kw"]; bess = res["bess_kw"]; curt = res["pv_curtailed_kw"]
    pv_used = (ctx.pv if pv_on else 0 * ctx.pv) - curt
    aux = s["bess"]["aux_kw"] if capacity_kwh > 0 else 0.0
    bal = grid + pv_used + np.maximum(bess, 0) - np.maximum(-bess, 0) - (ctx.load + aux)
    b = bill(ctx, grid)
    soc = res["soc"]
    m = dict(scenario=name,
             grid_import_mwh=grid.sum() * DT / 1000,
             pv_generation_mwh=(ctx.pv.sum() * DT / 1000) if pv_on else 0.0,
             pv_curtailed_mwh=curt.sum() * DT / 1000,
             pv_self_consumed_mwh=pv_used.sum() * DT / 1000,
             load_mwh=(ctx.load.sum() + aux * len(grid)) * DT / 1000,
             bess_discharge_mwh=np.maximum(bess, 0).sum() * DT / 1000,
             bess_charge_mwh=np.maximum(-bess, 0).sum() * DT / 1000,
             energy_cost_rs=b["energy_cost"], demand_cost_rs=b["demand_cost"], total_cost_rs=b["total_cost"],
             peak_kva=b["peak_kva"], peak_kw=float(grid.max()),
             transformer_over_design_intervals=int((b["s_kva"] > ctx.s_design + 0.05).sum()),
             transformer_over_rating_intervals=int((b["s_kva"] > ctx.s_hard).sum()),
             export_intervals=int((grid < -1e-6).sum()),
             power_balance_max_abs_kw=float(np.abs(bal).max()),
             intervals=len(grid))
    if capacity_kwh > 0:
        lo = s["bess"]["soc_min"] - 1e-6; hi = s["bess"]["soc_max"] + 1e-6
        m["soc_violations"] = int(((soc < lo) | (soc > hi)).sum())
        m["soc_min_observed"] = float(soc.min()); m["soc_max_observed"] = float(soc.max())
        m["soc_end_minus_start"] = float(soc[-1] - soc[0])
        efc = equivalent_full_cycles(res["throughput_kwh"], capacity_kwh, s["bess"]["soc_max"] - s["bess"]["soc_min"])
        m["equivalent_full_cycles"] = efc
        m["annual_fade_fraction"] = degradation_fraction(efc, s["bess"]["cycle_life_80pct"], s["bess"]["calendar_life_years"])
        m["round_trip_efficiency_realised"] = (m["bess_discharge_mwh"]) / max(m["bess_charge_mwh"], 1e-9)
    return m, b

def tune_rule_based(ctx, bcfg, reserve_soc):
    """Grid-search the peak-shaving threshold and tariff-dispatch flag on the annual data."""
    cd = degradation_cost_rs_per_kwh(bcfg, ctx.tar)
    eta_rt = bcfg["eta_charge"] * bcfg["eta_discharge"]
    pk = ctx.price[ctx.is_peak].mean(); off = ctx.price[ctx.is_off].mean()
    spread_ok = (pk * eta_rt - off) > cd
    best = None
    for thr in range(110, 211, 10):
        for tdisp in (False, True):
          for gc in (False, True):
            r = run_rule_based(ctx.load, ctx.q, ctx.pv, ctx.price, ctx.is_peak, ctx.is_off, bcfg, thr, ctx.s_hard,
                               DT, bcfg["aux_kw"], reserve_soc, bcfg["soc_max"], gc, spread_ok, tdisp)
            b = bill(ctx, r["grid_kw"])
            stored = (r["soc"][-1] - r["soc"][0]) * bcfg["capacity_kwh"] * bcfg["eta_discharge"] * float(ctx.price.mean())
            cost = b["total_cost"] - stored + cd * r["throughput_kwh"]
            if best is None or cost < best[0]:
                best = (cost, thr, tdisp, gc, r)
    return best[4], dict(threshold_kva=best[1], tariff_dispatch=best[2], valley_charge=best[3], spread_ok=bool(spread_ok))

def run_s0(ctx):
    n = len(ctx.load)
    return dict(grid_kw=ctx.load.copy(), bess_kw=np.zeros(n), pv_curtailed_kw=np.zeros(n), soc=np.zeros(n + 1), throughput_kwh=0.0)

def run_s1(ctx):
    n = len(ctx.load); net = ctx.load - ctx.pv
    return dict(grid_kw=np.maximum(net, 0), bess_kw=np.zeros(n), pv_curtailed_kw=np.maximum(-net, 0),
                soc=np.zeros(n + 1), throughput_kwh=0.0)

def run_s3(ctx, bcfg, reserve_soc):
    return run_optimised(ctx.idx, ctx.load, ctx.q, ctx.pv, ctx.price, bcfg, ctx.tar, ctx.s_design, reserve_soc, DT, bcfg["aux_kw"])

def ride_through_stats(soc, bcfg, crit_kw=40.0, durations=(1, 2, 3)):
    """Fraction of time the BESS alone (PV ignored, conservative) could carry the critical load for D hours."""
    avail = np.clip(soc[:-1] - bcfg["soc_min"], 0, None) * bcfg["capacity_kwh"] * bcfg["eta_discharge"]
    hours = avail / crit_kw
    out = {f"ge_{d}h": float((hours >= d).mean()) for d in durations}
    out["mean_hours"] = float(hours.mean()); out["min_hours"] = float(hours.min())
    return out, hours

def run_all_scenarios(ctx, reserve_soc=None):
    s = ctx.sysp; bc = ctx.bcfg()
    rs = s["bess"]["reserve_soc"] if reserve_soc is None else reserve_soc
    out = {}
    r0 = run_s0(ctx); out["S0"] = (r0, 0.0, False)
    r1 = run_s1(ctx); out["S1"] = (r1, 0.0, True)
    r2, tune = tune_rule_based(ctx, bc, rs); out["S2"] = (r2, bc["capacity_kwh"], True)
    r3 = run_s3(ctx, bc, rs); out["S3"] = (r3, bc["capacity_kwh"], True)
    return out, tune
