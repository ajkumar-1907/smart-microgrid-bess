import numpy as np
from src.dynamic_model import simulate

def test_island():
    d=simulate(); assert not d.iloc[-1].pcc_closed; assert abs(d.iloc[-1].frequency_hz-50)<.05; assert abs(d.iloc[-1].voltage_ll_v-415)<1; assert d.iloc[-1].soc<.5

def test_step():
    d=simulate('load_step'); assert d.frequency_hz.min()>47; assert d.voltage_ll_v.min()>370; assert np.hypot(d.pcs_kw,d.pcs_kvar).max()<=110+1e-6

def test_resync():
    d=simulate('resync'); k=np.flatnonzero((d.time_s>10)&d.pcc_closed)[0]; prev=d.iloc[k-1]; assert abs(prev.phase_error_deg)<5.2; assert abs(prev.frequency_hz-50)<.11; assert abs(prev.voltage_ll_v-415)<13

def test_fault():
    d=simulate('battery_fault'); f=d[d.time_s>=6]; assert (f.pcs_kw==0).all(); assert (f.unserved_kw>0).all(); assert (f.voltage_ll_v==0).all()

def test_convergence():
    a=simulate(dt=.002); b=simulate(dt=.001); assert abs(a.frequency_hz.min()-b.frequency_hz.min())<.05
