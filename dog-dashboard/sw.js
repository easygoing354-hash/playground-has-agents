// Keeps the Dog Dashboard working offline. Bump the number when the icons or this file change.
const PREFIX = 'dog-dashboard-';
const VERSION = `${PREFIX}v1`;
const CORE = ['./', './manifest.webmanifest', './icon-192.png', './icon-512.png', './apple-touch-icon.png'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(CORE)).then(() => self.skipWaiting()));
});

// Other apps in this repo share the same origin, so only clear this app's old caches.
self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith(PREFIX) && k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

const scopePath = new URL('./', self.location).pathname;
const timeout = (ms) => new Promise((_, reject) => setTimeout(reject, ms));

// Network first so updates arrive, then the saved copy if the connection is slow or gone.
async function respond(req) {
  const cache = await caches.open(VERSION);
  const isPage = [scopePath, `${scopePath}index.html`].includes(new URL(req.url).pathname);
  const key = isPage ? './' : req;
  try {
    const res = await Promise.race([fetch(req), timeout(4000)]);
    if (res.ok) await cache.put(key, res.clone());
    // A server error shouldn't replace a working saved copy.
    return res.status >= 400 ? (await cache.match(key)) || res : res;
  } catch (err) {
    return (await cache.match(key)) || fetch(req);
  }
}

self.addEventListener('fetch', (e) => {
  if (e.request.method === 'GET' && new URL(e.request.url).origin === self.location.origin) {
    e.respondWith(respond(e.request));
  }
});
