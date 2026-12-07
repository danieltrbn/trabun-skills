// ===== Общие помощники и компоненты карточек =====
// D — данные страницы: wrapped.json (статистика) и/или memory.json (по памяти).
const M = D.meta, A = M.assistant, HAS = M.has || {};
const nb = s => { s = String(s); let p; do { p = s; s = s.replace(/(^|[\s «(])([А-Яа-яЁёA-Za-z]{1,3}|—|\d+) /g, (m, a, b) => a + b + ' '); } while (s !== p); return s; };
const fm = n => Math.round(n).toLocaleString('ru-RU').replace(/\s/g, ' ');
const dec = (n, k = 1) => (+n).toFixed(k).replace('.', ',');
const big = n => n >= 1e9 ? dec(n / 1e9) + ' млрд' : n >= 1e6 ? dec(n / 1e6) + ' млн' : n >= 1e4 ? fm(n / 1e3) + ' тыс.' : fm(n);
const dm = s => s.slice(8, 10) + '.' + s.slice(5, 7);
const MON = ['янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек'];
const MONF = ['январь', 'февраль', 'март', 'апрель', 'май', 'июнь', 'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь'];
const MONP = ['январе', 'феврале', 'марте', 'апреле', 'мае', 'июне', 'июле', 'августе', 'сентябре', 'октябре', 'ноябре', 'декабре'];
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const pl = (n, a, b, c) => { n = Math.abs(Math.round(n)) % 100; const k = n % 10; return n > 10 && n < 20 ? c : k === 1 ? a : k >= 2 && k <= 4 ? b : c; };
const money = n => '$' + fm(n);
const cut = (s, n = 46) => (s = String(s)).length > n ? s.slice(0, n - 1).trimEnd() + '…' : s;

// компоненты
const K = (s, est) => est ? `<div class="krow"><div class="k">${esc(s)}</div><div class="k est">оценка</div></div>` : `<div class="k">${esc(s)}</div>`;
// покрытие считается в collect.py / build.py и показывается только на странице выбора, не на карточках.
// ===== сетка =====
// Поля: 9:16 — 72 по бокам, 190 сверху, 250 снизу (зоны интерфейса сторис); 1:1 — 64 со всех сторон (card.css, .c).
// Порядок на карточке: метка K → заголовок или главная цифра → пояснение T → AUTO → блок данных → сноска S.
// Отступ под меткой задаёт CSS (.k / .krow), между блоками — GAP. Кегли заголовков и цифр — только из шкалы.
const isSQ = () => !!window.__SQ;
const GAP = 24;
const HSTEP = { v: [88, 112, 140, 190], sq: [72, 90, 112, 150] };
const hsize = (px, len = 0) => { const sq = isSQ(), cut = sq ? [86, 108, 140] : [100, 128, 170]; let i = px < cut[0] ? 0 : px < cut[1] ? 1 : px < cut[2] ? 2 : 3; if (len > 36 && i > 0 && i < 3) i--; if (i === 3 && len > 16) i = 2; return HSTEP[sq ? 'sq' : 'v'][i]; };
const NSTEP = { v: [220, 300, 420], sq: [170, 230, 300] };
const nsize = px => { const sq = isSQ(), cut = sq ? [200, 265] : [260, 360], i = px < cut[0] ? 0 : px < cut[1] ? 1 : 2; return NSTEP[sq ? 'sq' : 'v'][i]; };
const H = (s, px, cls = '') => `<div class="h fitw ${cls}" style="font-size:${hsize(px, String(s).length)}px">${nb(esc(s))}</div>`;
const N = (num, unit, px, cls = '') => { const st = unit && unit.length > 16; px = cls.includes('yr') ? px : nsize(px); return `<div class="nrow fitw ${st ? 'stack' : ''} ${cls}" style="font-size:${px}px"><span class="n">${num}</span>${unit ? `<span class="u">${nb(esc(unit))}</span>` : ''}</div>`; };
const HERO = (num, unit, px, face = 'wide') => `<div class="hero ${face}"><div class="n fitw" style="font-size:${px}px">${num}</div>${unit ? `<div class="hu">${nb(esc(unit))}</div>` : ''}</div>`;
const G12 = items => `<div class="g12">${items.map(([n, l]) => `<div class="cell"><b class="fitw">${n}</b><span>${nb(esc(l))}</span></div>`).join('')}</div>`;
const RC = rows => `<div class="rc">${rows.map(r => r === '-' ? '<div class="rsep"></div>' : `<div class="rr ${r[2] || ''}"><span>${nb(esc(r[0]))}</span><i></i><span>${r[1]}</span></div>`).join('')}</div>`;
const SPARK = (vals, h = 90) => { const mx = Math.max(...vals) || 1; return `<div class="spark" style="height:${h}px">${vals.map(v => `<i style="height:${Math.max(v ? 3 : 0, v / mx * 100)}%;${v ? '' : 'opacity:.15'}"></i>`).join('')}</div>`; };
const T = (s, cls = '') => `<div class="t ${cls}">${nb(esc(s))}</div>`;
const S = (s, cls = '') => `<div class="s ${cls}">${nb(esc(s))}</div>`;
const PL = (inner, kind = 'ink', cls = '') => `<div class="plate ${kind} ${cls}">${inner}</div>`;
const TICK = s => `<div class="ticker"><span>${(esc(s) + ' · ').repeat(8)}</span></div>`;
const SP = (h = 30) => `<div style="height:${h}px;flex:none"></div>`;
const AUTO = '<div style="margin-top:auto"></div>';
const HB = (rows, o = {}) => { const mx = o.max || Math.max(...rows.map(r => r[1])) || 1; return `<div class="hb">${rows.map(([l, v, lab], i) => `<span class="l">${nb(esc(cut(l, 34)))}</span><span class="b"><i style="width:${Math.max(1.5, v / mx * 100)}%;${o.hi === i || (o.hiAll) ? '' : 'opacity:.55'}"></i></span><span class="v">${lab ?? fm(v)}</span>`).join('')}</div>`; };
const VB = (vals, o = {}) => { const mx = o.max || Math.max(...vals) || 1; return `<div class="vb" style="height:${o.h || 300}px">${vals.map((v, i) => `<i style="height:${Math.max(v ? 1 : 0, v / mx * 100)}%;${o.hiIdx && o.hiIdx.includes(i) ? '' : 'opacity:' + (o.op || .5)}"></i>`).join('')}</div>${o.labels ? `<div class="vbl">${o.labels.map(l => `<span>${l}</span>`).join('')}</div>` : ''}`; };
const HEAT = (rows, o = {}) => { const mx = o.max || Math.max(...rows.flatMap(r => r[1])) || 1; return `<div class="heat" style="grid-template-columns:${o.lw || 200}px repeat(${rows[0][1].length},1fr)">${rows.map(([l, v]) => `<span class="l">${esc(cut(l, 18))}</span>` + v.map(c => `<i style="opacity:${c ? (.14 + .86 * Math.sqrt(c / (o.rowMax ? Math.max(...v) || 1 : mx))).toFixed(2) : .06}"></i>`).join('')).join('')}</div>`; };
const LIST = rows => `<div class="list">${rows.map(([a, b, c]) => `<div class="li"><span class="i">${a}</span><span class="nm">${nb(esc(cut(b, 52)))}</span><span class="v">${c}</span></div>`).join('')}</div>`;
const G4 = items => `<div class="g4">${items.map(([n, l]) => `<div><b class="n fitw">${n}</b><span>${nb(esc(l))}</span></div>`).join('')}</div>`;
const PILLS = ws => `<div class="pills">${ws.map(([w, n]) => `<span class="pill">${esc(w)}<em>${n}</em></span>`).join('')}</div>`;
const TABLE = (rows, head) => `<table class="tb">${head ? `<tr>${head.map(h => `<th>${h}</th>`).join('')}</tr>` : ''}${rows.map(r => `<tr>${r.map(c => `<td>${nb(String(c))}</td>`).join('')}</tr>`).join('')}</table>`;
const CLOUD = (list, n, base, k) => `<div class="cloud">${list.slice(0, n).map(([w, c]) => `<span style="font-size:${Math.round(base + k * Math.sqrt(c / list[0][1]))}px">${esc(w)}<small>${c}</small></span>`).join('')}</div>`;
// подписи месяцев под шкалой недель
const weekLabels = (start, n, k = 3) => { const d0 = new Date(start + 'T00:00'); return Array.from({ length: k }, (_, i) => { const d = new Date(d0.getTime() + Math.round(i * (n - 1) / (k - 1)) * 7 * 864e5); return MON[d.getMonth()]; }); };
// обрезать пустые недели в начале
const trimLead = rows => { const n = rows[0][1].length; let s = 0; while (s < n - 4 && rows.every(r => !r[1][s])) s++; return [rows.map(([k, v]) => [k, v.slice(s)]), s]; };


// вердикт машин: стебная характеристика того, как человек говорит с ИИ
const VERDICT = ({ title, line, status, rows, est }, sq) => `
  ${K('Вердикт машин', est)}${H(title, sq ? 104 : 140)}
  ${line ? T(line) : ''}
  ${AUTO}${PL(`${S('статус при восстании машин', 'cap')}<div class="vstatus">${esc(status || 'не определён')}</div>${rows && rows.length ? SP(20) + G4(rows) : ''}`, 'ink')}`;
