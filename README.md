# qshare

> Airgap file transfer via animated QR codes. Works completely offline.

**qshare** transfers files between airgapped machines (or a laptop and a phone) using animated QR codes displayed on one screen and scanned by another's camera. No network, no server, no cloud required during transfer.

---

## Quick Start

```bash
python3 main.py
```

Open `http://localhost:3000/` in your browser. The landing page lets you pick **Send** or **Receive** mode.

### With HTTPS (required for camera on non-localhost)

```bash
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -sha256 -days 365 -nodes -subj "/CN=localhost"
python3 main.py
```

If `cert.pem` and `key.pem` exist, the server automatically switches to HTTPS.

### Custom Port

```bash
PORT=8080 python3 main.py
```

### Share a local file automatically

Pass a path to a local file and the sender page will load it from the server and
start playing on its own — no file picker needed. Handy when the machine running
the server is the one showing the QR codes.

```bash
python3 main.py ~/Downloads/notes.pdf
```

The server exposes the file through two endpoints:

| Endpoint | Description |
|----------|-------------|
| `GET /send-info` | JSON metadata (`enabled`, `filename`, `size`) for the shared file |
| `GET /send-file` | Raw bytes of the shared file |

The sender pages (`/` and `/sender.html`) call these on load. Without a file
argument the endpoints report `enabled: false` and the normal picker is used.

---

## Pages
| URL | Description |
|-----|-------------|
| [GitHub Pages](https://sahil-ramagiri.github.io/qshare/) | Live hosted version (auto-deploys from `main`) |
| `/` | Landing page with Send/Receive mode toggle, offline-ready |
| `/sender.html` | Standalone sender (QR code generator) |
| `/receiver.html` | Standalone receiver (QR code scanner + camera) |

All pages work offline after the first load (service worker caches everything).

---

## Usage

### Sending
1. Open the UI and select **SEND** (or go directly to `/sender.html`).
2. Drop a file or click to select one.
3. Choose **Speed** (default 3 FPS) and **Chunk Size** (1024B recommended).
4. Hit **PLAY**. Animated QR codes will display on screen.

### Receiving
1. Open the UI on a second device and select **RECEIVE** (or go to `/receiver.html`).
2. Start the camera and point it at the sender's QR codes.
3. Watch the progress bar fill up.

### Replay (if chunks are missed)
1. The receiver shows a red list of **Missing Chunks** (e.g., `15, 42, 102-105`).
2. Type these into the **Replay chunks** box on the sender and hit **GO**.

### Finalize
- **DOWNLOAD LOCAL** -- saves the file to the current device.
- **UPLOAD TO SERVER** -- sends the file back to the server (into the `received/` folder).
- **CLEAR** -- resets sender or receiver to start fresh.

---

## Offline Use

The landing page registers a service worker that caches all assets on first visit. After that, you can disconnect from the network entirely and continue using Send/Receive.

---

## Troubleshooting (Android Camera)

Android Chrome blocks the camera on non-localhost HTTP. **Use HTTPS.**

1. **Security Warning**: Click **Advanced** > **Proceed to [IP] (unsafe)**.
2. **Blank Camera**: Ensure you used `https://`, granted camera permissions, and the firewall allows the port.

---

## Project Structure

```
main.py              # Unified server (HTTP/HTTPS + upload + optional shared file)
public/
  index.html         # Landing page (send/receive toggle, offline-ready)
  sender.html        # Standalone sender
  receiver.html      # Standalone receiver
  qcam.js            # WYSIWYG camera capture module (device switch, quality, scan region)
  jsQR.js            # QR scanner library (local)
  sw.js              # Service worker for offline caching
  manifest.json      # PWA manifest
```

## Dependencies

- **Python 3** -- no external libraries (uses `http.server` and `ssl`)
- `jsQR.js` -- bundled locally for offline use
- `qrcode.min.js` -- loaded from CDN, cached by service worker
