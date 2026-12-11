/* Pages et fichiers du site, lisibles sans connexion. Jamais /api : ce sont des données personnelles. */
const CACHE = "jobbip-1";
const MAXIMUM = 120;

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches
      .open(CACHE)
      .then((c) => c.addAll(["/offres"]))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches
      .keys()
      .then((noms) => Promise.all(noms.filter((n) => n !== CACHE).map((n) => caches.delete(n))))
      .then(() => self.clients.claim()),
  );
});

async function garder(demande, reponse) {
  if (!reponse.ok) return;
  const cache = await caches.open(CACHE);
  await cache.put(demande, reponse);
  const cles = await cache.keys();
  if (cles.length > MAXIMUM) await cache.delete(cles.find((c) => !c.url.endsWith("/offres")));
}

async function page(e) {
  try {
    const reponse = await fetch(e.request);
    e.waitUntil(garder(e.request.url, reponse.clone()));
    return reponse;
  } catch {
    return (await caches.match(e.request.url)) ?? (await caches.match("/offres")) ?? Response.error();
  }
}

async function fichier(e) {
  const garde = await caches.match(e.request);
  if (garde) return garde;
  const reponse = await fetch(e.request);
  e.waitUntil(garder(e.request, reponse.clone()));
  return reponse;
}

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.startsWith("/api/")) return;
  if (e.request.mode === "navigate") e.respondWith(page(e));
  else if (url.pathname.startsWith("/_next/static/")) e.respondWith(fichier(e));
});
