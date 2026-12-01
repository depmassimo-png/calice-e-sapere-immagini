"""Calice e Sapere - Geografia del vino: dati per la mappa dell'Italia e delle regioni (solo DOCG verificate).

Uso: python3 geo_italia.py  -> scrive out/italia.json e out/<regione>.json (regioni con almeno una DOCG verificata,
Piemonte escluso: ha gia' il suo file in produzione, fatto da geo.py).

Fonti:
- Zone delle DOCG: elenco dei comuni letto nell'art. 3 del disciplinare (verifiche.json; per il Piemonte elenchi_ufficiali.py),
  disegnate come unione dei confini comunali ISTAT (openpolis/geojson-italy, CC BY 4.0). Comuni compresi in parte: disegnati interi.
- Zone altimetriche: classificazione ISTAT dei comuni (copia pubblica 2018): 1-2 montagna, 3-4 collina, 5 pianura.
  Comuni nati da fusioni dopo il 2018: zona piu' frequente tra i comuni confinanti.
- Fiumi e laghi: Natural Earth 1:10m (pubblico dominio), nomi dei laghi corretti a mano.
"""
import json, math, re, sys, csv, unicodedata, os, glob
from shapely.geometry import shape, Point
from shapely.ops import unary_union, polylabel
from shapely import affinity
from shapely.ops import transform as _tr
from pyproj import Transformer

D = "/home/claude/ext/dati/"
OUT = "/home/claude/italia/out/"
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, "/home/claude/lavoro")
sys.path.insert(0, "/home/claude/italia")
from catalogo import CAT
from elenchi_ufficiali import UFFICIALI, DISCIPLINARI

VER = json.load(open("/home/claude/italia/verifiche.json"))

REG = {  # codice ISTAT -> nome sul sito, slug sul sito, preposizione, approfondimento
    1: ("Piemonte", "piemonte", "del Piemonte", "piemonte-regno-del-nebbiolo"),
    2: ("Valle d'Aosta", "valle-d-aosta", "della Valle d’Aosta", "liguria-valle-d-aosta"),
    3: ("Lombardia", "lombardia", "della Lombardia", "lombardia-franciacorta-valtellina"),
    4: ("Trentino-Alto Adige", "trentino-alto-adige", "del Trentino-Alto Adige", "trentino-alto-adige"),
    5: ("Veneto", "veneto", "del Veneto", "veneto-amarone-valpolicella"),
    6: ("Friuli Venezia Giulia", "friuli-venezia-giulia", "del Friuli Venezia Giulia", "friuli-bianchi-orange"),
    7: ("Liguria", "liguria", "della Liguria", "liguria-valle-d-aosta"),
    8: ("Emilia-Romagna", "emilia-romagna", "dell’Emilia-Romagna", "emilia-romagna-lambrusco-albana"),
    9: ("Toscana", "toscana", "della Toscana", "toscana-sangiovese"),
    10: ("Umbria", "umbria", "dell’Umbria", "umbria-sagrantino-orvieto"),
    11: ("Marche", "marche", "delle Marche", "marche-verdicchio"),
    12: ("Lazio", "lazio", "del Lazio", "lazio-frascati-cesanese"),
    13: ("Abruzzo", "abruzzo", "dell’Abruzzo", "abruzzo-montepulciano-cerasuolo"),
    14: ("Molise", "molise", "del Molise", "molise-tintilia"),
    15: ("Campania", "campania", "della Campania", "campania-irpinia"),
    16: ("Puglia", "puglia", "della Puglia", "puglia-primitivo-negroamaro"),
    17: ("Basilicata", "basilicata", "della Basilicata", "basilicata-calabria"),
    18: ("Calabria", "calabria", "della Calabria", "basilicata-calabria"),
    19: ("Sicilia", "sicilia", "della Sicilia", "sicilia-etna-marsala"),
    20: ("Sardegna", "sardegna", "della Sardegna", "sardegna-cannonau-vermentino"),
}

def norm(n):
    n = unicodedata.normalize("NFD", n.lower().replace("’", "'"))
    n = "".join(ch for ch in n if unicodedata.category(ch) != "Mn")
    return re.sub("[^a-z]", "", n)

def slug(s):
    s = unicodedata.normalize("NFD", s.lower().replace("’", "-").replace("'", "-"))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub("[^a-z0-9]+", "-", s).strip("-")

# --- comuni d'Italia ---
COM = []
for f in sorted(glob.glob("/home/claude/ext/comuni/r*.geojson")):
    COM += json.load(open(f))["features"]
for c in COM:
    c["g"] = shape(c["geometry"]).buffer(0)
    c["p"] = c["properties"]
print("comuni", len(COM))

ALT = {}
for x in list(csv.reader(open(D + "territorio2018.csv", encoding="utf-8-sig"), delimiter=";"))[1:]:
    ALT[int(x[0])] = {"1": "montagna", "2": "montagna", "3": "collina", "4": "collina", "5": "pianura"}[x[4]]
ALTN = {}
for x in list(csv.reader(open(D + "territorio2018.csv", encoding="utf-8-sig"), delimiter=";"))[1:]:
    ALTN.setdefault(norm(x[1].split("/")[0]), []).append({"1": "montagna", "2": "montagna", "3": "collina", "4": "collina", "5": "pianura"}[x[4]])
for c in COM:  # codici cambiati dopo il 2018 (es. province sarde): stesso nome
    k = norm(c["p"]["name"].split("/")[0])
    if c["p"]["com_istat_code_num"] not in ALT and len(ALTN.get(k, [])) == 1:
        c["alt"] = ALTN[k][0]
mancano = [c for c in COM if c["p"]["com_istat_code_num"] not in ALT and "alt" not in c]
for c in mancano:  # fusioni dopo il 2018: zona piu' frequente tra i confinanti
    vic = [o.get("alt") or ALT[o["p"]["com_istat_code_num"]] for o in COM if o is not c and (o["p"]["com_istat_code_num"] in ALT or o.get("alt")) and o["g"].distance(c["g"]) < 1e-6]
    c["alt"] = max(set(vic), key=vic.count) if vic else "collina"
for c in COM:
    if not c.get("alt"):
        c["alt"] = ALT.get(c["p"]["com_istat_code_num"])
assert all(c["alt"] for c in COM)
print("fusioni dopo il 2018 (zona dai confinanti):", len(mancano))

REGG = {}
for f in json.load(open(D + "regioni.geojson"))["features"]:
    REGG[f["properties"]["reg_istat_code_num"]] = shape(f["geometry"]).buffer(0)
ITA = unary_union(list(REGG.values()))

laea = Transformer.from_crs("EPSG:4326", "EPSG:3035", always_xy=True).transform

# --- capoluoghi di provincia ---
SPECIALI = {"Barletta-Andria-Trani": "Barletta", "Monza e della Brianza": "Monza", "Pesaro e Urbino": "Pesaro", "Massa-Carrara": "Massa",
            "Verbano-Cusio-Ossola": "Verbania", "Sud Sardegna": "Carbonia", "Forli'-Cesena": "Forlì", "Forlì-Cesena": "Forlì",
            "Bolzano/Bozen": "Bolzano/Bozen", "Valle d'Aosta/Vallée d'Aoste": "Aosta", "Reggio nell'Emilia": "Reggio nell'Emilia",
            "Reggio di Calabria": "Reggio di Calabria"}
CAPO = {}
for c in COM:
    pn = c["p"]["prov_name"]
    want = SPECIALI.get(pn, pn)
    if norm(c["p"]["name"]) == norm(want) or norm(c["p"]["name"].split("/")[0]) == norm(want.split("/")[0]):
        CAPO[pn] = c
CAPOREG = {1: "Torino", 2: "Aosta", 3: "Milano", 4: "Trento", 5: "Venezia", 6: "Trieste", 7: "Genova", 8: "Bologna", 9: "Firenze",
           10: "Perugia", 11: "Ancona", 12: "Roma", 13: "L'Aquila", 14: "Campobasso", 15: "Napoli", 16: "Bari", 17: "Potenza",
           18: "Catanzaro", 19: "Palermo", 20: "Cagliari"}

LAGHI = [("Lago Maggiore", 8.65, 45.97), ("Lago di Como", 9.26, 46.0), ("Lago di Garda", 10.67, 45.61), ("Lago d’Iseo", 10.06, 45.73),
         ("Lago di Lugano", 8.98, 45.98), ("Lago Trasimeno", 12.11, 43.15), ("Lago di Bolsena", 11.94, 42.6),
         ("Lago di Bracciano", 12.23, 42.13), ("Lago di Lesina", 15.43, 41.88), ("Lago di Varano", 15.75, 41.88),
         ("Valli di Comacchio", 12.17, 44.62)]
NOMIFIUMI = ["Po", "Adige", "Tevere", "Adda", "Ticino", "Oglio", "Arno", "Piave", "Reno", "Tanaro", "Volturno", "Dora Baltea",
             "Ofanto", "Simeto", "Mincio", "Salto", "Sacco", "Varaita"]

def ne(f):
    return json.load(open(D + f + ".geojson"))["features"]
LAKES = ne("ne_10m_lakes") + ne("ne_10m_lakes_europe")
RIVERS = ne("ne_10m_rivers_lake_centerlines") + ne("ne_10m_rivers_europe")


class Proiezione:
    def __init__(self, area, W, lat0):
        self.minx, self.miny, self.maxx, self.maxy = area.bounds
        self.K = math.cos(math.radians(lat0))
        self.s = W / ((self.maxx - self.minx) * self.K)
        self.W = W
        self.H = (self.maxy - self.miny) * self.s
        self.PAD = 8

    def p(self, g):
        g = affinity.translate(g, -self.minx, -self.maxy)
        g = affinity.scale(g, self.K * self.s, -self.s, origin=(0, 0))
        return affinity.translate(g, self.PAD, self.PAD)

    def vb(self):
        return "0 0 %d %d" % (round(self.W + 2 * self.PAD), round(self.H + 2 * self.PAD))

    def path(self, g, tol=0.9, dec=0, minarea=1.5):
        g = self.p(g).simplify(tol, preserve_topology=True)
        parti = []
        polys = [g] if g.geom_type == "Polygon" else list(getattr(g, "geoms", []))
        fmt = "%d %d" if dec == 0 else "%.1f %.1f"
        for q in polys:
            if q.geom_type != "Polygon" or q.area < minarea:
                continue
            for anello in [q.exterior] + list(q.interiors):
                pts = list(anello.coords)[:-1]
                if len(pts) < 3:
                    continue
                parti.append("M" + "L".join(fmt % ((round(x), round(y)) if dec == 0 else (x, y)) for x, y in pts) + "Z")
        return "".join(parti)

    def punto(self, g):
        gp = self.p(g)
        q = max(getattr(gp, "geoms", [gp]), key=lambda a: a.area)
        pt = polylabel(q, 0.3)
        return round(pt.x, 1), round(pt.y, 1)


def punti_gemelli(PR, elementi):
    """Zone con gli stessi comuni (es. Soave Superiore e Recioto di Soave): etichette in fasce diverse,
    altrimenti si sovrappongono e la mappa ne nasconde una."""
    from shapely.geometry import box
    gruppi = {}
    for chiave, g, z in elementi:
        gruppi.setdefault(chiave, []).append((g, z))
    for lst in gruppi.values():
        if len(lst) < 2:
            continue
        gp = PR.p(lst[0][0])
        x0, y0, x1, y1 = gp.bounds
        k = len(lst)
        for i, (g, z) in enumerate(lst):
            fascia = gp.intersection(box(x0, y0 + (y1 - y0) * i / k, x1, y0 + (y1 - y0) * (i + 1) / k))
            q = max(getattr(fascia, "geoms", [fascia]), key=lambda a: a.area)
            pt = polylabel(q, 0.3)
            z["lx"], z["ly"] = round(pt.x, 1), round(pt.y, 1)


def territorio(PR, area, comuni, tol, dec):
    fasce = {"montagna": [], "collina": [], "pianura": []}
    for c in comuni:
        fasce[c["alt"]].append(c["g"])
    alt = {k: PR.path(unary_union(v).buffer(0.0008).buffer(-0.0008), tol, dec) for k, v in fasce.items() if v}
    fiumi = []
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
    for n, gs in FI.items():
        g = PR.p(unary_union(gs)).simplify(0.6)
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
                px, py = PR.punto(gi)
                laghi.append({"nome": nome, "d": PR.path(gi, 0.6, dec), "lx": px, "ly": py})
                break
    return alt, fiumi, laghi


def zone_docg(nome_reg, regcode):
    """DOCG verificate della regione: [(nome, comuni, fonte)]"""
    out = []
    for nome in CAT.get(nome_reg, []):
        v = VER.get(nome)
        if not v or v.get("esito") not in ("ok", "approssimata"):
            continue
        out.append((nome, v["comuni"], v.get("parziali", []), v["fonte"], v.get("nota")))
    return out


def non_disegnabili(nomi):
    return [n for n in nomi if VER.get(n, {}).get("esito") == "non disegnabile"]


def approssimate(nomi):
    return [n for n in nomi if VER.get(n, {}).get("esito") == "approssimata"]


def frase_appr(ap):
    if not ap:
        return ""
    if len(ap) == 1:
        return " La zona della DOCG " + ap[0] + " è disegnata in modo approssimato, con il bordo tratteggiato: il disciplinare la descrive con una linea di confine (strade, fiumi, quote) e la mappa colora per intero i comuni che tocca."
    return " Le zone delle DOCG " + ", ".join(ap[:-1]) + " e " + ap[-1] + " sono disegnate in modo approssimato, con il bordo tratteggiato: il disciplinare le descrive con una linea di confine (strade, fiumi, quote) e la mappa colora per intero i comuni che toccano."


def frase_nd(nd):
    if not nd:
        return ""
    if len(nd) == 1:
        return " " + nd[0] + " non è sulla mappa: il disciplinare descrive la zona con una linea di confine (strade, fiumi, quote), non con un elenco di comuni."
    return " " + ", ".join(nd[:-1]) + " e " + nd[-1] + " non sono sulla mappa: il disciplinare descrive la zona con una linea di confine (strade, fiumi, quote), non con un elenco di comuni."


ALIAS = {"camo": "santostefanobelbo", "lumonferrato": "luecuccaromonferrato", "cuccaromonferrato": "luecuccaromonferrato",
         "castagnolelanze": "castagnoledellelanze", "acqui": "acquiterme", "calliano": "callianomonferrato", "casorzo": "casorzomonferrato",
         "grana": "granamonferrato", "montemagno": "montemagnomonferrato", "moransengo": "moransengotonengo", "tonengo": "moransengotonengo",
         "murisengo": "murisengomonferrato",
         # Veneto: nomi del disciplinare -> nome ISTAT attuale
         "crespanodelgrappa": "pievedelgrappa", "padernodelgrappa": "pievedelgrappa",
         "caeranosmarco": "caeranodisanmarco", "szenonedegliezzelini": "sanzenonedegliezzelini",
         "santostinodilivenza": "sanstinodilivenza",
         # Oltrepo: comuni fusi nel 2019 in Colli Verdi
         "canevino": "colliverdi", "ruino": "colliverdi"}


def geometria(comuni_nomi, regcode):
    idx, tutti = {}, {}
    for c in COM:
        tutti.setdefault(norm(c["p"]["name"]), c)
        if regcode is None or c["p"]["reg_istat_code_num"] == regcode:
            idx.setdefault(norm(c["p"]["name"]), c)
    gs, presi, manca, visti = [], [], [], set()
    for n in comuni_nomi:
        k = ALIAS.get(norm(n), norm(n))
        if k in visti:
            continue
        visti.add(k)
        c = idx.get(k)
        if not c and k in tutti:  # DOCG interregionali (es. Lison): segnalato
            c = tutti[k]
            print("  fuori regione:", n, "->", c["p"]["name"], c["p"]["reg_istat_code_num"])
        if not c:
            manca.append(n)
            continue
        gs.append(c["g"]); presi.append(c)
    if manca:
        raise SystemExit("COMUNI NON TROVATI: %s" % manca)
    return unary_union(gs), presi


def titolo(prep):
    if prep.startswith("dell’"):
        return "L’" + prep[5:] + " del vino"
    if prep.startswith("della "):
        return "La " + prep[6:] + " del vino"
    if prep.startswith("delle "):
        return "Le " + prep[6:] + " del vino"
    if prep.startswith("del "):
        return "Il " + prep[4:] + " del vino"
    return "L’Italia del vino"


# Regioni con il terreno dal modello Copernicus (file in /home/claude/dem) invece che dalle zone ISTAT dei comuni.
DEM_REGIONI = set(range(1, 21))
NORD = {1, 2, 3, 4, 5, 6, 7, 8}  # ISTAT: montagna da 600 m al Nord, da 700 m al Centro-Sud
NOTA_DEM = ("Pianura, collina e montagna vengono dal modello del terreno (altitudine ogni 90 metri), non dai comuni: "
            "montagna sopra i 600 metri al Nord e i 700 al Centro-Sud (le soglie dell’ISTAT), pianura dove nel raggio di un chilometro il dislivello resta sotto i 60 metri, collina il resto.")
FONTE_DEM = ("modello del terreno Copernicus GLO-90 (© DLR e.V. 2010-2014 e © Airbus Defence and Space GmbH 2014-2018, "
             "fornito nell’ambito di Copernicus da Unione europea ed ESA)")


def regione(code):
    nome, sl, prep, appro = REG[code]
    area = REGG[code]
    comuni = [c for c in COM if c["p"]["reg_istat_code_num"] == code]
    lat0 = (area.bounds[1] + area.bounds[3]) / 2
    PR = Proiezione(area, 520.0, lat0)
    zone, gem = [], []
    for zn, cn, parz, fonte, nota in zone_docg(nome, code):
        g, presi = geometria(cn, code)
        lx, ly = PR.punto(g)
        zone.append({"id": slug(zn), "nome": zn, "tipo": "DOCG", "ancora": slug(zn), "province": sorted({c["p"]["prov_name"] for c in presi}),
                     "n_comuni": len(presi), "disciplinare": None, "fonte": fonte, "nota": nota, "appr": VER.get(zn, {}).get("esito") == "approssimata", "lx": lx, "ly": ly,
                     "ar": round(PR.p(g).area), "ha": VER.get(zn, {}).get("ha") or int(round(_tr(laea, g).area / 10000, -2)), "d": PR.path(g, 0.9, 0, 0.3)})
        gem.append((frozenset(c["p"]["name"] for c in presi), g, zone[-1]))
    punti_gemelli(PR, gem)
    prov = {}
    for c in comuni:
        prov.setdefault(c["p"]["prov_name"], []).append(c["g"])
    alt, fiumi, laghi = territorio(PR, area, comuni, 0.9, 0)
    terreno_dem = code in DEM_REGIONI
    if terreno_dem:
        import dem
        fdem, quote = dem.fasce(area, 600 if code in NORD else 700)
        alt = {k: PR.path(g, 0.9, 0) for k, g in fdem.items()}
        print("terreno dal DEM", nome, quote)
    citta = []
    for pn, c in CAPO.items():
        if c["p"]["reg_istat_code_num"] == code:
            x, y = PR.punto(c["g"])
            citta.append({"nome": c["p"]["name"].split("/")[0], "x": x, "y": y})
    tot = len(CAT.get(nome, []))
    nd = non_disegnabili(CAT.get(nome, []))
    attesa = tot - len(zone) - len(nd)
    zone.sort(key=lambda z: z["nome"].lower())
    return {
        "regione": nome, "slug": sl, "prep": prep, "titolo": titolo(prep), "viewBox": PR.vb(), "contorno": PR.path(area, 0.5),
        "province": [PR.path(unary_union(v), 0.9) for v in prov.values()], "citta": citta, "zone": zone,
        "altimetria": alt, "fiumi": fiumi, "laghi": laghi, "cime": [],
        "conteggi": {"docg": len(zone), "doc": 0, "docg_totali": tot, "docg_in_verifica": attesa, "docg_non_disegnabili": len(nd), "docg_approssimate": len(approssimate(CAT.get(nome, [])))},
        "approfondimento": appro, "max": 8,
        "intro": "Sulla mappa ci sono le DOCG " + prep + " di cui abbiamo controllato i comuni sull’articolo 3 del disciplinare" +
                 ("" if attesa == 0 else "; " + ("l’altra arriverà" if attesa == 1 else "le altre " + str(attesa) + " arriveranno") + " dopo la verifica") + "." + frase_nd(nd) + frase_appr(approssimate(CAT.get(nome, []))) + " Le DOC si aggiungeranno più avanti.",
        "nota": "Le zone sono disegnate per comuni interi: dove il disciplinare comprende solo una parte di un comune, la mappa include tutto il comune. Le linee tratteggiate sono i confini delle province. " + (NOTA_DEM if terreno_dem else "Pianura, collina e montagna seguono la classificazione ISTAT dei comuni."),
        "fonti": "elenchi dei comuni nei disciplinari di produzione (art. 3); confini di comuni e province ISTAT (openpolis/geojson-italy, CC BY 4.0); " + (FONTE_DEM if terreno_dem else "zone altimetriche dei comuni ISTAT") + "; fiumi e laghi Natural Earth (pubblico dominio).",
    }


def italia(piemonte):
    PR = Proiezione(ITA, 620.0, 42.0)
    zone = []
    for code, (nome, sl, prep, appro) in REG.items():
        if code == 1:
            for nm in CAT["Piemonte"]:
                if nm in UFFICIALI:
                    nomi = [x.strip() for x in UFFICIALI[nm]["comuni"].replace("\n", " ").split(",") if x.strip()]
                    fonte, nota = "disciplinare (Regione Piemonte)", None
                elif VER.get(nm, {}).get("esito") == "ok":
                    nomi, fonte, nota = VER[nm]["comuni"], VER[nm]["fonte"], VER[nm].get("nota")
                else:
                    continue
                g, presi = geometria(nomi, 1)
                zone.append((nm, sl, g, presi, fonte, nota))
            continue
        for zn, cn, parz, fonte, nota in zone_docg(nome, code):
            if any(z[0] == zn for z in zone):  # DOCG interregionale gia' inserita (Lison)
                continue
            g, presi = geometria(cn, code)
            zone.append((zn, sl, g, presi, fonte, nota))
    global ANTE
    ANTE = (PR, unary_union([z[2] for z in zone]))
    Z, gem = [], []
    for zn, sl, g, presi, fonte, nota in zone:
        lx, ly = PR.punto(g)
        Z.append({"id": slug(zn), "nome": zn, "tipo": "DOCG", "ancora": slug(zn), "regione_slug": sl,
                  "province": sorted({c["p"]["prov_name"] for c in presi}), "n_comuni": len(presi), "disciplinare": None, "fonte": fonte, "nota": nota, "appr": VER.get(zn, {}).get("esito") == "approssimata",
                  "lx": lx, "ly": ly, "ar": round(PR.p(g).area, 1), "ha": VER.get(zn, {}).get("ha") or int(round(_tr(laea, g).area / 10000, -2)),
                  "d": PR.path(g, 0.15, 1, 0.01)})
        gem.append((frozenset(c["p"]["name"] for c in presi), g, Z[-1]))
    punti_gemelli(PR, gem)
    alt, fiumi, laghi = territorio(PR, ITA, COM, 0.6, 0)
    import dem
    tutte = {"montagna": [], "collina": [], "pianura": []}
    for code in sorted(REGG):
        fd, _ = dem.fasce(REGG[code], 600 if code in NORD else 700, 3)
        for k, g in fd.items():
            tutte[k].append(g)
    alt = {k: PR.path(unary_union(v), 0.6, 0) for k, v in tutte.items() if v}
    citta = []
    for code, cn in CAPOREG.items():
        for c in COM:
            if c["p"]["reg_istat_code_num"] == code and norm(c["p"]["name"].split("/")[0]) == norm(cn):
                x, y = PR.punto(c["g"])
                citta.append({"nome": cn, "x": x, "y": y})
                break
    tot = sum(len(v) for v in CAT.values()) - 1  # Lison compare in due regioni
    nd = non_disegnabili([n for v in CAT.values() for n in v])
    attesa = tot - len(Z) - len(nd)
    Z.sort(key=lambda z: z["nome"].lower())
    return {
        "regione": "Italia", "slug": "italia", "prep": "d’Italia", "titolo": "L’Italia del vino", "soglia": 2.5, "acqua": 3, "viewBox": PR.vb(), "contorno": PR.path(ITA, 0.5),
        "province": [PR.path(g, 0.6) for g in REGG.values()], "citta": citta, "zone": Z,
        "altimetria": alt, "fiumi": fiumi, "laghi": laghi, "cime": [],
        "conteggi": {"docg": len(Z), "doc": 0, "docg_totali": tot, "docg_in_verifica": attesa, "docg_non_disegnabili": len(nd), "docg_approssimate": len(approssimate([n for v in CAT.values() for n in v]))},
        "approfondimento": None, "max": 24,
        "regioni": [{"nome": REG[c][0], "slug": REG[c][1]} for c in sorted(REG)],
        "intro": "Le DOCG italiane di cui abbiamo controllato i comuni sull’articolo 3 del disciplinare: " + str(len(Z)) + " su " + str(tot) +
                 "." + frase_nd(nd) + frase_appr(approssimate([n for v in CAT.values() for n in v])) + ("" if attesa == 0 else " Le altre " + str(attesa) + " compariranno man mano che la verifica va avanti.") +
                 " Le DOC si aggiungeranno più avanti. Ingrandisci una zona o scegli una regione per vederla da vicino.",
        "nota": "Le zone sono disegnate per comuni interi: dove il disciplinare comprende solo una parte di un comune, la mappa include tutto il comune. Le linee sottili sono i confini delle regioni. " + NOTA_DEM,
        "fonti": "elenchi dei comuni nei disciplinari di produzione (art. 3); confini di comuni e regioni ISTAT (openpolis/geojson-italy, CC BY 4.0); " + FONTE_DEM + "; fiumi e laghi Natural Earth (pubblico dominio).",
    }


if __name__ == "__main__":
    fatte = []
    for code in REG:
        if code == 1:
            continue
        if not zone_docg(REG[code][0], code):
            continue
        d = regione(code)
        s = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
        assert "\\" not in s
        open(OUT + d["slug"] + ".json", "w").write(s)
        fatte.append((d["slug"], len(d["zone"]), len(s)))
    d = italia(None)
    s = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    assert "\\" not in s
    open(OUT + "italia.json", "w").write(s)
    # anteprima leggera per la pagina /italia: contorno, regioni e zone DOCG unite
    PR, U = ANTE
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='" + PR.vb() + "' role='img' aria-label='Le zone delle DOCG italiane'>"
           "<path d='" + PR.path(ITA, 1.2, 0, 2) + "' fill='#f3ede4' stroke='#8a7a68' stroke-width='1'/>"
           + "".join("<path d='" + PR.path(g, 1.5, 0, 2) + "' fill='none' stroke='#b9ab99' stroke-width='.6'/>" for g in REGG.values())
           + "<path d='" + PR.path(U, 0.8, 0, 0.5) + "' fill='#c41e3a' fill-opacity='.55' stroke='#c41e3a' stroke-width='.5'/></svg>")
    assert chr(92) not in svg
    open(OUT + "anteprima.svg", "w").write(svg)
    print("anteprima byte", len(svg))
    print("regioni", fatte)
    print("italia zone", len(d["zone"]), "byte", len(s))
