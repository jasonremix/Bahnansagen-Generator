// FEDX – Lass mich frei (Festival Uptempo Remix): 60 s TikTok lyric video, minimalist iOS style.
// Pure function of time: window.seek(t) paints frame t. Beats on a 200 BPM grid (beats.json),
// every lyric word on its sung time (lyrics.json, wav2vec2 forced alignment).
//
//  u   0-16   Siri       edge glow + dictation of line 1; Dynamic Island shows the track
//  u  16-32   Safari     line 2 typed into a search field that drops out of the island; loading = build
//  u  32-64   Weather    drop: 92° -> 200°, storm; alert card "Lass mich frei", air quality "Rauch mich ein"
//  u  64-96   Maps       navigation; each phrase is the next turn; "nur zu zweit" -> a second dot
//  u  96-160  Switcher   raw drop: app cards slam on the bar, chops burst out of the island, ad-libs as banners
//  u 160-200  Outro      lyrics view -> now-playing card, final hit
import * as M from './lib/motion.js';

const { W, H, E, prog, lerp, clamp, spring, springKeys, SPRING, font, fill, rrect, hash01, noise1, mulberry32, zoomAbout, mix, wobble } = M;

const ACC = '#0A84FF';                 // the one accent: system blue
const DISPLAY = 'Display', UI = 'UI';  // both Inter (an SF-like grotesk)
const BEAT = 0.3;
const tU = (u) => u * BEAT, uT = (t) => t / BEAT;

let GLOW, GLOW2, LYR, AUD, KICKS, LINES, MAPD, NOISE, MAP_PH, ADLIBS, CHOPS, STUTTERS, OUT_LINES;

// ------------------------------------------------------------------ audio + data helpers
function lastLE(a, x) {
  let lo = 0, hi = a.length - 1, r = -1;
  while (lo <= hi) { const m = (lo + hi) >> 1; if (a[m] <= x) { r = m; lo = m + 1; } else hi = m - 1; }
  return r;
}
const kick = (t, d = 0.085) => { const i = lastLE(KICKS, t); return i < 0 ? 0 : Math.exp(-(t - KICKS[i]) / d); };
function env(name, t) {
  const a = AUD[name], x = clamp(t * AUD.fps, 0, a.length - 1.001), i = Math.floor(x);
  return lerp(a[i], a[i + 1], x - i);
}
function phrases(line) {
  const out = [[]];
  line.words.forEach((w, i) => { out[out.length - 1].push(w); if (/,$/.test(w.w) && i < line.words.length - 1) out.push([]); });
  return out;
}

// ------------------------------------------------------------------ type
function tx(ctx, s, x, y, size, weight, color, align = 'left', track = 0, fam = UI) {
  ctx.font = font(size, weight, fam); ctx.fillStyle = color; ctx.textAlign = align;
  ctx.letterSpacing = `${track}px`; ctx.fillText(s, x, y); ctx.letterSpacing = '0px';
}
function ellip(ctx, s, size, weight, maxW, fam = UI) {
  ctx.font = font(size, weight, fam);
  if (ctx.measureText(s).width <= maxW) return s;
  let n = s.length; while (n > 1 && ctx.measureText(s.slice(0, n) + '…').width > maxW) n--;
  return s.slice(0, n).trimEnd() + '…';
}
function measure(ctx, s, size, weight, fam = UI) { ctx.font = font(size, weight, fam); return ctx.measureText(s).width; }

const WRAP = new Map();
// Word layout, computed once per (line, size): words keep their place while they reveal.
function wrap(ctx, words, size, weight, maxW, breakComma = false, fam = DISPLAY) {
  const key = `${words.map((w) => w.w).join(' ')}|${size}|${weight}|${maxW}|${breakComma}|${fam}`;
  if (WRAP.has(key)) return WRAP.get(key);
  ctx.save(); ctx.font = font(size, weight, fam); ctx.letterSpacing = '0px';
  const sp = ctx.measureText(' ').width;
  const items = [], rowW = [0];
  let row = 0, x = 0;
  words.forEach((w, i) => {
    const wd = ctx.measureText(w.w).width;
    if (x > 0 && x + wd > maxW) { row++; x = 0; rowW.push(0); }
    items.push({ ...w, x, row, wd });
    rowW[row] = x + wd; x += wd + sp;
    if (breakComma && /,$/.test(w.w) && i < words.length - 1) { row++; x = 0; rowW.push(0); }
  });
  ctx.restore();
  const L = { items, rows: row + 1, rowW, size, weight, f: font(size, weight, fam) };
  WRAP.set(key, L);
  return L;
}
function fitWrap(ctx, words, maxSize, weight, maxW, maxRows, breakComma = false) {
  for (let s = maxSize; s >= 40; s -= 2) {
    const L = wrap(ctx, words, s, weight, maxW, breakComma);
    if (L.rows <= maxRows && Math.max(...L.rowW) <= maxW) return L;
  }
  return wrap(ctx, words, 40, weight, maxW, breakComma);
}
// Karaoke wipe: unsung words stay legible (dim), the wipe follows the sung duration of each word.
function karaoke(ctx, L, x0, y0, lh, t, { align = 'left', dim = 0.34, alpha = 1, lift = 6, rgb = '255,255,255' } = {}) {
  ctx.font = L.f; ctx.textAlign = 'left';
  for (const it of L.items) {
    const ox = align === 'center' ? x0 - L.rowW[it.row] / 2 : x0;
    const x = ox + it.x, y = y0 + it.row * lh;
    const p = clamp((t - (it.t0 - 0.04)) / Math.max(0.12, it.t1 - it.t0));
    const ly = -lift * E.outCubic(clamp((t - it.t0 + 0.06) / 0.2));
    if (p <= 0) ctx.fillStyle = `rgba(${rgb},${dim * alpha})`;
    else if (p >= 1) ctx.fillStyle = `rgba(${rgb},${alpha})`;
    else {
      const g = ctx.createLinearGradient(x, 0, x + it.wd, 0);
      g.addColorStop(0, `rgba(${rgb},${alpha})`);
      g.addColorStop(clamp(p - 0.12), `rgba(${rgb},${alpha})`);
      g.addColorStop(clamp(p + 0.12), `rgba(${rgb},${dim * alpha})`);
      g.addColorStop(1, `rgba(${rgb},${dim * alpha})`);
      ctx.fillStyle = g;
    }
    ctx.fillText(it.w, x, y + ly);
  }
}

// ------------------------------------------------------------------ shapes + icons
function blob(ctx, x, y, r, rgb, a) {
  if (a <= 0.002) return;
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, `rgba(${rgb},${a})`); g.addColorStop(1, `rgba(${rgb},0)`);
  ctx.fillStyle = g; ctx.fillRect(x - r, y - r, 2 * r, 2 * r);
}
function iconSearch(ctx, x, y, s, c) {
  ctx.save(); ctx.strokeStyle = c; ctx.lineWidth = s * 0.12; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.arc(x + s * 0.42, y + s * 0.42, s * 0.3, 0, Math.PI * 2); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(x + s * 0.65, y + s * 0.65); ctx.lineTo(x + s * 0.92, y + s * 0.92); ctx.stroke();
  ctx.restore();
}
function iconWarn(ctx, x, y, s, c, bg) {
  ctx.save(); ctx.fillStyle = c; ctx.lineJoin = 'round'; ctx.strokeStyle = c; ctx.lineWidth = s * 0.12;
  ctx.beginPath(); ctx.moveTo(x + s / 2, y + s * 0.06); ctx.lineTo(x + s * 0.96, y + s * 0.88); ctx.lineTo(x + s * 0.04, y + s * 0.88); ctx.closePath();
  ctx.stroke(); ctx.fill();
  ctx.fillStyle = bg; rrect(ctx, x + s * 0.455, y + s * 0.33, s * 0.09, s * 0.3, s * 0.04); ctx.fill();
  ctx.beginPath(); ctx.arc(x + s / 2, y + s * 0.74, s * 0.055, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}
function iconSmoke(ctx, x, y, s, c) {
  ctx.save(); ctx.strokeStyle = c; ctx.lineWidth = s * 0.1; ctx.lineCap = 'round';
  for (let i = 0; i < 3; i++) {
    const yy = y + s * (0.25 + i * 0.25), x0 = x + s * (i === 1 ? 0.05 : 0.15);
    ctx.beginPath(); ctx.moveTo(x0, yy);
    ctx.bezierCurveTo(x0 + s * 0.25, yy - s * 0.12, x0 + s * 0.45, yy + s * 0.12, x0 + s * 0.75, yy);
    ctx.stroke();
  }
  ctx.restore();
}
function iconTurn(ctx, x, y, s, dir, c) {
  ctx.save(); ctx.translate(x + s / 2, y + s / 2);
  ctx.strokeStyle = c; ctx.fillStyle = c; ctx.lineWidth = s * 0.15; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  if (dir === 'arrive') {
    ctx.beginPath(); ctx.arc(0, -s * 0.12, s * 0.3, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.moveTo(-s * 0.2, s * 0.06); ctx.lineTo(0, s * 0.48); ctx.lineTo(s * 0.2, s * 0.06); ctx.fill();
    ctx.fillStyle = '#1C1C1E'; ctx.beginPath(); ctx.arc(0, -s * 0.12, s * 0.12, 0, Math.PI * 2); ctx.fill();
  } else {
    if (dir === 'left') ctx.scale(-1, 1);
    ctx.beginPath(); ctx.moveTo(-s * 0.22, s * 0.46); ctx.lineTo(-s * 0.22, 0);
    ctx.quadraticCurveTo(-s * 0.22, -s * 0.2, 0, -s * 0.2); ctx.lineTo(s * 0.16, -s * 0.2); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(s * 0.46, -s * 0.2); ctx.lineTo(s * 0.12, -s * 0.45); ctx.lineTo(s * 0.12, s * 0.05); ctx.closePath(); ctx.fill();
  }
  ctx.restore();
}
function iconCloud(ctx, x, y, s, c) {
  ctx.save(); ctx.fillStyle = c;
  ctx.beginPath();
  ctx.arc(x + s * 0.32, y + s * 0.5, s * 0.2, 0, Math.PI * 2);
  ctx.arc(x + s * 0.55, y + s * 0.4, s * 0.25, 0, Math.PI * 2);
  ctx.arc(x + s * 0.75, y + s * 0.55, s * 0.17, 0, Math.PI * 2);
  ctx.fill(); rrect(ctx, x + s * 0.14, y + s * 0.5, s * 0.76, s * 0.22, s * 0.11); ctx.fill();
  ctx.beginPath(); ctx.moveTo(x + s * 0.52, y + s * 0.66); ctx.lineTo(x + s * 0.38, y + s * 0.9); ctx.lineTo(x + s * 0.5, y + s * 0.9);
  ctx.lineTo(x + s * 0.42, y + s * 1.08); ctx.lineTo(x + s * 0.64, y + s * 0.82); ctx.lineTo(x + s * 0.52, y + s * 0.82); ctx.lineTo(x + s * 0.6, y + s * 0.66);
  ctx.closePath(); ctx.fill();
  ctx.restore();
}
function iconNav(ctx, x, y, s, c) {   // location arrow, pointing up
  ctx.save(); ctx.fillStyle = c; ctx.beginPath();
  ctx.moveTo(x, y - s * 0.5); ctx.lineTo(x + s * 0.38, y + s * 0.42); ctx.lineTo(x, y + s * 0.22); ctx.lineTo(x - s * 0.38, y + s * 0.42);
  ctx.closePath(); ctx.fill(); ctx.restore();
}
function iconNote(ctx, x, y, s, c) {
  ctx.save(); ctx.fillStyle = c;
  ctx.beginPath(); ctx.ellipse(x + s * 0.3, y + s * 0.78, s * 0.17, s * 0.13, -0.4, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.ellipse(x + s * 0.76, y + s * 0.68, s * 0.17, s * 0.13, -0.4, 0, Math.PI * 2); ctx.fill();
  ctx.fillRect(x + s * 0.4, y + s * 0.16, s * 0.08, s * 0.62); ctx.fillRect(x + s * 0.86, y + s * 0.06, s * 0.08, s * 0.62);
  ctx.beginPath(); ctx.moveTo(x + s * 0.4, y + s * 0.16); ctx.lineTo(x + s * 0.94, y + s * 0.06); ctx.lineTo(x + s * 0.94, y + s * 0.22); ctx.lineTo(x + s * 0.4, y + s * 0.32); ctx.fill();
  ctx.restore();
}
function iconLines(ctx, x, y, s, c) {
  ctx.save(); ctx.fillStyle = c;
  [[0.12, 0.76], [0.12, 0.56], [0.12, 0.68]].forEach(([a, w], i) => { rrect(ctx, x + s * a, y + s * (0.22 + i * 0.24), s * w, s * 0.1, s * 0.05); ctx.fill(); });
  ctx.restore();
}

// The cover art, drawn in code (no stock or brand marks): blue -> indigo, rings that breathe on the kick.
function drawArt(ctx, x, y, s, t, detail = true, r = null) {
  ctx.save();
  rrect(ctx, x, y, s, s, r ?? s * 0.12); ctx.clip();
  const g = ctx.createLinearGradient(x, y, x + s, y + s);
  g.addColorStop(0, '#2A9BFF'); g.addColorStop(0.45, '#4B46D8'); g.addColorStop(1, '#120A2A');
  ctx.fillStyle = g; ctx.fillRect(x, y, s, s);
  const k = kick(t, 0.12);
  ctx.strokeStyle = 'rgba(255,255,255,0.22)'; ctx.lineWidth = Math.max(1, s * 0.012);
  for (let i = 0; i < 6; i++) {
    ctx.globalAlpha = 1 - i / 7;
    ctx.beginPath(); ctx.arc(x + s * 0.78, y + s * 0.74, s * (0.1 + i * 0.13 + 0.02 * k), 0, Math.PI * 2); ctx.stroke();
  }
  ctx.globalAlpha = 1;
  if (detail) {
    tx(ctx, 'LASS MICH', x + s * 0.08, y + s * 0.17, s * 0.085, 900, '#fff', 'left', 0, DISPLAY);
    tx(ctx, 'FREI', x + s * 0.08, y + s * 0.27, s * 0.085, 900, '#fff', 'left', 0, DISPLAY);
    tx(ctx, 'FEDX', x + s * 0.08, y + s * 0.88, s * 0.13, 900, '#fff', 'left', 0, DISPLAY);
    tx(ctx, 'FESTIVAL UPTEMPO REMIX', x + s * 0.08, y + s * 0.94, s * 0.035, 700, 'rgba(255,255,255,0.75)', 'left', s * 0.004);
  } else {
    ctx.fillStyle = '#fff'; rrect(ctx, x + s * 0.18, y + s * 0.2, s * 0.36, s * 0.08, s * 0.04); ctx.fill();
    rrect(ctx, x + s * 0.18, y + s * 0.36, s * 0.22, s * 0.08, s * 0.04); ctx.fill();
  }
  ctx.restore();
}

function waveform(ctx, x, yc, n, bw, gap, hmax, t, color, seed = 1) {
  ctx.fillStyle = color;
  const bands = ['low', 'vox', 'rms', 'high', 'vox'];
  for (let i = 0; i < n; i++) {
    const e = env(bands[i % bands.length], t) * (0.65 + 0.35 * noise1(t * 9 + i * 1.7, seed));
    const h = Math.max(bw, hmax * clamp(e, 0.12, 1));
    rrect(ctx, x + i * (bw + gap), yc - h / 2, bw, h, bw / 2); ctx.fill();
  }
}

// ------------------------------------------------------------------ status bar + Dynamic Island
function statusBar(ctx) {
  tx(ctx, '20:00', 176, 328, 44, 650, '#fff', 'center');
  ctx.save(); ctx.fillStyle = '#fff';
  for (let i = 0; i < 4; i++) { rrect(ctx, 800 + i * 15, 324 - (12 + i * 7), 10, 12 + i * 7, 3); ctx.fill(); }
  ctx.strokeStyle = '#fff'; ctx.lineCap = 'round';
  for (let i = 0; i < 3; i++) {
    ctx.lineWidth = 6; ctx.beginPath(); ctx.arc(887, 326, 8 + i * 9, -Math.PI * 0.75, -Math.PI * 0.25); ctx.stroke();
  }
  ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(255,255,255,0.45)'; rrect(ctx, 920, 300, 58, 28, 9); ctx.stroke();
  ctx.fillStyle = '#fff'; rrect(ctx, 924, 304, 44, 20, 6); ctx.fill();
  ctx.fillStyle = 'rgba(255,255,255,0.45)'; rrect(ctx, 981, 309, 5, 10, 2); ctx.fill();
  ctx.restore();
}

const DIM = {
  live: [330, 96], title: [936, 204], chop: [936, 290], gulp: [410, 116],
  s1: [470, 124], s2: [610, 156], s3: [770, 196], s4: [936, 236], fest: [936, 136],
};
const DI_KEYS = [
  [-10, 'title'], [15.0, 'live'], [16.6, 'gulp'], [17.1, 'live'], [31.7, 'gulp'], [32.25, 'live'],
  [95.75, 'chop'], [101.5, 'live'], [111.75, 'chop'], [117.5, 'live'],
  [125.8, 's1'], [126.3, 's2'], [126.8, 's3'], [127.3, 's4'], [127.75, 'chop'], [133.5, 'live'],
  [143.75, 'chop'], [149.5, 'live'], [157.8, 's1'], [158.3, 's2'], [158.8, 's3'], [159.3, 's4'], [160.05, 'live'],
  [183.75, 'fest'], [191.6, 'gulp'], [192.2, 'live'],
];
const DI_SPRING = { stiffness: 340, damping: 25 };
function stamp(ctx, word, x, y, size, t0, t, color = '#fff', weight = 900) {
  const k = spring(t - (t0 - 0.035), { stiffness: 520, damping: 22 });
  if (k <= 0) return;
  const s = lerp(1.3, 1, k);
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.globalAlpha *= clamp(k * 2.5);
  tx(ctx, word, 0, 0, size, weight, color, 'center', 0, DISPLAY);
  ctx.restore();
}
function drawDI(ctx, t) {
  const u = uT(t);
  const [w, h] = springKeys(u, DI_KEYS.map(([k, m]) => [k, DIM[m]]), DI_SPRING);
  const x = 540 - w / 2, y = 264, r = Math.min(h / 2, 48 + (h - 96) * 0.3);
  rrect(ctx, x, y, w, h, r); ctx.fillStyle = '#000'; ctx.fill();
  ctx.strokeStyle = 'rgba(255,255,255,0.08)'; ctx.lineWidth = 2; ctx.stroke();
  let i = 0; for (let j = 0; j < DI_KEYS.length; j++) if (DI_KEYS[j][0] <= u) i = j;
  const [ku, mode] = DI_KEYS[i];
  ctx.save(); rrect(ctx, x, y, w, h, r); ctx.clip();
  if (mode === 'live' || mode === 'gulp') {
    ctx.globalAlpha = prog(u, ku + 0.2, ku + 0.6);
    drawArt(ctx, x + 22, y + h / 2 - 28, 56, t, false, 15);
    waveform(ctx, x + w - 84, y + h / 2, 5, 9, 6, 44, t, ACC, 4);
  } else if (mode === 'title') {
    ctx.globalAlpha = 1;
    drawArt(ctx, x + 34, y + 34, 136, t, false, 30);
    tx(ctx, 'Lass mich frei', x + 200, y + 92, 54, 750, '#fff', 'left', -0.5, DISPLAY);
    tx(ctx, 'FEDX · Festival Uptempo Remix', x + 200, y + 146, 36, 500, 'rgba(255,255,255,0.62)');
    waveform(ctx, x + w - 112, y + 102, 5, 12, 8, 62, t, ACC, 2);
  } else if (mode === 'fest') {
    ctx.globalAlpha = prog(u, ku + 0.25, ku + 0.7);
    const pk = kick(t, 0.12);
    ctx.fillStyle = ACC; ctx.beginPath(); ctx.arc(x + 62, y + h / 2, 13 + 5 * pk, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = `rgba(10,132,255,${0.6 * pk})`; ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(x + 62, y + h / 2, 22 + 18 * (1 - pk), 0, Math.PI * 2); ctx.stroke();
    tx(ctx, 'LIVE', x + 96, y + h / 2 + 13, 36, 850, ACC, 'left', 1);
    tx(ctx, 'Festivalgelände', x + 196, y + h / 2 + 15, 44, 700, '#fff');
    tx(ctx, '200 BPM', x + w - 44, y + h / 2 + 15, 44, 850, ACC, 'right', 0, DISPLAY);
  } else if (mode === 'chop') {
    const c = CHOPS.find((L) => t >= L.words[0].t0 - 0.3 && t < L.words[0].t0 + 2.2);
    if (c) {
      const L = fitWrap(ctx, c.words.map((q) => ({ ...q, w: q.w.toUpperCase() })), 118, 900, 820, 1);
      const yb = y + h / 2 + L.size * 0.36, x0 = 540 - L.rowW[0] / 2;
      L.items.forEach((it) => stamp(ctx, it.w, x0 + it.x + it.wd / 2, yb, L.size, it.t0, t));
    }
  } else {
    const st = STUTTERS.find((L) => t >= L.words[0].t0 - 0.3 && t < L.words[3].t1 + 0.4);
    if (st) {
      let n = 0; st.words.forEach((q, j) => { if (t >= q.t0 - 0.035) n = j; });
      const q = st.words[n];
      stamp(ctx, 'LASS', 540, y + h / 2 + h * 0.19, h * 0.52, q.t0, t, n === 3 ? ACC : '#fff');
    }
  }
  ctx.restore();
}

// ------------------------------------------------------------------ S1 Siri  (u 0-16)
// iOS-style edge glow: a soft band (drawn small, blurred, scaled up) plus a crisp rim line
function siriGlow(ctx, ta, inten, alpha = 1) {
  const cols = ['#FF8A3D', '#FF3D8B', '#B45CFF', '#3D7BFF', '#3DD6FF', '#FFC23D', '#FF8A3D'];
  const cg = (c) => { const g = c.createConicGradient(ta * 1.4, 540, 960); cols.forEach((q, i) => g.addColorStop(i / (cols.length - 1), q)); return g; };
  const c = GLOW.getContext('2d');
  c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, GLOW.width, GLOW.height);
  c.scale(GLOW.width / W, GLOW.height / H);
  c.strokeStyle = cg(c); c.lineWidth = 170 * (0.65 + 0.45 * inten); rrect(c, 0, 0, W, H, 120); c.stroke();
  const c2 = GLOW2.getContext('2d');
  c2.setTransform(1, 0, 0, 1, 0, 0); c2.clearRect(0, 0, GLOW2.width, GLOW2.height);
  c2.filter = 'blur(6px)'; c2.drawImage(GLOW, 0, 0); c2.filter = 'none';
  ctx.save();
  ctx.globalAlpha = alpha * clamp(0.5 + 0.5 * inten);
  ctx.drawImage(GLOW2, 0, 0, W, H);
  ctx.globalAlpha = alpha * clamp(0.55 + 0.4 * inten);
  ctx.strokeStyle = cg(ctx); ctx.lineWidth = 12; rrect(ctx, 0, 0, W, H, 120); ctx.stroke();
  ctx.restore();
}
function sceneSiri(ctx, t, ta, exit = 0) {
  const a0 = 1 - exit;
  ctx.save(); ctx.globalAlpha = a0;
  const g = ctx.createRadialGradient(540, 1250, 40, 540, 1150, 1400);
  g.addColorStop(0, '#2B2050'); g.addColorStop(0.5, '#120E22'); g.addColorStop(1, '#050408');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  blob(ctx, 300 + 90 * Math.sin(ta * 0.5), 1450 + 70 * Math.cos(ta * 0.4), 560, '94,92,230', 0.26);
  blob(ctx, 820 + 70 * Math.cos(ta * 0.6), 650 + 60 * Math.sin(ta * 0.45), 480, '255,61,139', 0.12);
  // dictation level meter
  const n = 31;
  ctx.fillStyle = 'rgba(255,255,255,0.85)';
  for (let i = 0; i < n; i++) {
    const c = 1 - Math.abs(i - (n - 1) / 2) / ((n - 1) / 2);
    const e = env('vox', ta) * (0.55 + 0.45 * noise1(ta * 7 + i * 0.9, 5));
    const hh = 8 + 120 * e * (0.25 + 0.75 * c * c);
    rrect(ctx, 540 - (n * 22) / 2 + i * 22, 1395 - hh / 2, 10, hh, 5); ctx.fill();
  }
  const inten = (0.7 + 0.55 * env('vox', ta) + 0.28 * kick(ta, 0.06)) * (0.55 + 0.45 * E.outCubic(prog(ta, 0, 0.4)));
  ctx.restore();
  siriGlow(ctx, ta, inten, a0 * ctx.globalAlpha);
  // line 1 as dictation: each word arrives as it is recognised; the word being sung wears Siri's colours
  const L = fitWrap(ctx, LINES[0].words, 104, 760, 860, 3);
  const lh = L.size * 1.14, top = 1010 - ((L.rows - 1) * lh) / 2;
  ctx.save();
  if (exit > 0) {
    const e = E.inOutCubic(exit), cx = 72 + 430, cy = top + ((L.rows - 1) * lh) / 2 - L.size * 0.35;
    ctx.translate(lerp(cx, 540, e), lerp(cy, 312, e)); ctx.scale(lerp(1, 0.08, e), lerp(1, 0.08, e)); ctx.translate(-cx, -cy);
    ctx.globalAlpha = 1 - E.inQuad(prog(exit, 0.5, 1));
  }
  // the question the line answers, on screen from frame 0
  const qa = 1 - E.inCubic(prog(t, 0.42, 0.62));
  if (qa > 0 && exit === 0) {
    tx(ctx, 'Was kann ich', 72, top - 8 - 40 * (1 - qa), 78, 650, `rgba(255,255,255,${0.62 * qa})`, 'left', -0.5, DISPLAY);
    tx(ctx, 'für dich tun?', 72, top + 84 - 40 * (1 - qa), 78, 650, `rgba(255,255,255,${0.62 * qa})`, 'left', -0.5, DISPLAY);
  }
  ctx.font = L.f; ctx.textAlign = 'left';
  for (const it of L.items) {
    const a = E.outCubic(prog(t, it.t0 - 0.12, it.t0 + 0.1));
    if (a <= 0) continue;
    const x = 72 + it.x, y = top + it.row * lh + 30 * (1 - a);
    const cur = t >= it.t0 - 0.04 && t < it.t1 + 0.06;
    if (cur) {
      const gg = ctx.createLinearGradient(x, y - L.size, x + it.wd, y);
      gg.addColorStop(0, '#FF9A5C'); gg.addColorStop(0.5, '#FF5CA8'); gg.addColorStop(1, '#8F7BFF');
      ctx.fillStyle = gg;
    } else ctx.fillStyle = '#fff';
    const ga = ctx.globalAlpha; ctx.globalAlpha = ga * a;
    ctx.fillText(it.w, x, y);
    ctx.globalAlpha = ga;
  }
  ctx.restore();
}

// ------------------------------------------------------------------ S2 Safari  (u 16-32)
function loadP(t) {
  const u = uT(t);
  if (u < 21) return 0;
  const i = lastLE(KICKS, t), tq = i >= 0 && KICKS[i] > tU(21) ? KICKS[i] : t;
  return u >= 31.8 ? 1 : 0.04 + 0.96 * prog(uT(tq), 21, 31.8) ** 1.6;
}
function sceneSafari(ctx, t, ta) {
  const u = uT(t);
  fill(ctx, '#0D0D10');
  ctx.save();
  const zp = prog(u, 20, 32);
  zoomAbout(ctx, Math.pow(1.1, zp * zp), 540, 760);
  if (u > 26 && u < 32) {
    const a = 14 * prog(u, 26, 32) * kick(ta, 0.05);
    ctx.translate(a * noise1(ta * 40, 3), a * noise1(ta * 40, 8));
  }
  const L = fitWrap(ctx, LINES[1].words, 88, 720, 800, 3);
  const lh = L.size * 1.16, pad = 46;
  // the field grows a row as the typing wraps
  const hKeys = [[-100, pad * 2 + lh]];
  for (let r = 1; r < L.rows; r++) { const it = L.items.find((q) => q.row === r); hKeys.push([uT(it.t0 - 0.06), pad * 2 + (r + 1) * lh]); }
  const fhT = springKeys(u, hKeys, SPRING.snappy);
  const k = spring(t - tU(16.95), { stiffness: 230, damping: 21 });
  if (k > 0) {
    const fx = lerp(375, 60, k), fy = lerp(264, 560, k), fw = lerp(330, 960, k), fh = lerp(96, fhT, k);
    rrect(ctx, fx, fy, fw, fh, lerp(48, 46, k)); ctx.fillStyle = mix('#000000', '#242428', clamp(k * 1.5)); ctx.fill();
    const ca = clamp((k - 0.45) * 2.2);
    ctx.save(); rrect(ctx, fx, fy, fw, fh, lerp(48, 46, k)); ctx.clip();
    const lp = loadP(t);
    if (lp > 0) { ctx.fillStyle = ACC; ctx.fillRect(fx, fy + fh - 14, fw * lp, 14); }
    ctx.globalAlpha = ca;
    let last = null, typing = false, typedStr = '';
    const x0 = fx + pad, y0 = fy + pad + L.size * 0.8;
    ctx.font = L.f; ctx.textAlign = 'left'; ctx.fillStyle = '#fff';
    for (const it of L.items) {
      const dur = Math.min(0.26, Math.max(0.1, (it.t1 - it.t0) * 0.8));
      const p = prog(t, it.t0 - 0.05, it.t0 - 0.05 + dur);
      if (p <= 0) break;
      const chars = [...it.w], nc = Math.max(1, Math.ceil(chars.length * p));
      const s = chars.slice(0, nc).join('');
      typedStr += (typedStr ? ' ' : '') + s;
      ctx.fillText(s, x0 + it.x, y0 + it.row * lh);
      last = { x: x0 + it.x + ctx.measureText(s).width, y: y0 + it.row * lh };
      if (p < 1) typing = true;
    }
    if (!last) {
      iconSearch(ctx, x0, fy + fh / 2 - 24, 48, '#8E8E93');
      tx(ctx, 'Suchen oder Website eingeben', x0 + 70, fy + fh / 2 + 16, 46, 500, '#8E8E93');
    }
    const blink = typing || (t * 2.2) % 1 < 0.55;
    if (blink && u > 17.2) {
      const cx = last ? last.x + 6 : x0 + 66, cy = last ? last.y : fy + fh / 2 + 16;
      ctx.fillStyle = ACC; rrect(ctx, cx, cy - L.size * 0.78, 6, L.size * 0.95, 3); ctx.fill();
    }
    ctx.restore();
    // suggestions replace the favourites once the query starts
    const sa = prog(t, LINES[1].words[0].t0 - 0.05, LINES[1].words[0].t0 + 0.25);
    if (sa > 0) {
      const q = typedStr.toLowerCase().replace(/[,’]/g, '');
      const rows = [[q, ''], ['lass mich frei', 'Song · FEDX'], [q + ' songtext', '']];
      ctx.save(); ctx.globalAlpha *= sa;
      rows.forEach(([r, sub], j) => {
        const ry = fy + fh + 70 + j * 124 + 30 * (1 - sa);
        if (j === 1) drawArt(ctx, 72, ry - 4, 76, t, false, 18); else iconSearch(ctx, 84, ry + 12, 50, '#8E8E93');
        tx(ctx, ellip(ctx, r, 46, 650, 740), 180, ry + (sub ? 34 : 50), 46, 650, '#fff');
        if (sub) tx(ctx, sub, 180, ry + 80, 32, 500, '#8E8E93');
        ctx.fillStyle = 'rgba(255,255,255,0.1)'; ctx.fillRect(180, ry + 104, 750, 2);
      });
      ctx.restore();
    }
    const fa = clamp((k - 0.6) * 2.5) * (1 - sa);
    const gy = fy + fh + 110;
    ctx.save(); ctx.globalAlpha = fa;
    tx(ctx, 'Favoriten', 72, gy, 48, 700, '#fff');
    const tiles = [['Wetter', iconCloud], ['Karten', (c, x, y, s, col) => iconNav(c, x + s / 2, y + s / 2, s * 0.7, col)], ['Musik', iconNote], ['Lyrics', iconLines]];
    tiles.forEach(([name, ic], j) => {
      const kk = spring(t - tU(17.2 + j * 0.25), SPRING.bouncy);
      const tx0 = 83 + j * 220, ty0 = gy + 46 + 60 * (1 - kk);
      ctx.save(); ctx.globalAlpha *= clamp(kk * 2);
      rrect(ctx, tx0, ty0, 176, 176, 42); ctx.fillStyle = '#202024'; ctx.fill();
      ic(ctx, tx0 + 44, ty0 + 40, 88, '#fff');
      tx(ctx, name, tx0 + 88, ty0 + 226, 34, 500, '#A1A1A8', 'center');
      ctx.restore();
    });
    ctx.restore();
  }
  ctx.restore();
}

// ------------------------------------------------------------------ S3 Weather  (u 32-64)
function lightning(ta) {
  const u = uT(ta), b = Math.floor(u / 8) * 8, d = u - b;
  return Math.exp(-d / 0.35) * (0.6 + 0.4 * Math.cos(d * 18)) + 0.7 * Math.exp(-Math.max(0, d - 0.5) / 0.25) * (d > 0.5 ? 1 : 0);
}
function weatherCard(ctx, kind, x, y, t) {
  const L = fitWrap(ctx, LINES[kind === 'alert' ? 2 : 3].words, 94, 820, 770, 3, true);
  const lh = L.size * 1.1, headH = 100, aqiH = kind === 'aqi' ? 96 : 0;
  const h = headH + aqiH + L.rows * lh + 36;
  rrect(ctx, x, y, 858, h, 46); ctx.fillStyle = 'rgba(14,20,34,0.46)'; ctx.fill();
  if (kind === 'alert') { iconWarn(ctx, x + 44, y + 36, 40, 'rgba(255,255,255,0.7)', '#232C40'); }
  else iconSmoke(ctx, x + 44, y + 34, 42, 'rgba(255,255,255,0.7)');
  tx(ctx, kind === 'alert' ? 'UNWETTERWARNUNG' : 'LUFTQUALITÄT', x + 102, y + 70, 32, 650, 'rgba(255,255,255,0.66)', 'left', 1.6);
  ctx.fillStyle = 'rgba(255,255,255,0.16)'; ctx.fillRect(x + 44, y + headH - 6, 770, 2);
  if (kind === 'aqi') {
    tx(ctx, '187 · Rauchig', x + 44, y + headH + 52, 46, 750, '#fff');
    const g = ctx.createLinearGradient(x + 44, 0, x + 814, 0);
    [['#34C759', 0], ['#FFD60A', 0.3], ['#FF9F0A', 0.5], ['#FF453A', 0.7], ['#BF5AF2', 1]].forEach(([c, o]) => g.addColorStop(o, c));
    rrect(ctx, x + 44, y + headH + 74, 770, 10, 5); ctx.fillStyle = g; ctx.fill();
    const kp = lerp(0.3, 0.86, E.outCubic(prog(t, 14.7, 16.0)));
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(x + 44 + 770 * kp, y + headH + 79, 13, 0, Math.PI * 2); ctx.fill();
  }
  karaoke(ctx, L, x + 44, y + headH + aqiH + L.size * 0.86 + 8, lh, t, { dim: 0.36, lift: 5 });
  return h;
}
function sceneWeather(ctx, t, ta) {
  const u = uT(t);
  const lt = clamp(lightning(ta));
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, mix('#141C2E', '#4C5C80', lt * 0.55)); g.addColorStop(1, mix('#34425E', '#6E80A6', lt * 0.35));
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  // clouds
  for (let i = 0; i < 7; i++) {
    const r = 300 + 160 * hash01(i, 11), x = ((hash01(i, 12) * 1700 - ta * (14 + 10 * hash01(i, 13))) % 1700 + 1700) % 1700 - 300;
    const y = 120 + 620 * hash01(i, 14);
    blob(ctx, x, y, r, '8,12,22', 0.55);
    if (lt > 0.02 && i % 2 === 0) blob(ctx, x, y + 40, r * 0.8, '190,205,240', 0.32 * lt);
  }
  // smoke for "Rauch mich ein"
  const sm = prog(u, 48.5, 54);
  if (sm > 0) for (let i = 0; i < 6; i++) {
    const x = 120 + 840 * hash01(i, 21) + 60 * Math.sin(ta * 0.4 + i), y = 1900 - ((ta * (60 + 30 * hash01(i, 22)) + 400 * i) % 1900);
    blob(ctx, x, y, 420 + 120 * hash01(i, 23), '150,150,158', 0.2 * sm);
  }
  // rain
  const ri = 0.55 + 0.6 * env('high', ta);
  ctx.save(); ctx.strokeStyle = `rgba(200,218,255,${0.2 * ri})`; ctx.lineWidth = 2.4; ctx.lineCap = 'round';
  ctx.beginPath();
  for (let i = 0; i < 150; i++) {
    const sp = 1700 + 900 * hash01(i, 2), len = 46 + 54 * hash01(i, 3);
    const y = ((hash01(i, 4) * 2300 + ta * sp) % 2300) - 160, x = hash01(i, 1) * 1400 - 60 - 0.2 * y;
    ctx.moveTo(x, y); ctx.lineTo(x - 0.2 * len, y + len);
  }
  ctx.stroke(); ctx.restore();
  // header
  tx(ctx, 'MEIN STANDORT', 540, 446, 30, 650, 'rgba(255,255,255,0.7)', 'center', 2);
  tx(ctx, 'Festivalgelände', 540, 512, 62, 550, '#fff', 'center');
  const n = Math.round(lerp(92, 200, E.outCubic(prog(u, 32, 34.6))));
  const sc = 1 + 0.045 * kick(ta, 0.09);
  ctx.save(); ctx.translate(540, 650); ctx.scale(sc, sc); ctx.translate(-540, -650);
  const nw = measure(ctx, String(n), 250, 200, DISPLAY);
  tx(ctx, String(n), 540, 742, 250, 200, '#fff', 'center', -4, DISPLAY);
  tx(ctx, '°', 540 + nw / 2 - 6, 742, 250, 200, '#fff', 'left', 0, DISPLAY);
  ctx.restore();
  tx(ctx, 'Gewitter', 540, 818, 54, 550, 'rgba(255,255,255,0.92)', 'center');
  tx(ctx, 'H: 200°   T: 92°', 540, 884, 50, 550, '#fff', 'center');
  // cards: the alert slides up on the drop; at u 48 it swipes out for the air-quality card
  const kin = spring(t - 9.6, { stiffness: 170, damping: 19 });
  const sw = spring(t - tU(47.7), { stiffness: 260, damping: 26 });
  const cy = 946 + 340 * (1 - kin);
  ctx.save(); ctx.globalAlpha *= clamp(kin * 1.6);
  if (sw < 1) weatherCard(ctx, 'alert', 72 - 980 * sw, cy, t);
  if (sw > 0) weatherCard(ctx, 'aqi', 72 + 980 * (1 - sw), cy, t);
  ctx.restore();
}

// ------------------------------------------------------------------ S4 Maps  (u 64-96)
const RP = [[0, 150], [0, -750], [450, -750], [450, -1500], [900, -1500], [900, -2100]];
const RS = [0, 900, 1350, 2100, 2550, 3150];
const RT = [19.0, 21.95, 23.17, 25.53, 26.74, 28.75];
function routeS(t) {
  if (t <= RT[0]) return (t - RT[0]) * 305;
  if (t >= RT[5]) return RS[5];
  let i = 0; while (t > RT[i + 1]) i++;
  return lerp(RS[i], RS[i + 1], (t - RT[i]) / (RT[i + 1] - RT[i]));
}
function routePos(s) {
  let i = 0;
  if (s <= 0) i = 0; else if (s >= RS[5]) i = 4; else while (s > RS[i + 1]) i++;
  const f = (s - RS[i]) / (RS[i + 1] - RS[i]);
  return [lerp(RP[i][0], RP[i + 1][0], f), lerp(RP[i][1], RP[i + 1][1], f)];
}
function buildMap() {
  const rnd = mulberry32(7), blocks = [];
  for (let i = -9; i < 13; i++) for (let j = -19; j < 6; j++) {
    const b = { x: i * 150, y: j * 150, park: rnd() < 0.08, bld: [] };
    if (!b.park) {
      const nx = rnd() < 0.5 ? 1 : 2, ny = rnd() < 0.5 ? 1 : 2, cw = 116 / nx, ch = 116 / ny;
      for (let a = 0; a < nx; a++) for (let c = 0; c < ny; c++) {
        if (rnd() < 0.15) continue;
        const ix = 6 + rnd() * 10, iy = 6 + rnd() * 10;
        b.bld.push([b.x + 17 + a * cw + ix / 2, b.y + 17 + c * ch + iy / 2, cw - ix, ch - iy]);
      }
    }
    blocks.push(b);
  }
  return { blocks };
}
const LABELS = [[-150, -380, 'v', 'Bassallee'], [300, -600, 'h', 'Kickstraße'], [600, -1080, 'v', 'Synthweg'],
  [700, -1350, 'h', 'Hookgasse'], [1050, -1860, 'v', 'Ravering'], [150, -900, 'h', 'Dropstraße'], [-150, -1500, 'h', 'Am Bass']];
function sceneMaps(ctx, t, ta) {
  fill(ctx, '#1D1F23');
  const s = routeS(t), [px, py] = routePos(s);
  const [ax, ay] = routePos(s - 90), [bx, by] = routePos(s + 90);
  const rot = -Math.PI / 2 - Math.atan2(by - ay, bx - ax);
  const z = 1.2, R = 1250 / z;
  ctx.save();
  ctx.translate(540, 1170); ctx.scale(z, z); ctx.rotate(rot); ctx.translate(-px, -py);
  for (const b of MAPD.blocks) {
    if (Math.abs(b.x + 75 - px) > R || Math.abs(b.y + 75 - py) > R) continue;
    if (b.park) { ctx.fillStyle = '#1B3626'; rrect(ctx, b.x + 14, b.y + 14, 122, 122, 10); ctx.fill(); continue; }
    ctx.fillStyle = '#2A2D34';
    for (const r of b.bld) ctx.fillRect(r[0], r[1], r[2], r[3]);
  }
  const x0 = Math.floor((px - R) / 150) * 150, y0 = Math.floor((py - R) / 150) * 150;
  for (const major of [false, true]) {
    ctx.beginPath();
    for (let x = x0; x <= px + R; x += 150) if ((Math.round(x / 150) % 4 === 0) === major) { ctx.moveTo(x, py - R); ctx.lineTo(x, py + R); }
    for (let y = y0; y <= py + R; y += 150) if ((Math.round(y / 150) % 4 === 0) === major) { ctx.moveTo(px - R, y); ctx.lineTo(px + R, y); }
    ctx.strokeStyle = major ? '#4A4F59' : '#363A42'; ctx.lineWidth = major ? 26 : 17; ctx.stroke();
  }
  // street names, kept upright
  for (const [lx, ly, o, name] of LABELS) {
    if (Math.abs(lx - px) > R || Math.abs(ly - py) > R) continue;
    let ang = o === 'v' ? Math.PI / 2 : 0;
    if (Math.cos(ang + rot) < 0) ang += Math.PI;
    ctx.save(); ctx.translate(lx, ly); ctx.rotate(ang);
    ctx.font = font(24, 650, UI); ctx.textAlign = 'center'; ctx.lineWidth = 7; ctx.strokeStyle = '#1D1F23'; ctx.lineJoin = 'round';
    ctx.strokeText(name, 0, 8); ctx.fillStyle = '#9AA0AA'; ctx.fillText(name, 0, 8);
    ctx.restore();
  }
  // route ahead
  ctx.beginPath(); ctx.moveTo(px, py);
  for (let i = 0; i < RS.length; i++) if (RS[i] > s) ctx.lineTo(RP[i][0], RP[i][1]);
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  ctx.strokeStyle = '#0A4C9E'; ctx.lineWidth = 42; ctx.stroke();
  ctx.strokeStyle = ACC; ctx.lineWidth = 30; ctx.stroke();
  // destination pin, upright
  ctx.save(); ctx.translate(RP[5][0], RP[5][1]); ctx.rotate(-rot); ctx.scale(1 / z, 1 / z);
  ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(0, -62, 34, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.moveTo(-14, -36); ctx.lineTo(0, 0); ctx.lineTo(14, -36); ctx.fill();
  ctx.fillStyle = ACC; ctx.beginPath(); ctx.arc(0, -62, 26, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(0, -62, 9, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
  ctx.restore();
  // "nur zu zweit": a second dot joins on "zweit" and drifts off on "allein"
  const zw = LINES[4].words.find((w) => /zweit/.test(w.w)), al = LINES[5].words.find((w) => /allein/.test(w.w));
  const j = spring(t - (zw.t0 - 0.03), SPRING.bouncy), lv = spring(t - al.t0, { stiffness: 60, damping: 14 });
  if (j > 0 && lv < 0.98) {
    const dx = 86 + 260 * lv, dy = 24 + 180 * lv;
    ctx.save(); ctx.globalAlpha *= clamp(1 - lv * 1.1);
    ctx.fillStyle = 'rgba(255,255,255,0.22)'; ctx.beginPath(); ctx.arc(540 + dx, 1170 + dy, 44 * j, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(540 + dx, 1170 + dy, 26 * j, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }
  // puck
  const kk = kick(ta, 0.16);
  ctx.save();
  ctx.strokeStyle = `rgba(10,132,255,${0.55 * kk})`; ctx.lineWidth = 6;
  ctx.beginPath(); ctx.arc(540, 1170, 52 + 46 * (1 - kk), 0, Math.PI * 2); ctx.stroke();
  ctx.fillStyle = 'rgba(0,0,0,0.35)'; ctx.beginPath(); ctx.arc(540, 1176, 50, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(540, 1170, 47, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = ACC; ctx.beginPath(); ctx.arc(540, 1170, 39, 0, Math.PI * 2); ctx.fill();
  iconNav(ctx, 540, 1168, 44, '#fff');
  ctx.restore();
  navBanner(ctx, t, s);
  etaCard(ctx, t, s);
}
const fmtDist = (d) => (d >= 1000 ? `${(d / 1000).toFixed(1).replace('.', ',')} km` : `${Math.max(0, Math.round(d / 10) * 10)} m`);
function navBanner(ctx, t, s) {
  let i = 0; for (let j = 1; j < MAP_PH.length; j++) if (t >= MAP_PH[j].a) i = j;
  const k = i === 0 ? 1 : spring(t - MAP_PH[i].a, { stiffness: 320, damping: 26 });
  const Ls = MAP_PH.map((p) => fitWrap(ctx, p.words, 88, 800, 860, 2));
  const hOf = (L) => 176 + L.rows * L.size * 1.1 + 22;
  const h = i === 0 ? hOf(Ls[0]) : lerp(hOf(Ls[i - 1]), hOf(Ls[i]), k);
  const x = 60, y = 392;
  rrect(ctx, x, y, 960, h, 48); ctx.fillStyle = 'rgba(28,28,30,0.97)'; ctx.fill();
  ctx.save(); rrect(ctx, x, y, 960, h, 48); ctx.clip();
  if (i > 0 && k < 1) bannerContent(ctx, MAP_PH[i - 1], Ls[i - 1], x, y - 110 * k, t, s, 1 - k);
  bannerContent(ctx, MAP_PH[i], Ls[i], x, y + 110 * (1 - k), t, s, k);
  ctx.restore();
}
function bannerContent(ctx, p, L, x, y, t, s, alpha) {
  ctx.save(); ctx.globalAlpha *= alpha;
  iconTurn(ctx, x + 44, y + 40, 108, p.dir, '#fff');
  const d = (p.turnS - Math.max(s, 0)) * 0.25;
  tx(ctx, p.dir === 'arrive' && d < 4 ? 'Ziel' : fmtDist(d), x + 186, y + 126, 96, 800, '#fff', 'left', -1, DISPLAY);
  const lh = L.size * 1.1, y0 = y + 176 + L.size * 0.8;
  ctx.font = L.f; ctx.textAlign = 'left';
  for (const it of L.items) {
    const r = spring(t - (it.t0 - 0.05), { stiffness: 420, damping: 24 });
    ctx.fillStyle = r > 0 ? '#fff' : 'rgba(255,255,255,0.32)';
    ctx.fillText(it.w, x + 48 + it.x, y0 + it.row * lh - (r > 0 ? 22 * (1 - r) : 0));
  }
  ctx.restore();
}
function etaCard(ctx, t, s) {
  const x = 72, y = 1338, w = 858, h = 150;
  rrect(ctx, x, y, w, h, 46); ctx.fillStyle = 'rgba(28,28,30,0.97)'; ctx.fill();
  const rem = Math.max(0, (RS[5] - Math.max(s, 0)) * 0.25);
  const cols = [['20:01', 'Ankunft'], ['1', 'Min.'], [rem >= 1000 ? (rem / 1000).toFixed(1).replace('.', ',') : (rem / 1000).toFixed(2).replace('.', ','), 'km']];
  cols.forEach(([v, l], i) => {
    const cx = x + w * (i * 2 + 1) / 6;
    tx(ctx, v, cx, y + 78, 54, 750, '#fff', 'center', 0, DISPLAY);
    tx(ctx, l, cx, y + 122, 32, 500, '#8E8E93', 'center');
  });
}

// ------------------------------------------------------------------ S5 App switcher  (u 96-160)
const CARD_SPRING = { stiffness: 720, damping: 46 };
const APPS = ['maps', 'weather', 'safari', 'siri'];
const SNAP = { maps: 28.7, weather: 14.3, safari: 9.42, siri: 4.72 };
const ADV = (() => { const a = []; for (let b = 100; b < 128; b += 4) a.push(b); for (let b = 128; b < 160; b += 2) a.push(b); return a; })();
function drawApp(ctx, app, ta) {
  const t = SNAP[app];
  if (app === 'maps') sceneMaps(ctx, t, ta);
  else if (app === 'weather') sceneWeather(ctx, t, ta);
  else if (app === 'safari') sceneSafari(ctx, t, ta);
  else sceneSiri(ctx, t, ta);
}
function drawCard(ctx, app, cx, cy, s, ta) {
  ctx.save();
  ctx.translate(cx - (W * s) / 2, cy - (H * s) / 2); ctx.scale(s, s);
  const rad = lerp(0, 112, clamp((1 - s) / 0.35));
  rrect(ctx, 0, 0, W, H, rad); ctx.clip();
  drawApp(ctx, app, ta);
  ctx.restore();
  ctx.save(); ctx.strokeStyle = 'rgba(255,255,255,0.1)'; ctx.lineWidth = 2;
  rrect(ctx, cx - (W * s) / 2, cy - (H * s) / 2, W * s, H * s, rad * s); ctx.stroke(); ctx.restore();
}
function adlibBanner(ctx, t) {
  for (const L of ADLIBS) {
    const t0 = L.words[0].t0;
    if (t < t0 - 0.4 || t > t0 + 1.5) continue;
    const kin = spring(t - (t0 - 0.32), { stiffness: 300, damping: 21 }), kout = E.inCubic(prog(t, t0 + 1.0, t0 + 1.4));
    const y = lerp(-240, 392, kin) - 700 * kout;
    ctx.save();
    rrect(ctx, 60, y, 960, 206, 54); ctx.fillStyle = 'rgba(40,40,44,0.96)'; ctx.fill();
    drawArt(ctx, 92, y + 46, 114, t, false, 28);
    tx(ctx, 'FEDX', 236, y + 84, 40, 700, '#fff');
    tx(ctx, 'jetzt', 984, y + 84, 34, 500, '#8E8E93', 'right');
    const w = L.words[0];
    const k = spring(t - (w.t0 - 0.03), { stiffness: 520, damping: 20 });
    ctx.translate(236, y + 168); ctx.scale(lerp(1.4, 1, k), lerp(1.4, 1, k));
    tx(ctx, w.w, 0, 0, 82, 900, k > 0 ? '#fff' : 'rgba(255,255,255,0.3)', 'left', 0, DISPLAY);
    ctx.restore();
  }
}
function cardC(t) {
  let c = 0;
  for (const b of ADV) { const k = spring(t - tU(b - 0.45), CARD_SPRING); if (k === 0) break; c += k; }
  return c;
}
// Cards: a horizontal carousel (every bar, then every half bar) and, for the surge phrase (u 128-144),
// a stack that each new card slams down onto. Same index c, two layouts, blended at the seams.
function drawCards(ctx, t, { s0, cy0, ki = 1, ex = 0 }) {
  const u = uT(t), c = cardC(t);
  const v = E.inOutCubic(prog(u, 127.55, 128.05)) * (1 - E.inOutCubic(prog(u, 143.55, 144.05)));
  const spc = W * s0 + 60, list = [];
  for (let i = Math.max(0, Math.floor(c) - 3); i <= Math.floor(c) + 2; i++) {
    const d = c - i;
    const hx = 540 + d * spc * (1 + 0.6 * ex * Math.sign(d || 0.001)), hs = s0 * (1 - 0.06 * Math.min(1, Math.abs(d)));
    const vy = d >= 0 ? cy0 + 18 * d : cy0 + d * 2200, vs = s0 * (d >= 0 ? 1 - 0.05 * d : 1 - 0.1 * d);
    const vr = (i % 2 ? 1 : -1) * (d >= 0 ? 0.055 * Math.min(d, 2) : -0.06 * d);
    const x = lerp(hx, 540, v), y = lerp(cy0, vy, v), sc = lerp(hs, vs, v);
    const dark = v * clamp(0.22 * Math.max(0, d));
    const hidden = (1 - v) * (Math.abs(hx - 540) > 1250 ? 1 : 0) + v * (d > 3.2 || d < -1.2 ? 1 : 0);
    if (hidden > 0.5) continue;
    list.push({ i, d, x, y, sc, dark, rot: v * vr });
  }
  list.sort((a, b) => b.d - a.d);
  for (const q of list) {
    const sc = q.sc * (1 + 0.03 * kick(t, 0.1) * ki) * (1 - 0.25 * ex);
    ctx.save(); ctx.globalAlpha *= 1 - ex;
    const yy = q.y + 1300 * ex * (q.i === Math.round(c) ? 1 : 0.6);
    if (q.rot) { ctx.translate(q.x, yy); ctx.rotate(q.rot); ctx.translate(-q.x, -yy); }
    drawCard(ctx, APPS[q.i % 4], q.x, yy, sc, t);
    if (q.dark > 0.01) { ctx.fillStyle = `rgba(0,0,0,${q.dark})`; rrect(ctx, q.x - (W * sc) / 2, yy - (H * sc) / 2, W * sc, H * sc, 112 * sc); ctx.fill(); }
    ctx.restore();
  }
}
function switcherBg(ctx, t, alpha = 1) {
  ctx.save(); ctx.globalAlpha *= alpha;
  const g = ctx.createRadialGradient(540, 1000, 50, 540, 1000, 1300);
  g.addColorStop(0, '#1C1A34'); g.addColorStop(1, '#050507');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  const kk = kick(t, 0.12);
  blob(ctx, 260 + 120 * Math.sin(t * 0.7), 700, 700, '10,132,255', 0.22 + 0.2 * kk);
  blob(ctx, 840 + 100 * Math.cos(t * 0.6), 1400, 700, '94,92,230', 0.22 + 0.18 * kk);
  ctx.restore();
}
function sceneSwitcher(ctx, t) {
  const u = uT(t);
  switcherBg(ctx, t);
  const ki = spring(t - tU(95.2), { stiffness: 260, damping: 26 });
  let s0 = lerp(0.6, 0.64, E.inOutCubic(prog(u, 127.6, 128.3)));
  s0 = lerp(1, s0, ki);
  ctx.save();
  if (u >= 125.8 && u < 128) M.shake(ctx, u, Math.floor(u * 2) / 2, 16, 5, 0.25);
  if (u >= 157.8 && u < 160) M.shake(ctx, u, Math.floor(u * 2) / 2, 18, 7, 0.25);
  drawCards(ctx, t, { s0, cy0: lerp(960, 1000, ki), ki });
  ctx.restore();
  adlibBanner(ctx, t);
}
// the switcher over the outro while its cards fall away
function sceneSwitcherOver(ctx, t) {
  const u = uT(t), ex = prog(u, 159.5, 160.35);
  switcherBg(ctx, t, 1 - ex);
  drawCards(ctx, t, { s0: 0.64, cy0: 1000, ex: E.inCubic(ex) });
}

// ------------------------------------------------------------------ S6 Outro  (u 160-200)
function sceneOutro(ctx, t) {
  const u = uT(t);
  fill(ctx, '#06060A');
  const fi = t >= 57.6 ? Math.exp(-(t - 57.6) / 0.45) : 0, kk = kick(t, 0.15);
  blob(ctx, 300 + 140 * Math.sin(t * 0.35), 720 + 150 * Math.cos(t * 0.27), 820, '10,132,255', 0.3 + 0.1 * kk + 0.3 * fi);
  blob(ctx, 820 + 140 * Math.cos(t * 0.31), 1320 + 120 * Math.sin(t * 0.38), 780, '94,92,230', 0.32 + 0.1 * kk + 0.3 * fi);
  blob(ctx, 600 + 120 * Math.sin(t * 0.5 + 1), 1020, 620, '191,90,242', 0.12 + 0.1 * fi);
  const m = spring(t - 52.95, { stiffness: 110, damping: 18 });
  const push = Math.pow(1.035, prog(t, 53.5, 60));
  ctx.save(); zoomAbout(ctx, push, 540, 900);
  // lyrics view (Apple-Music-like): previous lines dim above, the active line bright, word by word
  if (m < 0.999) {
    ctx.save(); ctx.globalAlpha *= 1 - clamp(m * 1.6);
    const lays = OUT_LINES.map((l) => fitWrap(ctx, l.words, 100, 820, 858, 2));
    const tops = []; let acc = 0;
    lays.forEach((L) => { tops.push(acc); acc += L.rows * L.size * 1.1 + 46; });
    const anchor = 880;
    const keys = [[-100, anchor - tops[2]]];
    for (let j = 3; j < OUT_LINES.length; j++) keys.push([uT(OUT_LINES[j].words[0].t0 - 0.28), anchor - tops[j]]);
    keys.push([uT(52.9), anchor - tops[OUT_LINES.length - 1] - 260]);
    const off = springKeys(u, keys, { stiffness: 150, damping: 21 });
    let active = 2; for (let j = 3; j < OUT_LINES.length; j++) if (t >= OUT_LINES[j].words[0].t0 - 0.28) active = j;
    ctx.save(); ctx.beginPath(); ctx.rect(0, 590, W, 900); ctx.clip();
    lays.forEach((L, j) => {
      const y = off + tops[j] + L.size * 0.8;
      if (y < 480 || y > 1620) return;
      const isA = j === active && !OUT_LINES[j].dimOnly;
      karaoke(ctx, L, 72, y, L.size * 1.1, isA ? t : -1, { dim: isA ? 0.34 : 0.28, lift: 5 });
    });
    ctx.restore();
    ctx.restore();
  }
  // art morphs from the header thumbnail into the player
  const as = lerp(132, 600, m), ax = lerp(72, 240, m), ay = lerp(404, 396, m);
  const punch = 1 + (t >= 57.6 ? 0.07 * wobble(u - 192, 1.3, 2.6) : 0) + 0.012 * kk * m;
  ctx.save(); ctx.translate(ax + as / 2, ay + as / 2); ctx.scale(punch, punch); ctx.translate(-(ax + as / 2), -(ay + as / 2));
  if (m > 0.02) { ctx.fillStyle = `rgba(0,0,0,${0.35 * m})`; rrect(ctx, ax + 8, ay + 20, as, as, as * 0.06); ctx.fill(); }
  drawArt(ctx, ax, ay, as, t, as > 300, lerp(28, 36, m));
  ctx.restore();
  if (fi > 0.01) {
    const pr = 1 - fi;
    ctx.save(); ctx.strokeStyle = `rgba(10,132,255,${0.9 * fi})`; ctx.lineWidth = 8;
    rrect(ctx, ax - 40 * pr - 10, ay - 40 * pr - 10, as + 80 * pr + 20, as + 80 * pr + 20, 50 + 30 * pr); ctx.stroke(); ctx.restore();
  }
  // title / artist morph
  const tsz = lerp(48, 66, m), ssz = lerp(36, 40, m);
  tx(ctx, 'Lass mich frei', lerp(232, 240, m), lerp(456, 1096, m), tsz, 800, '#fff', 'left', -0.5, DISPLAY);
  tx(ctx, m < 0.5 ? 'FEDX' : 'FEDX · Festival Uptempo Remix', lerp(232, 240, m), lerp(506, 1152, m), ssz, 500, 'rgba(255,255,255,0.62)');
  // scrubber + controls
  const pa = clamp((m - 0.55) * 2.4);
  if (pa > 0) {
    ctx.save(); ctx.globalAlpha *= pa;
    const el = 105.6 + t, total = 167.2, fr = el / total;
    rrect(ctx, 240, 1206, 600, 12, 6); ctx.fillStyle = 'rgba(255,255,255,0.22)'; ctx.fill();
    rrect(ctx, 240, 1206, 600 * fr, 12, 6); ctx.fillStyle = '#fff'; ctx.fill();
    const mmss = (x) => `${Math.floor(x / 60)}:${String(Math.floor(x % 60)).padStart(2, '0')}`;
    tx(ctx, mmss(el), 240, 1262, 30, 550, 'rgba(255,255,255,0.55)');
    tx(ctx, `-${mmss(total - el)}`, 840, 1262, 30, 550, 'rgba(255,255,255,0.55)', 'right');
    ctx.fillStyle = '#fff';
    const tri = (x, y, s, d) => { ctx.beginPath(); ctx.moveTo(x, y - s / 2); ctx.lineTo(x + d * s * 0.8, y); ctx.lineTo(x, y + s / 2); ctx.closePath(); ctx.fill(); };
    tri(330, 1366, 46, -1); tri(372, 1366, 46, -1);
    tri(708, 1366, 46, 1); tri(750, 1366, 46, 1);
    const pz = 1 + 0.08 * kick(t, 0.1);
    rrect(ctx, 540 - 26 * pz, 1366 - 36 * pz, 18 * pz, 72 * pz, 5); ctx.fill();
    rrect(ctx, 540 + 8 * pz, 1366 - 36 * pz, 18 * pz, 72 * pz, 5); ctx.fill();
    ctx.restore();
  }
  ctx.restore();
}

// ------------------------------------------------------------------ hits (visual accents on the grid)
const HITS = [
  [2.17, 'first word, Siri', 'tick'], [16, 'text into the island, field drops', 'whoosh', { len: 0.4 }],
  [32, 'DROP: weather, 92 -> 200', 'impact'], [48, 'card swipe: air quality', 'whoosh', { len: 0.3 }],
  [64, 'whip to maps', 'whoosh', { len: 0.4 }], [73.2, 'turn 1', 'tick'], [77.2, 'turn 2', 'tick'],
  [85.1, 'turn 3', 'tick'], [89.1, 'turn 4', 'tick'], [96, 'RAW DROP: switcher + chop', 'impact'],
  ...ADV.map((b) => [b, 'card slam', 'thud']), [104, 'ad-lib Ei', 'pop'], [120, 'ad-lib Waa', 'pop'],
  [126, 'stutter', 'tick'], [136, 'ad-lib Ei', 'pop'], [152, 'ad-lib Waa', 'pop'], [158, 'stutter', 'tick'],
  [160, 'outro lyrics view', 'whoosh'], [176.5, 'art -> player', 'whoosh'], [192, 'final hit', 'impact'],
];

// ------------------------------------------------------------------ film
M.film({
  fonts: [font(100, 800, DISPLAY), font(40, 500, UI), font(100, 200, DISPLAY), font(40, 900, DISPLAY)],
  hits: HITS,
  samples: (t) => (t > 28.6 && t < 48.2 ? 8 : 10),
  async init() {
    [LYR, AUD] = await Promise.all([fetch('lyrics.json').then((r) => r.json()), fetch('audio_data.json').then((r) => r.json())]);
    KICKS = LYR.kicks.slice().sort((a, b) => a - b);
    LINES = LYR.lines.map((l) => ({ ...l, words: l.words.map((w) => ({ ...w, w: w.w.replace(/'/g, '’') })) }));
    CHOPS = LINES.filter((l) => l.kind === 'chop');
    ADLIBS = LINES.filter((l) => l.kind === 'adlib');
    STUTTERS = LINES.filter((l) => l.kind === 'stutter');
    const outro = LINES.find((l) => l.kind === 'outro');
    const ph = [...phrases(LINES[4]), ...phrases(LINES[5])];
    const dirs = ['right', 'left', 'right', 'left', 'arrive'];
    MAP_PH = ph.map((ws, i) => ({ words: ws, dir: dirs[i], turnS: RS[i + 1], a: ws[0].t0 - 0.3 }));
    OUT_LINES = [...phrases(LINES[5]).map((ws) => ({ words: ws, dimOnly: true })), ...phrases(outro).map((ws) => ({ words: ws }))];
    MAPD = buildMap();
    GLOW = document.createElement('canvas'); GLOW.width = 216; GLOW.height = 384;
    GLOW2 = document.createElement('canvas'); GLOW2.width = 216; GLOW2.height = 384;
    NOISE = document.createElement('canvas'); NOISE.width = NOISE.height = 256;
    const nc = NOISE.getContext('2d'), id = nc.createImageData(256, 256), rnd = mulberry32(99);
    for (let i = 0; i < id.data.length; i += 4) { const v = Math.floor(rnd() * 255); id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; }
    nc.putImageData(id, 0, 0);
  },
  draw(ctx, u, t) {
    if (u < 16) sceneSiri(ctx, t, t);
    else if (u < 17.3) { sceneSafari(ctx, t, t); sceneSiri(ctx, t, t, prog(u, 16, 17.3)); }
    else if (u < 32) sceneSafari(ctx, t, t);
    else if (u < 63.25) sceneWeather(ctx, t, t);
    else if (u < 64.35) {
      const p = E.inOutCubic(prog(u, 63.25, 64.35));
      ctx.save(); ctx.translate(0, -H * p); sceneWeather(ctx, t, t); ctx.restore();
      ctx.save(); ctx.translate(0, H * (1 - p)); sceneMaps(ctx, t, t); ctx.restore();
    } else if (u < 95.2) sceneMaps(ctx, t, t);
    else if (u < 159.5) sceneSwitcher(ctx, t);
    else if (u < 160.4) { sceneOutro(ctx, t); sceneSwitcherOver(ctx, t); }
    else sceneOutro(ctx, t);
    statusBar(ctx);
    drawDI(ctx, t);
    for (const T of [9.6, 28.8]) if (t >= T && t < T + 0.5) { ctx.fillStyle = `rgba(255,255,255,${0.45 * Math.exp(-(t - T) / 0.07)})`; ctx.fillRect(0, 0, W, H); }
  },
  post(ctx, u, t) {
    const f = Math.floor(t * 60);
    ctx.save(); ctx.globalAlpha = 0.05; ctx.globalCompositeOperation = 'overlay';
    ctx.translate(-((f * 73) % 256), -((f * 151) % 256));
    ctx.fillStyle = ctx.createPattern(NOISE, 'repeat'); ctx.fillRect(0, 0, W + 256, H + 256);
    ctx.restore();
  },
});

