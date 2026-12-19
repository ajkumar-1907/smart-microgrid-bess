"""V1 rule-based EMS (fixed rules, current measurements only, no forecasts)."""
import numpy as np
from .battery_model import Battery

def run_rule_based(load_kw, load_kvar, pv_kw, price, is_peak, is_offpeak, bcfg, s_thr_kva, s_hard_kva,
                   dt_h=0.25, aux_kw=1.0, reserve_soc=0.5, offpeak_charge_target=0.0, allow_grid_charge=False,
                   spread_ok=False, tariff_dispatch=True):
    """Step through the year. Returns dict of arrays.
    Rules, in priority order (safety limits override economics):
      1. PV serves load first; surplus charges the BESS (respect SOC max / PCS); remaining surplus is curtailed (zero export).
      2. Peak shaving: if grid apparent power would exceed s_thr_kva, discharge just enough (above reserve SOC).
      3. Peak-tariff dispatch: during peak-tariff intervals discharge to cover load down to zero import (above reserve SOC).
      4. Optional valley-filling: grid-charge outside peak-tariff hours up to offpeak_charge_target SOC while staying under 95% of the
         peak-shaving threshold. Whether this pays is decided by the tuner (it compares total cost incl. battery wear).
    """
    n = len(load_kw)
    bat = Battery(bcfg["capacity_kwh"], bcfg["pcs_kw"], bcfg["soc_min"], bcfg["soc_max"],
                  bcfg["eta_charge"], bcfg["eta_discharge"], bcfg["soc_init"])
    soc_floor = max(bcfg["soc_min"], reserve_soc)
    p_bat = np.zeros(n); grid = np.zeros(n); curt = np.zeros(n); soc = np.zeros(n + 1); soc[0] = bat.soc
    for t in range(n):
        l = load_kw[t] + (aux_kw if bcfg["capacity_kwh"] > 0 else 0.0)
        q = load_kvar[t]
        net = l - pv_kw[t]                      # >0 import need, <0 PV surplus
        cmd = 0.0                               # +discharge / -charge (AC)
        if net < 0:                             # rule 1
            cmd = -min(-net, bat.max_charge_kw(dt_h))
        else:
            # power (kW) above which apparent power exceeds threshold
            p_thr = np.sqrt(max(s_thr_kva ** 2 - q ** 2, 0.0))
            need_shave = max(0.0, net - p_thr)                      # rule 2
            need_tariff = net if (is_peak[t] and tariff_dispatch) else 0.0                # rule 3
            want = max(need_shave, need_tariff)
            avail = max(0.0, min(bat.max_discharge_kw(dt_h),
                                 (bat.soc - soc_floor) * bat.capacity_kwh * bat.eta_d / dt_h))
            cmd = min(want, avail)
            if cmd <= 0 and allow_grid_charge and (not is_peak[t]) and bat.soc < offpeak_charge_target:   # rule 4: valley filling
                p_thr_ch = np.sqrt(max((0.95 * s_thr_kva) ** 2 - q ** 2, 0.0))
                cmd = -min(bat.max_charge_kw(dt_h), max(0.0, p_thr_ch - net))
        applied = bat.step(cmd, dt_h) if bat.capacity_kwh > 0 else 0.0
        g = net - applied
        if g < 0:                                # zero export: curtail surplus PV
            curt[t] = -g; g = 0.0
        # transformer hard limit: BESS already used; flag (EV curtailment handled by the caller)
        grid[t] = g; p_bat[t] = applied; soc[t + 1] = bat.soc
    return dict(grid_kw=grid, bess_kw=p_bat, pv_curtailed_kw=curt, soc=soc, throughput_kwh=bat.throughput_kwh)
