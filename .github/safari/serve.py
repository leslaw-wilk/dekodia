"""Test server for the Safari check: serves the repository root on the given port.

/nofonts/<path>  serves the same files but answers 404 for .woff2, to show the fallback fonts.
<page>.html?probe=<tag>  adds probe.js to the page; it POSTs its measurements to /__report,
which appends them to results/reports.jsonl.
"""
import functools, http.server, sys
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "results"; OUT.mkdir(exist_ok=True)

class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        url = urlsplit(self.path)
        path = url.path
        if path == "/__probe.js":
            return self._send(HERE / "probe.js", "text/javascript")
        if path.startswith("/nofonts/"):
            if path.endswith(".woff2"):
                return self.send_error(404)
            path = path[len("/nofonts"):]
        if "probe" in parse_qs(url.query):
            file = ROOT / (path.lstrip("/") or "index.html")
            if file.is_dir():
                file = file / "index.html"
            if file.suffix == ".html" and file.is_file():
                html = file.read_text(encoding="utf-8").replace("</body>", '<script src="/__probe.js"></script>\n</body>', 1)
                return self._send_bytes(html.encode("utf-8"), "text/html; charset=utf-8")
        self.path = path + (("?" + url.query) if url.query else "")
        return super().do_GET()

    def do_POST(self):
        if self.path != "/__report":
            return self.send_error(404)
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        with open(OUT / "reports.jsonl", "ab") as f:
            f.write(body + b"\n")
        self.send_response(204); self.end_headers()

    def _send(self, file, ctype):
        return self._send_bytes(file.read_bytes(), ctype)

    def _send_bytes(self, data, ctype):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.command if hasattr(self, "command") else "-", fmt % args))

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=str(ROOT))).serve_forever()
