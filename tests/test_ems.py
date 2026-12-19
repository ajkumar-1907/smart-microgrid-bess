import numpy as np, pandas as pd
from src.simulation import *
from src.ems_rule_based import run_rule_based
from src.ems_optimised import solve_month, degradation_cost_rs_per_kwh
from src.resilience import simulate_outage, fallback_grid_only

def bc(ctx, **kw): return ctx.bcfg(**kw)

def month_args(ctx, m):
    sel = np.where(ctx.months == m)[0]
    return sel, ctx.load[sel], ctx.q[sel], ctx.pv[sel], ctx.price[sel]

def test_T04_peak_shaving_optimised(ctx):
    sel, l, q, pv, pr = month_args(ctx, 6); b = bc(ctx)
    r = solve_month(l, q, pv, pr, b, 250, degradation_cost_rs_per_kwh(b, ctx.tar), 0.5, ctx.s_design)
    s_base = np.hypot(np.maximum(l - pv, 0), q).max(); assert r["speak"] < s_base - 5

def test_T08_high_tariff_discharge_rule(ctx):
    n = 96; load = np.full(n, 100.0); q = np.full(n, 40.0); pv = np.zeros(n)
    peak = np.zeros(n, bool); peak[56:59] = True
    b = bc(ctx, soc_init=0.9)
    r = run_rule_based(load, q, pv, np.full(n, 9.0), peak, np.zeros(n, bool), b, 300, 315, 0.25, 0, 0.5, 0.9, False, True, True)
    assert r["bess_kw"][56:59].min() > 0 and r["bess_kw"][:56].max() == 0 and r["bess_kw"][59:].max() == 0

def test_T09_low_tariff_charge_optimised(ctx):
    n = 96; price = np.where(np.arange(n) < 24, 3.0, np.where(np.arange(n) >= 60, 20.0, 9.0))
    load = np.full(n, 60.0); q = np.full(n, 20.0); pv = np.zeros(n); b = bc(ctx)
    r = solve_month(load, q, pv, price, b, 0.0, degradation_cost_rs_per_kwh(b, ctx.tar), 0.2, 300, soc0=0.2, cyclic=True)
    assert r["ch"][:24].sum() > 0 and r["dis"][60:].sum() > 0

def test_no_simultaneous_charge_discharge(ctx):
    sel, l, q, pv, pr = month_args(ctx, 7); b = bc(ctx)
    r = solve_month(l, q, pv, pr, b, 250, degradation_cost_rs_per_kwh(b, ctx.tar), 0.5, ctx.s_design)
    assert np.sum((r["ch"] > 0.05) & (r["dis"] > 0.05)) == 0

def test_T03_cloud_cover_rule_based(ctx):
    sel = np.where((ctx.months == 5))[0][:96 * 3]; pv = ctx.pv[sel] * 0.15
    r = run_rule_based(ctx.load[sel], ctx.q[sel], pv, ctx.price[sel], ctx.is_peak[sel], ctx.is_off[sel], bc(ctx), 170, 315, 0.25, 1.0, 0.5, 0.9, True, False, False)
    assert (r["grid_kw"] >= 0).all() and r["soc"].min() >= 0.5 - 1e-9

def test_T19_extended_cloudy_keeps_reserve(ctx):
    sel = np.where(ctx.months == 8)[0][:96 * 5]; pv = ctx.pv[sel] * 0.1
    r = run_rule_based(ctx.load[sel], ctx.q[sel], pv, ctx.price[sel], ctx.is_peak[sel], ctx.is_off[sel], bc(ctx), 150, 315, 0.25, 1.0, 0.5, 0.9, True, False, True)
    assert r["soc"].min() >= 0.5 - 1e-9

def test_T10_outage_supports_critical_load(ctx):
    r = simulate_outage(0.9, 3.0, 40.0, bc(ctx)); assert not r["dg_requested"] and r["unserved_kwh"] == 0

def test_T11_insufficient_reserve_dg_transfer(ctx):
    r = simulate_outage(0.5, 3.0, 40.0, bc(ctx)); assert r["dg_requested"] and 1.2 < r["dg_start_h"] < 1.5

def test_T12_grid_restoration_returns_with_soc_above_min(ctx):
    r = simulate_outage(0.9, 1.0, 40.0, bc(ctx)); assert r["soc_end"] > 0.2 and r["soc_end"] < 0.9

def test_T13_battery_fault_isolated_dg_serves(ctx):
    r = simulate_outage(0.9, 1.0, 40.0, bc(ctx), bess_available=False); assert r["dg_requested"] and abs(r["dg_kwh"] - 40.0) < 1e-6

def test_T14_comms_failure_fallback(ctx):
    g, c = fallback_grid_only(ctx.load, ctx.pv); assert (g >= 0).all() and np.hypot(g, ctx.q).max() <= ctx.s_design + 0.05

def test_T18_extreme_summer_week(ctx):
    sel = np.where((ctx.months == 6))[0][:96 * 7]
    s = np.hypot(ctx.load[sel], ctx.q[sel]); assert s.max() <= ctx.s_design + 0.05

def test_T20_end_of_year_soc(ctx):
    sel, l, q, pv, pr = month_args(ctx, 12); b = bc(ctx)
    r = solve_month(l, q, pv, pr, b, 250, degradation_cost_rs_per_kwh(b, ctx.tar), 0.5, ctx.s_design, soc0=0.6)
    assert r["soc"][-1] >= r["soc"][0] - 1e-6

def test_T07_T06_soc_window_optimised(ctx):
    sel, l, q, pv, pr = month_args(ctx, 3); b = bc(ctx)
    r = solve_month(l, q, pv, pr, b, 250, degradation_cost_rs_per_kwh(b, ctx.tar), 0.5, ctx.s_design)
    assert r["soc"].min() >= 0.5 - 1e-6 and r["soc"].max() <= 0.9 + 1e-6

def test_ride_through_bounds(ctx):
    soc = np.full(10, 0.9); out, h = ride_through_stats(soc, bc(ctx), 40.0)
    assert abs(h[0] - 0.7 * 200 * 0.96 / 40) < 1e-9 and out["ge_3h"] == 1.0
