# 3-cable version (client, 2026-12-16: one charger with one cable, the other with two). Draw the looped cables, plugs and grey holders on the cleaned Box photo (geometry of the Mobile frame, scale 0.72)
import numpy as np, cv2, sys
from PIL import Image
from scipy import ndimage as ndi
OUT='/tmp/claude-0/s/973182705433/scratchpad/box/'
img=np.load(OUT+'clean.npy').astype(np.float64)
def cr(pts,n=24):
    pts=np.asarray(pts,float); P=np.vstack([pts[0]*2-pts[1],pts,pts[-1]*2-pts[-2]]); out=[]
    for i in range(1,len(P)-2):
        p0,p1,p2,p3=P[i-1],P[i],P[i+1],P[i+2]
        for t in np.linspace(0,1,n,endpoint=False):
            t2,t3=t*t,t*t*t
            out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3))
    out.append(P[-2]); return np.array(out)
s=0.72; yo=466.0
def left(xo,xh):   # holder left of the outlet
    o=[(0,0),(-0.5,18),(-4,32),(-13,40.5)]; h=[(6,33),(1.5,17),(0.5,-2),(0,-17)]
    return cr([(xo+a*s,yo+b*s) for a,b in o]+[(xo-25*s,yo+41*s)]+[(xh+a*s,yo+b*s) for a,b in h])
def right(xo,xh):  # holder right of the outlet
    o=[(0,0),(0.5,18),(4,32),(14,40.5),(29,42.5)]; h=[(-19,40),(-8.5,30),(-2,14),(-0.4,-2),(0,-17)]
    return cr([(xo+a*s,yo+b*s) for a,b in o]+[(xh+a*s,yo+b*s) for a,b in h])
F1=(865.0,938.3); F2=(959.0,1032.3)
HW=10.0; PW=7.0
PL={'A1':F1[0]-HW/2-0.6,'B1':F2[0]-HW/2-0.4,'B2':F2[1]+HW/2+0.6}   # 3 cables: left charger one, right charger two
paths=[left(889.0,PL['A1']),left(983.0,PL['B1']),right(996.0,PL['B2'])]
X0,Y0,X1,Y1=830,405,1070,520; S4=4
cw,ch=(X1-X0)*S4,(Y1-Y0)*S4
def stroke(pts,th,dx=0.0,dy=0.0):
    m=np.zeros((ch,cw),np.uint8)
    q=np.round((pts+[dx,dy]-[X0,Y0])*S4*4).astype(np.int32)
    cv2.polylines(m,[q.reshape(-1,1,2)],False,255,thickness=max(1,int(round(th*S4))),lineType=cv2.LINE_AA,shift=2)
    return m
def rrect(x0,y0,x1,y1,r):
    m=np.zeros((ch,cw),np.uint8)
    a=[int((x0-X0)*S4),int((y0-Y0)*S4),int((x1-X0)*S4),int((y1-Y0)*S4)]; rr=max(1,int(r*S4))
    cv2.rectangle(m,(a[0]+rr,a[1]),(a[2]-rr,a[3]),255,-1); cv2.rectangle(m,(a[0],a[1]+rr),(a[2],a[3]-rr),255,-1)
    for cx,cy in ((a[0]+rr,a[1]+rr),(a[2]-rr,a[1]+rr),(a[0]+rr,a[3]-rr),(a[2]-rr,a[3]-rr)):
        cv2.circle(m,(cx,cy),rr,255,-1,lineType=cv2.LINE_AA)
    return m
def down(m): return cv2.resize(m.astype(np.float32)/255.0,(X1-X0,Y1-Y0),interpolation=cv2.INTER_AREA)
TH=4.8
core=np.zeros((ch,cw),np.uint8); hi=core.copy(); lo=core.copy()
for p in paths:
    core=np.maximum(core,stroke(p,TH)); hi=np.maximum(hi,stroke(p,1.1,-0.9,-1.0)); lo=np.maximum(lo,stroke(p,1.2,1.0,0.9))
HT,HB=422.0,437.0          # holder top/bottom
PT,PB=430.0,455.0          # plug (top hidden in the holder)
plug=np.zeros((ch,cw),np.uint8); plughi=plug.copy(); hol=plug.copy(); holhi=plug.copy(); ring=plug.copy(); lip=plug.copy()
for xp in PL.values():
    plug=np.maximum(plug,rrect(xp-PW/2,PT,xp+PW/2,PB,2.1))
    plughi=np.maximum(plughi,rrect(xp-PW/2+0.7,PT+2,xp-PW/2+1.9,PB-2,0.6))
    hol=np.maximum(hol,rrect(xp-HW/2,HT,xp+HW/2,HB,1.4))
    holhi=np.maximum(holhi,rrect(xp-HW/2+0.6,HT+0.4,xp+HW/2-0.6,HT+1.4,0.4))
    ring=np.maximum(ring,rrect(xp-PW/2,PB-9.2,xp+PW/2,PB-8.2,0.4))
    lip=np.maximum(lip,rrect(xp-HW/2,HB-1.1,xp+HW/2,HB,0.4))
core,hi,lo,plug,plughi,hol,holhi,ring,lip=map(down,(core,hi,lo,plug,plughi,hol,holhi,ring,lip))
hi*=core; lo*=core; plughi*=plug
reg=img[Y0:Y1,X0:X1].copy()
occ=np.maximum(np.maximum(core,plug),hol)
sh=np.zeros_like(occ); sh[2:,2:]=occ[:-2,:-2]
sh=ndi.gaussian_filter(sh,1.3)
reg*=(1-0.40*sh*(1-occ))[...,None]
def over(base,a,col): return base*(1-a[...,None])+np.array(col,float)[None,None,:]*a[...,None]
reg=over(reg,core,(25,25,28)); reg=over(reg,hi*0.55,(84,88,98)); reg=over(reg,lo*0.35,(10,10,12))
reg=over(reg,plug,(22,22,25)); reg=over(reg,plughi*0.5,(70,73,80)); reg=over(reg,ring*plug*0.45,(58,60,66))
reg=over(reg,hol,(66,68,73)); reg=over(reg,holhi*0.8,(140,142,148)); reg=over(reg,lip*0.6,(34,35,38))
a=np.clip(occ,0,1); rng=np.random.default_rng(7); reg+=rng.normal(0,1.6,reg.shape)*a[...,None]
img[Y0:Y1,X0:X1]=reg
out=np.clip(img,0,255).astype(np.uint8)
Image.fromarray(out).save(OUT+'BOX-truck-3cables.png')
Image.fromarray(out).crop((830,380,1070,560)).resize((960,720),Image.LANCZOS).save(OUT+'draw3_zoom.png')
