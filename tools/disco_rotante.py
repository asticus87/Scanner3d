#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
disco_rotante.py - Crea il "piatto rotante di carta" da stampare (A4, costo 0 €).

Cosa contiene il foglio
  - un disco Ø 180 mm con 24 tacche numerate (una ogni 15°): si mette sotto la
    statuina e si gira a mano di una tacca tra una foto e l'altra;
  - un motivo casuale a puntini: dà al software dettagli da "agganciare"
    (il disco gira con l'oggetto, quindi aiuta l'allineamento);
  - 4 marker ArUco (dizionario 4X4_50, id 0-3) ai vertici di un quadrato con
    centri a 120,0 mm: servono per mettere in scala il modello;
  - una barra di controllo lunga 100 mm: dopo la stampa misurala col righello.
    Se non misura 100 mm la stampante ha ridimensionato il foglio: ristampa
    con "Dimensioni effettive / 100%".

Uso
  pip install opencv-python-headless numpy
  python tools/disco_rotante.py                 # crea disco_rotante_A4.png (300 dpi)
  python tools/disco_rotante.py --dpi 600 --uscita disco.png
"""

import argparse
import math

import cv2
import numpy as np

A4_MM = (210.0, 297.0)


def main():
    ap = argparse.ArgumentParser(description="Disco rotante di carta con marker ArUco")
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--uscita", default="disco_rotante_A4.png")
    ap.add_argument("--seme", type=int, default=7, help="seme del motivo casuale")
    args = ap.parse_args()

    px = args.dpi / 25.4                                  # pixel per mm
    W, H = int(A4_MM[0] * px), int(A4_MM[1] * px)
    img = np.full((H, W), 255, np.uint8)

    def P(x_mm, y_mm):                                    # mm → pixel
        return int(round(x_mm * px)), int(round(y_mm * px))

    cx, cy, r = 105.0, 120.0, 90.0                        # centro e raggio del disco (mm)

    # motivo casuale solo dentro il disco (puntini di 1-3 mm)
    rng = np.random.default_rng(args.seme)
    for _ in range(900):
        a, d = rng.uniform(0, 2 * math.pi), r * math.sqrt(rng.uniform(0.04, 0.80))
        cv2.circle(img, P(cx + d * math.cos(a), cy + d * math.sin(a)),
                   int(rng.uniform(0.5, 1.5) * px), int(rng.integers(0, 120)), -1)

    # bordo e 24 tacche numerate (0..23), una ogni 15°
    cv2.circle(img, P(cx, cy), int(r * px), 0, max(1, int(0.6 * px)))
    for k in range(24):
        a = math.radians(k * 15 - 90)
        lung = 8 if k % 6 == 0 else 5
        p1 = P(cx + (r - lung) * math.cos(a), cy + (r - lung) * math.sin(a))
        p2 = P(cx + r * math.cos(a), cy + r * math.sin(a))
        cv2.line(img, p1, p2, 0, max(1, int(0.6 * px)))
        t = P(cx + (r - 13) * math.cos(a) - 2.5, cy + (r - 13) * math.sin(a) + 1.5)
        cv2.putText(img, str(k), t, cv2.FONT_HERSHEY_SIMPLEX, 0.09 * px, 0, max(1, int(0.25 * px)))

    # 4 marker ArUco 20 mm, centri ai vertici di un quadrato di 120 mm
    dizionario = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    lato = int(20 * px)
    for i, (dx, dy) in enumerate([(-60, -60), (60, -60), (60, 60), (-60, 60)]):
        m = cv2.aruco.generateImageMarker(dizionario, i, lato)
        x0, y0 = P(cx + dx - 10, cy + dy - 10)
        # fondo bianco di 2 mm attorno al marker (zona di rispetto)
        cv2.rectangle(img, P(cx + dx - 12, cy + dy - 12), P(cx + dx + 12, cy + dy + 12), 255, -1)
        img[y0:y0 + lato, x0:x0 + lato] = m

    # barra di controllo 100 mm
    y = 235.0
    cv2.rectangle(img, P(55, y), P(155, y + 3), 0, -1)
    for k in range(11):
        cv2.line(img, P(55 + 10 * k, y - 3), P(55 + 10 * k, y), 0, max(1, int(0.3 * px)))
    testi = ["Barra di controllo: deve misurare 100 mm. Se no, ristampa al 100%.",
             "Marker ArUco 4X4_50 id 0-3: centri a 120,0 mm (lato del quadrato).",
             "Gira di 1 tacca (15 gradi) tra una foto e l'altra: 24 foto per giro."]
    for j, t in enumerate(testi):
        cv2.putText(img, t, P(15, 255 + 9 * j), cv2.FONT_HERSHEY_SIMPLEX, 0.085 * px, 0,
                    max(1, int(0.2 * px)))

    cv2.imwrite(args.uscita, img, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print(f"Creato {args.uscita} ({W}×{H} px, {args.dpi} dpi). Stampa su A4 al 100%.")


if __name__ == "__main__":
    main()
