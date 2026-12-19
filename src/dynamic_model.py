"""Balanced positive-sequence reduced-order island model, not EMT or hardware validation."""
import numpy as np
import pandas as pd


def simulate(scenario='islanding', dt=0.002, duration=18., soc0=.5):
    if scenario not in ('islanding','load_step','resync','battery_fault'): raise ValueError(scenario)
    if not 0.2 <= soc0 <= .9 or dt <= 0 or dt > .005: raise ValueError('invalid initial SOC or step')
    # Assumed controller parameters, not vendor identified. 100 kW / 110 kVA PCS.
    f=50.; v=1.; phase=0.; p=0.; q=0.; soc=soc0; integ=0.; vi=0.; rows=[]; closed=True
    for t in np.arange(0,duration+dt/2,dt):
        load=41. if t>=2 else 80.; reactive=load*.3287
        if scenario=='load_step' and 5<=t<9: load=61.; reactive=load*.3287
        if t>=2 and t<2+dt/2: closed=False; phase=25. if scenario=='resync' else 0.
        fault=scenario=='battery_fault' and t>=6
        available=not fault and soc>.2+1e-9
        sync=scenario=='resync' and t>=10 and not closed
        # Sync controller requests a small frequency offset to eliminate phase error.
        wrapped=(phase+180)%360-180
        target_f=50+np.clip(-wrapped/180,-.25,.25) if sync else 50.
        if sync and abs(wrapped)<5 and abs(f-50)<.1 and abs(v-1)<.03: closed=True
        if closed:
            f=50.; v=1.; phase=0.; p=0.; q=0.; integ=0.; vi=0.; served=load; grid=load; gridq=reactive
        elif not available:
            # Explicit blackout; no invented instantaneous DG support.
            f=np.nan; v=0.; p=0.; q=0.; served=0.; grid=0.; gridq=0.
        else:
            # Virtual swing equation and voltage recovery, with PI power commands.
            ef=target_f-f; ev=1-v
            integ=np.clip(integ+ef*dt*35,-100,100); vi=np.clip(vi+ev*dt*350,-110,110)
            pc=np.clip(load+35*ef+integ,0,100); qc=np.clip(reactive+180*ev+vi,-110,110)
            qc=np.clip(qc,-np.sqrt(110**2-pc**2),np.sqrt(110**2-pc**2))
            p+=dt*(pc-p)/.06; q+=dt*(qc-q)/.06
            f+=dt*((p-load)/8-2*(f-target_f)); v+=dt*((q-reactive)/100-5*(v-1))
            phase+=360*(f-50)*dt
            soc=max(.2,soc-p*dt/(3600*200*.96)); served=load; grid=0.; gridq=0.
        rows.append((t,closed,available,load,served,grid,gridq,p,q,f,v*415,(phase+180)%360-180,soc,load-served))
    return pd.DataFrame(rows,columns='time_s pcc_closed bess_available load_kw served_kw grid_kw grid_kvar pcs_kw pcs_kvar frequency_hz voltage_ll_v phase_error_deg soc unserved_kw'.split())
