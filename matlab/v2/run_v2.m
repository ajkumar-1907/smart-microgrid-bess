function results=run_v2(mode)
% run_v2(1) recovery, 2 reject, 3 fault, 4 cloud. run_v2(0) for all.
if nargin<1, mode=1; end
assert(isscalar(mode) && ismember(mode,0:4));
root=fileparts(mfilename('fullpath')); orig=pwd; cleanup=onCleanup(@()cd(orig)); cd(root);
mdl='G2_V2_Feedback'; lib='g2feedback_lib';
if ~isfolder('outputs'), mkdir('outputs'); end
load_system('simulink'); load_system('nesl_utility');
if ~isfile([lib '.slx']), sscbuild('g2feedback'); end
load_system(lib);
if ~isfile([mdl '.slx'])
    assert(~bdIsLoaded(mdl),'Close the incomplete V2 model before rebuilding.');
    new_system(mdl); make(mdl,lib);
    set_param(mdl,'SimulationCommand','update');
    save_system(mdl,fullfile(root,[mdl '.slx']));
else
    load_system(mdl);
end
open_system(mdl);
idx=mode; if mode==0,idx=1:4;end
results=cell(1,numel(idx));
for j=1:numel(idx)
    k=idx(j);
    in=Simulink.SimulationInput(mdl);
    in=in.setBlockParameter([mdl '/Case'],'Value',num2str(k));
    out=sim(in);
    results{j}=report(out,k);
end
end

function make(m,l)
set_param(m,'SolverType','Variable-step','Solver','ode23t','MaxStep','0.0001',...
    'StopTime','17.9999','ReturnWorkspaceOutputs','on');
A=@(type,n,pos)add_block(type,[m '/' n],'Position',pos);
F=@(type,n,pos)A([l '/' type],n,pos);
C=@(type,n,pos)A(utility(type),n,pos);
W=@(s,d)add_line(m,s,d,'autorouting','on');
H=@(b)get_param(b,'PortHandles');
src=F('Utility','11 kV 50 Hz',[600 45 710 150]);
tx=F('Transformer','315 kVA 11kV to 433V',[775 45 930 150]);
pcc=F('PCC','PCC breaker',[1010 45 1125 160]);
hs=H(src); ht=H(tx); hp=H(pcc);
bus=hp.RConn;
ctrl=A('simulink/User-Defined Functions/MATLAB Function','Supervisor',[175 330 315 425]);
rt=sfroot; chart=rt.find('-isa','Stateflow.EMChart','Path',[m '/Supervisor']);
chart.Script=fileread('supervisor.m');
del=A('simulink/Discrete/Unit Delay','Voltage sample',[22 220 110 262]);
set_param(del,'InitialCondition','[0;0;0]','SampleTime','0.0001');
sel=A('simulink/Sources/Constant','Case',[35 390 90 420]);
set_param(sel,'Value','1','SampleTime','0.0001');
reshapeBlock=A('simulink/Math Operations/Reshape','Vector',[335 354 395 390]);
set_param(reshapeBlock,'OutputDimensionality','1-D array');
mux=A('simulink/Signal Routing/Demux','Commands',[425 55 432 913]);
set_param(mux,'Outputs','[3 1 5 5 5 5 5 16]');
W('Voltage sample/1','Supervisor/1'); W('Case/1','Supervisor/2');
W('Supervisor/1','Vector/1'); W('Vector/1','Commands/1');
names={'Grid forming PCS','320 kVA DG','Office and critical','EV charging','PV inverter'};
for k=1:7
    y=70+(k-1)*110;
    if k==2, y=185; end
    cv=C('Simulink-PS Converter',sprintf('Drive %d',k),[485 y 525 y+24]);
    h=H(cv); hM=H(mux); W(hM.Outport(k),h.Inport);
    if k==1
        W(h.RConn,hs.LConn);
    elseif k==2
        % Find the physical signal input by connection type.
        done=false;
        for ix=[4 1 2 3]
            try
                W(h.RConn,hp.LConn(ix)); done=true; break
            catch ME
                last=ME;
            end
        end
        if ~done,rethrow(last);end
        left=hp.LConn; left(ix)=[];
        for r=1:3
            W(hs.RConn(r),ht.LConn(r)); W(ht.RConn(r),left(r));
        end
    else
        b=F('Branch',names{k-2},[900 y-26 1125 y+50]);
        bH=H(b); W(h.RConn,bH.LConn);
        for r=1:3,W(bus(r),bH.RConn(r));end
    end
end
meter=F('Meter','Measured abc',[1280 330 1390 440]); hm=H(meter);
for r=1:3,W(bus(r),hm.LConn(r));end
sv=C('Solver Configuration','Solver',[1250 80 1310 128]); ss=H(sv);
ports=[ss.LConn ss.RConn]; W(bus(1),ports(1));
cv=C('PS-Simulink Converter','Voltage feedback',[1430 365 1470 395]); hv=H(cv);
W(hm.RConn,hv.LConn);
W('Voltage feedback/1','Voltage sample/1');
A('simulink/Sinks/Scope','Bus scope',[1530 400 1590 460]);
W('Voltage feedback/1','Bus scope/1');
sink=A('simulink/Sinks/To Workspace','Study log',[650 875 780 915]);
set_param(sink,'VariableName','study','SaveFormat','Timeseries');
W('Commands/8','Study log/1');
sink=A('simulink/Sinks/To Workspace','Waveform',[1530 290 1660 330]);
set_param(sink,'VariableName','waves','SaveFormat','Timeseries','SampleTime','0.0001');
W('Voltage feedback/1','Waveform/1');
end

function T=report(out,k)
s=out.get('study'); M=squeeze(s.Data); if size(M,2)~=16,M=M.';end
T=array2table(M,'VariableNames',{'time_s','VLL','Hz','phase_deg','P_kW','Q_kvar','SOC','DC_V','DC_A','PCC','PCS','DG','EV_nom','PV_nom','trip','dwell_s'});
T.Hz(T.VLL<10 | T.time_s<.001 | [false;abs(diff(T.VLL))>100])=NaN;
% Reconstruct transformer terminal power from measured bus and prior source.
% Use bus magnitude and relative phase, compensating the single sample delay.
z=.045*433^2/315000*exp(1i*atan(5))+.0001;
phase=T.phase_deg;
phase(abs(T.time_s-10)<1e-7 & k~=4)=phase(abs(T.time_s-10)<1e-7 & k~=4)+25-.6*double(k==2)*360e-4;
V=T.VLL.*exp(1i*phase*pi/180);
ig=[0;T.PCC(1:end-1)].*(433-V)/z;
T.primary_kVA=433*abs(ig)/1000;
T.secondary_kVA=T.VLL.*abs(ig)/1000;
stamp=fullfile('outputs',sprintf('case_%d',k));
writetable(T,[stamp '.csv']); waves=out.get('waves'); save([stamp '.mat'],'waves','T');
f=figure('Color','white'); theme(f,'light'); tiledlayout(5,1);
data={T.VLL,T.Hz,[T.P_kW T.Q_kvar],T.SOC*100,[T.PCC T.PCS T.DG]};
labs={'V line RMS','Bus Hz','PCS kW / kvar','SOC (%)','Source state'};
for j=1:5
    nexttile; plot(T.time_s,data{j},'LineWidth',1.3); grid on; ylabel(labs{j});
    if j==3,legend('Active','Reactive');end
    if j==5,legend('Grid','PCS','DG'); xlabel('Seconds');end
end
exportgraphics(f,[stamp '.png'],'BackgroundColor','white','Resolution',300);
assert(height(T)==180000 && max(abs(diff(T.time_s)-1e-4))<1e-8);
assert(all(T.PCC+T.PCS+T.DG<=1) && ~any(T.trip));
valid=T.time_s>0;
assert(max(T.primary_kVA(valid))<=210 && max(T.secondary_kVA(valid))<=210);
assert(all(T.SOC>=.2 & T.SOC<=.9));
assert(max(hypot(T.P_kW,T.Q_kvar))<110);
i=find(diff(T.PCC)>0,1);
if k==1
    assert(~isempty(i) && T.time_s(i+1)>10.24 && abs(T.phase_deg(i+1))<5);
    fprintf('PCC closed at %.4f s\n',T.time_s(i+1));
elseif k==2
    assert(isempty(i) && T.PCS(end)==1);
elseif k==3
    assert(T.DG(end)==1 && abs(sum(T.VLL(2:end)<1)*1e-4-3)<.001);
else
    assert(all(T.PCC) && min(T.PV_nom)<6);
end
fprintf('Case %d passed. Files in outputs.\n',k);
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
