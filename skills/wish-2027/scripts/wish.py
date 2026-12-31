#!/usr/bin/env python3
"""Открытка-пожелание на 2027: солнце в объектив и крупные размытые буквы. Pillow + numpy, без сети и без генератора картинок.
python3 wish.py "пожелание 1" "пожелание 2" "пожелание 3" [--from claude|chatgpt] [--label подпись] [-o папка] [--seed N]"""
import glob, math, os, sys
try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:                                  # в этом Python нет библиотек: ищем готовый, иначе ставим свой один раз
    import subprocess, venv
    if os.environ.get('WISH_BOOT'): sys.exit('Не вышло подключить pillow и numpy.')
    home, sub = os.path.expanduser('~'), ('Scripts', 'python.exe') if os.name == 'nt' else ('bin', 'python')
    def ok(py): return os.path.exists(py) and subprocess.call([py, '-c', 'import PIL, numpy'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0
    boxes = [os.path.join(home, '.cache', 'wish-2027'), os.path.join(os.getcwd(), '.wish-2027')]
    codex = os.path.join(home, '.cache', 'codex-runtimes', '*', 'dependencies', 'python')      # Python, который приносит с собой Codex
    ready = glob.glob(os.path.join(codex, 'bin', 'python3')) + glob.glob(os.path.join(codex, 'python.exe')) + [os.path.join(b, *sub) for b in boxes]
    py = next((p for p in ready if ok(p)), None)
    for box in ([] if py else boxes):
        print('Первый запуск: ставлю pillow и numpy в', box, file=sys.stderr)
        try: venv.create(box, with_pip=True)
        except (OSError, subprocess.CalledProcessError): continue
        if subprocess.call([os.path.join(box, *sub), '-m', 'pip', '-q', '--disable-pip-version-check', 'install', 'pillow', 'numpy']) == 0: py = os.path.join(box, *sub); break
    if not py: sys.exit('НУЖЕН ИНТЕРНЕТ ОДИН РАЗ: не поставились pillow и numpy. Попроси человека разрешить сеть и запусти ту же команду снова.')
    sys.exit(subprocess.call([py] + sys.argv, env={**os.environ, 'WISH_BOOT': '1'}))

W, H = 1080, 1350
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'fonts', 'InterTight-Medium.ttf')
def font(s): return ImageFont.truetype(FONT, int(s))

def noise(rng, w, h, cell):
    if cell < 12:
        a = rng.random((h // cell + 2, w // cell + 2)).astype('float32')
        return np.asarray(Image.fromarray(a).resize((w, h), Image.BICUBIC))
    q = max(1, cell // 12); pad = 40                                  # размытый белый шум: сетки не видно
    a = rng.random((h // q + 2 * pad, w // q + 2 * pad)); a = Image.fromarray((a * 255).astype('uint8'))
    a = np.asarray(blur(blur(a, 5), 3)).astype('float32')[pad:-pad, pad:-pad]
    a = (a - a.mean()) / (a.std() + 1e-6) * .2 + .5
    return np.asarray(Image.fromarray(a.astype('float32')).resize((w, h), Image.BICUBIC))
def fbm(rng, w, h, cell=360, octaves=6):
    out, amp, tot = np.zeros((h, w), 'float32'), 1.0, 0
    for _ in range(octaves):
        out += noise(rng, w, h, max(2, cell)) * amp; tot += amp; amp *= .55; cell //= 2
    return out / tot
def arr(im): return np.asarray(im.convert('RGB')).astype('float32') / 255
def img(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8'))
def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], 'float32') / 255
def blur(im, r): return im.filter(ImageFilter.GaussianBlur(r))
def grain(im, rng, k=.05):
    a = arr(im); n = rng.normal(0, 1, (H, W)).astype('float32')
    n = np.asarray(blur(Image.fromarray(((n * .16 + .5).clip(0, 1) * 255).astype('uint8')), .7)).astype('float32') / 255 - .5
    lum = a.mean(2, keepdims=True)
    return img(a + n[..., None] * k * 6 * (1.1 - .6 * lum))
def sign(im):
    d = ImageDraw.Draw(im, 'RGBA'); f = font(17)
    d.text((W - 34 - d.textlength('trabun.ai', f), H - 48), 'trabun.ai', font=f, fill=(255, 255, 255, 150)); return im
SUNS = {  # верх неба, у солнца, земля, цвета букв
    'day': ('#1259b8', '#bfe4ff', '#2f6b2c', ['#ffffff', '#fff04a']), 'gold': ('#a85a2c', '#ffd48a', '#4a2a12', ['#ffffff']),
    'rose': ('#6d6fc4', '#ffc3cf', '#3c2f63', ['#ffffff', '#fff04a']), 'mint': ('#0f7f86', '#d9f5cf', '#0f4a3c', ['#ffffff']),
    'violet': ('#2a1f73', '#ff9d6e', '#1a1036', ['#ffffff', '#ffe25a'])}
def sun_scene(kind, rng, gap_y=None):
    """Небо, солнце в объектив и поле, море или холмы. Целиком кодом."""
    top, near, land, _ = SUNS[kind]; top, near, land = map(hexc, (top, near, land))
    yy, xx = np.mgrid[0:H, 0:W].astype('float32'); ground = ['field', 'sea', 'hills', 'none'][rng.integers(4)]
    sx = W * rng.uniform(.36, .64); hz = (gap_y + rng.uniform(45, 75) if gap_y else H * rng.uniform(.52, .60)) if ground != 'none' else H * 1.2
    sy = gap_y or (hz - rng.uniform(40, 120) if ground != 'none' else H * rng.uniform(.44, .52)); D = np.hypot(xx - sx, yy - sy)
    t = np.clip(D / (H * .72), 0, 1)[..., None] ** .75; a = near * (1 - t) + top * t
    c = np.clip((fbm(rng, W, H, 420, 7) - .50) * 4.6, 0, 1) * np.clip(D / 520, .1, 1) * .85
    a = a * (1 - c[..., None]) + (near * .35 + .65) * c[..., None]
    if ground != 'none':
        g = yy > hz; dep = np.clip((yy - hz) / (H - hz), 0, 1)
        lit = np.exp(-np.abs(xx - sx) / (70 + 420 * dep)) * (1 - .55 * dep)
        if ground == 'sea':
            w = np.asarray(Image.fromarray(noise(rng, W, H, 14)).resize((W * 3, H)).crop((W, 0, W * 2, H))); w2 = noise(rng, W, H, 4)
            G = (top * .45 + land * .25) * (.75 + .5 * w[..., None]) + near * (lit * np.clip((w * .6 + w2 * .6 - .42) * 4, 0, 1.5))[..., None]
        elif ground == 'hills':
            G = np.repeat((land * .9)[None, None], H, 0).repeat(W, 1); x1 = np.arange(W)
            for i in range(5):
                q = np.interp(x1, np.linspace(0, W, 9), rng.uniform(-1, 1, 9)); q = np.asarray(blur(Image.fromarray(np.tile(((q + 1) * 127).astype('uint8'), (9, 1))), 60)).mean(0) / 127 - 1
                ln = hz + 20 + i * (H - hz) / 5.2 + q * (70 + 20 * i); k = np.clip((yy - ln[None]) / 3, 0, 1)[..., None]
                G = G * (1 - k) + (near * (.62 - i * .13) + land * (.38 + i * .13)) * (.62 + .5 * lit[..., None]) * k
            g = yy > hz - 60; g &= (yy > (hz + 20 - 30))
        else:
            im = img(np.broadcast_to(land * .55, (H, W, 3))); d = ImageDraw.Draw(im)
            for i in range(9000):                                       # трава: дальняя мелкая, ближняя крупная
                f = (i / 9000) ** .9; y = hz + f * (H - hz) * 1.12; x = rng.uniform(-20, W + 20); L = 10 + f * 120; l = math.exp(-abs(x - sx) / (90 + 420 * f))
                col = land * rng.uniform(.5, 1.25) + near * l * rng.uniform(.1, .75) * (1 - .35 * f)
                d.line([x, y, x + rng.normal(0, 6 + 16 * f), y - L * rng.uniform(.5, 1.1)], fill=tuple(int(min(1, v) * 255) for v in col), width=1 + int(f * 3))
            G = arr(blur(im, 1.1)); g = np.asarray(blur(img(np.repeat(g[..., None].astype('float32'), 3, 2)), 1)).mean(2) > 127
        k = np.asarray(blur(Image.fromarray((g * 255).astype('uint8')), 1.5)).astype('float32')[..., None] / 255; a = a * (1 - k) + G * k
    if ground != 'none':                                                # дымка съедает жёсткий горизонт
        k = (np.exp(-np.abs(yy - hz) / 26) * .55)[..., None]; a = a * (1 - k) + near * .92 * k
    th = np.arctan2(yy - sy, xx - sx); n = int(rng.integers(3, 5)); ph = rng.uniform(0, 3.14)          # лучи и блики объектива
    rays = sum(np.exp(-(np.abs(np.sin(th - ph - i * math.pi / n)) * D / (9 + D * .012)) ** 1.3) * rng.uniform(.6, 1) for i in range(n)) * np.exp(-D / 430)
    glow = np.exp(-(D / 78) ** 2) * 1.6 + np.exp(-D / 130) * .75 + np.exp(-D / 420) * .30
    a = 1 - (1 - np.clip(a, 0, 1)) * (1 - np.clip((glow + rays * .8)[..., None] * (near * .35 + .65), 0, 1))
    dx, dy = W / 2 - sx + rng.uniform(-160, 160), H * .62 - sy + rng.uniform(40, 200)
    for f in (.5, .8, 1.25, 1.7):
        q = rng.uniform(16, 58); e = np.clip((q - np.hypot(xx - sx - dx * f, yy - sy - dy * f)) / 5, 0, 1); a = 1 - (1 - a) * (1 - e[..., None] * near * rng.uniform(.10, .30))
    return img(a)
def card(lines, label, seed, kind):
    """Сцена, мелкая подпись сверху и строки пожелания во всю ширину; солнце светит в просвет между строками."""
    rng = np.random.default_rng(seed); n = len(lines); split = max(1, n // 2); gap, m, y0, y9 = 14, 44, 104, H - 92
    space = 250 if n > 4 else 180; hh = min(205, (y9 - y0 - space) / n - gap)
    ys = [y0 + i * (hh + gap) for i in range(split)] + [y9 - hh - (n - 1 - i) * (hh + gap) for i in range(split, n)]
    im = sun_scene(kind, rng, (ys[split - 1] + hh + (ys[split] if split < n else y9)) / 2); ink = SUNS[kind][3][rng.integers(len(SUNS[kind][3]))]
    mask, small = Image.new('L', (W, H), 0), Image.new('L', (W, H), 0)
    for i, t in enumerate(lines):
        f = font(400); b = f.getbbox(t); g = Image.new('L', (b[2] - b[0] + 8, b[3] - b[1] + 8), 0)
        ImageDraw.Draw(g).text((4 - b[0], 4 - b[1]), t, font=f, fill=255)
        w = int(min(W - 2 * m, g.width * hh / g.height * 1.35)); mask.paste(255, (m, int(ys[i])), g.resize((w, int(hh)), Image.LANCZOS))
    ImageDraw.Draw(small).text((m + 2, 46), label, font=font(29), fill=255)
    a = arr(im); l = np.asarray(blur(im.convert('L'), 26)).astype('float32') / 255
    burn = np.clip((l - .80) / .2, 0, 1) ** 1.2                         # у самого солнца буквы растворяются в свете
    r = min(4.4, 1.8 + hh * .022); k = np.asarray(blur(mask, r)).astype('float32') / 255      # буквы не в фокусе, как на плёнке
    k = np.clip(k * 1.12, 0, 1); halo = np.asarray(blur(mask, 16)).astype('float32') / 255
    shade = np.asarray(blur(mask, 26)).astype('float32') / 255 + 2.2 * np.asarray(blur(small, 16)).astype('float32') / 255
    a = a * (1 - .42 * np.clip(shade, 0, 1)[..., None] * (1 - k[..., None]))
    a = 1 - (1 - a) * (1 - (halo * .20)[..., None] * hexc(ink))          # мягкое свечение вокруг букв
    for q, o in ((k, .97 - .50 * burn), (np.asarray(blur(small, .9)).astype('float32') / 255, .95)):
        al = (q * o)[..., None]; a = a * (1 - al) + hexc(ink) * al
    return sign(grain(img(a), rng, .035))

SMALL = set('в и на не а для про с к о у за по от до из но ты же ни то что как мы я без под при чьё чья чей где когда чтобы или если это этот из-за из-под a an the of to in on at for and or but with from by your you my is that it as if so no not'.split())
def wrap(text):
    """Делит на ровные строки: без повисших предлогов, без разрыва кавычек, точка — в конце строки."""
    ws = text.lower().split(); size = len(' '.join(ws)); n = min(len(ws), max(3, math.ceil(size / 17.5))); goal = size / n
    def cost(i, j):
        l = ws[i:j]; s = ' '.join(l); c = ((len(s) - goal) / goal * 10) ** 2 + 14 * sum(w[-1] in '.!?' for w in l[:-1])
        return c + (25 * (l[-1].strip('«»"') in SMALL) + 45 * (s.count('«') > s.count('»')) if j < len(ws) else 0)
    best = {(0, 0): (0, [])}
    for k in range(1, n + 1):
        for j in range(k, len(ws) + 1):
            v = [(best[k - 1, i][0] + cost(i, j), best[k - 1, i][1] + [' '.join(ws[i:j])]) for i in range(k - 1, j) if (k - 1, i) in best]
            if v: best[k, j] = min(v)
    return best[n, len(ws)][1]
def missing(text):
    f = font(40); box = bytes(f.getmask('\uffff'))
    return sorted({c for c in text + text.lower() if not c.isspace() and bytes(f.getmask(c)) == box})
def check(text):
    bad = missing(text)
    if bad: sys.exit('В шрифте нет знаков: ' + ' '.join(bad) + '. Перепиши пожелание без них.')
    if not 30 <= len(text) <= 150: sys.exit(f'В пожелании {len(text)} знаков, а нужно от 30 до 150: «{text}»')
def signature(texts, name):
    """Подпись на языке пожелания: кириллица — русский, иначе английский. Для других языков есть --label."""
    ru = any('а' <= c <= 'я' or c == 'ё' for c in ' '.join(texts).lower())
    return f'Пожелание от твоего {name} на 2027-й' if ru else f'A wish from your {name} for 2027'
def who():
    e = os.environ
    if any(k.startswith('CODEX_') for k in e): return 'chatgpt'
    if e.get('CLAUDECODE') or os.path.isdir('/mnt/user-data'): return 'claude'
    return 'chatgpt' if os.path.isdir('/mnt/data') else None
if __name__ == '__main__':
    import argparse, random
    p = argparse.ArgumentParser(); p.add_argument('texts', nargs='+'); p.add_argument('--from', dest='who', choices=['claude', 'chatgpt']); p.add_argument('--label', help='готовая подпись на языке пожелания')
    p.add_argument('-o', default=next((d for d in ('/mnt/user-data/outputs', '/mnt/data') if os.path.isdir(d)), '.')); p.add_argument('--seed', type=int); q = p.parse_args()
    q.who = q.who or who() or sys.exit('Не понял, где запущен. Добавь --from claude или --from chatgpt.')
    label = q.label or signature(q.texts, {'claude': 'Claude', 'chatgpt': 'ChatGPT'}[q.who])
    for t in q.texts: check(t)
    if len(label) > 60 or missing(label): sys.exit(f'Подпись не подходит: до 60 знаков и только буквы из шрифта. «{label}»')
    seed = random.randrange(10 ** 6) if q.seed is None else q.seed; kinds = random.Random(seed).sample(list(SUNS), len(SUNS)); os.makedirs(q.o, exist_ok=True)
    for i, t in enumerate(q.texts):                                      # у соседних открыток всегда разный цвет
        out = os.path.abspath(os.path.join(q.o, f'wish-2027-{seed}-{i + 1}.png'))
        card(wrap(t), label, seed + i, kinds[i % len(kinds)]).save(out); print(out)
