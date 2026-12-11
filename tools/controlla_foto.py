#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
controlla_foto.py - Controllo qualità di un set di foto PRIMA della fotogrammetria.

Perché esiste
-------------
Una ricostruzione con Meshroom/COLMAP dura 20-90 minuti. Se dentro ci sono foto
mosse, bruciate, scattate con l'obiettivo sbagliato o con un "buco" tra due
scatti, lo si scopre solo alla fine. Questo script lo scopre in 1-2 minuti e
blocca il set se non è adatto (exit code 1 = NON ricostruire).

Cosa controlla (per ogni foto)
  1. Nitidezza: varianza del Laplaciano su una copia ridotta a 1600 px.
     Una foto è "mossa" se scende sotto il 45% della mediana del set
     oppure sotto una soglia assoluta (default 60).
  2. Esposizione: % di pixel bruciati (>=250) e chiusi (<=5).
  3. Obiettivo: se Pillow è installato legge l'EXIF. Sull'S22 Ultra il
     grandangolo 1x ha focale equivalente 23 mm (ultra-grandangolo 13 mm,
     tele 70/230 mm). Lo zoom del telefono di Genny è difettoso, quindi
     ogni foto che non è a 23 mm viene segnalata.
  4. Impostazioni bloccate: ISO, tempo e bilanciamento devono essere uguali
     in tutto il set (modalità Pro). Valori diversi = colori a chiazze sulla texture.
  5. Sovrapposizione: punti ORB in comune tra foto consecutive (ordine per
     nome = ordine di scatto). Pochi punti in comune = buco nel giro,
     la ricostruzione si spezza in più pezzi.

Uso (PC con Python 3.9+)
  pip install opencv-python-headless numpy pillow
  python tools/controlla_foto.py CARTELLA_O_FILE.zip
  python tools/controlla_foto.py foto.zip --copia-buone buone/   # copia solo le foto OK

Output: tabella a schermo, controllo_foto.csv e controllo_foto.json nella
cartella delle foto (o accanto allo ZIP). Exit code 0 = OK, 1 = da rifare,
2 = errore di input.
"""

import argparse
import csv
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import cv2
import numpy as np

try:  # Pillow è opzionale: senza, si saltano i controlli EXIF
    from PIL import Image, ExifTags
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False

ESTENSIONI = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}
FOCALE_1X_MM = 23          # focale equivalente 35 mm del grandangolo 1x S22 Ultra
TOLLERANZA_FOCALE = 2      # mm: 21-25 mm = ok (l'EXIF a volte arrotonda)
LATO_ANALISI = 1600        # px: lato lungo su cui si misura (veloce e stabile)


# ---------------------------------------------------------------- input ----
def raccogli_foto(sorgente: Path, tmpdir: Path):
    """Ritorna la lista ordinata dei file immagine. Gli ZIP vengono estratti."""
    if sorgente.is_file() and sorgente.suffix.lower() == ".zip":
        with zipfile.ZipFile(sorgente) as z:
            for nome in z.namelist():
                p = Path(nome)
                # niente percorsi assoluti o con ".." (ZIP non fidati)
                if p.is_absolute() or ".." in p.parts:
                    continue
                if p.suffix.lower() in ESTENSIONI:
                    z.extract(nome, tmpdir)
        base = tmpdir
    elif sorgente.is_dir():
        base = sorgente
    else:
        raise ValueError(f"{sorgente} non è né una cartella né uno ZIP")
    dng = sorted(base.rglob("*.dng")) + sorted(base.rglob("*.DNG"))
    if dng:
        print(f"ℹ️  {len(dng)} file DNG ignorati: convertili prima in TIFF/JPG "
              "(es. darktable/RawTherapee con lo stesso profilo per tutti).")
    return sorted(p for p in base.rglob("*")
                  if p.suffix.lower() in ESTENSIONI and not p.name.startswith("."))


def leggi_exif(percorso: Path):
    """Legge i pochi campi EXIF utili. Ritorna {} se non disponibili."""
    if not HAVE_PIL:
        return {}
    try:
        with Image.open(percorso) as im:
            raw = im.getexif()
            # i dati di scatto stanno nel sotto-blocco ExifIFD (0x8769)
            dati = dict(raw)
            dati.update(raw.get_ifd(0x8769))
    except Exception:
        return {}
    nomi = {ExifTags.TAGS.get(k, k): v for k, v in dati.items()}

    def num(v):
        try:
            return round(float(v), 4)
        except (TypeError, ValueError):
            return None
    return {
        "focale35": num(nomi.get("FocalLengthIn35mmFilm")),
        "iso": num(nomi.get("ISOSpeedRatings") or nomi.get("PhotographicSensitivity")),
        "tempo": num(nomi.get("ExposureTime")),
        "wb": nomi.get("WhiteBalance"),      # 0 = auto, 1 = manuale
        "modello": str(nomi.get("Model", "")).strip(),
    }


# ------------------------------------------------------------ misure -------
def carica_ridotta(percorso: Path):
    img = cv2.imread(str(percorso), cv2.IMREAD_COLOR)
    if img is None:
        return None, None
    h, w = img.shape[:2]
    s = LATO_ANALISI / max(h, w)
    if s < 1:
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return img, (w, h)


def nitidezza(gray):
    """Varianza del Laplaciano: alta = dettagli netti, bassa = mosso/sfocato."""
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def esposizione(gray):
    n = gray.size
    return (100.0 * np.count_nonzero(gray >= 250) / n,
            100.0 * np.count_nonzero(gray <= 5) / n,
            float(gray.mean()))


def punti_comuni(matcher, des_a, des_b, kp_a, kp_b):
    """Corrispondenze ORB che passano il ratio test e la geometria epipolare."""
    if des_a is None or des_b is None or len(des_a) < 8 or len(des_b) < 8:
        return 0
    coppie = matcher.knnMatch(des_a, des_b, k=2)
    buone = [m for m, *r in coppie if r and m.distance < 0.75 * r[0].distance]
    if len(buone) < 8:
        return len(buone)
    pa = np.float32([kp_a[m.queryIdx].pt for m in buone])
    pb = np.float32([kp_b[m.trainIdx].pt for m in buone])
    _, maschera = cv2.findFundamentalMat(pa, pb, cv2.FM_RANSAC, 2.0, 0.99)
    return int(maschera.sum()) if maschera is not None else 0


# --------------------------------------------------------------- main ------
def main():
    ap = argparse.ArgumentParser(description="Controllo qualità foto per fotogrammetria")
    ap.add_argument("sorgente", type=Path, help="cartella di foto oppure file .zip")
    ap.add_argument("--min-foto", type=int, default=48,
                    help="numero minimo di foto valide (default 48 = 3 anelli x 16)")
    ap.add_argument("--min-nitidezza", type=float, default=60.0,
                    help="soglia assoluta varianza Laplaciano (default 60)")
    ap.add_argument("--max-bruciati", type=float, default=2.0,
                    help="%% massima di pixel bruciati (default 2)")
    ap.add_argument("--min-comuni", type=int, default=60,
                    help="punti in comune minimi tra foto consecutive (default 60)")
    ap.add_argument("--copia-buone", type=Path, default=None,
                    help="se indicato, copia qui solo le foto valide")
    args = ap.parse_args()

    if not args.sorgente.exists():
        print(f"❌ {args.sorgente} non esiste")
        return 2

    with tempfile.TemporaryDirectory() as tmp:
        foto = raccogli_foto(args.sorgente, Path(tmp))
        if not foto:
            print("❌ Nessuna immagine trovata (JPG/PNG/TIFF).")
            return 2
        print(f"Analizzo {len(foto)} foto...")

        orb = cv2.ORB_create(nfeatures=3000)
        matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
        righe, punti = [], []   # punti[i] = (keypoints, descrittori) della foto i

        # 1° passaggio: misure di ogni foto
        for p in foto:
            img, dim = carica_ridotta(p)
            r = {"file": p.name, "problemi": [], "comuni_prec": None}
            righe.append(r)
            if img is None:
                r["problemi"].append("illeggibile")
                punti.append(None)
                continue
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            r["larghezza"], r["altezza"] = dim
            r["nitidezza"] = round(nitidezza(gray), 1)
            r["bruciati_%"], r["chiusi_%"], r["luminosita"] = (
                round(v, 2) for v in esposizione(gray))
            r.update(leggi_exif(p))
            punti.append(orb.detectAndCompute(gray, None))

        # ---- regole (relative al set, così funzionano con ogni soggetto)
        valide = [r for r in righe if "nitidezza" in r]
        med_nit = float(np.median([r["nitidezza"] for r in valide])) if valide else 0
        for r in valide:
            if r["nitidezza"] < max(args.min_nitidezza, 0.45 * med_nit):
                r["problemi"].append("mossa/sfocata")
            if r["bruciati_%"] > args.max_bruciati:
                r["problemi"].append("bruciata")
            if r["chiusi_%"] > 20:
                r["problemi"].append("troppo scura")
            f = r.get("focale35")
            if f and abs(f - FOCALE_1X_MM) > TOLLERANZA_FOCALE:
                r["problemi"].append(f"obiettivo sbagliato ({f:.0f} mm, serve 1x = 23 mm)")

        # 2° passaggio: sovrapposizione con l'ultima foto BUONA precedente
        # (così una foto mossa non fa segnalare anche quella dopo)
        ultima = None
        for i, r in enumerate(righe):
            if punti[i] is None or r["problemi"]:
                continue
            if ultima is not None:
                kp_a, des_a = punti[ultima]
                kp_b, des_b = punti[i]
                r["comuni_prec"] = punti_comuni(matcher, des_a, des_b, kp_a, kp_b)
                if r["comuni_prec"] < args.min_comuni:
                    r["problemi"].append(f"buco nel giro ({r['comuni_prec']} punti comuni)")
            ultima = i

        # ---- coerenza delle impostazioni (modalità Pro bloccata)
        avvisi_set = []
        for campo, nome in (("iso", "ISO"), ("tempo", "tempo di scatto"), ("larghezza", "risoluzione")):
            valori = {r.get(campo) for r in valide if r.get(campo) is not None}
            if len(valori) > 1:
                avvisi_set.append(f"{nome} non costante: {sorted(valori)[:5]}")
        if any(r.get("wb") == 0 for r in valide):
            avvisi_set.append("bilanciamento del bianco AUTOMATICO in alcune foto: bloccalo in Pro")
        if not HAVE_PIL:
            avvisi_set.append("Pillow non installato: controlli EXIF (obiettivo, ISO, tempo) saltati")

        buone = [r for r in valide if not r["problemi"]]
        # bloccano: poche foto buone, obiettivo sbagliato, buchi nel giro
        bloccanti = len(buone) < args.min_foto or any(
            ("obiettivo" in pb or "buco" in pb) for r in valide for pb in r["problemi"])

        # ---- stampa
        print(f"\n{'file':<28}{'nitid.':>8}{'bruc%':>7}{'comuni':>8}  problemi")
        for r in righe:
            print(f"{r['file'][:27]:<28}{r.get('nitidezza', 0):>8.0f}"
                  f"{r.get('bruciati_%', 0):>7.1f}{'-' if r.get('comuni_prec') is None else r['comuni_prec']:>8}  "
                  f"{', '.join(r['problemi']) or 'ok'}")
        print(f"\nNitidezza mediana: {med_nit:.0f}")
        for a in avvisi_set:
            print("⚠️ ", a)
        esito = "DA RIFARE" if bloccanti else ("OK" if not avvisi_set else "OK CON AVVISI")
        print(f"\nFoto valide: {len(buone)}/{len(righe)} (minimo {args.min_foto}) → {esito}")

        # ---- report su file
        dest = args.sorgente if args.sorgente.is_dir() else args.sorgente.parent
        with open(dest / "controllo_foto.csv", "w", newline="", encoding="utf-8") as fh:
            campi = ["file", "nitidezza", "bruciati_%", "chiusi_%", "luminosita",
                     "comuni_prec", "focale35", "iso", "tempo", "wb", "problemi"]
            w = csv.DictWriter(fh, fieldnames=campi, extrasaction="ignore")
            w.writeheader()
            for r in righe:
                w.writerow({**r, "problemi": "; ".join(r["problemi"])})
        with open(dest / "controllo_foto.json", "w", encoding="utf-8") as fh:
            json.dump({"esito": esito, "valide": len(buone), "totale": len(righe),
                       "nitidezza_mediana": med_nit, "avvisi": avvisi_set,
                       "foto": righe}, fh, ensure_ascii=False, indent=1)
        print(f"Report: {dest / 'controllo_foto.csv'}")

        if args.copia_buone:
            args.copia_buone.mkdir(parents=True, exist_ok=True)
            nomi_buoni = {r["file"] for r in buone}
            for p in foto:
                if p.name in nomi_buoni:
                    shutil.copy2(p, args.copia_buone / p.name)
            print(f"Copiate {len(nomi_buoni)} foto valide in {args.copia_buone}")

    return 1 if bloccanti else 0


if __name__ == "__main__":
    sys.exit(main())
