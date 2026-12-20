function folder=export_v2()
% Run beside run_v2.m after any or all cases. Read-only access to outputs.
root=fileparts(mfilename('fullpath'));
if ~isfolder(fullfile(root,'outputs')), root=pwd; end
src=fullfile(root,'outputs');
assert(isfolder(src),'Set Current Folder to the Version 2 project.');
folder=fullfile(root,['V2_Graphs_' datestr(now,'yyyymmdd_HHMMSS')]);
mkdir(folder);
log=fopen(fullfile(folder,'export_log.txt'),'w');
names={'Island and resynchronisation','Blocked reconnection','Battery fault and DG transfer','Cloud cover and EV allocation'};
done=0;
for k=1:4
    file=fullfile(src,sprintf('case_%d.mat',k));
    if ~isfile(file),fprintf(log,'Case %d absent.\n',k);continue;end
    try
        S=load(file,'T','waves'); T=S.T; t=T.time_s;
        assert(height(T)>1 && all(diff(t)>0));
        base=fullfile(folder,sprintf('Case_%d',k)); label=names{k};
        % Omit only the uninitialised first voltage sample, not outages.
        volt=T.VLL; volt(1)=NaN;
        n=round(.020/median(diff(t)));
        avg=movmean(T.Hz,[n-1 0],'includenan','Endpoints','fill');
        states=[T.PCC T.PCS T.DG];
        events=find(any(diff(states)~=0,2))+1;
        fprintf(log,'Case %d | %s | %d samples. Output presence does not certify assertions.\n',k,label,height(T));
        fprintf(log,'Source transitions (seconds): ');fprintf(log,'%.5f ',t(events));fprintf(log,'\n');
        fprintf(log,'Raw frequency range %.5f to %.5f Hz\n',min(T.Hz,[],'omitnan'),max(T.Hz,[],'omitnan'));
        plots={...
            'Overview',{volt,T.Hz,[T.P_kW T.Q_kvar],100*T.SOC,states},{'Line RMS (V)','Raw bus (Hz)','PCS (kW, kvar)','SOC (%)','Source on'},{[],[],{'P','Q'},[],{'Grid','PCS','DG'}};...
            'Frequency',{T.Hz,avg},{'Raw (Hz)','20 ms mean (Hz)'},{[],[]};...
            'Battery',{T.DC_V,T.DC_A,100*T.SOC,[T.P_kW T.Q_kvar]},{'DC voltage (V)','DC current (A)','SOC (%)','PCS (kW, kvar)'},{[],[],[],{'P','Q'}};...
            'Demand',{[T.primary_kVA T.secondary_kVA],[T.EV_nom T.PV_nom]},{'Transformer (kVA)','Nominal (kW)'},{{'Primary','Secondary'},{'EV','PV'}};...
            'Transfer',{states,T.phase_deg,T.dwell_s,volt},{'Source on','Phase (deg)','Dwell (s)','Line RMS (V)'},{{'Grid','PCS','DG'},[],[],[]}};
        for j=1:size(plots,1)
            drawset(t,plots{j,2},plots{j,3},plots{j,4},[label '  /  ' plots{j,1}],...
                [base '_' plots{j,1}],log);
        end
        w=S.waves; u=w.Time(:); a=squeeze(w.Data);
        if size(a,2)~=3,a=a.';end
        ix=u>=5.2 & u<=5.28;
        drawset(u(ix),{a(ix,:),a(ix,:)-a(ix,[2 3 1])},{'Phase (V)','Line (V)'},...
            {{'A','B','C'},{'AB','BC','CA'}},[label '  /  Three-phase bus'],[base '_ABC'],log);
        for j=1:numel(events)
            e=t(events(j)); ix=abs(t-e)<=.025;
            drawset(1000*(t(ix)-e),{T.Hz(ix),volt(ix),states(ix,:)},...
                {'Raw (Hz)','Line RMS (V)','Source on'},{[],[],{'Grid','PCS','DG'}},...
                sprintf('%s  /  Switch at %.4f s',label,e),sprintf('%s_Event_%02d',base,j),log,'Time relative to switch (ms)');
        end
        done=done+1;
    catch ME
        fprintf(log,'Case %d failed: %s\n',k,ME.message);
    end
end
mdl='G2_V2_Feedback';
try
    if ~bdIsLoaded(mdl),load_system(fullfile(root,[mdl '.slx']));end
    print(['-s' mdl],'-dpng','-r300',fullfile(folder,'V2_Schematic.png'));
    print(['-s' mdl],'-dpdf','-bestfit',fullfile(folder,'V2_Schematic.pdf'));
catch ME
    fprintf(log,'Schematic: %s\n',ME.message);
end
fprintf(log,'Processed %d cases. Mean is descriptive only. No interpolation across missing frequency samples.\n',done);
fclose(log);
zip([folder '.zip'],folder);
fprintf('Processed %d cases. Inspect export_log.txt for skipped files.\n%s.zip\n',done,folder);
if ispc,winopen(folder);end
end

function drawset(t,Y,labs,keys,heading,path,log,xlab)
if nargin<8,xlab='Time (s)';end
try
    f=figure('Visible','off','Color','white','Position',[40 40 1250 max(660,215*numel(Y))]);
    cleanup=onCleanup(@()delete(f));
    theme(f,'light');
    L=tiledlayout(f,numel(Y),1,'TileSpacing','compact','Padding','compact');
    title(L,heading,'FontSize',16,'Color','k');
    for j=1:numel(Y)
        ax=nexttile(L); hold(ax,'on');
        for h=1:size(Y{j},2)
            y=Y{j}(:,h); idx=extrema(y);
            if strcmp(labs{j},'Source on')
                stairs(ax,t(idx),y(idx),'LineWidth',1.5); ylim(ax,[-.1 1.1]);
            else
                plot(ax,t(idx),y(idx),'LineWidth',1.4);
            end
        end
        ylabel(ax,labs{j}); xlim(ax,[t(1) t(end)]);grid(ax,'on');
        set(ax,'Color','white','XColor','k','YColor','k','FontSize',11);
        if ~isempty(keys{j}),legend(ax,keys{j},'Location','eastoutside');end
    end
    xlabel(ax,xlab);drawnow;
    for ext={'png','pdf','fig'}
        try
            file=[path '.' ext{1}];
            switch ext{1}
                case 'png'
                    print(f,file,'-dpng','-r300');
                case 'pdf'
                    try
                        exportgraphics(f,file,'ContentType','vector','BackgroundColor','white');
                    catch
                        print(f,file,'-dpdf','-vector','-bestfit');
                    end
                case 'fig'
                    savefig(f,file);
            end
        catch ME
            fprintf(log,'%s: %s\n',file,ME.message);
        end
    end
catch ME
    fprintf(log,'%s: %s\n',path,ME.message);
end
end

function ix=extrema(y)
% Preserve min/max per display bin, missing-value edges and step transitions.
N=numel(y); m=ceil(N/1800);
if m<=4, ix=(1:N)'; return; end
n=floor(N/m)*m; z=reshape(y(1:n),m,[]);
[~,lo]=min(z,[],1,'omitnan'); [~,hi]=max(z,[],1,'omitnan');
off=0:m:n-1; b=find(diff(isnan(y))~=0);
if all(y==0 | y==1),b=[b;find(diff(y)~=0)];end
ix=unique([1;(lo+off)';(hi+off)';b;b+1;(n:N)']);
end
