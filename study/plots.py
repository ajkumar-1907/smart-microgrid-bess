from pathlib import Path
import matplotlib.pyplot as plt, numpy as np,pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
p=Path(__file__).resolve().parent
d=pd.read_csv(p/'dispatch.csv.gz'); s=pd.read_csv(p/'forecast.csv')
a=pd.read_csv(p.parent/'matlab/switching/waves.csv.gz')
navy='#132f49'; teal='#008477'; blue='#2464a8'; red='#c35221'
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#adbdc8','text.color':navy,'axes.labelcolor':navy,'font.size':10})
pdf=PdfPages(p/'Microgrid_Update.pdf')
def page(n,title,lead):
    global fig,ax,bx
    fig=plt.figure(figsize=(8.3,11.7),facecolor='white')
    def txt(y,t,size,color,weight='normal'):fig.text(.09,y,t,fontsize=size,color=color,weight=weight,va='top',linespacing=1.55)
    txt(.95,'ANUJ KUMAR     /     DELHI G+2 MICROGRID                                      STUDY    0'+str(n),10,teal,'bold')
    txt(.90,title,21,navy,'bold'); txt(.85,lead,11,navy)
    ax=fig.add_axes([.13,.56,.79,.19]);bx=fig.add_axes([.13,.28,.79,.19])
    for x in (ax,bx):x.grid(axis='y',alpha=.2);x.set_axisbelow(True)
    txt(.05,'ELECTRICAL ENGINEERING     /     DTU                       SIMULATION STUDY     •     DEC 2026',9,teal)
def finish(name,note):
    fig.text(.09,.19,note,fontsize=10,linespacing=1.6,va='top')
    pdf.savefig(fig);fig.savefig(p/(name+'.png'),dpi=300);plt.close(fig)
page(1,'Solar cuts the base subtotal by 11.5%','Delhi’s 2025 weather drives a simulated 2026 office and EV calendar. The 74.8 kWp array\ngenerates 92.46 MWh AC from 1,675.93 kWh/m² annual horizontal irradiation.')
z=d.groupby(d.IST_2026.str[:7]).pv.sum()/4000
ax.bar(list('ABCDEFGHIJKL'),z,color=teal);ax.set_xticks(range(12),'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split());ax.set_ylabel('PV output (MWh)')
c=pd.read_csv(p/'cases.csv'); h=bx.bar(['Office + EV','Add PV','PV + rule BESS','PV + LP BESS'],c.subtotal_INR/1e5,color=[navy,teal,blue,blue]);bx.bar_label(h,fmt='%.2f');bx.set_ylim(0,66);bx.set_ylabel('Annual subtotal (INR lakh)')
finish('01_energy','BRPL non-domestic reference, 11 kV, 200 kVA assumed contract. Excludes variable levies and duty.\nSolar saves INR 665,300 against office + EV. Adding the LP battery costs INR 57,198 more than PV\nalone before capital costs. A 1 kW auxiliary load consumes 8.76 MWh/year. The rule case ends\nat 90% SOC versus 50% for the LP. The archived synthetic economic projections are separate.')
page(2,'Forecast errors erode peak control','A daily controller targets 175 kVA. Each noise level uses 20 paired annual trials. The labels\nshow the standard deviation of independent daily multipliers on demand and PV.')
x=np.arange(5)
ax.bar(x,s.peak_kVA-160,bottom=160,color=blue);ax.scatter(x,s.p95_kVA,color=red,label='95th percentile',zorder=3);ax.axhline(200,color=navy,ls=':',label='Assumed contract');ax.set_xticks(x,s.method);ax.set_ylabel('Annual peak (kVA)');ax.set_ylim(160,215);ax.legend(ncol=2,loc='upper left')
h=bx.bar(x,s.INR-s.INR[0],color=teal);bx.set_xticks(x,s.method);bx.bar_label(h,fmt='%.0f');bx.set_ylim(0,5600);bx.set_ylabel('Added cost (INR/year)')
finish('02_forecast','Bars show means. Peak demand uses aligned half-hour blocks. The persistence case uses the prior\nweek’s demand and prior day’s solar, with perfect forecasts during warm-up. The peak rises to\n204.38 kVA. Demand charges change little below contract demand. This daily controller starts and\nends at 90% SOC and is evaluated separately from the monthly LP on page 1.')
page(3,'Six-switch battery converter','At the 61 kW command, dead-time compensation raises delivered power from 58.35 to\n60.76 kW. Negative power charges the battery. Results are from the Python switch solver.')
t=a.t_s*1000
ax.plot(t,a.P_kW,color=blue,lw=.5,label='AC power');ax.plot(t,a.ref_kW,color=red,ls='--',label='Command');ax.set_ylabel('Power (kW)');ax.set_xlabel('Time (ms)');ax.legend()
b=(t>=120)&(t<140)
for col,color in zip(['Ia','Ib','Ic'],[teal,blue,red]):bx.plot(t[b],a[col][b],lw=1,color=color,label=col)
bx.set_xlabel('Time (ms)');bx.set_ylabel('Current (A)');bx.legend(ncol=3)
finish('03_switching','415 V stiff bus, 50 Hz, 10 kHz PWM, 2 µs blanking, 1 µs step. Last two cycles per command.\nHalving the step changes mean power by at most 0.07 kW. Harmonic estimates vary more, so\nthey should not be used for compliance. The ideal bridge omits semiconductor losses and thermal\nlimits. The standalone MATLAB and Simulink implementations still require local execution.')
pdf.close()
