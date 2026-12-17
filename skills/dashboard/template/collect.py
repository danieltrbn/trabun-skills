#!/usr/bin/env python3
"""Сборщик данных дашборда: читает файлы системы и отдаёт один JSON по табам.

Рабочие файлы не меняет. Свои данные дашборд хранит в brain/private/dashboard/ (мимо гита).
Проверка без сервера: python3 tools/dashboard/collect.py [таб]
"""
import html as html_lib
import json
import re
import subprocess
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                      # корень системы: папка, где лежат brain/, projects/, skills/
HOME = Path.home()
CFG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
PRIVATE = ROOT / "brain" / "private" / "dashboard"
CACHE = HERE / ".cache"
APP = HOME / "Library" / "Application Support" / "Claude"
APP_SESSIONS = APP / "claude-code-sessions"


# ── общее ─────────────────────────────────────────────────────────────────

def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def jload(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def plain(md: str) -> str:
    md = re.sub(r"`([^`]*)`", r"\1", md)
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)
    return re.sub(r"[*_#>]+", "", md).strip()


def when(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M") if ts else ""


def path_of(p: str) -> Path:
    p = str(p)
    return Path(p).expanduser() if p.startswith(("~", "/")) else ROOT / p


def newest_mtime(folder: Path, depth: int = 3) -> float:
    best = folder.stat().st_mtime
    for p in folder.rglob("*"):
        if len(p.relative_to(folder).parts) > depth or any(x in p.parts for x in (".git", "node_modules", ".cache")):
            continue
        try:
            best = max(best, p.stat().st_mtime)
        except Exception:
            pass
    return best


# ── Дела ──────────────────────────────────────────────────────────────────
# brain/private/dashboard/tasks.json — список дел. Пишет его только server.py (кнопки на странице)
# и скиллы, которым вы это разрешили. Формат одного дела:
# {"id": "a1b2c3d4", "text": "...", "area": "Работа", "due": "2026-12-20" | "", "done": "" | "2026-12-18", "created": "2026-12-17"}

def tab_tasks() -> dict:
    today = date.today()
    sunday = today + timedelta(days=6 - today.weekday())
    items = jload(PRIVATE / "tasks.json", [])
    out = []
    for t in items:
        due = None
        try:
            due = date.fromisoformat(t.get("due") or "")
        except ValueError:
            pass
        if t.get("done"):
            bucket = "done"
        elif due is None:
            bucket = "nodate"
        elif due < today:
            bucket = "overdue"
        elif due == today:
            bucket = "today"
        elif due <= sunday:
            bucket = "week"
        else:
            bucket = "later"
        out.append({**t, "bucket": bucket, "late_days": (today - due).days if due and due < today else 0})
    out.sort(key=lambda t: (t.get("due") or "9999", t.get("created") or ""))
    return {"items": out, "areas": [a["name"] for a in CFG.get("areas", [])]}


# ── Проекты ───────────────────────────────────────────────────────────────

def git_last(path: Path) -> dict | None:
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%cI\t%s", "--", str(path)],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return None
    if not out:
        return None
    w, _, msg = out.partition("\t")
    return {"when": w[:16].replace("T", " "), "msg": msg}


def project_card(d: Path) -> dict:
    readme = read(d / "README.md")
    title = re.search(r"^#\s+(.+)$", readme, re.M)
    body = re.sub(r"^#.*$", "", readme, flags=re.M).strip()
    para = plain(body.split("\n\n")[0]) if body else ""
    notes = read(d / "notes.md")
    heads = re.findall(r"^##\s+(.+)$", notes, re.M)
    files = [p for p in d.rglob("*") if p.is_file() and not p.name.startswith(".")]
    return {"slug": d.name, "name": plain(title.group(1)) if title else d.name, "about": para[:240],
            "last_note": heads[0].strip() if heads else "", "changed": when(newest_mtime(d)),
            "files": len(files), "git": git_last(d), "path": str(d.relative_to(ROOT))}


def tab_projects() -> dict:
    folder = path_of(CFG.get("projects_folder", "projects"))
    cards = []
    if folder.is_dir():
        for d in folder.iterdir():
            if d.is_dir() and not d.name.startswith((".", "_")):
                cards.append(project_card(d))
    cards.sort(key=lambda c: c["changed"], reverse=True)
    return {"projects": cards}


# ── Мозг: насколько заполнены файлы brain/ ────────────────────────────────

def tab_brain() -> dict:
    out = []
    for f in sorted((ROOT / "brain").glob("*.md")):
        if f.name.lower() == "readme.md":
            continue
        # Считаем только своё: без заголовков, подсказок шаблона «> …» и заглушек «_(…)_».
        text = re.sub(r"<!--.*?-->|_\(.*?\)_", "", read(f), flags=re.S)
        text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(("#", ">")))
        words = len(re.findall(r"\w+", text))
        out.append({"file": f.name, "words": words, "changed": when(f.stat().st_mtime),
                    "empty": words < CFG.get("brain_min_words", 80)})
    return {"files": out}


# ── Чаты: файлы приложения Claude, только чтение ──────────────────────────

def group_names() -> dict:
    """Какой чат в какой группе сайдбара. Из настроек приложения читаем только этот ключ: там же лежат секреты."""
    cfg = jload(APP / "claude_desktop_config.json", {})
    scopes = (((cfg.get("preferences") or {}).get("epitaxyPrefs") or {}).get("dframe-group-scopes") or {})
    out = {}
    for g in scopes.values():
        names = {x.get("id"): x.get("name", "") for x in g.get("groups", [])}
        for k, v in (g.get("assignments") or {}).items():
            if v in names:
                out[k.split(":", 1)[-1]] = names[v]
    return out


def tab_chats() -> dict:
    groups = group_names()
    out = []
    for f in APP_SESSIONS.glob("*/*/local_*.json"):
        d = jload(f, {})
        if not d or d.get("scheduledTaskId") or d.get("isArchived"):
            continue
        pts = d.get("postTurnSummary") or {}
        sid = d.get("sessionId", "")
        out.append({"id": sid, "title": d.get("title") or "без названия",
                    "last": when((d.get("lastActivityAt") or 0) / 1000),
                    "status": (d.get("turnWrapUp") or {}).get("description") or pts.get("status_detail", ""),
                    "needs": pts.get("needs_action", ""), "group": groups.get(sid, "")})
    out.sort(key=lambda c: c["last"], reverse=True)
    return {"chats": out[: CFG.get("chats_limit", 30)]}


# ── Автоматика: задачи по расписанию из приложения Claude ─────────────────

DAYS = {"0": "вс", "1": "пн", "2": "вт", "3": "ср", "4": "чт", "5": "пт", "6": "сб", "7": "вс"}


def human_cron(c: str) -> str:
    try:
        mi, h, _dom, _mon, dow = c.split()
    except ValueError:
        return c
    times = ", ".join(f"{int(x):02d}:{int(mi):02d}" for x in h.split(",")) if h.replace(",", "").isdigit() and mi.isdigit() else c
    if dow == "*":
        days = "каждый день"
    elif "-" in dow:
        a, b = dow.split("-", 1)
        days = f"{DAYS.get(a, a)}–{DAYS.get(b, b)}"
    else:
        days = ", ".join(DAYS.get(x, x) for x in dow.split(","))
    return f"{days} · {times}"


def tab_automation() -> dict:
    tasks, runs = [], {}
    for f in APP_SESSIONS.glob("*/*/scheduled-tasks.json"):
        tasks += jload(f, {}).get("scheduledTasks", [])
        for s in f.parent.glob("local_*.json"):
            d = jload(s, {})
            tid = d.get("scheduledTaskId")
            if not tid:
                continue
            pts = d.get("postTurnSummary") or {}
            runs.setdefault(tid, []).append({
                "at": when((d.get("createdAt") or 0) / 1000), "status": pts.get("status_category", ""),
                "detail": (d.get("turnWrapUp") or {}).get("description") or pts.get("status_detail", ""),
                "needs": pts.get("needs_action", ""), "session": d.get("sessionId", "")})
    out = []
    for t in tasks:
        rs = sorted(runs.get(t.get("id"), []), key=lambda r: r["at"], reverse=True)[:3]
        out.append({"id": t.get("id"), "name": t.get("displayName") or t.get("id"),
                    "schedule": human_cron(t.get("cronExpression", "")), "enabled": t.get("enabled", True),
                    "runs": rs})
    return {"tasks": out}


# ── Скиллы и моды ─────────────────────────────────────────────────────────

def frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    out = {}
    if m:
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            if v:
                out[k.strip()] = v.strip()
    return out


def tab_skills() -> dict:
    skills, mods = [], []
    folder = ROOT / "skills"
    if folder.is_dir():
        for d in sorted(folder.iterdir()):
            if (d / ".claude-plugin" / "plugin.json").exists():
                meta = jload(d / ".claude-plugin" / "plugin.json", {})
                mods.append({"name": meta.get("name", d.name), "about": (meta.get("description") or "")[:200]})
            elif (d / "SKILL.md").exists():
                fm = frontmatter(read(d / "SKILL.md"))
                about = re.split(r"(?<=[.!?])\s", fm.get("description", ""), maxsplit=1)[0]
                skills.append({"name": fm.get("name", d.name), "about": about[:240],
                               "manual": fm.get("disable-model-invocation", "") == "true",
                               "changed": when((d / "SKILL.md").stat().st_mtime)})
    return {"skills": skills, "mods": mods}


# ── Канал: открытая страница t.me/s/<канал>, кэш на 30 минут ──────────────

def fetch_channel(slug: str) -> dict:
    CACHE.mkdir(exist_ok=True)
    cf = CACHE / f"tg_{slug}.json"
    cached = jload(cf, None)
    if cached and time.time() - cached.get("_ts", 0) < 1800:
        return cached
    try:
        page = subprocess.run(["curl", "-sL", "-m", "15", "-A", "Mozilla/5.0", f"https://t.me/s/{slug}"],
                              capture_output=True, text=True, timeout=20).stdout
    except Exception:
        page = ""
    if not page:
        return cached or {"slug": slug, "error": "t.me не ответил"}
    subs = re.search(r'<span class="counter_value">([^<]+)</span>\s*<span class="counter_type">subscribers', page)
    posts = []
    for block in page.split('<div class="tgme_widget_message_wrap')[1:]:
        pid = re.search(r'data-post="[^/]+/(\d+)"', block)
        views = re.search(r'tgme_widget_message_views">([^<]+)<', block)
        w = re.search(r'<time datetime="([^"]+)"', block)
        txt = re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>', block, re.S)
        t = re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>", " ", txt.group(1))) if txt else ""
        if pid:
            posts.append({"id": pid.group(1), "views": views.group(1) if views else "",
                          "when": w.group(1)[:16].replace("T", " ") if w else "",
                          "text": html_lib.unescape(t).replace("\xa0", " ").strip()[:220]})
    data = {"slug": slug, "subscribers": subs.group(1) if subs else "", "posts": posts[::-1][:6], "_ts": time.time()}
    cf.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def tab_channels() -> dict:
    return {"channels": [{**ch, **fetch_channel(ch["slug"])} for ch in CFG.get("channels", [])]}


# ── Сводка: текст, который пишет фоновый запуск «Сводка» ──────────────────

def tab_brief() -> dict:
    f = PRIVATE / "brief.md"
    return {"text": read(f)[:4000], "changed": when(f.stat().st_mtime) if f.exists() else ""}


TABS = {"tasks": tab_tasks, "projects": tab_projects, "brain": tab_brain, "chats": tab_chats,
        "automation": tab_automation, "skills": tab_skills, "channels": tab_channels, "brief": tab_brief}


def collect(only: str | None = None) -> dict:
    out = {"generated": datetime.now().strftime("%Y-%m-%d %H:%M"), "title": CFG.get("title", "Дашборд"),
           "tabs": CFG.get("tabs", list(TABS)), "areas": CFG.get("areas", []),
           "jobs_meta": {k: {"label": v["label"], "confirm": v.get("confirm", "")} for k, v in CFG.get("jobs", {}).items()}}
    for name, fn in TABS.items():
        if only and name != only:
            continue
        try:
            out[name] = fn()
        except Exception as e:  # один сломанный таб не роняет страницу
            out[name] = {"error": f"{type(e).__name__}: {e}"}
    return out


if __name__ == "__main__":
    print(json.dumps(collect(sys.argv[1] if len(sys.argv) > 1 else None), ensure_ascii=False, indent=1)[:6000])
