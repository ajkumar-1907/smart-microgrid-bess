import numpy as np
from src.simulation import metrics, run_s0, run_s1, DT, ride_through_stats

def test_T01_power_balance_s0_s1(ctx):
    for r, cap in ((run_s0(ctx), 0), (run_s1(ctx), 0)):
        m, _ = metrics(ctx, "x", r, cap, cap == 0 and r is not None and True)
    m0, _ = metrics(ctx, "S0", run_s0(ctx), 0, False); assert m0["power_balance_max_abs_kw"] < 1e-6
    m1, _ = metrics(ctx, "S1", run_s1(ctx), 0, True); assert m1["power_balance_max_abs_kw"] < 1e-6

def test_T17_annual_intervals(ctx):
    assert len(ctx.idx) == 35040 and len(ctx.load) == 35040 and len(ctx.pv) == 35040

def test_T02_pv_within_inverter_and_used(ctx):
    assert ctx.pv.max() <= 60.0 + 1e-9
    m1, _ = metrics(ctx, "S1", run_s1(ctx), 0, True)
    assert m1["pv_curtailed_mwh"] < 0.02 * m1["pv_generation_mwh"]

def test_T15_no_reverse_flow(ctx):
    r = run_s1(ctx); assert (r["grid_kw"] >= 0).all()

def test_T05_dlm_respects_design_limit(ctx):
    s = np.hypot(ctx.load, ctx.q); assert s.max() <= ctx.s_design + 0.05

def test_T16_overload_without_dlm(ctx):
    from src.data_generation import ev_load_uncontrolled
    unc = ev_load_uncontrolled(ctx.d["sessions"], len(ctx.idx)); b = ctx.d["building"]
    s = np.hypot(b.building_kw.values + unc, b.building_kvar.values + unc * 0.1425)
    assert (s > ctx.s_design).sum() > 0 and np.hypot(ctx.load, ctx.q).max() <= ctx.s_design + 0.05

def test_dataset_sanity(ctx):
    assert 100 < ctx.pv.sum() * DT / 74.8 < 1800     # specific yield plausible for Delhi
    assert ctx.ev_summary["fulfilment"] > 0.9
