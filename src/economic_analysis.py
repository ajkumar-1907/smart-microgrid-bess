"""CAPEX/OPEX, savings, NPV, IRR, payback for PV, BESS and the whole system."""
import numpy as np
from scipy.optimize import brentq

def capex(sysp, tar, pv=True, bess=True, bess_kwh=None, pcs_kw=None):
    c = tar["costs"]; p = sysp["pv"]; b = sysp["bess"]
    kwh = b["capacity_kwh"] if bess_kwh is None else bess_kwh
    kw = b["pcs_kw"] if pcs_kw is None else pcs_kw
    out = {}
    if pv: out["pv"] = p["n_modules"] * p["module_wp"] * c["pv_rs_per_wp"]
    if bess and kwh > 0:
        out["bess_pack"] = kwh * c["bess_rs_per_kwh"]; out["pcs"] = kw * c["pcs_rs_per_kw"]
        out["ems_integration"] = c["ems_and_integration_rs"]; out["civil_electrical"] = c["civil_and_electrical_rs"]
    out["total"] = sum(out.values())
    return out

def cash_flows(sysp, tar, annual_saving, capex_parts, pv_om, bess_om, pv_share_of_saving=0.0, annual_fade=0.0, extra_annual=0.0):
    """Year 0 = -CAPEX. Years 1..N: escalated saving, degraded, minus O&M, plus replacements."""
    c = tar["costs"]; N = c["horizon_years"]; esc = c["escalation_energy"]
    cf = [-capex_parts["total"]]
    for y in range(1, N + 1):
        pv_deg = (1 - sysp["pv"]["degradation_per_year"]) ** (y - 1)
        bat_deg = max(0.0, 1 - annual_fade * (y - 1))
        sav = annual_saving * ((pv_share_of_saving) * pv_deg + (1 - pv_share_of_saving) * bat_deg) * (1 + esc) ** (y - 1)
        sav += extra_annual * (1 + esc) ** (y - 1)
        om = (pv_om + bess_om) * (1 + 0.04) ** (y - 1)
        rep = 0.0
        if y == c["pcs_replacement_year"] and "pcs" in capex_parts: rep += capex_parts["pcs"] * c["pcs_replacement_fraction"]
        if y == c["battery_replacement_year"] and "bess_pack" in capex_parts: rep += capex_parts["bess_pack"] * c["battery_replacement_fraction"]
        cf.append(sav - om - rep)
    return np.array(cf)

def npv(rate, cf): return float(sum(v / (1 + rate) ** i for i, v in enumerate(cf)))

def irr(cf):
    f = lambda r: npv(r, cf)
    try: return brentq(f, -0.99, 5.0)
    except ValueError: return float("nan")

def payback(cf, rate=0.0):
    cum = 0.0
    for i, v in enumerate(cf):
        prev = cum; cum += v / (1 + rate) ** i
        if i > 0 and cum >= 0 > prev:
            return i - 1 + (-prev) / (cum - prev)
    return float("nan")

def summarise(sysp, tar, name, annual_saving, parts, pv_om, bess_om, pv_share, fade, extra=0.0):
    cf = cash_flows(sysp, tar, annual_saving, parts, pv_om, bess_om, pv_share, fade, extra)
    r = tar["costs"]["discount_rate"]
    return dict(case=name, capex_rs=parts["total"], annual_saving_yr1_rs=annual_saving,
                net_yr1_rs=cf[1], npv_rs=npv(r, cf), irr=irr(cf),
                simple_payback_yr=payback(cf), discounted_payback_yr=payback(cf, r), cash_flows=cf.tolist())
