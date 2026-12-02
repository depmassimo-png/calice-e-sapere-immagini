"""Calice e Sapere - Geografia del vino: dati per la sezione Francia della pagina /mondo (2/12/2026).

Massimo ha chiesto di replicare la navigazione della sezione Italia (/italia):
mappa generale con le regioni cliccabili, sotto le schede delle regioni, e nella pagina della regione i vini prodotti.
Scelte di Massimo (2/12, 07:40): sezione dentro /mondo; Lorena, Savoia e Bugey, Charente con scheda senza testi;
nella pagina della regione l'elenco delle AOC, divise per zona; nessun filtro.

Da francia.json e dalle pagine delle regioni ricava:
- la sagoma di ogni regione del vino: unione delle aree delle sue AOC (le stesse disegnate sulla mappa della Francia),
  semplificata per la pagina /mondo;
- l'elenco delle AOC di ogni regione, diviso per zona (regioni con zone) con il collegamento alla tavola che la mostra.
Le AOC che coprono piu' zone (regionali) rimandano alla mappa della Francia, dove sono disegnate.
Uscita: geografia/sezione-francia.json.
"""
import json
import os
import re
import unicodedata

from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely.validation import make_valid

QUI = os.path.dirname(os.path.abspath(__file__))
GEO = os.path.dirname(QUI)


def leggi(slug):
    with open(os.path.join(GEO, slug + ".json"), encoding="utf-8") as f:
        return json.load(f)


def geom(p):
    poli = []
    for s in re.findall(r"M[^M]+", p):
        n = re.findall(r"-?\d+(?:\.\d+)?", s)
        pts = [(float(n[i]), float(n[i + 1])) for i in range(0, len(n) - 1, 2)]
        if len(pts) >= 3:
            poli.append(make_valid(Polygon(pts)).buffer(0))
    return unary_union(poli)


def percorso(g):
    parti = []
    polys = [g] if isinstance(g, Polygon) else [x for x in getattr(g, "geoms", []) if isinstance(x, Polygon)]
    for p in polys:
        for anello in [p.exterior] + list(p.interiors):
            c = list(anello.coords)[:-1]
            pts = []
            for x, y in c:
                q = (round(x, 1), round(y, 1))
                if not pts or pts[-1] != q:
                    pts.append(q)
            if len(pts) >= 3:
                parti.append("M" + "L".join("%g %g" % q for q in pts) + "Z")
    return "".join(parti)


def chiave(s):
    t = unicodedata.normalize("NFD", s)
    return "".join(c for c in t if unicodedata.category(c) != "Mn").lower()


def main():
    fr = leggi("francia")
    indice = {x["slug"] for x in leggi("indice")}
    regioni = fr["regioni"]
    out = {"viewBox": fr["viewBox"], "contorno": fr["contorno"], "regioni": [], "fonte": "francia.json (aree delle AOC INAO)"}
    for r in regioni:
        rs = r["slug"]
        aoc = [z for z in fr["zone"] if z["regione_vino"] == rs]
        g = unary_union([geom(z["d"]) for z in aoc])
        g = g.buffer(0.4).buffer(-0.4).simplify(0.35, preserve_topology=True)
        if isinstance(g, MultiPolygon):
            g = MultiPolygon([p for p in g.geoms if p.area > 0.3])
        x0, y0, x1, y1 = g.bounds
        d_reg = leggi(rs)
        zonata = any(s.startswith(rs + "-") and s in indice for s in {z["regione_slug"] for z in aoc})
        # gruppi: per le regioni con zone, una lista per zona nell'ordine della mappa d'insieme
        gruppi = []
        if zonata:
            for zz in d_reg["zone"]:
                tav = rs + "-" + zz["id"]
                ids = {z["id"] for z in leggi(tav)["zone"]} if tav in indice else set()
                voci = [z for z in aoc if z["regione_slug"] == tav]
                if voci:
                    gruppi.append({"titolo": zz["nome"], "href": "/geografia-del-vino/" + tav,
                                   "voci": [{"nome": z["nome"], "href": "/geografia-del-vino/" + tav + ("#" + z["id"] if z["id"] in ids else "")}
                                            for z in sorted(voci, key=lambda z: chiave(z["nome"]))]})
            reg = [z for z in aoc if z["regione_slug"] == rs]
            if reg:
                gruppi.append({"titolo": "Su più zone", "href": None, "regionali": True,
                               "voci": [{"nome": z["nome"], "href": "/geografia-del-vino/francia#" + z["id"]} for z in sorted(reg, key=lambda z: chiave(z["nome"]))]})
        else:
            ids = {z["id"] for z in d_reg["zone"]}
            gruppi.append({"titolo": None, "href": None,
                           "voci": [{"nome": z["nome"], "href": ("#" + z["id"]) if z["id"] in ids else "/geografia-del-vino/francia#" + z["id"]}
                                    for z in sorted(aoc, key=lambda z: chiave(z["nome"]))]})
        assert sum(len(x["voci"]) for x in gruppi) == len(aoc), rs
        out["regioni"].append({
            "slug": rs, "nome": r["nome"], "prep": d_reg.get("prep"), "n_aoc": len(aoc),
            "d": percorso(g), "area": round(g.area, 1), "cy": round(g.centroid.y, 1),
            "box": [round(x0, 1), round(y0, 1), round(x1 - x0, 1), round(y1 - y0, 1)],
            "zonata": zonata, "approfondimento": d_reg.get("approfondimento"), "gruppi": gruppi,
        })
    with open(os.path.join(GEO, "sezione-francia.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("regioni", len(out["regioni"]), "aoc", sum(r["n_aoc"] for r in out["regioni"]),
          "byte", os.path.getsize(os.path.join(GEO, "sezione-francia.json")))
    for r in sorted(out["regioni"], key=lambda r: r["cy"]):
        print(r["slug"], r["n_aoc"], r["cy"], r["area"], len(r["d"]), [ (g["titolo"], len(g["voci"])) for g in r["gruppi"]])


if __name__ == "__main__":
    main()
