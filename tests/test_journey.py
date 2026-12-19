from pathlib import Path
import pandas as pd
import numpy as np
p=Path(__file__).resolve().parents[1]/'docs'/'evidence'
def test_transfer_windows():
    d=pd.read_csv(p/'events.csv')
    assert len(d)==12 and not d.trip.any() and not d.RMSoutside_ms.any()
    for k,ms in [(12,1.587),(2,1.407),(22,.885),(32,0)]:
        a=d[d.caseID==k]
        assert list(a.event_ms)==[80,120,180]
        assert np.isclose((a.low_ms+a.high_ms).sum(),ms)
    assert d[d.caseID==32].minMag_V.min()==399.09
    assert d[d.caseID==32].maxMag_V.max()==429.58
def test_refinement_summary():
    d=pd.read_csv(p/'refinement.csv').pivot(index='case',columns='metric',values='absolute_change')
    assert len(d)==2 and d.PeakI_A.max()<.01 and d.FinalAB_V.max()<.003
def test_pq_summary():
    d=pd.read_csv(p/'regression.csv')
    assert len(d)==9 and not d.trip.any()
    a=d[d.case==1]
    assert (a.Pref_kW-a.P_kW).abs().max()<.01
    assert d[d.case==3].THD_2_50_pct.isna().all()
