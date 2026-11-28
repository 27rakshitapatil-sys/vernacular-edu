from django.http import HttpResponse, JsonResponse


def manifest(request):
    data = {
        "name": "VidyaVaani - Mother Tongue Lesson Helper",
        "short_name": "VidyaVaani",
        "id": "/",
        "description": "Turn any lesson into simple mother-tongue lessons, questions and stories.",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#ffffff",
        "theme_color": "#2b6cb0",
        "icons": [
            {"src": "/static/core/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/static/core/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
    return JsonResponse(data, content_type="application/manifest+json")


SW_JS = """
self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });
self.addEventListener('fetch', function (e) {
  const req = e.request;
  if (req.method !== 'GET' || req.mode !== 'navigate') return;
  e.respondWith(fetch(req).catch(function () {
    return new Response('<h2>You are offline</h2><p>Please connect to the internet and open VidyaVaani again.</p>',
      { headers: { 'Content-Type': 'text/html; charset=utf-8' } });
  }));
});
"""


def service_worker(request):
    resp = HttpResponse(SW_JS, content_type="application/javascript")
    resp["Service-Worker-Allowed"] = "/"
    resp["Cache-Control"] = "no-cache"
    return resp