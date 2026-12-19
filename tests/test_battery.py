import numpy as np
from src.battery_model import Battery, equivalent_full_cycles

def mk(soc): return Battery(200, 100, 0.2, 0.9, 0.96, 0.96, soc)

def test_T06_no_discharge_at_soc_min():
    b = mk(0.20); assert b.max_discharge_kw(0.25) == 0.0 and b.step(50, 0.25) == 0.0 and abs(b.soc - 0.20) < 1e-12

def test_T07_no_charge_at_soc_max():
    b = mk(0.90); assert b.max_charge_kw(0.25) == 0.0 and b.step(-50, 0.25) == 0.0

def test_pcs_limit_and_soc_update():
    b = mk(0.5); p = b.step(500, 0.25); assert p == 100
    assert abs(b.soc - (0.5 - 100 * 0.25 / 0.96 / 200)) < 1e-9

def test_round_trip_efficiency():
    b = mk(0.5); e_in = -b.step(-50, 1.0) * 1.0          # 50 kWh in, 48 kWh stored
    e_out = b.step(48 * 0.96, 1.0) * 1.0                 # draw exactly what is stored
    assert abs(e_out / e_in - 0.96 * 0.96) < 1e-6 and abs(b.soc - 0.5) < 1e-6

def test_never_leaves_window_random_walk():
    rng = np.random.default_rng(0); b = mk(0.5)
    for _ in range(20000):
        b.step(rng.uniform(-150, 150), 0.25); assert 0.2 - 1e-9 <= b.soc <= 0.9 + 1e-9

def test_efc():
    assert abs(equivalent_full_cycles(140, 200, 0.7) - 1.0) < 1e-9
