#!/usr/bin/env python3
"""LED screen package previews, 1920x1080.
usage: WK=<banner workdir> CUT_DIR=<cutouts> FEED=<placeholder camera still> python3 screens.py <outdir> [main|interactive|names|all]
main         6 main-screen looks (M1-M6)
interactive  5 interactive screen assets (I1-I5)
names        4 talent-name templates (T1-T4)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from screenkit import *

OUT = sys.argv[1]; WHAT = sys.argv[2] if len(sys.argv) > 2 else 'all'
os.makedirs(OUT, exist_ok=True)
FEED = os.environ.get('FEED')

def wall(n='wallD', dark=0.55, red=0.35):
    return darken(tint(cover(mach(n)), amt=red).convert('RGBA'), dark)

def title(w): return scaled(TITLE, w=int(w))

# ================================================================ MAIN SCREEN LOOKS
def M1():   # THE AWAKENING: cyborg head over the armour wall, eye ignition, circuitry
    cv = wall('wallC', 0.5)
    cv.alpha_composite(circuit_layer(3, 46))
    cv = glow(cv, W / 2, H * 0.46, 420, 0.5)
    wg = scaled(WINGS, h=int(H * 1.12)); put(cv, wg, W / 2, H * 0.5)
    hd = scaled(HEAD, h=int(H * 0.86)); put(cv, halo(hd, op=0.7), W / 2, H * 0.54); put(cv, hd, W / 2, H * 0.54)
    ex, ey = head_eye(hd.width, W / 2, H * 0.54); cv = red_eye(cv, ex, ey, 55)
    return scanlines(vignette(cv))

def M2():   # THE CORE: reactor turbine inside the spiked crown, rings turning
    cv = wall('wallA', 0.45)
    screen_put(cv, scaled(mach('reactor'), h=int(H * 1.05)), W / 2, H / 2)
    cv = ring(cv, W / 2, H / 2, int(H * 0.56))
    cr = scaled(CROWN, h=int(H * 0.98)); put(cv, cr, W / 2, H / 2)
    screen_put(cv, scaled(mach('cables'), w=int(W * 0.55)), W * 0.12, H * 0.82, 0.8)
    screen_put(cv, scaled(mach('cables'), w=int(W * 0.55)).transpose(Image.FLIP_LEFT_RIGHT), W * 0.88, H * 0.82, 0.8)
    cv = glow(cv, W / 2, H / 2, 140, 0.9, (255, 120, 110))
    return scanlines(vignette(cv))

def M3():   # TITLE WALL: chrome title over hazard-striped machine plate
    cv = wall('wallB', 0.5)
    cv.alpha_composite(circuit_layer(11, 36))
    for y in (H * 0.13, H * 0.87):
        hz = hazard(W, 46, 46); hz.putalpha(150); put(cv, hz, W / 2, y)
    od = chrome(fit('ODUMODUBLVCK', 'anton', int(W * 0.62)), glow_r=0.12); put(cv, od, W / 2, H * 0.34)
    t = title(W * 0.86); put(cv, halo(t, op=0.55, spread=0.02), W / 2, H * 0.62); put(cv, t, W / 2, H * 0.62)
    return scanlines(vignette(cv, 0.6))

def M4():   # ASSEMBLY LINE: robot arms + pistons building the painted key-art character
    cv = wall('wallD', 0.5)
    screen_put(cv, scaled(mach('gears'), h=int(H * 0.95)), W / 2, H * 0.48, 0.7)
    for x, fl in ((W * 0.16, False), (W * 0.84, True)):
        a = scaled(mach('arm'), h=int(H * 1.0)); a = a.transpose(Image.FLIP_LEFT_RIGHT) if fl else a; screen_put(cv, a, x, H * 0.52)
        p = scaled(mach('pistons'), h=int(H * 0.8)); p = p.transpose(Image.FLIP_LEFT_RIGHT) if not fl else p
        screen_put(cv, p, x + (W * 0.14 if not fl else -W * 0.14), H * 0.62, 0.8)
    ch = scaled(art('cut_char'), h=int(H * 0.92)); cv = glow(cv, W / 2, H * 0.45, 380, 0.55)
    put(cv, halo(ch, op=0.6), W / 2, H * 0.56); put(cv, ch, W / 2, H * 0.56)
    for x in np.linspace(W * 0.05, W * 0.95, 9):      # weld sparks
        cv = glow(cv, x, H * (0.9 + 0.04 * math.sin(x)), 16, 0.7, (255, 170, 90))
    return scanlines(vignette(cv))

def M5():   # BREACH: the wall tears open and the red machine light spills through
    cv = canvas()
    screen_put(cv, tint(cover(mach('torn')), amt=0.6), W / 2, H / 2)
    screen_put(cv, tint(scaled(mach('hole'), w=int(W * 1.0)), amt=0.55), W / 2, H * 0.5, 0.9)
    cv = glow(cv, W / 2, H * 0.48, 260, 1.0); cv = glow(cv, W / 2, H * 0.48, 90, 1.0, (255, 200, 190))
    tr = art('cut_title_red5'); tr = scaled(tr, h=int(H * 0.8)); put(cv, halo(tr, (0, 0, 0), 0.8), W / 2, H * 0.5); put(cv, tr, W / 2, H * 0.5)
    return scanlines(vignette(cv))

def M6():   # CIRCUIT TUNNEL: perspective grid running into the reactor, wings either side
    cv = canvas((4, 2, 3)); lay = np.zeros((H, W), np.float32); cx, cy = W / 2, H * 0.47
    for k in range(1, 26):                         # receding frames
        s = 0.9 ** k * 1.25; w2, h2 = W * s / 2, H * s / 2
        cv2.rectangle(lay, (int(cx - w2), int(cy - h2)), (int(cx + w2), int(cy + h2)), 1.0 * (0.4 + 0.6 * 0.92 ** k), 2, cv2.LINE_AA)
    for k in range(40):                            # rails to the vanishing point
        a = 2 * math.pi * k / 40; cv2.line(lay, (int(cx), int(cy)), (int(cx + math.cos(a) * W), int(cy + math.sin(a) * W)), 0.35, 2, cv2.LINE_AA)
    g = cv2.GaussianBlur(lay, (0, 0), 6); al = np.clip(lay * 0.8 + g, 0, 1)
    a = np.array(cv).astype(np.float32); a[..., :3] += al[..., None] * np.array([255, 30, 35], np.float32); cv = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    screen_put(cv, scaled(mach('reactor'), h=int(H * 0.42)), cx, cy)
    cv = glow(cv, cx, cy, 120, 1.0, (255, 160, 150))
    wg = scaled(WINGS, h=int(H * 0.9)); put(cv, wg, cx, H * 0.47)
    return scanlines(vignette(cv))

# ================================================================ INTERACTIVE
def feed_bg():
    if FEED and os.path.exists(FEED):
        f = cover(Image.open(FEED).convert('RGB')); return darken(tint(f, amt=0.45).convert('RGBA'), 0.7)
    return wall('wallA', 0.4)

def frame_chrome(cv, inset=48):
    d = ImageDraw.Draw(cv)
    bracket(cv, inset, inset, W - inset, H - inset, RED, 110, 8)
    bracket(cv, inset + 26, inset + 26, W - inset - 26, H - inset - 26, WHT, 40, 3)
    return cv

def I1():   # CROWD CAM: live camera with machine targeting, scan band and lock reticles
    cv = feed_bg(); cv = frame_chrome(cv)
    a = np.array(cv).astype(np.float32); y0 = int(H * 0.58)
    band = np.exp(-((np.arange(H) - y0) / 10.0) ** 2)[:, None, None] + 0.25 * np.exp(-((np.arange(H) - y0) / 90.0) ** 2)[:, None, None]
    a[..., :3] += band * np.array([255, 40, 40], np.float32); cv = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    for (x, y, s) in [(0.32, 0.45, 150), (0.62, 0.5, 120), (0.8, 0.38, 90)]:
        bracket(cv, int(W * x - s), int(H * y - s), int(W * x + s), int(H * y + s), RED, int(s * 0.35), 4)
        ImageDraw.Draw(cv).ellipse([W * x - 6, H * y - 6, W * x + 6, H * y + 6], fill=RED + (255,))
    kal = scaled(KAL, w=140); put(cv, kal, W - 200, H - 160)
    t = title(W * 0.28); put(cv, t, 140 + t.width / 2, H - 150)
    return scanlines(cv, 0.12)

def I2():   # NOISE METER: crowd-volume ring around the head, live level drives the segments
    cv = wall('wallD', 0.45); cx, cy = W * 0.5, H * 0.5
    hd = scaled(HEAD, h=int(H * 0.62)); put(cv, halo(hd, op=0.6), cx, cy); put(cv, hd, cx, cy)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); R = H * 0.44; n = 60; lvl = 0.72
    for k in range(n):
        a0 = 135 + k * 270 / n; on = k / n < lvl
        col = (255, 40, 40, 255) if on else (70, 20, 22, 255)
        if on and k / n > 0.6: col = (255, 120, 90, 255)
        d.arc([cx - R, cy - R, cx + R, cy + R], a0, a0 + 270 / n * 0.7, fill=col, width=46)
    cv.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10))); cv.alpha_composite(lay)
    m = fit('MAKE NOISE', 'anton', int(W * 0.24)); put(cv, chrome(m), cx, H * 0.9)
    return scanlines(vignette(cv))

def I3():   # COUNTDOWN TO THE HEADLINER: chrome numerals in the crown
    cv = wall('wallC', 0.42); cx, cy = W / 2, H * 0.5
    cv = ring(cv, cx, cy, int(H * 0.47))
    od = chrome(fit('ODUMODUBLVCK', 'anton', int(W * 0.28)), glow_r=0.1); put(cv, od, cx, H * 0.17)
    m = fit('09:58', 'anton', int(W * 0.42), int(H * 0.4), 0.02); put(cv, chrome(m, glow_r=0.1), cx, cy + 10)
    hz = hazard(int(W * 0.34), 30, 30); put(cv, hz, cx, H * 0.79)
    t = title(W * 0.36); put(cv, t, cx, H * 0.9)
    return scanlines(vignette(cv))

def I4():   # LIGHTS UP: phone-torch cue, the crowd becomes the machine's lights
    cv = canvas((5, 3, 4)); r = np.random.default_rng(5)
    lay = np.zeros((H, W), np.float32)
    for _ in range(900):                                # crowd torch dots
        x, y = r.uniform(0, W), r.uniform(H * 0.55, H); s = 1 + (y - H * 0.55) / (H * 0.45) * 5
        cv2.circle(lay, (int(x), int(y)), int(s), r.uniform(0.4, 1), -1, cv2.LINE_AA)
    g = cv2.GaussianBlur(lay, (0, 0), 6); a = np.array(cv).astype(np.float32)
    a[..., :3] += (np.clip(lay + g * 2, 0, 1))[..., None] * np.array([255, 235, 225], np.float32); cv = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    cx, cy = W / 2, H * 0.38                            # phone with torch beam
    beam = Image.new('L', (W, H), 0); ImageDraw.Draw(beam).polygon([(cx - 30, cy - 150), (cx + 30, cy - 150), (cx + 420, -40), (cx - 420, -40)], fill=120)
    beam = beam.filter(ImageFilter.GaussianBlur(40)); cv.alpha_composite(solid(beam, (255, 230, 220)))
    ph = chamfer_box(220, 400, 30, (20, 18, 20)); bd = outline_text(Image.new('L', (220, 400), 255).crop((0, 0, 220, 400)), WHT, 6)
    put(cv, ph, cx, cy + 60); put(cv, chamfer_box(220, 400, 30, (0, 0, 0), 0).copy(), cx, cy)
    d = ImageDraw.Draw(cv); d.rounded_rectangle([cx - 110, cy - 140, cx + 110, cy + 260], 28, outline=WHT + (255,), width=8)
    cv = glow(cv, cx, cy - 100, 50, 1.0, (255, 245, 240))
    m = fit('LIGHTS UP', 'anton', int(W * 0.3)); put(cv, chrome(m), cx, H * 0.84)
    return scanlines(cv)

def I5():   # SCAN FOR TICKETS / PRE-SHOW: QR to the ticket site inside a machine frame
    import qrcode
    cv = wall('wallB', 0.45); cv.alpha_composite(circuit_layer(21, 30))
    q = qrcode.QRCode(border=2, box_size=18, error_correction=qrcode.constants.ERROR_CORRECT_H)
    q.add_data('https://odumodublvck.myflextickets.com'); q.make(fit=True)
    qi = q.make_image(fill_color=(10, 8, 8), back_color=(242, 239, 234)).convert('RGBA'); qi = qi.resize((560, 560), Image.NEAREST)
    qx, qy = W * 0.3, H * 0.5
    put(cv, halo(Image.new('RGBA', (600, 600), (255, 0, 0, 255)), op=0.7), qx, qy); put(cv, qi, qx, qy)
    bracket(cv, int(qx - 320), int(qy - 320), int(qx + 320), int(qy + 320), RED, 90, 8)
    hd = scaled(HEAD, h=int(H * 0.55)); put(cv, hd, W * 0.72, H * 0.33)
    t = title(W * 0.46); put(cv, t, W * 0.72, H * 0.67)
    put(cv, solid(fit('GET TICKETS AT', 'inter_sb', int(W * 0.18), track=0.08), (220, 215, 212)), W * 0.72, H * 0.77)
    put(cv, solid(fit('ODUMODUBLVCK.MYFLEXTICKETS.COM', 'inter_b', int(W * 0.4), track=0.05), WHT), W * 0.72, H * 0.82)
    return scanlines(vignette(cv, 0.5))

# ================================================================ TALENT NAME TEMPLATES
def talent(key, h): return bottom_fade(scaled(cut(key), h=int(h)), 0.15)

def T1(key='RUGER', name='RUGER'):   # CHROME SLAM: talent right, giant chrome name left, red slash
    cv = wall('wallD', 0.45); cv.alpha_composite(circuit_layer(31, 30))
    sl = Image.new('L', (W, H), 0); ImageDraw.Draw(sl).polygon([(W * 0.0, H * 0.62), (W * 0.62, H * 0.28), (W * 0.66, H * 0.38), (W * 0.0, H * 0.78)], fill=230)
    cv.alpha_composite(solid(sl.filter(ImageFilter.GaussianBlur(2)), RED))
    p = talent(key, H * 0.98); cv = glow(cv, W * 0.7, H * 0.4, 330, 0.6)
    put(cv, halo(p, op=0.6), W * 0.7, H - p.height / 2); put(cv, p, W * 0.7, H - p.height / 2)
    m = fit(name, 'anton', int(W * 0.52), int(H * 0.36), 0.01); put(cv, chrome(m), W * 0.3, H * 0.5)
    t = title(W * 0.26); put(cv, t, W * 0.2, H * 0.88)
    return scanlines(vignette(cv, 0.5))

def T2(key='JUNO', name='JUNO'):   # TARGET LOCK: talent framed in the spiked crown, name plate below
    cv = wall('wallC', 0.42); cx, cy = W / 2, H * 0.42
    cv = ring(cv, cx, cy, int(H * 0.42))
    p = talent(key, H * 0.7)
    msk = Image.new('L', (W, H), 0); ImageDraw.Draw(msk).ellipse([cx - H * 0.34, cy - H * 0.34, cx + H * 0.34, cy + H * 0.34], fill=255)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); put(lay, p, cx, cy + H * 0.34 - p.height / 2 + 6)
    la = np.array(lay); la[..., 3] = (la[..., 3].astype(np.float32) * np.array(msk.filter(ImageFilter.GaussianBlur(3))) / 255).astype(np.uint8)
    cv = glow(cv, cx, cy, 260, 0.7); cv.alpha_composite(Image.fromarray(la, 'RGBA'))
    cr = scaled(CROWN, h=int(H * 0.86)); put(cv, cr, cx, cy)
    m = fit(name, 'anton', int(W * 0.4), int(H * 0.15), 0.04)
    plate = chamfer_box(m.width + 120, m.height + 50, 22, (14, 10, 10)); put(cv, plate, cx, H * 0.88)
    ImageDraw.Draw(cv).rectangle([cx - plate.width / 2, H * 0.88 - plate.height / 2, cx - plate.width / 2 + 10, H * 0.88 + plate.height / 2], fill=RED + (255,))
    put(cv, chrome(m, glow_r=0.05), cx, H * 0.88)
    return scanlines(vignette(cv))

def T3(key='6UFF', name='6UFF'):   # ECHO STACK: the name repeated in outline rows, solid centre row, talent in front
    cv = darken(tint(cover(mach('wallB')), (255, 30, 40), 0.75).convert('RGBA'), 0.55); cv = glow(cv, W / 2, H * 0.5, 650, 0.7, (200, 0, 15))
    rows = 5; rh = int(H / rows * 0.86)
    unit = tmask(name + '  ', 'anton', rh)
    for i in range(rows):
        y = H * (i + 0.5) / rows
        if i == rows // 2: continue
        line = Image.new('L', (W + unit.width * 2, unit.height), 0)
        for k in range(line.width // unit.width + 1): line.paste(unit, (k * unit.width, 0))
        off = (i * unit.width // 3) % unit.width; line = line.crop((off, 0, off + W, unit.height))
        o = outline_text(line, (255, 110, 110), 3); o.putalpha(o.getchannel('A').point(lambda v, i=i: int(v * (0.9 - abs(i - 2) * 0.22))))
        put(cv, o, W / 2, y)
    m = fit(name, 'anton', int(W * 0.8), int(H * 0.3), 0.02)
    put(cv, solid(m, WHT), W / 2, H * 0.5)
    p = talent(key, H * 0.96); put(cv, halo(p, (0, 0, 0), 0.7), W / 2, H - p.height / 2); put(cv, p, W / 2, H - p.height / 2)
    put(cv, outline_text(m, WHT, 4), W / 2, H * 0.5)          # name outline over the talent keeps it legible
    hz = hazard(W, 28, 28); put(cv, hz, W / 2, H - 14)
    return scanlines(vignette(cv, 0.5))

def T4(key='DJ_MACQUEEN', name='DJ MACQUEEN'):   # LOWER THIRD over the live camera, for walk-ons and DJ changeovers
    cv = feed_bg()
    bx, by, bh = 90, int(H * 0.74), 150
    m = fit(name, 'anton', 900, int(bh * 0.72), 0.03); bw = m.width + 300
    hz = hazard(bw, 16, 16); put(cv, hz, bx + bw / 2, by - 10)
    plate = chamfer_box(bw, bh, 30, (12, 8, 8)); put(cv, plate, bx + bw / 2, by + bh / 2)
    ImageDraw.Draw(cv).rectangle([bx, by, bx + 14, by + bh], fill=RED + (255,))
    av = scaled(cut(key), h=int(bh * 1.35)); av = bottom_fade(av, 0.1)
    put(cv, halo(av, op=0.6), bx + 120, by + bh - av.height / 2); put(cv, av, bx + 120, by + bh - av.height / 2)
    put(cv, chrome(m, glow_r=0.04), bx + 240 + m.width / 2, by + bh / 2)
    t = title(360); put(cv, t, bx + bw - t.width / 2, by + bh + 46)
    return scanlines(cv, 0.1)

JOBS = {'main': [('M1_AWAKENING', M1), ('M2_THE_CORE', M2), ('M3_TITLE_WALL', M3), ('M4_ASSEMBLY_LINE', M4), ('M5_BREACH', M5), ('M6_CIRCUIT_TUNNEL', M6)],
        'interactive': [('I1_CROWD_CAM', I1), ('I2_NOISE_METER', I2), ('I3_HEADLINER_COUNTDOWN', I3), ('I4_LIGHTS_UP', I4), ('I5_SCAN_FOR_TICKETS', I5)],
        'names': [('T1_CHROME_SLAM', T1), ('T2_TARGET_LOCK', T2), ('T3_ECHO_STACK', T3), ('T4_LOWER_THIRD', T4)]}
if __name__ == '__main__':
    for grp in (JOBS if WHAT == 'all' else [WHAT]):
        for nm, fn in JOBS[grp]:
            fn().convert('RGB').save(f'{OUT}/ROTM_SCREEN_{nm}_1920x1080.png'); print('saved', nm); sys.stdout.flush()
