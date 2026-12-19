"""Independent balanced phasor calculation of the four test sequences."""
import cmath as c, math as m,csv
def run(mode):
 dt=.0001; f=50; E=415; theta=0; soc=.5; hold=0; latch=False; phi=0; v=0j; prev=0j; was=False
 z=.045*433**2/315000*c.exp(1j*m.atan(5))+.0001
 rc=None; peak=0; dark=0; low=1000; high=0; nadir=50; maxgrid=0
 for n in range(180000):
    t=n*dt; x=2*m.pi*50*t; slip=.6*(mode==2)
    g=x+(n>=100000 and mode!=4)*(m.radians(25)+2*m.pi*slip*(t-10))
    V=abs(v); old=phi; phi=c.phase(v)
    fm=c.phase(c.exp(1j*(phi-old)))/(2*m.pi*dt)
    ph=c.phase(c.exp(1j*(phi-g+2*m.pi*(50+slip)*dt)))
    S=v*((prev-v)/.06).conjugate()/1000 if was else 0j
    P=S.real; peak=max(peak,abs(S)); oc=700+120*soc;dc=P/.96 if P>=0 else P*.96
    ib=2000*dc/(oc+m.sqrt(oc**2-320*dc))
    soc-=oc*ib*dt/720000000
    assert abs(P)<100 and peak<110 and .20<soc<.9
    fault=mode==3 and n>=60000
    sync=n>=100000 and mode!=4 and not latch and not fault
    hold=hold+1 if sync and abs(m.degrees(ph))<5 and abs(fm-50-slip)<.1 and abs(V-415)<12.45 else 0
    if hold>=2500:latch=True;rc=t
    grid=n<20000 or mode==4 or latch
    on=not grid and not fault; dg=not grid and fault and n>=90000
    if on:
        if not was:theta=phi+2*m.pi*50*dt; E=415;f=50
        else:
            trim=max(-.35,min(.35,-ph*.55)) if sync else 0
            f+=dt/.055*(50+trim-.006*(P-41)-f); E=max(380,min(445,E+dt*18*(415-V))); theta+=2*m.pi*f*dt
    else:f=50
    prev=E*c.exp(1j*theta);was=on
    load=150.508 if mode==4 else 41+20*(50000<=n<70000)+108.508*grid
    q=80.127 if grid else .3287*load; pv=grid*74.8*.74*(.1 if mode==4 and 50000<=n<110000 else 1)
    r=m.tan(m.acos(.99));u=load-pv+q*r
    ev=grid*min(94.03,max(0,(-u+m.sqrt(max(0,u*u+(1+r*r)*((210*(415/433)**2)**2-(load-pv)**2-q*q))))/(1+r*r)))
    y=(load+ev-pv-1j*(q+r*ev))*1000/415**2
    eg=433*c.exp(1j*g)
    v=(grid*eg/z+on*prev/.06+dg*415*c.exp(1j*x)/.04)/(y+grid/z+on/.06+dg/.04)
    if grid:maxgrid=max(maxgrid,max(433,abs(v))*abs((eg-v)/z)/1000)
    if abs(v)<1:dark+=1
    else:low=min(low,abs(v));high=max(high,abs(v))
    nadir=min(nadir,f)
 assert maxgrid<=210
 assert (rc is not None)==(mode==1) and dark==(30000 if mode==3 else 0)
 return [mode,rc,low,high,peak,nadir,soc,dark*dt,maxgrid]
if __name__=='__main__':
 with open('reference.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('case reclose_s liveMinV maxV peakPCS_kVA oscMinHz endSOC dark_s maxPrimaryKVA'.split())
    for i in range(1,5):
        row=run(i);print(row);w.writerow(row)
