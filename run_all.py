"""Reproduce every result: datasets, annual simulation, sweeps, economics, figures, summary.json.
    python run_all.py
"""
import json, time, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.common import ROOT
from src.data_generation import build_all
from src.simulation import *
from src.economic_analysis import *

FIG = ROOT / "results" / "figures"; FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"figure.dpi": 130, "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False, "axes.spines.right": False})
t0 = time.time()
data = build_all(save=True)
ctx = Context(data=data)
sysp, tar = ctx.sysp, ctx.tar
cd = degradation_cost_rs_per_kwh(ctx.bcfg(), tar)
avg_price = float(ctx.price.mean())

# ---- ev dataset (served under DLM, plus uncontrolled for comparison)
from src.data_generation import ev_load_uncontrolled
unc = ev_load_uncontrolled(data["sessions"], len(ctx.idx))
pd.DataFrame({"ev_dlm_kw": ctx.ev_kw, "ev_cap_kw": ctx.ev_cap, "ev_uncontrolled_kw": unc}, index=ctx.idx).round(3).to_csv(ROOT / "data" / "ev_demand.csv", index_label="timestamp")

# ---- scenarios
out, tune = run_all_scenarios(ctx)
rows, bills, store = [], {}, {}
for k, (r, cap, pvon) in out.items():
    m, b = metrics(ctx, k, r, cap, pvon)
    if cap > 0:   # value energy left in / drawn from the pack so end-of-year SOC cannot manufacture savings
        adj = (r["soc"][-1] - r["soc"][0]) * cap * sysp["bess"]["eta_discharge"] * avg_price
        m["soc_adjustment_rs"] = adj
    else:
        m["soc_adjustment_rs"] = 0.0
    m["wear_cost_rs"] = cd * r["throughput_kwh"] if cap > 0 else 0.0
    m["adjusted_cost_rs"] = m["total_cost_rs"] - m["soc_adjustment_rs"]
    rows.append(m); bills[k] = b; store[k] = r
sc = pd.DataFrame(rows).set_index("scenario")
base = sc.loc["S0", "adjusted_cost_rs"]
sc["saving_vs_S0_rs"] = base - sc["adjusted_cost_rs"]
sc["saving_vs_S0_pct"] = 100 * sc["saving_vs_S0_rs"] / base
sc["saving_vs_S1_rs"] = sc.loc["S1", "adjusted_cost_rs"] - sc["adjusted_cost_rs"]
sc["peak_reduction_vs_S0_pct"] = 100 * (sc.loc["S0", "peak_kva"] - sc["peak_kva"]) / sc.loc["S0", "peak_kva"]
sc.to_csv(ROOT / "results" / "scenario_comparison.csv")
print(sc[["grid_import_mwh", "adjusted_cost_rs", "peak_kva", "saving_vs_S0_pct", "peak_reduction_vs_S0_pct"]].round(2))

# ---- dispatch csv
disp = pd.DataFrame({"building_kw": data["building"].building_kw.values, "ev_kw": ctx.ev_kw, "load_kw": ctx.load, "pv_kw": ctx.pv,
                     "price_rs_kwh": ctx.price})
for k in store:
    disp[f"{k}_grid_kw"] = store[k]["grid_kw"]
for k in ("S2", "S3"):
    disp[f"{k}_bess_kw"] = store[k]["bess_kw"]; disp[f"{k}_soc"] = store[k]["soc"][1:]
disp.index = ctx.idx
disp.round(3).to_csv(ROOT / "results" / "annual_dispatch.csv", index_label="timestamp")

# ---- ride-through
rt = {}
for k in ("S2", "S3"):
    rt[k], hrs = ride_through_stats(store[k]["soc"], ctx.bcfg(), sysp["building"]["critical_load_kw"])
    rt[k]["hours_series"] = hrs
guaranteed_h = (sysp["bess"]["reserve_soc"] - sysp["bess"]["soc_min"]) * sysp["bess"]["capacity_kwh"] * sysp["bess"]["eta_discharge"] / sysp["building"]["critical_load_kw"]

# ---- battery sizing sweep (optimised EMS, PCS fixed at 100 kW) and rule-based
sizes = [0, 50, 100, 150, 200, 250, 300]
sweep = []
s1 = sc.loc["S1", "adjusted_cost_rs"]
for kwh in sizes:
    if kwh == 0:
        sweep.append(dict(capacity_kwh=0, adjusted_cost_rs=s1, peak_kva=sc.loc["S1", "peak_kva"], throughput_mwh=0, efc=0, capex_bess_rs=0,
                          saving_vs_S1_rs=0.0)); continue
    bc = ctx.bcfg(capacity_kwh=kwh)
    r = run_s3(ctx, bc, sysp["bess"]["reserve_soc"])
    m, b = metrics(ctx, f"S3_{kwh}", r, kwh, True)
    adj = m["total_cost_rs"] - (r["soc"][-1] - r["soc"][0]) * kwh * sysp["bess"]["eta_discharge"] * avg_price
    cp = capex(sysp, tar, pv=False, bess=True, bess_kwh=kwh)
    sweep.append(dict(capacity_kwh=kwh, adjusted_cost_rs=adj, peak_kva=m["peak_kva"], throughput_mwh=r["throughput_kwh"] / 1000,
                      efc=m["equivalent_full_cycles"], capex_bess_rs=cp["total"], saving_vs_S1_rs=s1 - adj,
                      backup_h_from_full=(sysp["bess"]["soc_max"] - sysp["bess"]["soc_min"]) * kwh * sysp["bess"]["eta_discharge"] / sysp["building"]["critical_load_kw"]))
    print("sweep", kwh, round(s1 - adj), round(time.time() - t0, 1))
sw = pd.DataFrame(sweep)
# lifecycle cost index = (annualised BESS capex + wear is inside LP) - saving ; use NPV of incremental BESS case
for i, row in sw.iterrows():
    if row.capacity_kwh == 0:
        sw.loc[i, "bess_npv_rs"] = 0.0; continue
    parts = capex(sysp, tar, pv=False, bess=True, bess_kwh=row.capacity_kwh)
    fade = degradation_fraction(row.efc, sysp["bess"]["cycle_life_80pct"], sysp["bess"]["calendar_life_years"])
    s = summarise(sysp, tar, "bess", row.saving_vs_S1_rs, parts, 0, parts["bess_pack"] * tar["costs"]["bess_om_fraction_year"], 0.0, fade)
    sw.loc[i, "bess_npv_rs"] = s["npv_rs"]
sw.to_csv(ROOT / "results" / "battery_sizing_sweep.csv", index=False)

# ---- economics (base case)
pv_parts = capex(sysp, tar, pv=True, bess=False)
bess_parts = capex(sysp, tar, pv=False, bess=True)
all_parts = capex(sysp, tar, pv=True, bess=True)
kwp = data["kwp"]
pv_om = kwp * tar["costs"]["pv_om_rs_per_kwp_year"]; bess_om = bess_parts["bess_pack"] * tar["costs"]["bess_om_fraction_year"]
fade3 = sc.loc["S3", "annual_fade_fraction"]; fade2 = sc.loc["S2", "annual_fade_fraction"]
econ = [
    summarise(sysp, tar, "PV only (S1 vs S0)", sc.loc["S1", "saving_vs_S0_rs"], pv_parts, pv_om, 0, 1.0, 0.0),
    summarise(sysp, tar, "BESS incremental, optimised (S3 vs S1)", sc.loc["S3", "saving_vs_S1_rs"], bess_parts, 0, bess_om, 0.0, fade3),
    summarise(sysp, tar, "BESS incremental, rule-based (S2 vs S1)", sc.loc["S2", "saving_vs_S1_rs"], bess_parts, 0, bess_om, 0.0, fade2),
    summarise(sysp, tar, "Whole system, optimised (S3 vs S0)", sc.loc["S3", "saving_vs_S0_rs"], all_parts, pv_om, bess_om,
              sc.loc["S1", "saving_vs_S0_rs"] / max(sc.loc["S3", "saving_vs_S0_rs"], 1), fade3),
]
# resilience value (diesel avoided while BESS carries the critical load), shown separately
outage_h = 40.0   # assumed grid outage hours per year
crit = sysp["building"]["critical_load_kw"]
diesel_cost_per_kwh = tar["tariff"]["dg_litres_per_kwh"] * tar["tariff"]["diesel_rs_per_litre"]
avg_outage_h = 2.0   # assumed mean outage duration
resil = outage_h * crit * diesel_cost_per_kwh * rt["S3"]["ge_2h"]   # diesel avoided when >=2 h ride-through is available
econ_df = pd.DataFrame(econ).drop(columns="cash_flows"); econ_df.to_csv(ROOT / "results" / "economics.csv", index=False)
print(econ_df.round(2).to_string())

# ---- sensitivity (BESS incremental, optimised): demand charge, capex, aux load, reserve SOC
sens = []
def bess_case(label, demand=None, bess_cost=None, aux=None, reserve=None):
    t2 = json.loads(json.dumps(tar)); 
    if demand is not None: t2["tariff"]["demand_rs_per_kva_month"] = demand
    if bess_cost is not None: t2["costs"]["bess_rs_per_kwh"] = bess_cost
    bc = ctx.bcfg(); 
    if aux is not None: bc["aux_kw"] = aux
    ctx2 = Context(sysp=sysp, tar=t2, data=data)
    rs = sysp["bess"]["reserve_soc"] if reserve is None else reserve
    r1 = run_s1(ctx2); m1, _ = metrics(ctx2, "S1", r1, 0, True)
    r = run_optimised(ctx2.idx, ctx2.load, ctx2.q, ctx2.pv, ctx2.price, bc, t2, ctx2.s_design, rs, DT, bc["aux_kw"])
    m, _ = metrics(ctx2, "S3", r, bc["capacity_kwh"], True)
    adj = m["total_cost_rs"] - (r["soc"][-1] - r["soc"][0]) * bc["capacity_kwh"] * bc["eta_discharge"] * avg_price
    sav = m1["total_cost_rs"] - adj
    parts = capex(sysp, t2, pv=False, bess=True)
    s = summarise(sysp, t2, label, sav, parts, 0, parts["bess_pack"] * t2["costs"]["bess_om_fraction_year"], 0.0, m["annual_fade_fraction"])
    hrs = ride_through_stats(r["soc"], bc, crit)[0]
    sens.append(dict(case=label, saving_yr1_rs=sav, npv_rs=s["npv_rs"], payback_yr=s["simple_payback_yr"], peak_kva=m["peak_kva"],
                     backup_ge_1h=hrs["ge_1h"], backup_ge_2h=hrs["ge_2h"], backup_ge_3h=hrs["ge_3h"]))
bess_case("Base")
for dv in (400, 600, 800): bess_case(f"Demand charge Rs{dv}/kVA-month", demand=dv)
for bc_ in (10000, 13000): bess_case(f"BESS pack Rs{bc_}/kWh", bess_cost=bc_)
bess_case("Aux load 0.3 kW", aux=0.3)
bess_case("Aux 0.3 kW + demand Rs600 + pack Rs13000", demand=600, bess_cost=13000, aux=0.3)
for rs_ in (0.20, 0.35, 0.65, 0.80): bess_case(f"Reserve SOC {int(rs_*100)}%", reserve=rs_)
pd.DataFrame(sens).to_csv(ROOT / "results" / "sensitivity.csv", index=False)
print(pd.DataFrame(sens).round(2).to_string())

# ---- summary json
summary = dict(
    pv=dict(kwp=kwp, annual_mwh=float(ctx.pv.sum() * DT / 1000), specific_yield_kwh_per_kwp=float(ctx.pv.sum() * DT / kwp),
            capacity_factor=float(ctx.pv.sum() * DT / (kwp * 8760)), peak_ac_kw=float(ctx.pv.max()),
            ghi_kwh_m2=float(data["weather"].ghi_wm2.sum() * DT / 1000)),
    building=dict(annual_mwh=float(data["building"].building_kw.sum() * DT / 1000), peak_kw=float(data["building"].building_kw.max())),
    ev=dict(ctx.ev_summary, annual_delivered_mwh=float(ctx.ev_kw.sum() * DT / 1000),
            uncontrolled_peak_kw=float(unc.max()),
            intervals_over_design_if_uncontrolled=int((np.hypot(data["building"].building_kw.values + unc, ctx.q - ctx.ev_kw*0.1425 + unc*0.1425) > ctx.s_design).sum())),
    rule_based_tuning=tune,
    scenarios=json.loads(sc.reset_index().to_json(orient="records")),
    economics=econ_df.to_dict(orient="records"),
    ride_through={k: {a: b for a, b in v.items() if a != "hours_series"} for k, v in rt.items()},
    guaranteed_backup_hours_at_reserve_soc=guaranteed_h,
    degradation_cost_rs_per_kwh=cd,
    resilience_value_rs_per_year_assumed=resil,
    intervals=int(len(ctx.idx)))
json.dump(summary, open(ROOT / "results" / "summary.json", "w"), indent=2, default=float)

# ================= figures =================
idx = ctx.idx
def day(date): return (idx >= pd.Timestamp(date)) & (idx < pd.Timestamp(date) + pd.Timedelta(days=1))
# 1 typical days: summer weekday and winter weekday
dser = pd.Series(np.maximum(store["S3"]["bess_kw"], 0) * DT, index=idx).resample("D").sum()
peak_day = pd.Series(bills["S0"]["s_kva"], index=idx).resample("D").max().idxmax().strftime("%Y-%m-%d")
wdser = dser[(dser.index.month <= 2) | (dser.index.month >= 11)]
act_day = wdser.idxmax().strftime("%Y-%m-%d")
for tag, date in (("peak_day", peak_day), ("active_winter_day", act_day)):
    s = day(date); x = idx[s].hour + idx[s].minute / 60
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    ax[0].plot(x, ctx.load[s], label="Building + EV"); ax[0].plot(x, ctx.pv[s], label="PV")
    ax[0].plot(x, store["S0"]["grid_kw"][s], "--", label="Grid, S0"); ax[0].plot(x, store["S3"]["grid_kw"][s], label="Grid, S3 (optimised)")
    ax[0].set_xlabel("Hour"); ax[0].set_ylabel("kW"); ax[0].set_title(f"Daily operating profile ({date})"); ax[0].legend(fontsize=8)
    ax[1].plot(x, store["S3"]["soc"][1:][s] * 100, label="SOC S3"); ax[1].plot(x, store["S2"]["soc"][1:][s] * 100, label="SOC S2")
    ax[1].axhline(20, c="g", ls=":"); ax[1].axhline(90, c="r", ls=":")
    ax2 = ax[1].twinx(); ax2.step(x, ctx.price[s], c="grey", alpha=.6, label="Tariff"); ax2.set_ylabel("Rs/kWh"); ax2.grid(False)
    ax[1].set_ylim(0, 100); ax[1].set_xlabel("Hour"); ax[1].set_ylabel("SOC (%)"); ax[1].legend(fontsize=8, loc="upper left"); ax[1].set_title("Battery SOC and tariff")
    fig.tight_layout(); fig.savefig(FIG / f"daily_profile_{tag}.png"); plt.close(fig)
# 2 scenario costs
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
names = list(sc.index); ax[0].bar(names, sc["adjusted_cost_rs"] / 1e5, color=["#888", "#e8a33d", "#4c8bc0", "#2a9d8f"])
for i, v in enumerate(sc["adjusted_cost_rs"] / 1e5): ax[0].text(i, v + .5, f"{v:.1f}", ha="center", fontsize=8)
ax[0].set_ylabel("Annual electricity cost (Rs lakh)"); ax[0].set_title("Annual cost by scenario (SOC-adjusted)")
ax[1].bar(names, sc["peak_kva"], color=["#888", "#e8a33d", "#4c8bc0", "#2a9d8f"]); ax[1].axhline(ctx.s_design, c="r", ls="--", lw=1)
ax[1].set_ylabel("Peak apparent power (kVA)"); ax[1].set_title("Annual peak grid demand"); fig.tight_layout(); fig.savefig(FIG / "scenario_comparison.png"); plt.close(fig)
# 3 monthly PV and energy flows
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
mpv = pd.Series(ctx.pv * DT / 1000, index=idx).resample("MS").sum()
ax[0].bar(range(1, 13), mpv.values, color="#e8a33d"); ax[0].set_xlabel("Month"); ax[0].set_ylabel("MWh"); ax[0].set_title("Monthly PV generation (synthetic Delhi weather)")
mpk = pd.DataFrame({k: pd.Series(bills[k]["s_kva"], index=idx).resample("MS").max().values for k in ("S0", "S1", "S3")}, index=range(1, 13))
mpk.plot(ax=ax[1], marker="o"); ax[1].set_ylabel("kVA"); ax[1].set_xlabel("Month"); ax[1].set_title("Monthly peak apparent power")
fig.tight_layout(); fig.savefig(FIG / "monthly_pv_and_peaks.png"); plt.close(fig)
# 4 battery sweep
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
ax[0].plot(sw.capacity_kwh, sw.saving_vs_S1_rs / 1e3, "o-"); ax[0].set_xlabel("BESS capacity (kWh)"); ax[0].set_ylabel("Annual saving vs PV-only (Rs '000)"); ax[0].set_title("Savings vs battery size (optimised EMS)")
ax[1].plot(sw.capacity_kwh, sw.bess_npv_rs / 1e5, "o-", c="C3"); ax[1].axhline(0, c="k", lw=.8); ax[1].set_xlabel("BESS capacity (kWh)"); ax[1].set_ylabel("Incremental NPV (Rs lakh)"); ax[1].set_title("20-year NPV of the battery")
fig.tight_layout(); fig.savefig(FIG / "battery_sizing_sensitivity.png"); plt.close(fig)
# 5 cumulative cash flow
fig, ax = plt.subplots(figsize=(6.5, 4))
for e in econ:
    ax.plot(np.cumsum(e["cash_flows"]) / 1e5, label=e["case"][:34])
ax.axhline(0, c="k", lw=.8); ax.set_xlabel("Year"); ax.set_ylabel("Cumulative cash flow (Rs lakh, undiscounted)"); ax.legend(fontsize=7); ax.set_title("Cumulative cash flow")
fig.tight_layout(); fig.savefig(FIG / "cumulative_cash_flow.png"); plt.close(fig)
# 6 ride-through CDF
fig, ax = plt.subplots(figsize=(6.5, 4))
for k in ("S2", "S3"):
    h = np.sort(rt[k]["hours_series"]); ax.plot(h, 100 * (1 - np.arange(len(h)) / len(h)), label=k)
ax.set_xlabel("Hours the BESS alone can carry 40 kW"); ax.set_ylabel("% of the year with at least this ride-through"); ax.legend(); ax.set_title("Backup availability from actual dispatch SOC")
fig.tight_layout(); fig.savefig(FIG / "backup_ridethrough.png"); plt.close(fig)
# 7 EV DLM
fig, ax = plt.subplots(figsize=(9, 3.8)); s = day("2026-06-10"); x = idx[s].hour + idx[s].minute / 60
ax.plot(x, unc[s], label="Uncontrolled EV"); ax.plot(x, ctx.ev_kw[s], label="EV with DLM"); ax.plot(x, ctx.ev_cap[s], "--", label="DLM cap")
ax.set_xlabel("Hour"); ax.set_ylabel("kW"); ax.legend(); ax.set_title("EV charging with DLM (10 Jun 2026)"); fig.tight_layout(); fig.savefig(FIG / "ev_dlm_day.png"); plt.close(fig)
# 8 transformer loading duration
fig, ax = plt.subplots(figsize=(6.5, 4))
for k in ("S0", "S3"): ax.plot(np.sort(bills[k]["s_kva"])[::-1] / 315 * 100, label=k)
ax.axhline(100, c="r", ls="--"); ax.axhline(ctx.s_design / 315 * 100, c="orange", ls="--"); ax.set_xlabel("Interval rank"); ax.set_ylabel("% of 315 kVA"); ax.legend(); ax.set_title("Transformer loading duration")
fig.tight_layout(); fig.savefig(FIG / "transformer_loading_duration.png"); plt.close(fig)
# 9 annual energy flow (bar)
fig, ax = plt.subplots(figsize=(7, 3.8)); r3 = sc.loc["S3"]
vals = [r3.grid_import_mwh, r3.pv_self_consumed_mwh, r3.bess_discharge_mwh, r3.pv_curtailed_mwh]
ax.bar(["Grid import", "PV used", "BESS discharge", "PV curtailed"], vals, color=["#888", "#e8a33d", "#2a9d8f", "#c44"]); ax.set_ylabel("MWh/year"); ax.set_title("Annual energy flows, S3")
for i, v in enumerate(vals): ax.text(i, v + 3, f"{v:.1f}", ha="center", fontsize=8)
fig.tight_layout(); fig.savefig(FIG / "annual_energy_flows.png"); plt.close(fig)
print("done", round(time.time() - t0, 1), "s")
