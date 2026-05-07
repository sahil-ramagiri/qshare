#!/usr/bin/env python3
"""
qshare server.
Serves the public/ UI and handles file uploads from the receiver.
Uses HTTPS if cert.pem/key.pem exist (required for camera access on non-localhost).
"""
import http.server
import ssl
import os
import sys

PORT = int(os.environ.get("PORT", 3000))
DIRECTORY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")
CERT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cert.pem")
KEY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "key.pem")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_POST(self):
        if self.path == "/upload":
            content_length = int(self.headers["Content-Length"])
            filename = self.headers.get("X-Filename", "uploaded_file")
            os.makedirs("received", exist_ok=True)
            file_data = self.rfile.read(content_length)
            with open(os.path.join("received", filename), "wb") as f:
                f.write(file_data)
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(b'{"status": "ok"}')
        else:
            self.send_error(404)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "X-Filename, Content-Type")
        self.end_headers()

    def log_message(self, fmt, *args):
        print(f"  {self.address_string()} - {fmt % args}")


use_https = os.path.isfile(CERT_FILE) and os.path.isfile(KEY_FILE)
scheme = "https" if use_https else "http"

print(f"""
+------------------------------------------+
|              qshare server               |
+------------------------------------------+
|  UI:       {scheme}://localhost:{PORT}/
|  Sender:   {scheme}://localhost:{PORT}/sender.html
|  Receiver: {scheme}://localhost:{PORT}/receiver.html
|  HTTPS:    {'ON (cert.pem found)' if use_https else 'OFF (no cert.pem)'}
|  Upload:   POST /upload
+------------------------------------------+
""")

if not use_https:
    print("  Note: Camera access requires HTTPS on non-localhost.")
    print("  Generate certs with:")
    print('  openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -sha256 -days 365 -nodes -subj "/CN=localhost"')
    print()

httpd = http.server.HTTPServer(("0.0.0.0", PORT), Handler)

if use_https:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile=CERT_FILE, keyfile=KEY_FILE)
    httpd.socket = context.wrap_socket(httpd.socket, server_side=True)

try:
    httpd.serve_forever()
except KeyboardInterrupt:
    print("\nStopped.")
