// Rigenera le icone PNG da pwa/icona.svg (serve Node + Playwright: npm i -D playwright && npx playwright install chromium).
// Uso dalla radice del repo: node pwa/genera-icone.mjs pwa
// Per un'altra app: sostituisci icona.svg e rilancia. La maskable ha il disegno ridotto all'80% (zona sicura Android).
// Rende pwa/icona.svg in PNG: 192, 512, maskable 512, apple 180, favicon 32
import { chromium } from 'playwright';
import { readFileSync } from 'node:fs';
const svg = readFileSync(process.argv[2] + '/icona.svg', 'utf8');
const b = await chromium.launch(); const p = await b.newPage({ deviceScaleFactor: 1 });
const out = [['icon-192.png',192,1],['icon-512.png',512,1],['icon-maskable-512.png',512,0.8],['apple-touch-icon.png',180,1],['favicon-32.png',32,1]];
for (const [n,s,k] of out) {
  await p.setViewportSize({ width: s, height: s });
  const inner = Math.round(s*k), off = Math.round((s-inner)/2);
  await p.setContent(`<html><body style="margin:0;background:#0b0f14;width:${s}px;height:${s}px"><div style="position:absolute;left:${off}px;top:${off}px;width:${inner}px;height:${inner}px">${svg.replace('<svg ','<svg width="100%" height="100%" ')}</div></body></html>`);
  await p.screenshot({ path: process.argv[2] + '/' + n, omitBackground: false });
}
await b.close();
