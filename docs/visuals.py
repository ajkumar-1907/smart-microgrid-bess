"""Run from the project root. Snapshot commentary reflects the recorded experiments."""
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch
from pathlib import Path
p=Path('docs/images')
N='#102e49';G='#007970';R='#b84122';B='#315d96';F='#e8f5f3'
plt.rcParams.update({'text.color':N,'axes.labelcolor':N,'font.size':12,'axes.spines.top':False,'axes.spines.right':False})
def frame(title,desc):
 f=plt.figure(figsize=(12,6.1));f.text(.05,.88,title,size=23,weight='bold');f.text(.05,.80,desc,size=13);return f
d=pd.read_csv('docs/evidence/events.csv')
f=frame('What kept the bus near 415 V?','Instantaneous voltage range across three event windows    /    Shaded band = 373.5 to 456.5 V')
a=f.add_axes([.245,.16,.575,.56]);a.axvspan(373.5,456.5,color=F);a.axvline(415,ls=':',color=G)
for j,k in enumerate([12,2,22,32]):
 s=d[d.caseID==k];l=s.minMag_V.min();h=s.maxMag_V.max();c=[N,B,B,G][j]
 y=3-j;a.plot([l,h],[y,y],'-o',lw=4,color=c)
 a.text(l-13,y,f'{l:.1f}',ha='right',va='center',color=c);a.text(h+13,y,f'{h:.1f}',va='center',color=c)
 a.text(740,y,f'{(s.low_ms+s.high_ms).sum():.3f} ms',va='center',weight='bold',color=c)
a.text(740,3.55,'Outside band',size=11,weight='bold')
a.set_yticks([3,2,1,0],['12   Original V3','02   Revised control','22   + Load sharing','32   + 5 ms ramp']);a.set(xlim=(-70,705),ylim=(-.5,3.5),xlabel='Bus magnitude (V)');a.spines['left'].set_visible(False);a.tick_params(axis='y',length=0);a.grid(axis='x',alpha=.16)
f.text(.05,.025,'Case 32 assumes prior battery discharge and a 5 ms flexible-load ramp. Abrupt rejection still exceeds the band.',color=R,weight='bold',size=11)
f.savefig(p/'experiments.png',dpi=180)
arch=frame('Power paths at the G+2 office','Functional single-line diagram    /    V3.1 simulation    /    50 Hz balanced network')
a=arch.add_axes([0,0,1,.78]);a.set(xlim=(0,12),ylim=(0,6));a.axis('off')
def box(x,y,label,w=1.95,c=N):
 a.add_patch(FancyBboxPatch((x-w/2,y-.45),w,.9,boxstyle='round,pad=.03,rounding_size=.08',fc='white',ec=c,lw=1.6,zorder=3))
 a.text(x,y,label,ha='center',va='center',fontsize=11,color=c,weight='bold',zorder=4)
def wire(x,y):a.plot(x,y,color=N,lw=1.8)
wire([1.4,6,6],[4.95,4.95,3.3]);wire([10.5,10.5],[4.95,3.3])
for x,label in [(1.4,'11 kV utility'),(3.7,'315 kVA transformer\n11 kV / 433 V'),(6,'PCC breaker'),(10.5,'Standby source\n320 kVA DG')]:box(x,4.95,label)
a.plot([.6,11.4],[3.3]*2,color=G,lw=5);a.text(.6,3.56,'415 V nominal AC bus',color=G,weight='bold')
for x,label in [(1.55,'Office loads\n41 kW critical share'),(4.35,'EV charging\n94.03 kW input cap'),(7.2,'Rooftop PV\n74.8 kWp / 60 kW'),(10.4,'LCL + six IGBTs\n100 kW PCS')]:
 wire([x,x],[3.3,1.98]);box(x,1.98,label,2.38)
wire([10.4,10.4],[1.98,.62]);box(10.4,.62,'200 kWh BESS',2.38,G)
a.text(.55,.56,'Bus voltage and filter currents feed the 1 µs controller. The PCS switches at 10 kHz.',size=11)
arch.savefig(p/'architecture.png',dpi=180)
with PdfPages('reports/Microgrid_Journey.pdf') as pdf:
 def page(n,title,graphic,lines):
  fig=plt.figure(figsize=(8.27,11.69));fig.text(.07,.94,'ANUJ KUMAR    /    DTU ELECTRICAL ENGINEERING                                  0'+str(n)+'   /   04',color=G,size=10,weight='bold')
  fig.text(.07,.875,title,size=20,weight='bold')
  ax=fig.add_axes([.04,.485,.92,.35]);ax.axis('off');ax.imshow(plt.imread(p/graphic))
  for j,(h,t) in enumerate(lines):
   y=.437-j*.125;fig.text(.075,y,h,size=12,weight='bold',color=G);fig.text(.075,y-.015,t,va='top',size=10.4,linespacing=1.5)
  fig.text(.075,.05,'DELHI G+2 MICROGRID    /    SIMULATION STUDY                                              V3.1',size=9,color=N)
  pdf.savefig(fig);plt.close(fig)
 page(1,'From building design to island operation','architecture.png',[
 ('The original constraint','I removed the old EV provision before adding six chargers. That left a diversified\n169.6 kVA office load against a 210 kVA design limit on a 315 kVA transformer.'),
 ('The annual calculation','NASA POWER 2025 weather on a simulated 2026 calendar yielded 92.46 MWh of PV.\nThe BRPL reference subtotal fell from INR 57.72 to 51.07 lakh. Adding optimised\nstorage increased the PV-only subtotal by INR 57,198 before capital costs.'),
 ('The second question','Could the battery maintain service during a utility outage? Quarter-hour dispatch\ncould estimate stored energy. I needed a switching model to see the transfer.\nSources and billing exclusions are documented in study/README.md.')])
 page(2,'When the diesel transfer failed','transfer-v3.webp',[
 ('A numerical failure at 180.002 ms','The first fixed-step simulation produced a current above 10²² A. Further runs\nexposed diode zero-crossing problems. A smoothed diode failed at initialization.'),
 ('The configuration I retained','The original diode model ran with ode15s and adaptive zero crossings. Warnings\nremained visible. The graph shows the V3 transfer, including the interruption.'),
 ('V3.1 cross-check','With the gates blocked at 140 ms and the diesel command at 180 ms, the refined\nrun restored 411.082 V AB RMS. It spent 40.931 ms below 90% voltage. This test\nmodels a standby source transfer and excludes engine startup dynamics.')])
 page(3,'Four tests separated the causes','experiments.png',[
 ('Changing the controller','At grid loss, time to settle within 5% dropped from 4.569 to 0.621 ms. The idle\nconverter still saw a minimum of 3.39 V in both runs.'),
 ('Changing the initial operating point','When the battery already carried the critical share, minimum magnitude at transfer\nrose to 400.65 V. This operating choice consumes stored energy before an outage.'),
 ('Changing the flexible load','Ramping 20 kW over 5 ms removed the remaining excursions. All four cases passed\nthe one-cycle RMS screen. The instantaneous plot captures what that average hides.\nSource: docs/evidence/events.csv, three 40 ms windows per case.')])
 page(4,'The final managed-load experiment','case32.webp',[
 ('Result and boundary','With a sudden grid loss and controlled load transitions, the measured magnitude\nranged from 399.09 to 429.58 V. Abrupt load rejection remains an open problem.'),
 ('Sensitivity to solver settings','I reduced maximum step from 1 to 0.5 µs and tightened relative tolerance. Final AB\nRMS changed by 0.00208 V in Case 32 and under 0.00001 V in Case 4. Peak-current\nchanges stayed below 0.01 A. Controller sampling remained at 1 µs.'),
 ('Next experiment','Price the energy used for pre-sharing, test uncontrollable load steps and compare\nagainst measured equipment. No hardware or compliance claim is implied.\nData and run instructions are in JOURNEY.md and matlab/current/v31/README.md.')])
