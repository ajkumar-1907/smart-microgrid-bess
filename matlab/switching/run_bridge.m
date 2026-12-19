function M=run_bridge(useSimulink)
% run_bridge(false) runs MATLAB alone. true builds and runs discrete Simulink.
if nargin==0, useSimulink=false; end
root=fileparts(mfilename('fullpath'));
orig=pwd; finish=onCleanup(@()cd(orig)); cd(root);
N=240000; tag='MATLAB';
if useSimulink
    tag='Simulink'; mdl='G2_Switching_PCS';
    assert(~bdIsLoaded(mdl),'Close G2_Switching_PCS first.');
    if ~isfile([mdl '.slx'])
        load_system('simulink'); new_system(mdl);
        set_param(mdl,'SolverType','Fixed-step','Solver','FixedStepDiscrete',...
            'FixedStep','1e-6','StopTime','0.239999','ReturnWorkspaceOutputs','on');
        add_block('simulink/Sources/Digital Clock',[mdl '/Clock'],'SampleTime','1e-6','Position',[35 85 85 125]);
        add_block('simulink/User-Defined Functions/MATLAB Function',[mdl '/Bridge'],'Position',[160 50 385 160]);
        rt=sfroot; chart=rt.find('-isa','Stateflow.EMChart','Path',[mdl '/Bridge']);
        chart.Script=fileread('pcs_step.m');
        add_block('simulink/Sinks/To Workspace',[mdl '/Log'],'VariableName','trace','SaveFormat','Timeseries','MaxDataPoints','inf','Position',[465 85 570 125]);
        add_line(mdl,'Clock/1','Bridge/1'); add_line(mdl,'Bridge/1','Log/1');
        save_system(mdl);
    end
    open_system(mdl); out=sim(mdl); A=squeeze(out.trace.Data);
    if size(A,1)==16, A=A.'; end
else
    A=zeros(N,16);
    for k=1:N, A(k,:)=pcs_step((k-1)*1e-6).'; end
end
assert(isequal(size(A),[N 16]) && all(isfinite(A),'all'));
assert(~any(A(:,10:12).*A(:,13:15),'all') && max(abs(sum(A(:,7:9),2)))<1e-5);
labels={'t_s','ref_kW','P_kW','Vdc_V','Ibat_A','soc','Ia','Ib','Ic','AH','BH','CH','AL','BL','CL','Vab_V'};
save([tag '_waves.mat'],'A','labels');
B=zeros(3,5);
for j=1:3
    X=A((j-1)*80000+(40001:80000),:); F=abs(fft(X(:,7)));
    B(j,:)=[X(1,2) mean(X(:,3)) mean(X(:,4)) sqrt(mean(X(:,7).^2)) 100*norm(F(5:2:101))/F(3)];
end
M=array2table(B,'VariableNames',{'ref_kW','mean_kW','dc_V','Ia_rms_A','THD_2_50_pct'});
writetable(M,[tag '_metrics.csv']); disp(M)
if isfile('metrics.csv')
    r=readmatrix('metrics.csv'); disp('Absolute differences from Python 1 us run'); disp(abs(B-r(1:3,2:6)));
end
f=figure('Color','w','Position',[60 60 1100 780]); theme(f,'light');
tiledlayout(4,1);
for j=1:4
    nexttile; sets={[2 3],4,7:9,[10 13]}; units={'Power (kW)','DC (V)','Phase (A)','A high / low'};
    plot(A(:,1),A(:,sets{j})); ylabel(units{j}); grid on
    if j==3, xlim([.12 .14]); elseif j==4, xlim([.121 .1214]); end
end
xlabel('Time (s)'); exportgraphics(f,[tag '_bridge.png'],'Resolution',300,'BackgroundColor','white');
end
