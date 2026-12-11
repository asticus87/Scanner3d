# Guida: da web app a Google Play Store

> Percorso riutilizzabile, provato prima su **Scanner 3D** e pensato per essere ripetuto su **La Scienza dello Spazio** (HTML unico ~18 MB) e **iCamper**.
> Ultimo aggiornamento: **11/12/2026**.
>
> Legenda: ✅ **verificato** (fonte ufficiale letta in quella data, o prova fatta da noi) · ≈ **stimato** (da confermare sul telefono o nella Play Console).

---

## 0. In breve

| Fase | Cosa si fa | Dove | Costo | Tempo |
|---|---|---|---|---|
| A | La web app diventa **PWA** (manifest, icone, service worker, privacy) | repository | 0 € | 1-2 h per app (≈) |
| B | **Digital Asset Links**: il sito "garantisce" per l'app Android | repo `asticus87.github.io` | 0 € | 15 min (≈) |
| C | **Pacchetto Android** (TWA) con PWABuilder | pwabuilder.com dal PC | 0 € | 30 min (≈) |
| D | **Account sviluppatore** Google Play | Play Console | **25 $ una tantum** (decisione tua) | 1-3 giorni per la verifica identità (≈) |
| E | **Test chiuso**: 12 tester per 14 giorni di fila | Play Console | 0 € | ≥ 14 giorni ✅ + revisione ≤ 7 giorni ✅ |
| F | **Scheda dello store**, questionari, pubblicazione | Play Console | 0 € | 2-3 h la prima volta (≈) |

**Tempo totale realistico per la prima app: 3-4 settimane (≈)**, dominate dai 14 giorni di test. Le app successive possono fare il test chiuso **in parallelo** con gli stessi tester.

> ⚠️ **L'unico costo dell'intero percorso è la quota di registrazione Google Play (25 $, una volta sola, vale per tutte le app dell'account).** Tutto il resto è gratuito. Prima di pagare, completa le fasi A-C: così verifichi che tutto funziona senza spendere nulla. La decisione di pagare è solo tua.

---

## 1. Quale strada: TWA, Capacitor o solo PWA?

| | **PWA installata da Chrome** | **TWA** (Trusted Web Activity) | **Capacitor** (WebView nativa) |
|---|---|---|---|
| Sul Play Store | no | **sì** | sì |
| Peso dell'APK | — | ~1-2 MB (≈): l'app resta sul web | app + tutti i file (es. 18 MB + ~5 MB) (≈) |
| Aggiornare i contenuti | carichi su GitHub, arriva subito | **uguale: carichi su GitHub, arriva subito, senza revisione** | serve una nuova versione sullo store (revisione 1-7 giorni) |
| Motore | Chrome | **Chrome** (stesse funzioni: WebXR, fotocamera, voce) | WebView di sistema (WebXR **non** disponibile ≈) |
| Offline | service worker | service worker | sempre (i file sono nell'APK) |
| Strumenti sul PC | nessuno | nessuno con PWABuilder | Node + Android Studio (~10 GB ≈) |

**Scelta:** **TWA** per tutte e tre le app. Motivo: zero strumenti da installare, aggiornamenti senza passare dallo store, e Scanner 3D *deve* girare in Chrome per avere WebXR/ARCore.
**Piano B:** Capacitor solo se un'app (forse iCamper) avrà bisogno di funzioni che il web non offre (es. Bluetooth in background, GPS a schermo spento).

---

## 2. Fase A · La PWA (checklist)

Riferimento già pronto: i file di Scanner 3D. Per un'altra app **copia questi file e cambia nomi, colori e l'elenco `PRECARICA`**.

| File | A cosa serve | In Scanner 3D |
|---|---|---|
| `manifest.webmanifest` | nome, icone, colori, `display: standalone` | ✅ |
| `pwa/icon-192.png`, `pwa/icon-512.png` | icone obbligatorie | ✅ |
| `pwa/icon-maskable-512.png` | icona adattiva Android (disegno nel cerchio centrale = 80%) | ✅ |
| `pwa/icona.svg` + `pwa/genera-icone.mjs` | sorgente vettoriale e script che rigenera tutte le PNG | ✅ |
| `sw.js` | service worker: offline e cache | ✅ |
| `pwa.js` | registra il service worker, scheda "Installa l'app", avviso offline | ✅ |
| `privacy.html` | informativa (obbligatoria sullo store se usi fotocamera/microfono/posizione) | ✅ |
| 7 righe in `<head>` di `index.html` | collegano manifest, icone e `pwa.js` | ✅ |
| `.github/scripts/controlla-pwa.mjs` + workflow | controllo automatico su ogni modifica | ✅ |

### Regole del service worker (scelte per non sbagliare)
- **HTML prima dalla rete** (attesa max 4 s), poi dalla copia salvata → ogni aggiornamento caricato su GitHub arriva da solo al primo avvio con rete. Niente "app bloccata sulla versione vecchia".
- **Librerie CDN con versione nell'indirizzo** (es. `three@0.160.0`) → salvate una volta, non cambiano mai.
- **Precarico minimo**: solo i file per aprire l'app (Scanner 3D: **136 KB** di file del sito + Three.js e i suoi caricatori/esportatori, ~1,5 MB ≈). Il resto si salva quando viene usato.
- Se cambi l'elenco `PRECARICA`, aumenta `VERSIONE` in `sw.js`.

### Controllo automatico
```
node .github/scripts/controlla-pwa.mjs .
```
Controlla: manifest valido, campi obbligatori, **dimensioni reali** delle icone (legge il PNG), service worker registrato e senza errori di sintassi, **ogni file precaricato esiste** (se ne manca uno l'installazione offline fallisce in silenzio), `privacy.html`, `assetlinks.json` se presente. Su GitHub gira da solo a ogni PR (✗ rossa se fallisce).

### Prova dal telefono (S22 Ultra, Chrome)
1. Apri `https://asticus87.github.io/Scanner3d/` → in cima appare la scheda **"Installa l'app"** (oppure menu ⋮ → *Aggiungi a schermata Home* → *Installa*).
2. Apri l'app dall'icona: deve partire **senza barra dell'indirizzo**.
3. Chiudila, attiva **Modalità aereo**, riaprila: deve aprirsi e mostrare la vista 3D.
4. Controllo tecnico (facoltativo, dal PC): Chrome → `chrome://inspect` → *Application* → *Manifest* e *Service workers*: nessun errore.

> Se avevi già l'icona "vecchia" (scorciatoia) in Home, cancellala e reinstalla: la nuova è un'app vera (WebAPK).

---

## 3. Fase B · Digital Asset Links (il punto delicato con GitHub Pages)

L'app Android mostra il sito **a tutto schermo** solo se il sito pubblica un file che dice "questa app è mia". Altrimenti si apre con la **barra dell'indirizzo** in alto, come una scheda di Chrome. ✅ (developer.chrome.com, 10/12/2026)

**Il file deve stare alla radice del dominio**: `https://DOMINIO/.well-known/assetlinks.json`. ✅
Le nostre app sono in sottocartelle (`asticus87.github.io/Scanner3d/`), quindi il file **non** va nel repo Scanner3d ma in:

```
https://asticus87.github.io/.well-known/assetlinks.json
```

cioè nel repository speciale **`asticus87/asticus87.github.io`** (il "sito utente" di GitHub, gratuito).

### Passi (una volta sola, vale per tutte le app)
1. Su GitHub crea il repository pubblico **`asticus87.github.io`** (nome esatto).
2. Aggiungi un file vuoto **`.nojekyll`** nella radice: senza, GitHub Pages ignora le cartelle che iniziano con il punto. ✅
3. Aggiungi `.well-known/assetlinks.json` con **una voce per ogni app** (esempio con due app):
   ```json
   [
     { "relation": ["delegate_permission/common.handle_all_urls"],
       "target": { "namespace": "android_app", "package_name": "io.github.asticus87.scanner3d",
         "sha256_cert_fingerprints": ["AA:BB:...:FF"] } },
     { "relation": ["delegate_permission/common.handle_all_urls"],
       "target": { "namespace": "android_app", "package_name": "io.github.asticus87.scienzaspazio",
         "sha256_cert_fingerprints": ["11:22:...:99"] } }
   ]
   ```
4. Le impronte **SHA-256** da mettere: quella della **chiave di firma dell'app** presa da Play Console → *Test e rilascio › Configurazione › Integrità dell'app* ✅ (codelab Google, 10/12/2026), **più** quella della tua chiave di caricamento (per provare l'APK prima dello store). Si possono elencare entrambe. ✅
5. Controlla: niente virgole finali (Chrome è severo ✅). Il controllo `controlla-pwa.mjs` lanciato in quella cartella verifica JSON e formato delle impronte.

> Effetto collaterale (≈): `https://asticus87.github.io/` diventerà una pagina tua. Puoi metterci un `index.html` con i link alle tre app.

---

## 4. Fase C · Il pacchetto Android con PWABuilder (gratis, dal browser)

1. Dal PC apri **pwabuilder.com**, incolla `https://asticus87.github.io/Scanner3d/` → *Start*.
2. Il punteggio deve essere senza errori rossi (manifest, service worker, sicurezza https). Se ce ne sono, correggili in Fase A.
3. *Package for stores* → **Android** → *Google Play* → **Options**:

| Campo | Valore Scanner 3D | Regola |
|---|---|---|
| Package ID | `io.github.asticus87.scanner3d` | ⚠️ **non si può più cambiare dopo la pubblicazione.** Schema fisso: `io.github.asticus87.<nomeapp>` (minuscole, niente trattini) |
| App name / Short name | `Scanner 3D` / `Scanner 3D` | short ≤ 12 caratteri |
| Version code / name | `1` / `1.0.0` | il code **sale di 1** a ogni nuovo AAB |
| Host / Start URL | `asticus87.github.io` / `/Scanner3d/?origine=app` | |
| Display mode | Standalone | |
| Status bar / nav bar | `#0b0f14` | |
| Signing key | **Create new** (la prima volta) | poi sempre *Use mine* con lo stesso file |
| Fallback | Custom Tabs | |

4. Scarica lo ZIP. Contiene (≈, controllare sul momento): **`.aab`** (da caricare sullo store), **`.apk`** (da installare sul telefono per provarlo), **file della chiave** (`.keystore`) con le **password** in un file di testo, e un `assetlinks.json` già compilato con l'impronta della chiave di caricamento.
5. **Target API**: dal **31/08/2026** le app nuove devono puntare ad **Android 16 (API 36)** ✅ (Play Console Help, 11/12/2026). Controlla nelle opzioni o nel file di build che sia ≥ 36; PWABuilder aggiornato lo imposta da solo (≈).

**Alternativa a riga di comando (Bubblewrap):** `npx @bubblewrap/cli init --manifest=https://asticus87.github.io/Scanner3d/manifest.webmanifest` e poi `npx @bubblewrap/cli build` ✅. Richiede JDK e Android SDK (scaricati da Bubblewrap, ~1-2 GB ≈). Utile solo se PWABuilder non basta.

---

## 5. Le chiavi di firma: come non perderle mai

Con **Play App Signing** (obbligatorio per le app nuove dal 2021 ✅) ci sono due chiavi:
- **chiave di firma dell'app**: la custodisce Google, non la perdi;
- **chiave di caricamento** (quella creata da PWABuilder): la custodisci tu, serve per **ogni** aggiornamento dell'AAB.

Se perdi la chiave di caricamento si può chiedere il reset a Google dalla Play Console (≈ alcuni giorni). Meglio non arrivarci:

**Regola 3-2-1 (tutta gratuita):**
1. **Password manager** gratuito (es. Bitwarden): password del keystore + alias + password della chiave.
2. **Copia cifrata in cloud**: ZIP con 7-Zip, cifratura **AES-256** e password lunga, caricato su Google Drive.
3. **Copia offline**: chiavetta USB tenuta a casa.

**Mai** caricare il keystore su GitHub (il repository è pubblico). Il `.gitignore` di questo repository blocca già `*.keystore`, `*.jks`, `signing-key-info.txt`, `*.aab`, `*.apk`.

Una chiave **diversa per ogni app** (≈ consigliato): se una si compromette, le altre non sono toccate.

---

## 6. Fase D · Account sviluppatore Google Play

- **Costo: 25 $ una volta sola** (≈ cifra; la pagina ufficiale parla di "quota di registrazione una tantum" ✅ senza cifra). Vale per tutte le app dell'account.
- Tipo: **personale**.
- Servono ✅: nome sviluppatore (può essere diverso dal tuo), nome e indirizzo legali (dal profilo pagamenti Google), email e telefono di contatto verificati con codice, email sviluppatore; nell'UE anche la dichiarazione di **"trader"** (operatore commerciale) o no.
- **Cosa diventa pubblico** ✅: nome legale, paese, email sviluppatore. L'indirizzo completo solo se guadagni con l'app; il telefono solo se ti dichiari trader.
  → consiglio: crea una **Gmail dedicata** (gratis) come email sviluppatore pubblica.
- **Verifica sviluppatori Android 2026** ✅: chi pubblica sulla Play Console viene registrato automaticamente; l'obbligo per le app fuori dal Play Store parte il 30/09/2026 in Brasile, Indonesia, Singapore, Thailandia e nel resto del mondo dal 2027. Per noi non cambia nulla.

---

## 7. Fase E · Test chiuso: 12 tester per 14 giorni

Per gli **account personali creati dopo il 13/11/2023** ✅ (Play Console Help, letto 11/12/2026):
- almeno **12 tester** iscritti al test chiuso **nel momento in cui chiedi l'accesso alla produzione**;
- iscritti **di continuo per almeno 14 giorni** (chi esce e rientra ricomincia da zero);
- poi *Dashboard → Richiedi accesso alla produzione* e rispondi alle domande su test, app e preparazione;
- revisione di solito **in 7 giorni o meno**.

**Piano pratico (a prova di errore):**
1. Crea un **Google Gruppo** gratuito (es. `tester-app-genny`) e invita **15-20 persone** (margine: se 3 escono restano ≥ 12). Servono un telefono Android e un account Google.
2. In Play Console → *Test chiuso* → *Tester* → aggiungi l'indirizzo del gruppo. Manda il **link di iscrizione** del test.
3. Chiedi ai tester di **aprire l'app almeno 2-3 volte a settimana** e di lasciare un commento privato: Google guarda anche il coinvolgimento ✅.
4. Segna su un calendario il **giorno 1** e il **giorno 15**.
5. **Stessi tester per tutte le app**: puoi far partire il test chiuso di La Scienza dello Spazio e iCamper mentre è in corso quello di Scanner 3D (≈ la regola si applica a ogni app nuova dell'account: verificalo in Play Console alla seconda app).

---

## 8. Fase F · Scheda dello store e questionari

### Materiali grafici ✅ (Play Console Help, 11/12/2026)
| Elemento | Requisito | Scanner 3D |
|---|---|---|
| Icona | PNG 32 bit con alpha, **512×512**, ≤ 1024 KB | `docs/play/icona-play-512.png` (19 KB) |
| Grafica in primo piano | **1024×500**, JPEG o PNG 24 bit **senza alpha** | `docs/play/feature-graphic-1024x500.png` |
| Screenshot telefono | **da 2 a 8**, lato 320-3840 px, 9:16 o 16:9, ≤ 8 MB | `docs/play/screenshot-1-1080x1920.png` (+ almeno 1 da fare dal telefono, es. la vista 3D) |
| Descrizione breve | ≤ 80 caratteri | vedi sotto |

### Testi proposti per Scanner 3D
- **Nome:** Scanner 3D
- **Descrizione breve (72 caratteri):** `Crea modelli 3D con la fotocamera: foto guidate, AR in scala reale e AI.`
- **Descrizione completa (bozza):**
  > Scanner 3D trasforma la fotocamera del telefono in uno scanner 3D.
  > • Scansione guidata: giri attorno all'oggetto, l'app ti guida a voce e scatta solo le foto nitide.
  > • Scansione AR in scala reale con ARCore: punti misurati in metri.
  > • Foto singola → 3D con un modello AI che gira nel telefono.
  > • Vista 3D, misure tra due punti, esportazione PLY, STL, OBJ e GLB.
  > Tutto viene elaborato sul telefono: nessun account, nessuna pubblicità, nessun dato inviato.

### Questionari della Play Console
- **Norme sulla privacy:** URL `https://asticus87.github.io/Scanner3d/privacy.html` ✅ (già nel repo).
- **Sicurezza dei dati:** "raccolta" vuol dire **inviare dati fuori dal telefono** ✅; ciò che viene elaborato solo sul dispositivo non va dichiarato ✅. Scanner 3D → **nessun dato raccolto, nessun dato condiviso**.
- **Accesso all'app:** tutte le funzioni sono disponibili senza login.
- **Annunci:** no.
- **Classificazione dei contenuti (IARC):** categoria *Utilità/Produttività*, nessun contenuto sensibile → PEGI 3 (≈).
- **Pubblico di destinazione:** Scanner 3D → 18+ o 13+ (≈ più semplice). Vedi sotto per La Scienza dello Spazio.

---

## 9. Punti specifici

### Fotocamera e WebXR (Scanner 3D)
- Nella TWA la pagina gira **dentro Chrome**: la fotocamera viene chiesta con il **permesso di Chrome**, come sul sito (≈ da confermare al primo test sull'APK).
- WebXR/ARCore richiede **Google Play Services per AR** aggiornato, come oggi nel browser.
- Da provare sull'APK (checklist):
  - [ ] la scansione guidata apre la fotocamera 1x;
  - [ ] la scansione AR parte e esporta;
  - [ ] il download di ZIP/PLY/STL/GLB finisce in *Download*;
  - [ ] la guida vocale parla;
  - [ ] la barra dell'indirizzo **non** compare (altrimenti assetlinks è sbagliato: vedi §3).
- Diagnosi assetlinks dal PC (facoltativa): `adb logcat -v brief | grep -e OriginVerifier -e digital_asset_links` ✅.

### App grandi e offline: il file da 18 MB (La Scienza dello Spazio)
- **L'APK resta piccolo** (~1-2 MB ≈): i 18 MB vengono scaricati dal sito al primo avvio, come oggi.
- **GitHub Pages comprime** i file di testo durante il download (≈ HTML/JS si riducono del 60-80%), ma **immagini, audio e modelli incorporati in base64 non si comprimono** e pesano il 33% in più dell'originale.
- **Cosa conviene fare prima del Play Store (≈):**
  1. estrarre immagini, audio e modelli dall'HTML in file separati (es. `assets/`): l'HTML scende a pochi MB e si apre prima;
  2. **precaricare** solo l'HTML + le librerie; salvare il resto **quando serve** (stessa strategia di `sw.js`);
  3. mostrare una **barra "Scaricamento per l'uso offline: 12/18 MB"** al primo avvio.
- Limiti di GitHub Pages ✅ (documentazione GitHub, da ricontrollare): sito ≤ 1 GB, banda indicativa 100 GB/mese, file singolo < 100 MB. 18 MB × 1000 installazioni ≈ 18 GB: dentro il limite.
- Spazio nel telefono: Chrome concede a un sito una quota molto più grande di 18 MB (≈ fino a una frazione rilevante del disco libero): non è un problema.
- **Pubblico bambini:** se La Scienza dello Spazio è pensata anche per i minori di 13 anni, si applicano le **norme "Famiglie"** di Google Play (≈): niente SDK che raccolgono dati, informativa adatta, controlli più severi. La sintesi vocale locale e l'assenza di account aiutano. Decidere il pubblico **prima** di compilare il questionario.

### iCamper
- Stesso percorso. Da capire prima: usa GPS, Bluetooth, notifiche o sensori? Web Bluetooth e GPS funzionano in Chrome e quindi nella TWA (≈); funzioni **in background** a schermo spento no → in quel caso piano B (Capacitor).

---

## 10. Aggiornare un'app già pubblicata

| Cosa cambi | Cosa fare |
|---|---|
| Contenuti, codice, testi (`index.html` ecc.) | carichi su GitHub come sempre → arriva nell'app al primo avvio con rete. **Nessuna revisione Google.** |
| Elenco file offline | come sopra + aumenta `VERSIONE` in `sw.js` |
| Nome, icona, colori, URL di avvio | nuovo AAB da PWABuilder con **la stessa chiave** e **version code + 1** → Play Console → nuova release |
| Target API (ogni anno ad agosto ✅) | nuovo AAB con target aggiornato |

---

## 11. Checklist riassuntiva per ogni app

| # | Passo | Scanner 3D | Scienza dello Spazio | iCamper |
|---|---|---|---|---|
| A1 | manifest + icone + maskable | ✅ | ☐ | ☐ |
| A2 | `sw.js` + `pwa.js` (elenco PRECARICA adattato) | ✅ | ☐ | ☐ |
| A3 | `privacy.html` | ✅ | ☐ | ☐ |
| A4 | `controlla-pwa.mjs` verde | ✅ | ☐ | ☐ |
| A5 | installata e aperta offline sull'S22 | ☐ | ☐ | ☐ |
| B1 | repo `asticus87.github.io` + `.nojekyll` | ☐ (una volta per tutte) | | |
| B2 | voce in `assetlinks.json` | ☐ | ☐ | ☐ |
| C1 | Package ID scelto e **scritto qui** | `io.github.asticus87.scanner3d` (proposta) | ☐ | ☐ |
| C2 | AAB + APK da PWABuilder, target API ≥ 36 | ☐ | ☐ | ☐ |
| C3 | chiave salvata 3 volte (§5) | ☐ | ☐ | ☐ |
| C4 | APK provato sul telefono, senza barra indirizzo | ☐ | ☐ | ☐ |
| D1 | account Play Console (25 $, una volta) | ☐ (decisione di Genny) | | |
| E1 | test chiuso, ≥ 12 tester × 14 giorni | ☐ | ☐ | ☐ |
| F1 | scheda store + questionari | ☐ | ☐ | ☐ |
| F2 | richiesta accesso produzione | ☐ | ☐ | ☐ |

---

## Fonti (lette l'11/12/2026)
- Play Console Help, *Requisiti di test per i nuovi account personali*: https://support.google.com/googleplay/android-developer/answer/14151465
- Play Console Help, *Target API level*: https://support.google.com/googleplay/android-developer/answer/11926878
- Play Console Help, *Informazioni richieste per creare un account*: https://support.google.com/googleplay/android-developer/answer/13628312
- Play Console Help, *Risorse grafiche, screenshot e video*: https://support.google.com/googleplay/android-developer/answer/9866151
- Play Console Help, *Sezione Sicurezza dei dati*: https://support.google.com/googleplay/android-developer/answer/10787469
- Android Developers, *Android developer verification*: https://developer.android.com/developer-verification/guides
- Chrome for Developers, *Android Concepts for Web Developers* (assetlinks, Jekyll, adb): https://developer.chrome.com/docs/android/trusted-web-activity/android-for-web-devs
- Google Codelab, *Adding Your PWA to Google Play* (Play App Signing, impronta SHA-256): https://developers.google.com/codelabs/pwa-in-play
- web.dev, *Using a PWA in your Android app* (Bubblewrap): https://web.dev/articles/using-a-pwa-in-your-android-app
