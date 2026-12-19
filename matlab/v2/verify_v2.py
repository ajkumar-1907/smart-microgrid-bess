"""Audit saved V2 logs with an independent steady-state bus calculation."""
from pathlib import Path
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parent
out=root/'outputs'
if not out.exists():out=root/'audit'/'outputs'
rows=[];events=[]
for k in range(1,5):
 d=pd.read_csv(out/f'case_{k}.csv')
 t=d.time_s.to_numpy(); assert len(t)==180000 and np.allclose(np.diff(t),.0001)
 assert ((d.PCC+d.DG+d.PCS)<=1).all() and not d.trip.any()
 assert d.SOC.between(.2,.9).all()
 idx=np.arange(len(t)); grid=d.PCC.to_numpy()
 Z=.045*433**2/315000*np.exp(1j*np.arctan(5))+.0001
 L=41+20*((idx>=50000)&(idx<70000))+108.508*grid if k!=4 else np.full(t.shape,150.508)
 Q=np.where(grid==1,80.127,L*.3287)
 Y=(L+d.EV_nom-d.PV_nom-1j*(Q+d.EV_nom*np.tan(np.arccos(.99))))*1000/415**2
 V=433/(1+Z*Y)
 primary=433*abs(Y*V)*grid/1000
 assert primary.max()<210 and d.secondary_kVA.max()<210
 off=((t>=10)&(k!=4))*(25+360*.6*(k==2)*(t-10))
 phase=d.phase_deg+np.diff(off,prepend=0)-.0216*(k==2)
 current=abs((433-d.VLL*np.exp(1j*np.deg2rad(phase)))/Z)*np.r_[0,grid[:-1]]
 corrected=current*.433
 assert abs(corrected-primary.shift(1)).max()<1e-6
 assert max(current*d.VLL/1000)<210
 err=abs(primary.shift(1)-d.primary_kVA)
 hz=d.Hz; spike=abs(hz-50)>.5
 for i in np.where(spike)[0]: events.append([k,t[i],hz[i],(hz[i]-50)*.036])
 mean=hz.rolling(200).mean()
 active=(d.PCC+d.PCS+d.DG)==0
 ens=(L*active).sum()/36000000
 peak=np.hypot(d.P_kW,d.Q_kvar).max(); assert peak<=110
 gate=d[d.dwell_s>=.25]
 if k==1:
  ix=gate.index[0]; a=d.iloc[ix-2499:ix+1]
  assert len(a)==2500 and abs(a.phase_deg).max()<5 and abs(a.Hz-50).max()<.1 and abs(a.VLL-415).max()<12.45
  print(d.iloc[ix][['phase_deg','VLL','Hz','time_s']],a.phase_deg.abs().max())
 if k==2:assert not d.PCC.iloc[20000:].any()
 if k==3:assert active.sum()==30000 and d.DG.iloc[90000:].all()
 if k==4:assert d.PCC.all() and d.EV_nom.min()<29
 rows.append([k,d.primary_kVA.max(),primary.max(),err.max(),d.VLL[d.VLL>10].min(),d.VLL.max(),peak,d.SOC.min()*100,hz.min(),hz.max(),mean.min(),mean.max(),spike.sum(),ens])
pd.DataFrame(rows,columns='case primary_logged primary_recomputed max_abs_diff min_live_V max_V peak_PCS_kVA min_SOC_pct min_Hz max_Hz mean20ms_min mean20ms_max samples_outside_49p5_50p5 unsupplied_nominal_kWh'.split()).round(7).to_csv(root/'audit_summary.csv',index=False)
pd.DataFrame(events,columns=['case','s','Hz','excess_angle_deg']).to_csv(root/'frequency_events.csv',index=False)
