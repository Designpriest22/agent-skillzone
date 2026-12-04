# Layered PSD export for approaches C (monument) and D (film strips) — same artwork, one layer per element
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
from approaches import *
def new(): return Image.new('RGBA',(W,H),(0,0,0,0))
def save(L,name):
    out=Image.new('RGBA',(W,H),(0,0,0,255))
    for n,l in L: out.alpha_composite(l)
    out.convert('RGB').save(f'approach_{name}.png')
    psd=PSDImage.new('RGB',(W,H),color=(0,0,0))
    for n,l in L:
        bb=l.getbbox()
        if bb: psd.append(PixelLayer.frompil(l.crop(bb),psd,n,top=bb[1],left=bb[0]))
    psd.save(f'approach_{name}.psd'); print(name,len(L),'layers')
def grain_layer(amt,seed=1):
    g=np.random.default_rng(seed).normal(0,1,(H,W))
    return Image.fromarray(np.dstack([np.where(g>0,255,0)]*3+[np.clip(np.abs(g)*amt,0,255)]).astype(np.uint8),'RGBA')
def footer_layer():
    L=new(); footer(L,0); return L
def shade(y0,span,a):
    sh=np.clip((np.arange(H)-y0)/span,0,1)**1.2*a; L=np.zeros((H,W,4),np.uint8); L[...,3]=(sh[:,None]*255).astype(np.uint8); return Image.fromarray(L)

# ---------- C · MONUMENT
L=[]
bgL=Image.new('RGBA',(W,H),(8,5,6,255)); L.append(('Background - black',bgL))
f=np.asarray(fire).astype(np.float32); yy=np.arange(H)[:,None,None]; f[...,3]*=np.clip((yy-900)/900,0.0,1)[...,0]**1.4
L.append(('Fire',Image.fromarray(f.astype(np.uint8))))
OL=new(); od=ImageDraw.Draw(OL); fo=ImageFont.truetype(ANTON,700)
od.text((W/2,980),'BONFIRE',font=fo,fill=(214,22,29,255),stroke_width=7,stroke_fill=(214,22,29,255),anchor='mm'); od.text((W/2,980),'BONFIRE',font=fo,fill=(0,0,0,0),anchor='mm')
L.append(('Giant outline BONFIRE',OL))
rows=[([27,33,36,30,37,40],1060,420),([31,39,26,34,35],1320,520),([29,28,32,38],1640,660)]
for r,(ids,top,w) in enumerate(rows):
    xs=np.linspace(w*.45,W-w*.45,len(ids))
    for k,(i,cx) in enumerate(zip(ids,xs)):
        im=Image.open(f'cutouts/t{i}.png').convert('RGBA'); ch=min(im.height,int(im.width*1.25)); im=im.crop((0,0,im.width,ch))
        s=w/im.width; im=im.resize((w,int(ch*s)),Image.LANCZOS)
        ar=np.asarray(im).astype(np.float32); hh=ar.shape[0]; ar[...,3]*=np.clip((hh-np.arange(hh))/(hh*.25),0,1)[:,None]; im=Image.fromarray(ar.astype(np.uint8))
        rim=Image.new('RGBA',im.size,(255,70,20,0)); rim.putalpha(im.split()[3].filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(10)))
        T=new(); T.alpha_composite(rim,(int(cx-w/2),top)); T.alpha_composite(im,(int(cx-w/2),top)); L.append((f'Talent row {r+1}.{k+1}',T))
TT=new(); d=ImageDraw.Draw(TT)
for k in range(18,0,-1): text(d,'THE BONFIRE',W/2+k*.8,330+k*1.2,ANTON,300,(60+k*4,6,8,255),6)
L.append(('Title - 3D extrusion',TT)); TF=new(); text(ImageDraw.Draw(TF),'THE BONFIRE',W/2,330,ANTON,300,(226,40,30,255),6); L.append(('Title - THE BONFIRE',TF))
TE=new(); text(ImageDraw.Draw(TE),'EXPERIENCE',W/2,600,ANTON,170,CREAM,46); L.append(('Title - EXPERIENCE',TE))
LG=new(); LG.alpha_composite(logo('../logos/capital_block_party.png',120),(int(W/2-110),40)); L.append(('Logo - Capital Block Party',LG))
L.append(('Bottom shade',shade(2250,200,.9)))
FT=new(); footer(FT,2420); L.append(('Info + logos',FT)); L.append(('Grain',grain_layer(12)))
save(L,'C_monument')

# ---------- D · FILM STRIPS
L=[('Background - fire',fire.copy())]
def strip(ids):
    tw,th,g=380,460,18; Wd=len(ids)*(tw+g)+g+600; S=Image.new('RGBA',(Wd,th+120),INK); sd=ImageDraw.Draw(S)
    for x in range(10,Wd,48): sd.rounded_rectangle((x,16,x+26,40),5,fill=(60,50,50,255)); sd.rounded_rectangle((x,th+80,x+26,th+104),5,fill=(60,50,50,255))
    for k,i in enumerate(ids): S.alpha_composite(headcrop(i,tw,th),(300+g+k*(tw+g),60))
    return S
for n,(ids,cy,rot) in enumerate([([27,33,36,30,37],1080,-8),([31,28,39,34,40],1620,7),([26,29,35,32,38],2140,-6)]):
    s=strip(ids).rotate(rot,resample=Image.BICUBIC,expand=True); T=new(); shadowed(T,s,W/2-s.width/2,cy-s.height/2,24,(0,24),.8); L.append((f'Film strip {n+1}',T))
B=new(); b=charword('BONFIRE',1800); shadowed(B,b,W/2-b.width/2,140,20,(8,18),.8); L.append(('Title - BONFIRE charcoal',B))
TH=new(); tb=Image.new('RGBA',(380,120),RED); text(ImageDraw.Draw(tb),'THE',190,60,ANTON,96,INK,8); tb=torn(tb,6,10,3).rotate(8,expand=True); TH.alpha_composite(tb,(90,150)); L.append(('Tape - THE',TH))
EX=new(); eb=torn(Image.new('RGBA',(1300,170),CREAM),8,12,4); text(ImageDraw.Draw(eb),'EXPERIENCE',650,88,ANTON,140,INK,24); eb=eb.rotate(-3,expand=True); shadowed(EX,eb,W/2-eb.width/2,690,16,(8,14),.7); L.append(('Tape - EXPERIENCE',EX))
LG=new(); LG.alpha_composite(logo('../logos/capital_block_party.png',130),(W-330,40)); L.append(('Logo - Capital Block Party',LG))
L.append(('Bottom shade',shade(2330,180,.92)))
FT=new(); footer(FT,2430); L.append(('Info + logos',FT)); L.append(('Grain',grain_layer(12)))
save(L,'D_film_strips')
