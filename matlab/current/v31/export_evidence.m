function dest = export_evidence(folder)
% Run from the original V3.1 model directory. Optional input = comparison folder.
root=pwd; ids=[12 2 22 32];
complete=@(p) all(arrayfun(@(k)isfile(fullfile(p,sprintf('case_%d.mat',k))),ids));
if nargin==0
    files=dir(fullfile(root,'outputs','**','case_32.mat'));
    files=files(arrayfun(@(f)complete(f.folder),files));
    assert(~isempty(files),'No complete four-case comparison. Run compare_v31([12 2 22 32]) first.');
    [~,n]=max([files.datenum]); folder=files(n).folder;
end
assert(complete(folder),'Missing comparison logs.');
disp(folder)
dest=tempname(root); mkdir(dest);
for id=ids
    name=sprintf('case_%d.mat',id);
    s=load(fullfile(folder,name),'T'); T=s.T;
    X=T{:,{'time','Va','Vb','Vc','VLL','I1a','I1b','I1c','PCC','trip'}};
    assert(isequal(size(X),[240000 10]) && all(isfinite(X),'all'));
    assert(max(abs(X(:,1)-(0:239999)'*1e-6))<1e-9);
    save(fullfile(dest,name),'X','id','-v7');
end
for f={'G2_V31_Switching.slx','g2v31_lib.slx','control_v31.m','build_v31.m','run_v31.m','events_v31.m','compare_v31.m','+g2v31'}
    src=fullfile(root,f{1});
    if isfile(src) || isfolder(src)
        copyfile(src,fullfile(dest,f{1}));
    else
        warning('Missing companion: %s',f{1});
    end
end
writelines(["Export MATLAB release "+string(version('-release')); ...
    "X columns: time_s Va Vb Vc VLL I1a I1b I1c PCC trip"; ...
    "Companion files reflect disk at export. Historical model identity is unverified."],fullfile(dest,'ABOUT.txt'));
zip([dest '.zip'],{'*'},dest);
fprintf('Inspect before publishing: %s.zip\n',dest);
end
