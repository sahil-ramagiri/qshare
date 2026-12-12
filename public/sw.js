const CACHE_NAME = 'qshare-v3';
const PRECACHE_URLS = [
  './',
  './index.html',
  './sender.html',
  './receiver.html',
  './qcam.js',
  './jsQR.js',
  './manifest.json',
  'https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js',
  'https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&display=swap'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(PRECACHE_URLS))
  );
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  // Never cache dynamic server endpoints: the shared file can change between
  // runs and uploads are stateful. Let the browser talk to the server directly.
  const isDynamic = url.pathname === '/send-info'
    || url.pathname === '/send-file'
    || url.pathname === '/upload';
  if (event.request.method !== 'GET' || isDynamic) return;

  event.respondWith(
    caches.match(event.request).then(cached => {
      if (cached) return cached;
      return fetch(event.request).then(response => {
        if (response && response.status === 200) {
          const clone = response.clone();
          caches.open(CACHE_NAME).then(cache => cache.put(event.request, clone));
        }
        return response;
      }).catch(() => {
        // Offline fallback — if font request fails, just let the CSS fallback handle it
        return new Response('', { status: 503, statusText: 'Offline' });
      });
    })
  );
});
