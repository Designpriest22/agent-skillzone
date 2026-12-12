// LOL FEST — LED screen content engine.
// Every concept draws each of the 7 screens at its native resolution. World coordinates let a concept run
// one continuous image across the stage; screen-local coordinates let each screen hold its own composition.
'use strict';
const LED = { FPS: 25, concepts: {}, P: {} };
(() => {
  // ---------------- screens (from the supplied screen specification; W x H in pixels) ----------------
  // Stage order, audience view: IMAG L | FINGER L | SIDE L | MID | SIDE R | FINGER R | IMAG R
  const SPEC = [
    ['IMAG_LEFT', 1280, 2048, 'imag', -1], ['FINGER_LEFT', 384, 1792, 'finger', -1], ['SIDE_LEFT', 2048, 1792, 'side', -1],
    ['MID', 2560, 1792, 'mid', 0],
    ['SIDE_RIGHT', 2048, 1792, 'side', 1], ['FINGER_RIGHT', 384, 1792, 'finger', 1], ['IMAG_RIGHT', 1280, 2048, 'imag', 1],
  ];
  let ax = 0;
  LED.SCREENS = SPEC.map(([id, w, h, kind, side], ix) => {
    const S = { id, w, h, kind, side, ix, d: Math.abs(ix - 3), ax, ay: 0, wx: ax, wy: (2048 - h) / 2, cx: w / 2, cy: h / 2 };
    ax += w; return S;
  });
  LED.MAP_W = ax; LED.MAP_H = 2048; const WCX = ax / 2, WCY = 1024;
  LED.WCX = WCX; LED.WCY = WCY;

  // ---------------- helpers ----------------
  const TAU = Math.PI * 2, fr = x => x - Math.floor(x);
  const BEAT = 0.48;                                  // 125 BPM = exactly 12 frames per beat at 25 fps
  const beatN = t => Math.floor(t / BEAT), beatP = t => fr(t / BEAT);
  const pulse = (t, k = 5) => Math.exp(-k * beatP(t));
  const master = (t, dur, i = .35, o = .6) => Math.min(clamp(t / i), clamp((dur - t) / o));
  const toWorld = (ctx, S) => ctx.translate(-S.wx, -S.wy);
  const fill = (ctx, S, c) => { ctx.fillStyle = c; ctx.fillRect(0, 0, S.w, S.h); };
  const fade = (ctx, S, a) => { if (a < 1) { ctx.save(); ctx.globalAlpha = 1 - a; ctx.fillStyle = '#000'; ctx.fillRect(0, 0, S.w, S.h); ctx.restore(); } };
  function glow(ctx, x, y, r, col, a = 1) {
    if (r <= 0 || a <= 0) return; const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, col); g.addColorStop(1, 'rgba(0,0,0,0)'); ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2); ctx.restore();
  }
  const rgba = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${n >> 8 & 255},${n & 255},${a})`; };
  // approved on-screen copy (brief list + headline + feature titles + confirmed line-up). Anything else throws.
  const APPROVED_LED = new Set(['LIVE OUT LOUD', "LET'S GO", 'FEEL THE ENERGY', 'NO LIMITS', 'ONE EXPERIENCE', 'ABUJA', 'THE MOVEMENT',
    'LIVE WITHOUT LIMITS', 'LOL', 'WIZKID', 'ICONIC', 'SUPERSTAR', 'AFROBEATS', 'HEADLINER']);
  const approvedWords = () => { const s = new Set(); for (const p of APPROVED_LED) p.split(' ').forEach(w => s.add(w)); return s; };
  let WORDS = approvedWords();
  WORDS.add('SUPER'); WORDS.add('STAR');          // SUPERSTAR split either side of the portrait (W2)
  function T(ctx, str, x, y, o) {
    for (const w of String(str).split(/\s+/)) if (w && !WORDS.has(w) && !'LOL'.includes(w)) throw new Error('unapproved copy: ' + str);
    return text(ctx, str, x, y, o);
  }
  function fitText(ctx, str, maxW, maxH, o) {          // font size so the word fits a box (cap height ~ .72 em for Anton/Archivo)
    const s1 = fitSize(ctx, str, maxW, { ...o, size: 200 }); return Math.min(s1, maxH / (o.cap || .74));
  }
  // vertical word along a finger / IMAG screen (reads bottom to top)
  function vText(ctx, S, str, cx, cy, size, o) { ctx.save(); ctx.translate(cx, cy); ctx.rotate(-Math.PI / 2); T(ctx, str, 0, size * .37, { size, ...o }); ctx.restore(); }

  // sprite crops of the logo layers (alpha bounding boxes), with their placement inside the full logo
  const SPR = {};
  function crop(img, key) {
    const c = document.createElement('canvas'); c.width = img.width; c.height = img.height; const x = c.getContext('2d'); x.drawImage(img, 0, 0);
    const d = x.getImageData(0, 0, c.width, c.height).data; let x0 = c.width, y0 = c.height, x1 = 0, y1 = 0;
    for (let y = 0; y < c.height; y++) for (let i = 0; i < c.width; i++) if (d[(y * c.width + i) * 4 + 3] > 8) { if (i < x0) x0 = i; if (i > x1) x1 = i; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    const o = document.createElement('canvas'); o.width = x1 - x0 + 1; o.height = y1 - y0 + 1; o.getContext('2d').drawImage(img, -x0, -y0); o.__src = img.src;
    SPR[key] = { img: o, x: x0, y: y0, w: o.width, h: o.height, W: img.width, H: img.height, cx: (x0 + x1) / 2 / img.width, cy: (y0 + y1) / 2 / img.height };
  }
  // draw a sprite centred at (x,y) with width w
  function spr(ctx, key, x, y, w, o = {}) {
    const s = SPR[key]; const h = w * s.h / s.w; ctx.save(); ctx.globalAlpha *= (o.a ?? 1); if (o.comp) ctx.globalCompositeOperation = o.comp;
    ctx.translate(x, y); if (o.rot) ctx.rotate(o.rot); ctx.scale(o.sx ?? 1, o.sy ?? 1);
    ctx.drawImage(o.tint ? tinted(s.img, o.tint) : s.img, -w / 2, -h / 2, w, h); ctx.restore(); return h;
  }
  const LOGO_AR = 984 / 1065;
  // full logo with a fake 3D extrusion (dark silhouettes stepped back along (dx,dy)); the face is untouched
  function logo3D(ctx, x, y, w, o = {}) {
    const h = w * LOGO_AR, n = o.depth ?? 0, dx = o.dx ?? 0, dy = o.dy ?? 0;
    ctx.save(); ctx.globalAlpha *= (o.a ?? 1);
    for (let i = n; i >= 1; i--) {
      const k = i / n; ctx.drawImage(tinted(IMG.lol, i === n ? '#120604' : (k > .5 ? '#2a0d05' : '#4a1708')), x - w / 2 + dx * i, y - h / 2 + dy * i, w, h);
    }
    ctx.drawImage(IMG.lol, x - w / 2, y - h / 2, w, h); ctx.restore();
  }
  const logo = (ctx, x, y, w, a = 1) => { ctx.save(); ctx.globalAlpha *= a; ctx.drawImage(IMG.lol, x - w / 2, y - w * LOGO_AR / 2, w, w * LOGO_AR); ctx.restore(); };
  // largest logo width that fits a box
  const logoFit = (bw, bh) => Math.min(bw, bh / LOGO_AR);
  // cover-fit image into rect with focal point and zoom
  function cover(ctx, img, x, y, w, h, fx = .5, fy = .5, z = 1) {
    const s = Math.max(w / img.width, h / img.height) * z, vw = w / s, vh = h / s;
    const sx = clamp(fx * img.width - vw / 2, 0, img.width - vw), sy = clamp(fy * img.height - vh / 2, 0, img.height - vh);
    ctx.drawImage(img, sx, sy, vw, vh, x, y, w, h);
  }
  // image placed by height, bottom-anchored (cutouts fade out at the bottom)
  function figure(ctx, img, cx, bottom, h, a = 1) { const w = h * img.width / img.height; ctx.save(); ctx.globalAlpha *= a; ctx.drawImage(img, cx - w / 2, bottom - h, w, h); ctx.restore(); return w; }
  // deterministic particle field
  function field(n, seed) { const r = rng(seed); return Array.from({ length: n }, () => ({ x: r(), y: r(), z: r(), s: r(), p: r(), q: r() })); }
  // points sampled from an image's alpha (for particle formations)
  function samplePts(img, step, maxN, seed) {
    const c = document.createElement('canvas'); c.width = img.width; c.height = img.height; const x = c.getContext('2d'); x.drawImage(img, 0, 0);
    const d = x.getImageData(0, 0, c.width, c.height).data, pts = [];
    for (let y = 0; y < c.height; y += step) for (let i = 0; i < c.width; i += step) { const k = (y * c.width + i) * 4; if (d[k + 3] > 140) pts.push({ u: i / c.width, v: y / c.height, col: `rgb(${d[k]},${d[k + 1]},${d[k + 2]})` }); }
    const r = rng(seed); for (let i = pts.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [pts[i], pts[j]] = [pts[j], pts[i]]; }
    return pts.slice(0, maxN);
  }
  const PAL = { ink: '#0C0B0A', cream: '#FFF3E2', peach: '#F6B877', orange: '#F0642A', deep: '#B8461A', gold: '#F6C26B', pink: '#E8336B', plum: '#2A0D2E', red: '#E0201B', green: '#1F5C45', teal: '#2E5A5C', indigo: '#1B2A5C' };
  LED.PAL = PAL;

  LED.load = async (Q) => {
    const L = { lol: 'assets/flyer/lol-logo@3x.png', chevL: 'assets/flyer/lol-layers/chev-l.png', chevR: 'assets/flyer/lol-layers/chev-r.png',
      lolMF: 'assets/flyer/lol-layers/music-festival.png', lolWord: 'assets/flyer/lol-layers/wordmark.png', lolZig: 'assets/flyer/lol-layers/zigzag.png',
      wizkid: 'assets/flyer/wizkid-wordmark.png', wizCut: 'assets/flyer/wizkid-cutout.png', wizCol: 'assets/flyer/wizkid-portrait-color.png' };
    await Promise.all(Object.entries(L).map(async ([k, v]) => { IMG[k] = await loadImg(v); }));
    crop(IMG.chevL, 'chevL'); crop(IMG.chevR, 'chevR'); crop(IMG.lolWord, 'word'); crop(IMG.lolMF, 'mf'); crop(IMG.lolZig, 'zig'); crop(IMG.lol, 'logo');
    crop(IMG.wizkid, 'wizkid');
    LED.P.logoPts = samplePts(IMG.lol, 5, 9000, 7); LED.P.zigPts = samplePts(SPR.zig.img, 3, 900, 9);
    // talent
    LED.TALENT = await (await fetch('led/talent.json')).json();
    for (const v of Object.values(LED.TALENT)) v.split(' ').forEach(w => WORDS.add(w));
    const slug = Q.get('t');
    if (slug) {
      LED.P.talent = { slug, name: slug === 'wizkid' ? 'WIZKID' : LED.TALENT[slug] };
      if (!LED.P.talent.name) throw new Error('unknown talent ' + slug);
      if (slug === 'wizkid') LED.P.talent.img = IMG.wizCut;
      else try { LED.P.talent.img = await loadImg(`led/talent_photos/${slug}.png`); } catch (e) { LED.P.talent.img = null; }
    }
  };

  // =====================================================================================================
  // 01 MAIN LOGO LOOPS
  // =====================================================================================================
  const C = LED.concepts;

  // ---- L1 MONOLITH: cinematic 3D reveal -------------------------------------------------------------
  const dust1 = field(260, 11);
  C.L1 = { title: 'Monolith — cinematic 3D reveal', dur: 15, draw(ctx, t, S) {
    const D = 15, M = master(t, D, .2, 1.2);
    // background: graded black with warm haze rising from below the stage
    const g = ctx.createLinearGradient(0, 0, 0, S.h); g.addColorStop(0, '#040303'); g.addColorStop(.7, '#0d0706'); g.addColorStop(1, '#1b0b05');
    ctx.fillStyle = g; ctx.fillRect(0, 0, S.w, S.h);
    const on = E.inOutCubic(prog(t, .3, 3.2)) * (1 - E.inCubic(prog(t, 13.2, 14.6)));
    // volumetric beams (world space, crossing every screen)
    ctx.save(); toWorld(ctx, S); ctx.globalCompositeOperation = 'lighter';
    for (let i = 0; i < 11; i++) {
      const bx = WCX + (i - 5) * 900, ang = Math.sin(t * .35 + i * 1.7) * .32 + (i - 5) * .05, L = 2600, wTop = 30, wBot = 520;
      ctx.save(); ctx.translate(bx, -60); ctx.rotate(ang);
      const bg = ctx.createLinearGradient(0, 0, 0, L); bg.addColorStop(0, rgba('#FFD9A8', .32 * on)); bg.addColorStop(.6, rgba('#F08A3A', .09 * on)); bg.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = bg; ctx.beginPath(); ctx.moveTo(-wTop, 0); ctx.lineTo(wTop, 0); ctx.lineTo(wBot, L); ctx.lineTo(-wBot, L); ctx.fill(); ctx.restore();
    }
    // dust in the light
    for (const p of dust1) {
      const x = p.x * LED.MAP_W + Math.sin(t * .3 + p.p * 9) * 60, y = fr(p.y - t * (.01 + p.s * .02)) * 2048, r = 2 + p.z * 5;
      if (x < S.wx - 10 || x > S.wx + S.w + 10) continue;
      ctx.fillStyle = rgba('#FFE2BC', (.15 + .5 * p.q) * on); ctx.fillRect(x, y, r, r);
    }
    ctx.restore();
    // hero
    const rev = E.outExpo(prog(t, .6, 4.2)), back = E.inCubic(prog(t, 13.2, 14.8));
    const zoom = mix(.28, 1, rev) * mix(1, .6, back) * (1 + .03 * Math.sin(t * .5));
    const ang = -2.2 + .5 * Math.sin(t * .4), depth = Math.round(mix(4, 26, rev)), step = 3.2;
    const sweep = (p, x, y, w) => sweepImg(ctx, IMG.lol, x, y, w, p, 'rgba(255,244,225,.85)', .12);
    if (S.kind === 'mid') {
      const w = logoFit(S.w * .62, S.h * .74) * zoom, x = S.cx, y = S.cy - 30;
      glow(ctx, x, y + 40, w * .9, rgba('#F08A3A', .35), rev * (1 - back));
      // floor reflection
      ctx.save(); ctx.translate(x, y + w * LOGO_AR * .5 + 30); ctx.scale(1, -1); ctx.globalAlpha = .13 * rev * (1 - back);
      ctx.drawImage(IMG.lol, -w / 2, -w * LOGO_AR, w, w * LOGO_AR); ctx.restore();
      const fg = ctx.createLinearGradient(0, y + w * LOGO_AR * .5 + 20, 0, S.h); fg.addColorStop(0, 'rgba(13,7,6,0)'); fg.addColorStop(.5, '#130806'); ctx.fillStyle = fg; ctx.fillRect(0, y + w * LOGO_AR * .5 + 20, S.w, S.h);
      logo3D(ctx, x, y, w, { depth, dx: Math.cos(ang) * step * zoom, dy: Math.abs(Math.sin(ang)) * step * zoom, a: clamp(rev * 1.6) * (1 - back) });
      sweep(prog(t, 4.0, 5.3), x, y, w); sweep(prog(t, 9.6, 10.9), x, y, w);
    } else if (S.kind === 'side') {
      // a single giant chevron per side, pointing outward, turning in space
      const key = S.side < 0 ? 'chevL' : 'chevR', h = S.h * .8 * mix(.5, 1, rev) * mix(1, .7, back), w = h * SPR[key].w / SPR[key].h;
      const turn = Math.cos(t * .6 + S.side) * .35 + .65, x = S.cx + S.side * 120 * Math.sin(t * .4);
      glow(ctx, x, S.cy, h * .9, rgba('#F08A3A', .22), rev);
      for (let i = 14; i >= 1; i--) spr(ctx, key, x - S.side * i * 5 * turn, S.cy + i * 3, w * turn, { tint: '#3a1206', a: rev * (1 - back) });
      spr(ctx, key, x, S.cy, w * turn, { a: rev * (1 - back) });
    } else if (S.kind === 'finger') {
      // light shaft: a vertical bar of light pulsing with the beams, logo zigzag at the base
      const a = on * (.6 + .4 * Math.sin(t * 1.3 + S.side));
      const gg = ctx.createLinearGradient(0, 0, S.w, 0); gg.addColorStop(0, 'rgba(0,0,0,0)'); gg.addColorStop(.5, rgba('#FFD9A8', .55 * a)); gg.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = gg; ctx.fillRect(0, 0, S.w, S.h);
      spr(ctx, 'zig', S.cx, S.h * .86, S.w * .82, { a: rev * (1 - back) });
    } else { // IMAG: portrait lockup — logo high, reflection, beams already crossing
      const w = logoFit(S.w * .82, S.h * .5) * zoom, y = S.h * .42;
      logo3D(ctx, S.cx, y, w, { depth: Math.round(depth * .7), dx: Math.cos(ang) * 3 * zoom * -S.side, dy: 3 * zoom, a: clamp(rev * 1.6) * (1 - back) });
      sweep(prog(t, 4.3, 5.6), S.cx, y, w);
    }
    fade(ctx, S, M);
  } };

  // ---- L2 ALLOY: futuristic metallic -----------------------------------------------------------------
  C.L2 = { title: 'Alloy — futuristic metallic', dur: 15, draw(ctx, t, S) {
    const D = 15, M = master(t, D, .3, .8);
    const g = ctx.createLinearGradient(0, 0, 0, S.h); g.addColorStop(0, '#0a0c0f'); g.addColorStop(.55, '#15181d'); g.addColorStop(1, '#07080a');
    ctx.fillStyle = g; ctx.fillRect(0, 0, S.w, S.h);
    const HZ = 1240;                                  // world horizon
    // perspective floor grid in world space
    ctx.save(); toWorld(ctx, S); ctx.lineWidth = 2;
    const gridA = E.outCubic(prog(t, .2, 2.0)) * (1 - prog(t, 14, 14.8));
    for (let i = -40; i <= 40; i++) { const xb = WCX + i * 520; ctx.strokeStyle = rgba('#9FB0C0', .16 * gridA); ctx.beginPath(); ctx.moveTo(WCX + i * 18, HZ); ctx.lineTo(xb, 2300); ctx.stroke(); }
    for (let j = 0; j < 14; j++) { const z = fr(j / 14 + t * .12), y = HZ + Math.pow(z, 2.2) * 1000; ctx.strokeStyle = rgba(j % 4 === 0 ? PAL.orange : '#9FB0C0', (j % 4 === 0 ? .5 : .14) * gridA * z); ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(LED.MAP_W, y); ctx.stroke(); }
    // chrome scan bars travelling down the whole stage
    for (let k = 0; k < 3; k++) {
      const y = fr(t * .09 + k / 3) * 2600 - 300, hb = 46 + k * 18;
      const cg = ctx.createLinearGradient(0, y, 0, y + hb); cg.addColorStop(0, 'rgba(160,175,190,0)'); cg.addColorStop(.45, 'rgba(235,242,250,.30)'); cg.addColorStop(.55, 'rgba(255,255,255,.55)'); cg.addColorStop(1, 'rgba(120,130,140,0)');
      ctx.fillStyle = cg; ctx.fillRect(0, y, LED.MAP_W, hb);
    }
    ctx.restore();
    // slice reveal of the logo: horizontal strips slide in from alternating sides
    const sliced = (x, y, w, t0, n = 14) => {
      const h = w * LOGO_AR, sh = h / n;
      for (let i = 0; i < n; i++) {
        const p = E.outExpo(prog(t, t0 + i * .05, t0 + .9 + i * .05)), out = E.inExpo(prog(t, 13.6 + (n - i) * .02, 14.4 + (n - i) * .02));
        const off = (1 - p) * (i % 2 ? 1 : -1) * w * 1.6 + out * (i % 2 ? -1 : 1) * w * 1.6;
        ctx.save(); ctx.beginPath(); ctx.rect(x - w / 2 - 4000, y - h / 2 + i * sh - .5, 8000 + w, sh + 1); ctx.clip();
        ctx.globalAlpha = p;
        // chromatic edges: cool and warm ghosts while the strip is moving
        const mv = Math.abs(1 - p) + out; if (mv > .01) { ctx.globalAlpha = .5 * p; ctx.drawImage(tinted(IMG.lol, '#5fd6ff'), x - w / 2 + off - 16, y - h / 2, w, h); ctx.drawImage(tinted(IMG.lol, PAL.orange), x - w / 2 + off + 16, y - h / 2, w, h); ctx.globalAlpha = p; }
        ctx.drawImage(IMG.lol, x - w / 2 + off, y - h / 2, w, h); ctx.restore();
      }
      sweepImg(ctx, IMG.lol, x, y, w, prog(t, t0 + 1.3, t0 + 2.3), 'rgba(255,255,255,.95)', .08);
      sweepImg(ctx, IMG.lol, x, y, w, prog(t, 8.2, 9.2), 'rgba(220,235,255,.8)', .08);
      // mirror on the floor
      ctx.save(); ctx.translate(x, y + h / 2 + 8); ctx.scale(1, -1); ctx.globalAlpha = .16 * E.outCubic(prog(t, t0 + 1, t0 + 2)) * (1 - prog(t, 13.4, 14));
      ctx.drawImage(IMG.lol, -w / 2, -h * .999, w, h); ctx.restore();
    };
    if (S.kind === 'mid') {
      const w = logoFit(S.w * .55, S.h * .62); const y = HZ - S.wy - w * LOGO_AR / 2 - 10;
      glow(ctx, S.cx, y, w, 'rgba(150,190,230,.18)', 1);
      sliced(S.cx, y, w, .8);
    } else if (S.kind === 'side') {
      // machined rings: concentric arcs with ticks, rotating at different rates; zigzag in chrome at the centre
      const R = S.h * .40, a = E.outCubic(prog(t, .5, 2)) * (1 - prog(t, 13.6, 14.6));
      ctx.save(); ctx.translate(S.cx, S.cy); ctx.globalAlpha = a;
      for (let k = 0; k < 4; k++) {
        const r = R * (1 - k * .17), rot = t * (k % 2 ? -.25 : .18) * (k + 1) * S.side;
        ctx.save(); ctx.rotate(rot); ctx.lineWidth = 6 + k * 3; ctx.strokeStyle = k === 1 ? PAL.orange : '#B9C6D2';
        ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU * (.55 + k * .1)); ctx.stroke();
        ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(200,214,226,.55)';
        for (let i = 0; i < 72; i++) { const an = i / 72 * TAU; const l = i % 6 ? 16 : 40; ctx.beginPath(); ctx.moveTo(Math.cos(an) * (r - 24), Math.sin(an) * (r - 24)); ctx.lineTo(Math.cos(an) * (r - 24 - l), Math.sin(an) * (r - 24 - l)); ctx.stroke(); }
        ctx.restore();
      }
      ctx.restore();
      const zw = R * 1.1; spr(ctx, 'zig', S.cx, S.cy, zw, { a: E.outExpo(prog(t, 2.2, 3.2)) * (1 - prog(t, 13.4, 14.2)) });
      ctx.save(); const zh = zw * SPR.zig.h / SPR.zig.w; ctx.beginPath(); ctx.rect(S.cx - zw / 2, S.cy - zh / 2, zw, zh); ctx.clip();
      sweepImg(ctx, SPR.zig.img, S.cx, S.cy, zw, fr(t / 3), 'rgba(255,255,255,.9)', .15); ctx.restore();
    } else if (S.kind === 'finger') {
      // stacked chrome segments: a level meter that climbs and settles
      const n = 22, sh = S.h / n, lvl = clamp(.35 + .45 * Math.abs(Math.sin(t * 1.2 + S.side)) + .2 * pulse(t, 4)) * E.outCubic(prog(t, .4, 2)) * (1 - prog(t, 13.6, 14.6));
      for (let i = 0; i < n; i++) {
        const on = (n - i) / n <= lvl, y = i * sh + 6;
        const cg = ctx.createLinearGradient(0, y, 0, y + sh - 12); cg.addColorStop(0, on ? '#F4F8FC' : '#2a2f36'); cg.addColorStop(.5, on ? '#8C99A6' : '#1a1e23'); cg.addColorStop(1, on ? '#DDE6EE' : '#24292f');
        ctx.fillStyle = cg; ctx.fillRect(40, y, S.w - 80, sh - 12);
        if (on && (n - i) / n > lvl - 1 / n) { ctx.fillStyle = PAL.orange; ctx.fillRect(40, y, S.w - 80, sh - 12); }
      }
    } else {
      const w = logoFit(S.w * .84, S.h * .4); sliced(S.cx, S.h * .4, w, 1.2, 10);
    }
    fade(ctx, S, M);
  } };

  // ---- L3 CARNIVAL: high-energy festival motion graphics -------------------------------------------
  const conf3 = field(420, 33);
  C.L3 = { title: 'Carnival — high-energy festival motion', dur: 15, draw(ctx, t, S) {
    const D = 15, M = master(t, D, .15, .5), b = beatN(t), pl = pulse(t, 6);
    const drop = t > 7.68 && t < 11.52;               // double-time section
    const bgc = drop ? (b % 2 ? PAL.orange : PAL.plum) : PAL.plum;
    fill(ctx, S, bgc);
    // sunburst from world centre
    ctx.save(); toWorld(ctx, S); ctx.translate(WCX, WCY + 180);
    const n = 36, rot = t * .12 + (drop ? b * .04 : 0), on = E.outCubic(prog(t, 0, 1.2)) * (1 - prog(t, 14.3, 15));
    for (let i = 0; i < n; i++) {
      const a0 = rot + i / n * TAU, a1 = a0 + TAU / n * .5;
      ctx.fillStyle = rgba(i % 2 ? (drop && b % 2 ? PAL.plum : PAL.pink) : PAL.orange, (.55 + .3 * pl) * on);
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a0) * 7000, Math.sin(a0) * 7000); ctx.lineTo(Math.cos(a1) * 7000, Math.sin(a1) * 7000); ctx.fill();
    }
    ctx.restore();
    // halftone wash
    ctx.save(); toWorld(ctx, S); ctx.fillStyle = rgba(PAL.cream, .16 * on);
    const st = 64; for (let y = S.wy; y < S.wy + S.h + st; y += st) for (let x = Math.floor(S.wx / st) * st; x < S.wx + S.w + st; x += st) {
      const dd = Math.hypot(x - WCX, y - WCY) / 5000, r = clamp(1 - dd + .35 * Math.sin(t * 2 - dd * 12)) * 14; if (r > .5) { ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill(); } }
    ctx.restore();
    // confetti
    ctx.save(); toWorld(ctx, S);
    for (const p of conf3) {
      const x = p.x * LED.MAP_W + Math.sin(t * 1.4 + p.p * 20) * 80, y = fr(p.y + t * (.05 + p.s * .07)) * 2300 - 120;
      if (x < S.wx - 80 || x > S.wx + S.w + 80) continue;
      ctx.save(); ctx.translate(x, y); ctx.rotate(t * (1 + p.q * 3) + p.p * 9); ctx.fillStyle = [PAL.cream, PAL.gold, PAL.pink, '#2ED3B7'][Math.floor(p.z * 4)]; ctx.globalAlpha = on;
      const s = 14 + p.s * 26; if (p.q < .33) ctx.fillRect(-s / 2, -s / 4, s, s / 2); else if (p.q < .66) { ctx.beginPath(); ctx.arc(0, 0, s / 2.4, 0, TAU); ctx.fill(); } else { ctx.beginPath(); ctx.moveTo(0, -s / 2); ctx.lineTo(s / 2, s / 2); ctx.lineTo(-s / 2, s / 2); ctx.fill(); }
      ctx.restore();
    }
    ctx.restore();
    const shake = (t > 1.44 && t < 1.8) ? Math.sin(t * 90) * 18 * (1.8 - t) / .36 : 0;
    const bump = 1 + .035 * pl * (t > 2.4 ? 1 : 0) * (drop ? 1.8 : 1);
    if (S.kind === 'mid' || S.kind === 'imag') {
      const w = S.kind === 'mid' ? logoFit(S.w * .6, S.h * .78) : logoFit(S.w * .86, S.h * .5), x = S.cx + shake, y = S.kind === 'mid' ? S.cy : S.h * .45;
      const h = w * LOGO_AR, gone = E.inCubic(prog(t, 14.2, 14.9));
      glow(ctx, x, y, w * .8, rgba(PAL.plum, .8), 1);
      // build on beats: chevrons slam in, wordmark stamps, then MUSIC FESTIVAL and the zigzag
      const L = (key, t0, from) => {
        const s = SPR[key], p = E.outBack(prog(t, t0, t0 + .3), 2.2); if (p <= 0) return;
        const px = x + (s.cx - .5) * w * bump, py = y + (s.cy - .5) * h * bump, sw = s.w / s.W * w * bump;
        spr(ctx, key, px + from * (1 - p) * w, py, sw * (key === 'word' ? mix(2.6, 1, p) : 1), { a: clamp(p * 3) * (1 - gone) });
      };
      L('chevL', .48, -1.2); L('chevR', .96, 1.2); L('word', 1.44, 0); L('mf', 1.92, 0);
      const zp = E.outCubic(prog(t, 2.4, 2.9)); if (zp > 0) { const s = SPR.zig; ctx.save(); const zx = x + (s.cx - .5) * w * bump, zw = s.w / s.W * w * bump; ctx.beginPath(); ctx.rect(zx - zw / 2, y - h, zw * zp, h * 2); ctx.clip(); spr(ctx, 'zig', zx, y + (s.cy - .5) * h * bump + Math.sin(t * 8) * 6, zw, { a: 1 - gone }); ctx.restore(); }
    } else if (S.kind === 'side') {
      // giant chevrons pumping outward on every beat
      const key = S.side < 0 ? 'chevL' : 'chevR', h = S.h * .5, w = h * SPR[key].w / SPR[key].h;
      const a = E.outCubic(prog(t, .5, 1)) * (1 - prog(t, 14.2, 14.9));
      for (let k = 0; k < 4; k++) {
        const ph = fr(t / BEAT / 2 + k / 4), x = S.cx - S.side * (S.w * .32) + S.side * ph * S.w * .7;
        spr(ctx, key, x, S.cy, w * (1 + ph * .4), { a: a * (1 - ph) * .95, tint: k % 2 ? PAL.cream : null });
      }
    } else {
      // finger: arrow ladder climbing
      const a = E.outCubic(prog(t, .3, 1)) * (1 - prog(t, 14.2, 14.9)), sp = drop ? 2.2 : 1.1, n = 9, step = S.h / n * 1.1;
      ctx.save(); ctx.lineWidth = 40; ctx.lineJoin = 'miter'; ctx.globalAlpha = a;
      for (let i = -1; i < n + 1; i++) {
        const y = S.h - fr(t * sp / 2) * step - i * step;
        ctx.strokeStyle = [PAL.cream, PAL.orange, PAL.gold, PAL.pink][((i + 100) % 4)];
        ctx.beginPath(); ctx.moveTo(60, y + 70); ctx.lineTo(S.cx, y - 40); ctx.lineTo(S.w - 60, y + 70); ctx.stroke();
      }
      ctx.restore();
    }
    fade(ctx, S, M);
  } };

  // ---- L4 STARDUST: abstract light / particle -------------------------------------------------------
  C.L4 = { title: 'Stardust — light and particle formation', dur: 15, draw(ctx, t, S, P) {
    const D = 15, M = master(t, D, .3, .8);
    const g = ctx.createRadialGradient(LED.WCX - S.wx, WCY - S.wy, 100, LED.WCX - S.wx, WCY - S.wy, 5200); g.addColorStop(0, '#1b0c12'); g.addColorStop(.5, '#0a0610'); g.addColorStop(1, '#030206');
    ctx.fillStyle = g; ctx.fillRect(0, 0, S.w, S.h);
    const mid = LED.SCREENS[3], lw = logoFit(mid.w * .6, mid.h * .72), lh = lw * LOGO_AR, lx = mid.wx + mid.cx - lw / 2, ly = mid.wy + mid.cy - lh / 2;
    const r = rng(5);
    ctx.save(); toWorld(ctx, S); ctx.globalCompositeOperation = 'lighter';
    const conv = (i, n) => E.inOutCubic(prog(t, .8 + (i / n) * 1.6, 4.2 + (i / n) * 1.2));
    const burst = E.outCubic(prog(t, 11.6, 14.2));
    const pts = P.logoPts, n = pts.length;
    for (let i = 0; i < n; i++) {
      const p = pts[i], sx = hash(i * 1.3) * LED.MAP_W, sy = hash(i * 7.1) * 2048, hx = lx + p.u * lw, hy = ly + p.v * lh;
      const c = conv(i, n), sw = (1 - c) * Math.sin(c * Math.PI) * 600 * (hash(i) - .5);
      let x = mix(sx, hx, c) + sw + Math.sin(t * 1.3 + i) * 3 * c, y = mix(sy, hy, c) + Math.cos(t * .9 + i) * 3 * c;
      if (burst > 0) { const a = Math.atan2(hy - WCY, hx - WCX) + (hash(i * 3) - .5) * 1.2, dd = burst * (1500 + hash(i * 5) * 4500); x += Math.cos(a) * dd; y += Math.sin(a) * dd; }
      if (x < S.wx - 10 || x > S.wx + S.w + 10 || y < S.wy - 10 || y > S.wy + S.h + 10) continue;
      const s = c > .98 && burst === 0 ? 4 : 5 + hash(i * 9) * 4;
      ctx.globalAlpha = (.35 + .65 * c) * (1 - burst * .7) * (.7 + .3 * Math.sin(t * 6 + i));
      ctx.fillStyle = c > .9 ? p.col : (hash(i * 2) > .5 ? '#FFD39A' : '#FF7A3D'); ctx.fillRect(x, y, s, s);
    }
    // zigzag formations on the side screens
    for (const sd of [LED.SCREENS[2], LED.SCREENS[4]]) {
      const zw = sd.w * .7, zh = zw * SPR.zig.h / SPR.zig.w, zx = sd.wx + sd.cx - zw / 2, zy = sd.wy + sd.cy - zh / 2;
      P.zigPts.forEach((p, i) => {
        const c = E.inOutCubic(prog(t, 2.5 + (i / P.zigPts.length), 5.5 + i / P.zigPts.length)), ox = hash(i + sd.ix) * sd.w + sd.wx, oy = hash(i * 3 + sd.ix) * 2048;
        let x = mix(ox, zx + p.u * zw, c), y = mix(oy, zy + p.v * zh + Math.sin(t * 2 + p.u * 8) * 40 * c, c);
        if (burst > 0) { x += (hash(i * 4) - .5) * burst * 3000; y += (hash(i * 6) - .5) * burst * 3000; }
        if (x < S.wx || x > S.wx + S.w) return; ctx.globalAlpha = .4 + .6 * c; ctx.fillStyle = c > .9 ? '#F0642A' : '#FFC38A'; ctx.fillRect(x, y, 7, 7);
      });
    }
    // ambient rising sparks everywhere (fingers and IMAG get vertical fountains)
    for (let i = 0; i < 700; i++) {
      const fx = hash(i * 11.7), vx = (S.kind === 'finger' || S.kind === 'imag') ? S.wx + S.w * (.5 + (hash(i) - .5) * .7) : fx * LED.MAP_W;
      if (vx < S.wx || vx > S.wx + S.w) continue;
      const y = S.wy + S.h - fr(hash(i * 3.3) + t * (.06 + hash(i * 2) * .12)) * S.h * 1.1; ctx.globalAlpha = .25 + .5 * hash(i * 5); ctx.fillStyle = '#FFB070'; ctx.fillRect(vx + Math.sin(t * 2 + i) * 20, y, 4, 4 + hash(i) * 14);
    }
    ctx.restore();
    if (S.kind === 'mid') {
      const ia = E.inOutCubic(prog(t, 4.8, 6.2)) * (1 - E.inCubic(prog(t, 11.2, 11.8)));
      glow(ctx, S.cx, S.cy, lw * .8, 'rgba(255,140,60,.35)', ia);
      logo(ctx, S.cx, S.cy, lw, ia); sweepImg(ctx, IMG.lol, S.cx, S.cy, lw, prog(t, 6.4, 7.6), 'rgba(255,250,235,.9)', .1);
    }
    if (S.kind === 'imag') { const ia = E.inOutCubic(prog(t, 5.2, 6.6)) * (1 - prog(t, 11.2, 11.8)); const w = logoFit(S.w * .8, S.h * .4); glow(ctx, S.cx, S.h * .42, w, 'rgba(255,140,60,.3)', ia); logo(ctx, S.cx, S.h * .42, w, ia); }
    fade(ctx, S, M);
  } };

  // ---- L5 TYPE ENGINE: experimental kinetic typography ------------------------------------------------
  const W3 = ['LIVE', 'OUT', 'LOUD'];
  C.L5 = { title: 'Type Engine — experimental kinetic typography', dur: 15, draw(ctx, t, S) {
    const D = 15, M = master(t, D, .05, .25), b = beatN(t), pl = pulse(t, 7), inv = Math.floor(t / (BEAT * 2)) % 2 === 1;
    const A = t < 3.84, B = t >= 3.84 && t < 10.56, Cc = t >= 10.56;
    const F = { fam: 'Archivo', w: 400 };
    if (A) {                                   // beat slams: one word per beat, full screen, colour flip
      const wd = W3[b % 3], fg = b % 2 ? PAL.ink : PAL.cream, bg = b % 2 ? PAL.orange : PAL.ink;
      fill(ctx, S, bg);
      const sq = 1 + .25 * pl;                // squash on impact
      if (S.kind === 'finger') {
        const sz = fitText(ctx, wd, S.h * .92, S.w * .86, F); ctx.save(); ctx.translate(S.cx, S.cy); ctx.scale(1, 1); vText(ctx, S, wd, 0, 0, sz, { ...F, color: fg }); ctx.restore();
      } else if (S.kind === 'imag') {         // stacked LIVE / OUT / LOUD with the current word lit
        const sz = Math.min(...W3.map(w => fitText(ctx, w, S.w * .9, S.h * .29, F)));
        W3.forEach((w, i) => T(ctx, w, S.cx, S.h * (.2 + i * .3) + sz * .37, { ...F, size: sz, color: w === wd ? fg : null, stroke: w === wd ? null : [fg, 6] }));
      } else {
        const sz = fitText(ctx, wd, S.w * .92, S.h * .8, F);
        ctx.save(); ctx.translate(S.cx, S.cy); ctx.scale(1 / Math.sqrt(sq), sq);
        T(ctx, wd, 0, sz * .37, { ...F, size: sz, color: S.kind === 'side' ? null : fg, stroke: S.kind === 'side' ? [fg, 10] : null }); ctx.restore();
      }
    } else if (B) {                            // rows of LIVE OUT LOUD sliding in alternate directions across the whole stage
      fill(ctx, S, inv ? PAL.cream : PAL.ink);
      const fg = inv ? PAL.ink : PAL.cream, rowH = 2048 / 7, sz = rowH * 1.16;
      const p = E.outExpo(prog(t, 3.84, 4.6));
      ctx.save(); toWorld(ctx, S);
      setFont(ctx, 'Archivo', sz, 400, false, 0); const unit = ctx.measureText('LIVE OUT LOUD ').width;
      for (let r = 0; r < 8; r++) {
        const dir = r % 2 ? 1 : -1, sp = 340 + r * 40, comp = 1 - .55 * Math.abs(Math.sin(t * 1.6 + r * .7)) * prog(t, 6.72, 7.2) * (1 - prog(t, 9.6, 10.08));
        const y = r * rowH + rowH * .5;
        let x0 = ((dir * t * sp) % unit) - unit + (1 - p) * dir * -3000;
        ctx.save(); ctx.translate(0, y); ctx.scale(1, comp);
        for (let x = x0; x < LED.MAP_W + unit; x += unit) {
          if (x + unit < S.wx || x > S.wx + S.w) continue;
          const hot = (r + Math.floor(x / unit)) % 5 === 0;
          T(ctx, 'LIVE OUT LOUD', x, sz * .36, { ...F, size: sz, align: 'left', color: r % 2 ? null : (hot ? PAL.orange : fg), stroke: r % 2 ? [hot ? PAL.orange : fg, 5] : null });
        }
        ctx.restore();
      }
      ctx.restore();
    } else {                                   // collapse to a line, then the logo
      const c = E.inExpo(prog(t, 10.56, 11.04)), lp = E.outBack(prog(t, 11.04, 11.6), 1.4), out = E.inCubic(prog(t, 14.2, 14.9));
      fill(ctx, S, PAL.ink);
      ctx.fillStyle = PAL.orange; const lh = mix(S.h, 6, c) * (1 - lp); ctx.fillRect(0, S.cy - lh / 2, S.w, lh);
      if (lp > 0) {
        if (S.kind === 'mid') { glow(ctx, S.cx, S.cy, S.w * .4, 'rgba(240,100,42,.35)', lp); logo(ctx, S.cx, S.cy, logoFit(S.w * .6, S.h * .78) * mix(.6, 1, lp) * (1 + .02 * pl), 1 - out); }
        else if (S.kind === 'side') { const sz = fitText(ctx, 'LOL', S.w * .8, S.h * .6, F); ctx.save(); ctx.translate(S.cx, S.cy); ctx.scale(1, lp); T(ctx, 'LOL', 0, sz * .37, { ...F, size: sz, color: null, stroke: [PAL.cream, 8], alpha: 1 - out }); ctx.restore(); }
        else if (S.kind === 'finger') vText(ctx, S, 'LOL', S.cx, S.cy, fitText(ctx, 'LOL', S.h * .8, S.w * .8, F), { ...F, color: PAL.orange, alpha: lp * (1 - out) });
        else logo(ctx, S.cx, S.cy, logoFit(S.w * .86, S.h * .5) * mix(.6, 1, lp), 1 - out);
      }
    }
    fade(ctx, S, M);
  } };

  // ---- L6 ECLIPSE: bold immersive reveal --------------------------------------------------------------
  C.L6 = { title: 'Eclipse — bold immersive reveal', dur: 15, draw(ctx, t, S) {
    const D = 15, M = master(t, D, .01, .05);
    fill(ctx, S, '#000');
    ctx.save(); toWorld(ctx, S);
    const line = E.inOutCubic(prog(t, .4, 2.6)), eye = E.inOutQuart(prog(t, 2.8, 4.2)), flash = prog(t, 4.3, 4.5) * (1 - prog(t, 4.5, 5.4));
    const collapse = E.inExpo(prog(t, 12.4, 14.4));
    // 1. a hairline of light draws outward from the centre across all seven screens
    if (t < 4.6) {
      const half = line * LED.MAP_W / 2, ap = eye * 700;
      const lg = ctx.createLinearGradient(0, WCY - ap - 40, 0, WCY + ap + 40); lg.addColorStop(0, 'rgba(255,120,40,0)'); lg.addColorStop(.5, rgba('#FFE7C4', .9)); lg.addColorStop(1, 'rgba(255,120,40,0)');
      ctx.fillStyle = lg; ctx.fillRect(WCX - half, WCY - ap - 4 - 30 * eye, half * 2, ap * 2 + 8 + 60 * eye);
      ctx.fillStyle = '#FFF6EA'; ctx.fillRect(WCX - half, WCY - 3, half * 2, 6);
      if (eye > 0) { ctx.strokeStyle = rgba(PAL.cream, eye); ctx.lineWidth = 14; ctx.beginPath(); ctx.arc(WCX, WCY, 260 + eye * 300, 0, TAU); ctx.stroke(); glow(ctx, WCX, WCY, 1200 * eye, 'rgba(255,150,60,.6)', eye); }
    }
    // 2. shock rings + corona after the flash
    if (t >= 4.3) {
      const live = 1 - collapse;
      for (let k = 0; k < 7; k++) {
        const ph = (t - 4.4) / 1.6 - k * .22; if (ph < 0) continue; const rr = fr(ph) * 6200 * (k < 1 ? 1 : 1);
        ctx.strokeStyle = rgba(k % 2 ? PAL.orange : PAL.peach, (1 - fr(ph)) * .8 * live); ctx.lineWidth = 40 * (1 - fr(ph)) + 6;
        ctx.beginPath(); ctx.arc(WCX, WCY, rr, 0, TAU); ctx.stroke();
      }
      const n = 72, rot = t * .08;
      ctx.save(); ctx.translate(WCX, WCY); ctx.globalCompositeOperation = 'lighter';
      for (let i = 0; i < n; i++) { const a = rot + i / n * TAU, len = 900 + 2600 * (.5 + .5 * Math.sin(i * 3.7 + t * 2)) * (.6 + .4 * pulse(t, 3)); ctx.strokeStyle = rgba('#FF9A4D', .1 * live); ctx.lineWidth = 18; ctx.beginPath(); ctx.moveTo(Math.cos(a) * 1000, Math.sin(a) * 1000); ctx.lineTo(Math.cos(a) * (1000 + len * live), Math.sin(a) * (1000 + len * live)); ctx.stroke(); }
      ctx.restore();
      const cr = mix(1000, 40, collapse); ctx.strokeStyle = rgba('#FFF1DC', .95); ctx.lineWidth = mix(26, 4, collapse); ctx.beginPath(); ctx.arc(WCX, WCY, cr, 0, TAU); ctx.stroke(); glow(ctx, WCX, WCY, cr * 1.6, 'rgba(255,130,50,.45)', 1);
    }
    ctx.restore();
    // sequential chase: on each beat the screens light outward from the centre
    if (t > 5 && t < 12.4) { const k = beatN(t) % 4; if (S.d === k) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = rgba(PAL.peach, .22 * pulse(t, 4)); ctx.fillRect(0, 0, S.w, S.h); ctx.restore(); } }
    const la = E.outExpo(prog(t, 4.4, 5.4)) * (1 - collapse), hb = 1 + .025 * pulse(t, 6);
    if (S.kind === 'mid' && la > 0) { const w = logoFit(S.w * .56, S.h * .8) * mix(1.5, 1, la) * mix(1, .1, collapse) * hb; logo(ctx, S.cx, S.cy, w, la); sweepImg(ctx, IMG.lol, S.cx, S.cy, w, prog(t, 7, 8), 'rgba(255,255,255,.9)', .1); }
    if (S.kind === 'imag' && la > 0) logo(ctx, S.cx, S.cy, logoFit(S.w * .82, S.h * .5) * hb, la * E.outCubic(prog(t, 5.4, 6)));
    if (S.kind === 'finger' && t > 4.4) { const a = (1 - collapse) * (.4 + .6 * (beatN(t) % 2 === (S.side > 0 ? 1 : 0) ? pulse(t, 3) : 0)); ctx.fillStyle = rgba('#FFE7C4', a); ctx.fillRect(S.w * .3, 0, S.w * .4, S.h); }
    if (flash > 0) { ctx.fillStyle = rgba('#FFF8EE', flash); ctx.fillRect(0, 0, S.w, S.h); }
    fade(ctx, S, M);
  } };

  // =====================================================================================================
  // 02 WIZKID FEATURES
  // =====================================================================================================
  const wordmark = (ctx, x, y, w, a = 1, tint) => spr(ctx, 'wizkid', x, y, w, { a, tint });
  const vig = (ctx, S, a = .7) => { const g = ctx.createRadialGradient(S.cx, S.cy, Math.min(S.w, S.h) * .3, S.cx, S.cy, Math.max(S.w, S.h) * .75); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${a})`); ctx.fillStyle = g; ctx.fillRect(0, 0, S.w, S.h); };
  const goldGrad = (ctx, y0, y1) => { const g = ctx.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, '#FFF4D6'); g.addColorStop(.45, '#F6C26B'); g.addColorStop(.55, '#C98A2E'); g.addColorStop(1, '#FFE3A1'); return g; };

  // ---- W1 ICONIC -----------------------------------------------------------------------------------
  const dustW1 = field(160, 41);
  C.W1 = { title: 'ICONIC — spotlight portrait', dur: 15, draw(ctx, t, S) {
    const D = 15, M = master(t, D, .2, 1);
    fill(ctx, S, '#050505');
    const flick = t < 1.6 ? (hash(Math.floor(t * 18)) > .45 ? 1 : .15) * prog(t, .2, 1.6) : 1, out = E.inCubic(prog(t, 13.4, 14.8));
    const lit = flick * (1 - out);
    // spotlight cone from above (screen-local: every screen gets its own key light)
    const cone = (x, topW, botW, a) => { const g = ctx.createLinearGradient(0, 0, 0, S.h); g.addColorStop(0, rgba('#FFF1D6', .45 * a)); g.addColorStop(1, rgba('#FFF1D6', .03 * a)); ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(x - topW, 0); ctx.lineTo(x + topW, 0); ctx.lineTo(x + botW, S.h); ctx.lineTo(x - botW, S.h); ctx.fill(); };
    if (S.kind === 'mid') {
      cone(S.cx, 120, 1000, lit);
      // ICONIC behind the figure: letters rise in one by one, tracking slowly opens
      const tr = mix(.02, .12, prog(t, 2, 14)), F = { fam: 'Playfair', w: 900, track: tr };
      const sz = fitText(ctx, 'ICONIC', S.w * .92, S.h * .42, { ...F, cap: .72 });
      ctx.save(); ctx.fillStyle = goldGrad(ctx, S.h * .2, S.h * .55);
      T(ctx, 'ICONIC', S.cx, S.h * .52, { ...F, size: sz, color: ctx.fillStyle, alpha: 1 - out, chars: (i, n) => { const p = E.outExpo(prog(t, 1.8 + i * .14, 2.8 + i * .14)); return { a: p, dy: (1 - p) * 140 }; } });
      ctx.restore();
      const z = mix(1, 1.07, prog(t, 0, 15));
      figure(ctx, IMG.wizCut, S.cx, S.h + 20, S.h * 1.02 * z, E.outCubic(prog(t, .6, 2.2)) * (1 - out));
      ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (const p of dustW1) { const x = S.cx + (p.x - .5) * 1600 * (p.y + .3), y = fr(p.y + t * .02 * (1 + p.s)) * S.h; ctx.fillStyle = rgba('#FFE6B8', .45 * p.q * lit); ctx.fillRect(x, y, 3 + p.z * 4, 3 + p.z * 4); } ctx.restore();
      vig(ctx, S, .6);
      logo(ctx, S.w - 260, S.h - 220, 300, E.outCubic(prog(t, 4, 5)) * (1 - out));
    } else if (S.kind === 'side') {
      cone(S.cx, 80, 700, lit * .7);
      const w = S.w * .62, sw = E.inOutCubic(prog(t, 2.6 + (S.side > 0 ? .3 : 0), 3.6 + (S.side > 0 ? .3 : 0)));
      ctx.save(); ctx.beginPath(); ctx.rect(S.cx - w / 2, 0, w * sw, S.h); ctx.clip(); wordmark(ctx, S.cx, S.cy - 60, w, 1 - out); ctx.restore();
      const ra = E.outCubic(prog(t, 3.6, 4.6)) * (1 - out); ctx.fillStyle = goldGrad(ctx, 0, S.h); ctx.globalAlpha = ra;
      const lw = w * ra; ctx.fillRect(S.cx - lw / 2, S.cy + w * .17, lw, 6); ctx.fillRect(S.cx - lw / 2, S.cy - w * .2 - 60, lw, 6); ctx.globalAlpha = 1;
      T(ctx, 'ICONIC', S.cx, S.cy + w * .17 + 150, { fam: 'Serif', italic: true, size: 150, track: .3, color: PAL.gold, alpha: ra });
    } else if (S.kind === 'finger') {
      const sz = S.w * .78 / .72, F = { fam: 'Playfair', w: 900 };
      setFont(ctx, 'Playfair', sz, 900, false, sz * .1); const L = ctx.measureText('ICONIC ').width;
      for (let k = -1; k < 4; k++) { const y = fr(t * .05) * L + k * L; vText(ctx, S, 'ICONIC', S.cx, S.h - y + L / 2, sz, { ...F, track: .1, color: null, stroke: [rgba(PAL.gold, .85 * lit), 3] }); }
    } else {
      // IMAG: the colour portrait, kept natural, framed by the light
      const a = E.outCubic(prog(t, 1.2, 2.8)) * (1 - out);
      ctx.save(); ctx.globalAlpha = a; cover(ctx, IMG.wizCol, 0, 0, S.w, S.h * .86, .5, .38, 1 + .05 * prog(t, 0, 15)); ctx.restore();
      const g = ctx.createLinearGradient(0, S.h * .55, 0, S.h * .86); g.addColorStop(0, 'rgba(5,5,5,0)'); g.addColorStop(1, '#050505'); ctx.fillStyle = g; ctx.fillRect(0, S.h * .55, S.w, S.h * .32);
      wordmark(ctx, S.cx, S.h * .9, S.w * .8, E.outCubic(prog(t, 3, 4)) * (1 - out));
    }
    fade(ctx, S, M);
  } };

  // ---- W2 SUPERSTAR --------------------------------------------------------------------------------
  const starsW2 = field(500, 52);
  const star4 = (ctx, x, y, r, a, col) => { if (a <= 0) return; ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = col; ctx.translate(x, y); for (const [sx, sy] of [[1, .07], [.07, 1]]) { ctx.beginPath(); ctx.moveTo(-r * sx, 0); ctx.lineTo(0, -r * sy); ctx.lineTo(r * sx, 0); ctx.lineTo(0, r * sy); ctx.fill(); } ctx.restore(); glow(ctx, x, y, r * .35, col, a * .7); };
  C.W2 = { title: 'SUPERSTAR — star field portrait', dur: 15, draw(ctx, t, S) {
    const D = 15, M = master(t, D, .3, 1), out = E.inCubic(prog(t, 13.6, 14.8)), pl = pulse(t, 4);
    const g = ctx.createRadialGradient(WCX - S.wx, WCY - S.wy, 0, WCX - S.wx, WCY - S.wy, 5000); g.addColorStop(0, '#5a0d10'); g.addColorStop(.45, '#24060a'); g.addColorStop(1, '#070203');
    ctx.fillStyle = g; ctx.fillRect(0, 0, S.w, S.h);
    // warp star field streaming outward from the stage centre
    ctx.save(); toWorld(ctx, S); ctx.globalCompositeOperation = 'lighter';
    const warp = 1 + 3 * E.inOutCubic(prog(t, 0, 1.5)) * (1 - prog(t, 1.5, 3));
    for (const p of starsW2) {
      const a = p.x * TAU, z = fr(p.y + t * .05 * warp * (.5 + p.s)), r = Math.pow(z, 2) * 6500, x = WCX + Math.cos(a) * r, y = WCY + Math.sin(a) * r * .55;
      if (x < S.wx - 50 || x > S.wx + S.w + 50) continue;
      const len = 4 + z * 40 * warp; ctx.strokeStyle = rgba('#FFE9D0', z * (.5 + .5 * Math.sin(t * 5 + p.p * 30))); ctx.lineWidth = 2 + z * 5;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - Math.cos(a) * len, y - Math.sin(a) * len * .55); ctx.stroke();
    }
    ctx.restore();
    // flares on beats, placed per screen
    const fl = (x, y, s, i) => star4(ctx, x, y, s * (.6 + .6 * pulse(t + i * .12, 3)), 1 - out, '#FFF3DA');
    if (S.kind === 'mid') {
      const F = { fam: 'Anton', track: .02 }, sz = Math.min(fitText(ctx, 'SUPER', S.w * .3, S.h * .4, F), fitText(ctx, 'STAR', S.w * .3, S.h * .4, F));
      const p = E.outExpo(prog(t, 1.4, 2.6)), fillP = E.inOutCubic(prog(t, 2.4, 4.4));
      const gg = ctx.createLinearGradient(0, S.cy - sz * .4, 0, S.cy + sz * .4); gg.addColorStop(0, '#FFF2DC'); gg.addColorStop(1, '#FFB36B');
      [['SUPER', S.w * .2, -1], ['STAR', S.w * .8, 1]].forEach(([wd, x, d]) => {
        ctx.save(); ctx.translate(x + d * (1 - p) * 300, S.cy); ctx.globalAlpha = p * (1 - out);
        T(ctx, wd, 0, sz * .37, { ...F, size: sz, color: null, stroke: [rgba(PAL.cream, .9), 6] });
        ctx.beginPath(); ctx.rect(-S.w, S.h / 2 - S.h * fillP, S.w * 2, S.h); ctx.clip(); T(ctx, wd, 0, sz * .37, { ...F, size: sz, color: gg }); ctx.restore();
      });
      const z = mix(1.12, 1, E.outCubic(prog(t, 0, 4))) * mix(1, 1.05, prog(t, 4, 15));
      ctx.save(); ctx.globalAlpha = E.outCubic(prog(t, .5, 1.8)) * (1 - out);
      const ph = S.h * 1.02 * z, pw = ph * IMG.wizCol.width / IMG.wizCol.height; ctx.drawImage(IMG.wizCol, S.cx - pw / 2, S.h - ph + 10, pw, ph); ctx.restore();
      fl(S.cx - 640, S.h * .22, 220, 0); fl(S.cx + 700, S.h * .7, 160, 2);
      logo(ctx, 250, S.h - 210, 300, E.outCubic(prog(t, 5, 6)) * (1 - out));
    } else if (S.kind === 'side') {
      ctx.save(); ctx.translate(S.cx, S.cy); ctx.rotate(t * .15 * S.side);
      for (let k = 0; k < 3; k++) { ctx.strokeStyle = rgba(k === 1 ? '#FF8A4A' : PAL.cream, .45 * (1 - out)); ctx.lineWidth = 6; const R = S.h * (.42 - k * .1) * (1 + .03 * pl); ctx.beginPath(); for (let i = 0; i <= 10; i++) { const a = -Math.PI / 2 + i / 10 * TAU, rr = i % 2 ? R * .45 : R; ctx.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); } ctx.closePath(); ctx.stroke(); }
      ctx.restore();
      wordmark(ctx, S.cx, S.cy, S.w * .6, E.outCubic(prog(t, 2.8, 3.8)) * (1 - out));
      fl(S.cx + S.side * 600, S.cy - 520, 180, 1);
    } else if (S.kind === 'finger') {
      for (let i = 0; i < 7; i++) { const y = S.h - fr(t * .12 + i / 7) * S.h * 1.1; star4(ctx, S.cx, y, 120 * (.6 + .4 * Math.sin(t * 3 + i)), (1 - out) * .9, i % 2 ? '#FFB36B' : '#FFF3DA'); }
    } else {
      figure(ctx, IMG.wizCut, S.cx, S.h * .9, S.h * .82, E.outCubic(prog(t, 1, 2.5)) * (1 - out));
      const sz = fitText(ctx, 'SUPERSTAR', S.h * .9, S.w * .2, { fam: 'Anton' });
      vText(ctx, S, 'SUPERSTAR', S.side < 0 ? S.w * .16 : S.w * .84, S.h * .46, sz, { fam: 'Anton', color: '#FFB36B', alpha: E.outCubic(prog(t, 2.6, 3.6)) * (1 - out) });
      fl(S.side < 0 ? S.w * .8 : S.w * .2, S.h * .18, 150, 3);
    }
    fade(ctx, S, M);
  } };

  // ---- W3 AFROBEATS -------------------------------------------------------------------------------
  // geometric band patterns (kente / adire inspired, drawn procedurally)
  function band(ctx, x0, x1, y, h, kind, off, cols) {
    const tw = h; const s = Math.floor(x0 / tw) - 1;
    for (let i = s; i * tw + off < x1 + tw; i++) {
      const x = i * tw + off, c = cols[(i % cols.length + cols.length) % cols.length]; ctx.fillStyle = c;
      if (kind === 0) { ctx.beginPath(); ctx.moveTo(x, y + h); ctx.lineTo(x + tw / 2, y); ctx.lineTo(x + tw, y + h); ctx.fill(); }
      else if (kind === 1) { ctx.beginPath(); ctx.moveTo(x + tw / 2, y); ctx.lineTo(x + tw, y + h / 2); ctx.lineTo(x + tw / 2, y + h); ctx.lineTo(x, y + h / 2); ctx.fill(); }
      else if (kind === 2) { ctx.fillRect(x, y, tw / 2, h / 2); ctx.fillRect(x + tw / 2, y + h / 2, tw / 2, h / 2); }
      else { ctx.beginPath(); ctx.arc(x + tw / 2, y + h / 2, h * .32, 0, TAU); ctx.fill(); ctx.fillRect(x, y + h * .46, tw, h * .08); }
    }
  }
  C.W3 = { title: 'AFROBEATS — rhythm and pattern', dur: 15, draw(ctx, t, S) {
    const D = 15, M = master(t, D, .2, .8), out = E.inCubic(prog(t, 13.8, 14.8)), b = beatN(t), pl = pulse(t, 6);
    fill(ctx, S, '#140c07');
    // pattern bands across the stage, stepping one tile on every beat (alternate directions)
    ctx.save(); toWorld(ctx, S);
    const bh = 2048 / 8, reveal = E.outCubic(prog(t, 0, 1.4));
    const cols = [[PAL.orange, '#2a1a10'], [PAL.cream, PAL.deep], [PAL.green, PAL.gold], ['#2a1a10', PAL.orange], [PAL.gold, PAL.green], [PAL.deep, PAL.cream], [PAL.orange, PAL.cream], [PAL.green, '#2a1a10']];
    for (let r = 0; r < 8; r++) {
      const dir = r % 2 ? 1 : -1, step = b + E.outCubic(clamp(beatP(t) * 3)), off = dir * step * bh * .5;
      ctx.save(); ctx.globalAlpha = reveal * (1 - out) * .9; ctx.beginPath(); ctx.rect(0, r * bh, LED.MAP_W * mix(0, 1, reveal), bh); ctx.clip();
      ctx.fillStyle = cols[r][1]; ctx.fillRect(S.wx, r * bh, S.w, bh);
      band(ctx, S.wx, S.wx + S.w, r * bh + 14, bh - 28, r % 4, off % (bh * 4), [cols[r][0], cols[r][0], cols[r][1]]);
      ctx.restore();
    }
    ctx.restore();
    if (S.kind === 'mid') {
      // sun disc + figure + bouncing letters
      const sr = S.h * .38 * (1 + .03 * pl), a = E.outBack(prog(t, .8, 1.6)) * (1 - out);
      ctx.fillStyle = PAL.ink; ctx.globalAlpha = .82 * clamp(a); ctx.fillRect(S.w * .14, 0, S.w * .72, S.h); ctx.globalAlpha = 1;
      ctx.fillStyle = PAL.orange; ctx.beginPath(); ctx.arc(S.cx, S.cy - 120, sr * clamp(a), 0, TAU); ctx.fill();
      ctx.strokeStyle = PAL.gold; ctx.lineWidth = 10; for (let k = 1; k <= 3; k++) { ctx.globalAlpha = clamp(a) * (.6 - k * .15) * (1 + pl); ctx.beginPath(); ctx.arc(S.cx, S.cy - 120, sr + k * 60 + pl * 30, 0, TAU); ctx.stroke(); } ctx.globalAlpha = 1;
      figure(ctx, IMG.wizCut, S.cx, S.h * .86, S.h * .86, E.outCubic(prog(t, 1.2, 2.4)) * (1 - out));
      const F = { fam: 'Anton', track: .04 }, sz = fitText(ctx, 'AFROBEATS', S.w * .66, S.h * .2, F);
      T(ctx, 'AFROBEATS', S.cx, S.h - 70, { ...F, size: sz, color: PAL.cream, alpha: 1 - out, chars: (i, n) => { const p = E.outBack(prog(t, 2 + i * .06, 2.4 + i * .06)); const hop = (b % n) === i ? pl * 60 : 0; return { a: clamp(p * 2), dy: (1 - p) * 200 - hop, s: 1 + (b % n === i ? .12 * pl : 0) }; } });
    } else if (S.kind === 'side') {
      // talking-drum rings + wordmark
      const a = E.outCubic(prog(t, 1, 2)) * (1 - out); ctx.fillStyle = rgba(PAL.ink, .8 * a); ctx.beginPath(); ctx.ellipse(S.cx, S.cy, S.w * .36, S.h * .38, 0, 0, TAU); ctx.fill();
      for (let k = 0; k < 5; k++) { const ph = fr(t / (BEAT * 2) + k / 5); ctx.strokeStyle = rgba(k % 2 ? PAL.gold : PAL.orange, (1 - ph) * a); ctx.lineWidth = 12; ctx.beginPath(); ctx.ellipse(S.cx, S.cy, S.w * .1 + ph * S.w * .26, S.h * .12 + ph * S.h * .26, 0, 0, TAU); ctx.stroke(); }
      wordmark(ctx, S.cx, S.cy, S.w * .5, a);
    } else if (S.kind === 'finger') {
      const a = (1 - out); ctx.fillStyle = rgba(PAL.ink, .7 * a); ctx.fillRect(40, 0, S.w - 80, S.h);
      const n = 12; for (let i = 0; i < n; i++) { const lv = .3 + .7 * Math.abs(Math.sin(i * 1.3 + b * .9)) * (.5 + .5 * pl); ctx.fillStyle = i % 3 ? PAL.orange : PAL.gold; const hh = S.h / n - 18; ctx.globalAlpha = a; ctx.fillRect(S.cx - (S.w - 120) * lv / 2, i * S.h / n + 9, (S.w - 120) * lv, hh); } ctx.globalAlpha = 1;
    } else {
      const m = 70, a = E.outCubic(prog(t, 1, 2.4)) * (1 - out); ctx.save(); ctx.globalAlpha = a; cover(ctx, IMG.wizCol, m, m, S.w - m * 2, S.h * .8 - m, .5, .35, 1.02); ctx.restore();
      ctx.strokeStyle = PAL.gold; ctx.lineWidth = 12; ctx.globalAlpha = a; ctx.strokeRect(m, m, S.w - m * 2, S.h * .8 - m); ctx.globalAlpha = 1;
      const sz = fitText(ctx, 'AFROBEATS', S.w * .86, S.h * .12, { fam: 'Anton' }); T(ctx, 'AFROBEATS', S.cx, S.h * .92, { fam: 'Anton', size: sz, color: PAL.cream, alpha: a });
    }
    fade(ctx, S, M);
  } };

  // ---- W4 HEADLINER: red band duality ---------------------------------------------------------------
  C.W4 = { title: 'HEADLINER — red band duality', dur: 15, draw(ctx, t, S) {
    const D = 15, M = master(t, D, .05, .4), b = beatN(t), pl = pulse(t, 6);
    const sec = t < 3.84 ? 0 : t < 11.52 ? 1 + (Math.floor((t - 3.84) / (BEAT * 4)) % 3) : 4;   // hard cuts every 4 beats
    const R = PAL.red, F = { fam: 'Anton', track: .06 };
    const bandRow = (y, h, dir, sp, fg, bgc) => {
      ctx.fillStyle = bgc; ctx.fillRect(0, y, S.w, h); const sz = h * .78; setFont(ctx, 'Anton', sz, 400, false, sz * .06); const u = ctx.measureText('HEADLINER  ').width;
      ctx.save(); ctx.beginPath(); ctx.rect(0, y, S.w, h); ctx.clip(); let x0 = ((dir * t * sp - S.wx) % u) - u; for (let x = x0; x < S.w + u; x += u) T(ctx, 'HEADLINER', x, y + h / 2 + sz * .36, { ...F, size: sz, align: 'left', color: fg }); ctx.restore();
    };
    if (sec === 0) {                                // band sweeps on, then the figure cuts in
      fill(ctx, S, '#000');
      const p = E.inOutQuart(prog(t, .2, 1.6)), bh = 420;
      ctx.save(); toWorld(ctx, S); ctx.fillStyle = R; ctx.fillRect(0, WCY - bh / 2, LED.MAP_W * p, bh); ctx.restore();
      if (t > 1.6) { ctx.save(); ctx.translate(0, WCY - S.wy - bh / 2); bandRow(0, bh, 1, 600, '#fff', R); ctx.restore(); }
      if (S.kind === 'mid' && t > 2.4) figure(ctx, IMG.wizCut, S.cx, S.h + 10, S.h * 1.04, t > 2.88 ? 1 : (beatN(t) % 2 ? 1 : 0));
    } else if (sec === 1) {                         // B&W portrait, red band through the chest, wordmark behind
      fill(ctx, S, '#0b0b0b');
      if (S.kind === 'mid') { wordmark(ctx, S.cx, S.h * .3, S.w * .9, .22); ctx.save(); ctx.translate(0, S.h * .62); bandRow(0, 300, -1, 500, '#fff', R); ctx.restore(); figure(ctx, IMG.wizCut, S.cx, S.h + 10, S.h * 1.04 * (1 + .01 * pl)); }
      else if (S.kind === 'side') { ctx.save(); ctx.translate(0, S.cy - 260); bandRow(0, 520, S.side, 700, '#000', R); ctx.restore(); }
      else if (S.kind === 'finger') { fill(ctx, S, R); vText(ctx, S, 'HEADLINER', S.cx, S.cy, fitText(ctx, 'HEADLINER', S.h * .94, S.w * .8, F), { ...F, color: '#000' }); }
      else { fill(ctx, S, '#0b0b0b'); figure(ctx, IMG.wizCut, S.cx, S.h * .94, S.h * .9); ctx.save(); ctx.translate(0, S.h * .7); bandRow(0, 200, S.side, 400, '#fff', R); ctx.restore(); }
    } else if (sec === 2) {                         // full red: black silhouette, white wordmark
      fill(ctx, S, R);
      if (S.kind === 'mid') { figure(ctx, tinted(IMG.wizCut, '#000'), S.cx + S.w * .2, S.h + 10, S.h * 1.04); wordmark(ctx, S.cx - S.w * .14, S.cy, S.w * .6); }
      else if (S.kind === 'side') { const sz = fitText(ctx, 'HEADLINER', S.w * .86, S.h * .3, F); T(ctx, 'HEADLINER', S.cx, S.cy + sz * .37, { ...F, size: sz, color: '#000' }); }
      else if (S.kind === 'finger') { fill(ctx, S, '#000'); vText(ctx, S, 'HEADLINER', S.cx, S.cy, fitText(ctx, 'HEADLINER', S.h * .94, S.w * .8, F), { ...F, color: R }); }
      else { figure(ctx, tinted(IMG.wizCut, '#000'), S.cx, S.h, S.h * .95); }
    } else if (sec === 3) {                         // wordmark full frame, stage-wide
      fill(ctx, S, '#000');
      ctx.save(); toWorld(ctx, S); const ww = LED.MAP_W * .9; spr(ctx, 'wizkid', WCX, WCY, ww * (1 + .01 * pl)); ctx.restore();
      ctx.fillStyle = rgba(R, .9); ctx.fillRect(0, S.h * .5 - 6, S.w, 12);
    } else {                                        // close: logo on mid, band holds elsewhere
      fill(ctx, S, '#000'); const p = E.outExpo(prog(t, 11.52, 12.2)), out = E.inCubic(prog(t, 14.2, 14.9));
      if (S.kind === 'mid') { ctx.fillStyle = R; ctx.fillRect(0, S.cy - 280 * p, S.w, 560 * p); logo(ctx, S.cx, S.cy, logoFit(S.w * .5, S.h * .7), p * (1 - out)); }
      else { ctx.save(); ctx.translate(0, WCY - S.wy - 210); ctx.globalAlpha = 1 - out; bandRow(0, 420, S.side || 1, 600, '#fff', R); ctx.restore(); }
    }
    if (sec >= 1 && sec <= 3 && beatP(t) < .12 && (b % 4 === 0)) { ctx.fillStyle = 'rgba(255,255,255,.25)'; ctx.fillRect(0, 0, S.w, S.h); }
    fade(ctx, S, M);
  } };

  // =====================================================================================================
  // 03 TALENT — walk-on system (one template, artist-specific background seeded by the name)
  // =====================================================================================================
  const TPAL = [[PAL.orange, PAL.cream, '#1a0b06'], [PAL.pink, PAL.gold, '#1d0714'], ['#2ED3B7', PAL.cream, '#05161a'], [PAL.gold, PAL.orange, '#141008'], ['#7A5CFF', PAL.peach, '#0e0a1f'], [PAL.red, PAL.cream, '#120404'], ['#3FA9F5', PAL.gold, '#061424'], [PAL.peach, PAL.deep, '#170d08']];
  const seedOf = s => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);
  C.TALENT = { title: 'Talent walk-on', dur: 10, draw(ctx, t, S, P) {
    const D = 10, M = master(t, D, .05, .5), TL = P.talent, seed = seedOf(TL.slug), pal = TPAL[seed % TPAL.length], style = (seed >> 3) % 4;
    const [A1, A2, BG] = pal, pl = pulse(t, 5), out = E.inCubic(prog(t, 9.2, 9.95));
    fill(ctx, S, BG);
    // artist background (style by seed): rays / rings / diagonal stripes / dot grid — all world-continuous
    ctx.save(); toWorld(ctx, S); const bgA = E.outCubic(prog(t, 0, 1)) * (1 - out);
    ctx.globalAlpha = bgA * .55;
    if (style === 0) { ctx.translate(WCX, WCY); for (let i = 0; i < 48; i++) { const a = t * .1 + i / 48 * TAU; ctx.fillStyle = i % 2 ? A1 : BG; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a) * 7000, Math.sin(a) * 7000); ctx.lineTo(Math.cos(a + .065) * 7000, Math.sin(a + .065) * 7000); ctx.fill(); } }
    else if (style === 1) { for (let k = 0; k < 16; k++) { const r = fr(k / 16 + t * .08) * 6000; ctx.strokeStyle = k % 3 ? A1 : A2; ctx.lineWidth = 60; ctx.beginPath(); ctx.arc(WCX, WCY, r, 0, TAU); ctx.stroke(); } }
    else if (style === 2) { ctx.fillStyle = A1; for (let x = -2400 + fr(t * .2) * 400; x < LED.MAP_W + 2400; x += 400) { if (x + 2400 < S.wx || x - 2400 > S.wx + S.w) continue; ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x + 160, 0); ctx.lineTo(x + 160 - 1200, 2048); ctx.lineTo(x - 1200, 2048); ctx.fill(); } }
    else { ctx.fillStyle = A1; for (let y = 40; y < 2048; y += 110) for (let x = Math.floor(S.wx / 110) * 110 + 55; x < S.wx + S.w + 110; x += 110) { const r = 10 + 26 * (.5 + .5 * Math.sin(x * .002 + y * .003 - t * 3)); ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill(); } }
    ctx.restore();
    // intro stinger: LOL logo flash, then light burst
    const sting = prog(t, .1, 1.3), burst = E.outExpo(prog(t, 1.1, 1.8));
    if (t < 1.5) { const a = Math.sin(sting * Math.PI); if (S.kind === 'mid' || S.kind === 'imag') logo(ctx, S.cx, S.cy, logoFit(S.w * .5, S.h * .5) * mix(.85, 1.05, sting), a); }
    if (t > 1.1 && t < 2.2) { ctx.save(); toWorld(ctx, S); glow(ctx, WCX, WCY, burst * 7000, rgba(A2, .9 * (1 - prog(t, 1.6, 2.2))), 1); ctx.restore(); }
    const name = TL.name, F = { fam: 'Anton', track: .02 }, nameIn = t - 1.6;
    // motion type: name rows sliding behind (outline), every screen
    if (nameIn > 0) {
      ctx.save(); const rows = S.kind === 'finger' ? 0 : 5, rh = S.h / rows, sz = rh * .9;
      for (let r = 0; r < rows; r++) { setFont(ctx, 'Anton', sz, 400, false, sz * .04); const u = ctx.measureText(name + '   ').width; const dir = r % 2 ? 1 : -1; let x0 = ((dir * t * 260 - S.wx) % u) - u; for (let x = x0; x < S.w + u; x += u) T(ctx, name, x, r * rh + rh / 2 + sz * .36, { ...F, size: sz, align: 'left', color: null, stroke: [rgba(A2, .16 * (1 - out)), 4] }); }
      ctx.restore();
    }
    const nameAnim = (x, y, sz, col, align = 'center') => T(ctx, name, x, y, { ...F, size: sz, color: col, align, alpha: 1 - out, chars: (i, n) => { const p = E.outExpo(prog(nameIn, i * .05, .7 + i * .05)); return { a: clamp(p * 2), dy: (1 - p) * sz * .8, s: mix(1.4, 1, p) }; } });
    if (S.kind === 'mid') {
      const ph = TL.img; let sz = fitText(ctx, name, S.w * .9, S.h * .42, F);
      if (ph) { nameAnim(S.cx, S.h * .5, sz * (1 + .01 * pl), PAL.cream); figure(ctx, ph, S.cx, S.h + 10, S.h * .98, E.outCubic(prog(t, 1.9, 2.8)) * (1 - out)); }
      else { nameAnim(S.cx, S.cy + sz * .36, sz * (1 + .015 * pl), PAL.cream); }
      logo(ctx, S.cx, S.h - 170, 260, E.outCubic(prog(nameIn, 1, 1.6)) * (1 - out));
    } else if (S.kind === 'side') {
      const sz = fitText(ctx, name, S.w * .72, S.h * .26, F); nameAnim(S.cx, S.cy + sz * .36, sz, A1);
    } else if (S.kind === 'finger') {
      const sz = fitText(ctx, name, S.h * .9, S.w * .78, F); if (nameIn > 0) vText(ctx, S, name, S.cx, S.cy, sz, { ...F, color: A1, alpha: E.outCubic(prog(nameIn, .2, .8)) * (1 - out) });
    } else if (nameIn > 0) {
      const words = name.split(' '), sz = Math.min(...words.map(w => fitText(ctx, w, S.w * .86, S.h * .5 / words.length, F)));
      words.forEach((w, i) => T(ctx, w, S.cx, S.h * .45 + (i - (words.length - 1) / 2) * sz * 1.0 + sz * .36, { ...F, size: sz, color: PAL.cream, alpha: E.outCubic(prog(nameIn, i * .15, .6 + i * .15)) * (1 - out) }));
      logo(ctx, S.cx, S.h * .82, S.w * .4, E.outCubic(prog(nameIn, .8, 1.4)) * (1 - out));
    }
    fade(ctx, S, M);
  } };

  // =====================================================================================================
  // 04 FESTIVAL LOOPS
  // =====================================================================================================
  // F01 kinetic type — LET'S GO
  C.F01 = { title: "Kinetic type — LET'S GO", dur: 15, draw(ctx, t, S) {
    const M = master(t, 15, .05, .3), b = beatN(t), pl = pulse(t, 6), F = { fam: 'Archivo' };
    const cols = [[PAL.cream, PAL.ink], [PAL.orange, PAL.cream], [PAL.ink, PAL.orange], [PAL.pink, PAL.cream]];
    const [bg, fg] = cols[Math.floor(b / 2) % 4]; fill(ctx, S, bg);
    if (S.kind === 'finger') { const sz = fitText(ctx, "LET'S GO", S.h * .92, S.w * .82, F); vText(ctx, S, "LET'S GO", S.cx, S.cy + (beatP(t) < .5 ? 0 : 0), sz, { ...F, color: fg }); fade(ctx, S, M); return; }
    // rows whose heights breathe with the beat (the stacked-type poster idea, animated)
    const n = S.kind === 'imag' ? 7 : 4; const ws = []; let tot = 0;
    for (let r = 0; r < n; r++) { const w = 1 + .9 * Math.max(0, Math.sin(t * 2.6 + r * 1.3 + S.ix)) + (r === b % n ? 1.4 * pl : 0); ws.push(w); tot += w; }
    let y = 0;
    for (let r = 0; r < n; r++) {
      const h = ws[r] / tot * S.h; const sz = fitText(ctx, "LET'S GO", S.w * .96, 1000, F);
      ctx.save(); ctx.beginPath(); ctx.rect(0, y, S.w, h); ctx.clip(); ctx.translate(S.cx, y + h / 2); ctx.scale(1, h / (sz * .74));
      T(ctx, "LET'S GO", 0, sz * .37, { ...F, size: sz, color: r % 2 ? null : fg, stroke: r % 2 ? [fg, 7] : null }); ctx.restore(); y += h;
    }
    fade(ctx, S, M);
  } };

  // F02 3D abstract — tunnel of frames flying through the stage
  C.F02 = { title: '3D abstract — frame tunnel', dur: 15, draw(ctx, t, S) {
    const M = master(t, 15, .3, .8); fill(ctx, S, '#06040a');
    ctx.save(); toWorld(ctx, S); ctx.translate(WCX + Math.sin(t * .4) * 300, WCY + Math.cos(t * .3) * 120);
    const n = 28;
    for (let i = n - 1; i >= 0; i--) {
      const z = fr(i / n - t * .07), sc = 1 / (z * 4 + .04) * 620, rot = t * .25 + i * .18, a = clamp(1 - z) * clamp(z * 8);
      const hue = mix(18, 340, (i % 7) / 7);
      ctx.save(); ctx.rotate(rot); ctx.strokeStyle = `hsla(${hue},90%,${55 + 20 * (1 - z)}%,${a})`; ctx.lineWidth = Math.max(4, 60 / (z * 4 + .3));
      const r = sc; ctx.beginPath(); for (let k = 0; k < 6; k++) { const an = k / 6 * TAU; ctx.lineTo(Math.cos(an) * r * 1.6, Math.sin(an) * r); } ctx.closePath(); ctx.stroke();
      ctx.restore();
    }
    ctx.restore();
    if (S.kind === 'mid') {
      const p = E.outExpo(prog(t, 5.5, 6.6)) * (1 - E.inExpo(prog(t, 10.2, 11))), F = { fam: 'Anton', track: .14 };
      const sz = fitText(ctx, 'LIVE WITHOUT LIMITS', S.w * .8, S.h * .18, F);
      ctx.save(); ctx.translate(S.cx, S.cy); ctx.scale(mix(.2, 1, p), mix(.2, 1, p)); T(ctx, 'LIVE WITHOUT LIMITS', 0, sz * .36, { ...F, size: sz, color: PAL.cream, alpha: p }); ctx.restore();
    }
    fade(ctx, S, M);
  } };

  // F03 particles — FEEL THE ENERGY
  C.F03 = { title: 'Particles — FEEL THE ENERGY', dur: 15, draw(ctx, t, S) {
    const M = master(t, 15, .3, .8); fill(ctx, S, '#05040a');
    ctx.save(); toWorld(ctx, S); ctx.globalCompositeOperation = 'lighter';
    for (let i = 0; i < 4200; i++) {         // stateless flow: each particle follows a looping Lissajous-like path through a curl field
      const ph = hash(i * 1.7) * TAU, sp = .05 + hash(i * 3.1) * .08, u = fr(hash(i * 5.3) + t * sp);
      const x = u * (LED.MAP_W + 800) - 400, yb = hash(i * 9.1) * 2048, y = yb + Math.sin(u * 9 + ph + t * .6) * 220 + Math.sin(u * 23 + ph) * 60;
      if (x < S.wx - 60 || x > S.wx + S.w + 60) continue;
      const len = 60 + hash(i) * 140, dy = Math.cos(u * 9 + ph + t * .6) * 9 * 220 / (LED.MAP_W) * len;
      ctx.strokeStyle = hash(i * 2) > .7 ? 'rgba(255,90,140,.7)' : (hash(i * 4) > .5 ? 'rgba(255,170,80,.75)' : 'rgba(255,230,200,.6)'); ctx.lineWidth = 5 + hash(i * 6) * 8;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - len, y - dy); ctx.stroke();
    }
    ctx.restore();
    const words = ['FEEL', 'THE', 'ENERGY'], F = { fam: 'Archivo' };
    const k = Math.floor(t / (BEAT * 4)) % 4, local = fr(t / (BEAT * 4)), p = E.outExpo(clamp(local * 4)), o = 1 - E.inCubic(prog(local, .85, 1));
    if (S.kind === 'mid') {
      if (k < 3) { const sz = fitText(ctx, words[k], S.w * .8, S.h * .55, F); ctx.save(); ctx.translate(S.cx, S.cy); ctx.scale(mix(1.3, 1, p), mix(1.3, 1, p)); T(ctx, words[k], 0, sz * .37, { ...F, size: sz, color: PAL.cream, alpha: p * o }); ctx.restore(); }
      else { const sz = fitText(ctx, 'FEEL THE ENERGY', S.w * .9, S.h * .3, F); T(ctx, 'FEEL THE ENERGY', S.cx, S.cy + sz * .37, { ...F, size: sz, color: PAL.orange, alpha: p * o }); }
    } else if (S.kind === 'imag') {
      const sz = Math.min(...words.map(w => fitText(ctx, w, S.w * .84, S.h * .2, F))); words.forEach((w, i) => T(ctx, w, S.cx, S.h * (.3 + i * .22) + sz * .37, { ...F, size: sz, color: i === k ? PAL.orange : null, stroke: i === k ? null : [rgba(PAL.cream, .7), 4] }));
    } else if (S.kind === 'finger') vText(ctx, S, 'ENERGY', S.cx, S.cy, fitText(ctx, 'ENERGY', S.h * .9, S.w * .8, F), { ...F, color: null, stroke: [rgba(PAL.cream, .6 + .4 * pulse(t)), 4] });
    fade(ctx, S, M);
  } };

  // F04 neon — NO LIMITS
  function neon(ctx, draw, col, on) {
    if (on <= 0) return; ctx.save(); ctx.globalAlpha = on; ctx.strokeStyle = col; ctx.shadowColor = col;
    ctx.lineWidth = 26; ctx.shadowBlur = 60; draw(); ctx.lineWidth = 10; ctx.shadowBlur = 20; ctx.strokeStyle = '#FFF4EC'; draw(); ctx.restore();
  }
  const flick = (t, t0, s) => t < t0 ? 0 : t < t0 + .6 ? (hash(Math.floor(t * 25) * 7 + s) > .5 ? 1 : .1) : (hash(Math.floor(t * 6) + s) > .985 ? .3 : 1);
  C.F04 = { title: 'Neon — NO LIMITS', dur: 15, draw(ctx, t, S) {
    const M = master(t, 15, .1, .6); fill(ctx, S, '#07060b');
    // faint grid wall
    ctx.strokeStyle = 'rgba(255,255,255,.04)'; ctx.lineWidth = 2; for (let x = 0; x < S.w; x += 64) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, S.h); ctx.stroke(); } for (let y = 0; y < S.h; y += 64) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(S.w, y); ctx.stroke(); }
    const F = { fam: 'Archivo' };
    if (S.kind === 'mid') {
      const sz = fitText(ctx, 'NO LIMITS', S.w * .84, S.h * .4, F);
      const on = flick(t, .6, 1); glow(ctx, S.cx, S.cy, S.w * .5, 'rgba(255,60,140,.22)', on);
      neon(ctx, () => { setFont(ctx, 'Archivo', sz, 400); ctx.textAlign = 'center'; ctx.lineJoin = 'round'; ctx.strokeText('NO LIMITS', S.cx, S.cy + sz * .37); }, '#FF3C8E', on);
      neon(ctx, () => { ctx.beginPath(); const w = S.w * .7, y = S.cy + sz * .37 + 160, n = 10; for (let i = 0; i <= n; i++) ctx.lineTo(S.cx - w / 2 + i * w / n, y + (i % 2 ? -50 : 50)); ctx.stroke(); }, '#FF8A3D', flick(t, 1.6, 2));
    } else if (S.kind === 'side') {
      neon(ctx, () => { const h = S.h * .5, x = S.cx, d = S.side; for (let k = 0; k < 3; k++) { const ox = x + d * (k - 1) * 260 + d * fr(t / (BEAT * 2)) * 260; ctx.beginPath(); ctx.moveTo(ox - d * 160, S.cy - h / 2); ctx.lineTo(ox + d * 160, S.cy); ctx.lineTo(ox - d * 160, S.cy + h / 2); ctx.stroke(); } }, S.side < 0 ? '#3FD3FF' : '#FF8A3D', flick(t, 1 + S.side * .2, 3 + S.ix));
    } else if (S.kind === 'finger') {
      neon(ctx, () => { ctx.beginPath(); ctx.moveTo(S.cx, 60); ctx.lineTo(S.cx, S.h - 60); ctx.stroke(); for (let k = 0; k < 6; k++) { const y = fr(t * .3 + k / 6) * S.h; ctx.beginPath(); ctx.arc(S.cx, y, 50, 0, TAU); ctx.stroke(); } }, '#FFD13F', flick(t, 1.2, 5 + S.ix));
    } else {
      const sz = fitText(ctx, 'LOL', S.w * .8, S.h * .3, F);
      neon(ctx, () => { setFont(ctx, 'Archivo', sz, 400); ctx.textAlign = 'center'; ctx.lineJoin = 'round'; ctx.strokeText('LOL', S.cx, S.h * .35 + sz * .37); }, '#3FD3FF', flick(t, 1.4, 8 + S.ix));
      const s2 = fitText(ctx, 'NO LIMITS', S.w * .8, S.h * .1, F); neon(ctx, () => { setFont(ctx, 'Archivo', s2, 400); ctx.textAlign = 'center'; ctx.strokeText('NO LIMITS', S.cx, S.h * .68 + s2 * .37); }, '#FF3C8E', flick(t, 2.2, 9 + S.ix));
    }
    fade(ctx, S, M);
  } };

  // F05 liquid — ONE EXPERIENCE
  C.F05 = { title: 'Liquid — ONE EXPERIENCE', dur: 15, draw(ctx, t, S) {
    const M = master(t, 15, .3, .8);
    const cols = ['#2A0D2E', '#5B1440', '#A3214E', '#E8336B', '#F0642A', '#F6A04D', '#F6C26B', '#FFE3B8'];
    fill(ctx, S, cols[0]);
    ctx.save(); toWorld(ctx, S);
    const nb = 18;
    for (let k = 0; k < nb; k++) {          // stacked liquid bands, each a flowing sine contour (op-art)
      const base = (k + 1) / nb * 2400 - 200, c = cols[k % cols.length];
      ctx.fillStyle = c; ctx.beginPath(); ctx.moveTo(S.wx - 10, 2100);
      for (let x = S.wx - 10; x <= S.wx + S.w + 40; x += 40) {
        const y = base + Math.sin(x * .0011 + t * .7 + k * .5) * 160 + Math.sin(x * .0031 - t * 1.1 + k) * 60 + Math.sin(Math.hypot(x - WCX, 900) * .002 - t * 1.4) * 90;
        ctx.lineTo(x, y);
      }
      ctx.lineTo(S.wx + S.w + 40, 2100); ctx.fill();
    }
    ctx.restore();
    if (S.kind === 'mid') {
      const F = { fam: 'Archivo' }, sz = fitText(ctx, 'EXPERIENCE', S.w * .8, S.h * .2, F), p = E.outCubic(prog(t, 2, 3.4)) * (1 - prog(t, 13.4, 14.4));
      T(ctx, 'ONE', S.cx, S.cy - sz * .25, { ...F, size: sz * 2.1, color: PAL.cream, alpha: p, chars: (i) => ({ dy: Math.sin(t * 2.4 + i * .7) * 50 }) });
      T(ctx, 'EXPERIENCE', S.cx, S.cy + sz * 1.25, { ...F, size: sz, color: PAL.cream, alpha: p, chars: (i) => ({ dy: Math.sin(t * 2.4 + i * .5) * 40 }) });
    } else if (S.kind === 'imag') {
      const F = { fam: 'Archivo' }, sz = fitText(ctx, 'EXPERIENCE', S.w * .86, S.h * .1, F), p = E.outCubic(prog(t, 2.4, 3.6)) * (1 - prog(t, 13.4, 14.4));
      T(ctx, 'ONE', S.cx, S.h * .42, { ...F, size: sz * 2, color: PAL.cream, alpha: p, chars: (i) => ({ dy: Math.sin(t * 2.4 + i) * 30 }) });
      T(ctx, 'EXPERIENCE', S.cx, S.h * .42 + sz * 1.3, { ...F, size: sz, color: PAL.cream, alpha: p, chars: (i) => ({ dy: Math.sin(t * 2.4 + i * .5) * 20 }) });
    }
    fade(ctx, S, M);
  } };

  // F06 geometric — THE MOVEMENT
  C.F06 = { title: 'Geometric — THE MOVEMENT', dur: 15, draw(ctx, t, S) {
    const M = master(t, 15, .2, .6); fill(ctx, S, PAL.ink);
    const cell = 256, cols = [PAL.orange, PAL.cream, PAL.teal, PAL.gold, PAL.deep];
    ctx.save(); toWorld(ctx, S);
    for (let gy = 0; gy < 8; gy++) for (let gx = Math.floor(S.wx / cell); gx * cell < S.wx + S.w; gx++) {
      const x = gx * cell, y = gy * cell, h = hash(gx * 13 + gy * 7), wave = Math.sin((x - WCX) * .0012 - t * 2.4 + gy * .4);
      const flip = clamp(wave * 2 + .5); const c = cols[Math.floor(h * 5)], c2 = cols[Math.floor(hash(gx * 3 + gy) * 5)];
      ctx.save(); ctx.translate(x + cell / 2, y + cell / 2); ctx.fillStyle = c2; ctx.fillRect(-cell / 2, -cell / 2, cell, cell);
      ctx.rotate(Math.floor(h * 4) * Math.PI / 2 + flip * Math.PI); ctx.fillStyle = c; const k = Math.floor(hash(gx + gy * 31) * 4);
      if (k === 0) { ctx.beginPath(); ctx.arc(-cell / 2, -cell / 2, cell, 0, Math.PI / 2); ctx.lineTo(-cell / 2, -cell / 2); ctx.fill(); }
      else if (k === 1) { ctx.beginPath(); ctx.arc(0, 0, cell * .42 * (.6 + .4 * Math.abs(wave)), 0, TAU); ctx.fill(); }
      else if (k === 2) { ctx.beginPath(); ctx.moveTo(-cell / 2, -cell / 2); ctx.lineTo(cell / 2, -cell / 2); ctx.lineTo(-cell / 2, cell / 2); ctx.fill(); }
      else { ctx.fillRect(-cell / 2, -cell / 2, cell, cell / 2 * (1 + wave) / 2 + 20); }
      ctx.restore();
    }
    ctx.restore();
    const F = { fam: 'Archivo' };
    if (S.kind === 'mid') {
      const p = E.outExpo(prog(t, 1.5, 2.3)) * (1 - E.inExpo(prog(t, 13.6, 14.3))), sz = fitText(ctx, 'THE MOVEMENT', S.w * .7, S.h * .16, F), bw = S.w * .78 * p, bh = sz * 1.5;
      ctx.fillStyle = PAL.ink; ctx.fillRect(S.cx - bw / 2, S.cy - bh / 2, bw, bh);
      ctx.save(); ctx.beginPath(); ctx.rect(S.cx - bw / 2, S.cy - bh / 2, bw, bh); ctx.clip(); T(ctx, 'THE MOVEMENT', S.cx, S.cy + sz * .37, { ...F, size: sz, color: PAL.cream }); ctx.restore();
    } else if (S.kind === 'finger') {
      ctx.fillStyle = PAL.ink; ctx.fillRect(S.w * .12, 0, S.w * .76, S.h); vText(ctx, S, 'THE MOVEMENT', S.cx, S.cy, fitText(ctx, 'THE MOVEMENT', S.h * .9, S.w * .6, F), { ...F, color: PAL.orange });
    }
    fade(ctx, S, M);
  } };

  // F07 African-inspired — ABUJA (pattern lives inside the letters)
  function pattern7(ctx, S, t) {
    ctx.save(); toWorld(ctx, S);
    const rowH = 128;
    for (let r = 0; r < 17; r++) {
      const y = r * rowH, dir = r % 2 ? 1 : -1, off = fr(t * .08 * dir) * 256, kind = r % 4;
      ctx.fillStyle = r % 2 ? '#2B1A12' : '#1A110C'; ctx.fillRect(S.wx, y, S.w, rowH);
      ctx.strokeStyle = r % 3 ? PAL.orange : PAL.cream; ctx.fillStyle = ctx.strokeStyle; ctx.lineWidth = 10;
      for (let x = Math.floor(S.wx / 128) * 128 - 256 + off; x < S.wx + S.w + 256; x += 128) {
        if (kind === 0) { ctx.beginPath(); ctx.moveTo(x, y + rowH - 16); ctx.lineTo(x + 64, y + 16); ctx.lineTo(x + 128, y + rowH - 16); ctx.stroke(); }
        else if (kind === 1) { ctx.beginPath(); ctx.arc(x + 64, y + 64, 40, 0, TAU); ctx.stroke(); ctx.beginPath(); ctx.arc(x + 64, y + 64, 12, 0, TAU); ctx.fill(); }
        else if (kind === 2) { for (let k = 0; k < 4; k++) { ctx.fillRect(x + k * 32, y + 20 + (k % 2) * 44, 18, 44); } }
        else { ctx.beginPath(); ctx.moveTo(x, y + 64); ctx.lineTo(x + 64, y + 20); ctx.lineTo(x + 128, y + 64); ctx.lineTo(x + 64, y + 108); ctx.closePath(); ctx.stroke(); }
      }
    }
    ctx.restore();
  }
  C.F07 = { title: 'African-inspired pattern — ABUJA', dur: 15, draw(ctx, t, S) {
    const M = master(t, 15, .3, .8); fill(ctx, S, '#120b07');
    const F = { fam: 'Anton', track: .03 }, p = E.outExpo(prog(t, .8, 2.2)), out = 1 - E.inCubic(prog(t, 13.6, 14.6));
    if (S.kind === 'mid' || S.kind === 'side' || S.kind === 'imag') {
      const isI = S.kind === 'imag', sz = isI ? fitText(ctx, 'ABUJA', S.h * .9, S.w * .8, F) : fitText(ctx, 'ABUJA', S.w * .86, S.h * .7, F);
      // canvas cannot clip to text directly, so composite: draw pattern, then mask with text using destination-in on an offscreen layer
      const L = document.createElement('canvas'); L.width = Math.ceil(S.w * .5); L.height = Math.ceil(S.h * .5); const lc = L.getContext('2d'); lc.scale(.5, .5);
      pattern7(lc, S, t + 3); lc.globalCompositeOperation = 'destination-in';
      if (isI) { lc.save(); lc.translate(S.cx, S.cy); lc.rotate(-Math.PI / 2); lc.scale(mix(.7, 1, p), mix(.7, 1, p)); T(lc, 'ABUJA', 0, sz * .37, { ...F, size: sz, color: '#fff' }); lc.restore(); }
      else { lc.save(); lc.translate(S.cx, S.cy); lc.scale(mix(.7, 1, p), mix(.7, 1, p)); T(lc, 'ABUJA', 0, sz * .37, { ...F, size: sz, color: '#fff' }); lc.restore(); }
      ctx.save(); ctx.globalAlpha = .2; pattern7(ctx, S, t); ctx.restore();
      // letter body: solid cream fill with the pattern cut through it
      ctx.save(); ctx.globalAlpha = p * out;
      if (isI) { ctx.save(); ctx.translate(S.cx, S.cy); ctx.rotate(-Math.PI / 2); ctx.scale(mix(.7, 1, p), mix(.7, 1, p)); T(ctx, 'ABUJA', 0, sz * .37, { ...F, size: sz, color: PAL.cream }); ctx.restore(); }
      else { ctx.save(); ctx.translate(S.cx, S.cy); ctx.scale(mix(.7, 1, p), mix(.7, 1, p)); T(ctx, 'ABUJA', 0, sz * .37, { ...F, size: sz, color: PAL.cream }); ctx.restore(); }
      ctx.globalAlpha = p * out * .5; ctx.drawImage(L, 0, 0, S.w, S.h); ctx.restore();
    } else {
      // finger: bead string — coloured beads travelling up a cord
      ctx.save(); ctx.globalAlpha = .35; pattern7(ctx, S, t); ctx.restore();
      ctx.fillStyle = '#3b2416'; ctx.fillRect(S.cx - 6, 0, 12, S.h);
      for (let i = 0; i < 16; i++) { const y = S.h - fr(t * .06 + i / 16) * S.h * 1.05; const r = 46 + 20 * (i % 3 === 0); ctx.fillStyle = [PAL.orange, PAL.cream, PAL.green, PAL.gold][i % 4]; ctx.beginPath(); ctx.ellipse(S.cx, y, r * 1.2, r, 0, 0, TAU); ctx.fill(); }
    }
    fade(ctx, S, M);
  } };

  // F08 distortion — LIVE OUT LOUD slit-scan glitch
  const off8 = document.createElement('canvas'), offR = document.createElement('canvas'), offC = document.createElement('canvas');
  const tintInto = (dst, src, col) => { dst.width = src.width; dst.height = src.height; const c = dst.getContext('2d'); c.drawImage(src, 0, 0); c.globalCompositeOperation = 'source-in'; c.fillStyle = col; c.fillRect(0, 0, dst.width, dst.height); return dst; };
  C.F08 = { title: 'Distortion — LIVE OUT LOUD', dur: 15, draw(ctx, t, S) {
    const M = master(t, 15, .05, .3), F = { fam: 'Archivo' }; fill(ctx, S, '#0a0a0a');
    // render the type for this screen at half size into an offscreen buffer, then redraw it in displaced slices
    const k = .5; off8.width = Math.ceil(S.w * k); off8.height = Math.ceil(S.h * k); const o = off8.getContext('2d'); o.setTransform(k, 0, 0, k, 0, 0); o.clearRect(0, 0, S.w, S.h);
    const words = ['LIVE', 'OUT', 'LOUD'];
    if (S.kind === 'finger') { const sz = fitText(ctx, 'LOUD', S.h * .9, S.w * .8, F); o.save(); o.translate(S.cx, S.cy); o.rotate(-Math.PI / 2); T(o, 'LOUD', 0, sz * .37, { ...F, size: sz, color: PAL.cream }); o.restore(); }
    else if (S.kind === 'imag' || S.kind === 'mid') { const sz = Math.min(...words.map(w => fitText(ctx, w, S.w * .9, S.h * .3, F))); words.forEach((w, i) => T(o, w, S.cx, S.h * (.2 + i * .3) + sz * .37, { ...F, size: sz, color: PAL.cream })); }
    else { const sz = fitText(ctx, 'LOUD', S.w * .9, S.h * .6, F); T(o, S.side < 0 ? 'LIVE' : 'LOUD', S.cx, S.cy + sz * .37, { ...F, size: sz, color: PAL.cream }); }
    tintInto(offR, off8, '#FF2A4A'); tintInto(offC, off8, '#2AD4FF');
    const amt = .25 + .75 * Math.pow(Math.abs(Math.sin(t * .9)), 6) + (beatP(t) < .1 ? .6 : 0);
    const n = 48, sh = S.h / n;
    for (let i = 0; i < n; i++) {
      const y = i * sh, dx = (Math.sin(i * .37 + t * 3) * 60 + (hash(i * 7 + Math.floor(t * 12)) - .5) * 400 * (hash(i + Math.floor(t * 6)) > .7 ? 1 : 0)) * amt;
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = .9; ctx.drawImage(offR, 0, y * k, off8.width, sh * k, dx - 14 * amt, y, S.w, sh);
      ctx.drawImage(offC, 0, y * k, off8.width, sh * k, dx + 14 * amt, y, S.w, sh);
      ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1;
      ctx.drawImage(off8, 0, y * k, off8.width, sh * k, dx, y, S.w, sh);
    }
    // datamosh blocks
    for (let i = 0; i < 10 * amt; i++) { const r = hash(i * 13 + Math.floor(t * 8) + S.ix * 99); ctx.fillStyle = r > .5 ? PAL.orange : PAL.cream; ctx.globalAlpha = .8; ctx.fillRect(hash(i * 3 + Math.floor(t * 8)) * S.w, hash(i * 5 + Math.floor(t * 8)) * S.h, 40 + r * 300, 8 + r * 40); }
    ctx.globalAlpha = 1;
    // scanlines
    ctx.fillStyle = 'rgba(0,0,0,.25)'; for (let y = 0; y < S.h; y += 8) ctx.fillRect(0, y, S.w, 3);
    fade(ctx, S, M);
  } };

  // F09 light chase — L / O / L across the three big screens
  C.F09 = { title: 'Light chase — L·O·L', dur: 15, draw(ctx, t, S) {
    const M = master(t, 15, .05, .3), b = beatN(t), pl = pulse(t, 5), F = { fam: 'Archivo' };
    fill(ctx, S, '#000');
    // chase patterns change every 8 beats: outward, left-to-right, alternate, all-on
    const pat = Math.floor(b / 8) % 4, k = b % 8;
    let on = 0; if (pat === 0) on = S.d === k % 4 ? 1 : 0; else if (pat === 1) on = S.ix === k % 7 ? 1 : 0; else if (pat === 2) on = (S.ix + k) % 2 ? 1 : 0; else on = 1;
    const col = [PAL.cream, PAL.orange, PAL.pink, PAL.gold][pat];
    ctx.fillStyle = rgba(col, on * pl * .85); ctx.fillRect(0, 0, S.w, S.h);
    // beams sweeping across in world space
    ctx.save(); toWorld(ctx, S); ctx.globalCompositeOperation = 'lighter';
    for (let i = 0; i < 6; i++) { const x = fr(t * .12 + i / 6) * (LED.MAP_W + 2000) - 1000; const g = ctx.createLinearGradient(x - 300, 0, x + 300, 0); g.addColorStop(0, 'rgba(255,200,150,0)'); g.addColorStop(.5, 'rgba(255,200,150,.35)'); g.addColorStop(1, 'rgba(255,200,150,0)'); ctx.fillStyle = g; ctx.fillRect(x - 300, 0, 600, 2048); }
    ctx.restore();
    const ink = on && pl > .4 ? '#000' : PAL.cream;
    if (S.kind === 'side' || S.kind === 'mid') {
      const ch = S.kind === 'mid' ? 'O' : 'L', sz = fitText(ctx, ch, S.w * .7, S.h * .78, F);
      // the three letters of LOL spread across SIDE L / MID / SIDE R
      setFont(ctx, 'Archivo', sz * (1 + .04 * pl), 400); ctx.textAlign = 'center'; ctx.fillStyle = ink; ctx.fillText(ch, S.cx, S.cy + sz * .37);
    } else if (S.kind === 'finger') {
      const n = 10; for (let i = 0; i < n; i++) { const lit = (i + b) % n < 3; ctx.fillStyle = lit ? col : 'rgba(255,255,255,.08)'; ctx.fillRect(60, i * S.h / n + 16, S.w - 120, S.h / n - 32); }
    } else {
      logo(ctx, S.cx, S.cy, logoFit(S.w * .8, S.h * .5) * (1 + .03 * pl), 1);
    }
    fade(ctx, S, M);
  } };

  // F10 equalizer — stage-wide spectrum with the logo riding the bass
  C.F10 = { title: 'Equalizer — stage-wide spectrum', dur: 15, draw(ctx, t, S) {
    const M = master(t, 15, .2, .6), pl = pulse(t, 4); fill(ctx, S, '#08060a');
    ctx.save(); toWorld(ctx, S);
    const bw = 96, gap = 24, base = WCY;
    for (let x = Math.floor(S.wx / bw) * bw; x < S.wx + S.w; x += bw) {
      const u = (x - WCX) / (LED.MAP_W / 2), f = Math.abs(u);
      const lv = clamp(.15 + .55 * Math.pow(Math.abs(Math.sin(x * .013 + t * 3.1)), 2) * (1 - f * .5) + .4 * pl * (1 - f) + .15 * Math.sin(t * 7 + x * .05));
      const h = lv * 900, g = ctx.createLinearGradient(0, base - h, 0, base);
      g.addColorStop(0, PAL.cream); g.addColorStop(.35, PAL.gold); g.addColorStop(1, PAL.orange);
      ctx.fillStyle = g; for (let y = base - h; y < base; y += 40) ctx.fillRect(x + gap / 2, y, bw - gap, 30);
      ctx.globalAlpha = .25; for (let y = base + 10; y < base + h * .8; y += 40) ctx.fillRect(x + gap / 2, y, bw - gap, 30); ctx.globalAlpha = 1;
    }
    ctx.restore();
    if (S.kind === 'mid') { const w = logoFit(S.w * .5, S.h * .66) * (1 + .05 * pl); ctx.fillStyle = 'rgba(8,6,10,.75)'; ctx.beginPath(); ctx.arc(S.cx, S.cy, w * .62, 0, TAU); ctx.fill(); logo(ctx, S.cx, S.cy, w, 1); }
    fade(ctx, S, M);
  } };

  LED.ORDER = ['L1', 'L2', 'L3', 'L4', 'L5', 'L6', 'W1', 'W2', 'W3', 'W4', 'F01', 'F02', 'F03', 'F04', 'F05', 'F06', 'F07', 'F08', 'F09', 'F10'];
})();
