import numpy as np, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
W,H=2160,2700; SRC='/tmp/claude-0/-home-user-agent-skillzone/d0ba4cc2-415a-503a-8bdc-a3ac578a1168/images/'
ANTON='../fonts/Anton-Regular.ttf'; OSW='../fonts/Oswald-SemiBold.ttf'; A='../screens/assets/'
IDS=list(range(26,41)); CREAM=(242,234,218,255); INK=(14,10,11,255); RED=(214,22,29,255)
def headcrop(i,w,h):
    im=Image.open(f'{SRC}{i}.jpg').convert('RGB'); a=np.asarray(Image.open(f'cutouts/t{i}.png'))[...,3]>128
    # cutout was cropped to its bbox: recover bbox in original via alpha on original size
    full=np.asarray(im).astype(int); red=(full[...,0]>150)&(full[...,1]<70)&(full[...,2]<80)
    rows=np.where((~red).mean(1)>0.04)[0]; top=rows[0] if len(rows) else 0
    cols=np.where((~red[top:top+int(im.height*.25)]).mean(0)>0.2)[0]; cx=cols.mean() if len(cols) else im.width/2
    ar=w/h; cw=min(im.width,int(im.height*.62*ar)); ch=int(cw/ar)
    x0=int(np.clip(cx-cw/2,0,im.width-cw)); y0=int(np.clip(top-ch*.06,0,im.height-ch))
    return im.crop((x0,y0,x0+cw,y0+ch)).resize((w,h),Image.LANCZOS).convert('RGBA')
def torn(im,amp=10,step=14,seed=0):
    r=np.random.default_rng(seed); w,h=im.size; m=Image.new('L',(w,h),0); p=[]
    for x in np.arange(0,w+1,step): p.append((x,abs(r.normal(0,amp))))
    for y in np.arange(0,h+1,step): p.append((w-abs(r.normal(0,amp)),y))
    for x in np.arange(w,-1,-step): p.append((x,h-abs(r.normal(0,amp))))
    for y in np.arange(h,-1,-step): p.append((abs(r.normal(0,amp)),y))
    ImageDraw.Draw(m).polygon(p,fill=255); out=Image.new('RGBA',(w,h),(0,0,0,0)); out.paste(im,(0,0),m); return out
def shadowed(C,im,x,y,blur=18,off=(12,18),a=.7):
    s=Image.new('RGBA',im.size,(0,0,0,0)); s.putalpha(im.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v:int(v*a)))
    C.alpha_composite(s,(int(x+off[0]),int(y+off[1]))); C.alpha_composite(im,(int(x),int(y)))
def charword(name,width):
    b=Image.open(f'{A}w_{name}_body.png'); g=Image.open(f'{A}w_{name}_glow.png').convert('RGB'); s=width/b.width
    b=b.resize((int(b.width*s),int(b.height*s)),Image.LANCZOS); g=g.resize(b.size,Image.LANCZOS)
    ga=np.asarray(g).astype(np.float32)*(np.asarray(b.split()[3])[...,None]>0)
    out=b.copy(); out.alpha_composite(Image.fromarray(np.dstack([ga,np.clip(ga.max(2)*1.3,0,255)]).astype(np.uint8),'RGBA')); return out
def text(d,t,cx,y,font,size,fill,sp=0,anchor='mm'):
    f=ImageFont.truetype(font,size); ws=[d.textlength(c,font=f) for c in t]; x=cx-(sum(ws)+sp*(len(t)-1))/2
    for c,wc in zip(t,ws): d.text((x,y),c,font=f,fill=fill,anchor='lm'); x+=wc+sp
def logo(path,h,inv=False):
    im=Image.open(path).convert('RGBA'); im=im.resize((int(im.width*h/im.height),h),Image.LANCZOS)
    if inv: a=np.asarray(im).copy(); a[...,:3]=255-a[...,:3]; im=Image.fromarray(a)
    return im
def footer(C,y,col=CREAM,venue=True):
    d=ImageDraw.Draw(C)
    text(d,'HARROW PARK, ABUJA · FRI 4TH DEC · 8PM – 2AM',W/2,y,ANTON,70,col,4)
    text(d,'GET TICKETS AT MAINLANDBLOCKPARTY.COM',W/2,y+88,OSW,38,col,10)
    row=[logo('../logos/the_plug.png',76),logo('../logos/outlawville.png',72,True),logo('../logos/victony_wordmark.png',94)]
    x=W/2-(sum(r.width for r in row)+160)/2
    for r in row: C.alpha_composite(r,(int(x),int(y+190-r.height/2))); x+=r.width+80
def grain(C,amt=14,seed=1):
    g=np.random.default_rng(seed).normal(0,1,(H,W))
    C.alpha_composite(Image.fromarray(np.dstack([np.where(g>0,255,0)]*3+[np.clip(np.abs(g)*amt,0,255)]).astype(np.uint8),'RGBA'))
fire=Image.open('../lineup/assets/fire_bg.png').convert('RGBA').resize((W,H),Image.LANCZOS)

# ---------------- A · EDITORIAL GRID: 5x3 contact sheet, black frame, huge cream title
def A_grid():
    C=Image.new('RGBA',(W,H),INK); d=ImageDraw.Draw(C)
    C.alpha_composite(logo('../logos/capital_block_party.png',130),(60,50))
    text(d,'THE',W-250,110,ANTON,120,RED,6)
    f=ImageFont.truetype(ANTON,460); d.text((W/2,370),'BONFIRE',font=f,fill=CREAM,anchor='mm')
    gx,gy,g=40,630,16; tw=(W-2*gx-4*g)//5; th=int(tw*1.18)
    for k,i in enumerate(IDS):
        r,c=divmod(k,5); t=headcrop(i,tw,th)
        if (r+c)%2: t=Image.fromarray(np.asarray(t)) 
        C.alpha_composite(t,(gx+c*(tw+g),gy+r*(th+g)))
    gb=gy+3*(th+g)
    d.rectangle((0,gb+4,W,gb+194),fill=RED); text(d,'EXPERIENCE',W/2,gb+99,ANTON,180,INK,30)
    footer(C,gb+290); grain(C,10); return C

# ---------------- B · PASTE-UP WALL: torn originals wheat-pasted everywhere, diagonal title band
def B_wall():
    C=Image.new('RGBA',(W,H),(30,22,22,255)); r=np.random.default_rng(5)
    order=IDS+IDS[:7]; spots=[]
    for k in range(len(order)):
        spots.append((r.uniform(-120,W-300),r.uniform(-150,H-500)))
    grid=[(x,y) for y in np.linspace(-120,2150,6) for x in np.linspace(-140,1700,4)]
    r.shuffle(grid)
    for k,(x,y) in enumerate(grid[:len(order)]):
        i=order[k]; w=int(r.uniform(560,760)); h=int(w*r.uniform(1.15,1.4))
        t=torn(headcrop(i,w,h),12,16,k).rotate(r.uniform(-9,9),resample=Image.BICUBIC,expand=True)
        shadowed(C,t,x+r.uniform(-40,40),y+r.uniform(-40,40),14,(8,12),.6)
        if r.random()<.6:
            tp=Image.new('RGBA',(150,46),(230,220,190,210)); tp=torn(tp,4,8,k+50).rotate(r.uniform(-40,40),expand=True); C.alpha_composite(tp,(int(x+r.uniform(0,w-100)),int(y-10)))
    # diagonal black band with title
    band=Image.new('RGBA',(W+800,760),(0,0,0,0)); bd=ImageDraw.Draw(band)
    band=torn(Image.new('RGBA',band.size,INK),14,18,99); bd=ImageDraw.Draw(band)
    text(bd,'THE BONFIRE',band.width/2,250,ANTON,330,CREAM,8); text(bd,'EXPERIENCE',band.width/2,560,ANTON,250,RED,40)
    band=band.rotate(-9,resample=Image.BICUBIC,expand=True); shadowed(C,band,W/2-band.width/2,1050-band.height/2,30,(0,30),.8)
    C.alpha_composite(logo('../logos/capital_block_party.png',150),(W-360,40))
    foot=torn(Image.new('RGBA',(W+60,420),INK),12,16,7); C.alpha_composite(foot,(-30,2300)); footer(C,2400)
    grain(C,14); return C

# ---------------- C · MONUMENT: black + fire, pyramid of halftone cutouts rising from the flames, red 3D-ish title
def C_monument():
    C=Image.new('RGBA',(W,H),(8,5,6,255))
    f=np.asarray(fire).astype(np.float32); yy=np.arange(H)[:,None,None]; f[...,:3]*=np.clip((yy-900)/900,0.0,1)**1.4; C.alpha_composite(Image.fromarray(f.astype(np.uint8)))
    d=ImageDraw.Draw(C)
    # giant outline BONFIRE behind
    fo=ImageFont.truetype(ANTON,700); OL=Image.new('RGBA',(W,H),(0,0,0,0)); od=ImageDraw.Draw(OL); od.text((W/2,980),'BONFIRE',font=fo,fill=(214,22,29,255),stroke_width=7,stroke_fill=(214,22,29,255),anchor='mm'); od.text((W/2,980),'BONFIRE',font=fo,fill=(0,0,0,0),anchor='mm'); C.alpha_composite(OL)
    rows=[([27,33,36,30,37,40],1060,420),([31,39,26,34,35],1320,520),([29,28,32,38],1640,660)]
    for ids,top,w in rows:
        n=len(ids); xs=np.linspace(w*.45,W-w*.45,n)
        for i,cx in zip(ids,xs):
            im=Image.open(f'cutouts/t{i}.png').convert('RGBA'); ch=min(im.height,int(im.width*1.25)); im=im.crop((0,0,im.width,ch))
            s=w/im.width; im=im.resize((w,int(ch*s)),Image.LANCZOS)
            ar=np.asarray(im).astype(np.float32); hh=ar.shape[0]; ar[...,3]*=np.clip((hh-np.arange(hh))/(hh*.25),0,1)[:,None]; im=Image.fromarray(ar.astype(np.uint8))
            rim=Image.new('RGBA',im.size,(255,70,20,0)); rim.putalpha(im.split()[3].filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(10)))
            C.alpha_composite(rim,(int(cx-w/2),top)); C.alpha_composite(im,(int(cx-w/2),top))
    # top title: red stacked
    for k in range(18,0,-1): text(d,'THE BONFIRE',W/2+k*.8,330+k*1.2,ANTON,300,(60+k*4,6,8,255),6)
    text(d,'THE BONFIRE',W/2,330,ANTON,300,(226,40,30,255),6)
    text(d,'EXPERIENCE',W/2,600,ANTON,170,CREAM,46)
    C.alpha_composite(logo('../logos/capital_block_party.png',120),(int(W/2-110),40))
    sh=np.clip((np.arange(H)-2250)/200,0,1)**1.2*.9; L=np.zeros((H,W,4),np.uint8); L[...,3]=(sh[:,None]*255).astype(np.uint8); C.alpha_composite(Image.fromarray(L))
    footer(C,2420); grain(C,12); return C

# ---------------- D · FILM STRIPS: three diagonal contact strips crossing the poster, charcoal title
def D_strips():
    C=fire.copy(); d=ImageDraw.Draw(C)
    def strip(ids,seed):
        tw,th,g=380,460,18; Wd=len(ids)*(tw+g)+g+600; S=Image.new('RGBA',(Wd,th+120),INK); sd=ImageDraw.Draw(S)
        for x in range(10,Wd,48): sd.rounded_rectangle((x,16,x+26,40),5,fill=(60,50,50,255)); sd.rounded_rectangle((x,th+80,x+26,th+104),5,fill=(60,50,50,255))
        for k,i in enumerate(ids): S.alpha_composite(headcrop(i,tw,th),(300+g+k*(tw+g),60))
        return S
    for ids,cy,rot in [([27,33,36,30,37],1080,-8),([31,28,39,34,40],1620,7),([26,29,35,32,38],2140,-6)]:
        s=strip(ids,cy).rotate(rot,resample=Image.BICUBIC,expand=True); shadowed(C,s,W/2-s.width/2,cy-s.height/2,24,(0,24),.8)
    b=charword('BONFIRE',1800); shadowed(C,b,W/2-b.width/2,140,20,(8,18),.8)
    tb=Image.new('RGBA',(380,120),RED); tdd=ImageDraw.Draw(tb); text(tdd,'THE',190,60,ANTON,96,INK,8); tb=torn(tb,6,10,3).rotate(8,expand=True); C.alpha_composite(tb,(90,150))
    eb=torn(Image.new('RGBA',(1300,170),CREAM),8,12,4); ed=ImageDraw.Draw(eb); text(ed,'EXPERIENCE',650,88,ANTON,140,INK,24); eb=eb.rotate(-3,expand=True); shadowed(C,eb,W/2-eb.width/2,690,16,(8,14),.7)
    C.alpha_composite(logo('../logos/capital_block_party.png',130),(W-330,40))
    sh=np.clip((np.arange(H)-2330)/180,0,1)*.92; L=np.zeros((H,W,4),np.uint8); L[...,3]=(sh[:,None]*255).astype(np.uint8); C.alpha_composite(Image.fromarray(L))
    footer(C,2430); grain(C,12); return C

if __name__=='__main__':
  for name,fn in [('A_grid',A_grid),('B_pasteup_wall',B_wall),('C_monument',C_monument),('D_film_strips',D_strips)]:
    fn().convert('RGB').save(f'approach_{name}.png'); print(name)
