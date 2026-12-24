/* InternChance service worker. A few pages and the static files open without internet. Pages are
   network-first; signed-in pages, shared links and personal data are never cached. */
const VERSION = "ic-__ASSET__";
const PAGES = __PAGES__;
const SHELL = ["/static/css/app.css?v=__ASSET__", "/static/js/app.js?v=__ASSET__", "/static/js/ic.js?v=__ASSET__", "/static/css/ic.css?v=__ASSET__",
  "/static/img/logo.svg", "/static/img/icon-192.png", "/static/img/ibtidaa-logo-card.png"].concat(PAGES);
const PRIVATE = /^\/(me|admin|account|auth|login|logout|m\/|s\/|u\/)/;

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => Promise.all(SHELL.map((u) => c.add(new Request(u, { credentials: "omit" })).catch(() => null)))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin || url.pathname.startsWith("/api/") || url.pathname.endsWith(".pdf")) return;
  if (PRIVATE.test(url.pathname)) return;
  if (url.pathname.startsWith("/static/")) {
    e.respondWith(caches.match(req).then((hit) => hit || fetch(req).then((res) => {
      const copy = res.clone(); caches.open(VERSION).then((c) => c.put(req, copy)); return res;
    })));
    return;
  }
  if (req.mode === "navigate") {
    e.respondWith(fetch(req).then((res) => {
      const priv = (res.headers.get("Cache-Control") || "").includes("no-store");
      if (res.ok && !priv) { const copy = res.clone(); caches.open(VERSION).then((c) => c.put(req, copy)); }
      return res;
    }).catch(() => caches.match(req).then((hit) => hit || caches.match(url.pathname).then((h2) => h2 || caches.match("/offline")))));
  }
});
