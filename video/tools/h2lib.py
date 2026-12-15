import numpy as np
from scipy.sparse import csr_matrix
import scipy.sparse.linalg as spl
def harmonic(src,tgt,mask):
    ys,xs=np.nonzero(mask); n=len(ys)
    idx=-np.ones(mask.shape,int); idx[ys,xs]=np.arange(n)
    d=(tgt-src).astype(np.float64); r=[];c=[];v=[]; b=np.zeros((n,3))
    for i,(y,x) in enumerate(zip(ys,xs)):
        cnt=0
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
            y2,x2=y+dy,x+dx; cnt+=1; j=idx[y2,x2]
            if j>=0: r.append(i);c.append(j);v.append(-1.0)
            else: b[i]+=d[y2,x2]
        r.append(i);c.append(i);v.append(float(cnt))
    Am=csr_matrix((v,(r,c)),shape=(n,n)); o=src.astype(np.float64).copy()
    for k in range(3): o[ys,xs,k]+=spl.spsolve(Am,b[:,k])
    return o
