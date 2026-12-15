import sys, os
os.environ['U2NET_HOME'] = sys.argv[3]
from rembg import remove, new_session
from PIL import Image
import numpy as np
src, dst, _, model = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
keys = sys.argv[5].split(',')
os.makedirs(dst, exist_ok=True)
sess = new_session(model)
for k in keys:
    im = Image.open(f'{src}/{k}.jpg').convert('RGB')
    sc = min(1.0, 2000 / max(im.size))
    im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
    out = remove(im, session=sess, alpha_matting=False, post_process_mask=True)
    out.save(f'{dst}/{k}.png')
    print(k, out.size, flush=True)
