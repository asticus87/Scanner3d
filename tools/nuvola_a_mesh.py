#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
nuvola_a_mesh.py - Da nuvola di punti (PLY) a mesh pulita, in scala e leggera.

Per cosa serve
--------------
Prende una nuvola di punti colorata e restituisce una mesh pronta per:
  - il web (GLB leggero per Three.js / La Scienza dello Spazio),
  - la stampa (STL chiuso, in millimetri) - obiettivo futuro.

Funziona con:
  - i PLY della modalità AR dello Scanner3d (unità: metri),
  - il "fused.ply" della ricostruzione densa di COLMAP (unità arbitrarie: usa --lunghezza-mm),
  - la nuvola del futuro scanner laser con piatto rotante.

Passi (ognuno stampa cosa ha fatto, così si capisce dove si perde qualità)
  1. carica e riporta in millimetri
  2. sottocampiona a griglia (--voxel-mm) per uniformare la densità
  3. toglie i punti isolati (rumore statistico)
  4. [opzionale] toglie il piano del tavolo/piatto rotante con RANSAC
  5. tiene solo il gruppo di punti più grande (l'oggetto)
  6. [opzionale] scala alla lunghezza reale nota (--lunghezza-mm)
  7. calcola le normali e ricostruisce la superficie (Poisson)
  8. taglia le "bolle" inventate da Poisson dove non c'erano punti
  9. pulisce e riduce i triangoli al bersaglio (--triangoli)
 10. salva PLY/OBJ/STL/GLB e un report JSON con i controlli superati/falliti

NOTA: questo script produce colori sui vertici, NON una texture UV.
Per i dinosauri da animare la texture fotografica arriva da Meshroom/COLMAP
e la riduzione si fa in Blender con il "bake" (vedi docs/FATTIBILITA.md, §4).
Questo script serve per: anteprima rapida, nuvole AR/laser, stampa 3D.

Uso
  pip install open3d numpy            (+ pymeshfix per l'opzione --stampa)
  python tools/nuvola_a_mesh.py scansione.ply
  python tools/nuvola_a_mesh.py fused.ply --lunghezza-mm 180 --togli-piano --triangoli 40000
  python tools/nuvola_a_mesh.py scansione.ply --unita m --voxel-mm 1.5 --uscita risultati/dino
  python tools/nuvola_a_mesh.py laser.ply --unita mm --stampa      # mesh chiusa per STL

Exit code: 0 = tutti i controlli ok, 1 = mesh creata ma con avvisi, 2 = errore.
"""

import argparse
import json
import struct
import sys
from pathlib import Path

import numpy as np
import open3d as o3d

FATTORE_MM = {"m": 1000.0, "cm": 10.0, "mm": 1.0}
MAX_MB_WEB = 5.0          # budget del progetto per un GLB


def log(msg):
    print("•", msg, flush=True)


def dimensioni_mm(geom):
    bb = geom.get_axis_aligned_bounding_box()
    return np.asarray(bb.get_extent())


def scrivi_glb(percorso, mesh, colori=True):
    """Scrive un GLB 2.0 minimo e valido (posizioni, normali, colori, indici uint32).

    Non si usa il GLB di Open3D 0.20: in prova il validatore glTF lo rifiutava
    (indici dichiarati a 16 bit con più di 65.535 vertici, buffer in base64
    che gonfia il file del 33%). Unità: metri, come vuole glTF/Three.js.
    """
    pos = (np.asarray(mesh.vertices) * 0.001).astype("<f4")          # mm → m
    nor = np.asarray(mesh.vertex_normals).astype("<f4")
    idx = np.asarray(mesh.triangles).astype("<u4").ravel()
    blocchi = [("pos", pos.tobytes(), 34962), ("nor", nor.tobytes(), 34962)]
    if colori and mesh.has_vertex_colors():
        rgba = np.c_[np.asarray(mesh.vertex_colors), np.ones(len(pos))]
        blocchi.append(("col", (np.clip(rgba, 0, 1) * 255).round().astype("u1").tobytes(), 34962))
    blocchi.append(("idx", idx.tobytes(), 34963))

    binario, viste = b"", []
    for _, dati, target in blocchi:
        viste.append({"buffer": 0, "byteOffset": len(binario),
                      "byteLength": len(dati), "target": target})
        binario += dati + b"\0" * (-len(dati) % 4)      # allineamento a 4 byte
    acc = [
        {"bufferView": 0, "componentType": 5126, "count": len(pos), "type": "VEC3",
         "min": pos.min(0).tolist(), "max": pos.max(0).tolist()},
        {"bufferView": 1, "componentType": 5126, "count": len(pos), "type": "VEC3"},
    ]
    attr = {"POSITION": 0, "NORMAL": 1}
    if len(blocchi) == 4:
        acc.append({"bufferView": 2, "componentType": 5121, "normalized": True,
                    "count": len(pos), "type": "VEC4"})
        attr["COLOR_0"] = 2
    acc.append({"bufferView": len(blocchi) - 1, "componentType": 5125,
                "count": len(idx), "type": "SCALAR"})
    gltf = {"asset": {"version": "2.0", "generator": "Scanner3d nuvola_a_mesh.py"},
            "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "scansione"}],
            "meshes": [{"primitives": [{"attributes": attr, "indices": len(acc) - 1,
                                        "material": 0}]}],
            "materials": [{"pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.8}}],
            "buffers": [{"byteLength": len(binario)}], "bufferViews": viste, "accessors": acc}
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(percorso, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binario)))
        fh.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        fh.write(struct.pack("<II", len(binario), 0x004E4942) + binario)
    return True


def bordi_aperti(mesh):
    """Numero di spigoli di bordo (appartengono a un solo triangolo). 0 = chiusa."""
    return (len(mesh.get_non_manifold_edges(allow_boundary_edges=False))
            - len(mesh.get_non_manifold_edges(allow_boundary_edges=True)))


def main():
    ap = argparse.ArgumentParser(description="Nuvola di punti → mesh pulita")
    ap.add_argument("ingresso", type=Path, help="file .ply / .pcd / .xyz")
    ap.add_argument("--unita", choices=FATTORE_MM, default="m",
                    help="unità della nuvola (Scanner3d AR = m, default m)")
    ap.add_argument("--lunghezza-mm", type=float, default=None,
                    help="lunghezza reale dell'oggetto (lato più lungo) per la scala")
    ap.add_argument("--voxel-mm", type=float, default=None,
                    help="passo griglia in mm (default: 1/250 del lato lungo)")
    ap.add_argument("--togli-piano", action="store_true",
                    help="rimuove il piano più grande (tavolo/piatto rotante)")
    ap.add_argument("--profondita", type=int, default=9,
                    help="profondità Poisson: 8 = morbido, 10 = dettagliato e lento")
    ap.add_argument("--triangoli", type=int, default=50000,
                    help="triangoli finali (default 50k ≈ 1,2 MB GLB con colori)")
    ap.add_argument("--stampa", action="store_true",
                    help="mesh chiusa per la stampa: non taglia le zone inventate da Poisson")
    ap.add_argument("--uscita", type=Path, default=None,
                    help="prefisso file di uscita (default: accanto all'ingresso)")
    args = ap.parse_args()

    if not args.ingresso.exists():
        print(f"❌ {args.ingresso} non esiste")
        return 2
    uscita = args.uscita or args.ingresso.with_suffix("")
    uscita.parent.mkdir(parents=True, exist_ok=True)
    report = {"ingresso": str(args.ingresso), "passi": {}, "avvisi": []}

    # 1. carica ---------------------------------------------------------------
    pcd = o3d.io.read_point_cloud(str(args.ingresso))
    if not pcd.has_points():
        print("❌ Nessun punto letto (file vuoto o formato non supportato)")
        return 2
    pcd.scale(FATTORE_MM[args.unita], center=(0, 0, 0))
    ha_colori = pcd.has_colors()
    log(f"caricati {len(pcd.points):,} punti, ingombro {np.round(dimensioni_mm(pcd), 1)} mm, "
        f"colori: {'sì' if ha_colori else 'no'}")
    report["passi"]["punti_iniziali"] = len(pcd.points)

    # 2. sottocampionamento ---------------------------------------------------
    lato = float(dimensioni_mm(pcd).max())
    voxel = args.voxel_mm or max(lato / 250.0, 0.2)
    pcd = pcd.voxel_down_sample(voxel)
    log(f"griglia {voxel:.2f} mm → {len(pcd.points):,} punti")

    # 3. rumore ---------------------------------------------------------------
    pcd, _ = pcd.remove_statistical_outlier(nb_neighbors=20, std_ratio=2.0)
    log(f"tolto rumore → {len(pcd.points):,} punti")

    # 4. piano del tavolo -----------------------------------------------------
    if args.togli_piano:
        modello, inliers = pcd.segment_plane(distance_threshold=2.5 * voxel,
                                             ransac_n=3, num_iterations=2000)
        quota = len(inliers) / len(pcd.points)
        if quota > 0.05:
            pcd = pcd.select_by_index(inliers, invert=True)
            log(f"tolto piano ({quota:.0%} dei punti) → {len(pcd.points):,} punti")
        else:
            log("nessun piano evidente: niente da togliere")

    # 5. oggetto principale ---------------------------------------------------
    etichette = np.array(pcd.cluster_dbscan(eps=4 * voxel, min_points=10))
    if etichette.size and etichette.max() >= 0:
        principale = np.bincount(etichette[etichette >= 0]).argmax()
        quota = np.mean(etichette == principale)
        pcd = pcd.select_by_index(np.where(etichette == principale)[0])
        log(f"tenuto l'oggetto principale ({quota:.0%} dei punti) → {len(pcd.points):,}")
        if quota < 0.6:
            report["avvisi"].append("oggetto principale < 60% dei punti: sfondo o "
                                    "frammenti grandi, controlla la nuvola")

    # 6. scala ----------------------------------------------------------------
    if args.lunghezza_mm:
        attuale = float(dimensioni_mm(pcd).max())
        k = args.lunghezza_mm / attuale
        pcd.scale(k, center=pcd.get_center())
        voxel *= k
        log(f"scala ×{k:.4f}: lato lungo {attuale:.1f} → {args.lunghezza_mm:.1f} mm")
    elif args.unita == "m":
        report["avvisi"].append("scala da ARCore: errore tipico qualche %, misura "
                                "l'oggetto e usa --lunghezza-mm per la stampa")

    log(f"ingombro oggetto: {np.round(dimensioni_mm(pcd), 1)} mm")

    # 7. normali + Poisson ----------------------------------------------------
    pcd.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=3 * voxel, max_nn=30))
    pcd.orient_normals_consistent_tangent_plane(15)
    # orientamento verso l'esterno: le normali devono allontanarsi dal centro
    c = pcd.get_center()
    n = np.asarray(pcd.normals)
    if np.mean(np.sum((np.asarray(pcd.points) - c) * n, axis=1)) < 0:
        pcd.normals = o3d.utility.Vector3dVector(-n)
    mesh, densita = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(
        pcd, depth=args.profondita)
    log(f"Poisson profondità {args.profondita} → {len(mesh.triangles):,} triangoli")

    # 8. taglio delle zone inventate -----------------------------------------
    # Senza --stampa si tolgono le zone a bassa densità (superfici inventate).
    # Con --stampa si tengono, così la superficie resta il più chiusa possibile.
    if not args.stampa:
        densita = np.asarray(densita)
        mesh.remove_vertices_by_mask(densita < np.quantile(densita, 0.03))
    # In entrambi i casi si taglia tutto ciò che sporge dall'ingombro dei punti:
    # sotto l'oggetto resta un fondo piatto invece di una "bolla".
    bb = pcd.get_axis_aligned_bounding_box()
    bb = o3d.geometry.AxisAlignedBoundingBox(bb.min_bound - voxel, bb.max_bound + voxel)
    mesh = mesh.crop(bb)

    # 9. pulizia + riduzione --------------------------------------------------
    mesh.remove_degenerate_triangles()
    mesh.remove_duplicated_triangles()
    mesh.remove_duplicated_vertices()
    mesh.remove_non_manifold_edges()
    if len(mesh.triangles) > args.triangoli:
        mesh = mesh.simplify_quadric_decimation(args.triangoli)
        mesh.remove_degenerate_triangles()
        mesh.remove_unreferenced_vertices()
    # tieni solo il pezzo connesso più grande (via isolette di triangoli)
    idx, conteggi, _ = mesh.cluster_connected_triangles()
    idx, conteggi = np.asarray(idx), np.asarray(conteggi)
    if len(conteggi) > 1:
        mesh.remove_triangles_by_mask(idx != conteggi.argmax())
        mesh.remove_unreferenced_vertices()
    if args.stampa:
        # Chiude i buchi rimasti (es. il fondo appoggiato al piatto) e toglie
        # le autointersezioni con MeshFix (pip install pymeshfix, gratuito).
        # NB: fill_holes di Open3D 0.20 è stato provato e scartato: in prova
        # restituiva vertici con coordinate assurde (1e19 mm).
        try:
            import pymeshfix
            mf = pymeshfix.MeshFix(np.asarray(mesh.vertices), np.asarray(mesh.triangles))
            mf.repair()
            riparata = o3d.geometry.TriangleMesh(
                o3d.utility.Vector3dVector(np.asarray(mf.points, dtype=np.float64)),
                o3d.utility.Vector3iVector(np.asarray(mf.faces, dtype=np.int32)))
            # accettata solo se l'ingombro resta uguale (±2%): una riparazione
            # non deve mai deformare l'oggetto
            if len(riparata.triangles) and np.allclose(
                    dimensioni_mm(riparata), dimensioni_mm(mesh), rtol=0.02, atol=voxel):
                mesh = riparata          # i colori si perdono: per l'STL non servono
                ha_colori = False
                log(f"riparata con MeshFix → bordi aperti: {bordi_aperti(mesh)}")
            else:
                report["avvisi"].append("riparazione MeshFix scartata (ha cambiato le misure)")
        except ImportError:
            report["avvisi"].append("pymeshfix non installato: buchi non chiusi "
                                    "(pip install pymeshfix)")
    mesh.compute_vertex_normals()

    dim = dimensioni_mm(mesh)
    bordi = bordi_aperti(mesh)
    stagna = bordi == 0 and mesh.is_edge_manifold()
    log(f"mesh finale: {len(mesh.triangles):,} triangoli, {len(mesh.vertices):,} vertici, "
        f"{np.round(dim, 1)} mm, bordi aperti: {bordi}, chiusa: {'sì' if stagna else 'no'}")
    if args.stampa and mesh.is_self_intersecting():
        report["avvisi"].append("triangoli che si intersecano: ripara in PrusaSlicer "
                                "prima di stampare")

    # 10. salvataggio ---------------------------------------------------------
    file_out = {}
    for est in ("ply", "obj", "stl", "glb"):
        p = uscita.parent / f"{uscita.name}_mesh.{est}"
        if est == "glb":
            ok = scrivi_glb(p, mesh, colori=ha_colori)
        else:
            ok = o3d.io.write_triangle_mesh(str(p), mesh, write_vertex_colors=ha_colori,
                                            write_triangle_uvs=False)
        if ok and p.exists():
            file_out[est] = {"file": str(p), "MB": round(p.stat().st_size / 1e6, 2)}
    for est, info in file_out.items():
        log(f"salvato {est.upper()}: {info['file']} ({info['MB']} MB)")

    # controlli finali -------------------------------------------------------
    if not stagna and args.stampa:
        report["avvisi"].append("mesh NON chiusa anche con --stampa: ripara in "
                                "Blender (3D-Print Toolbox) o PrusaSlicer prima di stampare")
    elif not stagna:
        report["avvisi"].append("mesh aperta (normale per il web); per la stampa "
                                "rilancia con --stampa")
    if "glb" in file_out and file_out["glb"]["MB"] > MAX_MB_WEB:
        report["avvisi"].append(f"GLB oltre {MAX_MB_WEB} MB: abbassa --triangoli")
    report["passi"].update({
        "voxel_mm": round(voxel, 3), "triangoli": len(mesh.triangles),
        "vertici": len(mesh.vertices), "dimensioni_mm": [round(v, 2) for v in dim],
        "chiusa": stagna, "bordi_aperti": bordi, "file": file_out})
    with open(uscita.parent / f"{uscita.name}_report.json", "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    for a in report["avvisi"]:
        print("⚠️ ", a)
    print("ESITO:", "OK" if not report["avvisi"] else "OK CON AVVISI")
    return 0 if not report["avvisi"] else 1


if __name__ == "__main__":
    sys.exit(main())
