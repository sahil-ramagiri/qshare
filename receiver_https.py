import http.server
import ssl
import os

PORT = 3002
DIRECTORY = "public"

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_POST(self):
        if self.path == '/upload':
            content_length = int(self.headers['Content-Length'])
            filename = self.headers.get('X-Filename', 'uploaded_file')
            
            # Create 'received' directory if it doesn't exist
            os.makedirs('received', exist_ok=True)
            
            file_data = self.rfile.read(content_length)
            with open(os.path.join('received', filename), 'wb') as f:
                f.write(file_data)
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(b'{"status": "ok"}')
        else:
            self.send_error(404)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'X-Filename, Content-Type')
        self.end_headers()

print(f"Starting HTTPS Receiver on https://localhost:{PORT}/receiver.html")
print("Note: You will see a security warning in your browser. Click 'Advanced' -> 'Proceed' to bypass.")

httpd = http.server.HTTPServer(('0.0.0.0', PORT), Handler)
context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.load_cert_chain(certfile='cert.pem', keyfile='key.pem')
httpd.socket = context.wrap_socket(httpd.socket, server_side=True)

try:
    httpd.serve_forever()
except KeyboardInterrupt:
    print("\nStopping HTTPS Receiver.")
