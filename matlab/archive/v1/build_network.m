function build_network(root,T,D,p)
% Build a balanced abc Simscape network with separate physical branches.
% Use the MATLAB supervisor's setpoints. Bus voltages are solved by KCL.
old=pwd; restore=onCleanup(@()cd(old)); cd(root);
load_system('simulink'); load_system('nesl_utility');
mdl='G2_Microgrid_415'; lib='mg415_lib';
assert(~bdIsLoaded(mdl) && ~bdIsLoaded(lib),'Close the generated model and library before rebuilding.');
if isfile([mdl '.slx'])
    error('Generated model already exists. Rename it before rebuilding to preserve your edits.');
end
if ~isfile([lib '.slx']), sscbuild('mg415'); end
load_system(lib); new_system(mdl);
set_param(mdl,'Solver','ode23t','SolverType','Variable-step','MaxStep','0.00025',...
    'StopTime',num2str(T.time_s(end),16),'RelTol','1e-6','ReturnWorkspaceOutputs','on');
t=T.time_s;
wave=sqrt(2/3)*p.V*exp(1i*(2*pi*p.f*t+[0 -2*pi/3 2*pi/3]));
emf={real(wave.*exp(1i*D(:,10))),real(wave.*complex(D(:,11),D(:,12))),...
    real(wave),zeros(numel(t),3),zeros(numel(t),3)};
names={'Grid transformer PCC','BESS PCS','Diesel transfer','Office and EV','Rooftop PV'};
ws=get_param(mdl,'ModelWorkspace');
for k=1:5
    j=2*k-1;
    Y=D(:,j:j+1); if k==5, Y(:,2)=0; end
    var=sprintf('cmd%d',k);
    assignin(ws,var,[t Y emf{k}]);
    y=45+140*(k-1);
    src=add_block('simulink/Sources/From Workspace',[mdl '/Command ' num2str(k)],...
        'VariableName',var,'Interpolate','off', ...
        'OutputAfterFinalValue','Holding final value', ...
        'SampleTime',num2str(p.dt,17),'Position',[25 y 150 y+34]);
    cv=add_block(utility('Simulink-PS Converter'),[mdl '/Input ' num2str(k)],...
        'Position',[195 y 230 y+34]);
    br=add_block([lib '/Branch'],[mdl '/' names{k}],'Position',[295 y-15 465 y+74]);
    a=get_param(src,'PortHandles'); b=get_param(cv,'PortHandles'); c=get_param(br,'PortHandles');
    link(mdl,a.Outport,b.Inport); link(mdl,b.RConn,c.LConn);
    assert(numel(c.RConn)==3,'Check Branch port orientation');
    if k==1
        bus=c.RConn;
    else
        for m=1:3, link(mdl,bus(m),c.RConn(m)); end
    end
end
meter=add_block([lib '/Meter'],[mdl '/Bus voltage'],'Position',[670 275 780 385]);
probe=get_param(meter,'PortHandles');
for m=1:3, link(mdl,bus(m),probe.LConn(m)); end
solver=add_block(utility('Solver Configuration'),[mdl '/Solver'],'Position',[590 30 645 78]);
sc=get_param(solver,'PortHandles'); sp=[sc.LConn sc.RConn]; link(mdl,bus(1),sp(1));
cv=add_block(utility('PS-Simulink Converter'),[mdl '/Measured volts'],'Position',[815 310 855 350]);
b=get_param(cv,'PortHandles'); link(mdl,probe.RConn,b.LConn);
sink=add_block('simulink/Sinks/To Workspace',[mdl '/Bus abc'],'VariableName','busABC',...
    'SaveFormat','Timeseries','Position',[925 306 1030 352]);
a=get_param(sink,'PortHandles'); link(mdl,b.Outport,a.Inport);
scope=add_block('simulink/Sinks/Scope',[mdl '/Scope'],'Position',[940 410 990 460]);
a=get_param(scope,'PortHandles'); link(mdl,b.Outport,a.Inport);
set_param(mdl,'SimulationCommand','update');
save_system(mdl,fullfile(root,[mdl '.slx']));
R=sim(mdl); v=R.get('busABC');
abc=squeeze(v.Data); if size(abc,2)~=3, abc=abc.'; end
assert(size(abc,2)==3 && size(abc,1)==numel(v.Time));
% Positive sequence instantaneous magnitude, RMS line-to-line equivalent.
Vll=sqrt(sum(abc.^2,2));
% Compare away from sample boundaries, avoiding solver left limits.
ix=floor(v.Time/p.dt+1e-8)+1;
keep=ix>=1 & ix<=height(T) & mod(v.Time,p.dt)>.00005 & mod(v.Time,p.dt)<.00095;
assert(nnz(keep)>100,'Insufficient interior samples');
err=max(abs(Vll(keep)-T.voltage_V(ix(keep))));
fprintf('Max abc versus envelope difference %.6g V\n',err);
save(fullfile(root,'results','physical_resync.mat'),'abc','Vll','v','err');
assert(err<.1,'ABC verification failed. Check phase order and converter input dimensions.');
open_system(mdl);
end

function link(mdl,x,y)
add_line(mdl,x,y,'autorouting','on');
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
