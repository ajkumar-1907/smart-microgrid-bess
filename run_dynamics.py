from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.dynamic_model import simulate
import pandas as pd

def main():
    out=Path('results/dynamics'); out.mkdir(parents=True,exist_ok=True)
    summary=[]
    for name in ('islanding','load_step','resync','battery_fault'):
        d=simulate(name); d.to_csv(out/f'{name}.csv',index=False)
        fig,ax=plt.subplots(4,1,figsize=(10,8),sharex=True)
        for a,cols in zip(ax,[['frequency_hz'],['voltage_ll_v'],['load_kw','pcs_kw','grid_kw','unserved_kw'],['phase_error_deg']]):
            for c in cols:a.plot(d.time_s,d[c],label=c)
            a.legend(loc='best');a.grid(alpha=.25)
        ax[-1].set_xlabel('Time (s)');fig.suptitle(name+' | reduced-order model (assumed parameters)');fig.tight_layout();fig.savefig(out/f'{name}.png',dpi=150);plt.close(fig)
        island=d[~d.pcc_closed & d.bess_available]; reclose=d[(d.time_s>2)&d.pcc_closed]
        summary.append(dict(scenario=name,min_hz=island.frequency_hz.min(),max_hz=island.frequency_hz.max(),min_v=island.voltage_ll_v.min(),max_v=island.voltage_ll_v.max(),reclose_s=reclose.time_s.min(),unserved_kwh=d.unserved_kw.sum()*.002/3600))
    pd.DataFrame(summary).to_csv(out/'summary.csv',index=False)
if __name__=='__main__':main()
