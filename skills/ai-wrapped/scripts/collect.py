#!/usr/bin/env python3
"""Сборщик данных для AI Wrapped.

Читает историю одного из четырёх источников и пишет wrapped.json —
только счётчики, слова и названия чатов. Тексты сообщений наружу не уходят.

  python3 collect.py --source auto -o wrapped.json
  python3 collect.py --source claude-code
  python3 collect.py --source codex
  python3 collect.py --source claude-web --input ~/Downloads/data-....zip
  python3 collect.py --source chatgpt-web --input ~/Downloads/....zip

--since / --until (ГГГГ-ММ-ДД) режут период. По умолчанию — весь год последней даты.
"""
import argparse, glob, io, json, os, re, statistics, subprocess, sys, time, zipfile
import datetime as dt
from collections import Counter, defaultdict
from urllib.parse import urlparse

HOME = os.path.expanduser('~')

# ---------- цены Claude, $ за миллион токенов: вход, выход, чтение кэша, запись кэша ----------
PRICES = [
    ('claude-fable-5-2', (8, 40, .2, 16)), ('claude-fable-5-1', (10, 50, .25, 20)), ('claude-fable-5', (10, 50, 1, 20)),
    ('claude-mythos', (10, 50, .25, 20)),
    ('claude-opus-5-5', (4, 20, .2, 8)), ('claude-opus-5', (5, 25, .5, 10)), ('claude-opus-4', (15, 75, 1.5, 30)),
    ('claude-sonnet-5-5', (2, 10, .1, 4)), ('claude-sonnet-5', (2, 10, .2, 4)), ('claude-sonnet-4', (3, 15, .3, 6)),
    ('claude-3-7-sonnet', (3, 15, .3, 6)), ('claude-3-5-sonnet', (3, 15, .3, 6)),
    ('claude-haiku-5-5', (.1, .5, .01, .2)), ('claude-haiku-4-5', (1, 5, .1, 2)), ('claude-3-5-haiku', (.8, 4, .08, 1.6)),
]


# ======================= покрытие: что прочитано, что нет =======================
from collections import Counter as _C
COV = dict(unit='файлов', found=0, read=0, skipped=_C(), bad_lines=0, notes=[])


def ru(n, one, few, many):
    n10, n100 = n % 10, n % 100
    w = one if n10 == 1 and n100 != 11 else few if 2 <= n10 <= 4 and not 12 <= n100 <= 14 else many
    return f'{n} {w}'


def cov_skip(reason, n=1):
    COV['skipped'][reason] += n


def price(model):
    m = (model or '').lower()
    for k, p in PRICES:
        if m.startswith(k):
            return p
    return None


def model_label(m):
    m = (m or '?').lower()
    r = re.match(r'claude-(opus|sonnet|haiku|fable|mythos)-(\d+)(?:-(\d+))?(?:-\d{8})?$', m)
    if r:
        v = r.group(2) + ('.' + r.group(3) if r.group(3) and len(r.group(3)) <= 2 else '')
        return f'{r.group(1).capitalize()} {v}'
    r = re.match(r'claude-(\d)-(\d)-(sonnet|haiku|opus)', m)
    if r:
        return f'{r.group(3).capitalize()} {r.group(1)}.{r.group(2)}'
    r = re.match(r'gpt-?([\w.]+)', m)
    if r:
        return 'GPT-' + r.group(1).replace('-', ' ')
    return m


# ---------- подписи инструментов ----------
TOOLN = {
    'Bash': 'Терминал', 'exec_command': 'Терминал', 'shell': 'Терминал', 'local_shell': 'Терминал', 'write_stdin': 'Терминал',
    'Read': 'Чтение файлов', 'Glob': 'Поиск файлов', 'Grep': 'Поиск по файлам', 'LS': 'Поиск файлов',
    'Edit': 'Правки файлов', 'MultiEdit': 'Правки файлов', 'Write': 'Новые файлы', 'NotebookEdit': 'Правки файлов', 'apply_patch': 'Правки файлов',
    'WebSearch': 'Веб-поиск', 'web_search': 'Веб-поиск', 'web_search_call': 'Веб-поиск', 'WebFetch': 'Чтение страниц',
    'Agent': 'Субагенты', 'Task': 'Субагенты', 'spawn_agent': 'Субагенты', 'Skill': 'Скиллы',
    'TodoWrite': 'Список задач', 'update_plan': 'Список задач', 'ToolSearch': 'Поиск инструментов',
    'SendUserFile': 'Файлы тебе', 'view_image': 'Картинки',
    # claude.ai и ChatGPT
    'web_fetch': 'Чтение страниц', 'artifacts': 'Артефакты', 'repl': 'Анализ данных', 'python': 'Код и анализ',
    'browser': 'Веб-поиск', 'web': 'Веб-поиск', 'web.run': 'Веб-поиск', 'dalle.text2im': 'Картинки', 'image_gen': 'Картинки',
    'file_search': 'Поиск по файлам', 'myfiles_browser': 'Поиск по файлам', 'canmore': 'Холст', 'bio': 'Память',
    'research_kickoff_tool': 'Глубокое исследование', 'container': 'Код и анализ', 'google_drive_search': 'Google Drive',
    'conversation_search': 'Поиск по чатам', 'recent_chats': 'Поиск по чатам', 'memory_user_edits': 'Память',
    'AskUserQuestion': 'Вопросы тебе', 'Monitor': 'Слежка за процессами', 'ScheduleWakeup': 'Будильники', 'CronCreate': 'Расписание',
    'followup_task': 'Субагенты', 'js': 'Код и анализ', 'web__run': 'Веб-поиск', 'send_message': 'Субагенты', 'list_agents': 'Субагенты', 'wait_agent': 'Субагенты', 'close_agent': 'Субагенты',
    'EnterPlanMode': 'План', 'ExitPlanMode': 'План', 'Artifact': 'Артефакты',
}
HIDDEN = {'wait', 'exec', 'run', 'send_message_to_user_async', 'SubagentHandback', 'TaskOutput', 'TaskStop', 'KillShell', 'BashOutput', 'TaskGet', 'TaskList', 'TaskCreate', 'TaskUpdate', 'ReadMcpResourceTool', 'ListMcpResourcesTool', 'SendMessage', 'ListAgents', 'ReadNotifications'}
MCPN = {
    'claude-in-chrome': 'Claude in Chrome', 'Claude_Browser': 'Встроенный браузер', 'Claude_Preview': 'Встроенный браузер',
    'computer-use': 'Управление компьютером', 'playwright': 'Playwright', 'github': 'GitHub', 'linear': 'Linear',
    'notion': 'Notion', 'slack': 'Slack', 'figma': 'Figma', 'context7': 'Context7', 'sentry': 'Sentry',
    'codex_app': 'Приложение Codex', 'node_repl': 'Node REPL',
}
UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-')


def mcp_label(server, top_tool=None):
    if server in MCPN:
        return MCPN[server]
    if server.startswith('ccd_') or server.startswith('claude_ai_'):
        return 'Приложение Claude' if server.startswith('ccd_') else server.replace('claude_ai_', '')
    if UUID.match(server):
        return f'коннектор: {top_tool}' if top_tool else 'коннектор claude.ai'
    n = re.sub(r'\s+', ' ', server.replace('_', ' ').replace('-', ' ')).strip()
    return n[:1].upper() + n[1:]


# ---------- словари тона: русский и английский ----------
LEX = {
    'praise': [
        ('круто', r'\bкрут(о|ой|ая|ые)\b'), ('супер', r'\bсупер\b'), ('класс', r'\bклассн|\bкласс\s*[!.,)]|\bкласс$'),
        ('отлично', r'\bотличн'), ('идеально', r'\bидеальн'), ('кайф', r'\bкайф'), ('огонь', r'\bогонь\b|🔥'),
        ('спасибо', r'спасибо|\bспс\b|благодар'), ('нравится', r'(?<!не )\bнрав(ится|ятся)\b'), ('шикарно', r'шикарн'),
        ('вау', r'\bвау\b|\bwow\b'), ('молодец', r'молодец|умниц'), ('люблю', r'\bлюблю\b|\bобожаю\b'),
        ('thanks', r'\bthanks?\b|\bthank you\b|\bthx\b'), ('great', r'\bgreat\b|\bawesome\b|\bamazing\b|\bexcellent\b'),
        ('perfect', r'\bperfect\b'), ('nice', r'\bnice\b|\bcool\b'), ('love it', r'\blove (it|this)\b'), ('good job', r'\bgood job\b|\bwell done\b'),
    ],
    'press': [
        ('я же просил', r'(?<!где )\bя (же )?(просил|сказал|писал)\b'), ('почему ты…', r'\bпочему ты\b'), ('зачем ты…', r'\bзачем ты\b'),
        ('ты же…', r'\bты же\b'), ('опять', r'\bопять\b'), ('слабо', r'\bслаб(о|ые|ый)\b'), ('очевидно', r'\bочевидн'),
        ('банально', r'\bбанальн|\bтривиальн'), ('скучно', r'\bскучн'), ('не придумывай', r'не придумывай|\bне выдумывай|\bя не просил'),
        ('переделай', r'\bпередела'), ('сделай нормально', r'(сделай|делай)\s+нормально'),
        ('i told you', r'\bi (told|asked) you\b|\bi said\b'), ('why did you', r'\bwhy did you\b|\bwhy would you\b'),
        ('again', r'\bagain\b'), ('redo', r'\bredo\b|\bdo it again\b|\btry again\b'), ("that's not", r"\bthat'?s not (what|it|right)\b"),
    ],
    'scold': [
        ('хуйня', r'хуйн'), ('хуй', r'\bхуй\b|\bнахуй|\bхуев'), ('пиздец', r'пизд'), ('блять', r'\bбля(ть|дь)?\b'),
        ('ебануто', r'\bебан|\bебат|\bзаеб(?!ись)'), ('херня', r'\bхерн|\bхрен'), ('блин', r'\bблин\b'), ('бесит', r'\bбеси'),
        ('чёрт', r'\bч[её]рт'), ('ужас', r'\bужас'), ('фигня', r'\bфигн|\bфигов'), ('криво', r'\bкрив(о|ой|ая|ые)'),
        ('не нравится', r'\bне нрав(ится|ятся)\b'), ('не работает', r'не работает|\bсломал'), ('не то', r'\bне то\b|\bне так\b'),
        ('говно', r'говн|дерьм'), ('fuck', r'\bf+u+c+k|\bwtf\b'), ('shit', r'\bshit|\bcrap\b'), ('damn', r'\bdamn\b'),
        ('terrible', r'\bterrible\b|\bawful\b|\bhorrible\b'), ('broken', r"\bbroken\b|\bdoesn'?t work\b|\bnot working\b"), ('wrong', r'\bwrong\b'),
    ],
    'manip': [
        ('очень важно', r'очень важно|\bvery important\b|\bcritical\b'), ('срочно', r'\bсрочн|\burgent\b|\basap\b'),
        ('лесть', r'ты же (мега)?умн|\bты лучший|\bты гений|\byou are (the best|a genius)'),
        ('угрозы', r'уволю|накажу|отключу тебя|удалю тебя|\bi will (fire|delete|unplug) you'),
        ('чаевые и деньги', r'чаевые|\bзаплачу\b|\btip you\b|\$\s?\d+ tip'),
        ('«от этого зависит»', r'от этого зависит|на кону|моя карьера|меня уволят|my (job|career) depends'),
        ('«ты эксперт»', r'\bты (—|-)?\s?эксперт|мирового уровня|\byou are an? (expert|world.class)'),
        ('«подумай хорошенько»', r'подумай (хорошенько|как следует|глубже)|ultrathink|think hard|think step by step'),
        ('«пожалуйста»', r'пожалуйста|\bплиз\b|\bpls\b|\bplease\b'),
    ],
}
LEXR = {c: [(k, re.compile(rx, re.I | re.M)) for k, rx in v] for c, v in LEX.items()}
CORR = re.compile(r'\bне то\b|\bне так\b|переделай|передела|ещё раз|еще раз|заново|\bredo\b|\btry again\b|\bwrong\b', re.I)
GOOD = re.compile(r'\bкрут|\bсупер\b|\bотличн|\bидеальн|\bкайф|\bогонь\b|\bgreat\b|\bperfect\b|\bawesome\b|\bnice\b', re.I)
HABITS = [('давай', r'\bдавай'), ('почему', r'\bпочему\b'), ('сделай', r'\bсделай'), ('спасибо', r'спасибо|\bспс\b'),
          ('пожалуйста', r'пожалуйста|\bплиз\b'), ('привет', r'\bпривет'), ('ок', r'^\s*(ок|окей|ok|okay)\b'), ('нет', r'^\s*нет\b'),
          ('норм', r'\bнорм\b'), ('продолжай', r'\bпродолжа'), ('проверь', r'\bпровер'), ('please', r'\bplease\b|\bpls\b'),
          ('thanks', r'\bthanks?\b|\bthank you\b'), ('why', r'\bwhy\b'), ("let's", r"\blet'?s\b"), ('fix', r'\bfix\b'),
          ('continue', r'\bcontinue\b|\bgo on\b'), ('ok', r'^\s*(ok|okay)\b'), ('hi', r'^\s*(hi|hello|hey)\b')]
HABITR = [(k, re.compile(rx, re.I | re.M)) for k, rx in HABITS]
WORD = re.compile(r"[a-zа-яё']+", re.I)


def clean_for_tone(t):
    t = re.sub(r'<pasted_content[^>]*>.*?</pasted_content>', ' ', t, flags=re.S)
    t = re.sub(r'```.*?```', ' ', t, flags=re.S)
    t = re.sub(r'(?m)^>.*$', ' ', t)
    return t if len(t) <= 1500 else ''


def parse_ts(s):
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s) / (1000 if s > 1e12 else 1)
    try:
        return dt.datetime.fromisoformat(str(s).replace('Z', '+00:00')).timestamp()
    except Exception:
        return None


def new_session(sid):
    return dict(sid=sid, title=None, project=None, cwd=None, stamps=[], prompts=[], images=0, interrupts=0,
                replies=0, reply_words=0, usage=[], tools=[], skills=Counter(), agents=Counter(), subfiles=0,
                edits=Counter(), lines_w=0, lines_e=0, created=set(), read=set(), domains=Counter(),
                compact=0, turns=[], commits=0, frames=set(), errors=0, thinking=0)


def merge_session(a, b):
    for k in ('stamps', 'prompts', 'usage', 'tools', 'turns'):
        a[k] += b[k]
    for k in ('images', 'interrupts', 'replies', 'reply_words', 'subfiles', 'lines_w', 'lines_e', 'compact', 'commits', 'errors', 'thinking'):
        a[k] += b[k]
    for k in ('skills', 'agents', 'edits', 'domains'):
        a[k].update(b[k])
    for k in ('created', 'read', 'frames'):
        a[k] |= b[k]
    for k in ('title', 'project', 'cwd'):
        if not a[k] and b[k]:
            a[k] = b[k]


# ======================= Claude Code =======================
SKIP_TAG = re.compile(r'<(command-|local-command|system-reminder|task-notification|bash-|side-sessions|ci-monitor|user-memory|scheduled|pasted)')


def tool_key(name, inp):
    """Ключ инструмента для счёта: имя или сервер коннектора."""
    if name.startswith('mcp__'):
        p = name.split('__')
        return 'mcp:' + p[1], (p[2] if len(p) > 2 else '')
    return name, ''


def cc_file(path):
    is_sub = '/subagents/' in path or os.path.basename(path).startswith('agent-')
    S = {}
    seen = set()
    idkey = {}
    cur = dict(n=0, t0=None, t1=None)

    def ses(sid):
        if sid not in S:
            S[sid] = new_session(sid)
        return S[sid]
    bad = 0
    try:
        fh = open(path, 'rb')
    except Exception:
        return {}, 'unreadable', 0
    title = None
    with fh:
        for raw in fh:
            try:
                r = json.loads(raw)
            except Exception:
                if raw.strip():
                    bad += 1
                continue
            t = r.get('type')
            sid = r.get('sessionId')
            if not sid:
                continue
            if t in ('custom-title', 'agent-name'):
                tt = r.get('customTitle') or r.get('agentName')
                if tt and (t == 'custom-title' or not ses(sid)['title']):
                    ses(sid)['title'] = tt
                continue
            if t == 'frame-link' and r.get('frameUrl'):
                ses(sid)['frames'].add(r['frameUrl'])
                continue
            if t == 'system' and r.get('subtype') == 'compact_boundary':
                ses(sid)['compact'] += 1
                continue
            if t not in ('user', 'assistant'):
                continue
            ts = parse_ts(r.get('timestamp'))
            if not ts:
                continue
            s = ses(sid)
            if not s['cwd'] and r.get('cwd'):
                s['cwd'] = r['cwd']
            if is_sub:
                s['subfiles'] = 1
            else:
                s['stamps'].append(ts)
            msg = r.get('message') or {}
            c = msg.get('content')
            if t == 'user':
                if isinstance(c, list):
                    tr = [b for b in c if isinstance(b, dict) and b.get('type') == 'tool_result']
                    if tr:
                        for b in tr:
                            if b.get('is_error'):
                                s['errors'] += 1
                                k = idkey.get(b.get('tool_use_id'))
                                if k:
                                    s['tools'].append((ts, k[0], k[1], 1))
                        continue
                    text = '\n'.join(b.get('text', '') for b in c if isinstance(b, dict) and b.get('type') == 'text')
                    imgs = sum(1 for b in c if isinstance(b, dict) and b.get('type') == 'image')
                else:
                    text, imgs = (c if isinstance(c, str) else ''), 0
                if is_sub or r.get('isSidechain') or r.get('isMeta') or r.get('isCompactSummary'):
                    continue
                st = text.lstrip()
                if st.startswith('[Request interrupted'):
                    s['interrupts'] += 1
                    continue
                if not st or (st.startswith('<') and SKIP_TAG.match(st)) or st.startswith('Caveat:'):
                    continue
                s['images'] += imgs
                if cur['n']:
                    s['turns'].append((cur['t0'], cur['n'], cur['t1'] - cur['t0']))
                cur = dict(n=0, t0=ts, t1=ts)
                s['prompts'].append((ts, text))
            else:
                model = msg.get('model') or '?'
                mid = msg.get('id')
                blocks = c if isinstance(c, list) else []
                if mid and mid not in seen and model != '<synthetic>':
                    seen.add(mid)
                    u = msg.get('usage') or {}
                    s['usage'].append((ts, model, u.get('input_tokens') or 0, u.get('output_tokens') or 0,
                                       u.get('cache_read_input_tokens') or 0, u.get('cache_creation_input_tokens') or 0, is_sub))
                    if not is_sub:
                        s['replies'] += 1
                for b in blocks:
                    if not isinstance(b, dict):
                        continue
                    bt = b.get('type')
                    if bt == 'text' and not is_sub:
                        s['reply_words'] += len(WORD.findall(b.get('text') or ''))
                    elif bt == 'thinking':
                        s['thinking'] += 1
                    if bt != 'tool_use':
                        continue
                    name = b.get('name') or '?'
                    inp = b.get('input') or {}
                    key, sub = tool_key(name, inp)
                    idkey[b.get('id')] = (key, sub)
                    s['tools'].append((ts, key, sub, 0))
                    if not is_sub and cur['t0']:
                        cur['n'] += 1
                        cur['t1'] = ts
                    fp = inp.get('file_path') or inp.get('notebook_path')
                    if name == 'Skill':
                        s['skills'][str(inp.get('skill', '?')).split(':')[-1]] += 1
                    elif name in ('Agent', 'Task'):
                        s['agents'][inp.get('subagent_type') or 'general-purpose'] += 1
                    elif name == 'Write' and fp:
                        s['edits'][fp] += 1
                        s['created'].add(fp)
                        s['lines_w'] += (inp.get('content') or '').count('\n') + 1
                    elif name in ('Edit', 'MultiEdit', 'NotebookEdit') and fp:
                        s['edits'][fp] += 1
                        if name == 'MultiEdit':
                            s['lines_e'] += sum((e.get('new_string') or '').count('\n') + 1 for e in inp.get('edits') or [] if isinstance(e, dict))
                        else:
                            s['lines_e'] += (inp.get('new_string') or inp.get('new_source') or '').count('\n') + 1
                    elif name == 'Read' and fp:
                        s['read'].add(fp)
                    elif name == 'WebFetch':
                        d = urlparse(inp.get('url') or '').netloc.replace('www.', '')
                        if d:
                            s['domains'][d] += 1
                    elif name == 'Bash':
                        cmd = inp.get('command') or ''
                        if re.search(r'\bgit\b[^|;&]*\bcommit\b', cmd):
                            s['commits'] += 1
    if cur['n'] and S:
        list(S.values())[0]['turns'].append((cur['t0'], cur['n'], cur['t1'] - cur['t0']))
    return S, 'ok', bad


def cc_count(st, bad):
    if st == 'ok':
        COV['read'] += 1
    else:
        cov_skip('файл не открылся')
    COV['bad_lines'] += bad


def cc_sessions(root):
    files = glob.glob(os.path.join(root, '**', '*.jsonl'), recursive=True)
    uniq = {}
    for p in files:
        uniq.setdefault(os.path.realpath(p), p)
    files = sorted(uniq.values(), key=lambda p: -os.path.getsize(p))
    COV.update(unit='файлов', found=len(files))
    out = {}
    try:
        from multiprocessing import Pool
        with Pool(min(8, os.cpu_count() or 2)) as pool:
            parts = pool.imap_unordered(cc_file, files, chunksize=4)
            for i, (part, st, bad) in enumerate(parts):
                cc_count(st, bad)
                for sid, s in part.items():
                    if sid in out:
                        merge_session(out[sid], s)
                    else:
                        out[sid] = s
                if i % 500 == 0:
                    print(f'  файлов {i}/{len(files)}', file=sys.stderr, flush=True)
    except Exception as e:
        print('  параллельно не вышло, читаю по одному:', e, file=sys.stderr)
        COV['read'] = 0; COV['skipped'] = _C(); COV['bad_lines'] = 0; out = {}
        for p in files:
            part, st, bad = cc_file(p)
            cc_count(st, bad)
            for sid, s in part.items():
                if sid in out:
                    merge_session(out[sid], s)
                else:
                    out[sid] = s
    return list(out.values()), len(files)


# ======================= Codex =======================
def zst_tool():
    """Чем распаковывать .zst: модуль zstandard, бинарь zstd или ничем."""
    try:
        import zstandard  # noqa
        return 'zstandard'
    except ImportError:
        pass
    for z in ('zstd', '/opt/homebrew/bin/zstd', '/usr/local/bin/zstd'):
        try:
            subprocess.run([z, '--version'], capture_output=True, check=True)
            return z
        except Exception:
            continue
    return None


def read_lines(path):
    if path.endswith('.zst'):
        try:
            import zstandard
            with open(path, 'rb') as f:
                data = zstandard.ZstdDecompressor().stream_reader(f).read()
            return data.decode('utf-8', 'replace').splitlines()
        except ImportError:
            for z in ('zstd', '/opt/homebrew/bin/zstd', '/usr/local/bin/zstd'):
                try:
                    return subprocess.run([z, '-dc', path], capture_output=True, check=True).stdout.decode('utf-8', 'replace').splitlines()
                except Exception:
                    continue
            return None
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return f.readlines()
    except Exception:
        return None


def codex_sessions(root):
    files = glob.glob(os.path.join(root, 'sessions', '**', '*.jsonl*'), recursive=True) + \
        glob.glob(os.path.join(root, 'archived_sessions', '*.jsonl*'))
    names = {}
    idx = os.path.join(root, 'session_index.jsonl')
    if os.path.exists(idx):
        for l in open(idx, encoding='utf-8', errors='replace'):
            try:
                r = json.loads(l)
                names[r.get('id')] = r.get('thread_name')
            except Exception:
                pass
    COV.update(unit='файлов', found=len(files))
    nz = sum(1 for f in files if f.endswith('.zst'))
    if nz and not zst_tool():
        COV['notes'].append(f'Не прочитано {ru(nz, "архив", "архива", "архивов")} .zst из {len(files)} файлов: нет распаковщика zstd. Поставь zstd (brew install zstd) или pip install zstandard и запусти заново.')
        print(f'  ВНИМАНИЕ: {nz} из {len(files)} файлов — архивы .zst, а распаковщика нет. Они будут пропущены.', file=sys.stderr)
    out = {}
    for path in files:
        s = None
        model = '?'
        cur = dict(n=0, t0=None, t1=None)
        calls = {}
        lines = read_lines(path)
        if lines is None:
            cov_skip('архив .zst без распаковщика' if path.endswith('.zst') else 'файл не открылся')
            continue
        COV['read'] += 1
        for l in lines:
            try:
                r = json.loads(l)
            except Exception:
                if l.strip():
                    COV['bad_lines'] += 1
                continue
            t = r.get('type')
            p = r.get('payload') or {}
            ts = parse_ts(r.get('timestamp'))
            if t == 'session_meta':
                sid = p.get('id') or p.get('session_id') or os.path.basename(path)
                s = out.get(sid) or new_session(sid)
                out[sid] = s
                s['cwd'] = s['cwd'] or p.get('cwd')
                s['title'] = s['title'] or names.get(sid)
                continue
            if s is None:
                sid = os.path.basename(path)
                s = out[sid] = new_session(sid)
            if ts:
                s['stamps'].append(ts)
            pt = p.get('type')
            if t == 'turn_context':
                model = p.get('model') or model
                s['cwd'] = s['cwd'] or p.get('cwd')
            elif t == 'event_msg' and pt == 'thread_settings_applied':
                model = (p.get('thread_settings') or {}).get('model') or model
            elif t == 'event_msg' and pt == 'item_completed':
                it = p.get('item') or {}
                if it.get('type') == 'UserMessage':
                    text = '\n'.join(x.get('text', '') for x in it.get('content') or [] if isinstance(x, dict) and x.get('type') == 'text')
                    s['images'] += sum(1 for x in it.get('content') or [] if isinstance(x, dict) and 'image' in str(x.get('type')))
                    if text.strip():
                        if cur['n']:
                            s['turns'].append((cur['t0'], cur['n'], cur['t1'] - cur['t0']))
                        cur = dict(n=0, t0=ts, t1=ts)
                        s['prompts'].append((ts, text))
            elif t == 'event_msg' and pt == 'user_message':  # старый формат
                text = p.get('message') or ''
                if text.strip():
                    cur = dict(n=0, t0=ts, t1=ts)
                    s['prompts'].append((ts, text))
            elif t == 'event_msg' and pt == 'turn_aborted':
                s['interrupts'] += 1
            elif t == 'event_msg' and pt == 'context_compacted':
                s['compact'] += 1
            elif t == 'token_usage_record':
                u = p.get('usage') or {}
                inp, cr = u.get('input_tokens') or 0, u.get('cached_input_tokens') or 0
                s['usage'].append((ts, model, max(inp - cr, 0), u.get('output_tokens') or 0, cr, u.get('cache_write_input_tokens') or 0, False))
            elif t == 'response_item' and pt == 'message' and p.get('role') == 'assistant':
                s['replies'] += 1
                s['reply_words'] += sum(len(WORD.findall(x.get('text') or '')) for x in p.get('content') or [] if isinstance(x, dict))
            elif t == 'response_item' and pt == 'reasoning':
                s['thinking'] += 1
            elif t == 'response_item' and pt in ('function_call', 'custom_tool_call', 'web_search_call', 'local_shell_call'):
                name = p.get('name') or pt
                arg = p.get('arguments') or p.get('input') or ''
                inner = re.findall(r'tools\.([\w]+)\s*\(', arg) if name == 'exec' else []
                for n in (inner or [name]):
                    key, sub = tool_key(n, {})
                    s['tools'].append((ts, key, sub, 0))
                    if cur['t0']:
                        cur['n'] += 1
                        cur['t1'] = ts
                    if n == 'apply_patch' and arg:
                        pa = arg.replace('\\n', '\n') if '\\n' in arg else arg
                        for kind, fp in re.findall(r'\*\*\* (Add|Update) File: ([^\n"\'`\\]+)', pa):
                            fp = fp.strip()
                            s['edits'][fp] += 1
                            if kind == 'Add':
                                s['created'].add(fp)
                        s['lines_e'] += len(re.findall(r'(?m)^\+(?!\+\+)', pa))
                    if re.search(r'\bgit\b[^|;&\n]*\bcommit\b', arg):
                        s['commits'] += 1
                    if n in ('spawn_agent',):
                        s['agents']['subagent'] += 1
                calls[p.get('call_id')] = name
            elif t == 'response_item' and pt in ('function_call_output', 'custom_tool_call_output'):
                o = p.get('output')
                txt = o if isinstance(o, str) else json.dumps(o, ensure_ascii=False)[:2000]
                if re.search(r'"?exit_code"?\s*[:=]\s*[1-9]|Process exited with code [1-9]|"success"\s*:\s*false', txt[:2000]):
                    s['errors'] += 1
        if s is not None and cur['n']:
            s['turns'].append((cur['t0'], cur['n'], cur['t1'] - cur['t0']))
    return list(out.values()), len(files)


# ======================= выгрузки claude.ai и ChatGPT =======================
def load_export(path):
    """Возвращает (conversations, projects{id:name})."""
    path = os.path.expanduser(path)
    projects = {}
    if path.endswith('.zip'):
        try:
            z = zipfile.ZipFile(path)
            broken = z.testzip()
        except zipfile.BadZipFile:
            sys.exit(f'Архив {os.path.basename(path)} не открывается: он повреждён или не докачан. Скачай выгрузку заново.')
        if broken:
            sys.exit(f'Архив повреждён: файл {broken} внутри не сходится по контрольной сумме. Скачай выгрузку заново.')
        nm = [n for n in z.namelist() if n.endswith('conversations.json')]
        if not nm:
            sys.exit('В архиве нет conversations.json')
        if len(nm) > 1:
            COV['notes'].append(f'В архиве несколько conversations.json ({len(nm)}), взят самый большой.')
            nm.sort(key=lambda n: -z.getinfo(n).file_size)
        try:
            conv = json.loads(z.read(nm[0]))
        except Exception as e:
            sys.exit(f'conversations.json не читается как JSON ({e}). Похоже, файл обрезан — скачай выгрузку заново.')
        pj = [n for n in z.namelist() if n.endswith('projects.json')]
        if pj:
            try:
                for p in json.loads(z.read(pj[0])):
                    projects[p.get('uuid')] = p.get('name')
            except Exception:
                pass
        return conv, projects
    if os.path.isdir(path):
        conv = json.load(open(os.path.join(path, 'conversations.json')))
        pp = os.path.join(path, 'projects.json')
        if os.path.exists(pp):
            for p in json.load(open(pp)):
                projects[p.get('uuid')] = p.get('name')
        return conv, projects
    return json.load(open(path)), projects


def check_export(conv):
    """Проверка до сборки: выгрузка — список чатов, и чаты в нём узнаются."""
    if isinstance(conv, dict):
        conv = conv.get('conversations') or conv.get('items') or []
    if not isinstance(conv, list) or not conv:
        sys.exit('В conversations.json нет списка чатов. Это не та выгрузка или она пустая.')
    return conv


def export_kind(conv):
    c = conv[0] if conv else {}
    if 'chat_messages' in c:
        return 'claude-web'
    if 'mapping' in c:
        return 'chatgpt-web'
    return None


def web_count(out, conv):
    COV.update(unit='чатов', found=len(conv), read=0)
    for s in out:
        if s['prompts']:
            COV['read'] += 1
        elif s['stamps'] or s['replies']:
            cov_skip('без сообщений человека')
        else:
            cov_skip('пустые или без дат')


def claude_web_sessions(conv, projects):
    out = []
    for c in conv:
        if not isinstance(c, dict):
            continue
        s = new_session(c.get('uuid'))
        s['title'] = c.get('name') or None
        pid = c.get('project_uuid') or (c.get('project') or {}).get('uuid') if isinstance(c.get('project'), dict) else c.get('project_uuid')
        s['project'] = projects.get(pid) if pid else None
        model = c.get('model') or 'claude'
        cur = dict(n=0, t0=None, t1=None)
        for m in c.get('chat_messages') or []:
            ts = parse_ts(m.get('created_at'))
            if not ts:
                continue
            s['stamps'].append(ts)
            content = m.get('content') or []
            if m.get('sender') == 'human':
                text = m.get('text') or '\n'.join(b.get('text', '') for b in content if isinstance(b, dict) and b.get('type') == 'text')
                s['images'] += len(m.get('files') or []) + len(m.get('attachments') or [])
                if text.strip():
                    if cur['n']:
                        s['turns'].append((cur['t0'], cur['n'], cur['t1'] - cur['t0']))
                    cur = dict(n=0, t0=ts, t1=ts)
                    s['prompts'].append((ts, text))
            else:
                s['replies'] += 1
                s['usage'].append((ts, model, 0, 0, 0, 0, False))
                txt = m.get('text') or ' '.join(b.get('text', '') for b in content if isinstance(b, dict) and b.get('type') == 'text')
                s['reply_words'] += len(WORD.findall(txt))
                for b in content:
                    if isinstance(b, dict) and b.get('type') == 'tool_use':
                        n = b.get('name') or '?'
                        s['tools'].append((ts, n, '', 0))
                        cur['n'] += 1
                        cur['t1'] = ts
                        inp = b.get('input') or {}
                        if n == 'web_fetch' and isinstance(inp, dict):
                            d = urlparse(inp.get('url') or '').netloc.replace('www.', '')
                            if d:
                                s['domains'][d] += 1
                    elif isinstance(b, dict) and b.get('type') == 'tool_result' and b.get('is_error'):
                        s['errors'] += 1
                    elif isinstance(b, dict) and b.get('type') == 'thinking':
                        s['thinking'] += 1
        if cur['n']:
            s['turns'].append((cur['t0'], cur['n'], cur['t1'] - cur['t0']))
        out.append(s)
    web_count(out, conv)
    return out


def chatgpt_sessions(conv):
    out = []
    for c in conv:
        if not isinstance(c, dict):
            continue
        s = new_session(c.get('id') or c.get('conversation_id') or str(len(out)))
        s['title'] = c.get('title') or None
        if c.get('gizmo_id') and str(c.get('gizmo_type') or '') == 'snorlax':
            s['project'] = 'проект ' + c['gizmo_id'][-4:]
        nodes = [n.get('message') for n in (c.get('mapping') or {}).values() if n.get('message')]
        nodes.sort(key=lambda m: m.get('create_time') or 0)
        cur = dict(n=0, t0=None, t1=None)
        for m in nodes:
            ts = parse_ts(m.get('create_time'))
            role = (m.get('author') or {}).get('role')
            meta = m.get('metadata') or {}
            if not ts or meta.get('is_visually_hidden_from_conversation'):
                continue
            ct = m.get('content') or {}
            parts = ct.get('parts') or []
            text = '\n'.join(p for p in parts if isinstance(p, str))
            s['stamps'].append(ts)
            if role == 'user':
                if ct.get('content_type') not in ('text', 'multimodal_text'):
                    continue
                s['images'] += sum(1 for p in parts if isinstance(p, dict))
                if text.strip():
                    if cur['n']:
                        s['turns'].append((cur['t0'], cur['n'], cur['t1'] - cur['t0']))
                    cur = dict(n=0, t0=ts, t1=ts)
                    s['prompts'].append((ts, text))
            elif role == 'assistant':
                if ct.get('content_type') == 'text' and text.strip():
                    s['replies'] += 1
                    s['reply_words'] += len(WORD.findall(text))
                    s['usage'].append((ts, meta.get('model_slug') or meta.get('default_model_slug') or 'gpt', 0, 0, 0, 0, False))
                elif ct.get('content_type') == 'code' or m.get('recipient') not in (None, 'all'):
                    n = m.get('recipient') or 'python'
                    s['tools'].append((ts, n.split('.')[0] if n.startswith('dalle') is False else n, '', 0))
                    if cur['t0']:
                        cur['n'] += 1
                        cur['t1'] = ts
                elif ct.get('content_type') in ('thoughts', 'reasoning_recap'):
                    s['thinking'] += 1
            elif role == 'tool':
                n = (m.get('author') or {}).get('name') or 'tool'
                if n in ('dalle.text2im', 'image_gen', 't2uay3k.sj1i4kz') or any(isinstance(p, dict) and 'image' in str(p.get('content_type', '')) for p in parts):
                    s['tools'].append((ts, 'image_gen', '', 0))
                for r in (meta.get('search_result_groups') or []):
                    d = (r.get('domain') or '').replace('www.', '')
                    if d:
                        s['domains'][d] += 1
        if cur['n']:
            s['turns'].append((cur['t0'], cur['n'], cur['t1'] - cur['t0']))
        out.append(s)
    web_count(out, conv)
    return out


# ======================= проекты =======================
_gitroot = {}


def project_of(s, source):
    if s['project']:
        return s['project']
    t = s['title'] or ''
    m = re.match(r'^\s*\d{1,2}\.\d{1,2}\s*\|\s*(.+?)\s*\|\s*(.+?)\s*$', t)
    if m:
        p = m.group(2)
        return p[:1].upper() + p[1:]
    cwd = s['cwd']
    if not cwd:
        return None
    if cwd.startswith(('/private/', '/tmp', '/var/folders')) or 'scratch' in cwd:
        return 'временные папки'
    if os.path.normpath(cwd) == HOME:
        return 'домашняя папка'
    if cwd not in _gitroot:
        d, root = cwd, None
        for _ in range(8):
            if os.path.exists(os.path.join(d, '.git')):
                root = d
                break
            nd = os.path.dirname(d)
            if nd == d or nd == HOME:
                break
            d = nd
        _gitroot[cwd] = os.path.basename(root or cwd.rstrip('/'))
    return _gitroot[cwd]


def task_of(s):
    t = s['title'] or ''
    m = re.match(r'^\s*\d{1,2}\.\d{1,2}\s*\|\s*(.+?)\s*\|', t)
    if m:
        return m.group(1)
    return t.strip()[:60] or None


# ======================= сводка =======================
def build(sessions, source, nfiles, since=None, until=None):
    loc = lambda ts: dt.datetime.fromtimestamp(ts)
    day = lambda ts: loc(ts).strftime('%Y-%m-%d')
    allts = sorted(ts for s in sessions for ts, _ in s['prompts'])
    if not allts:
        sys.exit('Не нашёл ни одного сообщения — проверь источник.')
    last = loc(allts[-1])
    lo = dt.datetime.fromisoformat(since).timestamp() if since else dt.datetime(last.year, 1, 1).timestamp()
    hi = dt.datetime.fromisoformat(until).timestamp() + 86400 if until else 1e12
    inr = lambda ts: ts is not None and lo <= ts < hi
    with_prompts = sum(1 for s in sessions if s['prompts'])
    years = _C(loc(ts).year for s in sessions for ts, _ in s['prompts'][:1])

    for s in sessions:
        s['prompts'] = [p for p in s['prompts'] if inr(p[0])]
        s['usage'] = [u for u in s['usage'] if inr(u[0])]
        s['tools'] = [t for t in s['tools'] if inr(t[0])]
        s['stamps'] = sorted(x for x in s['stamps'] if inr(x))
        s['turns'] = [t for t in s['turns'] if inr(t[0])]
    live = [s for s in sessions if s['prompts'] or s['usage'] or s['tools']]
    chats = [s for s in live if s['prompts']]
    P = sorted(((ts, txt, s) for s in chats for ts, txt in s['prompts']), key=lambda x: x[0])
    d0, d1 = day(P[0][0]), day(P[-1][0])
    skipped = sum(COV['skipped'].values())
    cov = dict(unit=COV['unit'], found=COV['found'], read=COV['read'], skipped=dict(COV['skipped']), bad_lines=COV['bad_lines'],
               chats_all=with_prompts, chats_period=len(chats), out_of_period=with_prompts - len(chats),
               years={str(k): v for k, v in sorted(years.items())}, notes=list(COV['notes']))
    warn = []
    zst_only = set(COV['skipped']) == {'архив .zst без распаковщика'} and COV['notes']
    if COV['found'] and skipped / COV['found'] > 0.02 and not zst_only:
        warn.append(f"не прочитано {skipped} из {COV['found']} {COV['unit']}: " + ', '.join(f'{k} — {v}' for k, v in COV['skipped'].most_common()))
    if COV['bad_lines'] > 50:
        warn.append(f"{COV['bad_lines']} строк в логах не разобрались")
    if with_prompts and cov['out_of_period'] / with_prompts > 0.3:
        warn.append(f"за период {d0} — {d1} в отчёт попало {ru(len(chats), 'чат', 'чата', 'чатов')} из {with_prompts}"
                    + (' (по годам: ' + ', '.join(f'{y} — {n}' for y, n in sorted(years.items())) + ')' if len(years) > 1 else '')
                    + '. Другой период — ключи --since и --until')
    # локальные логи не с начала года: раньше их на диске нет, а не «не было работы»
    if not since and source in ('claude-code', 'codex'):
        first = dt.datetime.fromisoformat(d0)
        if (first - dt.datetime(first.year, 1, 1)).days > 31:
            why = ('либо работы раньше не было, либо Claude Code удалил старые логи (настройка cleanupPeriodDays в ~/.claude/settings.json, по умолчанию 30 дней)'
                   if source == 'claude-code' else 'либо работы раньше не было, либо сессии Codex с этого компьютера удалены')
            warn.append(f"логи есть только с {d0[8:10]}.{d0[5:7]}: {why}. Год собран с этой даты")
    warn += COV['notes']
    cov['warn'] = warn
    cov['ok'] = not warn

    # --- деньги ---
    cost_known = cost_all = 0
    for s in live:
        s['cost'] = s['cost_sub'] = 0.0
        s['maxctx'] = 0
        for ts, m, i, o, cr, cw, sub in s['usage']:
            p = price(m)
            tokens = i + o + cr + cw
            cost_all += tokens
            s['maxctx'] = max(s['maxctx'], i + cr + cw)
            if p:
                c = (i * p[0] + o * p[1] + cr * p[2] + cw * p[3]) / 1e6
                s['cost'] += c
                if sub:
                    s['cost_sub'] += c
                cost_known += tokens
    tok = Counter()
    for s in live:
        for ts, m, i, o, cr, cw, sub in s['usage']:
            tok['inp'] += i; tok['out'] += o; tok['cr'] += cr; tok['cw'] += cw
    has_tokens = sum(tok.values()) > 0
    has_cost = has_tokens and cost_all and cost_known / cost_all > .5
    total = sum(s['cost'] for s in live) if has_cost else None

    # --- время ---
    days = Counter(day(ts) for ts, _, _ in P)
    months = Counter(loc(ts).strftime('%Y-%m') for ts, _, _ in P)
    wdhour = Counter(f'{loc(ts).weekday()}-{loc(ts).hour}' for ts, _, _ in P)
    hours_msgs = [0] * 24
    for ts, _, _ in P:
        hours_msgs[loc(ts).hour] += 1
    ds = sorted(dt.date.fromisoformat(x) for x in days)
    best, bs, be, cur, s0 = 1, ds[0], ds[0], 1, ds[0]
    for a, b in zip(ds, ds[1:]):
        cur = cur + 1 if (b - a).days == 1 else 1
        if cur == 1:
            s0 = b
        if cur > best:
            best, bs, be = cur, s0, b
    active = 0
    for s in chats:
        st = s['stamps']
        s['active'] = sum(min(y - x, 300) for x, y in zip(st, st[1:])) / 3600
        s['wall'] = (st[-1] - st[0]) / 3600 if st else 0
        active += s['active']

    # --- слова ---
    words = sum(len(WORD.findall(t)) for _, t, _ in P)
    longest = max(len(WORD.findall(t)) for _, t, _ in P)
    habits = Counter()
    tone = {c: Counter() for c in LEXR}
    tone_tot = Counter()
    tone_mon = defaultdict(Counter)
    corr = Counter()
    for ts, txt, s in P:
        for k, rx in HABITR:
            if rx.search(txt):
                habits[k] += 1
        t = clean_for_tone(txt)
        mo = loc(ts).strftime('%Y-%m')
        tone_mon[mo]['n'] += 1
        s.setdefault('tone', Counter())['n'] += 1
        for c, lst in LEXR.items():
            hit = False
            for k, rx in lst:
                if t and rx.search(t):
                    tone[c][k] += 1
                    hit = True
            if hit:
                tone_tot[c] += 1
                tone_mon[mo][c] += 1
                s['tone'][c] += 1
        if CORR.search(t):
            corr['bad'] += 1
            s['tone']['bad'] += 1
        if GOOD.search(t):
            corr['good'] += 1
    mat = sum(tone['scold'][k] for k in ('хуйня', 'хуй', 'пиздец', 'блять', 'ебануто', 'fuck', 'shit'))
    lang = 'ru' if sum(1 for _, t, _ in P if re.search('[а-яё]', t, re.I)) >= len(P) / 2 else 'en'

    # --- инструменты ---
    tools = Counter()
    mcp = Counter()
    mcp_tool = defaultdict(Counter)
    terr = Counter()
    tuse = Counter()
    first = {}
    week0 = dt.date.fromisoformat(d0)
    week0 -= dt.timedelta(days=week0.weekday())
    nweeks = (dt.date.fromisoformat(d1) - week0).days // 7 + 1
    tl = defaultdict(lambda: [0] * nweeks)
    for s in live:
        for ts, key, sub, err in s['tools']:
            if err:
                terr[key] += 1
                continue
            tuse[key] += 1
            if key.startswith('mcp:'):
                mcp[key[4:]] += 1
                mcp_tool[key[4:]][sub] += 1
            if key not in first or ts < first[key]:
                first[key] = ts
            w = (loc(ts).date() - week0).days // 7
            if 0 <= w < nweeks:
                tl[key][w] += 1

    def tlabel(key):
        if key.startswith('mcp:'):
            srv = key[4:]
            top = mcp_tool[srv].most_common(1)
            return mcp_label(srv, top[0][0] if top else None)
        return TOOLN.get(key, key)
    lab_tools = Counter()
    for k, v in tuse.items():
        if k in HIDDEN:
            continue
        lab_tools['Коннекторы (MCP)' if k.startswith('mcp:') else tlabel(k)] += v
    lab_mcp = Counter()
    for srv, v in mcp.items():
        lab_mcp[tlabel('mcp:' + srv)] += v
    lab_tl = defaultdict(lambda: [0] * nweeks)
    for k, row in tl.items():
        lb = tlabel(k)
        lab_tl[lb] = [a + b for a, b in zip(lab_tl[lb], row)]
    lab_err = defaultdict(lambda: [0, 0])
    for k in set(tuse) | set(terr):
        lb = tlabel(k)
        lab_err[lb][0] += terr[k]
        lab_err[lb][1] += tuse[k]
    terr_rows = sorted(([k, e, n, round(e / n * 100, 1)] for k, (e, n) in lab_err.items() if n >= 30 and e), key=lambda r: -r[3])[:10]
    lab_first = {}
    for k, ts in first.items():
        lb = tlabel(k)
        if lb not in lab_first or ts < lab_first[lb]:
            lab_first[lb] = ts
    t_start = dt.datetime.fromisoformat(d0).timestamp() + 7 * 86400
    milestones = [[day(ts), lb] for lb, ts in sorted(lab_first.items(), key=lambda x: x[1])
                  if ts >= t_start and lab_tools.get(lb, 0) + lab_mcp.get(lb, 0) >= 5 and lb not in HIDDEN]

    tool_calls = sum(tuse.values())
    skills = Counter(); agents = Counter(); edits = Counter(); domains = Counter()
    created, readf = set(), set()
    for s in live:
        skills.update(s['skills']); agents.update(s['agents']); edits.update(s['edits']); domains.update(s['domains'])
        created |= s['created']; readf |= s['read']

    def short_path(p):
        parts = p.replace(HOME, '~').split('/')
        return '/'.join(parts[-2:]) if len(parts) > 2 else p
    areas = Counter()
    for fp, n in edits.items():
        if fp.startswith(('/private/', '/tmp', '/var/folders')):
            areas['временные файлы'] += n
            continue
        parts = os.path.dirname(fp.replace(HOME + '/', '')).split('/')
        while parts and parts[0] in ('Documents', 'Desktop', 'Developer', 'Projects', 'projects', 'code', 'src', 'dev', 'work', 'repos', 'git'):
            parts = parts[1:]
        areas['/'.join(parts[:2]) or 'домашняя папка'] += n

    # --- проекты ---
    for s in chats:
        s['proj'] = project_of(s, source)
        s['task'] = task_of(s)
    canon = defaultdict(Counter)
    for s in chats:
        if s['proj']:
            canon[s['proj'].lower()][s['proj']] += 1
    for s in chats:
        if s['proj']:
            s['proj'] = canon[s['proj'].lower()].most_common(1)[0][0]
    pr = defaultdict(lambda: dict(cost=0.0, n=0, act=0.0, prompts=0, tools=0, subs=0, bad=0, weeks=[0] * nweeks, files=Counter(),
                                  skills=Counter(), chats=[], first=None, last=None))
    for s in chats:
        name = s['proj'] or 'без проекта'
        x = pr[name]
        x['cost'] += s.get('cost', 0); x['n'] += 1; x['act'] += s['active']; x['prompts'] += len(s['prompts'])
        x['tools'] += len(s['tools']); x['subs'] += sum(s['agents'].values()); x['bad'] += s.get('tone', {}).get('bad', 0)
        x['files'].update({short_path(k): v for k, v in s['edits'].items()}); x['skills'].update(s['skills'])
        d = day(s['prompts'][0][0])
        x['chats'].append([d, s['task'] or f'чат от {d[8:10]}.{d[5:7]}', round(s.get('cost', 0))])
        x['first'] = min(x['first'] or d, d); x['last'] = max(x['last'] or d, d)
        w = (loc(s['prompts'][0][0]).date() - week0).days // 7
        if 0 <= w < nweeks:
            x['weeks'][w] += s.get('cost', 0) if has_cost else len(s['prompts'])
    key = 'cost' if has_cost else 'prompts'
    named = {k: v for k, v in pr.items() if k not in ('без проекта',)}
    projects = sorted(({'name': k, 'cost': round(v['cost']), 'n': v['n'], 'act': round(v['act']), 'prompts': v['prompts'], 'tools': v['tools']}
                       for k, v in named.items()), key=lambda p: -p[key])
    pcards = {}
    for p in projects[:3]:
        v = pr[p['name']]
        v['chats'].sort(key=lambda c: -c[2] if has_cost else 0)
        pcards[p['name']] = dict(subs=v['subs'], use=v['tools'], bad=v['bad'], prompts=v['prompts'], first=v['first'], last=v['last'],
                                 weeks=[round(x) for x in v['weeks']], files=v['files'].most_common(6), skills=v['skills'].most_common(6),
                                 chats=v['chats'][:6])
    timeline_rows = [[p['name'], [round(x) for x in pr[p['name']]['weeks']]] for p in projects[:10]]
    perr = sorted(({'name': k, 'prompts': v['prompts'], 'bad': round(v['bad'] / v['prompts'] * 100) if v['prompts'] else 0}
                   for k, v in named.items() if v['prompts'] >= 40), key=lambda p: -p['bad'])[:10]
    tone_proj = []
    for k, v in named.items():
        T = Counter()
        for s in chats:
            if (s['proj'] or 'без проекта') == k:
                T.update(s.get('tone', {}))
        if T['n'] >= 40:
            tone_proj.append({'name': k, 'n': T['n'], **{c: round(T[c] / T['n'] * 100, 1) for c in ('praise', 'press', 'scold')}})
    tone_proj.sort(key=lambda p: -p['n'])

    # --- рекорды ---
    def rec(field, val):
        s = max(chats, key=val)
        return {'task': s['task'] or s['proj'] or 'без названия', 'proj': s['proj'], 'date': day(s['prompts'][0][0]), field: val(s)}
    R = {
        'prompts': rec('prompts', lambda s: len(s['prompts'])),
        'tools': rec('tools', lambda s: len(s['tools'])),
        'act': rec('act', lambda s: round(s['active'], 1)),
        'wall': rec('wall', lambda s: round(s['wall'], 1)),
        'maxturn': rec('maxturn', lambda s: max([t[1] for t in s['turns']] or [0])),
        'agents': rec('agents', lambda s: sum(s['agents'].values())),
        'compact': rec('compact', lambda s: s['compact']),
    }
    if has_cost:
        R['cost'] = rec('cost', lambda s: round(s['cost']))
        rc = max(chats, key=lambda s: s['cost'])
        R['cost'].update(act=round(rc['active'], 1), agents=sum(rc['agents'].values()), compact=rc['compact'], tools=len(rc['tools']))
    if has_tokens:
        R['ctx'] = rec('ctx', lambda s: s['maxctx'])
    turns = [t for s in chats for t in s['turns']]
    turn_max = max(turns, key=lambda t: t[1]) if turns else None

    # --- деньги по дням и часам ---
    out = dict(meta={}, period=[d0, d1], sessions=len(chats), sessions_all=len(live), prompts=len(P), words=words,
               images=sum(s['images'] for s in chats), interrupts=sum(s['interrupts'] for s in chats), longest_prompt=longest,
               days=dict(sorted(days.items())), months=dict(sorted(months.items())), wdhour=dict(wdhour),
               streak=[best, str(bs), str(be)], active_h=round(active),
               replies=sum(s['replies'] for s in chats), reply_words=sum(s['reply_words'] for s in chats),
               thinking=sum(s['thinking'] for s in live))
    mm = defaultdict(Counter)
    models = Counter()
    for s in live:
        for ts, m, i, o, cr, cw, sub in s['usage']:
            p = price(m)
            v = (i * p[0] + o * p[1] + cr * p[2] + cw * p[3]) / 1e6 if (has_cost and p) else 1
            if model_label(m) not in ('claude', 'gpt', '?') and 'auto-review' not in m:
                mm[loc(ts).strftime('%Y-%m')][model_label(m)] += v
            if 'auto-review' not in m and model_label(m) not in ('claude', 'gpt', '?'):
                models[model_label(m)] += 1
    out['models'] = dict(models.most_common())
    out['modelmonth'] = {k: {m: round(c, 1) for m, c in v.items()} for k, v in sorted(mm.items())}
    out['model_unit'] = 'cost' if has_cost else 'msgs'
    if has_tokens:
        out['tokens'] = dict(tok)
    if has_cost:
        dc = Counter(); hc = [0.0] * 24; rows = []
        for s in live:
            for ts, m, i, o, cr, cw, sub in s['usage']:
                p = price(m)
                if p:
                    c = (i * p[0] + o * p[1] + cr * p[2] + cw * p[3]) / 1e6
                    dc[day(ts)] += c; hc[loc(ts).hour] += c; rows.append((ts, c))
        rows.sort()
        bestv, bestt, j, acc = 0, None, 0, 0
        for i_, (ts, c) in enumerate(rows):
            acc += c
            while ts - rows[j][0] > 3600:
                acc -= rows[j][1]; j += 1
            if acc > bestv:
                bestv, bestt = acc, ts
        out.update(total=round(total), sub_share=round(sum(s['cost_sub'] for s in live) / total * 100) if total else 0,
                   daycost={k: round(v, 1) for k, v in sorted(dc.items())},
                   maxhour=[round(bestv), loc(bestt).strftime('%Y-%m-%dT%H:%M')] if bestt else None)
        costs = sorted(s['cost'] for s in chats)
        B = [('до $1', 0, 1), ('$1–10', 1, 10), ('$10–30', 10, 30), ('$30–100', 30, 100), ('от $100', 100, 1e12)]
        dist = dict(buckets=[[k, sum(1 for c in costs if a <= c < b), round(sum(c for c in costs if a <= c < b))] for k, a, b in B],
                    median_cost=round(statistics.median(costs), 1))
        night = sum(hc[0:6])
        out['hours'] = dict(cost=[round(x) for x in hc], night_share=round(night / total * 100) if total else 0)
    else:
        dist = {}
        out['hours'] = dict(msgs=hours_msgs, night_share=round(sum(hours_msgs[0:6]) / len(P) * 100))
    dist['median_min'] = round(statistics.median(s['active'] * 60 for s in chats))
    dist['n'] = len(chats)
    out['dist'] = dist
    out.update(
        tool_calls=tool_calls, tools=lab_tools.most_common(10), mcp=lab_mcp.most_common(10),
        skills=skills.most_common(10), agents=agents.most_common(8), subagents=sum(s['subfiles'] for s in live) or sum(agents.values()),
        lines_written=sum(s['lines_w'] for s in live), lines_edited=sum(s['lines_e'] for s in live),
        files_created=len(created), files_read=len(readf), files_touched=len(edits),
        tool_errors=sum(s['errors'] for s in live), compactions=sum(s['compact'] for s in live),
        commits=sum(s['commits'] for s in live),
        web=[tuse.get('WebSearch', 0) + tuse.get('web_search', 0) + tuse.get('web_search_call', 0) + tuse.get('web', 0) + tuse.get('browser', 0),
             tuse.get('WebFetch', 0) + tuse.get('web_fetch', 0)],
        turn_max=[dt.datetime.fromtimestamp(turn_max[0]).strftime('%Y-%m-%dT%H:%M'), turn_max[1], round(turn_max[2] / 60)] if turn_max else None,
        habits=habits.most_common(8), corr=dict(prompts=len(P), bad=corr['bad'], good=corr['good']),
        frames=len(set().union(*[s['frames'] for s in live])),
        projects=projects[:16], nproj=len(named), noname=pr['без проекта']['n'] if 'без проекта' in pr else 0,
        timeline=dict(start=str(week0), weeks=nweeks, rows=timeline_rows, unit=key),
        pcards=pcards, rec=R, edits=[[short_path(k), v] for k, v in edits.most_common(10)],
        areas=areas.most_common(10), domains=domains.most_common(12),
        coverage=cov, terr=terr_rows, tools_tl=dict(weeks=nweeks, rows=sorted(([k, v] for k, v in lab_tl.items()), key=lambda r: -sum(r[1]))[:10]),
        milestones=milestones[:20], perr=perr,
        words_tone=dict(cnt={c: [[k, v] for k, v in tone[c].most_common() if v] for c in tone}, tot=dict(tone_tot), mat=mat,
                        mon={k: dict(v) for k, v in sorted(tone_mon.items())}, proj=tone_proj[:10], n=len(P)),
    )
    THEME = {'claude-code': 'claude', 'claude-web': 'claude', 'codex': 'gpt', 'chatgpt-web': 'gpt'}[source]
    PROD = {'claude-code': ('Claude Code', 'Claude', 'Claude Wrapped'), 'claude-web': ('claude.ai', 'Claude', 'Claude Wrapped'),
            'codex': ('Codex', 'Codex', 'Codex Wrapped'), 'chatgpt-web': ('ChatGPT', 'ChatGPT', 'ChatGPT Wrapped')}[source]
    top_model = max(((m, sum(1 for s in live for u in s['usage'] if u[1] == m)) for m in {u[1] for s in live for u in s['usage']}), key=lambda x: x[1], default=(None, 0))[0]
    tp = price(top_model) if has_cost else None
    off = time.strftime('%z')
    out['meta'] = dict(source=source, theme=THEME, product=PROD[0], assistant=PROD[1], brand=PROD[2], lang=lang,
                       year=int(d1[:4]), files=nfiles, tz=f'UTC{off[0]}{int(off[1:3])}' + (f':{off[3:]}' if off[3:] != '00' else ''),
                       price=[model_label(top_model), *tp] if tp else None,
                       has=dict(tokens=has_tokens, cost=bool(has_cost), tools=tool_calls > 0, projects=len(projects) >= 3,
                                subagents=out['subagents'] > 0, skills=bool(skills), mcp=bool(mcp), files=bool(edits)),
                       generated=dt.datetime.now().strftime('%Y-%m-%dT%H:%M'))
    return out


def find_export():
    """Ищет выгрузку claude.ai или ChatGPT там, куда её обычно кладут."""
    dirs = ['/mnt/user-data/uploads', '/mnt/data', os.path.join(HOME, 'Downloads'), os.getcwd()]
    cands = []
    for d in dirs:
        for f in glob.glob(os.path.join(d, '*.zip')) + glob.glob(os.path.join(d, '**', 'conversations.json'), recursive=True):
            try:
                if f.endswith('.zip') and not any(n.endswith('conversations.json') for n in zipfile.ZipFile(f).namelist()):
                    continue
                cands.append((os.path.getmtime(f), f))
            except Exception:
                continue
    return max(cands)[1] if cands else None


def detect(args):
    if not args.input and not (os.environ.get('CLAUDECODE') or any(k.startswith(('CLAUDE_CODE_', 'CODEX_')) for k in os.environ)):
        if os.path.isdir('/mnt/user-data') or os.path.isdir('/mnt/data'):
            args.input = find_export()
            if not args.input:
                sys.exit('Это веб-версия: логов тут нет. Нужна выгрузка истории — zip с conversations.json.')
    if args.input:
        conv, _ = load_export(args.input)
        conv = check_export(conv)
        k = export_kind(conv)
        if not k:
            sys.exit('Не понял, чья это выгрузка: ни claude.ai, ни ChatGPT.')
        return k
    if os.environ.get('CLAUDECODE') or any(k.startswith('CLAUDE_CODE_') for k in os.environ):
        return 'claude-code'
    if any(k.startswith('CODEX_') for k in os.environ):
        return 'codex'
    cc = glob.glob(os.path.join(HOME, '.claude', 'projects', '*', '*.jsonl'))
    cx = glob.glob(os.path.join(HOME, '.codex', 'sessions', '**', '*.jsonl*'), recursive=True)
    if not cc and not cx:
        sys.exit('Логов Claude Code и Codex на этом компьютере нет. Для claude.ai и ChatGPT нужна выгрузка: --input файл.zip')
    newest = lambda fs: max((os.path.getmtime(f) for f in fs), default=0)
    return 'claude-code' if newest(cc) >= newest(cx) else 'codex'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', default='auto', choices=['auto', 'claude-code', 'codex', 'claude-web', 'chatgpt-web'])
    ap.add_argument('--input', help='выгрузка claude.ai или ChatGPT: zip, папка или conversations.json')
    ap.add_argument('--root', help='своя папка логов вместо ~/.claude/projects или ~/.codex')
    ap.add_argument('--since'); ap.add_argument('--until')
    ap.add_argument('-o', '--out', default='wrapped.json')
    a = ap.parse_args()
    src = detect(a) if a.source == 'auto' else a.source
    print('источник:', src, file=sys.stderr)
    if src == 'claude-code':
        ss, n = cc_sessions(a.root or os.path.join(HOME, '.claude', 'projects'))
    elif src == 'codex':
        ss, n = codex_sessions(a.root or os.path.join(HOME, '.codex'))
    else:
        a.input = a.input or find_export()
        if not a.input:
            sys.exit('Для claude.ai и ChatGPT нужна выгрузка: --input путь к zip')
        conv, projects = load_export(a.input)
        conv = check_export(conv)
        ss = claude_web_sessions(conv, projects) if src == 'claude-web' else chatgpt_sessions(conv)
        n = len(conv)
    out = build(ss, src, n, a.since, a.until)
    json.dump(out, open(a.out, 'w'), ensure_ascii=False)
    m = out['meta']
    print(f"готово: {a.out} · {m['product']} · {out['period'][0]} — {out['period'][1]} · чатов {out['sessions']} · сообщений {out['prompts']}"
          + (f" · ${out['total']:,}".replace(',', ' ') if out.get('total') else ''), file=sys.stderr)
    c = out['coverage']
    print(f"прочитано {c['read']} из {c['found']} {c['unit']}" + (f", пропущено {sum(c['skipped'].values())}" if c['skipped'] else '')
          + (f" · за период {c['chats_period']} из {c['chats_all']} чатов" if c['out_of_period'] else ''), file=sys.stderr)
    for w in c['warn']:
        print('ВНИМАНИЕ:', w, file=sys.stderr)


if __name__ == '__main__':
    main()
