# Bold collage v2: giant title behind heads, hero centre, bleeding front tier, tape-strip type
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
W,H=2160,2700; rng=np.random.default_rng(21)
A='../screens/assets/'; ANTON='../fonts/Anton-Regular.ttf'; OSW='../fonts/Oswald-SemiBold.ttf'
LAY=[]
def canvas(): return Image.new('RGBA',(W,H),(0,0,0,0))
# --- background: red + big halftone burst + splatter, fire at the bottom
bg=Image.open('../lineup/assets/fire_bg.png').convert('RGBA').resize((W,H),Image.LANCZOS)
LAY.append(('Background - red fire',bg))
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); s=34
r=np.hypot(xx-W/2,yy-1150)/1300; rad=np.clip(1-r,0,1)**1.4*s*.48
dots=(np.hypot(xx%s-s/2,yy%s-s/2)<rad).astype(np.float32)
LAY.append(('Halftone burst',Image.fromarray(np.dstack([np.full((H,W),120),np.full((H,W),6),np.full((H,W),10),dots*150]).astype(np.uint8),'RGBA')))
# --- giant charcoal BONFIRE (behind the heads)
def wordL(name,cx,cy,width,rot=0):
    b=Image.open(f'{A}w_{name}_body.png'); g=Image.open(f'{A}w_{name}_glow.png').convert('RGB')
    sc=width/b.width; b=b.resize((int(b.width*sc),int(b.height*sc)),Image.LANCZOS); g=g.resize(b.size,Image.LANCZOS)
    ga=np.asarray(g).astype(np.float32)*(np.asarray(b.split()[3])[...,None]>0); gl=Image.fromarray(np.dstack([ga,np.clip(ga.max(2)*1.3,0,255)]).astype(np.uint8),'RGBA')
    L=canvas(); sh=Image.new('RGBA',b.size,(0,0,0,0)); sh.putalpha(b.split()[3].filter(ImageFilter.GaussianBlur(20)).point(lambda v:int(v*.9)))
    for im,dx,dy in [(sh,10,22),(b,0,0),(gl,0,0)]:
        im=im.rotate(rot,resample=Image.BICUBIC,expand=True); L.alpha_composite(im,(int(cx-im.width/2+dx),int(cy-im.height/2+dy)))
    return L
LAY.append(('Title - BONFIRE (giant)',wordL('BONFIRE',W/2,470,2240,2)))
# --- die-cut portraits
def piece(i,w,rot,crop=1.2,border=17):
    im=Image.open(f'cutouts/t{i}.png').convert('RGBA'); a=np.asarray(im)[...,3]>128
    a=ndimage.binary_fill_holes(ndimage.binary_closing(a,iterations=3)); arr=np.asarray(im).copy(); arr[...,3]=np.maximum(arr[...,3],a*255); im=Image.fromarray(arr)
    ch=min(im.height,int(im.width*crop)); im=im.crop((0,0,im.width,ch)); sc=w/im.width; im=im.resize((w,int(ch*sc)),Image.LANCZOS)
    ar=np.asarray(im).astype(np.float32); hh=ar.shape[0]; ar[...,3]*=np.clip((hh-np.arange(hh))/(hh*.22),0,1)[:,None]**1.3; im=Image.fromarray(ar.astype(np.uint8))
    P=50; base=Image.new('RGBA',(im.width+2*P,im.height+2*P),(0,0,0,0)); base.paste(im,(P,P),im)
    d=np.asarray(base.split()[3].filter(ImageFilter.MaxFilter(border))).astype(np.float32); y0=int(P+hh*.72); y1=int(P+hh*.86); f=np.clip((y1-np.arange(d.shape[0]))/(y1-y0),0,1); d=(d*f[:,None]).astype(np.uint8)
    out=Image.new('RGBA',base.size,(0,0,0,0)); out.paste(Image.new('RGBA',base.size,(242,234,218,255)),(0,0),Image.fromarray(d)); out.alpha_composite(base)
    return out.rotate(rot,resample=Image.BICUBIC,expand=True)
def place(name,i,cx,top,w,rot,**k):
    p=piece(i,w,rot,**k); L=canvas()
    sh=Image.new('RGBA',p.size,(0,0,0,0)); sh.putalpha(p.split()[3].filter(ImageFilter.GaussianBlur(26)).point(lambda v:int(v*.8)))
    L.paste(sh,(int(cx-p.width/2)+18,int(top)+30),sh); L.alpha_composite(p,(int(cx-p.width/2),int(top)))
    LAY.append((name,L))
# back tier (heads break into BONFIRE)
for k,(i,cx,top,w,rot) in enumerate([(27,250,560,540,-7),(33,700,620,500,5),(36,1080,540,470,-2),(37,1460,610,500,-5),(30,1910,560,540,8)]):
    place(f'Back {k+1}',i,cx,top,w,rot)
# mid tier
for k,(i,cx,top,w,rot) in enumerate([(31,140,1040,700,6),(39,620,1060,620,-6),(34,1560,1060,600,7),(40,2040,1010,720,-6)]):
    place(f'Mid {k+1}',i,cx,top,w,rot)
place('Mid 5',26,1080,1120,640,-3)
# hero (Psycho YP) — biggest, centre
place('Hero - centre',28,1080,880,1240,-2,crop=1.0,border=23)
# front tier, bleeding off the sides
for k,(i,cx,top,w,rot) in enumerate([(29,170,1480,860,-9),(35,1990,1460,900,8),(32,720,1700,700,-5),(38,1450,1720,700,6)]):
    place(f'Front {k+1}',i,cx,top,w,rot)
# --- tape strips with type
def tape(text,cx,cy,size,rot,pad=34,font=ANTON,fill=(242,234,218,255),bgc=(14,10,11,255),sp=6):
    f=ImageFont.truetype(font,size); d0=ImageDraw.Draw(Image.new('L',(1,1)))
    ws=[d0.textlength(c,font=f) for c in text]; tw=int(sum(ws)+sp*(len(text)-1)); th=int(size*1.18)
    S=Image.new('RGBA',(tw+2*pad,th+pad),(0,0,0,0)); m=Image.new('L',S.size,0); md=ImageDraw.Draw(m); pts=[]
    for x in np.linspace(0,S.width,40): pts.append((x,abs(rng.normal(0,6))))
    for y in np.linspace(0,S.height,8): pts.append((S.width-abs(rng.normal(0,10)),y))
    for x in np.linspace(S.width,0,40): pts.append((x,S.height-abs(rng.normal(0,6))))
    for y in np.linspace(S.height,0,8): pts.append((abs(rng.normal(0,10)),y))
    md.polygon(pts,fill=255); S.paste(Image.new('RGBA',S.size,bgc),(0,0),m)
    d=ImageDraw.Draw(S); x=pad
    for c,wc in zip(text,ws): d.text((x,S.height/2),c,font=f,fill=fill,anchor='lm'); x+=wc+sp
    S=S.rotate(rot,resample=Image.BICUBIC,expand=True); L=canvas()
    sh=Image.new('RGBA',S.size,(0,0,0,0)); sh.putalpha(S.split()[3].filter(ImageFilter.GaussianBlur(14)).point(lambda v:int(v*.7)))
    L.paste(sh,(int(cx-S.width/2)+12,int(cy-S.height/2)+18),sh); L.alpha_composite(S,(int(cx-S.width/2),int(cy-S.height/2))); return L
LAY.append(('Tape - THE',tape('THE',300,135,96,8,bgc=(226,30,28,255),fill=(14,10,11,255))))
LAY.append(('Tape - EXPERIENCE',tape('EXPERIENCE',W/2,2190,230,-4,sp=10)))
# --- bottom shade + info
sh=np.clip((yy-2280)/220,0,1)**1.2*0.94
LAY.append(('Bottom shade',Image.fromarray(np.dstack([np.full((H,W),12),np.full((H,W),5),np.full((H,W),6),sh*255]).astype(np.uint8),'RGBA')))
I=canvas(); d=ImageDraw.Draw(I); cream=(246,230,200,255)
def put(path,h,cx,y,inv=False):
    im=Image.open(path).convert('RGBA'); im=im.resize((int(im.width*h/im.height),h),Image.LANCZOS)
    if inv: a=np.asarray(im).copy(); a[...,:3]=255-a[...,:3]; im=Image.fromarray(a)
    I.alpha_composite(im,(int(cx-im.width/2),int(y)))
put('../logos/capital_block_party.png',150,W-230,40)
def ctext(t,y,font,size,sp):
    f=ImageFont.truetype(font,size); ws=[d.textlength(c,font=f) for c in t]; x=W/2-(sum(ws)+sp*(len(t)-1))/2
    for c,wc in zip(t,ws): d.text((x,y),c,font=f,fill=cream,anchor='lm'); x+=wc+sp
ctext('HARROW PARK, ABUJA · FRI 4TH DEC · 8PM – 2AM',2420,ANTON,70,4); ctext('GET TICKETS AT MAINLANDBLOCKPARTY.COM',2510,OSW,38,10)
row=[('../logos/the_plug.png',78,False),('../logos/outlawville.png',74,True),('../logos/victony_wordmark.png',96,False)]
ws=[Image.open(p).size[0]*h/Image.open(p).size[1] for p,h,_ in row]; x=W/2-(sum(ws)+80*2)/2
for (p,h,inv),w in zip(row,ws): put(p,h,x+w/2,2610-h/2,inv); x+=w+80
LAY.append(('Logos + info',I))
# --- grain
g=rng.normal(0,1,(H,W)); LAY.append(('Grain',Image.fromarray(np.dstack([np.where(g>0,255,0)]*3+[np.clip(np.abs(g)*14,0,255)]).astype(np.uint8),'RGBA')))
out=Image.new('RGBA',(W,H),(0,0,0,255))
for n,l in LAY: out.alpha_composite(l)
out.convert('RGB').save('bonfire_talents_collage_v2.png')
psd=PSDImage.new('RGB',(W,H),color=(0,0,0))
for n,l in LAY:
    bb=l.getbbox()
    if bb: psd.append(PixelLayer.frompil(l.crop(bb),psd,n,top=bb[1],left=bb[0]))
psd.save('bonfire_talents_collage_v2.psd'); print('ok',len(LAY))
