# Studio di fattibilità: dinosauri 3D animabili con il Galaxy S22 Ultra

> Versione 1, 11/12/2026. Documento vivo: si aggiorna quando un passo della roadmap (§5) viene provato.
>
> **Legenda:** **[V]** = verificato (fonte citata o prova fatta), **[S]** = stima o calcolo da verificare sul campo.
> Prezzi: tutti **[S]**, prezzi tipici online in Italia a dicembre 2026, da ricontrollare all'acquisto.

## 0. In sintesi

- **Obiettivo attuale:** modelli GLB con texture, **sotto 5 MB**, con **clip di animazione con nome**, da far partire con le parole chiave del testo di *La Scienza dello Spazio* (Three.js).
- **Soluzione consigliata (A):** fotogrammetria su **piatto rotante** con il grandangolo 1x in modalità Pro, ricostruzione sul PC con **Meshroom 2025.1** (pipeline "turntable") o **COLMAP 4.0 + OpenMVS**, riduzione e "bake" in Blender, scheletro e animazioni con l'Animatore 3D. **Vincolo: tutto gratis.** Il percorso principale costa **0 €** (§3.0): software gratuito, piatto di carta stampato, luce naturale, scatto con la S-Pen. Le parti a pagamento (§3.3) restano solo come opzione futura, se un giorno deciderai di avere un budget.
- **Soluzione futura (B):** laser a linea + piatto motorizzato per la **geometria precisa** da stampare (±0,3 mm), con la texture presa dalle foto della soluzione A.
- **Scartate per i dinosauri:** ARCore/WebXR (errore di millimetri, già visto nel progetto), luce strutturata (troppo difficile per il guadagno).
- **PC di Genny: HP 250 G10** (Intel Core i5-1335U, grafica integrata Intel Iris Xe, 16 GB nella configurazione recensita **[V]** ([Notebookcheck](https://www.notebookcheck.net/HP-250-G10.786037.0.html))). **Non ha una scheda video NVIDIA o AMD**, quindi Meshroom (parte densa), la parte densa di COLMAP e RealityScan **non sono utilizzabili**. La strada per questo PC è in §4.A bis: **COLMAP su CPU + OpenMVS**, circa 1,5-2,5 ore per modello **[S]**, oppure Google Colab gratuito con GPU (~30-45 min **[S]**).
- **Ancora da sapere:** se hai una **stampante 3D** (modello) e il budget per gli accessori.
---

## 1. Il Galaxy S22 Ultra come scanner

### 1.1 Cosa conta dell'hardware

| Dato | Valore | Note |
|---|---|---|
| Fotocamera principale (1x) | 108 MP, sensore ISOCELL HM3, f/1.8, 23 mm equivalenti **[V]** ([PetaPixel](https://petapixel.com/2022/02/25/samsung-galaxy-s22-ultra-camera-review-incrementally-better/)) | È l'**unica** da usare: lo zoom del tuo telefono è difettoso. |
| Dimensione sensore, pixel | 1/1,33", 0,8 µm (2,4 µm a 12 MP con pixel binning) **[S]** (schede tecniche Samsung) | |
| Focale reale | ≈ 6,4 mm **[S]** (23 mm ÷ fattore di crop ≈ 3,6) | Serve per la profondità di campo, sotto. |
| Campo visivo orizzontale (4:3) | ≈ 74° **[S]** | A distanza *D* l'inquadratura è larga ≈ 1,5 × *D*. |
| Diaframma | **fisso** f/1,8 **[V]** | Non si può chiudere: la profondità di campo è il limite principale. |
| RAW | DNG a 12 MP da Pro e da Expert RAW (16 bit) **[V per i 16 bit]**; a 108 MP solo JPEG **[S]** | |
| Laser AF | misura **un solo punto** (la distanza per la messa a fuoco) | Non è un LiDAR/ToF: non dà una mappa di profondità. |
| ARCore Depth | profondità **stimata dalle immagini** (non c'è un sensore ToF) | Precisione di qualche mm, già verificata nel progetto **[V]** (STATO_PROGETTO.md). |

### 1.2 Il calcolo che decide la distanza di scatto

Con diaframma fisso a f/1,8 la zona nitida è sottile. Profondità di campo ≈ 2·N·c·D² / f², con N = 1,8, c = 0,008 mm, f = 6,4 mm **[S]**:

| Distanza *D* | Profondità di campo | Larghezza inquadrata | mm per pixel a 12 MP (4000 px) | a 108 MP (12000 px) |
|---|---|---|---|---|
| 25 cm | ≈ 4 cm | ≈ 37 cm | 0,09 mm | 0,03 mm |
| 35 cm | ≈ 9 cm | ≈ 52 cm | 0,13 mm | 0,04 mm |
| **40 cm** | **≈ 11 cm** | ≈ 60 cm | 0,15 mm | 0,05 mm |
| 50 cm | ≈ 18 cm | ≈ 75 cm | 0,19 mm | 0,06 mm |

**Conseguenza pratica:** una statuina di 15 cm, profonda circa 8 cm, va fotografata **da 35-45 cm**, non da vicino. Da 25 cm metà dinosauro sarebbe sfocata e la ricostruzione avrebbe "buchi" proprio lì.

**12 MP o 108 MP?** Usa **12 MP**. La texture finale sarà al massimo 2048 × 2048 = 4,2 MP per tutta la superficie, quindi 12 MP bastano e avanzano. 72 foto a 12 MP pesano circa 300 MB, a 108 MP circa 2 GB e triplicano i tempi di calcolo **[S]**. Il 108 MP serve solo per la stampa (soluzione B, più avanti).

### 1.3 Impostazioni obbligatorie (modalità Pro), da bloccare prima di ogni sessione

Ogni voce evita un errore preciso della ricostruzione.

| Impostazione | Valore | Errore che evita |
|---|---|---|
| Obiettivo | **1x** (mai 0,6x o 3x/10x) | Con obiettivi diversi COLMAP/Meshroom vedono "più fotocamere" e si confondono. Lo script lo controlla dall'EXIF (23 mm). |
| Risoluzione | 12 MP, 4:3 | Proporzioni o risoluzioni miste rompono la calibrazione. |
| ISO | **fisso** 50-100 | Il rumore crea punti falsi, l'ISO automatico cambia i colori. |
| Tempo | fisso, ≥ 1/60 s a mano; su treppiede quello che serve | Mosso. |
| Bilanciamento bianco | **manuale in Kelvin** (es. 5500 K, uguale alle luci) | Con l'automatico ogni foto ha un colore diverso e la texture viene a chiazze. |
| Messa a fuoco | **manuale (MF)**, fissata a metà dell'oggetto, con il focus peaking acceso | L'autofocus a volte mette a fuoco lo sfondo. |
| Ottimizzatore scena, HDR, "Suggerimenti scatto", filigrana | **spenti** | Elaborazioni diverse da foto a foto. Il "close-up" automatico può cambiare obiettivo. |
| Flash | spento | Ombre e riflessi che si muovono con il telefono. |
| Formato | JPEG alta qualità; RAW solo con luce difficile | I DNG vanno convertiti tutti con lo **stesso** profilo. |

> Da verificare sul tuo telefono **[S]**: il nome esatto delle voci dipende dalla versione di One UI, e potrebbe esserci la possibilità di salvare le impostazioni Pro come preset. Se c'è, salvane uno chiamato "SCAN".

---

## 2. Confronto delle tecniche

Valori per un oggetto da **10-25 cm** come una statuina di dinosauro. Tutti **[S]**, salvo dove indicato.

| Tecnica | Precisione | Qualità texture | Costo | Tempo (scatto + calcolo) | Difficoltà | Superfici lucide | Superfici di un solo colore |
|---|---|---|---|---|---|---|---|
| **Fotogrammetria su PC** (Meshroom 2025.1, COLMAP 4.0 + OpenMVS, RealityScan 2.x) | 0,1-0,3 mm con una barra di scala | ★★★★★ foto vere | 0 € (software gratuito) + rig 0-90 € | 8-15 min + 30-90 min con GPU (3-4 h senza) | media | ✗ male; ✓ bene con polarizzatori incrociati | ✗ male (servono dettagli da agganciare) |
| **Fotogrammetria sul telefono / in cloud** (app tipo RealityScan Mobile, Polycam, KIRI) | 0,5-2 mm | ★★★★ | spesso export **a pagamento** (KIRI e Meshy provati nel progetto: limitati **[V]**) | 10 min + attesa in coda | bassa | ✗ | ✗ |
| **Laser a linea + piatto rotante** (fai-da-te, OpenCV) | 0,1-0,5 mm, dipende dalla calibrazione | ✗ nessuna (va aggiunta dalle foto) | 30-60 € | 3-8 min + pochi minuti | alta (calibrazione) | ✗ il laser si riflette | ★★★★★ non serve texture |
| **Luce strutturata** (mini proiettore o secondo schermo) | 0,05-0,3 mm | ★★★ una vista alla volta | 0 € (tablet, poca luce) o 80-150 € (proiettore DLP) | 10-30 s per vista × 8-16 viste + unione | molto alta (calibrazione proiettore-fotocamera, sincronizzazione) | ✗ | ★★★★★ |
| **ARCore / WebXR Depth** (già nello Scanner3d) | 5-20 mm a 0,5-1 m **[V qualitativo]** | ★ colori sui punti | 0 € | 1-2 min | bassa (già fatto) | ✗ | ✗ |
| *(extra)* **AI da immagini** (Depth Anything già nell'app; modelli open come TRELLIS o Hunyuan3D in locale) | non misurabile | ★★★ il retro è "inventato" | 0 € con GPU ≥ 8-16 GB | 1-5 min | media | ✓ | ✓ |

**Perché vince la fotogrammetria per i dinosauri:** è l'unica che dà insieme forma e **texture fotografica**. Le statuine sono quasi sempre dipinte e opache, il caso ideale. Il laser vince solo sulla precisione e sulle superfici di un solo colore, cioè sull'obiettivo futuro della stampa.

**Software gratuito per la ricostruzione [V]:**
- **Meshroom 2025.1** (agosto 2025): ha una pipeline apposta per "object and turntable reconstruction". Windows e Linux, richiede una GPU **NVIDIA** (CUDA 12, compute capability ≥ 5.0) per le mappe di profondità ([release](https://github.com/alicevision/Meshroom/releases/tag/v2025.1.0)).
- **COLMAP 4.0** (2026, licenza BSD): include il mapper globale GLOMAP, ALIKED e LightGlue e la texturizzazione della mesh ([novità](https://radiancefields.com/colmap-4.0-introduces-major-performance-and-infrastructure-updates)). La parte densa richiede CUDA; senza NVIDIA si abbina a **OpenMVS**, che funziona su CPU.
- **RealityScan 2.x** (ex RealityCapture, Epic): gratuito per hobbisti e per aziende sotto 1 milione di dollari di fatturato. Dalla 2.2 usa anche le GPU **AMD** ([fonte](https://digitalproduction.com/2026/06/26/realityscan-2-2-widens-gpu-support/)). È il più veloce, ma non è open source.

---

## 3. Il rig: gratis adesso, automatico solo se un giorno ci sarà un budget

### 3.0 Il banco a costo zero (quello da usare)

Tutto quello che serve è già in casa o si stampa su carta.

| Serve | Versione gratuita | Perché funziona |
|---|---|---|
| Piatto rotante | **Piatto girevole IKEA SNUDDA (Ø 39 cm, già in casa)** coperto dal disco di carta Ø 380 mm di `tools/disco_rotante.py`: 4 spicchi su 4 fogli A4, con 24 tacche da 15°, tacche piccole ogni 5°, motivo casuale, 4 marker ArUco a 180,0 mm e barra di controllo da 100 mm su ogni foglio. Senza SNUDDA c'è la versione A4 da Ø 180 mm (`--formato a4`) | Il software ricalcola comunque la posizione esatta di ogni foto: le tacche servono solo a non saltare posizioni. I marker danno la **scala**. |
| Motore | **La tua mano**: una tacca tra una foto e l'altra | 72 foto in circa 10-15 minuti invece di 5 **[S]**. Nessuna differenza di qualità. |
| Scatto senza toccare il telefono | **Pulsante della S-Pen** (telecomando Bluetooth già incluso), oppure i **comandi vocali** della fotocamera Samsung, oppure il timer da 2 s | Il telefono non si muove, quindi niente foto mosse. |
| Treppiede | **Porta-telefono fisso** (o pila di libri), che non si tocca per tutto il giro | Gira solo il piatto: il telefono resta immobile, quindi niente foto mosse e distanza sempre uguale. |
| Luce diffusa | **Finestra con cielo coperto**, oppure luce indiretta. Lato in ombra schiarito con un foglio bianco o la stagnola come pannello riflettente. Mai sole diretto né flash. | Luce morbida = niente ombre nette che "si muovono" sulla texture. |
| Sfondo uniforme | Parete bianca o grigia, oppure un lenzuolo stirato, dietro e sotto il disco | Lo sfondo fermo non deve avere dettagli (§3.2). |
| Riflessi lucidi | Prima scelta: scegliere statuine **opache**. Poi c'è un polarizzatore **recuperato gratis** da un vecchio schermo LCD rotto (calcolatrice, monitor, cornice digitale): un pezzetto davanti all'obiettivo, ruotato fino a far sparire i riflessi | La maggior parte delle statuine dipinte è già opaca. |
| Calcolo | HP 250 G10 con COLMAP + OpenMVS (§4.A bis) oppure Google Colab gratuito | 0 €. Nessun abbonamento. |
| Ritocco e animazione | Blender, Animatore 3D, `gltf-transform` | Tutti gratuiti e open source. |

**Costo totale: 0 €** (solo un foglio A4 e un po' d'inchiostro).

### 3.0 bis Guida di scatto con SNUDDA e telefono fisso

**Preparazione (una volta sola, circa 20 min):**
1. `python tools/disco_rotante.py` crea `disco_snudda_1.png` … `disco_snudda_4.png`. Stampa su A4 **al 100 %** ("Dimensioni effettive"), senza "Adatta alla pagina".
2. Su ogni foglio misura la barra: deve essere **100 mm**. Se è 97-99 mm la stampante ha ridotto il foglio: ristampa.
3. Ritaglia ogni spicchio lungo l'arco e lungo i due lati dritti. Il cerchietto sull'angolo è il centro del disco.
4. Unisci i 4 spicchi (1 in alto a sinistra, poi in senso orario) con nastro adesivo **sotto**. Controlla con il righello: i centri dei marker 0 e 1 devono distare **180 mm ±1**.
5. Appoggia il disco sullo SNUDDA, centrato (il disco da 380 mm lascia 5 mm di legno tutto attorno), e fissalo con 4 pezzetti di nastro sul bordo.
6. Metti una **freccia fissa** (nastro di carta sul tavolo) che tocca il bordo del disco: è l'indice che legge le tacche.

**Posizione del telefono [S, dal calcolo della §1.2]:**
- Statuina al centro del disco, con il muso verso la tacca 0.
- Obiettivo a **35-45 cm dal centro della statuina**, cioè circa 15-25 cm oltre il bordo dello SNUDDA.
- La statuina deve occupare il 50-70 % dell'inquadratura e restare tutta dentro anche quando gira (controlla con la coda verso il telefono).
- Il disco deve vedersi in ogni foto (almeno una fascia), perché aiuta l'allineamento.

**Sequenza: 3 giri × 24 foto = 72 foto, circa 15 minuti:**

| Giro | Altezza del telefono | Angolo | Foto |
|---|---|---|---|
| 1 | obiettivo a metà altezza della statuina | ≈ 0-10° | 24, una per tacca grande (0 → 23) |
| 2 | più in alto, inclinato verso il basso | ≈ 30° | 24 |
| 3 | ancora più in alto | ≈ 55-60° | 24 |

Ad ogni tacca: gira lo SNUDDA di una tacca grande (15°) sotto la freccia, aspetta 1 secondo che la statuina smetta di oscillare, poi scatta con la **S-Pen**. Tra un giro e l'altro sposta solo il porta-telefono, mai la statuina. Se ti accorgi di aver saltato una tacca, rifai quella foto subito: `controlla_foto.py` la segnalerebbe come "buco nel giro".

Opzionale: un quarto giro con la statuina **sdraiata sul fianco** (16 foto) per vedere la pancia e le zampe da sotto.

### 3.1 Schema (banco completo, opzionale)

```
          luce LED + diffusore + film polarizzatore (orizzontale)
                 \                               /
                  \     sfondo grigio opaco     /
                   \   ┌───────────────────┐   /
                    \  │    (non ruota)    │  /
                       │   ┌───────────┐   │
   S22 Ultra ──────────┼──▶│ DINOSAURO │   │      treppiede a 35-45 cm,
   + filtro pol.       │   └───────────┘   │      3 altezze: 0°, 30°, 60°
   (verticale)         │ ═══ piatto Ø200 ══│ ◀── pattern casuale + 4 marker ArUco
                       └─────────┬─────────┘
                       cuscinetto│"lazy susan" Ø150
                          motore │passo-passo
                        ESP32 ───┴── BLE "tastiera" → Volume su = SCATTO
```

### 3.2 Scelte e motivi

- **Lo sfondo NON deve avere dettagli. Il piatto, invece, sì.** Con il piatto rotante l'oggetto gira e lo sfondo resta fermo. Se lo sfondo ha dettagli, il software "crede" allo sfondo e la ricostruzione fallisce. Quindi sfondo grigio opaco uniforme, e sul piatto un foglio con un motivo casuale e **4 marker ArUco a distanza nota** (es. 120,0 mm), che servono per l'allineamento e per la **scala**.
- **Scatto automatico: ESP32 come tastiera Bluetooth.** L'ESP32 si presenta come tastiera BLE e invia il tasto **Volume su**, che nella fotocamera Samsung scatta la foto (impostazione "Tasti volume → Scatta foto"). È un metodo noto e già usato in progetti open ([esempio](https://github.com/michaelruck/esp32_phone_camera_remote_shutter)) **[V]**.
  - **S-Pen:** resta il telecomando **manuale** (pulsante = scatto). Non può essere comandata dall'ESP32: le "Air actions" ricevono solo la pressione del pulsante della penna. Uso consigliato: avvio manuale e scatti di prova.
- **Sequenza:** ruota 15° → attende 0,6 s (vibrazioni) → scatta → attende 1,5 s (salvataggio) → ripete. 24 posizioni × 3 altezze = **72 foto in circa 5 minuti** **[S]**.
- **Motore:** per la fotogrammetria basta un **28BYJ-48** (4096 mezzi passi a giro), perché il software ricalcola comunque la posizione esatta di ogni foto. Per il laser (soluzione B) serve un **NEMA 17** con microstep 1/16 e cinghia GT2 da 1:4 (12.800 passi a giro, 0,028° a passo), perché lì l'angolo entra direttamente nel calcolo dei punti.
- **Luce e polarizzatori incrociati:** due pannelli LED con CRI ≥ 95, diffusi, con film polarizzatore lineare. Davanti al telefono un filtro polarizzatore a clip, ruotato fino a spegnere i riflessi. Così spariscono i riflessi lucidi, che altrimenti finiscono "dipinti" nella texture e si muovono da foto a foto. Si perdono circa 2-3 stop di luce: ok su treppiede con tempi di 1/10-1/4 s.

### 3.3 Distinta dei materiali (BOM) per il banco automatico, **opzionale**, prezzi tutti [S]

> Con il vincolo "tutto gratis" **non serve comprare nulla di questa lista**. La lascio per completezza, per quando e se vorrai automatizzare o passare alla stampa.

| # | Componente | Q.tà | Prezzo stimato | Fase |
|---|---|---|---|---|
| 1 | ESP32 DevKit (WROOM-32) | 1 | 6-10 € | banco |
| 2 | Motore 28BYJ-48 + driver ULN2003 | 1 | 3-5 € | banco |
| 3 | Cuscinetto "lazy susan" Ø 150 mm | 1 | 5-8 € | banco |
| 4 | PLA per piatto e supporti (~150 g) | — | ~3 € | banco |
| 5 | Alimentatore USB 5 V 2 A | 1 | 0 € (riciclo) | banco |
| 6 | Pannelli LED CRI ≥ 95, 5600 K | 2 | 20-35 € | luce |
| 7 | Tenda luce 40 × 40 cm con diffusori | 1 | 15-25 € | luce |
| 8 | Film polarizzatore lineare A4 | 1 | 8-15 € | luce |
| 9 | Filtro polarizzatore a clip per smartphone | 1 | 8-15 € | luce |
| 10 | Treppiede con supporto telefono | 1 | 10-20 € (forse ce l'hai) | luce |
| 11 | Cartoncino grigio opaco, cavetti, breadboard | — | ~8 € | luce |
| | **Totale soluzione A** | | **≈ 85-145 €** (≈ 55-90 € senza treppiede e tenda, se usi una finestra con cielo coperto) | |
| 12 | NEMA 17 + driver TMC2209 + alimentatore 12 V 2 A | 1 | 25-35 € | laser |
| 13 | Pulegge GT2 20T/80T + cinghia | 1 | 6-10 € | laser |
| 14 | Modulo laser a linea **verde** 520 nm, < 5 mW | 1 | 12-20 € | laser |
| | **Aggiunta soluzione B** | | **≈ 45-65 €** | |

Il laser **verde** è meglio del rosso perché il sensore ha il doppio di pixel verdi (filtro Bayer), quindi la linea si localizza meglio. **Sicurezza:** classe 2 (< 1 mW) o 3R (< 5 mW), mai guardare il fascio e mai puntarlo verso le persone.

Questi numeri servono solo se in futuro deciderai di avere un budget. Oggi il budget è **0 €**.

---

## 4. Le due soluzioni migliori, dalla foto al GLB animato

### 4.A Fotogrammetria su piatto rotante (consigliata adesso)

| Passo | Strumento | Uscita | Tempo [S] | Controllo automatico |
|---|---|---|---|---|
| 1. Scatto | S22 Ultra Pro (§1.3) + rig | 72-108 JPEG 12 MP | 5-15 min | — |
| 2. **Controllo foto** | `tools/controlla_foto.py` | rapporto + solo foto buone | 1-2 min | **blocca** se ci sono foto mosse, obiettivo sbagliato, buchi nel giro o meno di 48 foto valide |
| 3. Ricostruzione | Meshroom (pipeline turntable) **oppure** COLMAP → OpenMVS | mesh di 1-3 milioni di triangoli + texture 8K | 30-90 min con GPU NVIDIA | errore di riproiezione < 1 px; tutte le foto allineate |
| 4. Pulizia e scala | Blender | base tolta, buchi chiusi, scala dai marker | 10 min | misura con il calibro ±1 % |
| 5. **Retopologia / riduzione** | Blender: Decimate oppure QuadriFlow / Instant Meshes | **15-30 mila triangoli** | 10-20 min | conteggio triangoli |
| 6. UV + **bake** | Blender (Cycles, "Selected to Active") | texture 2048² colore + normal map | 10-20 min | nessuna cucitura visibile |
| 7. Scheletro e animazioni | Animatore 3D (`animatore/`) oppure Blender | GLB con clip nominate | 20-60 min | nomi delle clip dalla lista fissa (sotto) |
| 8. Ottimizzazione | `gltf-transform` (gratuito, npm) | GLB finale | 1 min | `validate` senza errori, **< 5 MB** |
| 9. Uso nell'app | La Scienza dello Spazio: GLTFLoader + AnimationMixer | dinosauro animato a comando | — | clip avviata entro 300 ms dalla parola |

**Budget del GLB (per restare sotto 5 MB) [S]:**

| Parte | Calcolo | Peso |
|---|---|---|
| Geometria 20.000 triangoli (~10.000 vertici con posizione, normale, UV, ossa e pesi ≈ 52 B ciascuno, più indici) | 10.000 × 52 B + 240 KB | ≈ 0,8 MB, **≈ 0,25 MB** con compressione meshopt |
| Texture colore 2048² WebP | | 0,6-1,5 MB |
| Normal map 2048² WebP | | 1-2 MB |
| 10 clip × 30 ossa × 2 s × 30 fps | 30 × 20 B × 60 × 10 | ≈ 0,36 MB, ≈ 0,1 MB dopo il ricampionamento |
| **Totale** | | **≈ 2-4 MB** ✓ |

**Comandi di ottimizzazione (sul PC, gratuiti):**
```bash
npx @gltf-transform/cli optimize dino.glb dino_web.glb \
    --compress meshopt --texture-compress webp --texture-size 2048
npx @gltf-transform/cli validate dino_web.glb      # deve dire "No errors found"
```
Con meshopt, in Three.js bisogna registrare il decoder: `loader.setMeshoptDecoder(MeshoptDecoder)`.

**Nomi fissi delle clip (a prova di errore).** L'app cercherà le clip per nome, quindi i nomi devono essere sempre questi, in minuscolo e senza accenti: `idle`, `cammina`, `corre`, `ruggisce`, `mangia`, `attacca`, `dorme`, `muore`. Una tabella parole → clip (es. "ruggisce, ruggito, urla" → `ruggisce`) vivrà accanto al modello come file JSON. Il modulo per l'app è un lavoro separato.

> **Rischio da verificare [S]:** su Chrome Android l'evento `boundary` di `speechSynthesis`, cioè l'avviso "sto leggendo questa parola", non arriva con tutte le voci. Se manca, si stima il momento in base al numero di caratteri letti al secondo. Va provato sul tuo S22 prima di costruirci sopra.

### 4.A bis Ricostruzione sul tuo HP 250 G10 (senza GPU dedicata)

| Opzione | Come | Tempo per 72 foto [S] | Costo | Note |
|---|---|---|---|---|
| **1. Tutto sul portatile** (consigliata per iniziare) | COLMAP 4.0 (versione Windows senza CUDA) per l'allineamento → **OpenMVS** (`DensifyPointCloud`, `ReconstructMesh`, `RefineMesh`, `TextureMesh`) su CPU | allineamento 10-20 min + denso 40-90 min + mesh e texture 15-30 min ≈ **1,5-2,5 h** | 0 € | Lasciarlo collegato alla corrente. Con 8 GB di RAM si rischia di esaurire la memoria: va usato `--resolution-level 1` (immagini dimezzate). |
| **2. Google Colab gratuito** | Notebook con GPU T4 gratuita, COLMAP con CUDA, foto caricate da Google Drive | ≈ 30-45 min | 0 € (piano gratuito, nessun abbonamento) | Sessioni limitate (alcune ore) e GPU non sempre disponibile. Il notebook va preparato (lavoro futuro). |
| ✗ Meshroom / RealityScan | richiedono NVIDIA (RealityScan dalla 2.2 anche AMD dedicata) | — | — | Non utilizzabili su questo PC. |

**Accorgimenti per la CPU:**
- Foto a 12 MP ridotte a 3000 px sul lato lungo **prima** di OpenMVS: la qualità della texture finale (2048²) non cambia e il tempo di calcolo scende di circa 2-3 volte **[S]**.
- 48-72 foto bastano per una statuina: oltre questo numero il tempo cresce più della qualità.
- Blender (riduzione, bake, esportazione) gira bene su Iris Xe: il bake di 20.000 triangoli su CPU richiede pochi minuti **[S]**.
- Il controllo `tools/controlla_foto.py` richiede 1-2 minuti anche su questo portatile, e fa risparmiare ore di calcolo su set da rifare.

### 4.B Laser a linea + piatto + texture dalle foto (per la stampa, dopo)

1. Il piatto ruota di 0,5-1° per passo e il telefono filma o fotografa la linea laser verde, a buio quasi totale.
2. Per ogni foto: si sottrae una foto senza laser, si trova il picco del canale verde riga per riga con precisione sub-pixel (centro di massa su 5 pixel), e si scartano le righe con un picco troppo debole.
3. Triangolazione: il raggio della fotocamera (dalla calibrazione con scacchiera, `cv2.calibrateCamera`) si interseca con il piano del laser (calibrato con 2 pose della scacchiera), e il punto si ruota dell'angolo del piatto.
4. Nuvola PLY → `tools/nuvola_a_mesh.py --stampa --unita mm` → STL chiuso.
5. La texture si prende dalle foto della soluzione A: si allinea la mesh fotografica a quella laser con ICP (Open3D) e si fa il bake.

Precisione attesa ±0,1-0,3 mm **[S]**, da dimostrare con un oggetto campione (§5, passo 7).

### 4.C Gli script Python (in `tools/`)

Tre script funzionanti e commentati. Provati in questo ambiente con **dati sintetici** (non ancora con foto vere del tuo telefono).

**`tools/controlla_foto.py`** (OpenCV, il "cancello" prima di ogni ricostruzione)
- Controlla per ogni foto: nitidezza (varianza del Laplaciano), pixel bruciati o chiusi, obiettivo dall'EXIF (deve essere 23 mm), ISO, tempo e bilanciamento costanti, punti ORB in comune con la foto buona precedente (per trovare i buchi nel giro).
- Esce con codice 1 = **non ricostruire**. Scrive `controllo_foto.csv` e `.json`, e con `--copia-buone` copia solo le foto valide.
- **Prova fatta [V]:** su 52 immagini sintetiche ha trovato la foto mossa, quella bruciata, quella con obiettivo da 13 mm e un buco di 30 posizioni, senza segnalare per errore la foto successiva a quella mossa.

**`tools/nuvola_a_mesh.py`** (Open3D, da nuvola PLY a mesh)
- Funziona con i PLY della modalità AR, con il `fused.ply` di COLMAP e, in futuro, con il laser. Passi: millimetri → griglia → rumore → piano del tavolo (RANSAC) → oggetto principale (DBSCAN) → scala nota → Poisson → taglio → riduzione → GLB/STL/OBJ/PLY + report.
- `--stampa` chiude i buchi con MeshFix e controlla che le misure non cambino (±2 %). Se cambiano, scarta la riparazione e avvisa.
- Il GLB è scritto dallo script stesso, perché quello di Open3D 0.20 **non passava il validatore glTF [V]**.
- **Prova fatta [V]:** su una nuvola sintetica del coniglio di Stanford (190.800 punti con tavolo e rumore) ha prodotto in circa 4 s una mesh da 50.000 triangoli. Il lato lungo era 155,8 mm contro 155,7 mm reali, il GLB pesava 1,3 MB ed era valido. Con `--stampa` la mesh risultava chiusa (0 bordi aperti) e senza autointersezioni. Su una nuvola sintetica volutamente "sporca" (superfici interne) la riparazione è stata correttamente scartata con un avviso.

**`tools/disco_rotante.py`** (OpenCV) crea il piatto rotante di carta da stampare su A4 al 100 %.
- Formato predefinito: disco Ø 380 mm per lo SNUDDA (Ø 39 cm, misura dal [sito IKEA](https://www.ikea.com/ie/en/p/snudda-lazy-susan-solid-wood-90074483) **[V]**) in 4 spicchi A4. `--formato a4` crea il disco da 180 mm su un foglio, `--diametro-mm` serve per altri piatti girevoli.
- **Prova fatta [V]:** dopo aver rimontato al computer i 4 spicchi, OpenCV riconosce tutti e 4 i marker. La distanza tra i centri dei marker 0 e 1 è 180,0 mm, come previsto. Nessun marker e nessun numero cade sulle linee di taglio.

**Come provarli** (sul PC; dal telefono si fanno solo le foto):
```bash
pip install opencv-python-headless numpy pillow open3d pymeshfix
# 1) scarica lo ZIP dalla "Scansione guidata" dello Scanner3d oppure copia le foto Pro dal telefono
python tools/disco_rotante.py            # 4 fogli A4 per lo SNUDDA: stampa al 100%
python tools/controlla_foto.py foto_dino.zip --copia-buone buone/
# 2) prova con un PLY della modalità AR (in metri)
python tools/nuvola_a_mesh.py scansione.ply --togli-piano --lunghezza-mm 180
```
Si possono usare anche su Android con Termux + Python, ma Open3D non ha pacchetti per Android: lo script delle foto sì, quello delle mesh no **[S]**.

---

## 5. Roadmap: dal test a costo zero al banco

| Passo | Cosa | Costo | Tempo | "Fatto" quando… |
|---|---|---|---|---|
| **0. Oggi** | Disco di carta sullo SNUDDA, telefono fisso sul porta-telefono, piatto girato a mano di una tacca alla volta (guida in §3.0 bis), luce da finestra con cielo coperto, impostazioni Pro della §1.3. 3 giri a 3 altezze = 72 foto. | 0 € | 1 h | `controlla_foto.py` dice **OK** con almeno 60 foto valide. |
| **1. Prima ricostruzione** | COLMAP (CPU) + OpenMVS sull'HP 250 G10 (§4.A bis) | 0 € | 1,5-2,5 h di calcolo | Mesh in **un pezzo**, nessun buco > 1 cm² tranne la base, lunghezza entro **±1 %** rispetto al calibro. |
| **2. GLB leggero** | Blender: riduzione, UV, bake; poi `gltf-transform` | 0 € | 1 h | `validate` senza errori, **< 5 MB**, 15-30 mila triangoli, ≥ 30 fps nel visualizzatore su S22. |
| **3. Animazioni** | Animatore 3D: scheletro + 5 clip (`idle`, `cammina`, `ruggisce`, `mangia`, `attacca`) | 0 € | 1 h | Le 5 clip con questi nomi esatti partono in un visualizzatore Three.js. |
| **4. Nell'app** | GLTFLoader + modulo parole chiave in La Scienza dello Spazio (lavoro separato) | 0 € | — | Alla parola "ruggisce" la clip parte entro **300 ms**, provato sul telefono. |
| **5. Banco gratuito** | Disco di carta di `tools/disco_rotante.py`, scatto con S-Pen, luce da finestra con riflettore di carta, polarizzatore recuperato da un LCD se la statuina è lucida (§3.0) | **0 €** | mezza giornata | Stessa statuina **senza riflessi** nella texture; errore di riproiezione < 0,7 px. |
| *6. Banco automatico (opzionale, a pagamento)* | ESP32 + 28BYJ-48 + scatto BLE "Volume su" | ≈ 10-15 € (solo se un giorno ci sarà un budget) | 1 giorno | 72 foto in **< 6 min** senza intervento, 0 foto mancanti (conteggio automatico). |
| *7. Laser (opzionale, futuro, stampa)* | NEMA 17 + laser verde + calibrazione + script di estrazione della linea | ≈ 45-65 € (solo se un giorno ci sarà un budget) | 2-3 giorni | Un cubo stampato da 20,00 mm misurato **±0,3 mm** su 3 scansioni ripetute. |

**Vincolo deciso:** tutto gratis (passi 0-5 a 0 €). **Domanda aperta:** se hai una stampante 3D (non serve per i passi 0-5). PC: HP 250 G10, senza GPU dedicata (risolto, vedi §4.A bis).
