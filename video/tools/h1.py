import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import scipy.sparse as sp, scipy.sparse.linalg as spl
D='/tmp/claude-0/-home-user/6d9233d9-a0fb-5afe-ae63-4ff593257588/scratchpad/video/'
S=np.asarray(Image.open(D+'send2/Mobile-Klip-1-Snimka-2.jpg').convert('RGB')).astype(np.float64)
M0=np.asarray(Image.open(D+'send2/Mobile-Klip-1-Snimka-1.jpg').convert('RGB')).astype(np.float64)
H,W,_=S.shape
L=S.mean(2)
yy,xx=np.mgrid[0:H,0:W]

def harmonic(src, tgt, mask):
    """src + Laplace-interpolated (tgt-src) inside mask, boundary values from outside the mask."""
    ys,xs=np.nonzero(mask); n=len(ys)
    idx=-np.ones(mask.shape,int); idx[ys,xs]=np.arange(n)
    d=tgt-src
    rows=[];cols=[];vals=[]; b=np.zeros((n,3))
    for i,(y,x) in enumerate(zip(ys,xs)):
        cnt=0
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
            y2,x2=y+dy,x+dx
            if not(0<=y2<H and 0<=x2<W): continue
            cnt+=1
            j=idx[y2,x2]
            if j>=0: rows.append(i); cols.append(j); vals.append(-1.0)
            else: b[i]+=d[y2,x2]
        rows.append(i); cols.append(i); vals.append(float(cnt))
    A=sp.csr_matrix((vals,(rows,cols)),shape=(n,n))
    out=src.copy()
    for c in range(3):
        out[ys,xs,c]=src[ys,xs,c]+spl.spsolve(A,b[:,c])
    return out

# ---- masks
wall=np.zeros((H,W),bool)
wall[571:684,1244:1276]=True; wall[571:684,1381:1413]=True
# ground: vertical parts + the curves and plugs lying on the gravel (thin dark structures)
medH=ndi.median_filter(L,size=(1,41)); medV=ndi.median_filter(L,size=(41,1))
thin=(np.maximum(medH,medV)-L>18)
G=np.zeros((H,W),bool); G[700:806,1150:1280]=True; G[700:806,1377:1508]=True
legs=((yy>=684)&(yy<760)&(((xx>=1246)&(xx<1274))|((xx>=1383)&(xx<1411))))
cand=(thin&G)|legs
cand=ndi.binary_closing(cand,structure=np.ones((3,3)))
lab,n=ndi.label(cand)
ids=np.unique(lab[legs&(lab>0)])
grd=np.isin(lab,ids)
grd=ndi.binary_dilation(grd,iterations=3)
sh=np.zeros_like(grd); sh[3:]=grd[:-3]          # the soft shadow just below each cable
grd=(grd|sh)&(yy>=684)
grd&=~((xx>1476)&(yy<760)&(L<95))
print('mask px', wall.sum(), grd.sum())
# ---- wall: row shift by rib periods, then harmonic correction
P=19.3; rs=S.copy()
ys,xs=np.nonzero(wall)
for y,x in zip(ys,xs):
    for k in (-2,2,-3,3):
        xf=x+k*P; x0=int(np.floor(xf)); a=xf-x0
        if not wall[y,x0] and not wall[y,x0+1]:
            rs[y,x]=(1-a)*S[y,x0]+a*S[y,x0+1]; break
out=S.copy()
hw=harmonic(rs,S,wall); out[wall]=hw[wall]
# ---- ground: empty plate + harmonic offset to S at the mask boundary
rg=S.copy()
ys,xs=np.nonzero(grd)
for y,x in zip(ys,xs):
    for sft in (-64,64,-96,96,-128,128):
        x2=x+sft
        if 0<=x2<W and not grd[y,x2] and not (x2>1476 and y<760 and L[y,x2]<95):
            rg[y,x]=S[y,x2]; break
hg=harmonic(rg,S,grd); out[grd]=hg[grd]
np.save(D+'hol/clean.npy',out); np.save(D+'hol/mask_wall.npy',wall); np.save(D+'hol/mask_grd.npy',grd)
Image.fromarray(np.clip(out,0,255).astype(np.uint8)).crop((1140,460,1520,810)).resize((760,700),Image.LANCZOS).save(D+'hol/clean_zoom.png')
