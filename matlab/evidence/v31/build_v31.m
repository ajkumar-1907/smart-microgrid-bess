function m=build_v31()
root=fileparts(mfilename('fullpath')); old=pwd; done=onCleanup(@()cd(old)); cd(root);
m='G2_V31_Switching'; lib='g2v31_lib';
load_system('simulink'); load_system('nesl_utility');
if ~isfile([lib '.slx']), sscbuild('g2v31'); end
load_system(lib);
if isfile([m '.slx']), open_system(m); return; end
assert(~bdIsLoaded(m),'Close the unfinished V31 diagram before rebuilding.');
new_system(m);
set_param(m,'SolverType','Variable-step','Solver','ode15s','MaxStep','1e-6','RelTol','1e-4','ZeroCrossAlgorithm','Adaptive',...
    'StopTime','0.239999','ReturnWorkspaceOutputs','on');
A=@(type,n,pos)add_block(type,[m '/' n],'Position',pos);
F=@(type,n,pos)A([lib '/' type],n,pos);
C=@(type,n,pos)A(utility(type),n,pos);
W=@(s,d)add_line(m,s,d,'autorouting','on');
H=@(b)get_param(b,'PortHandles');
% Feedback vector [vabc iL1abc iL2abc Vdc Ib SOC].
mux=A('simulink/Signal Routing/Mux','Sensors',[55 420 62 565]);
set_param(mux,'Inputs','3');
d=A('simulink/Discrete/Unit Delay','Sample',[95 462 160 502]);
set_param(d,'SampleTime','1e-6','InitialCondition','[345;-172.5;-172.5;0;0;0;0;0;0;760;0;0.5]');
sel=A('simulink/Sources/Constant','Case',[123 552 168 582]);
set_param(sel,'SampleTime','1e-6','Value','2');
A('simulink/User-Defined Functions/MATLAB Function','PLL dq PWM',[205 455 350 600]);
rt=sfroot; chart=rt.find('-isa','Stateflow.EMChart','Path',[m '/PLL dq PWM']);
chart.Script=fileread('control_v31.m');
vec=A('simulink/Math Operations/Reshape','Vector',[375 505 435 540]);
set_param(vec,'OutputDimensionality','1-D array');
dem=A('simulink/Signal Routing/Demux','Drive',[465 38 472 1238]);
set_param(dem,'Outputs','[3 1 5 5 5 5 1 1 1 1 1 1 32]');
W('Sensors/1','Sample/1'); W('Sample/1','PLL dq PWM/1'); W('Case/1','PLL dq PWM/2');
W('PLL dq PWM/1','Vector/1'); W('Vector/1','Drive/1');
hd=H(dem); cmds=zeros(1,12);
for k=1:12
    y=70+92*(k-1);
    h=H(C('Simulink-PS Converter',sprintf('PS%d',k),[510 y 550 y+22]));
    W(hd.Outport(k),h.Inport); cmds(k)=h.RConn;
end
src=H(F('Utility','Utility 11kV',[620 35 740 125]));
tx=H(F('Transformer','315 kVA 11kV to 433V',[810 35 970 125]));
p=H(F('PCC','PCC',[1170 35 1300 140]));
W(cmds(1),src.LConn); left=attach(m,cmds(2),p.LConn,4);
bus=p.RConn;
for k=1:3
    W(src.RConn(k),tx.LConn(k)); W(tx.RConn(k),left(k));
end
names={'320 kVA diesel','Office and critical','EV DLM','PV inverter'};
for k=1:4
    y=186+(k-1)*95;
    h=H(F('Branch',names{k},[1130 y 1300 y+65]));
    W(cmds(k+2),h.LConn);
    for j=1:3, W(bus(j),h.RConn(j)); end
end
bat=H(F('Battery','200 kWh BESS',[645 590 770 668]));
cap=H(F('DCLink','5 mF DC link',[835 587 949 670]));
rails=bat.RConn;
for k=1:2, W(rails(k),cap.LConn(k)); end
filter=H(F('LCL','Damped LCL and probes',[1140 792 1300 990]));
for j=1:3
    y=720+(j-1)*158;
    high=H(F('IGBT',sprintf('Q%d high',j),[680 y 788 y+48]));
    low=H(F('IGBT',sprintf('Q%d low',j+3),[920 y 1028 y+48]));
    dh=H(F('Diode',sprintf('D%d',j),[680 y+78 788 y+118]));
    dl=H(F('Diode',sprintf('D%d',j+3),[920 y+78 1028 y+118]));
    hp=attach(m,cmds(6+j),high.LConn,2);
    lp=attach(m,cmds(9+j),low.LConn,2);
    W(rails(1),hp); W(rails(1),dh.LConn);
    W(rails(2),low.RConn); W(rails(2),dl.RConn);
    mid=high.RConn;
    W(mid,lp); W(mid,dh.RConn); W(mid,dl.LConn); W(mid,filter.LConn(j));
end
meter=H(F('Meter','Bus probe',[1500 230 1610 320]));
for j=1:3, W(bus(j),meter.LConn(j)); end
sv=H(C('Solver Configuration','Solver',[1500 60 1570 116]));
ports=[sv.LConn sv.RConn]; W(bus(1),ports(1));
hm=H(mux);
for j=1:3
    y=220+330*(j-1);
    h=H(C('PS-Simulink Converter',sprintf('Sense%d',j),[1680 y 1720 y+26]));
    if j==1
        W(meter.RConn,h.LConn);
    elseif j==2
        ac=attach(m,h.LConn,filter.RConn,4);
        for k=1:3, W(bus(k),ac(k)); end
    else
        W(bat.LConn,h.LConn);
    end
    W(h.Outport,hm.Inport(j));
end
sink=A('simulink/Sinks/To Workspace','Study',[650 1220 780 1260]);
set_param(sink,'VariableName','trace','SaveFormat','Timeseries','MaxDataPoints','inf');
W('Drive/13','Study/1');
A('simulink/Sinks/Scope','Bus scope',[1790 160 1850 212]); W('Sense1/1','Bus scope/1');
open_system(m);
set_param(m,'SimulationCommand','update');
save_system(m,fullfile(root,[m '.slx']));
end
function rest=attach(m,signal,ports,expected)
order=[expected setdiff(1:numel(ports),expected)];
for j=order
    try
        add_line(m,signal,ports(j),'autorouting','on');
        rest=ports; rest(j)=[]; return
    catch problem
        last=problem;
    end
end
rethrow(last)
end
function path=utility(label)
% Resolve library blocks even when their display names contain line breaks.
paths=find_system('nesl_utility','SearchDepth',1,'Type','Block');
labels=get_param(paths,'Name');
labels=regexprep(string(labels),'[^A-Za-z0-9]','');
idx=find(strcmpi(labels,regexprep(label,'[^A-Za-z0-9]','')),1);
assert(~isempty(idx),'Cannot locate %s in nesl_utility',label);
path=paths{idx};
end
