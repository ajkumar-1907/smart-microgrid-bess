function y=pcs_step(time)
%#codegen
% A sample at zero resets the electrical states. Output order in run_bridge.
persistent i gate delay soc v
if isempty(i) || time==0
    i=zeros(3,1); gate=-ones(3,1); delay=zeros(3,1); soc=.5; v=760;
end
dt=1e-6; k=round(time/dt); w=100*pi; vm=415*sqrt(2/3);
L=.001; R=.03; C=.005;
ref=41;
if k>=160000
    ref=-30;
elseif k>=80000
    ref=61;
end
amp=ref*1000/(1.5*vm);
theta=w*(k*dt)+[0;-2*pi/3;2*pi/3];
vg=vm*cos(theta); target=amp*vg/vm;
u=vg+R*target-L*w*amp*sin(theta)+4*(target-i)+v*.02*max(-1,min(1,target/5));
duty=min(.98,max(.02,.5+(u-(max(u)+min(u))/2)/v));
want=2*double(duty>abs(2*mod(k,100)/100-1))-1;
for j=1:3
    if gate(j)~=0 && gate(j)~=want(j)
        gate(j)=0; delay(j)=2;
    end
    if delay(j)>0
        delay(j)=delay(j)-1;
    else
        gate(j)=want(j);
    end
end
pole=double((gate>0)|((gate==0)&(i<0)));
ocv=700+120*soc; ib=(ocv-v)/.08;
y=[k*dt;ref;vg'*i/1000;v;ib;soc;i;double(gate>0);double(gate<0);v*(pole(1)-pole(2))];
idc=pole'*i;
i=i+dt/L*((pole-mean(pole))*v-vg-R*i);
soc=soc-dt*ib*ocv/720e6;
v=v+dt/C*(ib-idc);
end
