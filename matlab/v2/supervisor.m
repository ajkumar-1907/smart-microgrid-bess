function out = supervisor(v,mode)
%#codegen
% v is previous measured abc phase voltage. Clock = 100 us.
persistent n theta f E soc holdCount latched lastE lastOn lastPhi trip
if isempty(n)
    n=0; theta=0; f=50; E=415; soc=.50; holdCount=0; latched=false;
    lastE=zeros(3,1); lastOn=false; lastPhi=0; trip=false;
end
dt=1e-4; t=n*dt; x=2*pi*50*t;
ang=[0;-2*pi/3;2*pi/3]; gain=sqrt(2/3);
% Scenario 1 normal resync, 2 excessive slip, 3 PCS fault, 4 grid cloud.
ret=n>=100000; slip=.6*double(mode==2);
g=x+double(ret && mode~=4)*(25*pi/180+2*pi*slip*(t-10));
a=v(1); b=v(2); c=v(3);
V=sqrt(a*a+b*b+c*c);
phi=atan2((b-c)/sqrt(3),a);
dphi=phi-lastPhi;
fm=atan2(sin(dphi),cos(dphi))/(2*pi*dt);
lastPhi=phi;
d=phi-(g-2*pi*(50+slip)*dt);
phase=atan2(sin(d),cos(d));
% PCS current through the 0.06 ohm equivalent virtual output resistance
I=double(lastOn)*(lastE-v(:))/.06;
P=sum(I.*v(:))/1000;
Q=-sum(I.*[c-b;a-c;b-a])/sqrt(3)/1000;
% Positive P flows into AC bus. Lumped one-way efficiency and DC resistance.
dc=max(P,0)/.96+min(P,0)*.96;
ocv=700+120*soc; R=.08;
ib=2000*dc/(ocv+sqrt(max(0,ocv^2-4000*R*dc)));
vb=ocv-R*ib;
soc=soc-ocv*ib*dt/(200000*3600);
trip=trip || soc<=.2 || soc>=.9 || abs(P)>100 || hypot(P,Q)>110;
fault=mode==3 && n>=60000;
sync=ret && mode~=4 && ~latched && ~fault && ~trip;
if sync && abs(phase)<5*pi/180 && abs(fm-50-slip)<.10 && abs(V-415)<12.45
    holdCount=holdCount+1;
else
    holdCount=0;
end
if holdCount>=2500, latched=true; end
grid=n<20000 || mode==4 || latched;
on=~grid && ~fault && ~trip;
dg=~grid && fault && n>=90000;
if on
    if ~lastOn
        theta=phi+2*pi*50*dt; E=415; f=50;
    else
        trim=0;
        if sync, trim=max(-.35,min(.35,-phase*.55)); end
        f=f+dt/.055*(50+trim-.006*(P-41)-f);
        E=max(380,min(445,E+dt*18*(415-V)));
        theta=theta+2*pi*f*dt;
    end
else
    f=50;
end
emf=gain*E*cos(theta+ang);
lastE=emf; lastOn=on;
% 40 kW critical + 1 kW cabinet. 20 kW test step. Office and EV shed on loss.
load=41+20*double(n>=50000 && n<70000)+108.508*double(grid);
if mode==4, load=150.508; end
q=.3287*load;
if grid, q=80.127; end
pv=double(grid)*min(60,74.8*.74);
if mode==4 && n>=50000 && n<110000, pv=.1*pv; end
r=tan(acos(.99)); u=load-pv+q*r;
ev=double(grid)*min(94.03,max(0,(-u+sqrt(max(0,u^2+(1+r*r)*((210*(415/433)^2)^2-(load-pv)^2-q^2))))/(1+r*r)));
% Avoid a second pickup during the island test. The transformer refers 11 kV to 433 V.
G=1000/415^2;
out=[11000*gain*cos(g+ang); double(grid); ...
    double(on)/.06;0;emf; ...
    double(dg)/.04;0;415*gain*cos(x+ang); ...
    load*G;-q*G;zeros(3,1); ...
    ev*G;-ev*r*G;zeros(3,1); ...
    -pv*G;0;zeros(3,1); ...
    t;V;fm;phase*180/pi;P;Q;soc;vb;ib;double(grid);double(on);double(dg);ev;pv;double(trip);holdCount*dt];
n=n+1;
end
