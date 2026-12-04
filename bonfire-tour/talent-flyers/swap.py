import numpy as np, sys, os
PHOTO=os.environ.get('PHOTO','new_talent_photo.jpg'); NAME=os.environ.get('NAME',''); OUT=os.environ.get('OUT','bonfire_flyer_new_talent')
from PIL import Image, ImageFilter
from scipy import ndimage
from rembg import remove, new_session
S=new_session('isnet-general-use')
F=Image.open('ref_titanium_flyer.png').convert('RGB'); W,H=F.size; f=np.asarray(F).astype(np.float32)
yy,xx=np.mgrid[0:H,0:W]
# ---- 1. old person mask (limited to the photo area)
m=np.asarray(remove(F,session=S,only_mask=True)).astype(np.float32)/255
m*= (yy>1000)&(xx>480)&(xx<1640)&(yy<2600)
m=ndimage.binary_dilation(m>0.3,iterations=10)
m=ndimage.binary_fill_holes(m)
# ---- 2. text to keep that sits on the old person
r,g,b=f[...,0],f[...,1],f[...,2]
tit=(r>225)&(g>195)&(g<242)&(b>180)&(b<232)&(r-b>14)&(yy>1550)&(yy<2250)       # TITANIUM pink-cream
tit=ndimage.binary_closing(tit,iterations=2)
lab,n=ndimage.label(ndimage.binary_dilation(tit,iterations=2))
for sl,k in zip(ndimage.find_objects(lab),range(1,n+1)):
    if sl[0].start>1985 and sl[1].start>1560: tit[lab==k]=False   # 8PM-to-2AM pieces (same cream colour) stay
lum=f@np.array([.3,.59,.11]); tick=(lum>120)&(yy>2440)&(yy<2620)
pm_band=(yy>2430)              # ticket line
teal=(g>r+5)&(g>110)&(xx<760)&(yy>1880)&(yy<2430)
det=teal|(lum>140)&(((yy<1095)&(xx>600)&(xx<1600))|((xx<760)&(yy>1880)&(yy<2430))|((xx>1580)&(yy>1820)&(yy<2400)))
det=ndimage.binary_opening(det,iterations=1)
titD=ndimage.binary_dilation(tit,iterations=6)
if NAME: det=det&~titD
keep=((tit&m) if not NAME else np.zeros_like(tit))|det
keepA=ndimage.binary_dilation(keep,iterations=1).astype(np.float32)
if NAME: m=m|ndimage.binary_dilation(tit,iterations=6)
# ---- 3. fill old person area: row-wise interpolation from both sides, smoothed
fill=f.copy()
for y in range(H):
    row=m[y]
    if not row.any(): continue
    xs=np.where(~row)[0]
    if len(xs)==0: continue
    for c in range(3): fill[y,row,c]=np.interp(np.where(row)[0],xs,f[y,xs,c])
blurF=np.asarray(Image.fromarray(fill.astype(np.uint8)).filter(ImageFilter.GaussianBlur(25))).astype(np.float32)
mm=np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)[...,None]/255
base=f*(1-mm)+blurF*mm
base+=np.random.default_rng(1).normal(0,6,(H,W,1))*mm
Image.fromarray(np.clip(base,0,255).astype(np.uint8)).save('layer_background.png')
Image.fromarray(np.dstack([f,keepA*255]).astype(np.uint8),'RGBA').save('layer_text_over_photo.png')
# ---- 4. new person: cutout + halftone
P=Image.open(PHOTO).convert('RGB')
pa=np.asarray(remove(P,session=S,only_mask=True)).astype(np.float32)/255
pa=ndimage.binary_fill_holes(pa>0.5).astype(np.float32)
SC=float(sys.argv[1]) if len(sys.argv)>1 else 2.3; TX=int(sys.argv[2]) if len(sys.argv)>2 else 1130; TY=int(sys.argv[3]) if len(sys.argv)>3 else 1060
P=P.resize((int(P.width*SC),int(P.height*SC)),Image.LANCZOS); pa=np.asarray(Image.fromarray((pa*255).astype(np.uint8)).resize(P.size,Image.LANCZOS)).astype(np.float32)/255
L=np.asarray(P.convert('L')).astype(np.float32)/255
bl=np.asarray(Image.fromarray((L*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(40))).astype(np.float32)/255
L=np.clip(L+(L-bl)*1.3,0,1); sel=pa>.5; lo,hi=np.percentile(L[sel],[3,98]); L=np.clip((L-lo)/(hi-lo),0,1)
L=np.asarray(Image.fromarray((L*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)/255
h,w=L.shape; vy,vx=np.mgrid[0:h,0:w].astype(np.float32); cell=10; t=np.deg2rad(45)
u=(vx*np.cos(t)+vy*np.sin(t))/cell; v=(-vx*np.sin(t)+vy*np.cos(t))/cell
dist=np.hypot(u-np.floor(u)-.5,v-np.floor(v)-.5); ink=(dist<np.sqrt(np.clip(1-L,0,1))*0.72).astype(np.float32)
ink=np.maximum(ink,(L<0.12).astype(np.float32)); ink=np.where(L>0.93,0,ink)
INK=np.array([12,12,11.]); PAPER=np.array([242,236,226.])
col=PAPER*(1-ink[...,None])+INK*ink[...,None]
# head top of the new person
rows=np.where(pa.max(1)>.5)[0]; top=rows[0]; cols=np.where(pa[top:top+int(60*SC)].max(0)>.5)[0]; hx=cols.mean()
ox,oy=int(TX-hx),int(TY-top)
person=np.zeros((H,W,4),np.float32)
sx0,sy0=max(0,-ox),max(0,-oy); dx0,dy0=max(0,ox),max(0,oy); cw=min(w-sx0,W-dx0); ch=min(h-sy0,H-dy0)
person[dy0:dy0+ch,dx0:dx0+cw,:3]=col[sy0:sy0+ch,sx0:sx0+cw]; person[dy0:dy0+ch,dx0:dx0+cw,3]=pa[sy0:sy0+ch,sx0:sx0+cw]*255
Image.fromarray(person.astype(np.uint8),'RGBA').save('layer_new_photo.png')
# ---- 5. bottom shade like the original (dark smoky gradient over the body)
shade=np.clip((yy-1950)/550,0,1)**1.1*0.82*person[...,3]/255
Image.fromarray(np.dstack([np.full((H,W),20),np.full((H,W),16),np.full((H,W),15),shade*255]).astype(np.uint8),'RGBA').save('layer_bottom_shade.png')
# composite
out=Image.open('layer_background.png').convert('RGBA')
tk=(tick).astype(np.float32); Image.fromarray(np.dstack([f,tk*255]).astype(np.uint8),'RGBA').save('layer_ticket_line.png')
for k in ['layer_new_photo.png','layer_bottom_shade.png','layer_text_over_photo.png','layer_ticket_line.png']: out.alpha_composite(Image.open(k))
if NAME:
    from PIL import ImageDraw, ImageFont
    fnt=ImageFont.truetype('../fonts/PermanentMarker.ttf',230); T=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(T)
    bb=d.textbbox((0,0),NAME,font=fnt); tw=bb[2]-bb[0]
    if tw>1120: fnt=ImageFont.truetype('../fonts/PermanentMarker.ttf',int(230*1120/tw)); bb=d.textbbox((0,0),NAME,font=fnt); tw=bb[2]-bb[0]
    d.text((1060-tw/2-bb[0],2075-(bb[3]-bb[1])/2-bb[1]),NAME,font=fnt,fill=(250,228,214,255))
    T=T.rotate(-6,center=(1060,2075),resample=Image.BICUBIC)
    a=np.asarray(T).copy(); g=np.random.default_rng(3).random(a.shape[:2]); a[...,3]=(a[...,3]*(g>0.06)).astype(np.uint8)   # dry-marker speckle
    T=Image.fromarray(a); T.save('layer_name.png'); out.alpha_composite(T)
out.convert('RGB').save(OUT+'.png')
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
psd=PSDImage.new('RGB',(W,H),color=(0,0,0))
for name,k in [('Background + title + logos','layer_background.png'),('New talent photo (halftone)','layer_new_photo.png'),('Bottom shade on photo','layer_bottom_shade.png'),('Text over photo (name, venue, time)','layer_text_over_photo.png'),('Ticket line','layer_ticket_line.png')]+([('Name',"layer_name.png")] if NAME else []):
    im=Image.open(k).convert('RGBA'); bb=im.getbbox()
    if bb: psd.append(PixelLayer.frompil(im.crop(bb),psd,name,top=bb[1],left=bb[0]))
psd.save(OUT+'.psd'); print('ok')
