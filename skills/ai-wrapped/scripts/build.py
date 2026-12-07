#!/usr/bin/env python3
"""Собирает одну самодостаточную страницу из статистики, памяти или обоих.

  python3 build.py wrapped.json -o wrapped.html                      Full Data Mode
  python3 build.py --memory memory.json -o wrapped.html              Memory Mode
  python3 build.py wrapped.json --memory memory.json -o wrapped.html обе части

Шрифты, логотипы, движок и данные — внутри файла: страница работает
без сети, в артефакте Claude и просто в браузере.
"""
import argparse, base64, datetime, json, os, pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent / 'assets'


def fonts_css():
    F = HERE / 'fonts'
    out = []
    for f in json.load(open(F / 'fonts.json', encoding='utf-8')):
        b = base64.b64encode((F / f['file']).read_bytes()).decode()
        out.append(f"@font-face{{font-family:'{f['family']}';font-style:{f['style']};font-weight:{f['weight']};font-display:block;"
                   f"src:url(data:font/woff2;base64,{b}) format('woff2');unicode-range:{f['range']};}}")
    return '\n'.join(out)


def check_memory(m):
    meta = m.setdefault('meta', {})
    theme = meta.get('theme') or ('gpt' if 'gpt' in (meta.get('assistant', '') + meta.get('product', '')).lower() else 'claude')
    meta['theme'] = theme
    meta.setdefault('assistant', 'ChatGPT' if theme == 'gpt' else 'Claude')
    meta.setdefault('product', 'ChatGPT' if theme == 'gpt' else 'claude.ai')
    meta.setdefault('brand', meta['assistant'] + ' Wrapped')
    meta.setdefault('year', datetime.date.today().year)
    meta['year'] = int(meta['year'])
    meta.setdefault('lang', 'ru')
    keys = ['themes', 'months', 'projects', 'weird', 'style', 'patterns', 'culture', 'ideas', 'ai', 'archetype', 'change', 'forecast']
    got = [k for k in keys if m.get(k)]
    miss = [k for k in keys if not m.get(k)]
    print(f'память: {len(got)} из {len(keys)} разделов' + (f' · пусто: {", ".join(miss)}' if miss else ''))
    cov = m.setdefault('coverage', {})
    cov['filled'] = len(got)
    if not cov.get('months'):
        cov['months'] = len({str(x.get('m', ''))[:7] for x in m.get('months') or [] if isinstance(x, dict) and x.get('m')}) or None
    warn = []
    if len(got) < 8:
        warn.append(f'Памяти мало: заполнено {len(got)} разделов из {len(keys)}')
    if cov.get('chats_seen') is not None and cov['chats_seen'] < 30:
        warn.append(f"Собрано по {cov['chats_seen']} чатам — часть года может выпасть")
    if cov.get('searches') is not None and cov['searches'] < 12 and meta.get('product') in ('claude.ai', 'ChatGPT'):
        warn.append(f"По прошлым чатам искали мало ({cov['searches']} вызовов) — год мог собраться по последним месяцам")
    if cov.get('months') and cov['months'] < 6:
        warn.append(f"Данные есть только за {cov['months']} мес. из 12")
    if cov.get('gaps'):
        warn.append(str(cov['gaps'])[:120])
    cov['warn'] = warn
    for w in warn:
        print('ВНИМАНИЕ:', w)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('data', nargs='?', help='wrapped.json из collect.py (Full Data Mode)')
    ap.add_argument('--memory', help='memory.json, написанный ассистентом по памяти (Memory Mode)')
    ap.add_argument('-o', '--out', default='wrapped.html')
    ap.add_argument('--links', default='t.me/danieltrbn,trabun.ai', help='ссылки внизу каждой карточки через запятую; пусто — без ссылок')
    a = ap.parse_args()
    if not a.data and not a.memory:
        ap.error('нужен wrapped.json, --memory memory.json или оба')
    D = json.load(open(a.data, encoding='utf-8')) if a.data else {}
    if a.memory:
        mem = check_memory(json.load(open(a.memory, encoding='utf-8')))
        D['memory'] = mem
        if 'meta' not in D:
            D['meta'] = dict(mem['meta'], mode='memory', has={})
        else:
            D['meta']['mode'] = 'both'
    D['meta']['links'] = [x.strip() for x in (a.links or '').split(',') if x.strip()]
    c = D.get('coverage')
    if c:
        print(f"статистика: прочитано {c['read']} из {c['found']} {c['unit']}" + (f" · за период {c['chats_period']} из {c['chats_all']} чатов" if c.get('out_of_period') else ''))
        for w in c.get('warn') or []:
            print('ВНИМАНИЕ:', w)
    elif a.data:
        print('ВНИМАНИЕ: в wrapped.json нет данных о покрытии — пересобери его свежим collect.py')
    data = json.dumps(D, ensure_ascii=False).replace('<', '\\u003c')
    t = (HERE / 'page.html').read_text(encoding='utf-8')
    parts = {
        '/*TITLE*/': f"{D['meta']['brand']} {D['meta']['year']}",
        '/*FONTS*/': fonts_css(),
        '/*CARDCSS*/': (HERE / 'card.css').read_text(encoding='utf-8'),
        '/*DATA*/': data,
        '/*ENGINE*/': (HERE / 'logos.js').read_text(encoding='utf-8') + '\n' + (HERE / 'engine.js').read_text(encoding='utf-8'),
        '/*CARDS*/': '\n'.join((HERE / f).read_text(encoding='utf-8') for f in ('kit.js', 'cards.js', 'cards_memory.js')),
    }
    for k, v in parts.items():
        assert t.count(k) == 1, k
        t = t.replace(k, v)
    pathlib.Path(a.out).write_text(t, encoding='utf-8')
    print(f'готово: {a.out} · {os.path.getsize(a.out) // 1024} КБ')


if __name__ == '__main__':
    main()
