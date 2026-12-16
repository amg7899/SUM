# 3-cable version of ground.py (client, 2026-12-16)
# Box set down on the ground in front of the hotel: Box from the retouched truck photo, empty car park behind
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
B='/tmp/claude-0/s/973182705433/scratchpad/box/'
T=np.asarray(Image.open(B+'BOX-truck-3cables.png').convert('RGB')).astype(np.float64)   # with loops
C=np.load(B+'clean.npy')                                                                     # no loops
E=np.asarray(Image.open('/home/user/SUM/video/old-cable-design/Box-empty-car-park.jpg').convert('RGB')).astype(np.float64)
H,W,_=E.shape; yy,xx=np.mgrid[0:H,0:W]
XL,XN,XR=815,832,1242          # far end-face edge, near corner, right end
YT,YV=318,504                  # top rail, last clean wall row on the truck (504+ is the dropside edge)
BOT=558                        # bottom of the Box in truck coordinates (hidden behind the dropside)
D=108                          # shift down so the Box stands on the ground (bottom at 666)
# --- Box layer in truck coordinates, rows YT-22 .. BOT
box=np.zeros((H,W,3)); a=np.zeros((H,W))
# visible part
m=np.zeros((H,W),bool); m[YT:YV,XN:XR+1]=True
# end face: top edge slants from (XN,YT) to (XL,330)
ef=(xx>=XL)&(xx<XN)&(yy<YV)&(yy>=330-(330-YT)*(xx-XL)/(XN-XL)); m|=ef
# lifting eyes: grey pixels against the blue sky
for x0,x1 in ((849,873),(1181,1207)):
    r=T[296:YT+1,x0:x1]; g=(r[...,2]-r[...,0])<38
    m[296:YT+1,x0:x1]|=g
box[m]=T[m]; a[m]=1.0
# hidden lower part: tile clean wall rows 486..505 downwards, darkening towards the ground
src=C[486:504]
prof=src.mean(0)
rngw=np.random.default_rng(3)
for y in range(YV,BOT-12):
    f=1.0-0.10*(y-YV)/(BOT-12-YV)
    row=prof*f+rngw.normal(0,1.2,prof.shape)
    sel=(np.arange(W)>=XL)&(np.arange(W)<=XR)
    box[y,sel]=row[sel]; a[y,sel]=1.0
# bottom rail: the top rail flipped
rail=T[YT+1:YT+13,XN:XR+1][::-1]*0.82
box[BOT-11:BOT+1,XN:XR+1]=rail; a[BOT-12:BOT+1,XN:XR+1]=1.0
# end face lower part continues the end-face columns, bottom edge slants up towards the far corner
for y in range(BOT-12,BOT+1):
    box[y,XL:XN]=C[490+(y%12),XL:XN]*0.75; a[y,XL:XN]=1.0
# shift onto the ground
L=np.zeros_like(box); A=np.zeros_like(a)
L[D:]=box[:-D]; A[D:]=a[:-D]
gy=BOT+D
# far bottom corner of the end face sits higher (below eye level): cut the triangle
cut=(xx>=XL)&(xx<XN)&(yy>gy-17*(XN-xx)/(XN-XL)); A[cut]=0
A=ndi.gaussian_filter(A,0.6)
# --- ground: contact shadow + soft occlusion + faint reflection on the wet asphalt
out=E.copy()
sh=np.zeros((H,W)); sh[gy-2:gy+4,XL+6:XR-4]=1.0
sh=ndi.gaussian_filter(sh,(3,6))*0.9
amb=np.zeros((H,W)); amb[gy-30:gy+6,XL-10:XR+12]=1.0
amb=ndi.gaussian_filter(amb,(10,22))*0.45
dark=np.clip(sh+amb,0,0.85)
out*=(1-dark)[...,None]
refl=np.zeros_like(L); n=90
refl[gy:gy+n]=L[gy-1:gy-1-n:-1]
ra=np.zeros((H,W)); ra[gy:gy+n]=A[gy-1:gy-1-n:-1]
fade=np.clip(1-(yy-gy)/n,0,1)*(yy>=gy)
refl=ndi.gaussian_filter(refl,(4,1.5,0)); ra=ndi.gaussian_filter(ra,(4,1.5))
w=(0.16*ra*fade)[...,None]
out=out*(1-w)+refl*w
out=out*(1-A[...,None])+L*A[...,None]
rng=np.random.default_rng(11); out+=rng.normal(0,0.8,out.shape)*(A>0.01)[...,None]
O=Image.fromarray(np.clip(out,0,255).astype(np.uint8))
O.save(B+'BOX-on-ground-3cables.png')
O.crop((700,380,1360,760)).save(B+'ground3_mid.png')
O.crop((790,600,1060,720)).resize((810,360),Image.LANCZOS).save(B+'ground3_zoom.png')
