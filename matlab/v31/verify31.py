"""Offline design checks only. Does not invoke MATLAB or solve the plant."""
from pathlib import Path
import math as m,re
p=Path(__file__).resolve().parent
b=(p/'build_v31.m').read_text()
components=set(re.findall("F\\('([a-zA-Z]+)'",b))
assert len(components)==10
for name in components:
    code=(p/'+g2v31'/(name+'.ssc')).read_text()
    assert code.startswith('component '+name+'\n') and code.rstrip().endswith('end')
width=list(map(int,re.search("'Outputs','\\[([0-9 ]+)\\]'",b)[1].split()))
assert sum(width)==62 and width[-1]==32
assert len(re.search("names=strsplit\\('([^']+)'",(p/'run_v31.m').read_text())[1].split())==32
L1,L2,C=.0007,.0003,20e-6
fr=m.sqrt((L1+L2)/L1/L2/C)/(2*m.pi)
assert 500<fr<5000
print('LCL undamped resonance %.2f Hz'%fr)
for k in range(360):
    a=[k*m.pi/180+t for t in (0,-2*m.pi/3,2*m.pi/3)]
    V=415*m.sqrt(2/3)
    v=[V*m.cos(x) for x in a]
    i=[2/(3*V)*(41000*m.cos(x)+12000*m.sin(x)) for x in a]
    P=sum(x*y for x,y in zip(v,i))/1000
    Q=-sum(v[j]*(i[(j+1)%3]-i[(j+2)%3]) for j in range(3))/m.sqrt(3)/1000
    assert abs(P-41)<1e-8 and abs(Q-12)<1e-8
for pv in (55.352,5.5352):
    r=m.tan(m.acos(.99)); q=80.127; a=150.508-pv; u=a+q*r
    ev=min(94.03,max(0,(-u+m.sqrt(u*u+(1+r*r)*((210*(415/433)**2)**2-a*a-q*q)))/(1+r*r)))
    assert m.hypot(a+ev,q+r*ev)*(433/415)**2<=210.00001
    print('PV %.3f kW, EV command %.3f kW'%(pv,ev))
print('Component inventory, widths, analytical P/Q and DLM checks passed.')
