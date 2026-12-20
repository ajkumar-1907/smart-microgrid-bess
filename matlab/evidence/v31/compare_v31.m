function E=compare_v31(ids)
% Same plant, solver and time base. Optional ids [12 2 22 32].
if nargin==0, ids=[12 2 22]; end
assert(isrow(ids) && all(ismember(ids,[12 2 22 32])) && ids(1)==12 && numel(unique(ids))==numel(ids));
root=fileparts(mfilename('fullpath')); top=fullfile(root,'outputs');
if ~isfolder(top), mkdir(top); end
folder=tempname(top); mkdir(folder); disp(folder);
labels={'V3 reference','V3.1 idle','V3.1 sharing','Sharing + 5 ms ramp'};
[~,where]=ismember(ids,[12 2 22 32]); labels=labels(where);
fig=figure('Color','w','Position',[20 20 1380 800]); theme(fig,'light');
layout=tiledlayout(fig,2,3); ax=gobjects(6,1);
for k=1:6, ax(k)=nexttile(layout); hold(ax(k),'on'); grid(ax(k),'on'); end
E=table(); ev=[80 120 180];
for k=1:numel(ids)
    id=ids(k); run_v31(id,folder);
    base=fullfile(folder,sprintf('case_%d',id));
    part=readtable([base '_events.csv']);
    if isempty(E), E=part; else, E=[E;part]; end %#ok<AGROW>
    writetable(E,fullfile(folder,'comparison.csv'));
    b=load([base '.mat'],'T'); w=load([base '_rms.mat']);
    for j=1:3
        ix=(ev(j)*1000-1000+1):(ev(j)*1000+7000);
        plot(ax(j),w.t(ix)-ev(j),b.T.VLL(ix),'DisplayName',labels{k});
        title(ax(j),sprintf('Event at %d ms',ev(j))); ylabel(ax(j),'Instantaneous magnitude (V)');
        ix=(ev(j)*1000-1000+1):20:(ev(j)*1000+39000);
        plot(ax(j+3),w.t(ix)-ev(j),w.rr(ix,1),'DisplayName',labels{k});
        ylabel(ax(j+3),'AB trailing RMS (V)'); xlabel(ax(j+3),'Time from command (ms)');
    end
end
for k=1:6
    yline(ax(k),373.5,':','HandleVisibility','off'); yline(ax(k),456.5,':','HandleVisibility','off');
end
legend(ax(1),'Location','best');
title(layout,'Delhi G+2 | Island transfer, load addition and removal');
exportgraphics(fig,fullfile(folder,'comparison.png'),'Resolution',300,'BackgroundColor','white');
exportgraphics(fig,fullfile(folder,'comparison.pdf'),'ContentType','image','Resolution',300,'BackgroundColor','white');
savefig(fig,fullfile(folder,'comparison.fig')); disp(E); disp(folder);
end
