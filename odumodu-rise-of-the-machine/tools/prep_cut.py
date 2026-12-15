# key white bg of restored render, crop full-body shots to upper body, save to ai_cut_fr
import sys, os, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from key_white import key
os.makedirs('ai_cut_fr', exist_ok=True)
for k in sys.argv[1:]:
    src = f'ai/{k}_fr.jpg' if os.path.exists(f'ai/{k}_fr.jpg') else f'ai/{k}_final.jpg'
    key(src, f'ai_cut_fr/{k}.png')
    im = Image.open(f'ai_cut_fr/{k}.png'); a = np.array(im)[..., 3]
    ys, xs = np.where(a > 40); y0, y1 = ys.min(), ys.max()
    # width of the figure in its upper half (shoulders), ignore stray pixels
    rows = a[y0:y0 + (y1 - y0) // 2] > 40
    wid = np.percentile(rows.sum(1), 90)
    hmax = int(wid * float(os.environ.get("CROPF", "1.35")))
    if y1 - y0 > hmax:
        im = im.crop((0, 0, im.width, min(im.height, y0 + hmax)))
        im.save(f'ai_cut_fr/{k}.png')
    print(k, src.split('/')[-1], im.size)
