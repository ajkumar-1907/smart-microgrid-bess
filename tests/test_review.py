from pathlib import Path
import numpy as np
import pandas as pd
from study.stress import point
from matlab.current.v31.envelope import test as simulate
from matlab.current.v31.verify_evidence import measure
root=Path(__file__).resolve().parents[1]
def test_valuation():
    cf=pd.read_csv(root/'study/cashflows.csv',index_col=0)
    for rate,*row in pd.read_csv(root/'study/valuation.csv').values:
        np.testing.assert_allclose((cf.values/(1+rate)**np.arange(21)[:,None]).sum(axis=0),row)
    np.testing.assert_allclose(cf.combined,cf.PV+cf.S3_increment)
def test_nonideal():
    a,b=[point(True,True,z) for z in (0,.05)]
    assert a[4]>b[4] and a[5]<b[5] and np.isclose(a[6],b[6])
def test_abrupt_load():
    assert simulate(22,.3)[2][3]>simulate(22)[2][3]>600
    assert all(r[4]==r[5]==0 for r in simulate(32,.3))
def test_waveform_math():
    x=np.zeros((240000,10))
    x[:,0]=np.arange(len(x))*1e-6
    x[:,1:4]=415*np.sqrt(2/3)*np.cos(x[:,0,None]*100*np.pi+np.arange(3)*2*np.pi/3)
    x[:,4]=415
    x[:80000,8]=1
    x[120000:120005,1:5]=0
    rows=measure(x,32)
    assert rows[1][4]==.005 and rows[1][9]==.005
    np.testing.assert_allclose(rows[0][6:8],415)

def test_exported_v31_comparison():
    from matlab.current.v31.verify_evidence import verify
    rows=verify()
    saved=pd.read_csv(root/'docs/evidence/recomputed.csv')
    np.testing.assert_allclose(rows,saved,atol=1e-7,rtol=0)
