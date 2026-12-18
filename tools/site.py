"""Public (LAN) web server for /srv/krasno/site on port 8090, read-only. Immutable tiles are cached, everything else is not."""
import os, gzip, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
SITE = "/srv/krasno/site"
class H(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"; extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".glb": "model/gltf-binary", ".webp": "image/webp", ".f32": "application/octet-stream"}
    def end_headers(s): s.send_header("Cache-Control", "public, max-age=31536000, immutable" if s.path.startswith(("/tiles/", "/vendor/")) else "no-cache"); super().end_headers()
    def list_directory(s, p): s.send_error(404)
    def log_message(s, *a): pass
    def do_GET(s):
        p = s.translate_path(s.path)
        if p.endswith((".json", ".glb", ".js", ".f32")) and "gzip" in s.headers.get("Accept-Encoding", "") and os.path.isfile(p):
            b = gz(p, os.stat(p).st_mtime_ns); s.send_response(200); s.send_header("Content-Type", s.guess_type(p)); s.send_header("Content-Encoding", "gzip"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
        else: super().do_GET()
@functools.lru_cache(700)
def gz(p, _): return gzip.compress(open(p, "rb").read(), 2)
ThreadingHTTPServer(("0.0.0.0", 8090), functools.partial(H, directory=SITE)).serve_forever()
