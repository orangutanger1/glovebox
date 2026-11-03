# PUT /<path> -> OUT/<path>; GET /f/<path> -> serves ROOT/<path> (for figma.createImage)
import http.server, os, sys
OUT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
class H(http.server.BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET,PUT,POST,OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()
    def do_PUT(self):
        n = int(self.headers['Content-Length']); data = self.rfile.read(n)
        p = os.path.normpath(os.path.join(OUT, self.path.lstrip('/')))
        assert p.startswith(OUT)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(data)
        self.send_response(200); self._cors(); self.end_headers(); self.wfile.write(b'ok')
    do_POST = do_PUT
    def do_GET(self):
        if self.path.startswith('/f/'):
            p = os.path.normpath(os.path.join(ROOT, self.path[3:].split('?')[0]))
            if p.startswith(ROOT) and os.path.isfile(p):
                d = open(p, 'rb').read()
                self.send_response(200); self._cors(); self.send_header('Content-Type', 'application/octet-stream')
                self.send_header('Content-Length', str(len(d))); self.end_headers(); self.wfile.write(d); return
            self.send_response(404); self._cors(); self.end_headers(); return
        self.send_response(200); self._cors(); self.end_headers(); self.wfile.write(b'ok')
    def log_message(self, fmt, *a): pass
http.server.ThreadingHTTPServer(('127.0.0.1', 9232), H).serve_forever()
