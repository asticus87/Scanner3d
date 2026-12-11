// Controllo automatico della PWA (installabile + offline + pronta per il Play Store).
// Riutilizzabile per qualsiasi web app a file unico: copia questo file nel nuovo repository.
// Uso: node .github/scripts/controlla-pwa.mjs [cartella] [pagina]   (default: . e index.html)
// Esce con codice 1 se trova un ERRORE. Gli AVVISI non bloccano.
import { readFileSync, existsSync, statSync, mkdtempSync, writeFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { tmpdir } from "node:os";
import { spawnSync } from "node:child_process";

const cartella = process.argv[2] || ".";
const pagina = process.argv[3] || "index.html";
const errori = [], avvisi = [];
const ok = (m) => console.log("  OK      " + m);
const errore = (m) => { errori.push(m); console.log("  ERRORE  " + m); };
const avviso = (m) => { avvisi.push(m); console.log("  AVVISO  " + m); };
const p = (rel) => join(cartella, rel.replace(/^\.\//, "").split(/[?#]/)[0]);
const kb = (f) => Math.round(statSync(f).size / 1024);

// Legge larghezza e altezza da un PNG (byte 16-23 dell'intestazione IHDR)
function dimPng(f) {
  const b = readFileSync(f);
  if (b.length < 24 || b.toString("ascii", 1, 4) !== "PNG") return null;
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}
function sintassi(file, nome) {
  const r = spawnSync(process.execPath, ["--check", file], { encoding: "utf8" });
  if (r.status === 0) ok(nome + ": nessun errore di sintassi");
  else errore(nome + " ha un errore di sintassi: " + (r.stderr || "").split("\n").filter((l) => /Error/.test(l))[0]);
}

console.log("Controllo PWA in: " + cartella + " (pagina " + pagina + ")\n");
if (!existsSync(p(pagina))) { errore("Manca " + pagina); finisci(); }
const html = readFileSync(p(pagina), "utf8");

// 1. Collegamenti nella pagina
const href = (html.match(/<link[^>]+rel=["']manifest["'][^>]*>/i) || [""])[0].match(/href=["']([^"']+)/i)?.[1];
href ? ok('La pagina collega il manifest "' + href + '"') : errore("La pagina non ha <link rel=\"manifest\" href=\"...\">: l'app non è installabile.");
/<meta[^>]+name=["']theme-color["']/i.test(html) ? ok("theme-color presente") : avviso("Manca <meta name=\"theme-color\">: la barra di stato resta grigia.");
/<meta[^>]+name=["']viewport["']/i.test(html) ? ok("viewport presente") : errore("Manca <meta name=\"viewport\">: Play Store e Chrome la richiedono per i telefoni.");

// 2. Manifest
let man = null;
if (href) {
  if (!existsSync(p(href))) errore("Il manifest " + href + " non esiste.");
  else {
    try { man = JSON.parse(readFileSync(p(href), "utf8")); ok("Manifest JSON valido"); }
    catch (e) { errore("Il manifest non è JSON valido (virgola in più? virgolette?): " + e.message); }
  }
}
if (man) {
  const base = dirname(href);
  for (const k of ["name", "short_name", "start_url", "display", "icons"]) man[k] ? ok("manifest." + k + " presente") : errore("manifest." + k + " mancante.");
  if (man.short_name && man.short_name.length > 12) avviso('short_name "' + man.short_name + '" ha ' + man.short_name.length + " caratteri: sotto l'icona verrà tagliato (max ~12).");
  if (man.display && !["standalone", "fullscreen", "minimal-ui"].includes(man.display)) errore('display "' + man.display + '" non rende l\'app installabile: usa "standalone".');
  if (!man.id) avviso("manifest.id mancante: consigliato per non creare app doppie se cambi start_url.");
  if (/^https?:/i.test(man.start_url || "")) avviso("start_url assoluto: meglio relativo (\"./\") per funzionare anche su un altro dominio.");
  const taglie = new Set();
  let maskable = false;
  for (const ic of man.icons || []) {
    const f = p(join(base, ic.src));
    if (!existsSync(f)) { errore("Icona mancante: " + ic.src); continue; }
    const d = dimPng(f);
    if (!d) { avviso("Icona " + ic.src + " non è PNG: Play Store e Chrome preferiscono PNG."); continue; }
    const dich = (ic.sizes || "").split("x").map(Number);
    if (d[0] !== dich[0] || d[1] !== dich[1]) errore("Icona " + ic.src + " è " + d.join("x") + " ma nel manifest c'è " + ic.sizes + ".");
    else ok("Icona " + ic.src + " " + ic.sizes + " (" + kb(f) + " KB)" + (ic.purpose ? " [" + ic.purpose + "]" : ""));
    if ((ic.purpose || "any").includes("any")) taglie.add(d[0]);
    if ((ic.purpose || "").includes("maskable")) maskable = true;
  }
  taglie.has(192) ? ok("Icona 192x192 presente") : errore("Serve un'icona 192x192 (purpose any).");
  taglie.has(512) ? ok("Icona 512x512 presente (serve anche per il Play Store)") : errore("Serve un'icona 512x512 (purpose any).");
  maskable ? ok("Icona maskable presente") : avviso("Manca un'icona maskable: su Android l'icona apparirà dentro un cerchio bianco.");
  for (const s of man.screenshots || []) existsSync(p(join(base, s.src))) ? ok("Screenshot " + s.src) : errore("Screenshot mancante: " + s.src);
}

// 3. Service worker: trova register('...') nella pagina o negli script locali collegati
let fonti = html;
for (const m of html.matchAll(/<script[^>]+src=["']([^"':]+)["']/gi)) if (existsSync(p(m[1]))) fonti += readFileSync(p(m[1]), "utf8");
const sw = fonti.match(/serviceWorker\s*\.\s*register\(\s*["']([^"']+)/)?.[1];
if (!sw) errore("Nessun navigator.serviceWorker.register(...): niente uso offline, PWABuilder segnalerà l'errore.");
else if (!existsSync(p(sw))) errore("Il service worker " + sw + " non esiste.");
else {
  ok("Service worker registrato: " + sw);
  const codice = readFileSync(p(sw), "utf8");
  const tmp = join(mkdtempSync(join(tmpdir(), "pwa-")), "sw.js");
  writeFileSync(tmp, codice);
  sintassi(tmp, sw);
  /addEventListener\(\s*["']fetch["']/.test(codice) ? ok("Il service worker gestisce le richieste (fetch)") : errore("Il service worker non ha un gestore 'fetch': l'app non funziona offline.");
  // File da precaricare: devono esistere tutti, altrimenti l'installazione del service worker fallisce
  const lista = codice.match(/PRECARICA\s*=\s*\[([\s\S]*?)\]/)?.[1];
  if (lista) {
    let totale = 0;
    for (const u of [...lista.matchAll(/["']([^"']+)["']/g)].map((m) => m[1])) {
      if (/^https?:/i.test(u)) continue;
      const f = u === "./" ? p(pagina) : p(u);
      if (!existsSync(f)) errore("Il service worker precarica " + u + " ma il file non esiste: l'installazione offline fallirebbe.");
      else totale += statSync(f).size;
    }
    ok("File precaricati: " + Math.round(totale / 1024) + " KB");
    if (totale > 25 * 1024 * 1024) avviso("Precarico oltre 25 MB: il primo avvio con dati mobili sarà lento.");
  } else avviso("Non trovo l'elenco PRECARICA nel service worker: controlla a mano cosa viene salvato.");
}

// 4. Informativa privacy (obbligatoria sul Play Store se l'app usa la fotocamera)
existsSync(p("privacy.html")) ? ok("privacy.html presente") : avviso("Manca privacy.html: il Play Store chiede un'informativa se usi fotocamera/microfono/posizione.");

// 5. assetlinks.json (solo se il sito è alla radice del dominio; su github.io/progetto va nel repo utente.github.io)
const al = p(".well-known/assetlinks.json");
if (existsSync(al)) {
  try {
    const j = JSON.parse(readFileSync(al, "utf8"));
    const fp = j.flatMap((x) => x.target?.sha256_cert_fingerprints || []);
    fp.every((f) => /^([0-9A-F]{2}:){31}[0-9A-F]{2}$/.test(f)) && fp.length ? ok("assetlinks.json valido (" + fp.length + " impronte)") : errore("assetlinks.json: impronte SHA-256 mancanti o scritte male (formato AA:BB:...:FF, 32 coppie, maiuscole).");
  } catch (e) { errore("assetlinks.json non è JSON valido (Chrome è severo, niente virgole finali): " + e.message); }
}

finisci();
function finisci() {
  console.log("");
  if (errori.length) { console.log("CONTROLLO PWA FALLITO: " + errori.length + " errore/i, " + avvisi.length + " avviso/i."); process.exit(1); }
  console.log("CONTROLLO PWA SUPERATO" + (avvisi.length ? " con " + avvisi.length + " avviso/i." : "."));
}
