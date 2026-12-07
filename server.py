#!/usr/bin/env python3
"""Quest App - local web frontend for an Obsidian vault.

Usage:
    python3 server.py --vault ~/Documents/obsidian-vault --port 8765

Then open http://localhost:8765
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from quest_core import App

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

APP = None


def app() -> App:
    assert APP is not None, "app not initialised"
    return APP


class Handler(BaseHTTPRequestHandler):
    server_version = "QuestApp/0.2"

    # --- helpers ------------------------------------------------------
    def _json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _error(self, message, status=400):
        self._json({"error": str(message)}, status)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {}

    def _static(self, path: str):
        rel = path.lstrip("/") or "index.html"
        target = (STATIC_DIR / rel).resolve()
        if STATIC_DIR not in target.parents and target != STATIC_DIR:
            return self._error("forbidden", 403)
        if not target.is_file():
            target = STATIC_DIR / "index.html"
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{ctype}; charset=utf-8" if ctype.startswith("text/") or ctype.endswith("javascript") else ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format, *args):  # noqa: A002
        if "/api/" in (args[0] if args else ""):
            super().log_message(format, *args)

    # --- routing ------------------------------------------------------
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        try:
            if path == "/api/state":
                return self._json(app().snapshot())
            if path == "/api/focus":
                return self._json({"task": app().focus_task()})
            if path in ("/", "/index.html") or not path.startswith("/api/"):
                return self._static(path)
            self._error("not found", 404)
        except Exception as exc:  # noqa: BLE001
            self._error(exc, 500)

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        body = self._body()
        try:
            if path == "/api/task/toggle":
                done = app().toggle(body["id"], body.get("done"))
                return self._json({"id": body["id"], "done": done})
            if path == "/api/task/move":
                app().move(body["id"], body.get("day"), body.get("before"))
                return self._json({"ok": True})
            if path == "/api/task/quest":
                app().set_quest(body["id"], body.get("quest"))
                return self._json({"ok": True})
            if path == "/api/task/notes":
                app().set_notes(body["id"], body.get("notes", ""))
                return self._json({"ok": True})
            if path == "/api/task/time":
                total = app().add_time(body["id"], body.get("seconds", 0))
                return self._json({"id": body["id"], "seconds": total})
            if path == "/api/quest":
                quest = app().store.update_quest(
                    body["name"],
                    color=body.get("color"),
                    target_hours=body.get("target_hours"),
                )
                return self._json(quest)
            if path == "/api/scan":
                return self._json(app().snapshot())
            self._error("not found", 404)
        except KeyError as exc:
            self._error(f"missing field: {exc}", 400)
        except Exception as exc:  # noqa: BLE001
            self._error(exc, 500)


def pick_port(preferred: int) -> int:
    for port in range(preferred, preferred + 25):
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise SystemExit(f"No free port near {preferred}")


def main():
    global APP
    parser = argparse.ArgumentParser(description="Quest App server")
    parser.add_argument("--vault", default=str(Path.home() / "Documents" / "obsidian-vault"))
    parser.add_argument("--data", default=str(BASE_DIR / "data" / "state.json"))
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()

    APP = App(args.vault, args.data)
    tasks = app().snapshot()["tasks"]
    print(f"Vault:  {Path(args.vault).expanduser()}")
    print(f"Tasks:  {len(tasks)} gefunden")
    print(f"Daten:  {args.data}")

    port = pick_port(args.port)
    httpd = ThreadingHTTPServer((args.host, port), Handler)
    print(f"Server: http://{args.host}:{port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nBeendet.")


if __name__ == "__main__":
    main()
