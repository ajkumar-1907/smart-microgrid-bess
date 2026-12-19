"""Generate the 35,040-interval building, EV and tariff datasets (synthetic, calibrated to Parts 1 and 2)."""
import numpy as np, pandas as pd
from .common import load_config, time_index
from .solar_model import generate_weather, pv_power

# Part 2 hourly office profile (fraction of design MD), index = hour 0..23
OFFICE_PROFILE = np.array([.25,.25,.25,.25,.25,.25,.25,.40,.60,.85,1,1,1,1,1,1,1,.9,.7,.5,.4,.3,.3,.25])

# Assumed gazetted holidays for 2026 (verify; used only to reduce occupancy)
HOLIDAYS = ["2026-01-01","2026-01-26","2026-03-04","2026-03-21","2026-04-03","2026-08-15",
            "2026-08-28","2026-10-02","2026-10-20","2026-11-08","2026-11-24","2026-12-25"]

def _hourly_interp(profile, idx):
    h = idx.hour.values + idx.minute.values / 60.0
    x = np.arange(25); y = np.append(profile, profile[0])
    return np.interp(h, x, y)

def building_load(idx, weather, sysp, seed=11):
    b = sysp["building"]; rng = np.random.default_rng(seed)
    base = _hourly_interp(OFFICE_PROFILE, idx)
    # occupancy / day type
    dow = idx.dayofweek.values
    day_factor = np.where(dow == 5, b["weekend_factor_sat"], np.where(dow == 6, b["weekend_factor_sun"], 1.0))
    hol = idx.normalize().isin(pd.to_datetime(HOLIDAYS)).astype(float)
    day_factor = np.where(hol > 0, b["weekend_factor_sun"], day_factor)
    # split profile into always-on baseload (0.25 floor) and occupancy-driven part
    floor = 0.25
    occ = (base - floor) / (1 - floor)
    non_hvac_share = 1 - b["hvac_share_of_md"]
    # HVAC weather response: full design duty at >=36 C, minimal below 20 C (fans/ventilation remain)
    t = weather["t_amb_c"].values
    cool = np.clip((t - 20.0) / (36.0 - 20.0), 0.0, 1.0)
    hvac_frac = 0.08 + 0.92 * cool
    # occupancy-driven load scales with day factor; baseload stays
    non_hvac = non_hvac_share * (floor + (1 - floor) * occ * day_factor)
    hvac = b["hvac_share_of_md"] * (hvac_frac * (0.15 + 0.85 * occ * day_factor))
    shape = non_hvac + hvac
    # AR(1) multiplicative noise
    eps = np.zeros(len(idx)); z = rng.normal(0, 1, len(idx))
    for i in range(1, len(idx)):
        eps[i] = 0.9 * eps[i - 1] + np.sqrt(1 - 0.81) * z[i]
    p = b["md_kw"] * shape * (1 + b["noise_sigma"] * eps)
    pf = b["md_kw"] / np.hypot(b["md_kw"], b["md_kvar"])
    q = p * np.tan(np.arccos(pf)) * (1 + 0.02 * rng.normal(size=len(idx)))
    return pd.DataFrame({"building_kw": np.clip(p, 3, None), "building_kvar": np.clip(q, 1, None),
                         "occupancy": occ * day_factor}, index=idx)

def ev_sessions(idx, sysp, seed=21):
    """Return list of sessions: dict(start_idx, dwell_steps, energy_kwh, kind). Working days only."""
    ev = sysp["ev"]; rng = np.random.default_rng(seed); dt = sysp["site"]["dt_h"]
    dates = pd.date_range(idx[0].normalize(), periods=365, freq="D")
    hol = pd.to_datetime(HOLIDAYS)
    sessions = []
    for d_i, d in enumerate(dates):
        if ev["working_days_only"] and (d.dayofweek >= 5 or d in hol):
            continue
        n = rng.poisson(ev["sessions_per_day"])
        for _ in range(n):
            ac = rng.random() < ev["ac_share_of_sessions"]
            if ac:   # 60% staff cars (arrive ~9, stay ~8 h), 40% visitors (arrive 9-15, stay 2-4 h)
                if rng.random() < 0.6:
                    arr = np.clip(rng.normal(9.0, 0.8), 7.5, 12); dwell = np.clip(rng.normal(8.0, 1.0), 4, 10)
                else:
                    arr = np.clip(rng.uniform(9, 15), 9, 15); dwell = np.clip(rng.normal(3.0, 0.7), 1.5, 4.5)
                e = np.clip(rng.lognormal(np.log(ev["mean_session_kwh"] * 0.9), 0.35), 4, 45)
                rate = ev["ac_kw_input"]
            else:    # DC top-ups: arrive any time 8-19, short dwell, 30 kW
                arr = np.clip([rng.normal(9.5, 1.5), rng.normal(13, 2.5), rng.normal(17, 1.5)][rng.integers(0, 3)], 8, 19)
                dwell = np.clip(rng.normal(1.5, 0.5), 0.75, 3)
                e = np.clip(rng.lognormal(np.log(ev["mean_session_kwh"] * 1.1), 0.35), 6, 50)
                rate = ev["dc_kw_input"]
            start = d_i * 96 + int(arr * 4)
            sessions.append(dict(start=start, dwell=int(dwell * 4), energy_in_kwh=float(e), rate_kw=float(rate),
                                 kind="AC" if ac else "DC"))
    return sessions

def ev_load_uncontrolled(sessions, n):
    """Plug-in-and-charge at full rate: profile with no load management."""
    p = np.zeros(n)
    for s in sessions:
        remain = s["energy_in_kwh"]; i = s["start"]
        while remain > 1e-9 and i < n:
            e = min(remain, s["rate_kw"] * 0.25); p[i] += e / 0.25; remain -= e; i += 1
    return p

def tariff_schedule(idx, tar):
    t = tar["tariff"]; tod = t["tod"]
    m = idx.month.values; h = idx.hour.values
    summer = np.isin(m, tod["summer_months"])
    peak = np.where(summer, np.isin(h, tod["summer_peak_hours"]), np.isin(h, tod["winter_peak_hours"]))
    off = np.where(summer, np.isin(h, tod["summer_offpeak_hours"]), np.isin(h, tod["winter_offpeak_hours"]))
    mult = 1 + tod["peak_surcharge"] * peak - tod["offpeak_rebate"] * off * (~peak)
    price = t["energy_base_rs_per_kwh"] * mult
    return pd.DataFrame({"price_rs_kwh": price, "is_peak": peak, "is_offpeak": off & ~peak}, index=idx)

def build_all(save=True):
    from .common import ROOT
    sysp, tar = load_config()
    idx = time_index(sysp["site"]["year"], sysp["site"]["dt_h"])
    w = generate_weather(idx, sysp["site"]["latitude"], sysp["site"]["longitude"], sysp["site"]["timezone_offset_h"])
    pv, poa, kwp = pv_power(w, idx, sysp["pv"], sysp["site"]["latitude"], sysp["site"]["longitude"], sysp["site"]["timezone_offset_h"])
    bl = building_load(idx, w, sysp)
    sess = ev_sessions(idx, sysp)
    tr = tariff_schedule(idx, tar)
    if save:
        d = ROOT / "data"
        bl.round(3).to_csv(d / "building_load.csv", index_label="timestamp")
        w.assign(poa_wm2=poa, pv_kw=pv.values).round(3).to_csv(d / "solar_weather.csv", index_label="timestamp")
        tr.to_csv(d / "tariff_schedule.csv", index_label="timestamp")
        pd.DataFrame(sess).to_csv(d / "ev_sessions.csv", index_label="session_id")
    return dict(idx=idx, weather=w, pv=pv, building=bl, sessions=sess, tariff=tr, kwp=kwp, poa=poa)
