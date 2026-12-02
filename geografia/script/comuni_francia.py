"""Calice e Sapere - Geografia del vino: nomi dei comuni sulle mappe francesi (2/12/2026).

Massimo: «le mappe non sono abbastanza dettagliate» -> ha scelto «Più nomi sulla mappa».
Per ogni pagina francese (tranne la mappa della Francia) aggiunge al JSON l'elenco "comuni":
i comuni dove si producono le AOC della pagina, con il nome ufficiale (communes.geojson, geo.api.gouv.fr)
e la posizione. Sulla mappa compaiono ingrandendo, dopo i nomi delle AOC e senza sovrapporsi.

Comuni di un'AOC:
- con vigne delimitate dall'INAO (delimitazione parcellare): i comuni dove ci sono parcelle dell'AOC;
- senza (es. Champagne): i comuni dell'area geografica nell'elenco ufficiale INAO (communes_aires_ao.csv).
Priorita' del nome: numero di AOC della pagina presenti nel comune (i villaggi dei cru prima).

Posizione: le pagine usano una proiezione lineare (lon, lat) -> (x, y) (geo_francia.Proiezione). I suoi parametri
non sono nel JSON: si ricavano dalle citta' gia' presenti (stesso punto interno del comune, polylabel), con un
controllo dello scarto. Uscita: i JSON delle pagine nella cartella geografia/ (campo "comuni").
"""
import json
import math
import os
import sys

import numpy as np
from shapely.geometry import shape
from shapely.ops import polylabel
from shapely import affinity

QUI = os.path.dirname(os.path.abspath(__file__))
GEO = os.path.dirname(QUI)
sys.path.insert(0, QUI)
import geo_francia as G  # noqa: E402

MAX_COMUNI = 300  # per pagina, in ordine di priorita'
PARC = "/home/claude/fr/dati/parc/2026-11-30_delim-parcellaire-aoc-shp.shp"


def leggi(s):
    with open(os.path.join(GEO, s + ".json"), encoding="utf-8") as f:
        return json.load(f)


def scrivi(s, d):
    with open(os.path.join(GEO, s + ".json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))


CHAMP = json.load(open(os.path.join(QUI, "champagne-comuni.json"), encoding="utf-8"))
COM = {f["properties"]["code"]: (f["properties"]["nom"], shape(f["geometry"]).buffer(0)) for f in G.COMG}


def punto84(g):
    """punto interno del comune come in Proiezione.punto: polylabel nello spazio con lon scalata per cos(lat)."""
    k = math.cos(math.radians(g.centroid.y))
    gs = affinity.scale(g, k, 1, origin=(0, 0))
    q = max(getattr(gs, "geoms", [gs]), key=lambda a: a.area)
    pt = polylabel(q, 0.0003)
    return pt.x / k, pt.y


# comuni per AOC (nome breve)
P = G.pyogrio.read_dataframe(PARC, where="type_denom = 'appellation'", columns=["id_app", "app", "insee"], read_geometry=False)
per_id = P.groupby("id_app")["insee"].apply(set).to_dict()
per_app = P.groupby("app")["insee"].apply(set).to_dict()
C = G.C
col_aire = [c for c in C.columns if "Aire" in c][0]
per_aire = C.groupby(col_aire)["CI"].apply(lambda s: set(str(x).zfill(5) for x in s)).to_dict()

COMUNI_AOC = {}
fonte = {}
for r in G.vini.itertuples():
    nome = G.nome_breve(r.app)
    s = per_id.get(r.id_app) if r.id_app == r.id_app else None
    if not s:
        s = per_app.get(r.app)
    if s:
        fonte[G.slug(nome)] = "parcelle"
    else:
        s = per_aire.get(r.app) or per_aire.get(getattr(r, "denom", r.app)) or set()
        fonte[G.slug(nome)] = "area" if s else "nessuno"
    COMUNI_AOC[G.slug(nome)] = set(s)

FR = leggi("francia")
idx = leggi("indice")
esito = {}
for x in idx:
    s = x["slug"]
    if s == "francia":
        continue
    d = leggi(s)
    if d.get("paese") != "francia":
        continue
    peso = {z["id"]: (1 if z.get("tipo") == "AOC regionale" else 10) for z in d["zone"] if z.get("tipo") != "Zona"}
    if not peso:  # mappa d'insieme di una regione con zone: tutte le AOC della regione (le regionali pesano meno)
        peso = {z["id"]: (1 if z["regione_slug"] == s else 10) for z in FR["zone"] if z["regione_vino"] == s}
    ids = list(peso)
    conta = {}
    mancano = []
    for i in ids:
        cs = COMUNI_AOC.get(i)
        if cs is None:
            mancano.append(i)
            continue
        for c in cs:
            conta[c] = conta.get(c, 0) + peso[i]
    # proiezione dalle citta': x = a + s*K*lon, y = c - s*lat (Proiezione con lat0 ~ centro); omonimi risolti provando
    cand = []
    for c in d["citta"]:
        nomi = {G.norm(c["nome"]), G.norm(c["nome"].replace("Belleville", "Belleville-en-Beaujolais"))}
        lst = []
        for k, f in G.COMI.items():
            if k.split("|")[0] in nomi:
                lon, lat = punto84(shape(f["geometry"]).buffer(0))
                lst.append((lon, lat, c["x"], c["y"]))
        if lst:
            cand.append(lst)
    if len(cand) < 2:
        esito[s] = "meno di due citta"
        continue

    def fit(sel):
        lat0 = sum(p[1] for p in sel) / len(sel)
        K = math.cos(math.radians(lat0))
        # incognite a, c, s: x = a + s*K*lon ; y = c - s*lat
        A = []; b_ = []
        for p in sel:
            A.append([1, 0, K * p[0]]); b_.append(p[2])
            A.append([0, 1, -p[1]]); b_.append(p[3])
        sol = np.linalg.lstsq(np.array(A), np.array(b_), rcond=None)[0]
        a_, c_, s_ = sol
        f = lambda lon, lat: (a_ + s_ * K * lon, c_ - s_ * lat)
        f.m = [s_ * K, 0, 0, -s_, a_, c_]
        res = max(math.hypot(f(p[0], p[1])[0] - p[2], f(p[0], p[1])[1] - p[3]) for p in sel)
        return f, res
    import itertools
    migliore = None
    for combo in itertools.product(*cand):
        if len(cand) > 1 and math.prod(len(l) for l in cand) > 2000:
            break
        f, res = fit(list(combo))
        if migliore is None or res < migliore[1]:
            migliore = (f, res, combo)
    proj, res, sel = migliore
    # solo i comuni il cui punto cade dentro (o vicino) alle aree disegnate sulla pagina
    import re as _re
    from shapely.geometry import Polygon as _P, Point as _Pt
    from shapely.ops import unary_union as _uu
    poli = []
    for z in d["zone"]:
        for parte in _re.findall(r"M[^M]+", z.get("d", "")):
            n = _re.findall(r"-?\d+(?:\.\d+)?", parte)
            pts = [(float(n[i]), float(n[i + 1])) for i in range(0, len(n) - 1, 2)]
            if len(pts) >= 3:
                poli.append(_P(pts).buffer(0))
    disegno = _uu(poli).buffer(1.5) if poli else None
    W, H = [float(v) for v in d["viewBox"].split()[2:]]
    citta = {G.norm(c["nome"]) for c in d["citta"]}
    # Champagne: nelle tavole delle zone vengono prima i comuni della zona (elenco scelto da Massimo, champagne-comuni.json)
    if s.startswith("champagne-"):
        zona = s[len("champagne-"):]
        for code in conta:
            if CHAMP.get(code) == zona:
                conta[code] += 10
    out = []
    for code, n in conta.items():
        if code not in COM:
            continue
        nom, g = COM[code]
        if G.norm(nom) in citta:
            continue
        lon, lat = punto84(g)
        x, y = proj(lon, lat)
        if not (4 <= x <= W - 4 and 4 <= y <= H - 4):
            continue
        if disegno is not None and not disegno.intersects(affinity.affine_transform(g, proj.m)):
            continue
        out.append({"nome": nom, "x": round(x, 1), "y": round(y, 1), "n": n, "a": round(g.area * 1e4, 1)})
    out.sort(key=lambda c: (-c["n"], -c["a"]))
    out = out[:MAX_COMUNI]
    for c in out:
        del c["a"]
    d["comuni"] = out
    scrivi(s, d)
    esito[s] = {"m": [round(v, 6) for v in proj.m], "comuni": len(out), "candidati": len(conta), "scarto_citta": round(res, 2), "citta_usate": len(sel), "aoc_senza_comuni": mancano}
    print(s, esito[s])

with open(os.path.join(GEO, "comuni-esito.json"), "w", encoding="utf-8") as f:
    json.dump({"esito": esito, "fonte_aoc": fonte}, f, ensure_ascii=False, indent=1)
