function summary = run_microgrid(buildPhysical)
% RUN_MICROGRID  Delhi G+2 microgrid study. Run with no arguments for all cases.
% run_microgrid(false) runs the independent MATLAB solver only.
root=fileparts(mfilename('fullpath'));
if nargin==0
    buildPhysical=isfile(fullfile(root,'build_network.m')) && exist('sscbuild','file')~=0 && exist('new_system','file')~=0;
end
out=fullfile(root,'results');
if ~isfolder(out), mkdir(out); end
p=parameters();
cases=["grid","islanding","load_step","resync","battery_fault","low_soc","black_start","cloud","sync_block"];
scores=zeros(numel(cases),8);
for k=1:numel(cases)
    [T,D]=dispatch(cases(k),p);
    checkcase(T,cases(k),p);
    writetable(T,fullfile(out,cases(k)+".csv"));
    rendercase(T,cases(k),out);
    live=T.voltage_V>0;
    reclose=find(diff(T.PCC)>0,1);
    tr=NaN;
    if ~isempty(reclose), tr=T.time_s(reclose+1); end
    scores(k,:)=[min(T.voltage_V(live)),max(T.voltage_V),min(T.Hz(live)),max(T.Hz(live)),...
        max(hypot(T.PCS_kW,T.PCS_kvar)),sum(T.unserved_kW)*p.dt/3600,tr,T.SOC(end)];
    if cases(k)=="resync", ref=T; drive=D; end
end
summary=array2table(scores,'VariableNames',{'Vmin_live','Vmax','HzMin_live','HzMax_live','PCS_kVA_max','ENS_kWh','reclose_s','final_SOC'});
summary=addvars(summary,cases','Before',1,'NewVariableNames','Scenario');
disp(summary); writetable(summary,fullfile(out,'summary.csv'));
% Time-step refinement on islanded load change
A=dispatch("load_step",p); fine=p; fine.dt=p.dt/2; B=dispatch("load_step",fine);
assert(abs(min(A.Hz)-min(B.Hz))<0.02,'Frequency convergence check failed');
annual=fullfile(root,'annual_dispatch.csv');
if ~isfile(annual), annual=fullfile(root,'..','results','annual_dispatch.csv'); end
if isfile(annual)
    X=readtable(annual);
    b=X.S3_bess_kw;
    soc=p.start-cumsum((max(b,0)/p.eta+min(b,0)*p.eta)*.25/p.E);
    grid=max(0,X.load_kw+p.aux-X.pv_kw-b);
    err=[max(abs(soc-X.S3_soc)),max(abs(grid-X.S3_grid_kw))];
    fprintf('Annual reconstruction: %d intervals, SOC error %.6g, grid error %.6g kW\n',height(X),err);
    assert(height(X)==35040 && all(err<[.001 .003]),'Check annual CSV precision and parameters');
    writetable(table(soc,grid),fullfile(out,'annual_check.csv'));
else
    warning('Annual CSV absent. Skipping annual reconstruction.');
end
if buildPhysical
    build_network(root,ref,drive,p);
else
    fprintf('MATLAB scenarios only. Use run_microgrid(true) with Simscape installed.\n');
end
end

function p=parameters()
% Three-phase bases. All impedances referred to the LV bus.
p.V=415; p.f=50; p.S=100; p.dt=.001; p.stop=18;
p.hv=11000; p.lv=433; p.tx=315; p.limit=210; p.z=.045;
p.E=200; p.eta=.96; p.aux=1; p.start=.50; p.floor=.20; p.ceiling=.90;
p.P=100; p.K=110; p.dg=320; p.critical=40; p.pvDC=74.8; p.pvAC=60;
p.ev=94.03; p.dgDelay=3; p.hold=.25;
% Assumed transformer X/R=5. Upstream voltage regulated to nominal LV.
p.Ygrid=1/(p.z*(p.S/p.tx)*(p.lv/p.V)^2*exp(1i*atan(5)));
p.Ypcs=1/(.018+.055i); p.Ydg=1/((.025+.12i)*p.S/p.dg);
end

function [T,D]=dispatch(name,p)
% Complex RMS envelope in the grid reference frame. Positive P injects.
t=(0:p.dt:p.stop-p.dt)'; n=numel(t);
M=zeros(n,18); D=zeros(n,14); anglePCS=0; freq=p.f; mag=1; pfilt=0; qfilt=0; lastBus=1;
soc=p.start; if name=="low_soc", soc=p.floor+.00015; end
closed=name~="black_start"; lock=0; failAt=Inf; restored=false;
for k=1:n
    s=t(k);
    if name~="grid" && name~="cloud" && s>=2 && ~restored, closed=false; end
    fault=name=="battery_fault" && s>=6;
    canForm=~fault && soc>p.floor+1e-10 && (name~="black_start" || s>=1);
    if ~closed && ~canForm && name~="black_start", failAt=min(failAt,s); end
    dg=~closed && s>=failAt+p.dgDelay;
    forming=~closed && canForm && ~dg;
    returning=(name=="resync" || name=="sync_block") && s>=10 && forming;
    gridAngle=0;
    if returning, gridAngle=deg2rad(25); end
    if restored, gridAngle=deg2rad(25); end
    if name=="sync_block" && returning, gridAngle=gridAngle+2*pi*.6*(s-10); end
    % Break-before-make. Synchronism uses the previous measured live bus.
    if returning
        delta=angle(lastBus*exp(-1i*gridAngle));
        ok=abs(delta)<deg2rad(5) && abs(abs(lastBus)-1)<.03 && ...
            abs(freq-p.f-.6*(name=="sync_block"))<.10;
        if ok, lock=lock+p.dt; else, lock=0; end
        if lock>=p.hold
            closed=true; restored=true; forming=false;
        end
    end
    % Office and EV demand are nominal constant-impedance loads. EVs shed in island.
    critical=p.critical+p.aux+20*(name=="load_step" && s>=5 && s<9);
    office=critical+closed*108.508;
    q=critical*.3287;
    if closed, q=80.127; end
    pv=closed*min(p.pvAC,p.pvDC*.74);
    if name=="cloud" && s>=5 && s<11, pv=.1*pv; end
    ev=0;
    if closed
        % Exact nominal kVA inequality for PF=.99 EVs, before network losses.
        a=office-pv; r=tan(acos(.99)); u=a+q*r;
        ev=min(p.ev,max(0,(-u+sqrt(max(0,u^2+(1+r^2)*(p.limit^2-a^2-q^2))))/(1+r^2)));
    end
    load=office+ev; q=q+ev*tan(acos(.99));
    Yload=(load-1i*q)/p.S; Ypv=-pv/p.S;
    Yg=closed*p.Ygrid; Yb=forming*p.Ypcs; Yd=dg*p.Ydg;
    eg=exp(1i*gridAngle); eb=mag*exp(1i*anglePCS);
    V=(Yg*eg+Yb*eb+Yd)/(Yload+Ypv+Yg+Yb+Yd);
    Sb=p.S*V*conj(Yb*(eb-V)); Sg=p.S*V*conj(Yg*(eg-V));
    Sd=p.S*V*conj(Yd*(1-V)); delivered=load*abs(V)^2; solar=pv*abs(V)^2;
    resid=real(Sg+Sb+Sd)+solar-delivered;
    hz=p.f; phase=angle(V*conj(eg))*180/pi;
    if forming
        % Filtered P-f and Q-V droop with secondary recovery and sync trim.
        trim=0;
        if returning, trim=max(-.25,min(.25,-phase/150)); end
        hz=freq;
        freq=freq+p.dt/.06*(p.f+trim-.012*(real(Sb)-pfilt)-freq);
        mag=mag+p.dt/.05*(1+.8*(1-abs(V))-.002*(imag(Sb)-qfilt)-mag);
        pfilt=pfilt+p.dt/.4*(real(Sb)-pfilt);
        qfilt=qfilt+p.dt/.4*(imag(Sb)-qfilt);
        anglePCS=anglePCS+2*pi*(freq-p.f)*p.dt;
    elseif abs(V)<1e-8
        hz=NaN; phase=NaN;
    end
    lastBus=V;
    soc=soc-p.dt/3600/p.E*(max(real(Sb),0)/p.eta+min(real(Sb),0)*p.eta);
    % Stop at the next sample after the floor crossing (bounded by one step).
    ens=critical*(abs(V)<1e-8);
    M(k,:)=[s closed dg forming abs(V)*p.V hz phase real(Sg) imag(Sg) real(Sb) imag(Sb) ...
        real(Sd) delivered solar soc ens resid ev*abs(V)^2];
    D(k,1:10)=[real(Yg) imag(Yg) real(Yb) imag(Yb) real(Yd) imag(Yd) real(Yload) imag(Yload) Ypv gridAngle];
    D(k,11:14)=[real(eb) imag(eb) real(V) imag(V)];
end
T=array2table(M,'VariableNames',{'time_s','PCC','DG','forming','voltage_V','Hz','phase_deg','grid_kW','grid_kvar',...
    'PCS_kW','PCS_kvar','DG_kW','load_kW','PV_kW','SOC','unserved_kW','balance_kW','EV_kW'});
end

function checkcase(T,name,p)
assert(all(isfinite(T.voltage_V)) && max(abs(T.balance_kW))<1e-8);
assert(~any(T.PCC+T.DG+T.forming>1));
assert(all(T.SOC>=p.floor-1e-6 & T.SOC<=p.ceiling));
assert(max(abs(T.PCS_kW))<=p.P && max(hypot(T.PCS_kW,T.PCS_kvar))<=p.K);
assert(max(hypot(T.grid_kW,T.grid_kvar))<=p.limit+1e-6);
assert(max(T.DG_kW)<=p.dg && max(T.PV_kW)<=p.pvAC);
switch name
    case "resync"
        assert(any(diff(T.PCC)==1) && T.PCC(end)==1);
    case "sync_block"
        assert(~any(T.PCC(T.time_s>=2)));
    case {"battery_fault","low_soc"}
        assert(any(T.unserved_kW>0) && T.DG(end)==1);
    case "black_start"
        assert(T.voltage_V(1)==0 && T.forming(end)==1);
    case "cloud"
        assert(min(T.PV_kW)<10 && max(T.PV_kW)>50);
    case "load_step"
        assert(max(T.PCS_kW)>55 && abs(T.Hz(end)-50)<.01);
    case "islanding"
        assert(T.forming(end) && all(T.EV_kW(T.time_s>=2)==0));
    case "grid"
        assert(all(T.PCC==1));
end
end

function rendercase(T,name,out)
f=figure('Visible','off','Color','w','Position',[50 50 1100 900]);
clean=onCleanup(@()close(f));
t=T.time_s; tiledlayout(5,1,'TileSpacing','compact');
nexttile; plot(t,T.voltage_V); ylabel('V L-L'); grid on
title("G+2  /  "+replace(name,"_"," ")+"  |  balanced RMS study");
nexttile; plot(t,T.Hz); ylabel('Source Hz'); grid on
nexttile; plot(t,T.phase_deg); ylabel('Phase (deg)'); grid on
nexttile; plot(t,[T.grid_kW T.PCS_kW T.PV_kW T.DG_kW T.unserved_kW]); ylabel('kW');
legend('Grid','PCS','PV','DG','Unserved','Location','eastoutside'); grid on
nexttile; plot(t,100*T.SOC); ylabel('SOC (%)'); xlabel('Time (s)'); grid on
exportgraphics(f,fullfile(out,name+".png"),'Resolution',160);
end
