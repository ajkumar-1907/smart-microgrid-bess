function R=run_v31(mode,folder)
% 9 short startup, 1 P/Q, 2 island, 3 cloud, 4 fault and DG, 0 all full cases
if nargin==0, mode=9; end
assert(isscalar(mode) && ismember(mode,[0:4 9 12 22 32]));
root=fileparts(mfilename('fullpath')); old=pwd; done=onCleanup(@()cd(old)); cd(root);
if ~isfolder('outputs'), mkdir('outputs'); end
if nargin<2, folder=tempname(fullfile(root,'outputs')); end
if ~isfolder(folder), mkdir(folder); end
fprintf('V3.1 results: %s\n',folder);
m=build_v31(); ids=mode; if mode==0, ids=1:4; end
R=cell(size(ids));
for j=1:numel(ids)
    id=ids(j); k=id; N=240000;
    if id==9, k=2; N=5000; end
    fprintf('Running case %d, %d samples\n',id,N);
    in=Simulink.SimulationInput(m);
    in=in.setBlockParameter([m '/Case'],'Value',num2str(k));
    in=in.setModelParameter('StopTime',sprintf('%.6f',(N-1)*1e-6));
    in=in.setModelParameter('SolverType','Variable-step','Solver','ode15s','MaxStep','1e-6','RelTol','1e-4','ZeroCrossAlgorithm','Adaptive');
    out=sim(in); A=squeeze(out.trace.Data);
    if size(A,1)==32, A=A.'; end
    assert(isequal(size(A),[N 32]) && all(isfinite(A),'all'),'Invalid log shape or values');
    names=strsplit('time Va Vb Vc I1a I1b I1c Ia Ib Ic Vdc Ibat SOC VLL Hz P Q Pref Qref PCC DG EV PV trip AH BH CH AL BL CL island fault');
    T=array2table(A,'VariableNames',names); base=fullfile(folder,sprintf('case_%d',id));
    save([base '.mat'],'T');
    assert(max(abs(T.time-(0:N-1)'*1e-6))<1e-9,'Controller rate mismatch');
    assert(max(abs(T.time-out.trace.Time(:)))<1e-9,'Physical time mismatch');
    assert(all(T.SOC>=0 & T.SOC<=1 & T.Vdc>=0 & T.Vdc<=1200 & T.VLL<1000) && max(abs(A(:,5:7)),[],'all')<1000,'Diagnostic bound exceeded. Raw log saved.');
    H=A(:,25:27); L=A(:,28:30);
    assert(~any(H.*L,'all'),'Gate overlap');
    for d=1:2
        assert(~any(H(1:end-d,:).*L(1+d:end,:)+L(1:end-d,:).*H(1+d:end,:),'all'),'Insufficient dead time');
    end
    fprintf('Peak converter current %.2f A, DC range %.1f to %.1f V, trip %d\n',max(abs(A(:,5:7)),[],'all'),min(T.Vdc),max(T.Vdc),max(T.trip));
    if any(T.trip), warning('Latched protection trip. Review waveforms before using results.'); end
    if id==9
        assert(~any(T.trip));
        assert(any(H,'all') && any(L,'all') && T.VLL(end)>350 && T.VLL(end)<480 && T.Vdc(end)>600 && T.Vdc(end)<870,'Check rails and feedback ordering');
        R{j}=T(end,:); disp(R{j}); continue
    end
    ranges=[40000 80000;120000 160000;200000 240000];
    if mod(id,10)==2, ranges=[40000 80000;140000 180000;200000 240000]; end
    if id==4, ranges=[40000 80000;100000 140000;200000 240000]; end
    B=zeros(3,10); spectrum=zeros(50,3);
    for r=1:3
        ix=(ranges(r,1)+1):ranges(r,2);
        % One-sample feedback delay. Shift analysis one tick earlier at switching boundaries.
        I=T.Ia(ix); F=abs(fft(I))*sqrt(2)/numel(I);
        spectrum(:,r)=F(3:2:101);
        thd=NaN;
        if F(3)>1, thd=100*norm(F(5:2:101))/F(3); end
        ll=T.Va(ix)-T.Vb(ix);
        B(r,:)=[T.time(ix(1)) mean(T.Pref(ix)) mean(T.P(ix)) mean(T.Qref(ix)) mean(T.Q(ix)) ...
            sqrt(mean(ll.^2)) mean(T.Vdc(ix)) sqrt(mean(I.^2)) thd max(T.trip(ix))];
    end
    M=array2table(B,'VariableNames',strsplit('start_s Pref_kW P_kW Qref_kvar Q_kvar Vab_RMS Vdc Ia_RMS THD_2_50_pct trip'));
    R{j}=M; disp(M); writetable(M,[base '_metrics.csv']);
    writematrix([(1:50)' spectrum],[base '_harmonics.csv']);
    if id==1 && (any(abs(B(:,2)-B(:,3))>3) || any(abs(B(:,4)-B(:,5))>3))
        warning('P or Q error exceeds provisional 3 kW / kvar target.');
    elseif mod(id,10)==2 && any(abs(B(2:3,6)-415)>20.75)
        warning('Island RMS outside provisional 5 percent target.');
    end
    if id==4 && any(A(140001:end,25:30),'all'), error('Fault gate block failed'); end
    if mod(id,10)==2
        E=events_v31(T,id,base);
        disp(E);
    end
    if id==4
        assert(~any(T.trip) && T.DG(180001)==1 && T.fault(140001)==1 && abs(B(3,6)-415)<20.75,'Check DG transfer');
    end
    drawV3(A,spectrum,base,id)
end
if numel(ids)==1, R=R{1}; end
end
function drawV3(A,F,base,id)
f=figure('Color','w','Position',[40 40 1320 910]); theme(f,'light');
tiledlayout(4,2,'TileSpacing','compact'); t=1000*A(:,1);
sgtitle(sprintf('G+2 microgrid   |   V3.1 switching study   |   Case %d',id));
sets={[16 18],[17 19],14,11,8:10,[20 21 24],[25 28]};
units={'P / target (kW)','Q / target (kvar)','Bus magnitude (V)','DC link (V)','Grid-side current (A)','PCC / DG / trip','A upper / lower'};
for k=1:7
    nexttile; ix=1:10:size(A,1);
    if k==5, ix=120001:140000; elseif k==7, ix=121001:121400; end
    plot(t(ix),A(ix,sets{k})); grid on; ylabel(units{k}); xlabel('Time (ms)');
end
nexttile; bar(2:50,F(2:end,:)); grid on; ylabel('Phase A (A RMS)'); xlabel('Harmonic order'); legend('Window 1','Window 2','Window 3');
exportgraphics(f,[base '.png'],'Resolution',300,'BackgroundColor','white');
exportgraphics(f,[base '.pdf'],'ContentType','image','Resolution',300,'BackgroundColor','white');
savefig(f,[base '.fig']);
end
