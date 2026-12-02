"""Calice e Sapere - Geografia del vino: fiumi principali sulle mappe francesi (2/12/2026).

Massimo: «aggiungerei anche i fiumi più importanti come il Ciron nella regione di Bordeaux»;
criterio scelto da lui: «i principali di ogni zona».
Fonte: BD Topage 2025, cours d'eau métropole (Sandre / IGN / OFB, Licence Ouverte), file CoursEau_FXX.gpkg.

Per ogni pagina francese (tranne la mappa della Francia, che resta con Natural Earth) sostituisce "fiumi" con:
- i corsi d'acqua con un nome (TopoOH) lunghi in tutto almeno LUNGH_MIN_KM;
- di cui sulla pagina si vede un tratto di almeno VISIBILE_MIN della larghezza della mappa;
- al massimo MAX_FIUMI per pagina, i piu' lunghi.
Nomi: senza articolo; i grandi fiumi in italiano come prima (Garonna, Loira, Dordogna...).
La proiezione della pagina e' quella ricavata da comuni_francia.py (comuni-esito.json, campo "m").
"""
import json
import math
import os
import sys

import pyogrio
from shapely import affinity
from shapely.geometry import box
from shapely.ops import unary_union, transform
from pyproj import Transformer

QUI = os.path.dirname(os.path.abspath(__file__))
GEO = os.path.dirname(QUI)
TOPAGE = "/home/claude/fr/dati/topage/CoursEau_FXX.gpkg"
LUNGH_MIN_KM = 20
VISIBILE_MIN = 0.12
MAX_FIUMI = 8

FIUMI_IT = {"Loire": "Loira", "Seine": "Senna", "Rhône": "Rodano", "Saône": "Saona", "Garonne": "Garonna",
            "Dordogne": "Dordogna", "Rhin": "Reno", "Marne": "Marna", "Moselle": "Mosella", "Gironde": "Gironda"}


ESCLUSI = ("Canal ", "Aqueduc ", "Fossé ", "Bief ", "Rigole ", "Dérivation ")


def nome_breve(n):
    n = n.strip()
    for pre in ("Fleuve ", "Rivière ", "Riviere "):
        if n.lower().startswith(pre.lower()):
            n = n[len(pre):]
            break
    for a in ("De l'", "Le ", "La ", "Les ", "L'", "L’"):
        if n.lower().startswith(a.lower()):
            n = n[len(a):]
            break
    n = n[0].upper() + n[1:] if n else n
    return FIUMI_IT.get(n, n)


def main():
    print("lettura BD Topage...")
    df = pyogrio.read_dataframe(TOPAGE, columns=["CdOH", "TopoOH"])
    df = df[df.TopoOH.notna() & (df.TopoOH.str.strip() != "")]
    df["km"] = df.geometry.length / 1000
    df = df[(df.km >= LUNGH_MIN_KM) & ~df.TopoOH.str.strip().str.startswith(ESCLUSI) & ~df.TopoOH.str.contains("Canalisé")].copy()
    print("corsi d'acqua con nome lunghi almeno", LUNGH_MIN_KM, "km:", len(df))
    to84 = Transformer.from_crs("EPSG:2154", "EPSG:4326", always_xy=True).transform
    df["g84"] = [transform(to84, g.simplify(50)) for g in df.geometry]
    sidx = __import__("shapely").STRtree(list(df.g84))
    esito_c = json.load(open(os.path.join(GEO, "comuni-esito.json"), encoding="utf-8"))["esito"]
    rapporto = {}
    for s, e in esito_c.items():
        if not isinstance(e, dict) or "m" not in e:
            continue
        p = os.path.join(GEO, s + ".json")
        d = json.load(open(p, encoding="utf-8"))
        m = e["m"]  # x = m0*lon + m4 ; y = m3*lat + m5
        W, H = [float(v) for v in d["viewBox"].split()[2:]]
        lon0, lon1 = (0 - m[4]) / m[0], (W - m[4]) / m[0]
        lat0, lat1 = (H - m[5]) / m[3], (0 - m[5]) / m[3]
        cornice = box(min(lon0, lon1), min(lat0, lat1), max(lon0, lon1), max(lat0, lat1))
        # il tratto che conta e' quello vicino alle aree disegnate (le AOC o le zone della pagina)
        import re as _re
        from shapely.geometry import Polygon as _P
        poli = []
        for z in d["zone"]:
            for parte in _re.findall(r"M[^M]+", z.get("d", "")):
                n = _re.findall(r"-?\d+(?:\.\d+)?", parte)
                pts = [(float(n[k]), float(n[k + 1])) for k in range(0, len(n) - 1, 2)]
                if len(pts) >= 3:
                    poli.append(_P(pts).buffer(0))
        vicino = unary_union(poli).buffer(0.03 * W)
        cand = []
        for i in sidx.query(cornice):
            r = df.iloc[i]
            g = r.g84.intersection(cornice)
            if g.is_empty:
                continue
            gp = affinity.affine_transform(g, m).simplify(0.6)
            tratti = [gp] if gp.geom_type == "LineString" else [l for l in getattr(gp, "geoms", []) if l.geom_type == "LineString"]
            tratti = [l for l in tratti if l.length > 2]
            vis = sum(l.intersection(vicino).length for l in tratti)
            if vis < VISIBILE_MIN * W:
                continue
            cand.append((r.km, r.TopoOH, tratti, vis))
        # stesso nome (corsi d'acqua omonimi o spezzati): tieni il piu' lungo
        visti = {}
        for c in sorted(cand, key=lambda c: -c[0]):
            visti.setdefault(nome_breve(c[1]), c)
        scelti = sorted(visti.items(), key=lambda kv: -kv[1][0])[:MAX_FIUMI]
        fiumi = []
        for nome, (km, topo, tratti, vis) in scelti:
            dd = "".join("M" + "L".join("%.1f %.1f" % c for c in l.coords) for l in tratti)
            lunga = max(tratti, key=lambda l: l.length)
            pt = lunga.interpolate(0.5, normalized=True)
            a = lunga.interpolate(0.47, normalized=True); b = lunga.interpolate(0.53, normalized=True)
            ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
            if ang > 90: ang -= 180
            if ang < -90: ang += 180
            fiumi.append({"nome": nome, "d": dd, "lx": round(pt.x, 1), "ly": round(pt.y, 1), "ang": round(ang)})
        prima = [f["nome"] for f in d.get("fiumi", [])]
        d["fiumi"] = fiumi
        if "BD Topage" not in d.get("fonti", ""):
            d["fonti"] = d["fonti"].replace("fiumi e laghi Natural Earth (pubblico dominio).",
                                            "corsi d’acqua BD Topage 2025 (Sandre, IGN, OFB, Licence Ouverte); laghi Natural Earth (pubblico dominio).")
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        rapporto[s] = {"prima": prima, "ora": [(n, round(c[0])) for n, c in scelti]}
        print(s, "|", ", ".join("%s %d km" % (n, c[0]) for n, c in scelti))
    json.dump(rapporto, open(os.path.join(GEO, "fiumi-esito.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
