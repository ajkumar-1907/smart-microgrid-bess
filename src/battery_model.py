"""LiFePO4 BESS model: SOC update, limits, throughput-based degradation."""
from dataclasses import dataclass

@dataclass
class Battery:
    capacity_kwh: float = 200.0
    pcs_kw: float = 100.0
    soc_min: float = 0.20
    soc_max: float = 0.90
    eta_c: float = 0.96
    eta_d: float = 0.96
    soc: float = 0.50
    throughput_kwh: float = 0.0   # discharged DC-side energy, for cycle counting

    def max_charge_kw(self, dt_h):
        """Max AC-side charging power this interval (PCS limit and SOC headroom)."""
        headroom_kwh = (self.soc_max - self.soc) * self.capacity_kwh
        return max(0.0, min(self.pcs_kw, headroom_kwh / (self.eta_c * dt_h)))

    def max_discharge_kw(self, dt_h):
        """Max AC-side discharge power this interval (PCS limit and SOC above minimum)."""
        avail_kwh = (self.soc - self.soc_min) * self.capacity_kwh
        return max(0.0, min(self.pcs_kw, avail_kwh * self.eta_d / dt_h))

    def step(self, p_ac_kw, dt_h):
        """p_ac_kw > 0 discharge, < 0 charge (AC side). Returns the AC power actually applied."""
        if p_ac_kw >= 0:
            p = min(p_ac_kw, self.max_discharge_kw(dt_h))
            dc_kwh = p * dt_h / self.eta_d
            self.soc -= dc_kwh / self.capacity_kwh
            self.throughput_kwh += dc_kwh
        else:
            p = -min(-p_ac_kw, self.max_charge_kw(dt_h))
            self.soc += (-p) * dt_h * self.eta_c / self.capacity_kwh
        return p

def equivalent_full_cycles(throughput_kwh, capacity_kwh, usable_fraction=0.7):
    """EFC measured against usable window (soc_max - soc_min)."""
    return throughput_kwh / (capacity_kwh * usable_fraction)

def degradation_fraction(efc_per_year, cycle_life=6000, calendar_years=15, eol_loss=0.20):
    """Annual capacity-fade fraction: max-of-two-mechanisms is replaced by a simple additive estimate."""
    cyc = eol_loss * efc_per_year / cycle_life
    cal = eol_loss / calendar_years
    return cyc + cal
