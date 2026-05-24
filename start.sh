#!/bin/sh
# Health check HTTP server (background) + Bot (foreground)
python -c "
import http.server, socketserver, os
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'ok')
    def log_message(self, *a): pass
httpd = socketserver.TCPServer(('0.0.0.0', 8080), H)
httpd.serve_forever()
" &
exec python -m app.main
