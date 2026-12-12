#!/usr/bin/env python3
"""
qshare server.
Serves the public/ UI and handles file uploads from the receiver.
Uses HTTPS if cert.pem/key.pem exist (required for camera access on non-localhost).

Optionally pass a local file path to share it automatically:

    python3 main.py path/to/file

The sender page then loads that file from this server and streams it as QR
chunks, so the browser only has to display the codes for the receiving camera.
"""
import argparse
import http.server
import json
import os
import shutil
import ssl
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIRECTORY = os.path.join(BASE_DIR, "public")
CERT_FILE = os.path.join(BASE_DIR, "cert.pem")
KEY_FILE = os.path.join(BASE_DIR, "key.pem")


def parse_args():
    parser = argparse.ArgumentParser(
        description="qshare - transfer files over animated QR codes"
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="optional local file to serve to the sender page automatically",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", 3000)),
        help="port to listen on (default: $PORT or 3000)",
    )
    return parser.parse_args()


ARGS = parse_args()
PORT = ARGS.port
SHARED_FILE = os.path.abspath(os.path.expanduser(ARGS.file)) if ARGS.file else None

if SHARED_FILE and not os.path.isfile(SHARED_FILE):
    print(f"qshare: not a file: {SHARED_FILE}", file=sys.stderr)
    sys.exit(1)


def human_size(n):
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.2f} MB"


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def _send_json(self, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_shared_file(self):
        try:
            file = open(SHARED_FILE, "rb")
        except OSError:
            self.send_error(404, "Shared file is no longer available")
            return
        with file:
            size = os.fstat(file.fileno()).st_size
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(size))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            shutil.copyfileobj(file, self.wfile)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/send-info":
            if SHARED_FILE:
                size = os.path.getsize(SHARED_FILE) if os.path.isfile(SHARED_FILE) else 0
                self._send_json(
                    {
                        "enabled": True,
                        "filename": os.path.basename(SHARED_FILE),
                        "size": size,
                    }
                )
            else:
                self._send_json({"enabled": False})
            return
        if path == "/send-file":
            if SHARED_FILE:
                self._send_shared_file()
            else:
                self.send_error(404, "No shared file was given to the server")
            return
        super().do_GET()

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

if SHARED_FILE:
    print(f"  Sharing:  {SHARED_FILE}")
    print(f"            {human_size(os.path.getsize(SHARED_FILE))} -> sender loads it automatically")
    print()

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
