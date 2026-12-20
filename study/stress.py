"""Balanced two-bus RMS screen. Ohms referred to LV, three-phase VA."""
from pathlib import Path
import numpy as np
import pandas as pd
P=Path(__file__).parent
def point(cloud,cp,extra):
    # Use original V3.1 mode 3 DLM without changing the command across load models.
    pv=55.352*(.1 if cloud else 1)
    p=150.508-pv; q=80.127; r=np.tan(np.arccos(.99))
    b=p+q*r; limit=210*(415/433)**2
    ev=min(94.03,max(0,(-b+np.sqrt(b*b+(1+r*r)*(limit**2-p*p-q*q)))/(1+r*r)))
    s=1000*complex(p+ev,q+r*ev)
    z=(.045+extra)*433**2/315000*np.exp(1j*np.arctan(5))
    v=433+0j
    for n in range(100):
        i=np.conj(s/v) if cp else np.conj(s)*v/415**2
        nxt=433-z*i
        if abs(nxt-v)<1e-10:break
        v=nxt
    assert abs(v+z*i-433)<1e-8
    assert abs((433-v)*np.conj(i)-z*abs(i)**2)<1e-6
    return ['cloud' if cloud else 'sun','constant PQ' if cp else 'admittance',extra,ev,abs(v),abs(i)*433/1000,abs(i*v)/1000]
def run():
    df=pd.DataFrame([point(c,p,g) for c in [False,True] for p in [False,True] for g in [0,.05]],
        columns='weather load grid_pu EV_nom_kW bus_V source_kVA load_kVA'.split())
    df.to_csv(P/'stress.csv',index=False);print(df)
if __name__=='__main__':run()
