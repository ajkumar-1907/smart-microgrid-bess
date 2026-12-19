"""Independent time-domain PWM simulation. All states in SI except SOC and kW."""
import math as m,numpy as np,pandas as pd
from pathlib import Path
root=Path(__file__).resolve().parent
names='t_s ref_kW P_kW Vdc_V Ibat_A soc Ia Ib Ic AH BH CH AL BL CL Vab_V'.split()
def solve(us,comp=True):
    dt=us*1e-6; period=round(100/us); dead=round(2/us)
    n=round(.24/dt); out=np.empty((n,len(names)))
    i=[0.]*3; gate=[-1]*3; wait=[0]*3; soc=.5; v=760.
    w=100*m.pi; vm=415*m.sqrt(2/3); L=.001; R=.03; C=.005
    energy=0
    for k in range(n):
        t=k*dt; ref=41 if k<n//3 else (61 if k<2*n//3 else -30)
        amp=ref*1000/(1.5*vm)
        th=[w*t+j for j in (0,-2*m.pi/3,2*m.pi/3)]
        vg=[vm*m.cos(x) for x in th]
        u=[g+R*a-L*w*amp*m.sin(x)+4*(a-b)+(v*.02*max(-1,min(1,a/5)) if comp else 0) for g,x,b in zip(vg,th,i) for a in [amp*g/vm]]
        cm=(max(u)+min(u))/2
        carrier=abs(2*(k%period)/period-1)
        pole=[]
        for j in range(3):
            want=1 if min(.98,max(.02,.5+(u[j]-cm)/v))>carrier else -1
            if gate[j] and gate[j]!=want: gate[j]=0;wait[j]=dead
            if wait[j]:wait[j]-=1
            else:gate[j]=want
            pole.append(int(gate[j]>0 or (gate[j]==0 and i[j]<0)))
        ib=(700+120*soc-v)/.08
        ac=sum(g*b for g,b in zip(vg,i))
        dc=sum(s*b for s,b in zip(pole,i))
        out[k]=[t,ref,ac/1000,v,ib,soc,*i,*[int(x>0) for x in gate],*[int(x<0) for x in gate],v*(pole[0]-pole[1])]
        avg=sum(pole)/3
        di=[dt/L*((s-avg)*v-g-R*b) for s,g,b in zip(pole,vg,i)]
        dv=dt/C*(ib-dc)
        # Discrete energy identity includes explicit Euler's quadratic remainder.
        energy+=dt*(v*ib-ac-R*sum(b*b for b in i))+.5*(C*dv**2+L*sum(x*x for x in di))
        i=[a+b for a,b in zip(i,di)]
        soc-=dt*ib*(700+120*soc)/720e6;v+=dv
    assert abs(energy-.5*(C*(v*v-760**2)+L*sum(x*x for x in i)))<1e-5
    assert abs(out[:,6:9].sum(1)).max()<1e-6 and not (out[:,9:12]*out[:,12:15]).any()
    metrics=[]
    for a in np.split(out,3):
        x=a[n//6:]; f=abs(np.fft.rfft(x[:,6]))
        thd=100*np.linalg.norm(f[4:101:2])/f[2]
        metrics.append([us,x[0,1],x[:,2].mean(),x[:,3].mean(),np.sqrt(np.mean(x[:,6]**2)),thd])
    if us==1 and comp:
        pd.DataFrame(out,columns=names).to_csv(root/'waves.csv.gz',index=False,float_format='%.8g')
    return metrics
if __name__=='__main__':
    df=pd.DataFrame(solve(1)+solve(.5),columns='step_us ref_kW mean_kW dc_V Ia_rms_A THD_2_50_pct'.split())
    print(df);df.to_csv(root/'metrics.csv',index=False)
