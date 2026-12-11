// Controllo automatico del sito prima della pubblicazione su GitHub Pages.
// Uso: node .github/scripts/controlla-sito.mjs [cartella]   (default: cartella corrente)
// Esce con codice 1 se trova un errore: in quel caso il sito NON viene pubblicato
// e online resta la versione precedente.
import { readFileSync, readdirSync, existsSync, writeFileSync, mkdtempSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { spawnSync } from "node:child_process";

const cartella = process.argv[2] || ".";
const errori = [];
const ok = (m) => console.log("  OK  " + m);
const errore = (m) => { errori.push(m); console.log("  ERRORE  " + m); };

console.log("Controllo del sito in: " + cartella + "\n");

// 1. Copie sbagliate di index.html (es. "index (1).html", "index .html", "Index.html")
const file = readdirSync(cartella);
const copie = file.filter((f) => /\.html?$/i.test(f) && f !== "index.html" && /^index/i.test(f.trim()));
if (copie.length) errore('Ci sono copie di index.html con un nome sbagliato: ' + copie.map((c) => '"' + c + '"').join(", ") + '. Rinominale in index.html o cancellale.');
else ok("Nessuna copia di index.html con nome sbagliato");

// 2. index.html esiste
const percorso = join(cartella, "index.html");
if (!existsSync(percorso)) {
  errore('Manca il file "index.html" nella cartella principale: senza di lui il sito non si apre.');
} else {
  const html = readFileSync(percorso, "utf8");

  // 3. Dimensione minima (file vuoto o caricamento interrotto)
  if (html.length < 2000) errore("index.html è troppo piccolo (" + html.length + " caratteri): sembra vuoto o caricato a metà.");
  else ok("index.html presente (" + Math.round(html.length / 1024) + " KB)");

  // 4. Struttura di base, dall'inizio alla fine
  const controlli = [
    [/^﻿?\s*<!doctype html>/i, "inizia con <!DOCTYPE html>"],
    [/<html[\s>]/i, "contiene <html>"],
    [/<head[\s>]/i, "contiene <head>"],
    [/<title>[^<]+<\/title>/i, "ha un titolo <title>"],
    [/<body[\s>]/i, "contiene <body>"],
    [/<\/html>\s*$/i, "finisce con </html> (file completo)"],
  ];
  for (const [re, testo] of controlli) re.test(html) ? ok(testo) : errore('index.html non supera la verifica "' + testo + '": il file è rovinato o incompleto.');

  // 5. Ogni <script> aperto è chiuso
  const aperti = (html.match(/<script[\s>]/gi) || []).length;
  const chiusi = (html.match(/<\/script>/gi) || []).length;
  if (aperti !== chiusi) errore("I tag <script> non tornano: " + aperti + " aperti e " + chiusi + " chiusi.");
  else ok("Tag <script> bilanciati (" + aperti + ")");

  // 6. Gli script interni non hanno errori di sintassi
  const tmp = mkdtempSync(join(tmpdir(), "sito-"));
  const re = /<script([^>]*)>([\s\S]*?)<\/script>/gi;
  let m, n = 0;
  while ((m = re.exec(html))) {
    const attr = m[1], codice = m[2];
    const riga = html.slice(0, m.index).split("\n").length;
    if (/\bsrc\s*=/i.test(attr) || !codice.trim()) continue;
    n++;
    const tipo = ((attr.match(/type\s*=\s*["']?([^"'\s>]+)/i) || [])[1] || "").toLowerCase();
    if (tipo === "importmap") {
      try { JSON.parse(codice); ok("Importmap valida (riga " + riga + ")"); }
      catch (e) { errore("L'importmap alla riga " + riga + " non è JSON valido: " + e.message); }
      continue;
    }
    if (tipo && !["module", "text/javascript", "application/javascript"].includes(tipo)) continue;
    const modulo = tipo === "module";
    const f = join(tmp, "script" + n + (modulo ? ".mjs" : ".js"));
    // righe vuote davanti, così il numero di riga dell'errore coincide con index.html
    writeFileSync(f, "\n".repeat(riga - 1) + codice);
    const r = spawnSync(process.execPath, ["--check", f], { encoding: "utf8" });
    if (r.status === 0) ok("Script alla riga " + riga + " senza errori di sintassi");
    else {
      const msg = (r.stderr || "").split("\n").filter((l) => /Error|:\d+$/.test(l)).slice(0, 2).join(" | ").replace(f, "index.html");
      errore("Lo script alla riga " + riga + " ha un errore di sintassi: " + msg);
    }
  }
}

console.log("");
if (errori.length) {
  console.log("CONTROLLO FALLITO: " + errori.length + " errore/i. Il sito NON viene pubblicato, resta online la versione precedente.");
  process.exit(1);
}
console.log("CONTROLLO SUPERATO: il sito può essere pubblicato.");
