# Stato del progetto – Scanner 3D

> Documento vivo: aggiornalo ogni volta che cambia qualcosa (in fondo c'è il registro delle modifiche).
> Ultimo aggiornamento: **11/12/2026**

## In breve

- **Cos'è:** una web app in italiano per telefono (pensata per Samsung S22 Ultra + Chrome) che trasforma foto e fotocamera in modelli 3D.
- **Dove gira:** https://asticus87.github.io/Scanner3d/ (GitHub Pages, ramo `main`, cartella `/ (root)`).
- **Com'è fatta:** un solo file `index.html` con Three.js 0.160 caricato da CDN (jsdelivr). Nessun server, nessuna installazione.
- **Da dove nasce:** la chat Claude "Lidar con la fotocamera" (10–11/12/2026).

## Contenuto del repository

| Percorso | Cosa contiene |
|---|---|
| `index.html` | App principale Scanner 3D (tre modalità, vedi sotto) |
| `animatore/index.html` + `animatore/esempio.json` | **Animatore 3D**: app per mettere uno scheletro a un modello e animarlo (recuperata dalla chat) |
| `modelli/Spinosauro_3D.glb` | Modello di esempio dello spinosauro, ricostruito dalle 23 foto (si carica nell'Animatore) |
| `STATO_PROGETTO.md` | Questo documento |
| `docs/FATTIBILITA.md` | Studio di fattibilità: S22 Ultra, confronto tecniche, rig con ESP32, pipeline foto → GLB animato, roadmap |
| `tools/controlla_foto.py` | Controllo qualità delle foto prima della ricostruzione (mosse, bruciate, obiettivo ≠ 1x, buchi nel giro) |
| `tools/disco_rotante.py` | Crea il disco di carta per il piatto girevole IKEA SNUDDA (Ø 380 mm in 4 fogli A4, tacche da 15°, marker ArUco per la scala) |
| `tools/nuvola_a_mesh.py` | Da nuvola PLY a mesh pulita in scala: GLB per il web, STL chiuso per la stampa |

Indirizzi una volta pubblicato:
- Scanner: https://asticus87.github.io/Scanner3d/
- Animatore: https://asticus87.github.io/Scanner3d/animatore/

## Le tre modalità dello Scanner

### 1. Scansione guidata · foto
- Si mette l'oggetto nel cerchio, si tocca **Avvia** e si gira attorno: l'app guida a voce e a schermo ("Continua a girare", "Più piano", "Immagine mossa"...).
- Scatta da sola solo le foto nitide e solo dove mancano; mappa circolare con tre anelli (di lato, un po' dall'alto, dall'alto).
- Si può scegliere la fotocamera dal menu (utile: sull'S22 Ultra lo zoom ha un difetto, va bene solo il grandangolo 1x; evitare l'ultra grandangolo).
- Alla fine: **Scarica ZIP delle foto**.
- ⚠️ La **ricostruzione 3D non avviene nell'app**: lo ZIP va elaborato fuori (finora l'ha fatto Claude in chat, oppure servizi come KIRI Engine).

### 2. Scansione AR · in scala reale (WebXR Depth)
- Solo Chrome Android con ARCore ("Google Play Services per AR" aggiornato). Serve https.
- Accumula punti colorati in metri; esporta **PLY**.
- Già migliorato: profondità "grezza" (niente scie), filtro bordi, 2 s di calibrazione, avviso "Troppo veloce", riquadro centrale che acquisisce solo l'oggetto, anteprima leggera (1 punto su 4), pulsante "Nascondi punti", lettura fotocamera ridotta (192×320) per evitare gli scatti, limite 600.000 punti.
- Limite fisico: l'S22 Ultra non ha sensore ToF, la precisione è di qualche mm su oggetti grandi; oggetti piccoli/lucidi (es. telecomando Hue) non sono misurabili.

### 3. Foto singola → 3D con AI
- Modello Depth Anything V2 small (Transformers.js 3.5.1, scaricato dal browser).
- Cursori per campo visivo, distanze, taglio sfondo, bordi. Esporta **PLY**.
- La scala è relativa: forma credibile, misure no.

### Strumenti comuni
Vista 3D ruotabile, **Misura** tra due punti, **Regola**, **Esporta PLY**, impostazioni ricordate nel telefono (`localStorage`, chiave `scan3d`).

## Animatore 3D (cartella `animatore/`)
- Carica GLB, GLTF, OBJ, STL, PLY, FBX oppure il "Dinosauro di esempio".
- Scheletro: Bipede, Quadrupede, Uccello con ali o Scheletro vuoto; strumenti ✏️ Disegna osso, ✋ Sposta (con ruolo dell'osso), 🗑 Elimina; opzione "In coppia sinistra + destra".
- 39 animazioni (movimento, stati, azioni, testa, coda, gioco); esporta **GLB animato** (in ZIP) e video **WebM** di 6 s.
- Provato in chat su PC e schermo da telefono; la registrazione video non era stata provata.

## Cosa funziona ✅
- Pubblicazione su GitHub Pages e apertura da Chrome sull'S22 Ultra (anche come icona in Home).
- Scansione AR completa: colori reali, scala in metri, export PLY (provata con ~807.000 punti).
- Scansione guidata con ZIP delle foto (provata: 72 foto dello spinosauro).
- Ricostruzione dello spinosauro fuori dall'app → `Spinosauro_3D.glb` (riconoscibili bocca, vela, coda, zampe).

## Cosa manca / problemi noti ❌
- **Nessuna mesh dall'app:** si esporta solo PLY (nuvola di punti); i telefoni e Windows spesso non aprono il PLY.
- **Ricostruzione da foto non automatica:** lo ZIP va elaborato fuori dall'app.
- **Modello spinosauro grezzo:** foto tutte alla stessa altezza → corpo più largo di fronte, braccia grossolane, colori scuri.
- **Aggiornamenti del sito fragili:** si caricano file da telefono su GitHub; è già successo di ottenere `index (1).html` o `index .html` (con spazio) → sito in 404.
- **Memoria:** su scansioni lunghe il telefono rallenta / si riempie.
- Mancano README e controlli automatici.
- L'Animatore non è ancora collegato dalla pagina principale dello Scanner.

## Obiettivo e strada scelta 🎯
- **Ora:** dinosauri (statuine) → GLB con texture, < 5 MB, clip con nome (`idle`, `cammina`, `ruggisce`…) avviate dalle parole del testo di *La Scienza dello Spazio* (Three.js).
- **Dopo:** mesh chiuse e in scala per la stampa 3D (±0,3 mm).
- **Strada scelta** (dettagli in `docs/FATTIBILITA.md`): fotogrammetria su piatto rotante con il grandangolo 1x in modalità Pro, da 35-45 cm (il diaframma fisso f/1,8 dà poca profondità di campo), ricostruzione sul PC (Meshroom / COLMAP), riduzione e bake in Blender, animazioni con l'Animatore. Il laser a linea arriva dopo, per la stampa.
- **Prossimo passo (0 €):** 72 foto Pro di una statuina girata a mano → `tools/controlla_foto.py` → prima ricostruzione.
- **PC:** HP 250 G10 (i5-1335U, grafica Intel integrata, niente NVIDIA) → ricostruzione con COLMAP su CPU + OpenMVS (~1,5-2,5 h per modello) oppure Google Colab gratuito.
- **Vincolo:** tutto **gratis** (deciso da Genny l'11/12/2026). Banco a costo zero: piatto girevole IKEA SNUDDA (Ø 39 cm, già in casa) con disco di carta (`tools/disco_rotante.py`), telefono fisso su porta-telefono, scatto con S-Pen, luce da finestra.
- **Da chiedere a Genny:** se ha una stampante 3D (non serve adesso).

## Lavori in corso 🔧
| Lavoro | Stato |
|---|---|
| Esportazione mesh in **STL / OBJ / GLB** dallo Scanner | in corso |
| Aggiornamenti del sito più sicuri: **README** + **controllo automatico** (evita nomi file sbagliati) | in corso |
| **Riduzione della memoria** (scansione guidata: meno RAM, niente URL temporanei persi) | in corso (ramo `claude/project-thread-3bglvo`) |
| Recupero file dalla chat "Lidar con la fotocamera" + questo documento | fatto (in attesa di unione su `main`) |
| Studio di fattibilità + script `tools/` | fatto (ramo `claude/project-thread-n8f4m1`, in attesa di approvazione) |
| Modulo "parole chiave → animazione" in La Scienza dello Spazio | da fare |

## Idee per dopo 💡
- Pulsante nello Scanner che apre l'Animatore e gli passa il modello appena creato.
- Più giri a quote diverse (dal basso, di lato, dall'alto) per ricostruzioni migliori.
- Scala reale nelle ricostruzioni da foto (oggetto di riferimento, es. una tessera, accanto al soggetto).
- Texture UV vera al posto dei colori sui vertici.

## Come aggiornare il sito (procedura attuale)
1. Su GitHub apri il repository → **Add file → Upload files**.
2. Il file deve chiamarsi **esattamente** `index.html` (niente `index (1).html`, niente spazi).
3. **Commit changes** e attendi 1–2 minuti.
4. Se compare 404: controlla il nome del file e che in **Settings → Pages** il ramo sia `main`.

## Registro delle modifiche
- **11/12/2026** – Disco di carta rifatto per lo SNUDDA (Ø 380 mm, 4 spicchi A4) e guida di scatto con telefono fisso (`docs/FATTIBILITA.md` §3.0 bis).
- **11/12/2026** – Percorso a costo zero: aggiunto `tools/disco_rotante.py`; la distinta dei materiali a pagamento diventa opzionale.
- **11/12/2026** – Aggiunti `docs/FATTIBILITA.md` e gli script `tools/controlla_foto.py` e `tools/nuvola_a_mesh.py` (provati su dati sintetici; GLB validato con gltf-transform).
- **11/12/2026** – Aggiunti `animatore/` (Animatore 3D) e `modelli/Spinosauro_3D.glb` recuperati dalla chat; creato questo documento.
- **10/12/2026** – Prime versioni dello Scanner: AR, AI da foto, poi scansione guidata; correzioni su scatti, scie, nomi file.
