// Rede primeiro (dados sempre novos); sem internet, usa a última cópia guardada.
const N = 'guia-tft-7';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(N).then(c => c.addAll(['./', 'meta.json', 'guia.json', 'icones.webp', 'augments.webp', 'sinergias.webp', 'arte.webp']))); });
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok) { const c = r.clone(); e.waitUntil(caches.open(N).then(x => x.put(e.request.url.split('?')[0], c))); }
    return r;
  }).catch(() => caches.match(e.request, { ignoreSearch: true }).then(r => r || Response.error())));
});
