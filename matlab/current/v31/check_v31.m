function check_v31()
% Controller-only checks with prescribed sensor values at every microsecond.
for id=[12 2 22 32 4]
    clear control_v31 baseline_v3
    prev=zeros(6,2);
    for n=0:181000
        a=100*pi*n*1e-6+[0;-2*pi/3;2*pi/3];
        v=415*sqrt(2/3)*cos(a);
        i=80*cos(a-.3);
        s=[v;i;i;760;50;.5];
        u=control_v31(s,id);
        assert(numel(u)==62 && all(isfinite(u)));
        if id==12, assert(isequal(u,baseline_v3(s,2)),'Baseline mismatch'); end
        g=u(25:30); assert(~any(g(1:3).*g(4:6)));
        assert(~any(g.*max(prev([4:6 1:3],:),[],2)));
        prev=[g prev(:,1)];
        assert(u(4)==double(n<80000));
        if id==4 && n>=140000, assert(~any(g)); end
        if n==70000 && any(id==[22 32]), assert(abs(u(48)-41)<1e-6); end
        if n==120000
            expected=61; if id==32, expected=41; end
            assert(abs(u(10)*415^2/1000-expected)<1e-8);
        end
    end
    fprintf('Prescribed-input checks passed for mode %d\n',id);
end
end
