// Service worker: shows game alerts sent by the push service, even when the site is closed.
// It does not cache anything, so the nightly schedule always loads fresh.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

self.addEventListener('push', e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (err) { d = { body: e.data && e.data.text() }; }
  e.waitUntil(self.registration.showNotification(d.title || 'מה משודר היום', {
    body: d.body || '',
    tag: d.tag || 'tv-guide',
    icon: 'icon-192.png',
    badge: 'icon-192.png',
    lang: 'he',
    dir: 'rtl',
    requireInteraction: true,
    renotify: true,
    vibrate: [400, 150, 400, 150, 400],
    data: { url: d.url || './?tab=sport' },
  }));
});

self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = new URL(e.notification.data && e.notification.data.url || './', self.registration.scope).href;
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(list => {
    for (const c of list) if ('focus' in c) { c.navigate(url).catch(() => {}); return c.focus(); }
    return self.clients.openWindow(url);
  }));
});
