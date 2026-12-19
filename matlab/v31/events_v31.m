function E=events_v31(T,id,base)
% Command timestamps in ms. Measured channels have the same one-tick delay.
t=T.time*1000;
ll=[T.Va-T.Vb,T.Vb-T.Vc,T.Vc-T.Va];
rr=sqrt(movmean(ll.^2,[19999 0],1)); rr(1:19999,:)=NaN;
v=T.VLL;
events=[80 120 180]; X=zeros(3,12);
assert(all(T.PCC(1:80000)==1) && all(T.PCC(80001:end)==0),'PCC timing mismatch');
for j=1:3
    % Include first 40 ms of each event. 20 ms trailing RMS includes pre-event history.
    start=events(j)*1000+1; ix=start:start+39999;
    V=v(ix); W=rr(ix,:);
    late=find(abs(V-415)>20.75,1,'last');
    settle=0;
    if ~isempty(late), settle=late/1000; end
    if settle>35, settle=NaN; end
    X(j,:)=[id events(j) min(V) max(V) sum(V<373.5)/1000 sum(V>456.5)/1000 ...
        min(W,[],'all') max(W,[],'all') sum(any(W<373.5 | W>456.5,2))/1000 ...
        settle max(abs(T{ix,5:7}),[],'all') max(T.trip)];
end
E=array2table(X,'VariableNames',strsplit('caseID event_ms minMag_V maxMag_V low_ms high_ms minRMS_V maxRMS_V RMSoutside_ms settle5_ms peak_A trip'));
writetable(E,[base '_events.csv']);
save([base '_rms.mat'],'rr','t');
end
