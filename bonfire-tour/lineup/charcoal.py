# Line-up poster: burnt-charcoal names on the fire background, layered PSD.
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
W,H=2160,2700; rng=np.random.default_rng(4)
ANTON='../fonts/Anton-Regular.ttf'; OSW='../fonts/Oswald-SemiBold.ttf'
def noise(f,seed,blur=None):
    r=np.random.default_rng(seed)
    n=Image.fromarray((r.random((max(2,int(f*H/W)),f))*255).astype(np.uint8)).resize((W,H),Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur or W/f*0.3))
    n=np.asarray(n).astype(np.float32)/255; return (n-n.mean())/(n.std()+1e-6)
N1=noise(140,1); N2=noise(40,2); RID=1-np.abs(noise(70,3)); RID2=1-np.abs(noise(160,5)); GR=rng.random((H,W)).astype(np.float32)
def blur(a,r): return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)/255
def erode(a,r): return np.asarray(Image.fromarray((a*255).astype(np.uint8)).filter(ImageFilter.MinFilter(r))).astype(np.float32)/255
def dilate(a,r): return np.asarray(Image.fromarray((a*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(r))).astype(np.float32)/255

def text_mask(rows):
    """rows: list of (text, y_center, size, max_w). Returns float mask."""
    im=Image.new('L',(W,H),0); d=ImageDraw.Draw(im)
    for txt,y,size,maxw in rows:
        f=ImageFont.truetype(ANTON,size); w=d.textlength(txt,font=f)
        if w>maxw: size=int(size*maxw/w); f=ImageFont.truetype(ANTON,size); w=d.textlength(txt,font=f)
        d.text((W/2,y),txt,font=f,fill=255,anchor='mm')
    return np.asarray(im).astype(np.float32)/255

def charcoal(M,heat=True):
    """Return list of RGBA layers (name, array) for burnt-charcoal text from mask M."""
    # rough, eroded, chipped edges
    S=(blur(M,2.2)+N1*0.10+(GR-0.5)*0.16>0.5).astype(np.float32)
    chips=(RID2>0.93)&(erode(S,9)<0.5)     # bites out of the edges only
    S[chips]=0
    S=blur(S,0.7)
    core=erode((S>0.5).astype(np.float32),7)
    yy=np.mgrid[0:H,0:W][0].astype(np.float32)
    # charcoal body: near-black with grain + grey ash streaks
    body=np.full((H,W,3),[22,17,17],np.float32)
    body+=((GR-0.5)*26)[...,None]
    ash=np.clip((RID-0.80)*5,0,1)*(GR>0.35)          # crackled ash skin
    body=body*(1-ash[...,None]*0.75)+np.array([128,118,110])*ash[...,None]*0.75
    body*= (0.88+0.12*np.clip(N2,-2,2)[...,None]*0.5)
    # ember cracks glowing inside the letters
    crk=np.clip((RID-0.965)*28,0,1)*core
    crkglow=blur(crk,3)*core*1.6
    ember=np.array([255,96,24],np.float32); hot=np.array([255,206,120],np.float32)
    body=body*(1-np.clip(crkglow,0,1)[...,None])+ember*np.clip(crkglow,0,1)[...,None]
    body=body*(1-crk[...,None])+hot*crk[...,None]
    # burning rim: thin band at the edge, orange -> hot, uneven
    rim=np.clip(S-blur(erode((S>0.5).astype(np.float32),5),1.5),0,1)*np.clip(0.45+0.7*(N2+1)/2,0,1)
    body=body*(1-rim[...,None])+(ember*0.6+hot*0.4)*rim[...,None]
    layers=[]
    if heat:   # red heat-haze behind the names: pushes the black flames back so the charcoal reads
        hz=blur(dilate((M>0.5).astype(np.float32),41),34)*0.92
        layers.append(('heat haze',np.dstack([np.full((H,W),206),np.full((H,W),22),np.full((H,W),27),hz*255])))
    sh=np.roll(np.roll(blur(S,9),12,0),6,1)*0.8
    layers.append(('soot shadow',np.dstack([np.full((H,W),10),np.full((H,W),4),np.full((H,W),5),sh*255])))
    gl=blur(rim,10)*1.3
    layers.append(('ember glow',np.dstack([np.full((H,W),255),np.full((H,W),110),np.full((H,W),30),np.clip(gl,0,1)*200])))
    layers.append(('charcoal',np.dstack([np.clip(body,0,255),S*255])))
    return layers

def cream_text(items):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    for txt,y,font,size,sp,col in items:
        f=ImageFont.truetype(font,size)
        if sp:  # letter-spaced
            ws=[d.textlength(c,font=f) for c in txt]; tot=sum(ws)+sp*(len(txt)-1); x=W/2-tot/2
            for c,wc in zip(txt,ws): d.text((x,y),c,font=f,fill=col,anchor='lm'); x+=wc+sp
        else: d.text((W/2,y),txt,font=f,fill=col,anchor='mm')
    a=np.asarray(im).astype(np.float32)
    sh=np.roll(np.roll(a[...,3],6,0),5,1)
    return np.dstack([np.full((H,W),20),np.full((H,W),7),np.full((H,W),8),sh*0.8]),a

# ---------------- content
VENUE=sys.argv[1] if len(sys.argv)>1 else 'HARROW PARK, ABUJA'
WHEN=sys.argv[2] if len(sys.argv)>2 else 'FRI 4TH DEC · 8PM – 2AM'
OUT=sys.argv[3] if len(sys.argv)>3 else 'bonfire_lineup_abuja'
D='  ·  '
title=text_mask([('LINE UP',560,330,1700)])
def fit(texts,size,maxw):
    d=ImageDraw.Draw(Image.new('L',(10,10)))
    return min(int(size*min(1,maxw/d.textlength(t,font=ImageFont.truetype(ANTON,size)))) for t in texts)
A1=D.join(['PSYCHO YP','EESKAY'])
A2=D.join(['TXMPO','TOMI OBANURE','TOYE']); A3=D.join(['RIICK','SYMBOBBY','SHAMZYDANE'])
D1=D.join(['TITANIUM','KINGEORGE']); D2=D.join(['DJ ILOS B','DJ BOBJAY'])
H1=D.join(['GOODY','SOUND','CURRY & SPICE']); H2=D.join(['AYO SANTOS','OBEY'])
s1=fit([A1],220,1800); s2=fit([A2,A3],150,1900); sd=fit([D1,D2],116,1700); sh=fit([H1,H2],100,1700)
names=text_mask([(A1,1010,s1,9e9),(A2,1210,s2,9e9),(A3,1385,s2,9e9),
 (D1,1650,sd,9e9),(D2,1790,sd,9e9),(H1,2040,sh,9e9),(H2,2165,sh,9e9)])
bg=np.asarray(Image.open('assets/fire_bg.png').convert('RGB').resize((W,H),Image.LANCZOS)).astype(np.float32)
LAY=[('Background - fire',np.dstack([bg,np.full((H,W),255)]))]
for n,a in charcoal(title,heat=False): LAY.append((f'Title LINE UP - {n}',a))
for n,a in charcoal(names): LAY.append((f'Names - {n}',a))
cream=(246,230,200,255)
sh,lab=cream_text([
 ('THE BONFIRE EXPERIENCE',330,OSW,50,16,cream),
 ('— ARTISTS —',830,OSW,48,14,cream),('— DJS —',1540,OSW,48,14,cream),('— HYPE —',1930,OSW,48,14,cream),
 (VENUE,2380,ANTON,96,5,cream),(WHEN,2484,OSW,52,8,cream),
 ('GET TICKETS AT MAINLANDBLOCKPARTY.COM',2564,OSW,36,10,cream)])
LAY.append(('Text shadow',sh)); LAY.append(('Kicker, section labels, venue, tickets',lab))
# logos
lg=Image.new('RGBA',(W,H),(0,0,0,0))
def put(path,h,x,y,inv=False):
    im=Image.open(path).convert('RGBA'); im=im.resize((int(im.width*h/im.height),h),Image.LANCZOS)
    if inv: a=np.asarray(im).copy(); a[...,:3]=255-a[...,:3]; im=Image.fromarray(a)
    lg.paste(im,(int(x-im.width/2),int(y)),im); return im.width
put('../logos/capital_block_party.png',170,W/2,48)
row=[('../logos/the_plug.png',86,False),('../logos/outlawville.png',82,True),('../logos/victony_wordmark.png',104,False)]
ws=[Image.open(p).size for p,_,_ in row]; widths=[w*h/hh for (w,hh),(p,h,_) in zip(ws,row)]; gap=70
x=W/2-(sum(widths)+gap*(len(row)-1))/2
for (p,h,inv),w in zip(row,widths): put(p,h,x+w/2,2636-h/2,inv); x+=w+gap
yy=np.mgrid[0:H,0:W][0].astype(np.float32)
shade=np.clip((yy-2300)/260,0,1)**1.3*0.82
LAY.insert([n for n,_ in LAY].index('Text shadow'),('Bottom smoke shade',np.dstack([np.full((H,W),14),np.full((H,W),6),np.full((H,W),7),shade*255])))
LAY.append(('Logos',np.asarray(lg).astype(np.float32)))
# composite
out=np.zeros((H,W,3),np.float32)
for n,a in LAY:
    al=a[...,3:4]/255; out=out*(1-al)+a[...,:3]*al
Image.fromarray(np.clip(out,0,255).astype(np.uint8)).save(OUT+'.png')
psd=PSDImage.new('RGB',(W,H),color=(0,0,0))
for n,a in LAY:
    im=Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGBA'); bb=im.getbbox()
    if bb: psd.append(PixelLayer.frompil(im.crop(bb),psd,n,top=bb[1],left=bb[0]))
psd.save(OUT+'.psd'); print('saved',OUT,len(LAY),'layers')
