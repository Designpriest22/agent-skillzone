# Pre-render burnt-charcoal words as layered maps for the screen engine:
#   <w>_body.png  charcoal letters (RGBA)   <w>_glow.png  ember rim+cracks (RGB on black, for additive)
#   <w>_core.png  crack lines only (L)      <w>_mask.png  letter alpha (L)
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ANTON='../fonts/Anton-Regular.ttf'; SIZE=520
WORDS=['THE','BONFIRE','EXPERIENCE','PSYCHO','YP','EESKAY','TXMPO','TOMI','OBANURE','TOYE','RIICK','SYMBOBBY','SHAMZYDANE','TITANIUM','VICTONY']
def blur(a,r): return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)/255
def mfilt(a,f,r): return np.asarray(Image.fromarray((a*255).astype(np.uint8)).filter(f(r))).astype(np.float32)/255
def fbm(h,w,f,seed):
    r=np.random.default_rng(seed); n=Image.fromarray((r.random((max(2,int(f*h/w)),f))*255).astype(np.uint8)).resize((w,h),Image.BICUBIC).filter(ImageFilter.GaussianBlur(w/f*0.3))
    n=np.asarray(n).astype(np.float32)/255; return (n-n.mean())/(n.std()+1e-6)
for k,word in enumerate(WORDS):
    f=ImageFont.truetype(ANTON,SIZE); d=ImageDraw.Draw(Image.new('L',(10,10)))
    bb=d.textbbox((0,0),word,font=f); P=60
    w,h=bb[2]-bb[0]+2*P,bb[3]-bb[1]+2*P
    im=Image.new('L',(w,h),0); ImageDraw.Draw(im).text((P-bb[0],P-bb[1]),word,font=f,fill=255)
    M=np.asarray(im).astype(np.float32)/255
    rng=np.random.default_rng(100+k); GR=rng.random((h,w)).astype(np.float32)
    N1=fbm(h,w,max(8,w//16),k*7+1); N2=fbm(h,w,max(4,w//60),k*7+2); RID=1-np.abs(fbm(h,w,max(6,w//30),k*7+3)); RID2=1-np.abs(fbm(h,w,max(10,w//13),k*7+4))
    S=(blur(M,2.2)+N1*0.10+(GR-0.5)*0.16>0.5).astype(np.float32)
    S[(RID2>0.93)&(mfilt(S,ImageFilter.MinFilter,9)<0.5)]=0
    S=blur(S,0.7); core=mfilt((S>0.5).astype(np.float32),ImageFilter.MinFilter,7)
    body=np.full((h,w,3),[22,17,17],np.float32)+((GR-0.5)*26)[...,None]
    ash=np.clip((RID-0.80)*5,0,1)*(GR>0.35); body=body*(1-ash[...,None]*0.75)+np.array([128,118,110])*ash[...,None]*0.75
    crk=np.clip((RID-0.965)*28,0,1)*core
    rim=np.clip(S-blur(mfilt((S>0.5).astype(np.float32),ImageFilter.MinFilter,5),1.5),0,1)*np.clip(0.45+0.7*(N2+1)/2,0,1)
    glow=np.clip(blur(rim,8)*1.4+blur(crk,3)*core*1.6+rim+crk,0,1)
    gcol=np.array([255,96,24],np.float32)*(1-crk[...,None])+np.array([255,210,130],np.float32)*crk[...,None]
    Image.fromarray(np.dstack([np.clip(body,0,255),S*255]).astype(np.uint8),'RGBA').save(f'assets/w_{word}_body.png')
    Image.fromarray(np.clip(gcol*glow[...,None],0,255).astype(np.uint8)).save(f'assets/w_{word}_glow.png')
    Image.fromarray((S*255).astype(np.uint8)).save(f'assets/w_{word}_mask.png')
    print(word,w,h)
