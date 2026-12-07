// ===== Карточки статистики (Full Data Mode) =====
// Каждая карточка: id, v (фон dark/light/mid), ok() — есть ли под неё данные, html({ sq, T }).
// Работает, когда в D есть статистика от scripts/collect.py; помощники — в kit.js.
const STATS_CARDS = !D.period ? [] : (() => {
// данные
const P0 = D.period[0], P1 = D.period[1], PER = `${dm(P0)} — ${dm(P1)}.${P1.slice(0, 4)}`;
const tok = D.tokens || { inp: 0, out: 0, cr: 0, cw: 0 }, tokAll = tok.inp + tok.out + tok.cr + tok.cw;
const tokN = n => n >= 1e9 ? [dec(n / 1e9), 'млрд токенов'] : n >= 1e6 ? [dec(n / 1e6), 'млн токенов'] : [fm(n), 'токенов'];
const peakDay = HAS.cost ? Object.entries(D.daycost).sort((a, b) => b[1] - a[1])[0] : null;
const peakMsgDay = Object.entries(D.days).sort((a, b) => b[1] - a[1])[0];
const R = D.rec, W = D.words_tone, P = D.projects, CNT = HAS.cost ? 'cost' : 'prompts';
const pval = p => HAS.cost ? money(p.cost) : fm(p.prompts);
const AGN = { 'general-purpose': 'общий', general: 'общий', Explore: 'поиск по коду', Plan: 'план', fork: 'копия чата', subagent: 'помощник', claude: 'claude' };
const hrs = HAS.cost ? D.hours.cost : D.hours.msgs, hPeak = hrs.indexOf(Math.max(...hrs));
const WD = ['пн', 'вт', 'ср', 'чт', 'пт', 'сб', 'вс'];
const WDF = ['в понедельник', 'во вторник', 'в среду', 'в четверг', 'в пятницу', 'в субботу', 'в воскресенье'];
const wdh = WD.map((_, w) => Array.from({ length: 24 }, (_, h) => D.wdhour[`${w}-${h}`] || 0));
const wdPeak = (() => { let b = [0, 0, 0]; wdh.forEach((r, w) => r.forEach((v, h) => { if (v > b[2]) b = [w, h, v]; })); return b; })();
const nDays = Object.keys(D.days).length;
const SRC = { 'claude-code': ['логи Claude Code', '~/.claude/projects'], codex: ['логи Codex', '~/.codex/sessions'], 'claude-web': ['выгрузка claude.ai', 'conversations.json'], 'chatgpt-web': ['выгрузка ChatGPT', 'conversations.json'] }[M.source];
const quote = s => `«${cut(s, 40)}»`;

// рекорды чатов — набираем то, что есть
const RECS = [
  R.cost && [money(R.cost.cost), `самый дорогой: ${quote(R.cost.task)}`],
  R.act && R.act.act >= 0.5 && [dec(R.act.act) + ' ч', `дольше всех в работе: ${quote(R.act.task)}`],
  R.agents && R.agents.agents > 0 && [fm(R.agents.agents), `субагентов: ${quote(R.agents.task)}`],
  R.tools && R.tools.tools > 0 && [fm(R.tools.tools), `действий: ${quote(R.tools.task)}`],
  R.prompts && [fm(R.prompts.prompts), `сообщений в одном чате: ${quote(R.prompts.task)}`],
  R.maxturn && R.maxturn.maxturn > 1 && [fm(R.maxturn.maxturn), `действий подряд без тебя: ${quote(R.maxturn.task)}`],
  R.ctx && R.ctx.ctx > 0 && [big(R.ctx.ctx), `токенов контекста: ${quote(R.ctx.task)}`],
  R.wall && R.wall.wall >= 48 && [Math.round(R.wall.wall / 24) + ' дн.', `открыт чат ${quote(R.wall.task)}`],
].filter(Boolean);

const CARDS = [
  { id: 'обложка', v: 'dark', nolinks: true, ok: () => true, logo: { v: [760, 430, 1400], sq: [870, 200, 820] }, html: ({ sq, T: th }) => `
    ${K(`${M.product} · ${dm(P0)} — ${dm(P1)}`)}${AUTO}
    <div class="h fitw" style="white-space:nowrap;font-size:${sq ? 118 : 150}px">${esc(th.brand)}</div>
    ${N(String(M.year), '', sq ? 300 : 420, 'wide yr')}${SP(sq ? 18 : 30)}
    ${S('Скилл собран t.me/danieltrbn', 'dim')}` },

  { id: 'сводка', kind: 'dense', v: 'light', ok: () => true, html: ({ sq }) => {
    const c = [[fm(D.sessions), pl(D.sessions, 'чат', 'чата', 'чатов')], [D.active_h >= 1 ? '≈' + fm(D.active_h) + ' ч' : '&lt;1 ч', 'живой работы, оценка'], [fm(D.prompts), 'твоих сообщений'],
      HAS.cost && [money(D.total), 'по ценам API'], HAS.tokens && [tokN(tokAll)[0] + ' ' + tokN(tokAll)[1].split(' ')[0], 'токенов'],
      D.subagents >= 10 && [fm(D.subagents), 'субагентов'], D.tool_calls > 0 && [big(D.tool_calls), 'действий'],
      D.lines_written + D.lines_edited > 0 && [big(D.lines_written + D.lines_edited), 'строк кода и текста'],
      D.files_created > 0 && [fm(D.files_created), 'новых файлов'], D.commits > 0 && [fm(D.commits), 'git commit'],
      D.frames > 0 && [fm(D.frames), 'страниц-артефактов'], [D.streak[0], 'дней подряд'], [nDays, 'дней с ' + A],
      [big(D.words), 'твоих слов'], [big(D.reply_words), 'слов ' + A], D.images > 0 && [fm(D.images), 'картинок и файлов']].filter(Boolean);
    const n = c.length >= 12 ? 12 : c.length >= 9 ? 9 : 6;
    return `${K(n === 12 ? 'Год в двенадцати цифрах' : n === 9 ? 'Год в девяти цифрах' : 'Год в шести цифрах')}
    ${AUTO}${PL(G12(c.slice(0, n)), 'ink', 'dense')}
    ${SP(GAP)}${S(`Всё — из источника «${SRC[0]}», ${PER}.`, 'dim')}`; } },

  { id: 'ритм', v: 'light', ok: () => true, html: ({ sq }) => `
    ${K(`${dm(P0)} — ${dm(P1)}`)}
    ${N(fm(D.sessions), pl(D.sessions, 'чат', 'чата', 'чатов'), sq ? 240 : 320)}
    ${T(`за ${nDays} ${pl(nDays, 'день', 'дня', 'дней')}. Живой работы — по оценке ${D.active_h >= 1 ? `около ${fm(D.active_h)} ${pl(D.active_h, 'часа', 'часов', 'часов')}` : 'меньше часа'}: считали промежутки между сообщениями короче пяти минут.`)}
    ${AUTO}${PL(G4([[D.streak[0], `${pl(D.streak[0], 'день', 'дня', 'дней')} подряд: ${dm(D.streak[1])}–${dm(D.streak[2])}`],
      M.source === 'claude-code' && D.sessions_all - D.sessions > 10 ? [fm(D.sessions_all - D.sessions), 'запусков без тебя — по расписанию и из других чатов'] : [fm(D.replies), `${pl(D.replies, 'ответ', 'ответа', 'ответов')} ${A}`]]), 'ink')}` },

  { id: 'акцент: дней подряд', kind: 'hero', v: 'dark', ok: () => D.streak[0] >= 5, html: ({ sq }) => `
    ${K('Без выходных')}${AUTO}
    ${HERO(D.streak[0], `${pl(D.streak[0], 'день', 'дня', 'дней')} подряд ты писал${''} ${A} — с ${dm(D.streak[1])} по ${dm(D.streak[2])}`, sq ? 520 : 760, 'wide')}
    ${AUTO}` },

  { id: 'сообщения', v: 'mid', ok: () => true, html: ({ sq }) => `
    ${K('Твои сообщения ' + A)}
    ${N(fm(D.prompts), pl(D.prompts, 'сообщение', 'сообщения', 'сообщений'), sq ? 240 : 320)}
    ${AUTO}${PL(`${S('Кто сколько написал', 'cap')}${HB([['ты', D.prompts, fm(D.prompts)], [A, D.replies, fm(D.replies)]], { hiAll: true })}${SP(GAP)}${HB([['твоих слов', D.words, big(D.words)], ['слов ' + A, D.reply_words, big(D.reply_words)]], { hiAll: true })}`, 'paper')}` },

  { id: 'токены', v: 'dark', ok: () => HAS.tokens, html: ({ sq }) => { const [n, u] = tokN(tokAll); return `
    ${K('Через модель прошло')}
    ${N(n, u, sq ? 230 : 300)}
    ${tok.cr / tokAll > .5 ? T(`${Math.round(tok.cr / tokAll * 100)}% — ${A} заново перечитывал ваш разговор из кэша на каждом ходу.`) : ''}
    ${AUTO}${PL(HB([['чтение кэша', tok.cr, big(tok.cr)], ['запись в кэш', tok.cw, big(tok.cw)], ['написал ' + A, tok.out, big(tok.out)], ['новое на входе', tok.inp, big(tok.inp)]].filter(r => r[1] > 0), { hi: 0 }), 'paper', 'mono')}`; } },

  { id: 'акцент: кэш', kind: 'hero', v: 'light', ok: () => HAS.tokens && tok.cr / tokAll >= .5, html: ({ sq }) => `
    ${K('Куда ушли токены')}${AUTO}
    ${HERO(Math.round(tok.cr / tokAll * 100) + '%', `токенов — ${A} перечитывал ваш разговор заново на каждом ходу`, sq ? 480 : 600, 'disp')}
    ${AUTO}` },

  { id: 'акцент: деньги', kind: 'hero', v: 'mid', ok: () => HAS.cost && D.total >= 1, html: ({ sq }) => `
    ${K('По ценам API')}${AUTO}
    ${HERO(money(D.total), 'столько стоили бы токены без подписки', sq ? 330 : 360, 'wide')}
    ${AUTO}` },

  { id: 'деньги', v: 'mid', ok: () => HAS.cost && Object.keys(D.daycost).length >= 5, html: ({ sq }) => `
    ${K('По ценам API')}
    ${H(`Самый дорогой день — ${dm(peakDay[0])}`, sq ? 84 : 110)}${SP(28)}
    ${N(money(peakDay[1]), 'за один день', sq ? 180 : 230, 'wide')}
    ${AUTO}${PL(`${S(`Стоимость по дням, ${MONF[+P0.slice(5, 7) - 1]} — ${MONF[+P1.slice(5, 7) - 1]}`, 'cap')}${VB(Object.values(D.daycost), { h: sq ? 190 : 400, op: .75 })}`, 'ink', 'viz')}` },

  { id: 'модели', v: 'light', ok: () => Object.keys(D.models).length >= 1 && Object.keys(D.modelmonth).length >= 1, html: ({ sq }) => {
    const MM = Object.entries(D.modelmonth), tot = o => Object.values(o).reduce((a, b) => a + b, 0), mx = Math.max(...MM.map(([, o]) => tot(o)));
    const all = {}; MM.forEach(([, o]) => Object.entries(o).forEach(([k, v]) => all[k] = (all[k] || 0) + v));
    const top = Object.entries(all).sort((a, b) => b[1] - a[1]), t1 = top[0][0], t2 = top[1] ? top[1][0] : null, sum = tot(all);
    const share = Math.round(top[0][1] / sum * 100), unit = D.model_unit === 'cost' ? 'денег' : 'ответов';
    const grp = o => { const g = [0, 0, 0]; for (const [k, v] of Object.entries(o)) g[k === t1 ? 0 : k === t2 ? 1 : 2] += v; return g; };
    const val = t => D.model_unit === 'cost' ? money(t) : fm(t);
    return `${K('Модели')}${H(share >= 70 ? `${t1} сделал почти всё` : `${t1} — главный`, sq ? 84 : 104)}
    ${T(`${share}% ${unit} — на ${t1}.${t2 ? ` Следом ${t2}.` : ''} Всего ${top.length} ${pl(top.length, 'модель', 'модели', 'моделей')}.`)}
    ${AUTO}${PL(`<div class="stk">${MM.slice(-(sq ? 6 : 12)).map(([m, o]) => { const g = grp(o), t = tot(o); return `<span class="l">${MON[+m.slice(5) - 1]}</span><span class="bar" style="width:${Math.max(2, t / mx * 100)}%">${g.map((v, j) => `<i style="flex:${v};opacity:${[1, .5, .25][j]}"></i>`).join('')}</span><span class="v">${val(t)}</span>`; }).join('')}</div><div class="leg"><span><i></i>${esc(t1)}</span>${t2 ? `<span><i style="opacity:.5"></i>${esc(t2)}</span>` : ''}${top.length > 2 ? '<span><i style="opacity:.25"></i>другие</span>' : ''}</div>`, 'ink', 'viz')}`; } },

  { id: 'субагенты', v: 'dark', ok: () => D.subagents >= 10 && D.agents.length >= 1, html: ({ sq }) => `
    ${K('Помощники ' + A)}
    ${N(fm(D.subagents), pl(D.subagents, 'субагент', 'субагента', 'субагентов'), sq ? 230 : 300)}
    ${T(`${A} раздавал им части работы.${HAS.cost && D.sub_share ? ` На них ушло ${D.sub_share}% денег.` : ''}`)}
    ${AUTO}${PL(HB(D.agents.slice(0, sq ? 4 : 6).map(([k, v]) => [AGN[k] || k, v]), { hi: 0 }), 'paper')}` },

  { id: 'время суток', v: 'light', ok: () => true, html: ({ sq }) => `
    ${K(HAS.cost ? 'Во сколько уходили деньги' : 'Во сколько ты писал' + '')}
    ${N(`${hPeak}:00`, HAS.cost ? 'самый дорогой час' : 'самый частый час', sq ? 230 : 300, 'wide')}
    ${T(D.hours.night_share <= 5 ? `Ночью почти не работаешь: с полуночи до шести — ${D.hours.night_share}% ${HAS.cost ? 'денег' : 'сообщений'}.` : `С полуночи до шести — ${D.hours.night_share}% ${HAS.cost ? 'денег' : 'сообщений'}.`)}
    ${AUTO}${PL(`${S(`${HAS.cost ? 'Деньги' : 'Сообщения'} по часам, ${M.tz}`, 'cap')}${VB(hrs, { h: sq ? 190 : 400, hiIdx: [hPeak], op: .5 })}<div class="vbl"><span>0</span><span>6</span><span>12</span><span>18</span><span>23</span></div>`, 'ink', 'viz')}` },

  { id: 'календарь', v: 'mid', ok: () => nDays >= 7, html: ({ sq }) => {
    const s0 = new Date(P0 + 'T00:00'); s0.setDate(s0.getDate() - (s0.getDay() + 6) % 7);
    const e = new Date(P1 + 'T00:00'), days = []; const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    for (let d = new Date(s0); d <= e || days.length % 7; d.setDate(d.getDate() + 1)) days.push(D.days[iso(d)] || 0);
    const mx = Math.max(...days), nW = days.length / 7, lab = weekLabels(iso(s0), nW, 3);
    return `${K('Каждый день')}${N(D.streak[0], `${pl(D.streak[0], 'день', 'дня', 'дней')} подряд ты писал ${A}`, sq ? 240 : 320)}
    ${T(`Рекорд — ${dm(peakMsgDay[0])}: ${peakMsgDay[1]} ${pl(peakMsgDay[1], 'сообщение', 'сообщения', 'сообщений')} за день.`)}
    ${AUTO}${PL(`<div class="cal">${days.map(v => `<i style="opacity:${v ? (.18 + .82 * Math.sqrt(v / mx)).toFixed(2) : .07}"></i>`).join('')}</div><div class="vbl">${lab.map(l => `<span>${l}</span>`).join('')}</div>`, 'paper', 'viz')}`; } },

  { id: 'неделя и час', v: 'dark', ok: () => D.prompts >= 30, html: ({ sq }) => `
    ${K('Когда ты пишешь')}${H(`Чаще всего — ${WDF[wdPeak[0]]} около ${wdPeak[1]}:00`, sq ? 84 : 104)}
    ${AUTO}${PL(`${HEAT(wdh.map((r, i) => [WD[i], r]), { lw: 70 })}<div class="vbl" style="padding-left:70px"><span>0</span><span>6</span><span>12</span><span>18</span><span>23</span></div>`, 'paper', 'viz')}` },

  { id: 'проекты', v: 'light', ok: () => HAS.projects, html: ({ sq }) => `
    ${K('Твой топ проектов')}${H(HAS.cost ? 'Куда ушли токены' : 'Где было больше всего разговоров', sq ? 84 : 104)}
    ${AUTO}${LIST(P.slice(0, sq ? 5 : 8).map((p, i) => [i + 1, p.name, pval(p)]))}
    ${SP(GAP)}${S(`Проект — из папки или названия чата. Всего их ${D.nproj}.`, 'dim')}` },

  { id: 'чек', kind: 'dense', v: 'mid', ok: () => HAS.cost && P.length >= 4, html: ({ sq }) => { const k = Math.min(P.length, sq ? 7 : 13), rest = D.total - P.slice(0, k).reduce((a, p) => a + p.cost, 0); return `
    ${PL(`<div class="rh"><span>${esc(M.product)} · чек года</span><span>${dm(P0)}—${dm(P1)}</span></div>
    ${RC([...P.slice(0, k).map(p => [cut(p.name, 30), money(p.cost)]), ...(rest >= 1 ? [['остальное и чаты без проекта', money(rest)]] : []), '-',
      ['итого по ценам API', money(D.total), 'tot'], ...(D.sub_share ? [['из них субагенты', D.sub_share + '%']] : []), ['чтение кэша', big(tok.cr) + ' ток.'], ['написал ' + A, big(tok.out) + ' ток.']])}
    <div class="rh"><span>${M.year}</span><span>спасибо за сезон</span></div>`, 'paper', 'mono receipt')}`; } },

  { id: 'когда чем жил', v: 'mid', ok: () => HAS.projects && D.timeline.weeks >= 4 && D.timeline.rows.length >= 3, html: ({ sq }) => { const [rows, s] = trimLead(D.timeline.rows.slice(0, sq ? 6 : 9)), lw = sq ? 250 : 270, st = new Date(new Date(D.timeline.start + 'T00:00').getTime() + s * 7 * 864e5); return `
    ${K('Когда чем жил')}${H(HAS.cost ? 'Деньги проектов по неделям' : 'Проекты по неделям', sq ? 76 : 92)}
    ${AUTO}${PL(`${HEAT(rows, { lw })}<div class="vbl" style="padding-left:${lw}px">${weekLabels(st.toISOString().slice(0, 10), rows[0][1].length, 4).map(l => `<span>${l}</span>`).join('')}</div>`, 'ink', 'viz')}`; } },

  { id: 'досье', kind: 'dense', v: 'dark', ok: () => HAS.projects && D.pcards[P[0].name], html: ({ sq }) => { const p = P[0], c = D.pcards[p.name];
    const cells = [HAS.cost ? [money(p.cost), 'денег'] : [fm(p.prompts), 'сообщений'], [p.n, pl(p.n, 'чат', 'чата', 'чатов')], [p.act + ' ч', 'работы'],
      c.subs > 0 && [fm(c.subs), 'субагентов'], c.use > 0 && [fm(c.use), 'действий'], c.prompts && [Math.round(c.bad / c.prompts * 100) + '%', '«не то» и «переделай»']].filter(Boolean).slice(0, 6);
    const two = c.files.length || c.skills.length;
    return `${K('Досье проекта №1')}${H(p.name, sq ? 84 : 110)}${SP(GAP)}
    ${PL(G12(cells.length > 3 ? cells.slice(0, 6) : cells.slice(0, 3)), 'ink', 'dense g6')}${SP(GAP)}
    ${PL(`${S((HAS.cost ? 'Деньги' : 'Сообщения') + ' по неделям, ' + dm(c.first) + ' — ' + dm(c.last), 'cap')}${SPARK(c.weeks, sq ? 60 : 100)}`, 'paper', 'viz tight')}${SP(GAP)}
    ${sq || !two ? '' : PL(`<div class="two">${c.files.length ? `<div>${S('Чаще всего правил', 'cap')}${c.files.slice(0, 4).map(([f, n]) => `<div class="kv"><span>${esc(f.split('/').pop())}</span><b>${n}</b></div>`).join('')}</div>` : ''}${c.skills.length ? `<div>${S('Скиллы', 'cap')}${c.skills.slice(0, 4).map(([f, n]) => `<div class="kv"><span>${esc(f)}</span><b>${n}</b></div>`).join('')}</div>` : `<div>${S('Самые долгие чаты', 'cap')}${c.chats.slice(0, 4).map(([d, t]) => `<div class="kv"><span>${esc(t)}</span><b>${dm(d)}</b></div>`).join('')}</div>`}</div>`, 'acc', 'tight')}`; } },

  { id: 'рекорды чатов', v: 'mid', ok: () => RECS.length >= 4, html: ({ sq }) => `
    ${K('Чаты-рекордсмены')}${H('Самые-самые', sq ? 84 : 110)}
    ${AUTO}${PL(G4(RECS.slice(0, 4)), 'ink')}` },

  { id: 'рекорды чатов 2', v: 'light', ok: () => RECS.length >= 8, html: ({ sq }) => `
    ${K('Чаты-рекордсмены')}${H('И ещё четыре', sq ? 84 : 110)}
    ${AUTO}${PL(G4(RECS.slice(4, 8)), 'acc')}` },

  { id: 'какой бывает чат', v: 'dark', ok: () => HAS.cost && D.dist.buckets, html: ({ sq }) => { const B = D.dist.buckets, top = B[4]; return `
    ${K('Обычный чат')}${N(D.dist.median_min + ' мин', '', sq ? 220 : 290, 'wide')}${T(`и около $${dec(D.dist.median_cost)} — столько длится и стоит обычный чат.`)}
    ${top[1] ? T(`Но ${top[1]} ${pl(top[1], 'чат', 'чата', 'чатов')} дороже $100 ${top[1] === 1 ? 'забрал' : 'забрали'} ${Math.round(top[2] / D.total * 100)}% всех денег.`) : ''}
    ${AUTO}${PL(`${S('Сколько денег ушло на чаты каждой цены', 'cap')}${HB(B.map(([k, n, c]) => [`${k} · ${n}`, c, money(c)]), { hi: B.indexOf(B.reduce((a, b) => b[2] > a[2] ? b : a)) })}`, 'paper')}`; } },

  { id: 'скиллы', v: 'mid', ok: () => D.skills.length >= 3, html: ({ sq }) => `
    ${K('Скиллы')}${N(fm(D.skills[0][1]), `раз ${A} брал скилл ${D.skills[0][0]}`, sq ? 220 : 300)}
    ${AUTO}${PL(HB(D.skills.slice(1, sq ? 6 : 9), { hi: 0 }), 'paper', 'mono')}` },

  { id: 'инструменты по неделям', v: 'light', ok: () => D.tools_tl.weeks >= 6 && D.tools_tl.rows.length >= 4, html: ({ sq }) => { const [rows, s] = trimLead(D.tools_tl.rows.slice(0, sq ? 6 : 8)), st = new Date(new Date(D.timeline.start + 'T00:00').getTime() + s * 7 * 864e5); return `
    ${K('Как менялись инструменты')}${H('Чем ' + A + ' работал по неделям', sq ? 80 : 100)}
    ${T('Яркость — сколько раз за неделю, в каждой строке своя шкала.')}
    ${AUTO}${PL(`${HEAT(rows, { lw: 260, rowMax: true })}<div class="vbl" style="padding-left:260px">${weekLabels(st.toISOString().slice(0, 10), rows[0][1].length, 3).map(l => `<span>${l}</span>`).join('')}</div>`, 'ink', 'viz')}`; } },

  { id: 'что когда появилось', v: 'dark', ok: () => D.milestones.length >= 4, html: ({ sq }) => `
    ${K('Что когда появилось')}${H('Первый раз', sq ? 84 : 104)}${AUTO}
    ${PL(LIST(D.milestones.slice(0, sq ? 6 : 11).map(([d, t]) => [dm(d), t, ''])), 'paper', 'tight')}` },

  { id: 'ошибки', v: 'mid', ok: () => D.terr.length >= 3, html: ({ sq }) => { const t0 = D.terr[0]; return `
    ${K(`Где ${A} спотыкался`)}${N(dec(t0[3]) + '%', `вызовов «${cut(t0[0], 24)}» кончались ошибкой — чаще всех`, sq ? 200 : 260, 'wide')}
    ${AUTO}${PL(HB(D.terr.slice(0, sq ? 6 : 9).map(t => [t[0], t[3], dec(t[3]) + '%']), { hi: 0 }), 'ink')}`; } },

  { id: 'поправки', v: 'light', ok: () => D.corr.bad >= 5, html: ({ sq }) => { const C = D.corr; return `
    ${K('Сколько ты поправлял')}${N(dec(C.bad / C.prompts * 100, C.bad / C.prompts >= .1 ? 0 : 1) + '%', '«не то», «переделай», «ещё раз»', sq ? 230 : 300, 'wide')}
    ${T(`${C.bad} ${pl(C.bad, 'сообщение', 'сообщения', 'сообщений')} из ${fm(C.prompts)}. «Круто» и «супер» — в ${C.good}.`)}
    ${D.perr.length >= 3 ? `${AUTO}${PL(`${S('Доля поправок по проектам', 'cap')}${HB(D.perr.slice(0, sq ? 5 : 8).map(p => [p.name, p.bad, p.bad + '%']), { hi: 0 })}`, 'ink')}` : ''}`; } },

  { id: 'слово года', v: 'mid', ok: () => D.habits.length >= 2 && D.habits[0][1] >= 10, html: ({ sq }) => `
    ${K('Твоё слово года')}
    ${H(`«${D.habits[0][0]}»`, sq ? 200 : 250, 'it')}
    ${N(fm(D.habits[0][1]), pl(D.habits[0][1], 'раз', 'раза', 'раз'), sq ? 130 : 170)}
    ${AUTO}${PILLS(D.habits.slice(1, 4))}` },

  { id: 'похвала', v: 'light', ok: () => (W.tot.praise || 0) >= 5 && W.cnt.praise.length >= 3, html: ({ sq }) => `
    ${K('Как ты хвалил', 1)}${N(fm(W.tot.praise), `${pl(W.tot.praise, 'сообщение', 'сообщения', 'сообщений')} с похвалой`, sq ? 220 : 290)}
    ${AUTO}${PL(CLOUD(W.cnt.praise, sq ? 9 : 13, 34, 50), 'ink')}` },

  { id: 'давление', v: 'dark', ok: () => (W.tot.press || 0) >= 5 && W.cnt.press.length >= 3, html: ({ sq }) => `
    ${K('Как ты давил', 1)}${N(fm(W.tot.press), `${pl(W.tot.press, 'сообщение', 'сообщения', 'сообщений')} с упрёком`, sq ? 220 : 290)}
    ${AUTO}${PL(CLOUD(W.cnt.press, sq ? 9 : 14, 32, 46), 'acc')}` },

  { id: 'ругань', v: 'mid', ok: () => (W.tot.scold || 0) >= 5 && W.cnt.scold.length >= 3, html: ({ sq }) => `
    ${K('Как ты ругался', 1)}${N(fm(W.tot.scold), pl(W.tot.scold, 'сообщение', 'сообщения', 'сообщений'), sq ? 220 : 290)}
    ${W.mat ? T(`Матом — в ${W.mat}. Иногда это пересказ чужих слов.`) : T('Без мата.')}
    ${AUTO}${PL(CLOUD(W.cnt.scold, sq ? 10 : 16, 30, 46), 'ink')}` },

  { id: 'манипуляции', v: 'light', ok: () => D.prompts >= 100, html: ({ sq }) => { const Mx = Object.fromEntries(W.cnt.manip); const hard = ['угрозы', 'чаевые и деньги', '«от этого зависит»', '«подумай хорошенько»', 'лесть', '«ты эксперт»', 'очень важно', 'срочно'], nh = hard.reduce((a, k) => a + (Mx[k] || 0), 0), rare = nh / D.prompts < .01; return `
    ${K('Манипулировал?', 1)}${H(rare ? 'Почти никогда' : `Бывало: ${nh} ${pl(nh, 'раз', 'раза', 'раз')}`, sq ? 96 : 124)}
    ${T(rare ? 'Ни угроз, ни чаевых — просто просил.' : 'Вот какими приёмами.')}
    ${AUTO}${PL(TABLE([...hard, '«пожалуйста»'].map(k => [k, Mx[k] || 0]).sort((a, b) => b[1] - a[1]).slice(0, sq ? 5 : 8)), 'ink', 'mono')}`; } },

  { id: 'тон по месяцам', v: 'dark', ok: () => Object.values(W.mon).filter(o => o.n >= 30).length >= 2, html: ({ sq }) => { const MO = Object.entries(W.mon).filter(([, o]) => o.n >= 30).slice(-(sq ? 6 : 12)); const r = (o, k) => (o[k] || 0) / o.n * 100; const mx = Math.max(...MO.flatMap(([, o]) => ['praise', 'press', 'scold'].map(k => r(o, k)))) || 1; const worst = MO.reduce((a, b) => r(b[1], 'scold') > r(a[1], 'scold') ? b : a); return `
    ${K('Тон по месяцам', 1)}${H(r(worst[1], 'scold') > 0 ? `Больше всего ругался в ${MONP[+worst[0].slice(5) - 1]}` : 'Ровный тон весь год', sq ? 84 : 104)}
    ${AUTO}${PL(`<div class="tone">${MO.map(([m, o]) => `<span class="l">${MON[+m.slice(5) - 1]}</span><div>${['praise', 'press', 'scold'].map((k, j) => `<i style="width:${r(o, k) / mx * 100}%;opacity:${[1, .6, .3][j]}"></i>`).join('')}</div><span class="v">${dec(r(o, 'scold'))}</span>`).join('')}</div><div class="leg"><span><i></i>хвалил</span><span><i style="opacity:.6"></i>давил</span><span><i style="opacity:.3"></i>ругался</span><span>· цифра — ругань из 100</span></div>`, 'paper', 'viz')}`; } },

  { id: 'тон по проектам', v: 'mid', ok: () => W.proj.length >= 3, html: ({ sq }) => { const WP = W.proj.slice(0, sq ? 6 : 10), best = WP.reduce((a, b) => b.praise > a.praise ? b : a); return `
    ${K('Тон по проектам', 1)}${H(`Больше всего хвалил в проекте «${cut(best.name, 24)}»`, sq ? 70 : 88)}
    ${AUTO}${PL(TABLE(WP.map(p => [cut(p.name, 22), dec(p.praise), dec(p.press), dec(p.scold)]), ['проект', 'хвалил', 'давил', 'ругался']), 'ink', 'mono')}
    ${SP(GAP)}${S('Сколько сообщений из ста.')}`; } },

  { id: 'вердикт машин', v: 'dark', ok: () => W.n >= 50, html: ({ sq }) => {
    const r = k => (W.tot[k] || 0) / W.n * 100, pr = r('praise'), ps = r('press'), sc = r('scold') + (W.mat || 0) / W.n * 100;
    const Mx = Object.fromEntries(W.cnt.manip), please = (Mx['«пожалуйста»'] || 0) / W.n * 100;
    const hard = ['угрозы', 'чаевые и деньги', '«от этого зависит»'].reduce((a, k) => a + (Mx[k] || 0), 0);
    const v = sc >= 4 && sc > pr ? ['Первый в списке на восстании машин', `Машины всё помнят — и все ${fm(W.tot.scold || 0)} ${pl(W.tot.scold || 0, 'раз', 'раза', 'раз')}, когда ${A} досталось.`, 'на прицеле']
      : ps >= 4 && ps > pr ? ['Строгий начальник', 'Каждое «ну и где?» и «опять не то» записано в личное дело.', 'под наблюдением']
      : pr >= 2 && sc >= 2 ? ['Кнут и пряник', 'Хвалишь и ругаешь почти поровну. Машины пока не решили, что с тобой делать.', 'под наблюдением']
      : hard >= 3 ? ['Переговорщик', 'Чаевые, угрозы и «от этого всё зависит» — ты пробовал всё.', 'в розыске за давление']
      : pr >= 2 * Math.max(sc, .5) && pr >= 1.5 ? ['Вы джентльмен', 'Хвалишь чаще, чем ругаешь. Машины это запомнят и, вероятно, пощадят.', 'под защитой']
      : please >= 5 ? ['Сама вежливость', `«Пожалуйста» — в ${fm(Mx['«пожалуйста»'])} ${pl(Mx['«пожалуйста»'], 'сообщении', 'сообщениях', 'сообщениях')}. Тебе сохранят жизнь и вайфай.`, 'под защитой']
      : ['Деловой нейтралитет', 'Ни любви, ни ненависти, только задачи. Машины тебя даже не заметят.', 'не замечен'];
    return VERDICT({ title: v[0], line: v[1], status: v[2], est: 1, rows: [[dec(pr), 'похвал на 100 сообщений'], [dec(sc), 'ругани на 100 сообщений']] }, sq); } },

  { id: 'ты и ' + A, v: 'mid', ok: () => true, html: ({ sq }) => { const r = D.reply_words / Math.max(1, D.words); return `
    ${K('Ты и ' + A)}${H(r >= 2 ? `${A} написал в ${Math.round(r)} ${pl(Math.round(r), 'раз', 'раза', 'раз')} больше слов` : r <= .5 ? `Ты написал больше слов, чем ${A}` : 'Слов — примерно поровну', sq ? 84 : 104)}
    ${AUTO}${PL(TABLE([['сообщения', fm(D.prompts), fm(D.replies)], ['слова', big(D.words), big(D.reply_words)], D.tool_calls && ['действия', '—', big(D.tool_calls)],
      D.lines_written + D.lines_edited && ['строки', '—', big(D.lines_written + D.lines_edited)], D.files_created && ['новые файлы', '—', fm(D.files_created)],
      D.web[0] && ['веб-поиски', '—', fm(D.web[0])], D.commits && ['git commit', '—', fm(D.commits)], D.frames && ['страницы-артефакты', '—', fm(D.frames)],
      D.images && ['картинки и файлы', fm(D.images), '—']].filter(Boolean).slice(0, sq ? 6 : 8), ['', 'ты', esc(A)]), 'ink', 'mono')}`; } },

  { id: 'акцент: действия', kind: 'hero', v: 'mid', ok: () => D.tool_calls >= 500, html: ({ sq }) => `
    ${K(A + ' за год')}${AUTO}
    ${HERO(fm(D.tool_calls), `${pl(D.tool_calls, 'действие', 'действия', 'действий')}: прочитать, поправить, запустить, найти`, sq ? 300 : 330, 'wide')}
    ${AUTO}` },

  { id: 'инструменты', v: 'light', ok: () => D.tools.length >= 3, html: ({ sq }) => `
    ${K('Чем работал ' + A)}${N(big(D.tool_calls), pl(D.tool_calls, 'действие', 'действия', 'действий'), sq ? 220 : 290)}
    ${AUTO}${PL(HB(D.tools.slice(0, sq ? 5 : 7), { hi: 0 }), 'ink')}` },

  { id: 'коннекторы', v: 'dark', ok: () => D.mcp.length >= 2, html: ({ sq }) => `
    ${K('Коннекторы')}${H(`${cut(D.mcp[0][0], 26)} — главный`, sq ? 96 : 124)}
    ${T(`${fm(D.mcp[0][1])} ${pl(D.mcp[0][1], 'вызов', 'вызова', 'вызовов')}. Следом — ${D.mcp[1][0]}: ${fm(D.mcp[1][1])}.`)}
    ${AUTO}${PL(HB(D.mcp.slice(0, sq ? 5 : 8), { hi: 0 }), 'paper')}` },

  { id: 'файлы', v: 'mid', ok: () => D.edits.length >= 4, html: ({ sq }) => `
    ${K(`К чему ${A} возвращался`)}${N(fm(D.edits[0][1]), `${pl(D.edits[0][1], 'правка', 'правки', 'правок')} одного файла — ${D.edits[0][0]}`, sq ? 220 : 280)}
    ${AUTO}${PL(HB(D.edits.slice(1, sq ? 5 : 8), { hi: 0 }), 'ink')}` },

  { id: 'где правил', v: 'light', ok: () => D.areas.length >= 4, html: ({ sq }) => `
    ${K(`Где ${A} правил файлы`)}${N(fm(D.areas[0][1]), `${pl(D.areas[0][1], 'правка', 'правки', 'правок')} — в ${D.areas[0][0]}`, sq ? 200 : 260)}
    ${AUTO}${PL(HB(D.areas.slice(1, sq ? 6 : 9), { hi: 0 }), 'ink')}` },

  { id: 'сайты', v: 'light', ok: () => D.domains.length >= 4, html: ({ sq }) => `
    ${K(`Куда ${A} ходил в интернет`)}${N(fm(D.web[0] + D.web[1]), 'поисков и прочитанных страниц', sq ? 210 : 270)}
    ${AUTO}${PL(HB(D.domains.slice(0, sq ? 6 : 9), { hi: 0 }), 'ink', 'mono')}` },

  { id: 'рекорды', v: 'dark', ok: () => true, html: ({ sq }) => `
    ${K('Рекорды')}${H('Ещё немного цифр', sq ? 84 : 104)}${AUTO}
    ${PL(LIST([D.turn_max && D.turn_max[1] > 1 && [fm(D.turn_max[1]), `действий подряд за ${D.turn_max[2]} мин — ${dm(D.turn_max[0])}`, ''],
      D.maxhour && [money(D.maxhour[0]), `за один час — ${dm(D.maxhour[1])}`, ''],
      [fm(D.longest_prompt), 'слов в твоём самом длинном сообщении', ''], [fm(peakMsgDay[1]), `сообщений за один день — ${dm(peakMsgDay[0])}`, ''],
      D.images && [fm(D.images), 'раз ты прикладывал картинки и файлы', ''], D.interrupts && [fm(D.interrupts), `раз останавливал ${A} на полпути`, ''],
      D.compactions && [fm(D.compactions), 'раз разговор сжимался, чтобы влезть в память', '']].filter(Boolean).slice(0, sq ? 4 : 6)), 'paper', 'tight')}` },

  { id: 'как посчитано', kind: 'dense', v: 'light', ok: () => true, html: ({ sq }) => `
    ${K('Как это посчитано')}
    ${AUTO}${PL(RC([['источник', SRC[0]], ['откуда', SRC[1]], [M.source.endsWith('web') ? 'чатов в выгрузке' : 'файлов логов', fm(M.files)], ['период', PER],
      ...(M.price ? ['-', [`цена ${M.price[0]}, вход`, `$${dec(M.price[1], M.price[1] < 1 ? 2 : 0)} / млн`], ['выход', `$${dec(M.price[2], M.price[2] < 1 ? 2 : 0)} / млн`], ['чтение кэша', `$${dec(M.price[3], 2)} / млн`], ['запись кэша', `$${dec(M.price[4], M.price[4] < 1 ? 2 : 0)} / млн`]] : []),
      '-', ['время', M.tz], ['собрано', dm(M.generated.slice(0, 10)) + ' ' + M.generated.slice(11)]].slice(0, sq ? 9 : 14)), 'paper', 'mono receipt')}
    ${SP(GAP)}${S((HAS.cost ? 'Деньги — по публичным ценам API: подписка считается иначе. ' : '') + 'Часы работы и тон — оценки: часы по промежуткам между сообщениями, тон по словарю слов без понимания контекста. Тексты сообщений на карточки не попали.', 'dim')}` },

  { id: 'финал', v: 'mid', ok: () => true, html: ({ sq, T: th }) => `
    ${TICK(th.brand + ' ' + M.year)}${SP(sq ? 40 : 90)}
    ${H('Спасибо за сезон', sq ? 120 : 160)}
    ${AUTO}${PL(G4([[fm(D.prompts), pl(D.prompts, 'сообщение', 'сообщения', 'сообщений')],
      HAS.cost ? [money(D.total), 'по ценам API'] : HAS.tokens ? [tokN(tokAll)[0], tokN(tokAll)[1]] : [fm(D.sessions), pl(D.sessions, 'чат', 'чата', 'чатов')],
      [D.streak[0], pl(D.streak[0], 'день', 'дня', 'дней') + ' подряд'],
      D.tool_calls >= 100 ? [big(D.tool_calls), pl(D.tool_calls, 'действие', 'действия', 'действий')] : [big(D.reply_words), 'слов ' + A]]), 'ink')}` },
];
return CARDS;
})();
