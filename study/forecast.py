"""Daily scheduled shaving experiment, separate from the monthly LP."""
from replay import *
def study():
    d=pd.read_csv(HERE/'dispatch.csv.gz')
    L,Q,V=[d[x].to_numpy().reshape(-1,96) for x in ('load','q','pv')]
    net=L+1-V
    rows=[]
    def trial(label,seed,l,q,v):
        need=l+1-v
        lo=np.full((365,1),175.);hi=np.full_like(lo,500.)
        def shave(cap):
            b=np.clip(need-np.sqrt(np.maximum(0,cap**2-q*q)),0,100)
            b[:,:24]=0;b[:,80:]=0
            return b
        for _ in range(24):
            mid=(lo+hi)/2
            over=shave(mid).sum(1,keepdims=True)*.25>76.8
            lo=np.where(over,mid,lo);hi=np.where(over,hi,mid)
        b=np.minimum(shave(hi),np.maximum(net,0))
        # Restore after 20:00 with remaining energy and live headroom.
        debt=b.sum(1)/.96**2
        for i in range(80,96):
            head=np.sqrt(210**2-Q[:,i]**2)-net[:,i]
            b[:,i]=-np.minimum(np.minimum(head,100),debt/(96-i))
            debt+=b[:,i]
        g=np.maximum(net-b,0)
        soc=.9-.25/200*np.cumsum(np.where(b>0,b/.96,b*.96),axis=1)
        assert abs(debt).max()<1e-6 and soc.min()>=.499999 and soc.max()<=.900001
        assert np.hypot(g,Q).max()<210.0001 and abs(b).max()<=100
        bill=monthly(g.ravel(),Q.ravel())
        rows.append([label,seed,abs(L-l).mean(),abs(V-v).mean(),abs(need-net).mean(),bill.MD30.max(),bill.iloc[:,3:].sum().sum(),np.maximum(b,0).sum()/4000])
    trial('Perfect',0,L,Q,V)
    for pct in [5,10,20]:
        for seed in range(20):
            rng=np.random.default_rng(seed)
            f=np.maximum(0,1+rng.normal(size=(365,1))*pct/100)
            h=np.maximum(0,1+rng.normal(size=(365,1))*pct/100)
            trial(str(pct)+'%',seed,L*f,Q*f,np.minimum(60,V*h))
    def lag(a,n):return np.vstack([a[:n],a[:-n]])
    trial('Persistence',0,lag(L,7),lag(Q,7),lag(V,1))
    r=pd.DataFrame(rows,columns='method seed load_MAE PV_MAE net_MAE peak30_kVA subtotal_INR discharge_MWh'.split())
    r.to_csv(HERE/'trials.csv',index=False)
    s=r.groupby('method',sort=False).agg(MAE_kW=('net_MAE','mean'),peak_kVA=('peak30_kVA','mean'),p95_kVA=('peak30_kVA',lambda x:x.quantile(.95)),INR=('subtotal_INR','mean'),MWh=('discharge_MWh','mean'))
    print(s);s.to_csv(HERE/'forecast.csv')
if __name__=='__main__':study()
