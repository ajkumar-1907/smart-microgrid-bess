"""Independent balanced averaged LCL sanity check, not Simscape output.
Synchronous complex coordinates scaled to line RMS. No switch ripple, PLL,
source dynamics or battery. Grid opening assumed at 425 V and equilibrium.
"""
import math,csv
from pathlib import Path
def test(case,cp=0.):
    dt=1e-6; w=100*math.pi; ready=case in (22,32)
    def Y(k):return k*1000*(1-.3287j)/415**2
    j=425*Y(41)*(1-cp+cp*(415/425)**2) if ready else 0j
    mid=425+(.01+1j*w*.0003)*j
    vc=mid/(1+1j*w*2*20e-6)
    i=j+1j*w*20e-6*vc
    old=mid+(.02+1j*w*.0007)*i+.7*(i-j)
    vf=425.; mag=415.; vi=0.
    low=high=0; vmin=1e6; vmax=0; peak=0; rows=[]
    for n in range(160000):
        if n in (0,40000,100000):
            low=high=0; vmin=1e6; vmax=0; peak=0; total=0
        change=40000<=n<100000
        if case==32:change=min(1,max(0,(n-40000)/5000))-min(1,max(0,(n-100000)/5000))
        bus=j/Y(41+20*change)
        # Algebraic solution for mixed Z/PQ at the same PF. Below 0.8 pu,
        # the PQ share reverts continuously to impedance. cp <= .3 keeps
        # voltage -> current monotonic in the PQ operating region.
        assert 0<=cp<=.3
        h=abs(bus)/415
        if h<=(1-cp)*.8+cp/.8:
            bus/=1-cp+cp/.64
        else:
            pu=(h+math.sqrt(h*h-4*(1-cp)*cp))/(2*(1-cp))
            bus*=pu/h
        v=abs(bus); vf+=dt/.002*(v-vf)
        if case==12:
            mag=min(448,max(390,mag+dt*35*(415-vf)))
            u=mag-.06*j-.7*(i-j)
        else:
            ref=415+10*max(0,1-n/8000); e=ref-vf
            raw=ref+.34*e+vi; mag=min(446,max(384,raw))
            assert abs(i)*math.sqrt(2/3)<205
            vi=max(-25,min(25,vi+dt*(85*e+180*(mag-raw))))
            a=min(1,n/800) if ready else 1
            u=(1-a)*old+a*(mag-.045*j)-(i-j)
        m=vc+2*(i-j)
        di=(u-m-.02*i)/.0007-1j*w*i
        dj=(m-bus-.01*j)/.0003-1j*w*j
        dv=(i-j)/20e-6-1j*w*vc
        i+=dt*di;j+=dt*dj;vc+=dt*dv
        low+=v<373.5;high+=v>456.5;vmin=min(vmin,v);vmax=max(vmax,v)
        peak=max(peak,abs(i)*math.sqrt(2/3))
        if n in (39999,79999,139999):
            assert abs(v-415)<12
            rows.append([case,[80,120,180][len(rows)],round(vmin,2),round(vmax,2),low/1000,high/1000,round(v,2)])
    return rows
if __name__=='__main__':
    with Path(__file__).with_name('mixed_load.csv').open('w',newline='') as f:
        out=csv.writer(f);out.writerow('case event_ms min_V max_V low_ms high_ms end_V'.split())
        for k in [22,32]: out.writerows(test(k,.30))
    with Path(__file__).with_name('averaged_check.csv').open('w',newline='') as f:
        out=csv.writer(f);out.writerow('case event_ms min_V max_V low_ms high_ms end_V'.split())
        for k in [12,2,22,32]:out.writerows(test(k))
