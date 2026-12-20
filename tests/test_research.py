from study.replay import HERE, history, charges, rate, pd, np
def test_weather():
    w=history()
    assert len(w)==35040 and np.isclose(w.ghi_wm2.sum()/4000,1675.93018)
def test_schedule():
    assert charges(180)==50000 and charges(210)==53250
    ix=pd.to_datetime(['2026-05-01 '+t+':00' for t in ('00','01','04','10','14','17','22')]+['2026-10-01 14:00'])
    assert np.allclose(rate(ix)[0],8.5*.97*np.array([1.2,1,.8,1,1.2,1,1.2,1]))
def test_forecast_snapshot():
    df=pd.read_csv(HERE/'trials.csv')
    assert len(df)==62 and df.peak30_kVA.max()<=210
    assert abs(df.peak30_kVA.iloc[0]-175)<.01
def test_bridge_snapshot():
    root=HERE.parent/'matlab/archive/switching'
    m=pd.read_csv(root/'metrics.csv')
    assert abs(m.mean_kW-m.ref_kW).max()<.4
    assert abs(m.mean_kW.values[:3]-m.mean_kW.values[3:]).max()<.1
    assert (abs(m.mean_kW-m.ref_kW)<abs(pd.read_csv(root/'uncompensated.csv').mean_kW-m.ref_kW)).all()
