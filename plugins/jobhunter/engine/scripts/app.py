#!/usr/bin/env python3
"""jobhunter app: a local page listing every send, with buttons that update the pipeline.

  python3 scripts/app.py          # opens http://127.0.0.1:4321 in your browser
  python3 scripts/app.py --no-open
  python3 scripts/app.py --port 4400

Only listens on this computer (127.0.0.1). Stop it with Ctrl+C.
"""
import datetime as dt, json, sys, webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

APP_DIR = build.ROOT / "app"
PORT = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 4321
ACTIONS = {"SEND", "FOLLOWUP", "REPLIED", "CLOSE", "UNDO", "SKIP", "REWRITE"}


def snapshot():
    build.TODAY = dt.date.today()
    rows = []
    for c in build.load():
        d = {k: v for k, v in c.items() if k != "_path"}
        d["status"] = d.get("status", "research")
        d["page_url"] = build.page_url(d["slug"])
        due = build.followup_due(c)
        d["followup_due"] = {"n": due[0], "on": due[1].isoformat()} if due else None
        d["problems"] = build.problems(c)
        rows.append(d)
    return {"today": build.TODAY.isoformat(), "goal": build.CFG["goal"], "name": build.CFG.get("name", ""), "companies": rows}


def rebuild_outputs():
    companies = build.load()
    build.write_pipeline(companies)
    build.write_today(companies)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(APP_DIR), **kw)

    def log_message(self, fmt, *args):  # quiet
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] in ("/api/data", "/data.json"):
            return self.send_json(snapshot())
        return super().do_GET()

    def do_POST(self):
        if self.path not in ("/api/action", "/api/edit"):
            return self.send_json({"error": "not found"}, 404)
        # Only accept requests from this app's own page.
        origin = self.headers.get("Origin", "")
        if origin and origin not in (f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"):
            return self.send_json({"error": "forbidden"}, 403)
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            slug, kind = req.get("slug"), req.get("kind")
        except (ValueError, AttributeError):
            return self.send_json({"error": "bad request"}, 400)
        if self.path == "/api/action" and kind not in ACTIONS:
            return self.send_json({"error": "unknown action"}, 400)
        build.TODAY = dt.date.today()
        match = [c for c in build.load() if c["slug"] == slug]
        if not match:
            return self.send_json({"error": "unknown company"}, 404)
        if self.path == "/api/edit":
            applied = build.edit_field(match[0], req.get("field"), req.get("value"))
        else:
            applied = build.apply_action(match[0], kind, req.get("note", ""))
        rebuild_outputs()
        return self.send_json({"applied": applied, **snapshot()})


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}/"
    print(f"jobhunter app running at {url}  (Ctrl+C to stop)")
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
