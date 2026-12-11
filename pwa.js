/* PWA di Scanner 3D: registra il service worker, mostra il pulsante "Installa l'app"
 * e avvisa quando si è offline. File separato da index.html apposta: si può aggiornare
 * index.html senza toccare questa parte (e viceversa).
 * Stato leggibile dalla console: window.pwaStato
 */
(() => {
  const stato = (window.pwaStato = { swRegistrato: false, installabile: false, installata: false, errore: null });
  const standalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  stato.installata = standalone();

  // 1. Service worker (serve https o localhost; su file:// non parte e l'app funziona lo stesso)
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
    addEventListener('load', () => {
      navigator.serviceWorker.register('./sw.js', { scope: './' })
        .then((reg) => { stato.swRegistrato = true; setInterval(() => reg.update().catch(() => {}), 60 * 60 * 1000); })
        .catch((e) => { stato.errore = String(e); console.warn('[PWA] service worker non registrato:', e); });
    });
  }

  // 2. Scheda "Installa l'app" in cima alla schermata iniziale (solo se Chrome la propone)
  let richiesta = null;
  const scheda = () => document.getElementById('pwaInstalla');
  function mostraScheda() {
    if (scheda() || stato.installata) return;
    const home = document.getElementById('home');
    if (!home) return;
    const c = document.createElement('div');
    c.className = 'card';
    c.id = 'pwaInstalla';
    c.innerHTML = '<h2>Installa l\'app</h2><p>Icona nella schermata Home, a tutto schermo, funziona anche senza rete (tranne il primo download del modello AI).</p>'
      + '<div class="row"><button class="pri" id="pwaSi">Installa</button><button id="pwaNo">Non ora</button></div>';
    const sub = home.querySelector('.sub');
    sub ? sub.after(c) : home.prepend(c);
    document.getElementById('pwaSi').onclick = async () => {
      if (!richiesta) return;
      richiesta.prompt();
      const { outcome } = await richiesta.userChoice;
      richiesta = null;
      if (outcome === 'accepted') c.remove();
    };
    document.getElementById('pwaNo').onclick = () => { c.remove(); try { sessionStorage.setItem('pwaNo', '1'); } catch (e) {} };
  }
  addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault(); // niente banner automatico: lo mostriamo noi nel punto giusto
    richiesta = e;
    stato.installabile = true;
    try { if (sessionStorage.getItem('pwaNo')) return; } catch (err) {}
    document.readyState === 'loading' ? addEventListener('DOMContentLoaded', mostraScheda) : mostraScheda();
  });
  addEventListener('appinstalled', () => { stato.installata = true; scheda()?.remove(); });

  // 3. Avviso offline/online (usa il toast dell'app se c'è)
  const avvisa = (m) => {
    const t = document.getElementById('toast');
    if (!t) return;
    t.textContent = m; t.hidden = false;
    clearTimeout(avvisa.h); avvisa.h = setTimeout(() => (t.hidden = true), 4000);
  };
  addEventListener('offline', () => avvisa('Sei offline: scansione guidata, AR e vista 3D funzionano; il modello AI serve scaricato almeno una volta.'));
  addEventListener('online', () => avvisa('Di nuovo online.'));
})();
