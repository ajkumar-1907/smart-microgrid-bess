function C=refine_v31(ids)
% Two-resolution sensitivity check. Run from Downloads or the V3.1 project.
% No edits to the model. A fresh output directory is used on every call.
if nargin==0, ids=[32 4]; end
assert(isrow(ids) && all(ismember(ids,[32 4 1 2 3 12 22])) && numel(unique(ids))==numel(ids));
m='G2_V31_Switching';
if bdIsLoaded(m)
    root=fileparts(get_param(m,'FileName'));
else
    root=fullfile(getenv('USERPROFILE'),'Downloads','Microgrid_V31','Microgrid_V31');
    if ~isfile(fullfile(root,[m '.slx']))
        [file,root]=uigetfile([m '.slx'],'Select the existing V3.1 model');
        assert(~isequal(file,0),'No model selected');
    end
end
assert(isfile(fullfile(root,'g2v31_lib.slx')) && isfile(fullfile(root,[m '.slx'])),'Check V3.1 folder');
old=pwd; cleanup=onCleanup(@()cd(old)); cd(root);
load_system(m);
if strcmp(get_param(m,'Dirty'),'on'), warning('Using currently open model including unsaved changes.'); end
if ~isfolder('outputs'), mkdir('outputs'); end
folder=tempname(fullfile(root,'outputs')); mkdir(folder);
fprintf('Refinement results: %s\n',folder);
step=[1e-6 5e-7]; tol=[1e-4 2e-5]; C=table();
for id=ids
    for k=1:2
        fprintf('Case %d pass %d | MaxStep %.2f us | RelTol %.2g\n',id,k,step(k)*1e6,tol(k));
        in=Simulink.SimulationInput(m);
        in=in.setBlockParameter([m '/Case'],'Value',num2str(id));
        in=in.setModelParameter('SolverType','Variable-step','Solver','ode15s',...
            'MaxStep',num2str(step(k),16),'RelTol',num2str(tol(k),16),...
            'ZeroCrossAlgorithm','Adaptive','StopTime','0.239999');
        out=sim(in); A=squeeze(out.trace.Data);
        if size(A,1)==32, A=A.'; end
        base=fullfile(folder,sprintf('id%d_pass%d',id,k));
        assert(isequal(size(A),[240000 32]),'Unexpected trace dimensions');
        names=strsplit('time Va Vb Vc I1a I1b I1c Ia Ib Ic Vdc Ibat SOC VLL Hz P Q Pref Qref PCC DG EV PV trip AH BH CH AL BL CL island fault');
        T=array2table(A,'VariableNames',names); save([base '.mat'],'T');
        assert(all(isfinite(A),'all') && max(abs(T.time-(0:239999)'*1e-6))<1e-9 && ...
            max(abs(T.time-out.trace.Time(:)))<1e-9,'Invalid values or time base');
        assert(all(T.SOC>=0 & T.SOC<=1 & T.Vdc>0 & T.Vdc<1200 & T.VLL<1000) && ...
            max(abs(A(:,5:7)),[],'all')<1000 && ~any(T.trip),'Trip or diagnostic limit. MAT retained.');
        for d=0:2
            assert(~any(A(1:end-d,25:27).*A(1+d:end,28:30)+A(1:end-d,28:30).*A(1+d:end,25:27),'all'),'Gate overlap or dead time error');
        end
        if id==4
            assert(isequal(T.fault>0,(0:239999)'>=140000) && isequal(T.DG>0,(0:239999)'>=180000) && ...
                ~any(A(140001:end,25:30),'all'),'Transfer timing or gate blocking error');
        end
        if mod(id,10)==2, events_v31(T,id,base); end
        ix=200001:240000;
        v=sqrt(mean((T.Va(ix)-T.Vb(ix)).^2));
        mag=T.VLL(80001:end);
        B(k,:)=[v max(abs(A(:,5:7)),[],'all') max(T.Vdc) min(mag) max(mag) ...
            nnz(mag<373.5)/1000 nnz(mag>456.5)/1000]; %#ok<AGROW>
        fprintf('Final Vab %.5f V, peak %.5f A, DC max %.5f V\n',B(k,1:3));
        if k==1, commands=A(:,[18:23 31:32]); else
            assert(isequal(commands(:,3:4),A(:,20:21)) && isequal(commands(:,7:8),A(:,31:32)),'Event timeline changed');
        end
    end
    label=["FinalAB_V";"PeakI_A";"PeakDC_V";"MinMag_V";"MaxMag_V";"Below90_ms";"Above110_ms"];
    rows=table(repmat(id,7,1),label,B(1,:)',B(2,:)',abs(B(2,:)-B(1,:))',...
        'VariableNames',{'CaseID','Metric','Base','Refined','AbsChange'});
    if isempty(C), C=rows; else, C=[C;rows]; end %#ok<AGROW>
    writetable(C,fullfile(folder,'refinement.csv')); disp(rows)
end
fprintf('Results saved in %s\n',folder);
end
