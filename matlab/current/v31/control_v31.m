function u=control_v31(s,scenario)
%#codegen
% Inputs: previous sample of bus volts, converter/grid currents, DC V/A/SOC.
persistent lastCmd initialCmd vi startV tick phi xi intD intQ gate blank form mag tripped vf
if isempty(tick)
    lastCmd=zeros(3,1); initialCmd=zeros(3,1); vi=0; startV=415;
    tick=0; phi=0; xi=0; intD=0; intQ=0;
    gate=zeros(3,1); blank=zeros(3,1); form=0; mag=415; tripped=false; vf=415;
end
dt=1e-6; w=100*pi; t=tick*dt; a=[0;-2*pi/3;2*pi/3];
v=reshape(s(1:3),3,1); i=reshape(s(4:6),3,1); j=reshape(s(7:9),3,1);
dc=s(10); soc=s(12);
[legacy,ready,grid,dg,fault,island,loadP,loadQ,pv,ev,r,pr,qr]=experiment(tick,scenario);
% SRF PLL and P,Q in the grid reference frame.
c=cos(phi+a); h=-sin(phi+a);
vd=2/3*(c'*v); vq=2/3*(h'*v); V=norm(v);
vf=vf+dt/.002*(V-vf);
err=vq/max(180,hypot(vd,vq));
if V>200, xi=min(30,max(-30,xi+dt*4000*err)); else, err=0; end
omega=w+xi+150*err;
P=v'*j/1000; Q=-(v(1)*(j(2)-j(3))+v(2)*(j(3)-j(1))+v(3)*(j(1)-j(2)))/sqrt(3)/1000;
% Positive Q is lagging injected current.
if grid && ready
    % Continuous critical-load sharing. No knowledge of future opening time.
    pr=41*(vf/415)^2*min(1,t/.02); qr=.3287*pr;
end
if tick>10000
    tripped=tripped || max(abs(i))>300 || dc<560 || dc>900 || soc<.2 || soc>.9;
end
if grid
    form=phi; mag=415;
    id=2/3*(c'*j); iq=2/3*(h'*j);
    dr=pr*1000/(1.5*max(280,vd)); dq=-qr*1000/(1.5*max(280,vd));
    if ~legacy
        scale=min(1,190/max(1,hypot(dr,dq)));
        dr=scale*dr; dq=scale*dq;
    end
    ed=dr-id; eq=dq-iq;
    intD=min(55,max(-55,intD+dt*350*ed));
    intQ=min(55,max(-55,intQ+dt*350*eq));
    ud=vd+.03*id-omega*.001*iq+1.8*ed+intD;
    uq=vq+.03*iq+omega*.001*id+1.8*eq+intQ;
    voltage=ud*c+uq*h;
else
    if legacy
    mag=min(448,max(390,mag+dt*35*(415-vf)));
    voltage=sqrt(2/3)*mag*cos(form+a)-.06*j;
    else
        % Capture the last command before PWM compensation and rotate it
        % with the new oscillator. No reset to a fixed grid phase.
        if tick==80000
            initialCmd=lastCmd; startV=max(390,min(435,vf)); vi=0;
        end
        age=max(0,tick-80000)*dt;
        u0=initialCmd*cos(w*age)+[initialCmd(3)-initialCmd(2);initialCmd(1)-initialCmd(3);initialCmd(2)-initialCmd(1)]*sin(w*age)/sqrt(3);
        % V2/V3 phase ordering: derivative of cosine A is (C-B)/sqrt(3).
        target=415+(startV-415)*max(0,1-age/.008);
        e=target-vf;
        pk=max(abs(i));
        raw=target+.34*e+vi;
        mag=min(446,max(384,raw));
        if pk<205
            vi=max(-25,min(25,vi+dt*(85*e+180*(mag-raw))));
        end
        % Resistive virtual impedance and rising current foldback.
        virtualR=.045+min(.8,.012*max(0,pk-205));
        next=sqrt(2/3)*mag*cos(form+a)-virtualR*j;
        blend=min(1,age/.0008);
        if ~ready, blend=1; end
        voltage=(1-blend)*u0+blend*next;
    end
    pr=loadP; qr=loadQ;
end
if fault, pr=0; qr=0; end
% Capacitor-current damping and dead-time compensation.
lastCmd=voltage;
damp=.7;
if island && ~legacy, damp=1.0; end
voltage=voltage-damp*(i-j)+.02*dc*min(1,max(-1,i/8));
duty=min(.98,max(.02,.5+(voltage-(max(voltage)+min(voltage))/2)/max(600,dc)));
carrier=abs(2*mod(tick,100)/100-1);
want=2*double(duty>carrier)-1;
for k=1:3
    if fault || tripped
        gate(k)=0; blank(k)=2;
    else
        if gate(k)~=0 && gate(k)~=want(k)
            gate(k)=0; blank(k)=2;
        end
        if blank(k)>0
            blank(k)=blank(k)-1;
        else
            gate(k)=want(k);
        end
    end
end
G=1000/415^2; z=zeros(3,1);
u=[11000*sqrt(2/3)*cos(w*t+a);double(grid);double(dg)/.04;0;415*sqrt(2/3)*cos(w*t+a);...
    G*loadP;-G*loadQ;z;G*ev;-G*ev*r;z;-G*pv;0;z;...
    double(gate>0);double(gate<0);...
    t;v;i;j;dc;s(11);soc;V;omega/(2*pi);P;Q;pr;qr;double(grid);double(dg);ev;pv;double(tripped);...
    double(gate>0);double(gate<0);double(island);double(fault)];
phi=mod(phi+omega*dt,2*pi); form=mod(form+w*dt,2*pi); tick=tick+1;
end

function [legacy,ready,grid,dg,fault,island,loadP,loadQ,pv,ev,r,pr,qr]=experiment(tick,scenario)
% Exogenous event schedule. One local helper keeps the embedded chart portable.
mode=scenario;
if scenario==12 || scenario==22 || scenario==32, mode=2; end
legacy=scenario==12;
ready=scenario==22 || scenario==32;
grid=mode==1 || mode==3 || tick<80000;
dg=mode==4 && tick>=180000;
fault=mode==4 && tick>=140000;
island=~grid && ~fault;
% Short V2 event windows. No automatic reclose.
loadP=41+20*double(tick>=120000 && tick<180000);
if scenario==32
    % Separate managed load experiment only. Main A/B keeps hard steps.
    loadP=41+20*(min(1,max(0,(tick-120000)/5000))-min(1,max(0,(tick-180000)/5000)));
end
loadQ=.3287*loadP; pv=0; ev=0; r=tan(acos(.99));
if grid
    loadP=149.508+double(mode==3); loadQ=80.127;
    pv=55.352;
    if mode==3 && tick>=80000 && tick<160000, pv=.1*pv; end
    b=loadP-pv+loadQ*r;
    ev=min(94.03,max(0,(-b+sqrt(max(0,b*b+(1+r*r)*((210*(415/433)^2)^2-(loadP-pv)^2-loadQ^2))))/(1+r*r)));
end
pr=0; qr=0;
if mode==1
    pr=41;
    if tick>=80000, pr=61; qr=12; end
    if tick>=160000, pr=-30; qr=0; end
    pr=pr*min(1,(tick*1e-6)/.01);
end
end
