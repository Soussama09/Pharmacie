const SHELL_CACHE = "pharmacare-shell-v1";
const DATA_CACHE = "pharmacare-offline-data-v1";
const SHELL_ASSETS = [
  "/offline/",
  "/static/pharma/css/pharmacare.css",
  "/static/pharma/css/site.css?v=4",
  "/static/pharma/js/local-tools.js?v=1",
  "/static/pharma/js/offline-catalog.js",
  "/static/pharma/js/pwa.js?v=1",
  "/static/pharma/js/fluid-glass.js",
  "/static/pharma/images/pwa-icon.svg",
];
const OFFLINE_DATA_PATH = "/catalogue/offline-data/";

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE)
      .then((cache) => cache.addAll(SHELL_ASSETS))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys
        .filter((key) => key.startsWith("pharmacare-") && ![SHELL_CACHE, DATA_CACHE].includes(key))
        .map((key) => caches.delete(key))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin) return;

  if (url.pathname === OFFLINE_DATA_PATH) {
    event.respondWith((async () => {
      try {
        const response = await fetch(request);
        if (response.ok) {
          const cache = await caches.open(DATA_CACHE);
          await cache.put(request, response.clone());
        }
        return response;
      } catch (error) {
        const cache = await caches.open(DATA_CACHE);
        const cached = await cache.match(request);
        if (cached) return cached;
        return new Response(JSON.stringify({ error: "Offline catalogue not available yet." }), {
          status: 503,
          headers: { "Content-Type": "application/json" },
        });
      }
    })());
    return;
  }

  if (request.mode === "navigate") {
    event.respondWith(fetch(request).catch(async () => (
      await (await caches.open(SHELL_CACHE)).match("/offline/")
      || new Response("Offline page is not cached yet.", { status: 503, headers: { "Content-Type": "text/plain" } })
    )));
    return;
  }

  if (url.pathname.startsWith("/static/")) {
    event.respondWith((async () => {
      const shellCache = await caches.open(SHELL_CACHE);
      const cached = await shellCache.match(request);
      if (cached) return cached;
      const response = await fetch(request);
      if (response.ok) {
        await shellCache.put(request, response.clone());
      }
      return response;
    })());
  }
});
