"""Recompute event measures from exported 1 us logs. Give an extracted folder."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from scipy.io import loadmat

def measure(x,case):
    if x.shape!=(240000,10) or not np.isfinite(x).all():
        raise ValueError('Bad data or length')
    np.testing.assert_allclose(x[:,0],np.arange(len(x))*1e-6,atol=1e-9,rtol=0)
    np.testing.assert_array_equal(x[:,8],np.arange(len(x))<80000)
    v=np.linalg.norm(x[:,1:4],axis=1)
    np.testing.assert_allclose(x[:,4],v,atol=1e-8,rtol=0)
    ll=x[:,1:4]-x[:,[2,3,1]]
    c=np.vstack([np.zeros(3),np.cumsum(ll**2,axis=0)])
    rms=np.sqrt(np.maximum(0,c[20000:]-c[:-20000])/20000)
    rows=[]
    for ms in (80,120,180):
        k=ms*1000
        a=v[k:k+40000]
        w=rms[k-19999:k-19999+40000]
        late=np.flatnonzero(abs(a-415)>20.75)
        settle=(late[-1]+1)/1000 if late.size else 0
        rows.append([case,ms,a.min(),a.max(),(a<373.5).sum()/1000,(a>456.5).sum()/1000,
                     w.min(),w.max(),((w<373.5)|(w>456.5)).any(axis=1).sum()/1000,
                     settle if settle<=35 else np.nan,abs(x[k:k+40000,5:8]).max(),x[:,9].max()])
    return rows

ROOT=Path(__file__).resolve().parents[3]
ARCHIVE=ROOT/'matlab/evidence/v31'

def check_archive(folder):
    import zipfile
    from hashlib import sha256
    import xml.etree.ElementTree as ET
    for entry in (ROOT/'docs/evidence/SHA256SUMS').read_text().splitlines():
        digest,name=entry.split('  ',1)
        if sha256((folder/name).read_bytes()).hexdigest()!=digest:
            raise ValueError(f'File changed: {name}')
    source=(folder/'control_v31.m').read_text()
    matched=False
    for model in ('G2_V31_Switching.slx','g2v31_lib.slx'):
        with zipfile.ZipFile(folder/model) as z:
            if z.testzip() or 'simulink/blockDiagram.json' not in z.namelist():
                raise ValueError(model)
            import json
            json.loads(z.read("simulink/blockDiagram.json"))
            for name in z.namelist():
                if name.endswith('.xml'):
                    tree=ET.fromstring(z.read(name))
                    if model.startswith('G2_') and name.startswith('simulink/stateflow/'):
                        matched |= any(t.text==source for t in tree.iter())
    if not matched: raise ValueError('Embedded controller differs from control_v31.m')
    print('Archive checksums, SLX containers and embedded controller agree.')

def verify(folder=ARCHIVE):
    if folder.resolve()==ARCHIVE.resolve(): check_archive(folder)
    ref=pd.read_csv(Path(__file__).resolve().parents[3]/'docs/evidence/events.csv')
    rows=[]
    for case in (12,2,22,32):
        d=loadmat(folder/f'case_{case}.mat')
        if d['id'].item()!=case: raise ValueError('Wrong case')
        rows+=measure(d['X'],case)
    actual=pd.DataFrame(rows,columns=ref.columns)
    print(actual.to_string(index=False))
    for col in ref:
        tol=.01 if col.endswith(('_V','_A')) else 1e-8
        np.testing.assert_allclose(actual[col],ref[col],atol=tol,rtol=0,err_msg=col)
    print('All 12 windows agree within display tolerances.')
    print(actual.assign(outside_ms=actual.low_ms+actual.high_ms).groupby('caseID',sort=False).outside_ms.sum())
    return actual

if __name__=='__main__':verify(Path(sys.argv[1]) if len(sys.argv)>1 else ARCHIVE)
