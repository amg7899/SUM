import sys, numpy as np
V0='/tmp/claude-0/-home-user/6d9233d9-a0fb-5afe-ae63-4ff593257588/scratchpad/video/'
sys.path.insert(0,V0+'inp'); sys.path.insert(0,V0+'hol')
from pm import complete
from h2lib import harmonic
from PIL import Image
from scipy import ndimage as ndi
D=V0
S=np.asarray(Image.open(D+'send2/Mobile-Klip-1-Snimka-2.jpg').convert('RGB')).astype(np.float32)
M0=np.asarray(Image.open(D+'send2/Mobile-Klip-1-Snimka-1.jpg').convert('RGB')).astype(np.float64)
H,W,_=S.shape; L=S.mean(2)
yy,xx=np.mgrid[0:H,0:W]
wall=np.load(D+'hol/mask_wall.npy'); grd=np.load(D+'hol/mask_grd.npy')
hole=wall|grd
lab=np.full((H,W),4,np.int32)
lab[(yy>=571)&(yy<578)]=1; lab[(yy>=578)&(yy<621)]=0; lab[(yy>=621)&(yy<684)]=2; lab[yy>=684]=3
A=np.eye(5,dtype=bool)
dv=[2,1,1,4,1]; dxm=[60,22,90,200,1]
src=np.zeros((H,W),bool)
src[571:578,1222:1312]=True; src[571:578,1359:1450]=True
src[578:621,1180:1470]=True; src[621:684,1175:1470]=True
src[684:746,1180:1476]=True; src[746:830,1090:1476]=True
src&=~((xx>1476)&(yy<760)&(L<95))
init=harmonic(S*0,S,hole).astype(np.float32)
res=complete(S,hole,lab,yy.astype(np.float32),A,dv,dxm,srcmask=src,hp=3,init=init,seed=3,final_mode=1)
out=res[0] if isinstance(res,tuple) else res
comp=harmonic(out,S,hole); comp=np.where(hole[...,None],comp,S.astype(np.float64))
# niche frame bottom border: straight interpolation across the old cable gap
rng=np.random.default_rng(1)
for (x0,x1) in ((1243,1277),(1380,1414)):
    for y in range(570,579):
        a=S[y,x0-1].astype(np.float64); b=S[y,x1].astype(np.float64)
        for x in range(x0,x1):
            t=(x-x0+1)/(x1-x0+1); comp[y,x]=(1-t)*a+t*b+rng.normal(0,2.0,3)
# lit gravel in front of the trailer: the empty plate + harmonic offset
lit=grd&(yy>=742)
el=np.zeros((H,W),bool)
el|=((xx-1468)/42.0)**2+((yy-777)/19.0)**2<1
el|=((xx-1185)/40.0)**2+((yy-783)/20.0)**2<1
lit|=el&(yy>=742)
g=harmonic(M0,comp,lit); comp[lit]=g[lit]
np.save(D+'hol/clean2.npy',comp)
F=Image.fromarray(np.clip(comp,0,255).astype(np.uint8))
Sb=Image.fromarray(S.astype(np.uint8))
box=(1140,690,1520,810)
c=Image.new('RGB',(760,490),'white'); c.paste(Sb.crop(box).resize((760,240),Image.LANCZOS),(0,0)); c.paste(F.crop(box).resize((760,240),Image.LANCZOS),(0,250)); c.save(D+'hol/cmp_ground.png')
F.crop((1140,460,1520,810)).resize((760,700),Image.LANCZOS).save(D+'hol/clean2_zoom.png')
