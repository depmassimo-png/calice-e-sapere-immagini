"""Base delle mappe di Valle d'Aosta, Trentino-Alto Adige, Liguria e Molise (regioni senza DOCG):
contorno, province, capoluoghi, terreno dal modello Copernicus GLO-90, fiumi e laghi Natural Earth.
Stessa proiezione e stesse regole di geo_italia.py; le DOC si aggiungono poi con costruisci_regioni.py."""
import json, math, sys
sys.path.insert(0, '/home/claude/calice-e-sapere-immagini/geografia/script')
from costruisci_regioni import *
from shapely.geometry import shape
from shapely.ops import unary_union, polylabel
import dem

D = '/home/claude/ext/dati/'
OUT = '/home/claude/calice-e-sapere-immagini/geografia/'
REG = {2: ("Valle d'Aosta", "valle-d-aosta", "della Valle d’Aosta", "liguria-valle-d-aosta"),
       4: ("Trentino-Alto Adige", "trentino-alto-adige", "del Trentino-Alto Adige", "trentino-alto-adige"),
       7: ("Liguria", "liguria", "della Liguria", "liguria-valle-d-aosta"),
       14: ("Molise", "molise", "del Molise", "molise-tintilia")}
NORD = {1, 2, 3, 4, 5, 6, 7, 8}
CAPO = {"Valle d'Aosta/Vallée d'Aoste": "Aosta", "Bolzano/Bozen": "Bolzano/Bozen", "Trento": "Trento", "Genova": "Genova",
        "Imperia": "Imperia", "La Spezia": "La Spezia", "Savona": "Savona", "Campobasso": "Campobasso", "Isernia": "Isernia"}
LAGHI = [("Lago Maggiore", 8.65, 45.97), ("Lago di Como", 9.26, 46.0), ("Lago di Garda", 10.67, 45.61), ("Lago d’Iseo", 10.06, 45.73),
         ("Lago di Lugano", 8.98, 45.98), ("Lago Trasimeno", 12.11, 43.15), ("Lago di Bolsena", 11.94, 42.6),
         ("Lago di Bracciano", 12.23, 42.13), ("Lago di Lesina", 15.43, 41.88), ("Lago di Varano", 15.75, 41.88),
         ("Valli di Comacchio", 12.17, 44.62)]
NOMIFIUMI = ["Po", "Adige", "Tevere", "Adda", "Ticino", "Oglio", "Arno", "Piave", "Reno", "Tanaro", "Volturno", "Dora Baltea",
             "Ofanto", "Simeto", "Mincio", "Salto", "Sacco", "Varaita"]
ne = lambda f: json.load(open(D + f + ".geojson"))["features"]
LAKES = ne("ne_10m_lakes") + ne("ne_10m_lakes_europe")
RIVERS = ne("ne_10m_rivers_lake_centerlines") + ne("ne_10m_rivers_europe")
NOTA = json.load(open(OUT + 'basilicata.json'))['nota']
FONTI = json.load(open(OUT + 'basilicata.json'))['fonti']


def titolo(prep):
    for a, b in (("dell’", "L’"), ("della ", "La "), ("delle ", "Le "), ("del ", "Il ")):
        if prep.startswith(a):
            return b + prep[len(a):] + " del vino"


def fiumi_laghi(P, area):
    FI = {}
    for x in RIVERS:
        n = x["properties"].get("name")
        if n not in NOMIFIUMI:
            continue
        g = shape(x["geometry"])
        if g.is_empty:
            continue
        g = g.intersection(area.buffer(0.02))
        if not g.is_empty:
            FI.setdefault(n, []).append(g)
    fiumi = []
    for n, gs in FI.items():
        g = P.p(unary_union(gs)).simplify(0.6)
        tratti = [g] if g.geom_type == "LineString" else [l for l in getattr(g, "geoms", []) if l.geom_type == "LineString"]
        tratti = [l for l in tratti if l.length > 2]
        if not tratti or sum(l.length for l in tratti) < 25:
            continue
        d = "".join("M" + "L".join("%.1f %.1f" % c for c in l.coords) for l in tratti)
        lunga = max(tratti, key=lambda l: l.length)
        pt = lunga.interpolate(0.5, normalized=True)
        a = lunga.interpolate(0.47, normalized=True); b = lunga.interpolate(0.53, normalized=True)
        ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
        if ang > 90: ang -= 180
        if ang < -90: ang += 180
        fiumi.append({"nome": n, "d": d, "lx": round(pt.x, 1), "ly": round(pt.y, 1), "ang": round(ang)})
    laghi = []
    for nome, lx, ly in LAGHI:
        for x in LAKES:
            g = shape(x["geometry"]).buffer(0)
            c = g.centroid
            if abs(c.x - lx) < 0.03 and abs(c.y - ly) < 0.03:
                gi = g.intersection(area.buffer(0.05))
                if gi.is_empty or gi.area < 0.0005:
                    break
                px, py = P.punto(gi)
                laghi.append({"nome": nome, "d": P.path(gi, 0.6, 1.5), "lx": px, "ly": py})
                break
    return fiumi, laghi


def base(code):
    nome, sl, prep, appro = REG[code]
    area = REGF[code]
    P = PR(area, 520.0, (area.bounds[1] + area.bounds[3]) / 2)
    comuni = [c for c in COM if c['reg'] == code]
    prov = {}
    for c in comuni:
        prov.setdefault(c['prov'], []).append(c['g'])
    citta = []
    for pn, cn in CAPO.items():
        m = [c for c in comuni if c['prov'] == pn and c['name'] == cn]
        if m:
            x, y = P.punto(m[0]['g'])
            citta.append({"nome": cn.split("/")[0], "x": x, "y": y})
    fd, quote = dem.fasce(area, 600 if code in NORD else 700)
    alt = {k: P.path(g, 0.9, 1.5) for k, g in fd.items()}
    fiumi, laghi = fiumi_laghi(P, area)
    L = {"regione": nome, "slug": sl, "prep": prep, "titolo": titolo(prep), "viewBox": P.vb(), "contorno": P.path(area, 0.5, 1.5),
         "province": [P.path(unary_union(v), 0.9, 1.5) for v in prov.values()], "citta": citta, "zone": [],
         "altimetria": alt, "fiumi": fiumi, "laghi": laghi, "cime": [],
         "conteggi": {"docg": 0, "doc": 0, "docg_totali": 0, "docg_in_verifica": 0, "docg_non_disegnabili": 0, "docg_approssimate": 0},
         "approfondimento": appro, "max": 8,
         "intro": "Sulla mappa ci sono le DOCG " + prep + " di cui abbiamo controllato i comuni sull’articolo 3 del disciplinare.",
         "nota": NOTA, "fonti": FONTI}
    open(OUT + sl + '.json', 'w').write(json.dumps(L, ensure_ascii=False, separators=(",", ":")))
    return sl, quote, len(citta), [f['nome'] for f in fiumi], [l['nome'] for l in laghi]


if __name__ == '__main__':
    for code in (2, 4, 7, 14):
        print(base(code))
        print(costruisci(code)[:4])
