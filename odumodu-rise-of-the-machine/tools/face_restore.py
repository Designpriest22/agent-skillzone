"""Restore the real face from the original photo onto an AI cyborg render (keeps chrome/eye/lighting)."""
import sys, numpy as np, cv2, dlib
from PIL import Image
M = sys.argv[1]
det_hog = dlib.get_frontal_face_detector()
det_cnn = dlib.cnn_face_detection_model_v1(M + '/mmod_human_face_detector.dat')
pred = dlib.shape_predictor(M + '/shape_predictor_68_face_landmarks.dat')

def _lm1(img):
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    for up in (0, 1):
        r = [d.rect for d in det_cnn(img, up)] or list(det_hog(g, up))
        r = [b for b in r if b.width() > img.shape[1] * 0.12]
        if r:
            b = max(r, key=lambda b: b.width() * b.height())
            s = pred(img, b)
            return np.array([[p.x, p.y] for p in s.parts()], np.float32)
    return None

def hint_landmarks(O, A, lo):
    # renders keep the photo's pose: locate the face by template-matching the original face crop
    x0, y0 = lo.min(0); x1, y1 = lo.max(0)
    pad = 0.25 * (x1 - x0)
    best = None
    for sc in np.linspace(0.7, 1.4, 15):
        Os = cv2.resize(O, None, fx=sc, fy=sc)
        a, b = (np.array([x0 - pad, y0 - pad]) * sc).astype(int), (np.array([x1 + pad, y1 + pad]) * sc).astype(int)
        a = np.maximum(a, 0)
        T = cv2.cvtColor(Os[a[1]:b[1], a[0]:b[0]], cv2.COLOR_RGB2GRAY)
        G = cv2.cvtColor(A, cv2.COLOR_RGB2GRAY)
        if T.shape[0] >= G.shape[0] or T.shape[1] >= G.shape[1]: continue
        res = cv2.matchTemplate(cv2.equalizeHist(G), cv2.equalizeHist(T), cv2.TM_CCOEFF_NORMED)
        _, v, _, loc = cv2.minMaxLoc(res)
        if best is None or v > best[0]: best = (v, sc, np.array(loc) - a)
    v, sc, off = best
    print('  hint match', round(v, 3), round(sc, 2))
    l = lo * sc + off
    # refine with the predictor on that box
    bx = dlib.rectangle(*[int(t) for t in (l[:, 0].min(), l[:, 1].min(), l[:, 0].max(), l[:, 1].max())])
    sh = pred(A, bx)
    return np.array([[p.x, p.y] for p in sh.parts()], np.float32)

def landmarks(img):
    h, w = img.shape[:2]
    for ang in (0, 15, -15, 30, -30, 45, -45):
        if ang == 0:
            l = _lm1(img)
            if l is not None: return l
            continue
        M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
        rimg = cv2.warpAffine(img, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
        l = _lm1(np.ascontiguousarray(rimg))
        if l is not None:
            Mi = cv2.invertAffineTransform(M)
            return (np.c_[l, np.ones(len(l))] @ Mi.T).astype(np.float32)
    return None

def warp_tri(src, dst_shape, ps, pd):
    out = np.zeros(dst_shape, np.float32); cov = np.zeros(dst_shape[:2], np.float32)
    rect = (0, 0, dst_shape[1], dst_shape[0])
    sub = cv2.Subdiv2D(rect)
    for p in pd:
        sub.insert((float(min(max(p[0], 0), dst_shape[1] - 1)), float(min(max(p[1], 0), dst_shape[0] - 1))))
    idx = {}
    for i, p in enumerate(pd):
        idx[(int(round(min(max(p[0], 0), dst_shape[1] - 1))), int(round(min(max(p[1], 0), dst_shape[0] - 1))))] = i
    for t in sub.getTriangleList():
        pts = [(int(round(t[0])), int(round(t[1]))), (int(round(t[2])), int(round(t[3]))), (int(round(t[4])), int(round(t[5])))]
        if not all(q in idx for q in pts):
            continue
        ii = [idx[q] for q in pts]
        a = np.float32([ps[i] for i in ii]); b = np.float32([pd[i] for i in ii])
        r1 = cv2.boundingRect(a); r2 = cv2.boundingRect(b)
        if r1[2] < 1 or r1[3] < 1 or r2[2] < 1 or r2[3] < 1:
            continue
        a2 = (a - np.float32(r1[:2])).astype(np.float32); b2 = (b - np.float32(r2[:2])).astype(np.float32)
        crop = src[r1[1]:r1[1] + r1[3], r1[0]:r1[0] + r1[2]]
        if crop.size == 0:
            continue
        Mx = cv2.getAffineTransform(a2, b2)
        w = cv2.warpAffine(crop, Mx, (r2[2], r2[3]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        m = np.zeros((r2[3], r2[2]), np.float32); cv2.fillConvexPoly(m, np.int32(b2), 1.0, cv2.LINE_AA)
        y0, x0 = r2[1], r2[0]
        y1, x1 = min(dst_shape[0], y0 + r2[3]), min(dst_shape[1], x0 + r2[2])
        if y1 <= y0 or x1 <= x0 or y0 < 0 or x0 < 0:
            continue
        mm = m[:y1 - y0, :x1 - x0, None]
        out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - mm) + w[:y1 - y0, :x1 - x0] * mm
        cov[y0:y1, x0:x1] = np.maximum(cov[y0:y1, x0:x1], mm[..., 0])
    return out, cov

def restore(orig_path, ai_path, out_path, strength=1.0):
    O = np.array(Image.open(orig_path).convert('RGB'))
    A = np.array(Image.open(ai_path).convert('RGB'))
    lo, la = landmarks(O), landmarks(A)
    if lo is not None and la is None:
        la = hint_landmarks(O, A, lo)
    if lo is None or la is None:
        print('  no face', 'orig' if lo is None else 'ai'); return False
    # extend with forehead points (lift eyebrows) so the warp covers the brow
    def ext(l):
        brow = l[17:27].copy(); c = l[27:36].mean(0)
        up = brow + (brow - c) * 0.35
        return np.vstack([l, up])
    ps, pd = ext(lo), ext(la)
    warped, cov = warp_tri(O.astype(np.float32), A.shape, ps, pd)
    # face region on the render, minus chrome / glowing eye: keep only skin-like pixels
    hull = np.zeros(A.shape[:2], np.float32)
    cv2.fillConvexPoly(hull, cv2.convexHull(pd.astype(np.int32)), 1.0)
    hsv = cv2.cvtColor(A, cv2.COLOR_RGB2HSV).astype(np.float32)
    r, g, b = A[..., 0].astype(np.float32), A[..., 1].astype(np.float32), A[..., 2].astype(np.float32)
    sat = hsv[..., 1] / 255; val = hsv[..., 2] / 255
    chrome = (sat < 0.22) & (val > 0.35)                   # grey metal
    glow = (r > 200) & (g < 90) & (b < 90) & (val > 0.8)  # red eye / neon
    skin = (~chrome) & (~glow)
    skin = cv2.morphologyEx(skin.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(np.float32)
    m = hull * skin * cov
    m = cv2.erode(m, np.ones((7, 7), np.uint8))
    m = cv2.GaussianBlur(m, (0, 0), max(2, A.shape[1] * 0.006))
    # match colour/lighting of the real face to the render (Lab mean/std inside the mask)
    lab_w = cv2.cvtColor(np.clip(warped, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    lab_a = cv2.cvtColor(A, cv2.COLOR_RGB2LAB).astype(np.float32)
    sel = m > 0.5
    if sel.sum() < 200:
        print('  mask too small'); return False
    for c in range(3):
        mw, sw = lab_w[..., c][sel].mean(), lab_w[..., c][sel].std() + 1e-3
        ma, sa = lab_a[..., c][sel].mean(), lab_a[..., c][sel].std() + 1e-3
        lab_w[..., c] = (lab_w[..., c] - mw) * (sa / sw) + ma
    w2 = cv2.cvtColor(np.clip(lab_w, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)
    m3 = (m * strength)[..., None]
    out = A.astype(np.float32) * (1 - m3) + w2 * m3
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(out_path, quality=95)
    print('  restored', int(sel.sum()), 'px')
    return True

if __name__ == '__main__':
    for trip in sys.argv[2:]:
        o, a, out = trip.split('|')
        print(out.split('/')[-1]); restore(o, a, out)
