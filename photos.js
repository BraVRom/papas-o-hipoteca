// Reuse product images in this browser, respecting HTTP cache restrictions.
const photoHosts=new Set(['prod-mercadona.imgix.net','www.hiperdino.es','cdn.hiperdino.es','image.api.tisaone.net']);
self.addEventListener('activate',event=>event.waitUntil(self.clients.claim()));
self.addEventListener('fetch',event=>{
  const request=event.request;
  if(request.method!=='GET'||request.destination!=='image'||request.cache!=='default')return;
  const url=new URL(request.url);
  if(url.protocol!=='https:'||!photoHosts.has(url.hostname))return;
  event.respondWith(fetch(request,{cache:'force-cache'}));
});
