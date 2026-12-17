#!/usr/bin/env python3
"""Дашборд: http://localhost:8790 (порт — в config.json)

  python3 tools/dashboard/server.py

Только для этого компьютера: слушает 127.0.0.1, данные собирает из файлов при каждом открытии (collect.py).
Сам пишет только в brain/private/dashboard/: дела (tasks.json) и журналы фоновых запусков (jobs/).
Кнопки запусков выполняются в фоне: сервер запускает Claude Code без окна (`claude -p`) в корне системы.
Для этого нужен один вход в Claude Code — кнопка «Войти» на странице открывает claude-login.command.
"""
import json
import os
import re
import subprocess
import sys
import threading
import uuid
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect  # noqa: E402

ROOT = collect.ROOT
CFG = collect.CFG
PORT = CFG.get("port", 8790)
PRIVATE = collect.PRIVATE
JOBS = PRIVATE / "jobs"
ALLOWED_HOSTS = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}
LOCK = threading.Lock()
PROCS: dict[str, subprocess.Popen] = {}
_auth = {"t": 0.0, "ok": None}


# ── Claude Code из приложения ─────────────────────────────────────────────

def claude_bin() -> str | None:
    base = Path.home() / "Library/Application Support/Claude/claude-code"
    found = sorted(base.glob("*/*/claude.app/Contents/MacOS/claude"),
                   key=lambda p: [int(x) if x.isdigit() else 0 for x in p.parts[-6].split(".")])
    return str(found[-1]) if found else None


def clean_env() -> dict:
    """Своё окружение без токенов приложения: фоновый Claude входит под своим логином."""
    keep = ("HOME", "USER", "LOGNAME", "SHELL", "LANG", "LC_ALL", "TMPDIR", "PATH")
    env = {k: os.environ[k] for k in keep if k in os.environ}
    env["PATH"] = env.get("PATH", "") + ":/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin"
    return env


def auth_ok() -> bool | None:
    import time
    if time.time() - _auth["t"] < 30:
        return _auth["ok"]
    cl, ok = claude_bin(), None
    if cl:
        try:
            out = subprocess.run([cl, "auth", "status", "--json"], capture_output=True, text=True, timeout=20, env=clean_env()).stdout
            ok = bool(json.loads(out).get("loggedIn"))
        except Exception:
            ok = None
    _auth.update(t=time.time(), ok=ok)
    return ok


# ── фоновые запуски ───────────────────────────────────────────────────────

def jobs_index() -> list[dict]:
    return collect.jload(JOBS / "index.json", [])


def save_index(items: list[dict]) -> None:
    JOBS.mkdir(parents=True, exist_ok=True)
    (JOBS / "index.json").write_text(json.dumps(items[-60:], ensure_ascii=False, indent=1), encoding="utf-8")


def start_job(kind: str) -> dict:
    spec = CFG.get("jobs", {}).get(kind)
    if not spec:
        return {"error": f"нет такого запуска: {kind}"}
    cl = claude_bin()
    if not cl:
        return {"error": "не нашёл Claude Code в приложении Claude"}
    if auth_ok() is False:
        return {"error": "нужно войти: кнопка «Войти» вверху страницы"}
    with LOCK:
        if any(i["kind"] == kind and PROCS.get(i["id"]) and PROCS[i["id"]].poll() is None for i in jobs_index()):
            return {"error": "этот запуск уже идёт"}
    jid = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
    prompt = CFG.get("bg_prefix", "") + spec["prompt"]
    JOBS.mkdir(parents=True, exist_ok=True)
    log = (JOBS / f"{jid}.jsonl").open("w", encoding="utf-8")
    cmd = [cl, "-p", prompt, "--permission-mode", spec.get("permission_mode", CFG.get("permission_mode", "acceptEdits")),
           "--output-format", "stream-json", "--verbose"]
    proc = subprocess.Popen(cmd, cwd=str(ROOT), stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                            env=clean_env(), start_new_session=True)
    item = {"id": jid, "kind": kind, "label": spec["label"], "started": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "pid": proc.pid}
    with LOCK:
        PROCS[jid] = proc
        items = jobs_index()
        items.append(item)
        save_index(items)
    return item


def job_state(item: dict) -> dict:
    out = dict(item)
    proc = PROCS.get(item["id"])
    running = proc is not None and proc.poll() is None
    if proc is None and item.get("pid"):
        try:
            os.kill(item["pid"], 0)  # сервер перезапускали — жив ли процесс
            running = True
        except OSError:
            running = False
    result, error, steps, last_tool = "", None, 0, ""
    try:
        for line in (JOBS / f"{item['id']}.jsonl").read_text(encoding="utf-8", errors="ignore").splitlines():
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if ev.get("type") == "assistant":
                for c in (ev.get("message") or {}).get("content", []):
                    if c.get("type") == "tool_use":
                        steps += 1
                        last_tool = c.get("name", "")
            if ev.get("type") == "result":
                result, error, running = ev.get("result") or "", ev.get("is_error"), False
    except FileNotFoundError:
        pass
    out.update(status="идёт" if running else ("ошибка" if error or not result else "готово"),
               result=result[-3000:], steps=steps, last_tool=last_tool)
    return out


# ── дела ──────────────────────────────────────────────────────────────────

def task_action(body: dict) -> dict:
    f = PRIVATE / "tasks.json"
    with LOCK:
        items = collect.jload(f, [])
        act = body.get("action")
        tid = str(body.get("id", ""))
        if act == "add":
            text = str(body.get("text", "")).strip()[:300]
            if not text:
                return {"error": "пустое дело"}
            due = str(body.get("due", ""))[:10]
            if due and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", due):
                due = ""
            items.append({"id": uuid.uuid4().hex[:8], "text": text, "area": str(body.get("area", ""))[:40],
                          "due": due, "done": "", "created": date.today().isoformat()})
        else:
            t = next((x for x in items if x.get("id") == tid), None)
            if t is None:
                return {"error": "нет такого дела"}
            if act == "done":
                t["done"] = date.today().isoformat()
            elif act == "undo":
                t["done"] = ""
            elif act == "due":
                due = str(body.get("due", ""))[:10]
                t["due"] = due if re.fullmatch(r"\d{4}-\d{2}-\d{2}", due) else ""
            elif act == "delete":
                items = [x for x in items if x.get("id") != tid]
            else:
                return {"error": "неизвестное действие"}
        PRIVATE.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"ok": True}


# ── HTTP ──────────────────────────────────────────────────────────────────

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _host_ok(self) -> bool:
        return self.headers.get("Host", "") in ALLOWED_HOSTS

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data, code: int = 200) -> None:
        self._send(code, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, b"forbidden", "text/plain")
        path, _, query = self.path.partition("?")
        if path in ("/", "/index.html"):
            return self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/api/data":
            q = dict(p.split("=", 1) for p in query.split("&") if "=" in p)
            return self._json(collect.collect(q.get("tab")))
        if path == "/api/jobs":
            return self._json({"auth": auth_ok(), "jobs": [job_state(i) for i in reversed(jobs_index()[-15:])]})
        return self._send(404, b"not found", "text/plain")

    def do_POST(self):
        # Только со своей страницы: чужой сайт в браузере не сможет нажать кнопки за вас.
        if not self._host_ok() or self.headers.get("Origin") not in (None, *(f"http://{h}" for h in ALLOWED_HOSTS)):
            return self._send(403, b"forbidden", "text/plain")
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except Exception:
            body = {}
        if self.path == "/api/task":
            res = task_action(body)
            return self._json(res, 400 if "error" in res else 200)
        if self.path == "/api/run":
            res = start_job(str(body.get("kind", "")))
            return self._json(res, 400 if "error" in res else 200)
        if self.path == "/api/stop":
            proc = PROCS.get(str(body.get("id", "")))
            if proc and proc.poll() is None:
                proc.terminate()
            return self._json({"ok": True})
        if self.path == "/api/login":
            subprocess.Popen(["open", str(HERE / "claude-login.command")])
            _auth["t"] = 0
            return self._json({"ok": True})
        return self._send(404, b"not found", "text/plain")


def main() -> None:
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Дашборд: http://localhost:{PORT}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
