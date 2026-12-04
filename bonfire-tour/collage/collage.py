import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
W,H=2160,2700; rng=np.random.default_rng(8)
A='../screens/assets/'; ANTON='../fonts/Anton-Regular.ttf'; OSW='../fonts/Oswald-SemiBold.ttf'
LAY=[]
bg=Image.open('../lineup/assets/fire_bg.png').convert('RGBA').resize((W,H),Image.LANCZOS); LAY.append(('Background - red fire',bg))
def piece(i,w,rot):
    im=Image.open(f'cutouts/t{i}.png').convert('RGBA'); a=np.asarray(im)[...,3]>128
    a=ndimage.binary_fill_holes(ndimage.binary_closing(a,iterations=3)); arr=np.asarray(im).copy(); arr[...,3]=np.maximum(arr[...,3],a*255); im=Image.fromarray(arr)
    ch=min(im.height,int(im.width*1.2)); im=im.crop((0,0,im.width,ch))
    s=w/im.width; im=im.resize((w,int(ch*s)),Image.LANCZOS)
    ar=np.asarray(im).astype(np.float32); hh=ar.shape[0]; f=np.clip((hh-np.arange(hh))/(hh*.12),0,1)[:,None]; ar[...,3]*=f; im=Image.fromarray(ar.astype(np.uint8))
    P=40; base=Image.new('RGBA',(im.width+2*P,im.height+2*P),(0,0,0,0)); base.paste(im,(P,P),im)
    al=base.split()[3]; d=al.filter(ImageFilter.MaxFilter(17))
    # fade bottom edge of border so the crop line isn't a hard cream bar
    da=np.asarray(d).astype(np.float32); da[im.height+P-6:,:]=0; d=Image.fromarray(da.astype(np.uint8))
    out=Image.new('RGBA',base.size,(0,0,0,0)); out.paste(Image.new('RGBA',base.size,(242,234,218,255)),(0,0),d); out.alpha_composite(base)
    return out.rotate(rot,resample=Image.BICUBIC,expand=True)
rows=[ # (image ids, center y of top, width)
 ([27,33,36,30,37],810,500),
 ([31,28,39,34,40],1120,560),
 ([26,29,35,32,38],1530,620)]
for r,(ids,top,w) in enumerate(rows):
    n=len(ids); xs=np.linspace(W/(n*2)-(40 if r!=1 else -110),W-W/(n*2)+(40 if r!=1 else -110),n) if r!=1 else np.linspace(300,W-300,n)
    for k,(i,cx) in enumerate(zip(ids,xs)):
        p=piece(i,w+int(rng.integers(-30,30)),float(rng.uniform(-3.5,3.5)))
        sh=Image.new('RGBA',p.size,(0,0,0,0)); sh.putalpha(p.split()[3].filter(ImageFilter.GaussianBlur(18)).point(lambda v:int(v*.7)))
        L=Image.new('RGBA',(W,H),(0,0,0,0)); y=int(top+rng.integers(-25,25))
        L.alpha_composite(Image.new('RGBA',(1,1)),(0,0)); L.paste(sh,(int(cx-p.width/2)+14,y+22),sh); L.alpha_composite(p,(int(cx-p.width/2),y))
        LAY.append((f'Talent {r+1}.{k+1}',L))
# bottom smoke shade
yy=np.arange(H)[:,None]*np.ones((1,W)); shade=np.clip((yy-2150)/260,0,1)**1.2*0.92
LAY.append(('Bottom shade',Image.fromarray(np.dstack([np.full((H,W),14),np.full((H,W),6),np.full((H,W),7),shade*255]).astype(np.uint8),'RGBA')))
# title: charcoal words (body + glow)
T=Image.new('RGBA',(W,H),(0,0,0,0)); G=Image.new('RGB',(W,H),(0,0,0))
def word(name,cx,cy,s):
    b=Image.open(f'{A}w_{name}_body.png'); g=Image.open(f'{A}w_{name}_glow.png')
    b=b.resize((int(b.width*s),int(b.height*s)),Image.LANCZOS); g=g.resize(b.size,Image.LANCZOS)
    sh=Image.new('RGBA',b.size,(0,0,0,0)); sh.putalpha(b.split()[3].filter(ImageFilter.GaussianBlur(14)).point(lambda v:int(v*.85)))
    x,y=int(cx-b.width/2),int(cy-b.height/2); T.alpha_composite(sh,(x+6,y+14)); T.alpha_composite(b,(x,y)); ga_=np.asarray(g).astype(np.float32)*(np.asarray(b.split()[3]).astype(np.float32)[...,None]>0); G.paste(Image.fromarray(np.maximum(np.asarray(G.crop((x,y,x+b.width,y+b.height))),ga_.astype(np.uint8))),(x,y))
sB=1340/1668; word('THE',W/2-1340/2-70,320,sB*.42); word('BONFIRE',W/2+90,330,sB); word('EXPERIENCE',W/2+20,660,1500/2345)
ga=np.asarray(G).astype(np.float32); glowA=np.clip(ga.max(2)/255*1.3,0,1)
TG=Image.fromarray(np.dstack([ga/np.maximum(glowA[...,None],1e-3)*0+ga,glowA*255]).astype(np.uint8),'RGBA')
LAY.append(('Title - charcoal',T)); LAY.append(('Title - ember glow',TG))
# logo top + info bottom
I=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(I)
def put(path,h,cx,y,inv=False):
    im=Image.open(path).convert('RGBA'); im=im.resize((int(im.width*h/im.height),h),Image.LANCZOS)
    if inv: a=np.asarray(im).copy(); a[...,:3]=255-a[...,:3]; im=Image.fromarray(a)
    I.alpha_composite(im,(int(cx-im.width/2),int(y))); return im.width
put('../logos/capital_block_party.png',130,W/2,30)
cream=(246,230,200,255)
def ctext(t,y,font,size,sp):
    f=ImageFont.truetype(font,size); ws=[d.textlength(c,font=f) for c in t]; x=W/2-(sum(ws)+sp*(len(t)-1))/2
    for c,wc in zip(t,ws): d.text((x+4,y+5),c,font=f,fill=(20,7,8,200),anchor='lm'); d.text((x,y),c,font=f,fill=cream,anchor='lm'); x+=wc+sp
ctext('HARROW PARK, ABUJA',2390,ANTON,104,6); ctext('FRI 4TH DEC · 8PM – 2AM',2496,OSW,52,8); ctext('GET TICKETS AT MAINLANDBLOCKPARTY.COM',2572,OSW,36,10)
row=[('../logos/the_plug.png',80,False),('../logos/outlawville.png',78,True),('../logos/victony_wordmark.png',100,False)]
ws=[Image.open(p).size[0]*h/Image.open(p).size[1] for p,h,_ in row]; x=W/2-(sum(ws)+70*2)/2
for (p,h,inv),w in zip(row,ws): put(p,h,x+w/2,2640-h/2,inv); x+=w+70
LAY.append(('Logos + info',I))
out=Image.new('RGBA',(W,H),(0,0,0,255))
for n,l in LAY: out.alpha_composite(l)
out.convert('RGB').save('bonfire_talents_collage.png')
psd=PSDImage.new('RGB',(W,H),color=(0,0,0))
for n,l in LAY:
    bb=l.getbbox()
    if bb: psd.append(PixelLayer.frompil(l.crop(bb),psd,n,top=bb[1],left=bb[0]))
psd.save('bonfire_talents_collage.psd'); print('ok',len(LAY))
