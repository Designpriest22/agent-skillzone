// Shared drawing helpers for the LOL FEST prints and main-screen loops (SVG, units are whatever the page uses)
const NS = 'http://www.w3.org/2000/svg', svg = document.getElementById('s'), defs = document.getElementById('defs'), root = document.getElementById('root');
const el = (tag, at, parent) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); (parent || root).appendChild(e); return e; };
const g = (at, parent) => el('g', at || {}, parent);
let uid = 0; const id = (p) => `${p}${++uid}`;
function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }

// ---- palette (from the logo) ----
const C = { ink: '#0C0B0A', ink2: '#16110E', cream: '#FFF4E4', sand: '#F6D9B8', peach: '#F6B877', orange: '#EE5A1E', ember: '#B8461A', deep: '#5A1E08', glow: '#FFB070' };

// ---- defs helpers ----
function lin(stops, x1 = 0, y1 = 0, x2 = 0, y2 = 1) { const i = id('l'), l = el('linearGradient', { id: i, x1, y1, x2, y2 }, defs);
  stops.forEach(([o, c, a = 1]) => el('stop', { offset: o, 'stop-color': c, 'stop-opacity': a }, l)); return `url(#${i})`; }
function rad(stops, cx = .5, cy = .5, r = .5, extra = {}) { const i = id('r'), l = el('radialGradient', { id: i, cx, cy, r, ...extra }, defs);
  stops.forEach(([o, c, a = 1]) => el('stop', { offset: o, 'stop-color': c, 'stop-opacity': a }, l)); return `url(#${i})`; }
function clip(x, y, w, h) { const i = id('c'), c = el('clipPath', { id: i }, defs); el('rect', { x, y, width: w, height: h }, c); return `url(#${i})`; }

// ---- the logo, placed exactly as supplied (1065 x 984) ----
const LOGO_AR = 984 / 1065;
function logo(cx, cy, w, parent, pool = true) {
  const h = w * LOGO_AR;
  if (pool) {   // a dark pool and a warm halo BEHIND the logo so it always reads; the logo itself is untouched
    el('ellipse', { cx, cy, rx: w * .78, ry: h * .74, fill: rad([[0, C.ink, .92], [.55, C.ink, .7], [1, C.ink, 0]]) }, parent);
    el('ellipse', { cx, cy: cy - h * .05, rx: w * .62, ry: h * .55, fill: rad([[0, C.glow, .22], [.6, C.orange, .06], [1, C.orange, 0]]) }, parent);
  }
  el('image', { href: '../assets/flyer/lol-logo@3x.png', x: cx - w / 2, y: cy - h / 2, width: w, height: h }, parent);
}

// ---- motifs ----
function sunburst(cx, cy, n, R, col, op, parent, rot = 0) {
  const gg = g({ 'fill': col, 'fill-opacity': op }, parent);
  for (let i = 0; i < n; i++) { const a0 = rot + (i * 2) * Math.PI / (2 * n), a1 = rot + (i * 2 + 1) * Math.PI / (2 * n);
    el('polygon', { points: `${cx},${cy} ${cx + R * Math.cos(a0)},${cy + R * Math.sin(a0)} ${cx + R * Math.cos(a1)},${cy + R * Math.sin(a1)}` }, gg); }
  return gg;
}
function zig(x0, x1, y, amp, period, sw, col, parent, op = 1) {
  const pts = []; const n = Math.max(2, Math.round((x1 - x0) / (period / 2)));
  for (let i = 0; i <= n; i++) pts.push(`${x0 + i * (x1 - x0) / n},${y + (i % 2 ? amp : -amp)}`);
  return el('polyline', { points: pts.join(' '), fill: 'none', stroke: col, 'stroke-width': sw, 'stroke-linejoin': 'miter', 'stroke-miterlimit': 10, 'stroke-opacity': op }, parent);
}
function vzig(x, y0, y1, amp, period, sw, col, parent, op = 1) {
  const pts = []; const n = Math.max(2, Math.round((y1 - y0) / (period / 2)));
  for (let i = 0; i <= n; i++) pts.push(`${x + (i % 2 ? amp : -amp)},${y0 + i * (y1 - y0) / n}`);
  return el('polyline', { points: pts.join(' '), fill: 'none', stroke: col, 'stroke-width': sw, 'stroke-linejoin': 'miter', 'stroke-miterlimit': 10, 'stroke-opacity': op }, parent);
}
// the logo's bracket: a chevron. dir: 1 points right (>), -1 points left (<), 'u' up, 'd' down
function chev(x, y, s, dir, sw, col, parent, op = 1) {
  let pts;
  if (dir === 1) pts = `${x - s / 2},${y - s} ${x + s / 2},${y} ${x - s / 2},${y + s}`;
  else if (dir === -1) pts = `${x + s / 2},${y - s} ${x - s / 2},${y} ${x + s / 2},${y + s}`;
  else if (dir === 'u') pts = `${x - s},${y + s / 2} ${x},${y - s / 2} ${x + s},${y + s / 2}`;
  else pts = `${x - s},${y - s / 2} ${x},${y + s / 2} ${x + s},${y - s / 2}`;
  return el('polyline', { points: pts, fill: 'none', stroke: col, 'stroke-width': sw, 'stroke-linejoin': 'miter', 'stroke-miterlimit': 10, 'stroke-opacity': op }, parent);
}
function bracketPair(x, y, s, dir, sw, parent, op = 1) {   // cream + orange double chevron, like the logo
  chev(x, y, s, dir, sw, C.sand, parent, op);
  const dx = typeof dir === 'number' ? dir * s * .55 : 0, dy = dir === 'u' ? -s * .55 : dir === 'd' ? s * .55 : 0;
  chev(x + dx, y + dy, s, dir, sw, C.orange, parent, op);
}
function halftone(x0, y0, x1, y1, step, rfn, col, parent, op = 1) {
  const gg = g({ fill: col, 'fill-opacity': op }, parent);
  for (let y = y0, r = 0; y <= y1; y += step * .866, r++) for (let x = x0 + (r % 2 ? step / 2 : 0); x <= x1; x += step) {
    const rr = rfn(x, y); if (rr > .04) el('circle', { cx: +x.toFixed(2), cy: +y.toFixed(2), r: +rr.toFixed(2) }, gg); }
  return gg;
}
function spark(x, y, r, parent, op = 1, col = C.cream) { const k = r * .16;
  el('circle', { cx: x, cy: y, r: r * .9, fill: rad([[0, C.glow, .35 * op], [1, C.glow, 0]]) }, parent);
  el('path', { d: `M${x},${y - r} Q${x + k},${y - k} ${x + r},${y} Q${x + k},${y + k} ${x},${y + r} Q${x - k},${y + k} ${x - r},${y} Q${x - k},${y - k} ${x},${y - r}Z`, fill: col, 'fill-opacity': op }, parent); }
function eqBars(x0, x1, base, n, hmax, seed, parent, fill, cap = C.sand, minH = .18) {
  const r = rng(seed), bw = (x1 - x0) / n * .62, gap = (x1 - x0) / n;
  for (let i = 0; i < n; i++) { const t = i / (n - 1), env = .3 + .7 * Math.pow(Math.sin(Math.PI * t), .7), h = hmax * Math.max(minH, env * (.45 + .55 * r()));
    const x = x0 + i * gap + (gap - bw) / 2;
    el('rect', { x, y: base - h, width: bw, height: h, rx: bw * .18, fill }, parent);
    el('rect', { x, y: base - h - bw * .7, width: bw, height: bw * .32, rx: bw * .12, fill: cap }, parent); }
}
function beams(cx, top, H, n, spread, parent, op = .14) {
  const f = lin([[0, C.cream, op], [.6, C.glow, op * .3], [1, C.glow, 0]]);
  for (let i = 0; i < n; i++) { const k = n === 1 ? 0 : (i / (n - 1) - .5) * 2, x1 = cx + k * spread, w = spread * .12;
    el('polygon', { points: `${cx + k * 6 - 1.2},${top} ${cx + k * 6 + 1.2},${top} ${x1 + w},${top + H} ${x1 - w},${top + H}`, fill: f }, parent); }
}
function rings(cx, cy, r0, r1, step, parent, cols, sw, op = 1, dash) {
  let i = 0; for (let r = r0; r <= r1; r += step, i++) el('circle', { cx, cy, r, fill: 'none', stroke: cols[i % cols.length], 'stroke-width': sw, 'stroke-opacity': op * (1 - .75 * (r - r0) / (r1 - r0 + 1e-6)), ...(dash ? { 'stroke-dasharray': dash } : {}) }, parent);
}
// an Afro-pattern band: triangles, diamonds and zigzags in rows (horizontal band from y0 to y1)
function afroBand(x0, x1, y0, y1, kind, cols, parent) {
  const h = y1 - y0, gg = g({}, parent);
  if (kind === 'tri') { const w = h; for (let x = x0 - w, i = 0; x < x1 + w; x += w, i++) el('polygon', { points: `${x},${y1} ${x + w / 2},${y0} ${x + w},${y1}`, fill: cols[i % cols.length] }, gg); }
  if (kind === 'tridown') { const w = h; for (let x = x0 - w / 2, i = 0; x < x1 + w; x += w, i++) el('polygon', { points: `${x},${y0} ${x + w / 2},${y1} ${x + w},${y0}`, fill: cols[i % cols.length] }, gg); }
  if (kind === 'dia') { const w = h * 1.2; for (let x = x0 - w, i = 0; x < x1 + w; x += w * 1.15, i++) { const cx = x + w / 2, cy = (y0 + y1) / 2;
      el('polygon', { points: `${cx},${y0} ${cx + w / 2},${cy} ${cx},${y1} ${cx - w / 2},${cy}`, fill: cols[i % cols.length] }, gg);
      el('polygon', { points: `${cx},${y0 + h * .3} ${cx + w * .2},${cy} ${cx},${y1 - h * .3} ${cx - w * .2},${cy}`, fill: cols[(i + 1) % cols.length] }, gg); } }
  if (kind === 'zig') zig(x0 - h, x1 + h, (y0 + y1) / 2, h * .3, h * 1.2, h * .26, cols[0], gg);
  if (kind === 'check') { const w = h / 2; for (let x = x0, i = 0; x < x1; x += w, i++) for (let r = 0; r < 2; r++) if ((i + r) % 2 === 0) el('rect', { x, y: y0 + r * w, width: w, height: w, fill: cols[0] }, gg); }
  if (kind === 'dots') { const w = h; for (let x = x0 + w / 2; x < x1; x += w) el('circle', { cx: x, cy: (y0 + y1) / 2, r: h * .28, fill: cols[0] }, gg); }
  if (kind === 'solid') el('rect', { x: x0, y: y0, width: x1 - x0, height: h, fill: cols[0] }, gg);
  return gg;
}
// a stack of bands, repeating, top to bottom (horizontal pattern block)
const AFRO_STACK = [['solid', [C.ink], 3], ['tri', [C.ink, C.sand], 9], ['solid', [C.sand], 1.5], ['zig', [C.ink], 8], ['solid', [C.sand], 1.5], ['dia', [C.ink, C.orange], 9], ['solid', [C.ink], 3], ['check', [C.ink], 6], ['tridown', [C.ink, C.sand], 9], ['dots', [C.ink], 6]];
function afroBlock(x0, x1, y0, y1, parent, stack = AFRO_STACK, scale = 1) {
  const gg = g({ 'clip-path': clip(x0, y0, x1 - x0, y1 - y0) }, parent);
  let y = y0, i = 0; while (y < y1) { const [k, cols, hh] = stack[i % stack.length], h = hh * scale; afroBand(x0, x1, y, y + h, k, cols, gg); y += h + 1.2 * scale; i++; }
  return gg;
}
// vertical version (columns) via rotation of a horizontal block
function afroColumns(x0, x1, y0, y1, parent, stack, scale = 1) {
  const gg = g({ 'clip-path': clip(x0, y0, x1 - x0, y1 - y0) }, parent);
  const inner = g({ transform: `translate(${x0},${y1}) rotate(-90)` }, gg);
  afroBlock(0, y1 - y0, 0, x1 - x0, inner, stack, scale); return gg;
}
function grain(W, H, parent, seed = 7, n = 900, op = .05) {   // faint confetti flecks for texture
  const r = rng(seed), gg = g({ fill: C.cream, 'fill-opacity': op }, parent);
  for (let i = 0; i < n; i++) el('rect', { x: (r() * W).toFixed(1), y: (r() * H).toFixed(1), width: .6, height: .6, transform: `rotate(${(r() * 90).toFixed(0)} ${0} ${0})` }, gg);
}
function confetti(x0, y0, x1, y1, n, seed, parent, scale = 1, avoid) {
  const r = rng(seed), cols = [C.orange, C.sand, C.peach, C.cream], gg = g({}, parent);
  for (let i = 0; i < n; i++) { const x = x0 + r() * (x1 - x0), y = y0 + r() * (y1 - y0), c = cols[i % 4], s = (1 + r() * 2) * scale, a = r() * 180, k = r();
    if (avoid && ((x - avoid[0]) / avoid[2]) ** 2 + ((y - avoid[1]) / avoid[3]) ** 2 < 1) continue;
    if (k < .4) el('rect', { x: x - s, y: y - s * .35, width: s * 2, height: s * .7, fill: c, transform: `rotate(${a.toFixed(0)} ${x.toFixed(1)} ${y.toFixed(1)})` }, gg);
    else if (k < .7) el('circle', { cx: x, cy: y, r: s * .55, fill: c }, gg);
    else chev(x, y, s * .8, k < .85 ? 'u' : 'd', s * .35, c, gg); }
}
function frameEdges(W, H, parent, inset = 3, sw = 1.2) {   // a thin cream keyline inside the edge
  el('rect', { x: inset, y: inset, width: W - 2 * inset, height: H - 2 * inset, fill: 'none', stroke: C.sand, 'stroke-width': sw, 'stroke-opacity': .5 }, parent);
}
function bg(W, H, fill, parent) { el('rect', { x: -1, y: -1, width: W + 2, height: H + 2, fill }, parent); }
