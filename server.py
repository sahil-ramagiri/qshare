#!/usr/bin/env python3
"""
qshare server — serves sender page on Laptop A.
Receiver page (receiver.html) is a standalone file; copy it to Laptop B
and open with: python3 -m http.server 8080
"""
import http.server
import socketserver
import os

PORT = int(os.environ.get("PORT", 3000))
DIRECTORY = os.path.join(os.path.dirname(__file__), "public")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def log_message(self, fmt, *args):
        print(f"  {self.address_string()} — {fmt % args}")


print(f"""
╔══════════════════════════════════════════╗
║            qshare — sender              ║
╠══════════════════════════════════════════╣
║  Sender UI:  http://localhost:{PORT}/sender.html
║
║  Receiver:   Copy public/receiver.html   ║
║              to Laptop B, then:          ║
║              python3 -m http.server 8080 ║
╚══════════════════════════════════════════╝
""")

with socketserver.TCPServer(("", PORT), Handler) as httpd:
    httpd.allow_reuse_address = True
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
