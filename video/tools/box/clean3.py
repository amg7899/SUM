import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import scipy.sparse as sp, scipy.sparse.linalg as spl
SRC='/home/user/SUM/video/old-cable-design/Box-truck-parked.jpg'
EMP='/home/user/SUM/video/old-cable-design/Box-empty-car-park.jpg'
OUT='/tmp/claude-0/s/973182705433/scratchpad/box/'
S=np.asarray(Image.open(SRC).convert('RGB')).astype(np.float64)
E=np.asarray(Image.open(EMP).convert('RGB')).astype(np.float64)
H,W,_=S.shape; L=S.mean(2); yy,xx=np.mgrid[0:H,0:W]
def harmonic(src,tgt,mask):
    ys,xs=np.nonzero(mask); n=len(ys)
    idx=-np.ones(mask.shape,int); idx[ys,xs]=np.arange(n)
    d=tgt-src; r=[];c=[];v=[]; b=np.zeros((n,3))
    for i,(y,x) in enumerate(zip(ys,xs)):
        cnt=0
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
            y2,x2=y+dy,x+dx; cnt+=1; j=idx[y2,x2]
            if j>=0: r.append(i);c.append(j);v.append(-1.0)
            else: b[i]+=d[y2,x2]
        r.append(i);c.append(i);v.append(float(cnt))
    A=sp.csr_matrix((v,(r,c)),shape=(n,n)); o=src.copy()
    for k in range(3): o[ys,xs,k]=src[ys,xs,k]+spl.spsolve(A,b[:,k])
    return o
Y0,YG=467,645
def cx(name,y):
    if name=='c1': return 889.0
    if name=='c2': return 902.0
    if name=='c3': return 983.0
    # c4 bends to the right low down
    if y<595: return 996.0
    if y<625: return 996.0+(y-595)/30*7.0
    return 1003.0+(y-625)/20*6.0
vert=np.zeros((H,W),bool)
for y in range(Y0,YG+8):
    for n in ('c1','c2','c3','c4'):
        c=cx(n,y); vert[y,int(np.floor(c-6)):int(np.ceil(c+6))+1]=True
# ground band: the cable curves on the asphalt
medV=ndi.median_filter(L,size=(31,1)); medH=ndi.median_filter(L,size=(1,31))
G=(yy>=643)&(yy<676)&(xx>=845)&(xx<1065)
thin=G&((np.maximum(medV,medH)-L)>7)
thin=ndi.binary_closing(thin,structure=np.ones((3,3)))
seed=vert&(yy>=643)
lab,n=ndi.label(thin|seed)
ids=np.unique(lab[seed&(lab>0)])
grd=np.isin(lab,ids)&G
grd=ndi.binary_dilation(grd,iterations=2)
sh=np.zeros_like(grd); sh[3:]=grd[:-3]; grd=(grd|sh)&G
vert&=(yy<YG)
hole=vert|grd
ov=S.copy(); ov[hole]=0.5*ov[hole]+0.5*np.array([0,255,0])
Image.fromarray(ov.astype(np.uint8)).crop((840,460,1080,690)).resize((720,690),Image.NEAREST).save(OUT+'mask3.png')
rs=S.copy()
wallrows=(yy>=484)&(yy<507)
for y in range(Y0,YG):
    m=vert[y]&~wallrows[y]
    if not m.any(): continue
    xs=np.nonzero(m)[0]
    for r in np.split(xs,np.nonzero(np.diff(xs)>1)[0]+1):
        a,b=r[0]-1,r[-1]+1
        for x in r:
            t=(x-a)/(b-a); rs[y,x]=(1-t)*S[y,a]+t*S[y,b]
P=6
for y,x in zip(*np.nonzero(vert&wallrows)):
    for k in (-5,5,-6,6,-7,7,-8,8):
        x2=x+k*P
        if not hole[y,x2]: rs[y,x]=S[y,x2]; break
out=harmonic(rs,S,vert)
g=harmonic(E,np.where(hole[...,None],out,S),grd)
out[grd]=g[grd]
rng=np.random.default_rng(5)
out[hole]+=rng.normal(0,1.3,(hole.sum(),3))
np.save(OUT+'clean.npy',out); np.save(OUT+'hole3.npy',hole)
O=Image.fromarray(np.clip(out,0,255).astype(np.uint8))
O.crop((800,370,1120,690)).resize((960,960),Image.LANCZOS).save(OUT+'clean_zoom.png')
O.crop((900,560,1060,680)).resize((640,480),Image.LANCZOS).save(OUT+'muffler_zoom.png')
