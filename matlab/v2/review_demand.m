function review_demand
% Postprocess original MATs. Preserve all source results.
root=fileparts(mfilename('fullpath'));
dest=fullfile(root,'reviewed');
if ~isfolder(dest), mkdir(dest); end
for k=1:4
    s=load(fullfile(root,'outputs',sprintf('case_%d.mat',k)),'T');
    T=s.T; dt=1e-4; t=T.time_s;
    slip=.6*double(k==2);
    off=double(t>=10 & k~=4).*(25+360*slip*(t-10));
    % Stored angle used current offset and a full-time slip compensation.
    % Reference the measured sample to the previous actual grid angle.
    phase=T.phase_deg+off-[0;off(1:end-1)]-360*slip*dt;
    phase=mod(phase+180,360)-180;
    z=.045*433^2/315000*exp(1i*atan(5))+.0001;
    I=abs((433-T.VLL.*exp(1i*phase*pi/180))/z).*[0;T.PCC(1:end-1)];
    T.reviewed_primary=433*I/1000;
    T.reviewed_secondary=T.VLL.*I/1000;
    T.Hz_mean20ms=movmean(T.Hz,[199 0],'includenan','Endpoints','fill');
    fprintf('Case %d: %.6f -> %.6f kVA\n',k,max(T.primary_kVA),max(T.reviewed_primary));
    assert(max(T.reviewed_primary)<210 && max(T.reviewed_secondary)<210);
    writetable(T,fullfile(dest,sprintf('case_%d.csv',k)));
end
end
