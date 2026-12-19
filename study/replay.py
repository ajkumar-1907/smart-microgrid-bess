"""Separate historical-weather replay. No archived inputs overwritten."""
from pathlib import Path
import json,sys
import numpy as np,pandas as pd
from scipy.optimize import linprog
from scipy import sparse as sp
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from src.common import load_config,time_index
from src.solar_model import pv_power
from src.data_generation import building_load,ev_sessions
from src.ev_dlm import dlm_cap_kw,run_dlm
from src.ems_rule_based import run_rule_based
from src.ems_optimised import degradation_cost_rs_per_kwh
S,T=load_config()
C=T['tariff']['contract_demand_kva']
idx=time_index(2026)
def history():
    raw=json.loads((HERE/'nasa.json').read_text())
    assert raw['header']['time_standard']=='UTC'
    df=pd.DataFrame(raw['properties']['parameter'])
    assert df.shape==(8784,4) and np.isfinite(df.values).all() and not (df==raw['header']['fill_value']).any().any()
    df.index=pd.to_datetime(df.index,format='%Y%m%d%H',utc=True).tz_convert('Asia/Kolkata').tz_localize(None)
    assert df.index.is_unique and (np.diff(df.index.asi8)==np.diff(df.index.asi8)[0]).all()
    df=df[['ALLSKY_SFC_SW_DWN','ALLSKY_SFC_SW_DIFF','ALLSKY_SFC_SW_DNI','T2M']]
    df.columns=['ghi_wm2','dhi_wm2','dni_wm2','t_amb_c']
    w=df.reindex(time_index(2025),method='ffill',tolerance='59min')
    assert w.notna().all().all() and w.iloc[:,:3].min().min()>=0
    assert abs(w.ghi_wm2.sum()/4-df.loc['2025'].ghi_wm2.sum())<1e-6
    w.index=idx
    return w

def rate(x):
    summer=np.isin(x.month,[5,6,7,8,9])
    peak=summer & np.isin(x.hour,[14,15,16,22,23,0])
    off=summer & np.isin(x.hour,range(4,10))
    return 8.50*.97*(1+.2*peak-.2*off),peak,off

def charges(md):
    return 250*(max(C,md)+.3*max(md-C,0))

def monthly(grid,q):
    kva=np.hypot(grid,q); prices=rate(idx)[0]; rows=[]
    for m in range(1,13):
        a=idx.month==m; md=kva[a].reshape(-1,2).mean(1).max()
        rows.append([m,.25*kva[a].sum(),md,.25*(kva[a]*prices[a]).sum(),charges(md)])
    return pd.DataFrame(rows,columns=['month','kVAh','MD30','energy_INR','fixed_incl_excess_INR'])

def optimum(load,q,pv,price):
    # Monthly LP. Variables charge, discharge, grid, curtailment, end energy,
    # apparent energy-rate proxy and monthly billed demand. Exact grid cap.
    n=len(q); I=sp.eye(n,format='csr'); z=0*I; zz=sp.csr_matrix((n,1))
    D=I-sp.diags(np.ones(n-1),-1,shape=(n,n))
    A=sp.bmat([[I,-I,-I,I,z,z,zz],[-.24*I,.25/.96*I,z,z,D,z,zz]],format='csr')
    B=np.r_[pv-load-1,100,np.zeros(n-1)]
    U=[];v=[]
    for a in np.linspace(0,np.pi/2,17):
        U.append(sp.hstack([z,z,np.cos(a)*I,z,z,-I,zz]));v.append(-q*np.sin(a))
    H=sp.kron(sp.eye(n//2),np.array([[.5,.5]]))
    U.append(sp.hstack([sp.csr_matrix((n//2,5*n)),H,-np.ones((n//2,1))]));v.append(np.zeros(n//2))
    bounds=[(0,100)]*(2*n)+[(0,x) for x in np.sqrt(210**2-q*q)]+[(0,x) for x in pv]+[(100,180)]*(n-1)+[(100,100)]+[(0,None)]*n+[(C,None)]
    wear=degradation_cost_rs_per_kwh(S['bess'],T)
    cost=np.r_[np.zeros(n),np.full(n,.25*wear/.96),np.zeros(3*n),price*.25,325]
    r=linprog(cost,sp.vstack(U,format='csr'),np.concatenate(v),A,B,bounds,method='highs')
    assert r.success,r.message
    ch,dis,g,cur,e,kva=np.split(r.x[:-1],6)
    assert np.max(np.minimum(ch,dis))<1e-6
    return np.stack([g,dis-ch,cur,e/200],axis=1)
def inputs():
    w=history(); pv,poa,_=pv_power(w,idx,S['pv'])
    b=building_load(idx,w,S)
    cap=dlm_cap_kw(b.building_kw.values+1,b.building_kvar.values,209.99,94.03)
    ev,stats=run_dlm(ev_sessions(idx,S),cap,S['ev'])
    load=b.building_kw.values+ev; q=b.building_kvar.values+ev*np.tan(np.arccos(.99))
    return w.assign(poa=poa,pv=pv,load=load,q=q,ev=ev,price=rate(idx)[0])
def run():
    d=inputs();load,q,pv,price=[d[x].values for x in ['load','q','pv','price']]
    print('GHI, PV, load',d.ghi_wm2.sum()/4000,pv.sum()/4000,load.sum()/4000,flush=True)
    _,peak,off=rate(idx)
    r=run_rule_based(load,q,pv,price,peak,off,S['bess'],170,210,offpeak_charge_target=.90,allow_grid_charge=True,tariff_dispatch=False)
    opt=np.vstack([optimum(*(a[idx.month==m] for a in (load,q,pv,price))) for m in range(1,13)])
    scenarios={'S0':(load,0,0,0),'S1':(np.maximum(load-pv,0),0,np.maximum(pv-load,0),0),
               'S2':(r['grid_kw'],r['bess_kw'],r['pv_curtailed_kw'],r['soc'][1:]),'S3':tuple(opt.T)}
    rows=[]; bills=[]
    for name,(g,b,cur,soc) in scenarios.items():
        has=name in ('S2','S3')
        assert np.max(abs(g+(pv if name!='S0' else 0)-cur+b-load-int(has)))<1e-5
        assert min(g)>-1e-5 and max(np.hypot(g,q))<=210.0001
        if has:
            assert min(soc)>=.49999 and max(soc)<=.90001
            assert max(abs(.5-np.cumsum(np.where(b>0,b/.96,b*.96))*.25/200-soc))<1e-5
        bill=monthly(g,q); bills.append(bill.assign(case=name))
        rows.append([name,g.sum()/4000,np.sum(cur)/4000,max(np.hypot(g,q)),bill.MD30.max(),bill.energy_INR.sum(),bill.fixed_incl_excess_INR.sum(),bill.iloc[:,3:].sum().sum(),soc[-1] if has else None])
        for key,val in zip(('grid','bess','curtail','soc'),(g,b,cur,soc)):d[name+'_'+key]=val
    pd.concat(bills).to_csv(HERE/'monthly.csv',index=False)
    d.to_csv(HERE/'dispatch.csv.gz',float_format='%.8f',index_label='IST_2026')
    results=pd.DataFrame(rows,columns='case grid_MWh curtailed_MWh peak15_kVA peak30_kVA energy_INR fixed_INR subtotal_INR endSOC'.split())
    print(results.to_string(index=False));results.to_csv(HERE/'cases.csv',index=False)
if __name__=='__main__':run()
