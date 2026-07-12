// This service worker is a script that your browser runs in the background,
// separate from a web page, enabling features that don't need a web page or
// user interaction. For AeroCast, its primary job is to handle caching.

const CACHE_NAME = 'aerocast-cache-v2';

// A list of all the essential files your app needs to work offline.
// This should include your main pages, stylesheets, and key scripts.
const urlsToCache = [
  '/',
  '/users/login/',
  '/offline/', // A dedicated page to show when the user is offline
  // You would also add paths to your main CSS and JS files here
  // e.g., '/static/css/main.css', '/static/js/app.js'
];

// --- INSTALL Event ---
// This event is fired when the service worker is first installed.
// We use this opportunity to open our cache and add the essential files to it.
self.addEventListener('install', event => {
  console.log('Service Worker: Installing...');
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => {
        console.log('Service Worker: Caching app shell');
        return cache.addAll(urlsToCache);
      })
      .then(() => self.skipWaiting()) // Activate the new service worker immediately
  );
});

// --- ACTIVATE Event ---
// This event is fired when the service worker is activated.
// It's a good place to manage old caches.
self.addEventListener('activate', event => {
  console.log('Service Worker: Activating...');
  event.waitUntil(
    caches.keys().then(cacheNames => {
      return Promise.all(
        cacheNames.map(cache => {
          if (cache !== CACHE_NAME) {
            console.log('Service Worker: Clearing old cache');
            return caches.delete(cache);
          }
        })
      );
    })
  );
  return self.clients.claim();
});

// --- FETCH Event ---
// This event is fired for every single request your web page makes (e.g., for pages, images, API calls).
// We intercept the request and implement a "cache-first" strategy.
self.addEventListener('fetch', event => {
  if (event.request.mode === 'navigate') {
    event.respondWith(
      fetch(event.request).catch(() => caches.match('/offline/'))
    );
    return;
  }

  event.respondWith(
    // 1. Try to find a matching request in our cache.
    caches.match(event.request)
      .then(response => {
        // 2. If a cached version is found, return it immediately.
        if (response) {
          return response;
        }
        // 3. If it's not in the cache, make the network request as usual.
        return fetch(event.request).catch(() => {
          // 4. If the network request fails (i.e., the user is offline),
          //    return the dedicated offline page from the cache.
          return caches.match('/offline/');
        });
      })
  );
});
