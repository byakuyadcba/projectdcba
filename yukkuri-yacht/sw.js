const cacheName = 'dcba-yukkuri-score-v6';
const assets = [
  'score.html', 'rules.js', 'guide.js', 'style.css?v=6', 'score.css?v=6', 'score.js?v=6',
  '../images/yukkuri-yacht/reimu-die-face.webp',
  ...['reimu','marisa','sanae','cirno','remilia'].map(name => '../images/yukkuri-yacht/' + name + '-dice.webp')
].map(path => new URL(path, self.registration.scope).href);

self.addEventListener('install', event => event.waitUntil((async () => {
  const cache = await caches.open(cacheName);
  await cache.addAll(assets.map(url => new Request(url, {cache: 'reload'})));
  // Keep the current game on screen. Use the new files on the next navigation.
  await self.skipWaiting();
})()));

self.addEventListener('activate', event => event.waitUntil((async () => {
  for (const name of await caches.keys()) {
    if (name.startsWith('dcba-yukkuri-score-') && name !== cacheName) await caches.delete(name);
  }
  await self.clients.claim();
})()));

self.addEventListener('fetch', event => {
  if (event.request.method === 'GET' && assets.includes(event.request.url)) {
    event.respondWith(caches.open(cacheName).then(async cache => (await cache.match(event.request)) || fetch(event.request)));
  }
});
