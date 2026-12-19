"""PV model: clear-sky irradiance on a tilted plane, cloud modulation, cell temperature, inverter clipping.

Weather source: no internet is used. `generate_weather` builds a SYNTHETIC but climate-calibrated
Delhi year (monthly clearness index and temperature). To use real data, drop a PVGIS / NASA POWER
hourly CSV through `load_pvgis_csv` and feed it to `pv_power`.
"""
import numpy as np, pandas as pd

# Delhi monthly climatology (approximate, assumption). Kt = clearness index; T = mean air temp (C);
# DTR = mean daily temperature range (C); cloud_prob = probability a given day is overcast-ish.
DELHI = {
    #       Kt    Tmean  DTR  overcast_prob
    1:  (0.60, 14.0, 13.0, 0.15),
    2:  (0.65, 17.5, 14.0, 0.12),
    3:  (0.68, 23.0, 14.5, 0.10),
    4:  (0.70, 29.5, 14.0, 0.08),
    5:  (0.68, 33.5, 12.5, 0.12),
    6:  (0.60, 34.0, 10.5, 0.25),
    7:  (0.45, 31.0,  8.0, 0.50),
    8:  (0.45, 30.0,  8.0, 0.50),
    9:  (0.57, 29.0,  9.5, 0.28),
    10: (0.68, 25.5, 12.5, 0.08),
    11: (0.65, 19.5, 13.5, 0.08),
    12: (0.58, 14.5, 12.5, 0.18),
}

def solar_geometry(idx, lat, lon, tz=5.5):
    """Declination, hour angle -> cos(zenith), azimuth (south = 0, west +) for each timestamp (mid-interval)."""
    doy = idx.dayofyear.values
    hour = idx.hour.values + idx.minute.values / 60.0 + 0.125  # interval midpoint
    B = 2 * np.pi * (doy - 81) / 364.0
    eot = 9.87 * np.sin(2 * B) - 7.53 * np.cos(B) - 1.5 * np.sin(B)       # minutes
    solar_time = hour + (4 * (lon - 15 * tz) + eot) / 60.0
    ha = np.radians(15 * (solar_time - 12))
    dec = np.radians(23.45) * np.sin(2 * np.pi * (284 + doy) / 365.0)
    phi = np.radians(lat)
    cosz = np.sin(phi) * np.sin(dec) + np.cos(phi) * np.cos(dec) * np.cos(ha)
    cosz = np.clip(cosz, 0, None)
    sinz = np.sqrt(1 - cosz ** 2)
    az = np.where(sinz > 1e-6,
                  np.arctan2(np.sin(ha), np.cos(ha) * np.sin(phi) - np.tan(dec) * np.cos(phi)), 0.0)
    return cosz, az, dec, ha

def extraterrestrial(idx):
    doy = idx.dayofyear.values
    return 1361.0 * (1 + 0.033 * np.cos(2 * np.pi * doy / 365.0))

def generate_weather(idx, lat=28.61, lon=77.21, tz=5.5, seed=7):
    """Synthetic 15-min GHI/DNI/DHI/T_amb for Delhi. Daily clearness drawn per day; intra-day cloud AR(1)."""
    rng = np.random.default_rng(seed)
    n = len(idx)
    cosz, _, _, _ = solar_geometry(idx, lat, lon, tz)
    g0 = extraterrestrial(idx)
    month = idx.month.values
    day = (idx.dayofyear.values - 1)
    ndays = 365
    kt_day = np.zeros(ndays); tmean = np.zeros(ndays); dtr = np.zeros(ndays); over = np.zeros(ndays, bool)
    m_of_day = pd.date_range(idx[0].normalize(), periods=ndays, freq="D").month.values
    for d in range(ndays):
        kt, tm, dr, p = DELHI[m_of_day[d]]
        over[d] = rng.random() < p
        if over[d]:
            kt_day[d] = rng.uniform(0.12, 0.35)
        else:
            kt_day[d] = np.clip(rng.normal(kt * 1.12, 0.05), 0.35, 0.80)
        tmean[d] = tm + rng.normal(0, 2.0)
        dtr[d] = max(4.0, dr + rng.normal(0, 1.5))
    # slow persistence of weather: smooth day-to-day temperature anomaly
    kt_series = kt_day[day]
    # intra-day cloud fluctuation (AR(1) on 15-min), larger on partly cloudy days
    eps = np.zeros(n); phi_ar = 0.92
    noise = rng.normal(0, 1, n)
    for i in range(1, n):
        eps[i] = phi_ar * eps[i - 1] + np.sqrt(1 - phi_ar ** 2) * noise[i]
    amp = np.where(kt_series < 0.35, 0.25, 0.12)
    kt_t = np.clip(kt_series * (1 + amp * eps), 0.03, 0.82)
    ghi = np.clip(kt_t * g0 * cosz, 0, None)
    # Erbs diffuse fraction
    kt_eff = np.where(cosz > 0.02, ghi / np.maximum(g0 * cosz, 1e-6), 0)
    kd = np.where(kt_eff <= 0.22, 1 - 0.09 * kt_eff,
         np.where(kt_eff <= 0.80, 0.9511 - 0.1604 * kt_eff + 4.388 * kt_eff**2 - 16.638 * kt_eff**3 + 12.336 * kt_eff**4, 0.165))
    dhi = ghi * kd
    dni = np.where(cosz > 0.05, np.clip((ghi - dhi) / np.maximum(cosz, 0.05), 0, 1100), 0)
    # temperature: sinusoidal diurnal cycle peaking ~15:00, scaled by day's range
    hour = idx.hour.values + idx.minute.values / 60.0
    diurnal = np.sin(2 * np.pi * (hour - 9.0) / 24.0)
    t_amb = tmean[day] + 0.5 * dtr[day] * diurnal
    t_amb = t_amb - np.where(kt_series < 0.35, 2.0, 0.0) * np.maximum(diurnal, 0)
    return pd.DataFrame({"ghi_wm2": ghi, "dni_wm2": dni, "dhi_wm2": dhi, "t_amb_c": t_amb,
                         "cosz": cosz}, index=idx)

def load_pvgis_csv(path, idx):
    """Load a PVGIS/NASA-POWER style hourly CSV with columns time, G(i) or ghi, T2m; resample to idx."""
    df = pd.read_csv(path, comment="#")
    raise NotImplementedError("Adapt column names to the export you downloaded, then resample to the 15-min index.")

def plane_of_array(w, idx, lat, lon, tilt_deg, az_deg, tz=5.5, albedo=0.2):
    cosz, azs, dec, ha = solar_geometry(idx, lat, lon, tz)
    tilt = np.radians(tilt_deg); gam = np.radians(az_deg)
    sinz = np.sqrt(1 - cosz ** 2)
    cos_aoi = cosz * np.cos(tilt) + sinz * np.sin(tilt) * np.cos(azs - gam)
    cos_aoi = np.clip(cos_aoi, 0, None)
    beam = w["dni_wm2"].values * cos_aoi
    # isotropic sky diffuse + ground reflected
    diff = w["dhi_wm2"].values * (1 + np.cos(tilt)) / 2
    refl = w["ghi_wm2"].values * albedo * (1 - np.cos(tilt)) / 2
    return beam + diff + refl

def pv_power(w, idx, pv, lat=28.61, lon=77.21, tz=5.5):
    """AC power (kW) at the inverter output for each interval."""
    poa = plane_of_array(w, idx, lat, lon, pv["tilt_deg"], pv["azimuth_deg"], tz)
    t_cell = w["t_amb_c"].values + (pv["noct_c"] - 20) / 800.0 * poa
    kwp = pv["n_modules"] * pv["module_wp"] / 1000.0
    p_dc = kwp * (poa / 1000.0) * (1 + pv["temp_coeff_per_c"] * (t_cell - 25)) * (1 - pv["system_losses"])
    p_ac = np.minimum(p_dc * pv["inverter_eff"], pv["inverter_kw"])
    return pd.Series(np.clip(p_ac, 0, None), index=idx, name="pv_kw"), poa, kwp
