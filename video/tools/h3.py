import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
D='/tmp/claude-0/-home-user/6d9233d9-a0fb-5afe-ae63-4ff593257588/scratchpad/video/'
img=np.load(D+'hol/clean2.npy').astype(np.float64)
orig=np.asarray(Image.open(D+'send2/Mobile-Klip-1-Snimka-2.jpg').convert('RGB')).astype(np.float64)
H,W,_=img.shape
L=orig.mean(2)
# exact outlet x: darkest columns just under the charger glands
outs=[]
for a,b in ((1245,1260),(1260,1275),(1383,1397),(1397,1411)):
    prof=L[562:569,a:b].mean(0); outs.append(a+int(np.argmin(prof)))
print('outlets',outs)
xa1,xa2,xb1,xb2=outs
def cr(pts,n=24):
    pts=np.asarray(pts,float); P=np.vstack([pts[0]*2-pts[1],pts,pts[-1]*2-pts[-2]]); out=[]
    for i in range(1,len(P)-2):
        p0,p1,p2,p3=P[i-1],P[i],P[i+1],P[i+2]
        for t in np.linspace(0,1,n,endpoint=False):
            t2,t3=t*t,t*t*t
            out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3))
    out.append(P[-2]); return np.array(out)
PL={'A1':1208.0,'A2':1327.0,'B1':1345.0,'B2':1464.0}
paths=[
 cr([(xa1,568),(xa1-0.5,586),(xa1-4,600),(xa1-13,608.5),(xa1-25,609),(1214,601),(1209.5,585),(1208.5,566),(PL['A1'],551)]),
 cr([(xa2,568),(xa2+0.5,586),(xa2+4,600),(xa2+14,608.5),(1294,610.5),(1308,608),(1318.5,598),(1325,582),(1326.6,566),(PL['A2'],551)]),
 cr([(xb1,568),(xb1-0.5,586),(xb1-4,600),(xb1-13,608.5),(1365,609.5),(1354,603),(1347.5,588),(1345.6,568),(PL['B1'],551)]),
 cr([(xb2,568),(xb2+0.5,586),(xb2+4,600),(xb2+14,608.5),(1432,610.5),(1447,608),(1457.5,598),(1462.5,582),(1463.8,566),(PL['B2'],551)]),
]
# canvas, 4x supersampled
X0,Y0,X1,Y1=1180,495,1500,650; S4=4
cw,ch=(X1-X0)*S4,(Y1-Y0)*S4
def stroke(pts,th,dx=0.0,dy=0.0):
    m=np.zeros((ch,cw),np.uint8)
    q=np.round((pts+[dx,dy]-[X0,Y0])*S4*4).astype(np.int32)   # extra x4 via shift=2
    cv2.polylines(m,[q.reshape(-1,1,2)],False,255,thickness=int(round(th*S4)),lineType=cv2.LINE_AA,shift=2)
    return m
def rrect(x0,y0,x1,y1,r):
    m=np.zeros((ch,cw),np.uint8)
    a=[int((x0-X0)*S4),int((y0-Y0)*S4),int((x1-X0)*S4),int((y1-Y0)*S4)]; rr=int(r*S4)
    cv2.rectangle(m,(a[0]+rr,a[1]),(a[2]-rr,a[3]),255,-1); cv2.rectangle(m,(a[0],a[1]+rr),(a[2],a[3]-rr),255,-1)
    for cx,cy in ((a[0]+rr,a[1]+rr),(a[2]-rr,a[1]+rr),(a[0]+rr,a[3]-rr),(a[2]-rr,a[3]-rr)):
        cv2.circle(m,(cx,cy),rr,255,-1,lineType=cv2.LINE_AA)
    return m
def down(m): return cv2.resize(m.astype(np.float32)/255.0,(X1-X0,Y1-Y0),interpolation=cv2.INTER_AREA)
TH=6.4
core=np.zeros((ch,cw),np.uint8); hi=np.zeros((ch,cw),np.uint8); lo=np.zeros((ch,cw),np.uint8)
for p in paths:
    core=np.maximum(core,stroke(p,TH))
    hi=np.maximum(hi,stroke(p,1.5,-1.25,-1.35))
    lo=np.maximum(lo,stroke(p,1.6,1.4,1.2))
plug=np.zeros((ch,cw),np.uint8); plughi=np.zeros((ch,cw),np.uint8); hol=np.zeros((ch,cw),np.uint8); holhi=np.zeros((ch,cw),np.uint8)
for k,xp in PL.items():
    plug=np.maximum(plug,rrect(xp-5.6,519,xp+5.6,553,3.0))
    plughi=np.maximum(plughi,rrect(xp-4.6,522,xp-2.9,550,0.8))
    hol=np.maximum(hol,rrect(xp-8.2,509,xp+8.2,530,2.0))
    holhi=np.maximum(holhi,rrect(xp-7.4,509.6,xp+7.4,511.0,0.6))
core,hi,lo,plug,plughi,hol,holhi=map(down,(core,hi,lo,plug,plughi,hol,holhi))
hi*=core; lo*=core; plughi*=plug
reg=img[Y0:Y1,X0:X1].copy()
# soft shadow of cables, plugs and holsters on the wall
occ=np.maximum(np.maximum(core,plug),hol)
sh=np.zeros_like(occ); sh[3:,2:]=occ[:-3,:-2]
sh=ndi.gaussian_filter(sh,1.8)
reg*=(1-0.40*sh*(1-occ))[...,None]
def over(base,a,col):
    return base*(1-a[...,None])+np.array(col,float)[None,None,:]*a[...,None]
reg=over(reg,core,(25,25,28))
reg=over(reg,hi*0.55,(84,88,98))
reg=over(reg,lo*0.35,(10,10,12))
reg=over(reg,plug,(22,22,25))
reg=over(reg,plughi*0.5,(70,73,80))
# grip ring on each plug
ring=np.zeros((ch,cw),np.uint8)
for xp in PL.values(): ring=np.maximum(ring,rrect(xp-5.6,540.2,xp+5.6,541.6,0.5))
reg=over(reg,down(ring)*plug*0.45,(58,60,66))
reg=over(reg,hol,(66,68,73))
reg=over(reg,holhi*0.8,(140,142,148))
lip=np.zeros((ch,cw),np.uint8)
for xp in PL.values(): lip=np.maximum(lip,rrect(xp-8.2,528.6,xp+8.2,530.2,0.5))
reg=over(reg,down(lip)*0.6,(34,35,38))
# grain on the drawn parts
a=np.clip(np.maximum(np.maximum(core,plug),hol),0,1)
rng=np.random.default_rng(7)
reg+=rng.normal(0,1.6,reg.shape)*a[...,None]
img[Y0:Y1,X0:X1]=reg
out=np.clip(img,0,255).astype(np.uint8)
Image.fromarray(out).save(D+'send2/Mobile-Chast-1-Snimka-2.jpg',quality=95,subsampling=0)
Image.fromarray(out).crop((1140,460,1520,810)).resize((760,700),Image.LANCZOS).save(D+'hol/final_zoom.png')
Image.fromarray(out).resize((1280,720),Image.LANCZOS).save(D+'hol/final_1280.jpg',quality=92)
