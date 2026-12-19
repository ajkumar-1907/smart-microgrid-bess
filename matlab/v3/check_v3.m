function check_v3()
% Controller-only regression using prescribed balanced sensor inputs.
% No Simscape, no electrical plant. Deliberately separate from run_v3.
for m=1:4
    clear control_v3
    prev=zeros(6,2); count=0;
    for k=0:200000
        ang=100*pi*k*1e-6+[0;-2*pi/3;2*pi/3];
        V=415*sqrt(2/3); v=V*cos(ang);
        i=2/(3*V)*(41000*cos(ang)+12000*sin(ang));
        u=control_v3([v;i;i;760;54;.5],m);
        assert(numel(u)==62 && all(isfinite(u)));
        y=u(31:end); g=u(25:30);
        assert(abs(y(16)-41)<1e-8 && abs(y(17)-12)<1e-8);
        assert(isequal(y(25:30),g));
        assert(~any(g(1:3).*g(4:6)));
        assert(~any(g.*max(prev([4:6 1:3],:),[],2)));
        prev=[g prev(:,1)]; count=count+sum(g);
        assert(y(20)==double(m==1 || m==3 || k<80000));
        assert(y(21)==double(m==4 && k>=180000));
        if m==3, assert(abs(y(23)-55.352*(1-.9*double(k>=80000 && k<160000)))<1e-7); end
        if m==4 && k>=140000, assert(~any(g)); end
    end
    assert(count>0);
    fprintf('Case %d controller logic passed with prescribed inputs.\n',m);
end
end
