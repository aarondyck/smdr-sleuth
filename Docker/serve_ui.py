"""
Serve the built React app and proxy the API paths to the FastAPI backend.

The browser talks to one origin (port 5173). Requests for /calls and
/records are forwarded to the backend on port 8000 (the same routes the
Vite dev server proxies). Everything else is a static file from the build,
with index.html as the fallback for client-side routes.

Standard library only, so the runtime image needs no extra packages.
"""
import os
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

DIST_DIR = os.environ.get('SMDR_WEB_DIST', '/app/web/dist')
API_TARGET = os.environ.get('SMDR_API_TARGET', 'http://127.0.0.1:8000')
PORT = int(os.environ.get('SMDR_WEB_PORT', '5173'))
BIND = os.environ.get('SMDR_WEB_BIND', '0.0.0.0')
API_PREFIXES = ('/calls', '/records')


class UIHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIST_DIR, **kwargs)

    def do_GET(self):
        if self.path.split('?', 1)[0].startswith(API_PREFIXES):
            return self.proxy()
        # Fall back to index.html for paths that are not real files.
        path = self.translate_path(self.path)
        if not os.path.exists(path):
            self.path = '/index.html'
        return super().do_GET()

    def proxy(self):
        url = API_TARGET + self.path
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                status, body = resp.status, resp.read()
                ctype = resp.headers.get('Content-Type', 'application/json')
        except urllib.error.HTTPError as e:
            status, body = e.code, e.read()
            ctype = e.headers.get('Content-Type', 'application/json')
        except urllib.error.URLError:
            status, body = 502, b'{"detail":"backend unavailable"}'
            ctype = 'application/json'
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        # Keep container logs readable: one line per request on stdout.
        print(f"{self.address_string()} - {fmt % args}", flush=True)


if __name__ == '__main__':
    server = ThreadingHTTPServer((BIND, PORT), UIHandler)
    print(f"SMDR web UI on {BIND}:{PORT} (dist={DIST_DIR}, api={API_TARGET})", flush=True)
    server.serve_forever()
