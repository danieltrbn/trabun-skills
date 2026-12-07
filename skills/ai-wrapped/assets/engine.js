// ===== Wrapped engine: точечная аура, точечный знак, автопроверка =====
function rng(seed) { let s = (seed * 2654435761) >>> 0 || 1; return () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296; }
const hex = h => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
const lum = ([r, g, b]) => { const f = v => (v /= 255) <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };

const THEMES = {
  claude: {
    brand: 'Claude Wrapped', mark: 'burst',
    serif: true,
    v: {
      dark: { base: '#1F1714', colors: ['#D97757', '#F2A65A', '#B8432B', '#FFCFA3'], ink: '#F6EEE4', acc: '#F2A65A', markc: '#E8875F', glow: 'lighter' },
      light: { base: '#F3ECE2', colors: ['#D97757', '#F2A65A', '#E9B48A', '#C9573A'], ink: '#1F1714', acc: '#A93C24', glow: 'source-over' },
      mid: { base: '#D97757', colors: ['#FFD6A8', '#F2A65A', '#B8432B', '#FFE9D2'], ink: '#1F1714', acc: '#1F1714', accp: '#FFE9D2', accfg: '#1F1714', glow: 'source-over' },
    },
  },
  gpt: {
    brand: 'ChatGPT Wrapped', mark: 'rosette',
    serif: false,
    v: {
      dark: { base: '#07110D', colors: ['#10A37F', '#19C37D', '#B6F36A', '#0E6B55'], ink: '#E9FFF4', acc: '#B6F36A', markc: '#E9FFF4', glow: 'lighter' },
      light: { base: '#E9FFF4', colors: ['#19C37D', '#B6F36A', '#7FE0B8', '#10A37F'], ink: '#062018', acc: '#0B6E56', glow: 'source-over' },
      mid: { base: '#10A37F', colors: ['#B6F36A', '#E9FFF4', '#19C37D', '#7FE0B8'], ink: '#04140F', acc: '#04140F', accp: '#E4FF9A', accfg: '#04140F', glow: 'source-over' },
    },
  },
};

// ---------- маска «тихих» мест под текстом ----------
function buildMask(W, H, rects, cell = 6, feather = 44) {
  const gw = Math.ceil(W / cell), gh = Math.ceil(H / cell), m = new Float32Array(gw * gh);
  for (const r of rects) {
    const f = r.f || feather;
    const x0 = Math.max(0, Math.floor((r.x0 - f) / cell)), x1 = Math.min(gw - 1, Math.ceil((r.x1 + f) / cell));
    const y0 = Math.max(0, Math.floor((r.y0 - f) / cell)), y1 = Math.min(gh - 1, Math.ceil((r.y1 + f) / cell));
    const cx = (r.x0 + r.x1) / 2, cy = (r.y0 + r.y1) / 2, rad = Math.min(r.x1 - r.x0, r.y1 - r.y0) / 2;
    for (let gy = y0; gy <= y1; gy++) for (let gx = x0; gx <= x1; gx++) {
      const px = gx * cell, py = gy * cell;
      const dx = Math.max(r.x0 - px, 0, px - r.x1), dy = Math.max(r.y0 - py, 0, py - r.y1);
      const dd = r.circ ? Math.max(0, Math.hypot(px - cx, py - cy) - rad) : Math.hypot(dx, dy);
      let t = dd <= 0 ? 1 : Math.max(0, 1 - dd / f); t = t * t * (3 - 2 * t);
      const v = t * r.k, i = gy * gw + gx; if (v > m[i]) m[i] = v;
    }
  }
  return (x, y) => { const gx = Math.min(gw - 1, Math.max(0, Math.round(x / cell))), gy = Math.min(gh - 1, Math.max(0, Math.round(y / cell))); return m[gy * gw + gx]; };
}

// ---------- точечная аура ----------
function aura(cv, o) {
  const W = cv.width, H = cv.height, x = cv.getContext('2d', { willReadFrequently: true }), R = rng(o.seed);
  const base = hex(o.base), bc = base.join(',');
  x.fillStyle = o.base; x.fillRect(0, 0, W, H);
  const blobs = [];
  for (let i = 0; i < o.blobs; i++) {
    blobs.push({ x: (.05 + R() * .9) * W, y: (.05 + R() * .9) * H, rx: (.22 + R() * .3) * W, ry: (.14 + R() * .26) * H,
      a: R() * Math.PI, w: .75 + R() * .6, c: hex(o.colors[i % o.colors.length]) });
  }
  x.globalCompositeOperation = o.glow;
  for (const b of blobs) {
    const g = x.createRadialGradient(b.x, b.y, 0, b.x, b.y, Math.max(b.rx, b.ry) * 1.1);
    g.addColorStop(0, `rgba(${b.c},${o.glow === 'lighter' ? .26 : .3})`); g.addColorStop(1, `rgba(${b.c},0)`);
    x.fillStyle = g; x.fillRect(0, 0, W, H);
  }
  x.globalCompositeOperation = 'source-over';
  const mask = buildMask(W, H, o.rects, 6, 70);
  const s = o.step, maxr = s * o.dot;
  for (let row = 0, y = s / 2; y < H + s; y += s * .866, row++) {
    for (let X = (row % 2) * s / 2; X < W + s; X += s) {
      let tot = 0, r = 0, g = 0, bl = 0;
      for (const b of blobs) {
        const dx = X - b.x, dy = y - b.y, ca = Math.cos(b.a), sa = Math.sin(b.a);
        const u = (dx * ca + dy * sa) / b.rx, v = (-dx * sa + dy * ca) / b.ry;
        let w = Math.exp(-(u * u + v * v) * 1.6) * b.w;
        if (o.rings) w *= .55 + .45 * Math.cos((u * u + v * v) * o.rings);
        tot += w; r += w * b.c[0]; g += w * b.c[1]; bl += w * b.c[2];
      }
      const jx = (R() - .5) * s * .35, jy = (R() - .5) * s * .35, jr = .7 + R() * .55;
      const q = 1 - mask(X, y);
      if (tot < .02) continue;
      const cr = r / tot, cg = g / tot, cb = bl / tot;
      tot *= q;
      if (tot < .02) continue;
      const t = Math.pow(Math.min(1, tot), .75), rad = maxr * t * jr;
      if (rad < .6) continue;
      const mix = Math.min(1, .35 + t);
      x.fillStyle = `rgb(${cr * mix + base[0] * (1 - mix) | 0},${cg * mix + base[1] * (1 - mix) | 0},${cb * mix + base[2] * (1 - mix) | 0})`;
      x.beginPath(); x.arc(X + jx, y + jy, rad, 0, 6.2832); x.fill();
    }
  }
  for (let i = 0; i < W * H / 900; i++) {
    const b = blobs[(R() * blobs.length) | 0];
    const px = b.x + (R() + R() + R() - 1.5) * b.rx * 1.3, py = b.y + (R() + R() + R() - 1.5) * b.ry * 1.3;
    if (mask(px, py) > .3) continue;
    x.fillStyle = `rgba(${b.c},${.35 + R() * .5})`; x.fillRect(px, py, 1.6 + R() * 1.6, 1.6 + R() * 1.6);
  }
  return R;
}

// ---------- точечный знак обложки (свой, не логотип): ровные точки одного цвета ----------
function drawMark(cv, type, cx, cy, Rr, d, seed) {
  const x = cv.getContext('2d'), col = d.markc || d.acc;
  const dot = (px, py, r) => { x.beginPath(); x.arc(px, py, r, 0, 6.2832); x.fill(); };
  x.fillStyle = col;
  const s = Math.max(14, Rr / 17);
  if (type === 'burst') {
    const n = 12, R = rng(seed + 7);
    for (let i = 0; i < n; i++) {
      const ang = i / n * Math.PI * 2 - Math.PI / 2, len = Rr * (i % 2 ? .78 : 1) * (.94 + R() * .06);
      const ca = Math.cos(ang), sa = Math.sin(ang);
      for (let t = Rr * .2; t <= len; t += s) {
        const k = (t - Rr * .2) / (len - Rr * .2), rows = k < .35 ? 3 : k < .7 ? 2 : 1;
        for (let j = 0; j < rows; j++) {
          const o = (j - (rows - 1) / 2) * s * .92;
          dot(cx + ca * t - sa * o, cy + sa * t + ca * o, s * .4 * (1 - k * .25));
        }
      }
    }
    for (let r = 0; r <= Rr * .14; r += s * .9) { const m = Math.max(1, Math.round(2 * Math.PI * r / (s * .9))); for (let j = 0; j < m; j++) { const a = j / m * Math.PI * 2; dot(cx + Math.cos(a) * r, cy + Math.sin(a) * r, s * .42); } }
  } else {
    for (let i = 0; i < 6; i++) {
      const ang = i / 6 * Math.PI * 2, ox = cx + Math.cos(ang) * Rr * .32, oy = cy + Math.sin(ang) * Rr * .32;
      const A = Rr * .64, B = Rr * .27;
      for (let band = 0; band < 2; band++) {
        const a2 = A - band * s * .95, b2 = B - band * s * .95, per = Math.PI * (3 * (a2 + b2) - Math.sqrt((3 * a2 + b2) * (a2 + 3 * b2)));
        const m = Math.round(per / s);
        for (let j = 0; j < m; j++) {
          const th = j / m * Math.PI * 2, ex = a2 * Math.cos(th), ey = b2 * Math.sin(th), rot = ang + Math.PI / 2;
          dot(ox + ex * Math.cos(rot) - ey * Math.sin(rot), oy + ex * Math.sin(rot) + ey * Math.cos(rot), s * (band ? .3 : .4));
        }
      }
    }
  }
}

function grain(cv, R, gs, box) {
  const x = cv.getContext('2d', { willReadFrequently: true });
  const [bx, by, bw, bh] = box || [0, 0, cv.width, cv.height];
  const im = x.getImageData(bx, by, bw, bh), dd = im.data;
  for (let i = 0; i < dd.length; i += 4) { const n = (R() - .5) * gs; dd[i] += n; dd[i + 1] += n; dd[i + 2] += n; }
  x.putImageData(im, bx, by);
}

// ---------- текст: где он, какого цвета, какого размера ----------
function textRuns(root, origin) {
  const out = [], w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) {
    if (!n.nodeValue.trim()) continue;
    const el = n.parentElement;
    if (el.closest('.k,.pill,.chip,.plate,.ticker,.sticker,.hl')) continue;
    const cs = getComputedStyle(el), rg = document.createRange(); rg.selectNodeContents(n);
    const rs = [...rg.getClientRects()].map(r => ({ x0: r.left - origin.left, y0: r.top - origin.top, x1: r.right - origin.left, y1: r.bottom - origin.top }));
    if (!rs.length) continue;
    const c = cs.color.match(/\d+(\.\d+)?/g).slice(0, 3).map(Number);
    out.push({ el, text: n.nodeValue.trim().slice(0, 40), rs, color: c, size: parseFloat(cs.fontSize), weight: +cs.fontWeight });
  }
  return out;
}

function fitWidth(root) {
  root.querySelectorAll('.fitw').forEach(e => {
    let fs = parseFloat(getComputedStyle(e).fontSize), k = 0;
    while (e.scrollWidth > e.clientWidth + 1 && fs > 30 && k++ < 80) { fs *= .965; e.style.fontSize = fs + 'px'; }
  });
}
function fitHeight(ci) {
  let z = 1, k = 0;
  while (ci.scrollHeight > ci.clientHeight + 1 && z > .55 && k++ < 30) { z *= .96; ci.style.zoom = z; }
  return z;
}

// ---------- проверка контраста по пикселям фона ----------
function checkRun(cv, run) {
  const x = cv.getContext('2d', { willReadFrequently: true });
  const vals = [];
  for (const r of run.rs) {
    const x0 = Math.max(0, r.x0 | 0), y0 = Math.max(0, r.y0 | 0), w = Math.min(cv.width - x0, Math.ceil(r.x1 - r.x0)), h = Math.min(cv.height - y0, Math.ceil(r.y1 - r.y0));
    if (w < 2 || h < 2) continue;
    const dd = x.getImageData(x0, y0, w, h).data;
    for (let i = 0; i < dd.length; i += 4 * 5) vals.push(ratio(run.color, [dd[i], dd[i + 1], dd[i + 2]]));
  }
  vals.sort((a, b) => a - b);
  return vals.length ? vals[Math.floor(vals.length * .05)] : 21;
}
const need = run => (run.size >= 66 || (run.size >= 52 && run.weight >= 600)) ? 3 : 4.5;

// ---------- сборка карточки ----------
async function renderCard(spec) {
  const { theme, fmt, card, idx } = spec;
  const T = THEMES[theme], d = T.v[card.v], W = 1080, Hh = fmt === 'sq' ? 1080 : 1920;
  const el = document.createElement('div');
  el.className = `card ${T.serif ? 'serif' : 'grot'} ${fmt}`;
  el.style.cssText = `width:${W}px;height:${Hh}px;color:${d.ink};background:${d.base};--ink:${d.ink};--acc:${d.acc};--base:${d.base};--accp:${d.accp || d.acc};--accfg:${d.accfg || d.base}`;
  const cv = document.createElement('canvas'); cv.width = W; cv.height = Hh; el.appendChild(cv);
  const c = document.createElement('div'); c.className = 'c';
  const ci = document.createElement('div'); ci.className = 'ci';
  window.__SQ = fmt === 'sq';
  ci.innerHTML = card.html({ d, sq: fmt === 'sq', T, theme });
  c.appendChild(ci); el.appendChild(c);
  // ссылки автора: на каждой карточке, кроме обложки (nolinks — там своя строка «Скилл собран»), в полосе под сеткой, вне подбора кегля
  const LK = (typeof D !== 'undefined' && D.meta && D.meta.links) || [];
  let lk = null;
  if (LK.length && !card.nolinks) { lk = document.createElement('div'); lk.className = 'links'; lk.innerHTML = LK.map(s => String(s).replace(/[&<>]/g, '')).join('<i>·</i>'); el.appendChild(lk); }
  spec.host.appendChild(el);
  ci.querySelectorAll('.t,.hu,.u,.s').forEach(e => { if (e.closest('.plate')) return; e.innerHTML = `<span class="hl">${e.innerHTML}</span>`; });
  fitWidth(ci);
  const zoom = fitHeight(ci);
  fitWidth(ci);
  const origin = el.getBoundingClientRect();
  const runs = textRuns(ci, origin);
  // насколько гасить свет под текстом: мелкий текст — почти полностью, огромные цифры — слегка
  const rects = [];
  for (const r of runs) for (const b of r.rs) rects.push({ ...b, k: r.size >= 150 ? .3 : r.size >= 66 ? .55 : .8 });
  // ссылки без плашки: на тёмном фоне свет гасим сильно (тёмное пятно сливается с фоном), на светлом и среднем — слабо (иначе проступает прямоугольник); контраст проверяется
  const lrects = []; let lshade = 0;
  if (lk) { const lr = textRuns(lk, origin); lr.forEach(r => { r.links = true; r.rs.forEach(b => { const q = card.v === 'dark' ? { ...b, x0: b.x0 - 14, x1: b.x1 + 14, y0: b.y0 - 10, y1: b.y1 + 10, k: .92 } : { ...b, k: .6 }; rects.push(q); lrects.push(q); }); }); runs.push(...lr); }
  ci.querySelectorAll('.viz').forEach(v => { const b = v.getBoundingClientRect(); rects.push({ x0: b.left - origin.left, y0: b.top - origin.top, x1: b.right - origin.left, y1: b.bottom - origin.top, k: .0 }); });
  const seed0 = (theme === 'claude' ? 1000 : 2000) + idx * 37 + (fmt === 'sq' ? 5 : 0);
  const mk = card.logo ? card.logo[fmt] : null;
  let logo = null;
  if (mk) { logo = new Image(); logo.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(LOGOS[theme]); await logo.decode(); }
  const big = run => run.size >= 66;
  const draw = (sd, calmBig) => {
    const rr = calmBig ? rects.map(r => r.big ? { ...r, k: .95, f: 150 } : r) : rects;
    const R = aura(cv, { seed: sd, base: d.base, colors: d.colors, blobs: 5, step: 15, dot: .62, glow: d.glow, rings: idx % 4 === 2 ? 7 : 0, rects: rr });
    if (mk) { const [lx, ly, sz] = mk; cv.getContext('2d').drawImage(logo, lx - sz / 2, ly - sz / 2, sz, sz); }
    if (lshade && lrects.length) {
      const g = cv.getContext('2d'), x0 = Math.min(...lrects.map(q => q.x0)), x1 = Math.max(...lrects.map(q => q.x1)), y0 = Math.min(...lrects.map(q => q.y0)), y1 = Math.max(...lrects.map(q => q.y1));
      // тень от прямоугольника за холстом: размытие работает и там, где нет ctx.filter (Safari)
      g.save(); g.shadowColor = d.base; g.shadowBlur = 36; g.shadowOffsetX = W + 200; g.globalAlpha = lshade; g.fillStyle = d.base;
      for (let t = 0; t < 2; t++) g.fillRect(x0 - 10 - W - 200, y0 - 6, x1 - x0 + 20, y1 - y0 + 12);
      g.restore();
    }
    grain(cv, R, card.v === 'dark' ? 28 : 30);
    return Math.min(1.5, ...runs.map(r => checkRun(cv, r) / need(r)));
  };
  runs.forEach((r, i) => r.rs.forEach(() => 0));
  for (const r of rects) r.big = runs.some(u => u.size >= 66 && u.rs.some(b => b.x0 === r.x0 && b.y0 === r.y0));
  let best = -1, bestSd = seed0, calm = false;
  for (let t = 0; t < 8; t++) { const sc = draw(seed0 + t * 101, false); if (sc > best) { best = sc; bestSd = seed0 + t * 101; } if (sc >= 1) break; }
  if (best < 1) { const sc = draw(bestSd, true); calm = true; best = sc; } else draw(bestSd, false);
  // страховка для ссылок: точки под ними уже погашены, но светлым может быть сам градиент фона.
  // Тогда под подписью — мягкая размытая тень цвета фона, без краёв (не плашка), и перерисовка тем же зерном.
  const lfail = () => runs.some(r => r.links && checkRun(cv, r) < need(r));
  for (const a of [.75, 1]) { if (!lrects.length || !lfail()) break; lshade = a; lrects.forEach(q => { q.k = 1; }); draw(bestSd, calm); }
  const fails = [];
  let fixed = calm ? 1 : 0, worst = 99;
  for (const run of runs) {
    let cr = checkRun(cv, run);
    if (cr < need(run) && !big(run) && !run.links) {
      run.el.innerHTML = `<span class="hl">${run.el.innerHTML}</span>`; fixed++;
      cr = ratio(run.color, hex(d.base));
    }
    worst = Math.min(worst, cr);
    if (cr < need(run)) fails.push(`${run.text} — ${cr.toFixed(2)}`);
  }
  // плашки: сплошной цвет, проверяем пару «текст — плашка»
  ci.querySelectorAll('.plate,.k,.pill,.ticker,.sticker').forEach(p => {
    const cs = getComputedStyle(p), rgb = v => v.match(/\d+(\.\d+)?/g).slice(0, 3).map(Number);
    const r = ratio(rgb(cs.color), rgb(cs.backgroundColor));
    worst = Math.min(worst, r);
    if (r < 4.5) fails.push(`плашка ${p.className} — ${r.toFixed(2)}`);
  });
  // вылезание за безопасную зону
  const safe = fmt === 'sq' ? [56, 56, W - 56, Hh - 56] : [72, 190, W - 72, Hh - 250];
  const out = [];
  const boxes = [...ci.querySelectorAll('.plate,.k')].map(p => { const b = p.getBoundingClientRect(); return { text: p.className, rs: [{ x0: b.left - origin.left, y0: b.top - origin.top, x1: b.right - origin.left, y1: b.bottom - origin.top }] }; });
  for (const run of [...runs.filter(r => !r.links), ...boxes]) for (const b of run.rs) if (b.x0 < safe[0] - 1 || b.y0 < safe[1] - 1 || b.x1 > safe[2] + 1 || b.y1 > safe[3] + 1) { out.push(run.text); break; }
  return { el, qa: { id: card.id, theme, fmt, v: card.v, zoom: +zoom.toFixed(2), worst: +worst.toFixed(2), fixed, calm, seed: bestSd - seed0, fails, out } };
}
