import sys, numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
def key(src, dst, thr=28):
    A = np.array(Image.open(src).convert('RGB')).astype(np.int16)
    # estimate the background from the border and measure distance to it
    h, w = A.shape[:2]
    border = np.concatenate([A[:4].reshape(-1,3), A[-4:].reshape(-1,3), A[:, :4].reshape(-1,3), A[:, -4:].reshape(-1,3)])
    bg = np.median(border, 0)
    d = np.abs(A - bg).max(2).astype(np.float32)
    near = d < thr
    lab, n = ndi.label(near)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bgm = np.isin(lab, list(edge))
    # enclosed pockets of flat background
    for i in range(1, n + 1):
        if i in edge: continue
        m = lab == i
        if m.sum() > 350 and d[m].mean() < 10 and A[m].std() < 4: bgm |= m
    a = (~bgm).astype(np.float32)
    a = cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    soft = np.clip((d - 6) / (thr - 6), 0, 1)
    edgezone = cv2.dilate(bgm.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & (a > 0)
    a[edgezone] = soft[edgezone]
    a = cv2.GaussianBlur(a, (0, 0), 0.8)
    out = np.dstack([A.astype(np.uint8), (a * 255).astype(np.uint8)])
    Image.fromarray(out, 'RGBA').save(dst)
if __name__ == '__main__':
    for pair in sys.argv[1:]:
        s, d = pair.split('|'); key(s, d); print('keyed', d)
