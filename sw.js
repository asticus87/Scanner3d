/* Service worker di Scanner 3D: rende l'app installabile e utilizzabile senza rete.
 *
 * Strategie (scelte per non restare MAI bloccati su una versione vecchia):
 *  - Pagine HTML (index.html, animatore/...): prima la RETE (attesa massima 4 s), poi la copia salvata.
 *    Quindi ogni aggiornamento caricato su GitHub arriva al primo avvio con rete, senza fare nulla.
 *  - Altri file del sito (icone, manifest, modelli .glb): copia salvata subito + aggiornamento in sottofondo.
 *  - Librerie da cdn.jsdelivr.net con versione fissa (es. three@0.160.0): copia salvata, non cambiano mai.
 *  - Tutto il resto (es. modello AI scaricato da Hugging Face): passa diretto; Transformers.js ha già la sua cache.
 *
 * Quando cambi l'elenco PRECARICA o le strategie, aumenta VERSIONE: le cache vecchie vengono cancellate.
 */
const VERSIONE = 'v1';
const CACHE_SITO = 'scanner3d-sito-' + VERSIONE;
const CACHE_LIB = 'scanner3d-lib-v1'; // librerie con versione nell'indirizzo: non serve svuotarla

// File del sito salvati all'installazione: se ne manca uno l'installazione fallisce (meglio saperlo subito).
const PRECARICA = [
  './',
  './index.html',
  './manifest.webmanifest',
  './pwa.js',
  './privacy.html',
  './pwa/icon-192.png',
  './pwa/icon-512.png',
  './pwa/icon-maskable-512.png',
];
// Librerie necessarie per aprire l'app offline, comprese quelle per aprire/esportare modelli. Best effort: se la CDN non risponde l'installazione va avanti.
const PRECARICA_LIB = [
  'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js',
  'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/controls/OrbitControls.js',
  'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/loaders/GLTFLoader.js',
  'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/loaders/STLLoader.js',
  'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/loaders/OBJLoader.js',
  'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/loaders/PLYLoader.js',
  'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/exporters/GLTFExporter.js',
  'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/utils/BufferGeometryUtils.js',
  'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/utils/TextureUtils.js',
];

self.addEventListener('install', (e) => {
  e.waitUntil((async () => {
    const sito = await caches.open(CACHE_SITO);
    await sito.addAll(PRECARICA.map((u) => new Request(u, { cache: 'reload' })));
    const lib = await caches.open(CACHE_LIB);
    await Promise.all(PRECARICA_LIB.map((u) => lib.add(u).catch(() => {})));
    await self.skipWaiting(); // la nuova versione entra in funzione subito
  })());
});

self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    for (const nome of await caches.keys()) {
      if (nome.startsWith('scanner3d-') && nome !== CACHE_SITO && nome !== CACHE_LIB) await caches.delete(nome);
    }
    await self.clients.claim();
  })());
});

const salvabile = (r) => r && r.status === 200 && (r.type === 'basic' || r.type === 'cors');

// Rete con limite di tempo, poi copia salvata.
async function primaRete(req) {
  const cache = await caches.open(CACHE_SITO);
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 4000);
    const r = await fetch(req, { signal: ctrl.signal });
    clearTimeout(timer);
    if (salvabile(r)) cache.put(req, r.clone());
    return r;
  } catch (err) {
    return (await cache.match(req, { ignoreSearch: true }))
      || (await cache.match('./index.html'))
      || new Response('<h1>Sei offline</h1><p>Apri l\'app almeno una volta con la rete.</p>', { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } });
  }
}

// Copia salvata subito, aggiornamento in sottofondo.
async function copiaPoiAggiorna(req, nomeCache) {
  const cache = await caches.open(nomeCache);
  const salvata = await cache.match(req);
  const dallaRete = fetch(req).then((r) => { if (salvabile(r)) cache.put(req, r.clone()); return r; });
  if (salvata) { dallaRete.catch(() => {}); return salvata; }
  return dallaRete;
}

// Solo copia salvata (per file che non cambiano mai).
async function primaCopia(req) {
  const cache = await caches.open(CACHE_LIB);
  const salvata = await cache.match(req);
  if (salvata) return salvata;
  const r = await fetch(req);
  if (salvabile(r)) cache.put(req, r.clone());
  return r;
}

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET' || req.headers.has('range')) return; // video/parziali: non toccare
  const url = new URL(req.url);

  if (url.origin === self.location.origin) {
    if (req.mode === 'navigate' || req.destination === 'document') return e.respondWith(primaRete(req));
    if (url.pathname.endsWith('/sw.js')) return; // il service worker si aggiorna da solo
    return e.respondWith(copiaPoiAggiorna(req, CACHE_SITO));
  }
  // Librerie con versione fissa nell'indirizzo (es. /npm/three@0.160.0/...)
  if (url.hostname === 'cdn.jsdelivr.net' && /@\d+\.\d+\.\d+/.test(url.pathname)) {
    return e.respondWith(primaCopia(req));
  }
  // tutto il resto: comportamento normale del browser
});
