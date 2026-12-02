"""Local-only demonstration server. Python standard library; no hosted services."""
import argparse
import json
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from laborwiki.engine import ROOT, KnowledgeBase
from laborwiki.model import LocalModel, ModelUnavailable
from laborwiki.pipeline import analyze

KB = KnowledgeBase()
JOBS = {}
LOCK = threading.Lock()
BUSY = threading.Semaphore(1)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # Do not log user-provided workplace conversations.

    def send(self, value, status=200):
        raw = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        p = urlparse(self.path)
        q = parse_qs(p.query)
        if p.path == "/api/status":
            return self.send({"model": LocalModel().status(), "sources": len(KB.sources), "topics": 3, "snapshot": "2026-11-20", "retrieval": "本機 TF-IDF 字元向量", "local_only": True})
        if p.path == "/api/sources":
            return self.send(KB.sources)
        if p.path == "/api/wiki":
            topic = q.get("topic", ["part_time"])[0]
            page = next((x for x in KB.wiki() if x["id"] == topic), None)
            if not page:
                return self.send({"error": "找不到主題"}, 404)
            path = ROOT / page["path"]
            return self.send({**page, "markdown": path.read_text(encoding="utf-8") if path.exists() else "Wiki 尚未建立"})
        if p.path.startswith("/api/jobs/"):
            with LOCK:
                result = JOBS.get(p.path.rsplit("/", 1)[-1])
            return self.send(result or {"error": "工作不存在"}, 200 if result else 404)
        if p.path == "/api/results":
            files = sorted((ROOT / "outputs").glob("evaluation-*.json"), reverse=True)
            return self.send(json.loads(files[0].read_text(encoding="utf-8")) if files else {"status": "not_run", "message": "尚未執行模型評估，沒有預填或模擬成績。"})
        assets = {"/": ("index.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "text/javascript; charset=utf-8"), "/style.css": ("style.css", "text/css; charset=utf-8")}
        if p.path not in assets:
            return self.send({"error": "找不到頁面"}, 404)
        name, mime = assets[p.path]
        raw = (ROOT / "web" / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        if self.path != "/api/analyze":
            return self.send({"error": "找不到功能"}, 404)
        origin = self.headers.get("Origin")
        if origin and origin not in (f"http://127.0.0.1:{self.server.server_port}", f"http://localhost:{self.server.server_port}"):
            return self.send({"error": "不接受跨站請求"}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 40000:
                raise ValueError("請求大小不符")
            body = json.loads(self.rfile.read(size))
            text = body.get("text", "")
            mode = body.get("mode", "preview")
            topic = body.get("topic", "all")
            if not isinstance(text, str) or not 1 <= len(text.strip()) <= 5000:
                raise ValueError("請輸入1至5000字")
            if topic not in ("all", "part_time", "probation", "hours") or mode not in ("preview", "A", "B", "C"):
                raise ValueError("模式或主題不正確")
            backend = body.get("backend", "ollama")
            model_name = body.get("model", LocalModel().model)
            if not isinstance(model_name, str) or not 1 <= len(model_name) <= 120:
                raise ValueError("模型名稱不正確")
            model = LocalModel(backend=backend, model=model_name)
        except (ValueError, AttributeError, TypeError) as exc:
            return self.send({"error": str(exc)}, 400)
        if mode == "preview":
            return self.send({"status": "done", "result": KB.preview(text, topic)})
        if not BUSY.acquire(blocking=False):
            return self.send({"error": "本機模型正在處理另一件查證，請稍後再試。"}, 409)
        job_id = uuid.uuid4().hex
        with LOCK:
            now = time.time()
            for old in [key for key, value in JOBS.items() if now - value["created"] > 1800]:
                del JOBS[old]
            JOBS[job_id] = {"status": "running", "created": now}
        def progress(message):
            with LOCK:
                JOBS[job_id]["stage"] = message
        def work():
            try:
                value = {"status": "done", "result": analyze(text, mode, topic, model=model, kb=KB, progress=progress)}
            except Exception as exc:
                value = {"status": "error", "error": str(exc)}
            with LOCK:
                JOBS[job_id].update(value)
            BUSY.release()
        threading.Thread(target=work, daemon=True).start()
        return self.send({"status": "running", "job_id": job_id}, 202)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    print(f"Labor Wiki: http://127.0.0.1:{args.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
