# qshare
> Airgap file transfer via animated QR codes.

**qshare** allows you to transfer files between airgapped machines (or a laptop and a phone) using a series of animated QR codes displayed on one screen and scanned by another's camera.

---

## 🚀 Setup & Running

The project runs as two separate processes to ensure the Sender and Receiver are isolated.

### 1. Generate SSL Certificate
The Receiver **must** run over HTTPS for modern browsers (especially Chrome on Android) to allow camera access.

```bash
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -sha256 -days 365 -nodes -subj "/CN=localhost"
```

### 2. Start the Sender (Port 3001)
Run this on the machine that **has** the file you want to send.
```bash
python3 -m http.server 3001 --directory public
```
Access at: `http://localhost:3001/sender.html`

### 3. Start the Receiver Server (Port 3002)
Run this on the machine hosting the receiver web app.
```bash
python3 receiver_https.py
```
Access at: `https://<your-ip>:3002/receiver.html`

---

## 📁 Usage Workflow

### Step 1: Prepare the Sender
1. Open the Sender UI on your laptop.
2. Drag and drop any file (ZIP, TXT, etc.).
3. Choose a **Speed** (default 3 FPS) and **Chunk Size** (1024B recommended for large screens).
4. Hit **▶ PLAY**.

### Step 2: Receive the File
1. Open the Receiver UI on your phone (or second laptop) via the HTTPS link.
2. Accept the "Insecure Connection" warning (since you're using a self-signed cert).
3. The camera should auto-start. Point it at the Sender's QR code.
4. Watch the progress bar fill up.

### Step 3: Manual Replay (If chunks are missed)
If the airgap/lighting causes some chunks to be missed:
1. The Receiver UI will show a red list of **Missing Chunks** (e.g., `15, 42, 102-105`).
2. Type these numbers into the **"Replay chunks"** box on the Sender UI.
3. Hit **GO**. The sender will loop only through those specific chunks until they are captured.

### Step 4: Finalize
Once 100% is reached:
- **DOWNLOAD LOCAL**: Saves the file to your current device.
- **UPLOAD TO SERVER**: Sends the file over Tailscale back to the server laptop.

---

## 🛠 Troubleshooting (Android Camera)

Android Chrome blocks the camera on non-localhost HTTP sites. **You must use HTTPS.**

1. **Security Warning**: When you see "Your connection is not private", click **Advanced** -> **Proceed to [IP] (unsafe)**.
2. **Blank Camera**: 
   - Check if you used `https://` instead of `http://`.
   - Ensure you granted camera permissions.
   - If using a Tailscale IP, ensure the laptop's firewall (ufw) allows port 3002.

---

## 📦 Dependencies
- `jsQR.js`: Localized for offline/airgap use.
- `qrcode.min.js`: Localized for offline use.
- **Python 3**: No external libraries needed (uses `http.server` and `ssl`).
