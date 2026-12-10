"""Collage substrates: papers, concrete wall, grain, halftone dots, tape,
spray splatter, torn-edge alpha. Baked once; referenced by the flyers.
Run: python3 tools/textures.py"""
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
OUT = 'assets/tex/'
import os; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

def fbm(h, w, octaves=6, seed=1):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w)); amp = 1.0; tot = 0
    for o in range(octaves):
        s = 2 ** o
        n = r.random((max(2, h//(2**(octaves-o))), max(2, w//(2**(octaves-o)))))
        n = np.asarray(Image.fromarray((n*255).astype('uint8')).resize((w, h), Image.BILINEAR), float)/255
        out += amp*n; tot += amp; amp *= 0.5
    return out/tot

def save(a, name, mode=None, q=92):
    im = a if isinstance(a, Image.Image) else Image.fromarray(a.astype('uint8'), mode)
    p = OUT+name
    if p.endswith('.jpg'): im.convert('RGB').save(p, quality=q)
    else: im.save(p)
    print('  ->', name, im.size)

H = W = 1400
# --- newsprint / off-white paper ---
base = fbm(H, W, 6, 2)
tone = 236 + (base-0.5)*16
fibre = fbm(H, W, 7, 5); tone -= (fibre>0.72)*10
specks = rng.random((H, W)) > 0.9985
tone = tone[...,None]*np.array([1.0,0.995,0.965])
tone = np.clip(tone,0,255); tone[specks] = [60,56,50]
save(tone, 'paper-news.jpg', q=90)

# --- warm kraft paper ---
k = fbm(H, W, 6, 11)
kt = np.clip(198+(k-0.5)*30,0,255)[...,None]*np.array([1.0,0.86,0.66])
kt = np.clip(kt + (fbm(H,W,7,12)[...,None]-0.5)*14,0,255)
save(kt, 'paper-kraft.jpg', q=90)

# --- distressed concrete wall ---
w1 = fbm(H, W, 7, 21); w2 = fbm(H, W, 5, 22)
wall = 150 + (w1-0.5)*70 + (w2-0.5)*34
# cracks & stains
stain = (fbm(H,W,4,23)>0.68)*(-22); wall += stain
grime = (fbm(H,W,6,24)); wall -= (grime>0.8)*30
wallrgb = np.clip(wall,20,235)[...,None]*np.array([1.0,0.99,0.96])
# scattered dark specks / drips
sp = rng.random((H,W))>0.9975; wallrgb[sp]=[40,38,36]
save(np.clip(wallrgb,0,255), 'wall.jpg', q=90)

# --- fine film grain (tileable-ish overlay, grey, for multiply/overlay) ---
g = rng.normal(128, 46, (700,700))
save(np.clip(g,0,255)[...,None].repeat(3,2), 'grain.jpg', q=86)

# --- halftone dot overlay (transparent PNG, dark dots) ---
cell=6; hh=ww=720
yy,xx=np.mgrid[0:hh,0:ww].astype(float)
a=np.deg2rad(15); u=(xx*np.cos(a)+yy*np.sin(a))/cell; v=(-xx*np.sin(a)+yy*np.cos(a))/cell
d=np.hypot(u-np.round(u),v-np.round(v))/.7071
dot=(d<0.42).astype(float)
alpha=(dot*150).astype('uint8')
rgba=np.dstack([np.zeros((hh,ww,3),'uint8'),alpha])
save(rgba,'dots.png')

# --- tape strip (translucent, slightly yellow, torn ends) ---
tw,th=360,96
tape=np.zeros((th,tw,4),'uint8')
tape[...,:3]=[230,224,196]; tape[...,3]=120
# torn ends via noise alpha
edge=fbm(th,tw,4,33)
mask=np.ones((th,tw))
for x in range(tw):
    if x<18 or x>tw-18:
        thr=(18-x)/18 if x<18 else (x-(tw-18))/18
        mask[:,x]=(edge[:,x]>thr*0.8)
tape[...,3]=(tape[...,3]*mask).astype('uint8')
# subtle streaks
streak=(fbm(th,tw,5,34)[...,None]*20).astype('uint8')
tape[...,:3]=np.clip(tape[...,:3].astype(int)-streak,0,255).astype('uint8')
save(tape,'tape.png')

# --- spray splatter (burgundy + black specks) PNG ---
S=900; spl=np.zeros((S,S,4),'uint8')
img=Image.fromarray(spl,'RGBA'); dr=ImageDraw.Draw(img)
for col,n,rmax in [((120,14,28),1400,7),((18,16,16),900,5),((230,200,40),400,4)]:
    for _ in range(n):
        cx,cy=rng.random()*S,rng.random()*S
        # cluster toward centre-ish for a thrown look
        r=rng.random()*rmax+0.6
        a=int(200*(1-(abs(cx-S/2)+abs(cy-S/2))/(1.4*S)))
        a=max(0,min(220,a))
        dr.ellipse([cx-r,cy-r,cx+r,cy+r],fill=col+(a,))
save(img,'splatter.png')

print('textures done.')
