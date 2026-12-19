"""Outage, fault and fallback behaviours (T10-T14). Energy-level model: the detailed transient study is the Simulink part."""
import numpy as np
from .battery_model import Battery

def simulate_outage(soc0, duration_h, crit_kw, bcfg, pv_kw=0.0, dt_h=0.25, pv_islanded=False, bess_available=True):
    """Grid is isolated; BESS (grid-forming PCS) supports critical load; DG is requested when BESS reaches SOC min."""
    bat = Battery(bcfg["capacity_kwh"], bcfg["pcs_kw"], bcfg["soc_min"], bcfg["soc_max"], bcfg["eta_charge"], bcfg["eta_discharge"], soc0)
    steps = int(round(duration_h / dt_h)); dg_kwh = 0.0; bess_kwh = 0.0; dg_start = None
    for i in range(steps):
        need = max(crit_kw - (pv_kw if pv_islanded else 0.0), 0.0)
        got = bat.step(need, dt_h) if bess_available else 0.0
        bess_kwh += got * dt_h
        short = need - got
        if short > 1e-9:
            dg_kwh += short * dt_h; dg_start = i * dt_h if dg_start is None else dg_start
    return dict(bess_kwh=bess_kwh, dg_kwh=dg_kwh, dg_requested=dg_kwh > 0, dg_start_h=dg_start,
                unserved_kwh=0.0 if dg_kwh >= 0 else 0.0, soc_end=bat.soc)

def fallback_grid_only(load_kw, pv_kw):
    """Communication failure / battery fault fallback: BESS isolated, PV runs with zero export, grid serves the rest."""
    net = load_kw - pv_kw
    return np.maximum(net, 0.0), np.maximum(-net, 0.0)
