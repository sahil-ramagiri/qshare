"use strict";
/**
 * qcam.js — WYSIWYG capture module for qshare receivers.
 *
 * Guarantees:
 *   1. The <video> preview renders the FULL sensor frame (object-fit: contain)
 *      — no pixels are hidden by cropping.
 *   2. The overlay frame marks, in screen coordinates, the EXACT rectangle
 *      (in video pixel coordinates) that jsQR scans — no mismatch.
 *   3. Devices are switchable at runtime; quality (resolution / focus /
 *      zoom / torch) is driven by real track capabilities when available.
 */
(function () {

  function QCam(opts) {
    const q = this;
    q.opt = opts;
    q.video = opts.video;
    q.canvas = opts.canvas;
    q.overlay = opts.overlay;
    q.frame = opts.frame;

    q.devices = [];
    q.deviceIndex = -1;
    q.currentDeviceId = null;
    q.stream = null;
    q.track = null;

    q.scanning = false;
    q.raf = 0;
    q.busy = false;

    q.region = opts.region !== undefined ? opts.region : 0.85;   // fraction of min(frame dim)
    q.maxSide = opts.maxScanSide !== undefined ? opts.maxScanSide : 1600; // px, 0 = native
    q.preset = opts.preset || 'max';                              // '720'|'1080'|'2160'|'max'

    q.zoomCaps = null;
    q.torchAvail = false;
    q.torch = false;

    q._onDeviceChange = () => { if (q.currentDeviceId) this.refreshDevices(); };
  }

  const PRESETS = {
    '720':  { width: 1280, height: 720 },
    '1080': { width: 1920, height: 1080 },
    '2160': { width: 3840, height: 2160 },
    'max':  { width: 4096, height: 3072 }
  };

  QCam.prototype._emit = function () {
    const vid = this.video;
    if (this.opt.onState) this.opt.onState({
      devices: this.devices,
      deviceIndex: this.deviceIndex,
      deviceId: this.currentDeviceId,
      preset: this.preset,
      region: this.region,
      maxSide: this.maxSide,
      width: vid.videoWidth,
      height: vid.videoHeight,
      fps: this.track && this.track.getSettings ? (this.track.getSettings().frameRate || 0) : 0,
      zoomCaps: this.zoomCaps,
      torchAvail: this.torchAvail,
      torch: this.torch
    });
  };

  QCam.prototype._videoConstraints = function (deviceId) {
    const base = PRESETS[this.preset] || PRESETS['max'];
    const sel = deviceId
      ? { deviceId: { exact: deviceId } }
      : { facingMode: 'environment' };
    return {
      ...sel,
      width: { ideal: base.width },
      height: { ideal: base.height },
      frameRate: { ideal: 30, max: 60 }
    };
  };

  QCam.prototype.start = async function (deviceId) {
    this.stop();
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      throw new Error('Camera API unavailable (insecure context?)');
    }

    let stream;
    if (deviceId) {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: this._videoConstraints(deviceId), audio: false });
      } catch (e) {
        stream = await navigator.mediaDevices.getUserMedia({ video: this._videoConstraints(), audio: false });
      }
    } else {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: this._videoConstraints(), audio: false });
      } catch (e) {
        stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      }
    }

    this.stream = stream;
    this.track = stream.getVideoTracks()[0];
    this.currentDeviceId = this.track.getSettings().deviceId || null;
    this.video.srcObject = stream;
    await this.video.play();

    // Let the camera drive focus/exposure continuously (recommended for QR) if supported.
    try {
      await this.track.applyConstraints({
        advanced: [{ focusMode: 'continuous', exposureMode: 'continuous' }]
      });
    } catch (e) { /* not supported — fine */ }

    const caps = this.track.getCapabilities ? this.track.getCapabilities() : {};
    this.zoomCaps = caps.zoom || null;
    this.torchAvail = !!caps.torch;

    if ('ondevicechange' in navigator.mediaDevices) {
      navigator.mediaDevices.addEventListener('devicechange', this._onDeviceChange);
    }

    this.scanning = true;
    this._layout();
    this._loop();
    await this.refreshDevices();
    return this.currentDeviceId;
  };

  QCam.prototype.stop = function () {
    this.scanning = false;
    cancelAnimationFrame(this.raf);
    if (this.stream) {
      this.stream.getTracks().forEach(t => t.stop());
      this.stream = null;
      this.track = null;
    }
    this.video.srcObject = null;
    if ('ondevicechange' in navigator.mediaDevices) {
      navigator.mediaDevices.removeEventListener('devicechange', this._onDeviceChange);
    }
    this.zoomCaps = null;
    this.torchAvail = false;
    this.torch = false;
  };

  QCam.prototype.refreshDevices = async function () {
    if (!navigator.mediaDevices) return;
    const list = await navigator.mediaDevices.enumerateDevices();
    this.devices = list.filter(d => d.kind === 'videoinput');
    if (this.currentDeviceId) {
      const i = this.devices.findIndex(d => d.deviceId === this.currentDeviceId);
      this.deviceIndex = i >= 0 ? i : (this.devices.length ? 0 : -1);
    } else {
      this.deviceIndex = this.devices.length ? 0 : -1;
    }
    this._emit();
  };

  QCam.prototype.cycle = function (dir) {
    if (!this.devices.length) return;
    const next = (this.deviceIndex + dir + this.devices.length) % this.devices.length;
    this._emit(); // provisional
    return this.start(this.devices[next].deviceId);
  };

  QCam.prototype.setPreset = function (preset) {
    this.preset = preset;
    if (this.currentDeviceId) return this.start(this.currentDeviceId);
    return Promise.resolve();
  };

  QCam.prototype.setRegion = function (f) {
    this.region = Math.min(1, Math.max(0.2, f));
    this._layout();
    this._emit();
  };

  QCam.prototype.setMaxSide = function (px) {
    this.maxSide = px; // 0 = native full-crop decode
    this._emit();
  };

  QCam.prototype.setZoom = async function (v) {
    if (!this.zoomCaps) return;
    const z = Math.min(this.zoomCaps.max, Math.max(this.zoomCaps.min, v));
    try {
      await this.track.applyConstraints({ advanced: [{ zoom: z }] });
      this.zoom = z;
      this._emit();
    } catch (e) { /* ignore */ }
  };

  QCam.prototype.setTorch = async function (on) {
    if (!this.torchAvail) return;
    try {
      await this.track.applyConstraints({ advanced: [{ torch: !!on }] });
      this.torch = !!on;
      this._emit();
    } catch (e) { /* ignore */ }
  };

  /**
   * WYSIWYG mapping: the video element shows the full frame via
   * object-fit:contain. Compute the same 'contain' transform by hand to place
   * the overlay frame exactly over the video-space scan rect. Any gap between
   * box and frame is letterbox — scanned pixels == displayed pixels.
   */
  QCam.prototype._layout = function () {
    const vid = this.video;
    const vw = vid.videoWidth, vh = vid.videoHeight;
    if (!vw || !vh || !this.frame) return;
    const v = vid.getBoundingClientRect();
    const o = this.overlay.getBoundingClientRect();

    const scale = Math.min(v.width / vw, v.height / vh);
    const dispW = vw * scale, dispH = vh * scale;
    const offX = (v.left - o.left) + (v.width - dispW) / 2;
    const offY = (v.top - o.top) + (v.height - dispH) / 2;

    // Scan rect in VIDEO pixel space: central square of side = region * min(vw,vh)
    const side = Math.round(Math.min(vw, vh) * this.region);
    this.scanRect = {
      sx: Math.round((vw - side) / 2),
      sy: Math.round((vh - side) / 2),
      side
    };

    this.frame.style.left = (offX + this.scanRect.sx * scale) + 'px';
    this.frame.style.top = (offY + this.scanRect.sy * scale) + 'px';
    this.frame.style.width = (side * scale) + 'px';
    this.frame.style.height = (side * scale) + 'px';
  };

  QCam.prototype._loop = function () {
    if (!this.scanning) return;
    const vid = this.video, cvs = this.canvas;
    if (vid.readyState >= 2 && vid.videoWidth > 0 && !this.busy && this.scanRect) {
      this.busy = true;
      try {
        const { sx, sy, side } = this.scanRect;
        const T = this.maxSide > 0 ? Math.min(this.maxSide, side) : side;
        if (cvs.width !== T || cvs.height !== T) { cvs.width = T; cvs.height = T; }
        const ctx = cvs.getContext('2d', { willReadFrequently: true });
        ctx.drawImage(vid, sx, sy, side, side, 0, 0, T, T);
        const img = ctx.getImageData(0, 0, T, T);
        const res = jsQR(img.data, T, T, { inversionAttempts: 'dontInvert' });
        if (res && res.data) this.opt.onDecode(res.data);
      } catch (e) { /* keep scanning */ }
      this.busy = false;
    }
    this.raf = requestAnimationFrame(() => this._loop());
  };

  if (typeof window !== 'undefined') window.QCam = QCam;
})();
