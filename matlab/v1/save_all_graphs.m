function folder = save_all_graphs()
% Run from the project folder, or place this file beside run_microgrid.m.
root=fileparts(mfilename('fullpath'));
if ~isfolder(fullfile(root,'results')), root=pwd; end
src=fullfile(root,'results');
assert(isfolder(src),'Open the microgrid project folder first.');
folder=fullfile(root,['Version_1_Graphs_' datestr(now,'yyyymmdd_HHMMSS')]);
mkdir(folder);
cases={'grid','islanding','load_step','resync','battery_fault','low_soc','black_start','cloud','sync_block'};
names=[cases {'Three_Phase_Voltage','RMS_Bus_Voltage','Islanding_Response',...
    'Resynchronisation','Line_to_Line_Voltage','Frequency_Response','Phase_Angle',...
    'Active_Power','Reactive_Power','Battery_SOC','PCC_Breaker','Model_Comparison'}];
S=[]; T=[]; failures={}; count=0;
try
    S=load(fullfile(src,'physical_resync.mat'),'abc','v','Vll','err');
    S.t=S.v.Time(:); S.Vll=S.Vll(:);
    assert(size(S.abc,1)==numel(S.t) && size(S.abc,2)==3);
    fid=fopen(fullfile(folder,'Validation_Results.txt'),'w');
    fprintf(fid,'Resynchronisation comparison\nMaximum error %.12g V\nMinimum %.4f V\nMaximum %.4f V\nRelative error %.12g %%\n',...
        S.err,min(S.Vll),max(S.Vll),100*S.err/415);
    fclose(fid);
catch ME
    failures{end+1}=ME.message;
end
try
    T=readtable(fullfile(src,'resync.csv'));
catch ME
    failures{end+1}=ME.message;
end
for k=1:numel(names)
    base=sprintf('%02d_%s',k,names{k});
    fprintf('[%d/21] %s\n',k,base);
    f=figure('Visible','off','Color','w','Units','pixels','Position',[50 50 1250 570]);
    guard=onCleanup(@()dispose(f));
    try
        if isprop(f,'Theme'), theme(f,'light'); end
        if k<=9
            X=readtable(fullfile(src,[cases{k} '.csv']));
            set(f,'Position',[50 50 1200 1050]);
            L=tiledlayout(f,5,1,'TileSpacing','compact','Padding','compact');
            title(L,['G+2 microgrid  |  ' strrep(cases{k},'_',' ')],'Color','k');
            ys={X.voltage_V,X.Hz,X.phase_deg,[X.grid_kW X.PCS_kW X.PV_kW X.DG_kW X.unserved_kW],100*X.SOC};
            labels={'Line voltage (V)','Source (Hz)','Phase (deg)','Power (kW)','SOC (%)'};
            for j=1:5
                a=nexttile(L);
                plot(a,X.time_s,ys{j},'LineWidth',1.6); ylabel(a,labels{j});
                if j==4, legend(a,{'Grid','PCS','PV','DG','Unserved'},'Location','eastoutside'); end
            end
            xlabel(a,'Time (s)');
        else
            singlePlot(axes('Parent',f),k,S,T);
        end
        ax=findall(f,'Type','axes');
        set(ax,'Color','w','XColor','k','YColor','k','FontName','Arial','FontSize',12,...
            'XGrid','on','YGrid','on','GridColor',[.4 .4 .4],'GridAlpha',.22,'Box','on');
        set(findall(f,'Type','legend'),'Color','w','TextColor','k','EdgeColor',[.8 .8 .8]);
        set(f,'PaperPositionMode','auto');
        drawnow;
        for ext={'png','pdf','fig'}
            file=fullfile(folder,[base '.' ext{1}]);
            try
                assert(isgraphics(f,'figure'),'Figure closed before export');
                switch ext{1}
                    case 'png'
                        try
                            print(f,file,'-dpng','-r300');
                        catch
                            exportgraphics(f,file,'Resolution',300,'BackgroundColor','white');
                        end
                    case 'pdf'
                        try
                            exportgraphics(f,file,'ContentType','vector','BackgroundColor','white');
                        catch
                            print(f,file,'-dpdf','-vector','-bestfit');
                        end
                    case 'fig'
                        savefig(f,file);
                end
                info=dir(file); assert(~isempty(info) && info.bytes>0,'Empty output');
                count=count+1;
            catch ME
                failures{end+1}=[base '.' ext{1} ' - ' ME.message];
            end
        end
    catch ME
        failures{end+1}=[base ' - ' ME.message];
    end
    clear guard
end
fid=fopen(fullfile(folder,'Export_log.txt'),'w');
fprintf(fid,'%d of 63 graphics files saved.\n',count);
for j=1:numel(failures), fprintf(fid,'%s\n',failures{j}); end
fclose(fid);
fprintf('%d/63 graphics files saved to %s\n',count,folder);
if ~isempty(failures), warning('%s',strjoin(failures,newline)); end
zip([folder '.zip'],folder);
if ispc, winopen(folder); end
end

function dispose(f)
if isgraphics(f,'figure'), delete(f); end
end

function singlePlot(a,k,S,T)
hold(a,'on');
colororder(a,[.05 .30 .66; .80 .20 .10; .82 .49 .01; .04 .48 .34; .49 .20 .61]);
x='Time (s)'; y='RMS line voltage (V)'; labels={};
switch k
    case {10,14}
        u=S.abc; h='Three-phase bus voltage'; y='Phase voltage (V)';
        labels={'R','Y','B'};
        if k==14
            u=u-u(:,[2 3 1]); h='Line-to-line voltage'; y='Voltage (V)';
            labels={'R-Y','Y-B','B-R'};
        end
        sel=S.t>=5.2 & S.t<=5.28;
        plot(a,S.t(sel),u(sel,:),'LineWidth',1.8); xlim(a,[5.2 5.28]);
    case {11,12,13}
        plot(a,S.t,S.Vll,'LineWidth',1.8);
        h='AC bus voltage during transfer';
        if k==11, yline(a,415,'--','Nominal'); end
        if k==12, h='Islanding response'; xlim(a,[1.8 3.5]); end
        if k==13, h='Grid resynchronisation'; xlim(a,[9.5 13]); end
        if k~=13, xline(a,2,'--','Island'); end
        if k~=12
            xline(a,10,'--','Grid returns','LabelVerticalAlignment','bottom');
            if ~isempty(T)
                q=find(diff(T.PCC)>0,1);
                if ~isempty(q), xline(a,T.time_s(q+1),'--','Reclose'); end
            end
        end
    case 15
        plot(a,T.time_s,T.Hz,'LineWidth',1.8); yline(a,50,'--','Nominal');
        h='Source frequency'; y='Frequency (Hz)';
    case 16
        plot(a,T.time_s,T.phase_deg,'LineWidth',1.8);
        yline(a,[-5 5],'--'); xline(a,10,'--','Sync enabled');
        h='Phase difference relative to utility'; y='Angle (deg)';
    case 17
        plot(a,T.time_s,[T.grid_kW T.PCS_kW T.PV_kW T.load_kW],'LineWidth',1.8);
        h='Active power distribution'; y='Power (kW)'; labels={'Grid','PCS','Solar','Load'};
    case 18
        plot(a,T.time_s,[T.grid_kvar T.PCS_kvar],'LineWidth',1.8);
        h='Reactive power'; y='Power (kVAr)'; labels={'Grid','PCS'};
    case 19
        plot(a,T.time_s,100*T.SOC,'LineWidth',1.8); h='Battery state of charge'; y='SOC (%)';
    case 20
        stairs(a,T.time_s,T.PCC,'LineWidth',2); ylim(a,[-.2 1.2]);
        yticks(a,[0 1]); yticklabels(a,{'OPEN','CLOSED'}); h='PCC breaker operation'; y='State';
    case 21
        plot(a,S.t,S.Vll,'LineWidth',2.5);
        plot(a,T.time_s,T.voltage_V,'--','LineWidth',1.4);
        h='Bus voltage comparison'; labels={'Simscape','MATLAB envelope'};
end
title(a,h,'Color','k'); xlabel(a,x); ylabel(a,y);
if ~isempty(labels), legend(a,labels,'Location','eastoutside'); end
end
