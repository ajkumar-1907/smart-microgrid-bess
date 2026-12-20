"""Historical reference cash flows. Unverified against a site bill."""
from replay import HERE,S,T,monthly,idx,pd,np
from src.economic_analysis import capex,cash_flows,npv
def run():
    d=pd.read_csv(HERE/'dispatch.csv.gz')
    c=T['costs']; b=S['bess']
    p=capex(S,T,True,False); a=capex(S,T,False,True)
    q=d.q.to_numpy()
    # Clear remaining stored energy against positive demand, last day first.
    g=d.S2_grid.to_numpy().copy()
    kwh=(d.S2_soc.iloc[-1]-b['soc_init'])*b['capacity_kwh']
    left=kwh*b['eta_discharge']
    for j in range(len(g)-1,len(g)-97,-1):
        if d.S2_bess.iloc[j]<0: continue
        kw=min(left*4,g[j],b['pcs_kw']-d.S2_bess.iloc[j])
        g[j]-=kw;left-=kw/4
    assert abs(left)<1e-6
    soc=d.S2_soc.to_numpy()-np.cumsum(d.S2_grid.to_numpy()-g)/4/b['eta_discharge']/b['capacity_kwh']
    assert soc.min()>=.5-1e-6 and abs(soc[-1]-.5)<1e-6 and g.min()>=-1e-7
    bill=lambda x:monthly(x,q).iloc[:,3:].sum().sum()
    b0,b1,b2,b3=[bill(d[k+'_grid'].values) for k in ('S0','S1','S2','S3')]
    adj=bill(g)
    pv=cash_flows(S,T,b0-b1,p,74.8*c['pv_om_rs_per_kwp_year'],0,1)
    bat=lambda x:cash_flows(S,T,b1-x,a,0,a['bess_pack']*c['bess_om_fraction_year'])
    cf=pd.DataFrame(dict(PV=pv,S2_increment=bat(adj),S3_increment=bat(b3),combined=pv+bat(b3)))
    cf.to_csv(HERE/'cashflows.csv',index_label='year')
    r=pd.DataFrame([{**{'rate':rate},**{k:npv(rate,cf[k]) for k in cf}} for rate in (.08,.10,.12)])
    r.to_csv(HERE/'valuation.csv',index=False)
    pd.DataFrame({'case':['S0','S1','S2 raw','S2 settled','S3'],'INR':[b0,b1,b2,adj,b3]}).to_csv(HERE/'settled.csv',index=False)
    print(r, b2,adj,b3)
if __name__=='__main__':run()
