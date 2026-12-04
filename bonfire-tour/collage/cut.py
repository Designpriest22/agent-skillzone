import numpy as np, glob
from PIL import Image
from rembg import remove,new_session
S='/tmp/claude-0/-home-user-agent-skillzone/d0ba4cc2-415a-503a-8bdc-a3ac578a1168/images/'
sess=new_session('isnet-general-use')
for i in range(26,41):
    im=Image.open(f'{S}{i}.jpg').convert('RGB')
    m=np.asarray(remove(im,session=sess,only_mask=True)).astype(np.float32)/255
    # red background is distinctive: also exclude strongly red pixels
    a=np.asarray(im).astype(np.float32); red=(a[...,0]>150)&(a[...,1]<70)&(a[...,2]<80)
    m[red]=np.minimum(m[red],0.0)
    out=Image.fromarray(np.dstack([a,m*255]).astype(np.uint8),'RGBA'); bb=out.getbbox(); out=out.crop(bb)
    out.save(f'cutouts/t{i}.png'); print(i,out.size)
