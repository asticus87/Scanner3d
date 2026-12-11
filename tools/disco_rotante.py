#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
disco_rotante.py - Crea il disco di carta da mettere sul piatto girevole (costo 0 €).

Due formati:
  --formato snudda  (predefinito) disco Ø 380 mm per il piatto girevole IKEA
                    SNUDDA (Ø 39 cm). È più grande di un A3, quindi viene
                    diviso in 4 spicchi, uno per foglio A4: si ritagliano lungo
                    le linee e si uniscono al centro.
  --formato a4      disco Ø 180 mm su un solo foglio (da girare a mano).

Cosa c'è sul disco
  - 24 tacche numerate (una ogni 15°) e tacche piccole ogni 5°: con il
    telefono fisso si gira il piatto di una tacca tra una foto e l'altra;
  - un motivo casuale a puntini: dà al software dettagli da "agganciare"
    (il disco gira con l'oggetto, quindi aiuta l'allineamento delle foto);
  - 4 marker ArUco (dizionario 4X4_50, id 0-3) ai vertici di un quadrato
    di lato noto (SNUDDA: 180,0 mm; A4: 120,0 mm), per la SCALA del modello.
    Nella versione SNUDDA ogni marker sta tutto dentro un solo spicchio,
    così le giunte non lo tagliano;
  - una barra da 100 mm su ogni foglio: misurala col righello dopo la stampa.
    Se non misura 100 mm la stampante ha ridimensionato: ristampa al 100 %
    ("Dimensioni effettive").
  - Controllo del montaggio (SNUDDA): la distanza tra i centri dei marker 0 e 1
    deve essere 180 mm (±1 mm). Se è di più, gli spicchi sono distanziati.

Uso
  pip install opencv-python-headless numpy
  python tools/disco_rotante.py                     # 4 PNG A4: disco_snudda_1..4.png
  python tools/disco_rotante.py --formato a4        # 1 PNG: disco_rotante_A4.png
  python tools/disco_rotante.py --diametro-mm 300   # per un altro piatto girevole
"""

import argparse
import math

import cv2
import numpy as np

A4_MM = (210.0, 297.0)
DIZ = cv2.aruco.DICT_4X4_50


def disegna_disco(diam_mm, lato_marker_mm, passo_marker_mm, px, seme):
    """Disegna il disco intero su una tela quadrata (lato = diametro + 20 mm).
    Ritorna l'immagine e il centro in pixel."""
    lato_mm = diam_mm + 20
    N = int(round(lato_mm * px))
    img = np.full((N, N), 255, np.uint8)
    c = lato_mm / 2
    r = diam_mm / 2
    sp = max(1, int(0.5 * px))                            # spessore linee

    def P(x, y):
        return int(round(x * px)), int(round(y * px))

    # motivo casuale tra il 15% e il 92% del raggio (il centro resta libero
    # per l'oggetto, il bordo per le tacche)
    rng = np.random.default_rng(seme)
    n_punti = int(900 * (diam_mm / 180) ** 2)
    for _ in range(n_punti):
        a = rng.uniform(0, 2 * math.pi)
        d = r * math.sqrt(rng.uniform(0.15 ** 2, 0.82 ** 2))
        raggio = rng.uniform(0.5, 1.6) * diam_mm / 180
        cv2.circle(img, P(c + d * math.cos(a), c + d * math.sin(a)),
                   max(1, int(raggio * px)), int(rng.integers(0, 120)), -1)

    # bordo, tacche ogni 5° (piccole) e ogni 15° (grandi, numerate 0-23)
    cv2.circle(img, P(c, c), int(r * px), 0, sp)
    scala_testo = 0.012 * px * max(9.0, diam_mm / 25)
    for k in range(72):
        a = math.radians(k * 5 - 90)
        lung = (r * 0.09 if k % 18 == 0 else r * 0.06) if k % 3 == 0 else r * 0.03
        cv2.line(img, P(c + (r - lung) * math.cos(a), c + (r - lung) * math.sin(a)),
                 P(c + r * math.cos(a), c + r * math.sin(a)), 0, sp)
        if k % 3 == 0:
            n = k // 3
            # numero spostato di 3° accanto alla tacca: così 0, 6, 12, 18 non
            # finiscono sulle linee di taglio degli spicchi
            an = math.radians(k * 5 - 90 + 3)
            rt = r * 0.88
            x, y = c + rt * math.cos(an), c + rt * math.sin(an)
            (tw, th), _ = cv2.getTextSize(str(n), cv2.FONT_HERSHEY_SIMPLEX, scala_testo,
                                          max(1, int(0.3 * px)))
            cv2.putText(img, str(n), (int(x * px - tw / 2), int(y * px + th / 2)),
                        cv2.FONT_HERSHEY_SIMPLEX, scala_testo, 0, max(1, int(0.3 * px)))

    # croce al centro (aiuta a centrare il disco sul piatto)
    cv2.line(img, P(c - 6, c), P(c + 6, c), 0, sp)
    cv2.line(img, P(c, c - 6), P(c, c + 6), 0, sp)

    # 4 marker ArUco ai vertici di un quadrato di lato passo_marker_mm
    diz = cv2.aruco.getPredefinedDictionary(DIZ)
    lm = int(round(lato_marker_mm * px))
    h = passo_marker_mm / 2
    for i, (dx, dy) in enumerate([(-h, -h), (h, -h), (h, h), (-h, h)]):
        m = cv2.aruco.generateImageMarker(diz, i, lm)
        bordo = lato_marker_mm / 2 + 3                    # 3 mm di bianco attorno
        cv2.rectangle(img, P(c + dx - bordo, c + dy - bordo),
                      P(c + dx + bordo, c + dy + bordo), 255, -1)
        x0, y0 = P(c + dx - lato_marker_mm / 2, c + dy - lato_marker_mm / 2)
        img[y0:y0 + lm, x0:x0 + lm] = m
    return img, P(c, c)


def barra_100mm(img, px, x_mm, y_mm):
    """Barra di controllo lunga 100 mm con tacche ogni 10 mm."""
    def P(x, y):
        return int(round(x * px)), int(round(y * px))
    cv2.rectangle(img, P(x_mm, y_mm), P(x_mm + 100, y_mm + 2.5), 0, -1)
    for k in range(11):
        cv2.line(img, P(x_mm + 10 * k, y_mm - 3), P(x_mm + 10 * k, y_mm), 0,
                 max(1, int(0.3 * px)))


def scrivi(img, px, testo, x_mm, y_mm, grand=0.085):
    cv2.putText(img, testo, (int(x_mm * px), int(y_mm * px)), cv2.FONT_HERSHEY_SIMPLEX,
                grand * px, 0, max(1, int(0.2 * px)))


def foglio_a4(px):
    return np.full((int(A4_MM[1] * px), int(A4_MM[0] * px)), 255, np.uint8)


def main():
    ap = argparse.ArgumentParser(description="Disco di carta con tacche e marker ArUco")
    ap.add_argument("--formato", choices=["snudda", "a4"], default="snudda")
    ap.add_argument("--diametro-mm", type=float, default=None,
                    help="diametro del disco (default: 380 per SNUDDA Ø 39 cm, 180 per A4)")
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--seme", type=int, default=7, help="seme del motivo casuale")
    ap.add_argument("--prefisso", default=None, help="nome dei file di uscita (senza .png)")
    args = ap.parse_args()
    px = args.dpi / 25.4

    if args.formato == "a4":
        diam = args.diametro_mm or 180.0
        if diam > 190:
            ap.error("sul formato A4 il disco può essere al massimo di 190 mm")
        disco, (cx, cy) = disegna_disco(diam, 20, 120, px, args.seme)
        f = foglio_a4(px)
        ox, oy = int(105 * px) - cx, int(120 * px) - cy
        f[oy:oy + disco.shape[0], ox:ox + disco.shape[1]] = disco
        barra_100mm(f, px, 55, 235)
        scrivi(f, px, "Barra di controllo: deve misurare 100 mm. Se no, ristampa al 100%.", 15, 255)
        scrivi(f, px, "Marker ArUco 4X4_50 id 0-3: centri a 120,0 mm (lato del quadrato).", 15, 264)
        scrivi(f, px, "Gira di 1 tacca grande (15 gradi) tra una foto e l'altra: 24 foto per giro.", 15, 273)
        nome = (args.prefisso or "disco_rotante_A4") + ".png"
        cv2.imwrite(nome, f, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        print(f"Creato {nome}. Stampa su A4 al 100%.")
        return

    # --- formato SNUDDA: disco grande diviso in 4 spicchi (quadranti)
    diam = args.diametro_mm or 380.0
    r = diam / 2
    if r > 195:
        ap.error("raggio massimo 195 mm: ogni quarto deve stare su un A4 (210 mm)")
    passo = 180.0 if diam >= 330 else round(diam * 0.55 / 10) * 10
    disco, (cx, cy) = disegna_disco(diam, 30, passo, px, args.seme)
    R = int(round(r * px)) + int(1 * px)                  # 1 mm oltre il bordo
    prefisso = args.prefisso or "disco_snudda"
    # spicchi in senso orario partendo da in alto a sinistra; (sx, sy) = verso del quadrante
    spicchi = [("1", -1, -1, "in alto a sinistra"), ("2", 1, -1, "in alto a destra"),
               ("3", 1, 1, "in basso a destra"), ("4", -1, 1, "in basso a sinistra")]
    for nome, sx, sy, dove in spicchi:
        x0, x1 = (cx - R, cx) if sx < 0 else (cx, cx + R)
        y0, y1 = (cy - R, cy) if sy < 0 else (cy, cy + R)
        pezzo = disco[y0:y1, x0:x1]
        f = foglio_a4(px)
        # il pezzo va in alto sul foglio, a 10 mm dal bordo sinistro
        ox, oy = int(10 * px), int(12 * px)
        f[oy:oy + pezzo.shape[0], ox:ox + pezzo.shape[1]] = pezzo
        # linee di taglio: i due lati dritti (quelli che vanno al centro)
        sp = max(1, int(0.25 * px))
        lato_x = ox + (pezzo.shape[1] - 1 if sx < 0 else 0)
        lato_y = oy + (pezzo.shape[0] - 1 if sy < 0 else 0)
        cv2.line(f, (lato_x, oy), (lato_x, oy + pezzo.shape[0]), 0, sp)
        cv2.line(f, (ox, lato_y), (ox + pezzo.shape[1], lato_y), 0, sp)
        cv2.circle(f, (lato_x, lato_y), int(2.5 * px), 0, sp)  # angolo = CENTRO del disco
        # testi e barra di controllo sotto lo spicchio
        y_testo = 12 + r + 12
        scrivi(f, px, f"SPICCHIO {nome} di 4 - va {dove}. Il cerchietto = centro del disco.",
               12, y_testo, 0.1)
        scrivi(f, px, "Ritaglia lungo l'arco e lungo i due lati dritti; unisci i 4 spicchi", 12, y_testo + 9)
        scrivi(f, px, "al centro con nastro adesivo SOTTO il foglio (sopra resta liscio).", 12, y_testo + 17)
        scrivi(f, px, f"Controllo montaggio: centri marker 0-1 a {passo:.0f} mm (+-1 mm).", 12, y_testo + 25)
        scrivi(f, px, "Barra: deve misurare 100 mm. Se no, ristampa al 100% (dimensioni effettive).",
               12, y_testo + 33)
        if y_testo + 45 < A4_MM[1] - 8:
            barra_100mm(f, px, 55, y_testo + 42)
        nome_file = f"{prefisso}_{nome}.png"
        cv2.imwrite(nome_file, f, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        print(f"Creato {nome_file} (spicchio {dove})")
    print(f"Disco Ø {diam:.0f} mm in 4 fogli A4. Stampa al 100%, ritaglia e unisci al centro.")


if __name__ == "__main__":
    main()
