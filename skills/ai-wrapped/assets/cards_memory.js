// ===== Карточки по памяти (Memory Mode) =====
// Данные — D.memory: их пишет сам ассистент по тому, что помнит о человеке. Схема и правила — references/memory-mode.md.
const NOTES = (rows, o = {}) => `<div class="notes${o.tight ? ' tight' : ''}${o.wide ? ' wide' : ''}">${rows.map(([i, b, s]) => `<div class="r"><span class="i">${esc(i)}</span><b>${nb(esc(cut(b, o.bmax || 60)))}</b>${s ? `<span class="nt">${nb(esc(cut(s, o.smax || 120)))}</span>` : ''}</div>`).join('')}</div>`;
const even = (arr, k) => arr.length <= k ? arr : Array.from({ length: k }, (_, i) => arr[Math.round(i * (arr.length - 1) / (k - 1))]);
const num = i => String(i + 1).padStart(2, '0');

const MEMORY_CARDS = !D.memory ? [] : (() => {
  const Mm = D.memory, arr = k => Array.isArray(Mm[k]) ? Mm[k].filter(Boolean) : [], has = k => arr(k).length > 0;
  const nm = x => typeof x === 'string' ? x : (x.name || x.text || x.topic || '');
  const nt = x => typeof x === 'string' ? '' : (x.note || x.why || '');
  const monL = m => { const k = +String(m).slice(5, 7); return k ? MON[k - 1] : String(m).slice(0, 3); };
  const Y = M.year;
  return [
    { id: 'обложка', v: 'dark', nolinks: true, ok: () => true, logo: { v: [760, 430, 1400], sq: [870, 200, 820] }, html: ({ sq, T: th }) => `
      ${K(`${M.product} · по памяти`)}${AUTO}
      <div class="h fitw" style="white-space:nowrap;font-size:${sq ? 118 : 150}px">${esc(th.brand)}</div>
      ${N(String(Y), '', sq ? 300 : 420, 'wide yr')}${SP(sq ? 18 : 30)}
      ${S('Скилл собран t.me/danieltrbn', 'dim')}` },

    { id: 'темы года', v: 'light', ok: () => arr('themes').length >= 2, html: ({ sq }) => { const t = arr('themes'); return `
      ${K('Главная тема года')}${H(nm(t[0]), sq ? 96 : 130)}
      ${nt(t[0]) ? T(nt(t[0])) : ''}
      ${AUTO}${PL(`${S('И ещё', 'cap')}${NOTES(t.slice(1, sq ? 4 : 7).map((x, i) => [num(i + 1), nm(x), sq ? '' : nt(x)]))}`, 'ink')}`; } },

    { id: 'год по месяцам', v: 'mid', ok: () => arr('months').length >= 3, html: ({ sq }) => { const m = even(arr('months'), sq ? 6 : 12); return `
      ${K('Год по месяцам')}${H('Как менялись интересы', sq ? 84 : 104)}
      ${AUTO}${PL(NOTES(m.map(x => [monL(x.m || x.month || ''), x.topic || nm(x), '']), { tight: true, bmax: 70 }), 'ink')}`; } },

    { id: 'проекты и повороты', v: 'dark', ok: () => arr('projects').length >= 2, html: ({ sq }) => { const p = arr('projects'), tr = arr('turns'); return `
      ${K('Большие проекты')}${H(nm(p[0]), sq ? 90 : 120)}
      ${nt(p[0]) ? T(nt(p[0])) : ''}
      ${AUTO}${PL(NOTES(p.slice(1, sq ? 3 : 5).map((x, i) => [num(i + 1), nm(x), sq ? '' : nt(x)])), 'paper')}
      ${tr.length && !sq ? SP(GAP) + PL(`${S('Повороты года', 'cap')}${NOTES(tr.slice(0, 3).map(x => [x.when || '', nm(x), '']), { tight: true })}`, 'acc', 'tight') : ''}`; } },

    { id: 'гиперфиксации', v: 'light', ok: () => arr('culture').length >= 3, html: ({ sq }) => { const c = arr('culture'); return `
      ${K('Культурные гиперфиксации')}${H(nm(c[0]), sq ? 100 : 140, 'it')}
      ${nt(c[0]) ? T(nt(c[0])) : ''}
      ${AUTO}${PILLS(c.slice(1, sq ? 6 : 10).map(x => [cut(nm(x), 30), esc(x.kind || '')]))}`; } },

    { id: 'странные запросы', v: 'mid', ok: () => arr('weird').length >= 2, html: ({ sq }) => `
      ${K('Самые неожиданные запросы')}${H('Да, это тоже был ты', sq ? 90 : 116)}
      ${AUTO}${PL(NOTES(arr('weird').slice(0, sq ? 4 : 6).map((x, i) => [num(i), nm(x), sq ? '' : nt(x)]), { bmax: 80 }), 'acc')}` },

    { id: 'стиль общения', v: 'dark', ok: () => Mm.style && Mm.style.title, html: ({ sq }) => { const s = Mm.style; return `
      ${K(`Как ты говоришь с ${A}`)}${H(s.title, sq ? 100 : 136)}
      ${s.note ? T(s.note) : ''}
      ${AUTO}${(s.traits || []).length ? PILLS((s.traits || []).slice(0, sq ? 4 : 6).map(x => [cut(nm(x), 28), ''])) : ''}`; } },

    { id: 'паттерны мышления', v: 'light', ok: () => arr('patterns').length >= 2, html: ({ sq }) => `
      ${K('Повторяющиеся паттерны')}${H('Как ты думаешь', sq ? 96 : 124)}
      ${AUTO}${PL(NOTES(arr('patterns').slice(0, sq ? 3 : 5).map((x, i) => [num(i), nm(x), nt(x)])), 'ink')}` },

    { id: 'амбициозные идеи', v: 'mid', ok: () => arr('ideas').length >= 1, html: ({ sq }) => { const d = arr('ideas'); return `
      ${K('Самая амбициозная идея')}${H(nm(d[0]), sq ? 90 : 124)}
      ${nt(d[0]) ? T(nt(d[0])) : ''}
      ${d.length > 1 ? AUTO + PL(`${S('Ещё замахи', 'cap')}${NOTES(d.slice(1, sq ? 3 : 5).map((x, i) => [num(i + 1), nm(x), sq ? '' : nt(x)]), { bmax: 80 })}`, 'paper') : ''}`; } },

    { id: 'ты и ассистент', v: 'dark', ok: () => Mm.ai && (Mm.ai.title || (Mm.ai.complaints || []).length), html: ({ sq }) => { const a = Mm.ai, cp = (a.complaints || []).filter(Boolean); return `
      ${K('Ты и ' + A)}${H(a.title || 'Отношения сложные', sq ? 90 : 120)}
      ${a.note ? T(a.note) : ''}
      ${cp.length ? AUTO + PL(`${S('Характерные претензии', 'cap')}${NOTES(cp.slice(0, sq ? 3 : 5).map((x, i) => [num(i), nm(x), '']), { tight: true, bmax: 80 })}`, 'acc') : ''}`; } },

    { id: 'вердикт машин', v: 'dark', ok: () => !STATS_CARDS.length && Mm.manners && Mm.manners.title, html: ({ sq }) =>
      VERDICT({ title: Mm.manners.title, line: Mm.manners.line, status: Mm.manners.status }, sq) },

    { id: 'как ты изменился', v: 'light', ok: () => Mm.change && Mm.change.from && Mm.change.to, html: ({ sq }) => { const c = Mm.change; return `
      ${K('Как ты изменился за год')}
      ${sq ? '' : H(c.note ? cut(c.note, 90) : 'Год перемен', c.note ? 92 : 130)}${AUTO}
      ${PL(`${S('в начале года', 'cap')}<div class="was">${nb(esc(cut(c.from, 90)))}</div>`, 'paper')}${SP(GAP)}
      ${PL(`${S('к концу года', 'cap')}<div class="was">${nb(esc(cut(c.to, 90)))}</div>`, 'ink')}
      ${c.note && sq ? SP(GAP) + T(c.note) : ''}` } },

    { id: 'архетип', kind: 'hero', v: 'dark', ok: () => Mm.archetype && Mm.archetype.name, html: ({ sq }) => { const a = Mm.archetype; return `
      ${K('Твой архетип')}${AUTO}
      ${H(a.name, sq ? 150 : 190)}
      ${a.line ? T(a.line) : ''}
      ${AUTO}${(a.traits || []).length ? PILLS(a.traits.slice(0, 4).map(x => [cut(nm(x), 26), ''])) : ''}` } },

    { id: '2027', v: 'mid', ok: () => arr('forecast').length >= 2, html: ({ sq }) => `
      ${K(`Что это говорит о ${Y + 1}-м`)}${N(String(Y + 1), '', sq ? 220 : 300, 'wide')}
      ${AUTO}${PL(NOTES(arr('forecast').slice(0, sq ? 3 : 5).map((x, i) => [num(i), nm(x), sq ? '' : nt(x)]), { bmax: 80 }), 'ink')}` },

    { id: 'как посчитано (память)', kind: 'dense', v: 'light', ok: () => true, html: ({ sq }) => `
      ${K('Как это собрано')}
      ${AUTO}${PL(RC([['источник', 'память ' + A + ((Mm.coverage || {}).sources || []).filter(s => !/^памят/i.test(s)).map(s => ', ' + s).join('')],
        ['цифры', D.period ? 'из выгрузки' : 'нет, только смыслы'], ['год', String(Y)]].filter(Boolean)), 'paper', 'mono receipt')}
      ${SP(GAP)}${S(`Эти карточки написал ${A} по тому, что помнит о тебе. Посмотри их, прежде чем делиться: память бывает неточной.`, 'dim')}` },

    { id: 'финал', v: 'mid', ok: () => true, html: ({ sq, T: th }) => `
      ${TICK(th.brand + ' ' + Y)}${SP(sq ? 40 : 90)}
      ${H('Спасибо за сезон', sq ? 120 : 160)}
      ${AUTO}${PL(NOTES([Mm.archetype && Mm.archetype.name && ['архетип', Mm.archetype.name], has('themes') && ['тема', nm(arr('themes')[0])], has('forecast') && [String(Y + 1), nm(arr('forecast')[0])]].filter(Boolean), { tight: true, wide: true }), 'ink')}` },
  ];
})();

// ===== Порядок колоды: сюжет, а не таблица =====
// Зацепка → год во времени → чем жил → смешное → как говоришь → масштаб → деньги → кто ты → прогноз и итог.
// Соседние карточки — с разным фоном (dark / light / mid). Карточка, которой нет в списке, встаёт сразу за своим прежним соседом.
const ORDER = [
  // зацепка
  "обложка",
  "сообщения",
  "темы года",
  "акцент: дней подряд",
  // год во времени
  "год по месяцам",
  "ритм",
  "неделя и час",
  "календарь",
  "время суток",
  // чем жил
  "проекты и повороты",
  "проекты",
  "когда чем жил",
  "досье",
  "гиперфиксации",
  "рекорды",
  "рекорды чатов",
  "рекорды чатов 2",
  "какой бывает чат",
  // смешное
  "странные запросы",
  "поправки",
  "слово года",
  // как говоришь
  "стиль общения",
  "похвала",
  "давление",
  "ругань",
  "манипуляции",
  "тон по месяцам",
  "тон по проектам",
  "ты и ассистент",
  "ты и Claude",
  "вердикт машин",
  // масштаб
  "акцент: действия",
  "инструменты",
  "что когда появилось",
  "инструменты по неделям",
  "коннекторы",
  "скиллы",
  "субагенты",
  "файлы",
  "где правил",
  "ошибки",
  "сайты",
  // деньги
  "акцент: деньги",
  "модели",
  "токены",
  "деньги",
  "акцент: кэш",
  "чек",
  // кто ты
  "паттерны мышления",
  "амбициозные идеи",
  "как ты изменился",
  "архетип",
  "2027",
  "сводка",
  "финал",
  "как посчитано (память)",
  "как посчитано",
];
const byStory = list => {
  const rank = new Map(ORDER.map((id, i) => [id, i]));
  let last = -1;
  const keyed = list.map((c, i) => { if (rank.has(c.id)) last = rank.get(c.id); return { c, k: rank.has(c.id) ? rank.get(c.id) : last + .001 * (i + 1) }; });
  return keyed.sort((a, b) => a.k - b.k).map(x => x.c);
};

// когда часть карточек выпала (нет данных, другой режим), рядом могут встать два одинаковых фона:
// подтягиваем ближайшую следующую карточку с другим фоном (не дальше трёх). Обложку, финал и «как посчитано» не двигаем.
const mixBg = list => {
  const fixed = c => c.id === 'обложка' || c.id === 'финал' || c.id.startsWith('как посчитано');
  const L = list.slice();
  for (let i = 1; i < L.length; i++) {
    if (L[i].v !== L[i - 1].v || fixed(L[i])) continue;
    for (let j = i + 1; j <= i + 3 && j < L.length; j++) {
      if (fixed(L[j]) || L[j].v === L[i - 1].v) continue;
      L.splice(i, 0, L.splice(j, 1)[0]); break;
    }
  }
  return L;
};

// ===== Колода: статистика, память или обе =====
const CARDS = (() => {
  let list;
  if (STATS_CARDS.length && MEMORY_CARDS.length) {
    const tail = ['как посчитано', 'финал'];
    list = [...STATS_CARDS.filter(c => !tail.includes(c.id)),
      ...MEMORY_CARDS.filter(c => !['обложка', 'финал'].includes(c.id)),
      ...STATS_CARDS.filter(c => tail.includes(c.id))];
  } else list = STATS_CARDS.length ? STATS_CARDS : MEMORY_CARDS;
  return mixBg(byStory(list).filter(c => { try { return !!c.ok(); } catch (e) { console.warn('карточка пропущена', c.id, e); return false; } }));
})();
