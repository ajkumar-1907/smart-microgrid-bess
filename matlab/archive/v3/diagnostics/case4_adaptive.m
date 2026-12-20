function result=case4_adaptive(action)
% Use original V3. No modifications to the saved model or previous runs.
if nargin==0, action='single'; end
action=validatestring(action,{'single','compare','startup'});
m='G2_V3_Switching';
if ~bdIsLoaded(m)
    downloads=fullfile(getenv('USERPROFILE'),'Downloads');
    f=fullfile(downloads,'Microgrid_V3','Microgrid_V3',[m '.slx']);
    if ~isfile(f)
        [name,folder]=uigetfile([m '.slx'],'Select original V3 model',downloads);
        assert(~isequal(name,0),'No model selected.');
        f=fullfile(folder,name);
    end
else
    f=get_param(m,'FileName');
end
root=fileparts(f);
assert(isfile(fullfile(root,'g2v3_lib.slx')),'Original g2v3_lib.slx must be alongside the model.');
old=pwd; done=onCleanup(@()cd(old)); cd(root);
load_system(m);
fprintf('Original model: %s\n',f);
if strcmp(get_param(m,'Dirty'),'on'), fprintf('Using unsaved in-memory settings. No save requested.\n'); end
result=struct;
if ~isfolder('outputs'), mkdir('outputs'); end
folder=tempname(fullfile(root,'outputs'));
mkdir(folder); fprintf('Diagnostic folder: %s\n',folder);
result.folder=folder;
names=strsplit('time Va Vb Vc I1a I1b I1c Ia Ib Ic Vdc Ibat SOC VLL Hz P Q Pref Qref PCC DG EV PV trip AH BH CH AL BL CL island fault');
steps=[1e-6 5e-7]; tol=[1e-4 2e-5];
for k=1:2
    fprintf('ode15s pass %d, max step %.2f us. Controller stays at 1 us.\n',k,steps(k)*1e6);
    in=Simulink.SimulationInput(m);
    in=in.setBlockParameter([m '/Case'],'Value','4');
    in=in.setModelParameter('SolverType','Variable-step','Solver','ode15s',...
        'MaxStep',num2str(steps(k),16),'RelTol',num2str(tol(k),16),...
        'AbsTol','auto','StopTime','0.239999');
    in=in.setModelParameter('ZeroCrossAlgorithm','Adaptive');
    if k==1
        fprintf('Checking first 5 ms before full transfer...\n');
        test=in.setModelParameter('StopTime','0.004999');
        startOut=sim(test);
        B=squeeze(startOut.trace.Data);
        if size(B,1)==32, B=B.'; end
        save(fullfile(folder,'startup.mat'),'B');
        assert(isequal(size(B),[5000 32]) && all(isfinite(B),'all') && all(B(:,24)==0) ...
            && B(end,14)>350 && B(end,14)<480 && all(B(:,11)>600 & B(:,11)<870),'Startup check failed.');
        fprintf('Startup passed. Final bus magnitude %.2f V, DC %.2f V.\n',B(end,14),B(end,11));
        if strcmp(action,'startup'), return; end
    end
    fprintf('Running full transfer with adaptive zero crossings...\n');
    out=sim(in);
    A=squeeze(out.trace.Data); if size(A,1)==32, A=A.'; end
    assert(size(A,2)==32,'Unexpected log width.');
    T=array2table(A,'VariableNames',names);
    prefix=fullfile(folder,sprintf('pass%d',k)); save([prefix '.mat'],'T');
    assert(height(T)==240000 && max(abs(T.time-out.trace.Time(:)))<1e-9 && ...
        max(abs(diff(T.time)-1e-6))<1e-10,'Sample clock mismatch. Raw MAT retained.');
    r=audit(T); result.pass(k)=r;
    save(fullfile(folder,'summary.mat'),'result');
    if ~r.valid
        warning('Do not use this run for performance claims. See diagnostic times.'); return
    end
    f=figure('Color','w','Position',[40 40 1100 820]); theme(f,'light');
    tiledlayout(4,1);
    data={T.VLL,T.Vdc,[T.I1a T.I1b T.I1c],[T.fault T.DG T.trip]};
    labels={'Bus magnitude (V)','DC (V)','Bridge (A)','Commands'};
    for j=1:4
        nexttile; plot(T.time*1000,data{j}); grid on; xlim([130 220]); ylabel(labels{j});
        if j==4, legend('Gate block','DG','Trip'); end
        xline(140,'--'); xline(180,'--');
    end
    xlabel('Time (ms)'); exportgraphics(f,[prefix '.png'],'Resolution',300,'BackgroundColor','white');
    if strcmp(action,'single'), return; end
end
x=result.pass(1); y=result.pass(2);
fprintf('Absolute changes on refinement: final Vab RMS %.5g V, peak current %.5g A, peak DC %.5g V\n',...
    abs(x.rms-y.rms),abs(x.peakI-y.peakI),abs(x.peakDC-y.peakDC));
save(fullfile(folder,'summary.mat'),'result');
end
function r=audit(T)
ip=max(abs([T.I1a T.I1b T.I1c]),[],2);
% Broad diagnostic flags only. These are not relay settings.
bad=~all(isfinite(T{:,:}),2) | T.SOC<0 | T.SOC>1 | T.Vdc<0 | T.Vdc>1200 | ip>1000 | T.VLL>1000;
blocked=any(T{:,25:30}~=0,2) & T.fault>0;
r.block=first(T,T.fault>0,'Gate block');
r.dg=first(T,T.DG>0,'DG command');
r.trip=first(T,T.trip>0,'Protection latch');
r.bad=first(T,bad,'First diagnostic bound exceeded');
r.valid=~any(bad | blocked | T.trip>0) && abs(r.dg-180)<1e-5 && abs(r.block-140)<1e-5;
r.rms=NaN; r.peakI=NaN; r.peakDC=NaN;
if any(blocked), fprintf('Gate active during fault.\n'); end
if ~r.valid, fprintf('Post-transfer measurements withheld.\n'); return; end
ix=T.time>=.20-1e-10; r.rms=sqrt(mean((T.Va(ix)-T.Vb(ix)).^2));
r.peakI=max(ip); r.peakDC=max(T.Vdc);
fprintf('200-240 ms Vab RMS %.3f V, full-run peak current %.3f A, peak DC %.3f V\n',r.rms,r.peakI,r.peakDC);
if abs(r.rms-415)>20.75, warning('Final RMS outside provisional 5 percent band.'); end
end
function t=first(T,mask,label)
i=find(mask,1); t=NaN;
if isempty(i), fprintf('%s: none\n',label); return; end
t=T.time(i)*1000; fprintf('%s: %.6f ms\n',label,t);
if contains(label,'bound')
    disp(T(max(1,i-2):min(height(T),i+1),{'time','VLL','Vdc','I1a','I1b','I1c','SOC','DG','trip'}));
end
end
