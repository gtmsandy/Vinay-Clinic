/* Vinay PWA Service Worker — Static Public Assets ONLY.
 * SECURITY RULE: NEVER cache /api/v1/*, prescriptions, clinical notes, or authenticated patient/doctor HTML.
 */
const CACHE_NAME = "vinay-static-v1";
const STATIC_ASSETS = ["/manifest.json", "/icon.svg"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.origin !== self.location.origin) {
    return;
  }
  // Never cache API calls or authenticated patient/doctor routes
  if (
    url.pathname.startsWith("/api/") ||
    url.pathname.includes("/patient/") ||
    url.pathname.includes("/doctor/")
  ) {
    return;
  }

  // Only cache versioned Next static assets and public manifest/icon
  if (url.pathname.startsWith("/_next/static/") || STATIC_ASSETS.includes(url.pathname)) {
    event.respondWith(
      caches.match(event.request).then(
        (cached) =>
          cached ||
          fetch(event.request).then((resp) => {
            if (resp.ok) {
              const copy = resp.clone();
              caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy));
            }
            return resp;
          })
      )
    );
  }
});
