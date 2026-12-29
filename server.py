"""DotReel server: lists and streams the videos in one folder."""
import json, secrets, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

TYPES = {".mp4": "video/mp4", ".m4v": "video/mp4", ".webm": "video/webm",
         ".mov": "video/quicktime", ".mkv": "video/x-matroska"}

def scan(root):
    out = []
    for p in sorted(Path(root).rglob("*")):
        if p.suffix.lower() in TYPES and p.is_file():
            rel = p.relative_to(root).as_posix()
            out.append({"name": p.stem, "path": rel, "size": p.stat().st_size,
                        "url": "/video/" + quote(rel)})
    return out

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # pythonw has no stderr
        pass

    def reply(self, code, headers):
        self.send_response(code)
        self.send_header("Access-Control-Allow-Origin", "*")
        for k, v in headers.items():
            self.send_header(k, str(v))
        self.end_headers()

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        url = urlsplit(self.path)
        key = parse_qs(url.query).get("key", [""])[0]
        if not secrets.compare_digest(key.encode(), self.server.key.encode()):
            return self.reply(401, {"Content-Length": 0})
        if url.path == "/api/videos":
            body = json.dumps(scan(self.server.root)).encode()
            self.reply(200, {"Content-Type": "application/json", "Content-Length": len(body)})
            if self.command == "GET":
                self.wfile.write(body)
        elif url.path.startswith("/video/"):
            self.video(unquote(url.path[7:]))
        else:
            self.reply(404, {"Content-Length": 0})

    def video(self, rel):
        root = self.server.root
        try:
            p = (root / rel).resolve()
            ok = p.is_relative_to(root) and p.suffix.lower() in TYPES and p.is_file()
        except (OSError, ValueError):
            ok = False
        if not ok:
            return self.reply(404, {"Content-Length": 0})
        size = p.stat().st_size
        start, end, code = 0, size - 1, 200
        rng = self.headers.get("Range", "")
        if rng.startswith("bytes="):
            try:
                a, b = rng[6:].split(",")[0].split("-")
                if a:
                    start, end = int(a), min(int(b), end) if b else end
                else:
                    start = max(size - int(b), 0)
                code = 206
            except ValueError:
                pass
        if code == 206 and start > end:
            return self.reply(416, {"Content-Range": f"bytes */{size}", "Content-Length": 0})
        head = {"Content-Type": TYPES[p.suffix.lower()], "Accept-Ranges": "bytes",
                "Content-Length": end - start + 1}
        if code == 206:
            head["Content-Range"] = f"bytes {start}-{end}/{size}"
        try:
            self.reply(code, head)
            if self.command == "HEAD":
                return
            with p.open("rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0 and not self.server.stopped:
                    chunk = f.read(min(left, 262144))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except ConnectionError:
            pass  # players drop connections when seeking

def start(root, key, port=8420):
    httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    httpd.root, httpd.key, httpd.stopped = Path(root).resolve(), key, False
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd

def stop(httpd):
    httpd.stopped = True
    httpd.shutdown()
    httpd.server_close()
