'use strict'
;(function offline(version, entries) {
  const scope = self.registration.scope
  const prefix = 'euroahorro:' + encodeURIComponent(scope) + ':'
  const cacheName = prefix + version
  const resources = new Map(
    entries.map(([file, integrity]) => [new URL(file === 'index.html' ? './' : file, scope).href, integrity]),
  )

  self.addEventListener('install', (event) => {
    const requests = Array.from(
      resources,
      ([url, integrity]) =>
        new Request(url, {
          mode: 'same-origin',
          credentials: 'omit',
          cache: 'reload',
          redirect: 'error',
          integrity,
        }),
    )
    event.waitUntil(caches.open(cacheName).then((cache) => cache.addAll(requests)))
  })

  self.addEventListener('message', (event) => {
    if (event.data?.type === 'SKIP_WAITING' && event.source?.url?.startsWith(scope)) {
      event.waitUntil(self.skipWaiting())
    }
  })

  self.addEventListener('activate', (event) => {
    event.waitUntil(
      (async () => {
        for (const name of await caches.keys()) {
          if (
            name !== cacheName &&
            name.startsWith(prefix) &&
            /^[a-f0-9]{64}$/.test(name.slice(prefix.length))
          ) {
            await caches.delete(name)
          }
        }
        await self.clients.claim()
      })(),
    )
  })

  self.addEventListener('fetch', (event) => {
    const request = event.request
    if (request.method !== 'GET' || request.headers.has('range')) return
    const url = new URL(request.url)
    if (!url.href.startsWith(scope)) return
    url.search = ''
    url.hash = ''
    const key = url.href === scope + 'index.html' ? scope : url.href
    if (!resources.has(key)) return
    event.respondWith(
      (async () => {
        const cache = await caches.open(cacheName)
        const hit = await cache.match(key, { ignoreVary: true })
        return hit ?? fetch(request)
      })(),
    )
  })
})("835366517e1a5f7875328594c2c97e69bf70c80254f458dd5139b68db7ba847a",[["OFL.txt","sha256-mvNhkDMkN/Xs0Jl03kPB98d6MQqZbN2M6yVii0WIQOE="],["assets/index-DdhXM5LY.js","sha256-C9bThAOFl/wP3kbagfKTV0A+OMTennUmiPW8LGAmj7s="],["assets/index-RC7A1APi.css","sha256-0uLYx5QMj6obTYY/827CEsJBCbjaYOcVugkU/myobDs="],["dm-sans.ttf","sha256-jNCNl+icJNCqku3S8PTI7mGV7um3yfFUhlpYsC8MHA0="],["hero.webp","sha256-Dg9+cu83kWuFtGAWSbk33XhpfQZlWQ51oKzUA0raC4I="],["icon-180.png","sha256-342WfGMyuBPgf6hQoLhW3QH9l5VFYRAxsnZG2H1Us0A="],["icon-192.png","sha256-7t/Q+1GySPfDU95tyNh1jYA3WtezhsuMowwYRAU4Co4="],["icon-512.png","sha256-fU486ELJstcrNckYbSSHL8tIAL7ELaMVqZQRiOMp7e0="],["icon.svg","sha256-EEQ1jOH1hDCxPrP8YpNIQowTLXwQLMSBFwfLFDLK+K8="],["index.html","sha256-SrU7O/BoTo4vjjzDtazjGOM/xxuyOe2PX+mLYUv54t0="],["manifest.webmanifest","sha256-BkW4TKFecxhL2gzmPAtN/pAasE6ZXZ1rGYB5qQrZ5Cw="],["maskable.png","sha256-17rzWxNdMhsdnY73nMqgRAdS/gQpUKEylluLDI1xNeY="],["precios-alc1.json","sha256-NYZfFygZkFf9qbppLd56w16HJzvd3HBlk3kkQIoRVbc="],["precios-bcn1.json","sha256-3OtOquWkbF1Nd02P2WKSOrtxJ5z+Gi++nEblUyq4QKQ="],["precios-vlc1.json","sha256-IcdIuyRLBwF9ysA581LGL179O5uC5zr35IkeNro1YnA="],["precios.json","sha256-zFaGECb46dvspXf8BbtIQCFH/0i/I3GVFPH+0kFbVmQ="],["products.webp","sha256-1GbYftgk+oB3VETvSeDDzMOBXVyGKomwo+I/iJOx8kI="],["notices.txt","sha256-8cqZJJwZLVh08ZUmwZXH/4AmZj8s6FlMyJSpxtyf1Uk="]])
