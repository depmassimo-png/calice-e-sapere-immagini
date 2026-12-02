"""Calice e Sapere - Geografia del vino: dati per la mappa della Francia (tutte le AOC) e della Borgogna.

Uso: python3 geo_francia.py  -> scrive out/francia.json, out/borgogna.json e out/verifiche-francia.json

Fonti (file scaricati il 1/12/2026 in /home/claude/fr/dati):
- Elenco delle AOC: registro UE eAmbrosia (vini, Francia, DOP), confrontato con i dati INAO.
- Zone sulla mappa della Francia: aree geografiche INAO (2026-11-30-delim-aire-geographique-shp.zip, data.gouv.fr,
  Licence Ouverte 2.0), cioe' i comuni indicati nei cahiers des charges.
- Zone sulla mappa della Borgogna: delimitazione parcellare INAO (2026-11-30-delim-parcellaire-aoc-shp.zip),
  cioe' le vigne che hanno diritto all'AOC; se una AOC non e' nel file parcellare si usa l'area geografica.
- Numero di comuni: elenco INAO "Communes_Aires_AO" (2025-10-09).
- Dipartimenti e comuni: france-geojson (Gregoire David, dati IGN/INSEE, Licence Ouverte).
- Terreno: Copernicus GLO-90 (vedi dem.py). Fiumi e laghi: Natural Earth (pubblico dominio).
"""
import json, math, os, re, sys, unicodedata
import pyogrio, pandas as pd
from shapely.geometry import shape, box
from shapely.ops import unary_union, polylabel
from shapely import affinity
from pyproj import Transformer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
D = "/home/claude/fr/dati/"
OUT = "/home/claude/fr/out/"
os.makedirs(OUT, exist_ok=True)
to84 = Transformer.from_crs("EPSG:2154", "EPSG:4326", always_xy=True).transform
from shapely.ops import transform as _tr


def norm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("’", "'"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.split(" / ")[0].split(" ou ")[0]
    return re.sub("[^a-z]", "", s)


def slug(s):
    s = unicodedata.normalize("NFD", s.lower().replace("’", "-").replace("'", "-"))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub("[^a-z0-9]+", "-", s).strip("-")


def nome_breve(n):
    """'Hermitage ou Ermitage ou ...' -> 'Hermitage'; 'Côte de Nuits-Villages ou Vins fins...' -> primo nome."""
    return n.split(" ou ")[0].strip()


# ---------------------------------------------------------------- elenco ufficiale
E = json.load(open(D + "eambrosia.json"))
EU = {}
for e in E:
    EU.setdefault(norm(e["n"]), e)

A = pyogrio.read_dataframe(D + "aire/2026-11-30_delim-aire-geographique-shp.shp")
cat = A.categorie.fillna("")
vini = A[(cat.str.contains(r"\bVin\b", regex=True) & A.signe.isin(["AOC", "AOP"]) & (A.type_denom == "appellation"))
         | (A.denom == "Saint-Sardos")].copy()
vini["app"] = vini["app"].fillna(vini["denom"])
vini = vini.drop_duplicates("app")
ESCLUSE = {"Graves supérieures": "registrazione UE cancellata il 9 novembre 2026 (eAmbrosia PDO-FR-A1014)"}
vini = vini[~vini.app.isin(ESCLUSE)]
# Blaye: nel file delle aree manca come AOC; ha gli stessi 41 comuni di "Côtes de Bordeaux Blaye" (elenco INAO dei comuni)
blaye = A[A.denom == "Côtes de Bordeaux Blaye"].iloc[[0]].copy()
blaye["app"] = "Blaye"; blaye["denom"] = "Blaye"; blaye["dt"] = "Bordeaux"
vini = pd.concat([vini, blaye])
print("AOC sulla mappa:", len(vini))

C = pd.read_csv(D + "communes_aires_ao.csv", sep=";", encoding="latin-1")
NCOM = {}
for n, g in C.groupby("Aire géographique"):
    NCOM[norm(n)] = g.CI.nunique()

# ---------------------------------------------------------------- regioni del vino
REGIONI = [  # slug, nome, approfondimento
    ("alsazia", "Alsazia", "alsazia-bianchi-aromatici"), ("lorena", "Lorena", None), ("champagne", "Champagne", "champagne-in-dettaglio"),
    ("borgogna", "Borgogna", "borgogna-climat"), ("beaujolais", "Beaujolais", "beaujolais-gamay-cru-nouveau"), ("jura", "Jura", "jura-vin-jaune-savagnin"),
    ("savoia-e-bugey", "Savoia e Bugey", "savoia-bugey-vini-alpini"), ("loira", "Loira", "loira-giardino-di-francia"), ("rodano", "Valle del Rodano", "valle-del-rodano"),
    ("provenza", "Provenza", "provenza-rose-bandol-cassis"), ("corsica", "Corsica", "corsica-patrimonio-ajaccio"), ("languedoc-roussillon", "Languedoc-Roussillon", "languedoc-roussillon-vins-doux-naturels"),
    ("sud-ovest", "Sud-Ovest", "sud-ovest-cahors-madiran-jurancon"), ("bordeaux", "Bordeaux", "bordeaux-rive-gauche-rive-droite"), ("charente", "Charente", None)]
RN = {r[0]: r for r in REGIONI}
DT = {"Colmar": "alsazia", "Epernay": "champagne", "Dijon": "borgogna", "Mâcon": "borgogna", "Angers": "loira", "Tours": "loira",
      "Avignon": "rodano", "Valence": "rodano", "La Valette du Var": "provenza", "Corse": "corsica", "Montpellier": "languedoc-roussillon",
      "Narbonne": "languedoc-roussillon", "Gaillac": "sud-ovest", "Pau": "sud-ovest", "Bordeaux": "bordeaux", "Cognac": "charente"}
ECC = {}
for n in ["Côtes de Toul", "Moselle"]: ECC[n] = "lorena"
for n in ["Arbois", "Château-Chalon", "Côtes du Jura", "Crémant du Jura", "L'Etoile", "Macvin du Jura"]: ECC[n] = "jura"
for n in ["Beaujolais", "Brouilly", "Chiroubles", "Chénas", "Côte de Brouilly", "Fleurie", "Juliénas", "Morgon", "Moulin-à-Vent",
          "Régnié", "Saint-Amour", "Coteaux du Lyonnais"]: ECC[n] = "beaujolais"
for n in ["Roussette de Savoie", "Seyssel", "Vin de Savoie ou Savoie", "Bugey", "Roussette du Bugey"]: ECC[n] = "savoia-e-bugey"
for n in ["Bergerac", "Côtes de Bergerac", "Côtes de Montravel", "Haut-Montravel", "Montravel", "Monbazillac", "Pécharmant", "Rosette",
          "Saussignac", "Buzet", "Côtes de Duras", "Côtes du Marmandais", "Corrèze", "Floc de Gascogne", "Saint-Sardos"]: ECC[n] = "sud-ovest"


def regione_di(r):
    return ECC.get(r.app) or DT[r.dt]


vini["reg"] = [regione_di(r) for r in vini.itertuples()]

# Borgogna: livelli (articolo /approfondimenti/borgogna-climat, dati BIVB: 7 regionali, 44 comunali, 33 grands crus)
REGIONALI_B = {"Bourgogne", "Bourgogne aligoté", "Bourgogne Passe-tout-grains", "Bourgogne mousseux", "Crémant de Bourgogne", "Mâcon",
               "Coteaux Bourguignons ou Bourgogne grand ordinaire ou Bourgogne ordinaire"}
GRANDI_B = {"Chablis Grand Cru", "Chambertin", "Chambertin-Clos de Bèze", "Chapelle-Chambertin", "Charmes-Chambertin", "Griotte-Chambertin",
            "Latricières-Chambertin", "Mazis-Chambertin", "Mazoyères-Chambertin", "Ruchottes-Chambertin", "Clos de la Roche", "Clos Saint-Denis",
            "Clos de Tart", "Clos des Lambrays", "Bonnes-Mares", "Musigny", "Clos de Vougeot ou Clos Vougeot", "Echezeaux", "Grands-Echezeaux",
            "Romanée-Conti", "La Romanée", "La Tâche", "Richebourg", "Romanée-Saint-Vivant", "La Grande Rue", "Corton", "Corton-Charlemagne",
            "Charlemagne", "Montrachet", "Chevalier-Montrachet", "Bâtard-Montrachet", "Bienvenues-Bâtard-Montrachet", "Criots-Bâtard-Montrachet"}


def livello_b(n):
    return "Grand cru" if n in GRANDI_B else ("AOC regionale" if n in REGIONALI_B else "AOC comunale")


# ---------------------------------------------------------------- geometrie di base
REG = json.load(open(D + "regions.geojson"))["features"]
DEP = json.load(open(D + "departements.geojson"))["features"]
for f in REG + DEP:
    f["g"] = shape(f["geometry"]).buffer(0)
FRA = unary_union([f["g"] for f in REG])
COMG = json.load(open(D + "communes.geojson"))["features"]
COMI = {}
for f in COMG:
    COMI.setdefault(norm(f["properties"]["nom"]) + "|" + f["properties"]["code"][:2], f)
laea = Transformer.from_crs("EPSG:4326", "EPSG:3035", always_xy=True).transform


def geom84(g, tol=60):
    return _tr(to84, g.simplify(tol)).buffer(0)


def ne(f):
    return json.load(open(D + f + ".geojson"))["features"]


LAKES = ne("ne_10m_lakes") + ne("ne_10m_lakes_europe")
RIVERS = ne("ne_10m_rivers_lake_centerlines") + ne("ne_10m_rivers_europe")
FIUMI_IT = {"Loire": "Loira", "Seine": "Senna", "Rhône": "Rodano", "Rhone": "Rodano", "Saône": "Saona", "Saone": "Saona", "Garonne": "Garonna",
            "Dordogne": "Dordogna", "Rhine": "Reno", "Rhin": "Reno", "Marne": "Marna", "Moselle": "Mosella", "Lot": "Lot", "Tarn": "Tarn",
            "Yonne": "Yonne", "Allier": "Allier", "Cher": "Cher", "Vienne": "Vienne", "Isère": "Isère", "Durance": "Durance",
            "Doubs": "Doubs", "Gironde": "Gironda", "Aube": "Aube", "Aude": "Aude", "Hérault": "Hérault"}
LAGHI_FR = {"Lake Geneva": "Lago di Ginevra", "Lac Léman": "Lago di Ginevra", "Lac du Bourget": "Lago del Bourget", "Lac d'Annecy": "Lago di Annecy"}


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
        fmt = "%d %d" if dec == 0 else "%%.%df %%.%df" % (dec, dec)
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
            pol = [a for a in getattr(fascia, "geoms", [fascia]) if a.geom_type == "Polygon" and not a.is_empty]
            if not pol:
                continue
            pt = polylabel(max(pol, key=lambda a: a.area), 0.05)
            z["lx"], z["ly"] = round(pt.x, 1), round(pt.y, 1)


def acqua(PR, area, minlen=25):
    fiumi, FI = [], {}
    for x in RIVERS:
        n = x["properties"].get("name") or x["properties"].get("name_fr")
        n = FIUMI_IT.get(n)
        if not n:
            continue
        g = shape(x["geometry"]).intersection(area.buffer(0.02))
        if not g.is_empty:
            FI.setdefault(n, []).append(g)
    for n, gs in FI.items():
        g = PR.p(unary_union(gs)).simplify(0.6)
        tratti = [g] if g.geom_type == "LineString" else [l for l in getattr(g, "geoms", []) if l.geom_type == "LineString"]
        tratti = [l for l in tratti if l.length > 2]
        if not tratti or sum(l.length for l in tratti) < minlen:
            continue
        d = "".join("M" + "L".join("%.1f %.1f" % c for c in l.coords) for l in tratti)
        lunga = max(tratti, key=lambda l: l.length)
        pt = lunga.interpolate(0.5, normalized=True)
        a = lunga.interpolate(0.47, normalized=True); b = lunga.interpolate(0.53, normalized=True)
        ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
        if ang > 90: ang -= 180
        if ang < -90: ang += 180
        fiumi.append({"nome": n, "d": d, "lx": round(pt.x, 1), "ly": round(pt.y, 1), "ang": round(ang)})
    laghi, visti = [], set()
    for x in LAKES:
        n = LAGHI_FR.get(x["properties"].get("name"))
        if not n or n in visti:
            continue
        gi = shape(x["geometry"]).buffer(0).intersection(area.buffer(0.05))
        if gi.is_empty or gi.area < 0.0005:
            continue
        visti.add(n)
        px, py = PR.punto(gi)
        laghi.append({"nome": n, "d": PR.path(gi, 0.6, 1, 0.2), "lx": px, "ly": py})
    return fiumi, laghi


def citta(PR, nomi):
    out = []
    for nome, dep in nomi:
        f = COMI.get(norm(nome) + "|" + dep)
        if not f:
            print("  citta non trovata", nome); continue
        x, y = PR.punto(shape(f["geometry"]))
        out.append({"nome": nome, "x": x, "y": y})
    return out


def dipartimenti(g):
    out = []
    for f in DEP:
        if f["g"].intersects(g):
            i = f["g"].intersection(g).area
            if i > 0.02 * g.area or i > 0.002:
                out.append(f["properties"]["nom"])
    return sorted(out)


ALIAS_EU = {norm("Côtes de Bourg, Bourg et Bourgeais"): norm("Bourg"), norm("Vin de Corse ou Corse"): norm("Corse")}


def eu(n):
    return EU.get(ALIAS_EU.get(norm(n), norm(n)))


from shapely.strtree import STRtree
_CG = [shape(f["geometry"]).buffer(0) for f in COMG]
_TREE = STRtree(_CG)


def conta_comuni(g):
    """Comuni coperti per piu' di meta' dalla zona (o che contengono piu' di meta' della zona)."""
    n = 0
    for i in _TREE.query(g):
        c = _CG[i]
        x = c.intersection(g).area
        if x > 0.5 * c.area or x > 0.5 * g.area:
            n += 1
    return n


def link_eu(n):
    e = eu(n)
    return ("https://ec.europa.eu/agriculture/eambrosia/geographical-indications-register/details/EUGI%011d" % e["id"]) if e else None


def nota_eu(n):
    e = eu(n)
    if not e:
        return "AOC riconosciuta in Francia (INAO); nel registro europeo non risulta ancora la domanda di protezione."
    if e["s"] == "Applied":
        return "AOC riconosciuta in Francia (INAO); la registrazione europea è in corso (domanda del " + e["d"] + ")."
    return None


NOTA_DEM = ("Pianura, collina e montagna vengono dal modello del terreno (altitudine ogni 90 metri), con le stesse regole della mappa d’Italia: "
            "montagna sopra i 600 metri (700 in Corsica), pianura dove nel raggio di un chilometro il dislivello resta sotto i 60 metri, collina il resto.")
FONTE_DEM = ("modello del terreno Copernicus GLO-90 (© DLR e.V. 2010-2014 e © Airbus Defence and Space GmbH 2014-2018, "
             "fornito nell’ambito di Copernicus da Unione europea ed ESA)")
FONTI_BASE = ("registro europeo delle denominazioni eAmbrosia; INAO, aree geografiche e delimitazione parcellare delle AOC (data.gouv.fr, 30 novembre 2026, Licence Ouverte 2.0) "
              "ed elenco dei comuni delle aree AOC; confini di dipartimenti e comuni IGN/INSEE (france-geojson, Licence Ouverte); ")


def terreno(PR, parti, tol):
    import dem
    tutte = {"montagna": [], "collina": [], "pianura": []}
    for g, soglia in parti:
        fd, _ = dem.fasce(g, soglia, 4 if PR.W > 600 else 2)
        for k, v in fd.items():
            tutte[k].append(v)
    return {k: PR.path(unary_union(v), tol, 0) for k, v in tutte.items() if v}


def gruppo_elenco(zone, chiave, ordine, titoli, filtro):
    out = []
    for k in ordine:
        ids = [z["id"] for z in sorted(zone, key=lambda z: z["nome"].lower()) if z[chiave] == k]
        if ids:
            out.append({"titolo": titoli[k].replace("{n}", str(len(ids))), "f": filtro(k), "ids": ids})
    return out


# AOC -> zona (Borgogna e regioni con zone): la scheda dell'AOC porta alla tavola della zona, le altre alla mappa della regione
import zone_borgogna as _ZB
import regioni_config as _RC
ZONA_AOC = {n: k for k, l in _ZB.AOC_ZONA.items() for n in l}
for _c in _RC.ZONATE.values():
    for _z in _c["zone"]:
        for _n in _z[5]:
            ZONA_AOC[_n] = _z[0]


# ---------------------------------------------------------------- mappa della Francia
def francia():
    PR = Proiezione(FRA, 620.0, 46.5)
    Z, gem = [], []
    verifiche = {}
    for r in vini.itertuples():
        g = geom84(r.geometry, 80)
        nome = nome_breve(r.app)
        rs = r.reg
        z = {"id": slug(nome), "nome": nome, "tipo": "AOC", "ancora": None, "regione_vino": rs,
             "province": dipartimenti(g), "n_comuni": NCOM.get(norm(r.app)) or NCOM.get(norm(r.denom)) or conta_comuni(g),
             "disciplinare": link_eu(r.app), "nota": nota_eu(r.app), "appr": False,
             "ar": round(PR.p(g).area, 1), "ha": int(round(_tr(laea, g).area / 10000, -2)), "d": PR.path(g, 0.45, 1, 0.02)}
        _zz = ZONA_AOC.get(r.app)
        z["regione_slug"] = rs + "-" + _zz if _zz else rs
        if _zz:
            z["regione_link"] = "La tavola della zona"
        z["lx"], z["ly"] = PR.punto(g)
        if r.app != nome:
            z["nota"] = ((z["nota"] + " ") if z["nota"] else "") + "Nome completo: " + r.app + "."
        Z.append(z)
        gem.append((round(g.area, 6), g, z))
        verifiche[nome] = {"regione": rs, "eu": (eu(r.app) or {}).get("f"), "eu_stato": (eu(r.app) or {}).get("s"), "n_comuni": z["n_comuni"]}
    punti_gemelli(PR, gem)
    ids = [z["id"] for z in Z]
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    soglie = [(f["g"], 700 if f["properties"]["nom"] == "Corse" else 600) for f in REG]
    alt = terreno(PR, soglie, 1.0)
    fiumi, laghi = acqua(PR, FRA, 30)
    cit = citta(PR, [("Paris", "75"), ("Reims", "51"), ("Strasbourg", "67"), ("Colmar", "68"), ("Dijon", "21"), ("Beaune", "21"), ("Lyon", "69"),
                     ("Bordeaux", "33"), ("Nantes", "44"), ("Tours", "37"), ("Angers", "49"), ("Avignon", "84"), ("Marseille", "13"),
                     ("Montpellier", "34"), ("Toulouse", "31"), ("Ajaccio", "2A"), ("Cognac", "16"), ("Chambéry", "73"), ("Arbois", "39")])
    Z.sort(key=lambda z: z["nome"].lower())
    n = len(Z)
    titoli = {r[0]: r[1] + " <small>{n}</small>" for r in REGIONI}
    eu_reg = sum(1 for e in E if e["s"] == "Registered")
    naz = sorted(k for k, v in verifiche.items() if v["eu_stato"] != "Registered")
    n_reg = n - len(naz)
    fuori = ("Restano fuori mappa due nomi del registro europeo che per l’INAO non sono più AOC a sé: Sainte-Foy-Bordeaux (oggi Côtes de Bordeaux Sainte-Foy) e Cabernet de Saumur; "
             "Côtes de Blaye è in corso di cancellazione e Graves supérieures è stata cancellata il 9 novembre 2026.")
    return {
        "regione": "Francia", "slug": "francia", "ill": "chateau", "prep": "di Francia", "titolo": "La Francia del vino", "paese": "francia",
        "soglia": 3, "acqua": 2.5, "viewBox": PR.vb(), "contorno": PR.path(FRA, 0.5),
        "province": [PR.path(f["g"], 0.6) for f in REG], "citta": cit, "zone": Z,
        "altimetria": alt, "fiumi": fiumi, "laghi": laghi, "cime": [],
        "conteggi": {"aoc": n, "eu_registrate": eu_reg}, "approfondimento": None, "max": 30,
        "regioni": [{"nome": r[1], "slug": r[0]} for r in REGIONI],
        "testi": {
            "titolo_seo": "Geografia del vino: le AOC di Francia",
            "descr": "Mappa delle " + str(n) + " AOC francesi dei vini: dove nascono, su che territorio, in quali dipartimenti, con il link al disciplinare europeo.",
            "lead": str(n) + " AOC sulla mappa, dalla Champagne alla Corsica: dove nascono, su colline, pianure o montagne, lungo quali fiumi.",
            "legenda": [["l-pianura", "Pianura"], ["l-collina", "Collina"], ["l-montagna", "Montagna"], ["l-fiume", "Fiumi e laghi"], ["l-docg", "AOC"]],
            "vista": "AOC", "ordine": "AOC", "soglie": {"AOC": 3},
            "unita": "Dipartimento|Dipartimenti",
            "gruppi": gruppo_elenco(Z, "regione_vino", [r[0] for r in REGIONI], titoli, lambda k: "AOC"),
            "titolo_elenco": "Le " + str(n) + " AOC, regione per regione",
            "collegamenti": [["/mondo", "Il vino nel mondo"], ["/geografia-del-vino/italia", "La mappa d’Italia"]],
            "briciole": [["Mondo", "/mondo"]],
            "come": "Ingrandisci la mappa con le dita, la rotella o il pulsante +: compaiono i nomi delle AOC. Tocca un nome o una zona: la mappa la inquadra e qui trovi dipartimenti, numero di comuni e disciplinare.",
            "regioni_tit": "Le regioni del vino:",
        },
        "intro": ("Le " + str(n) + " AOC francesi dei vini, disegnate sui comuni dell’area geografica indicata dall’INAO, l’istituto che le gestisce. "
                  "In Francia non c’è una scala come DOC e DOCG: tutte le AOC hanno lo stesso rango, e le più ampie (Bourgogne, Bordeaux, Alsace) contengono le più piccole, che sulla mappa compaiono ingrandendo. "
                  "Sono sulla mappa " + str(n_reg) + " AOC del registro europeo e " + str(n - n_reg) + " riconosciute in Francia in attesa della registrazione europea (" + ", ".join(naz) + "). " + fuori +
                  " Ogni regione ha la sua mappa, con le AOC disegnate vigna per vigna: la trovi nell’elenco delle regioni qui sotto e nella scheda di ogni AOC."),
        "nota": ("Le zone sono le aree geografiche dei cahiers des charges, cioè i comuni dove si può produrre il vino: le vigne vere occupano solo una parte di quei comuni. "
                 "Le linee sottili sono i confini delle regioni amministrative francesi. " + NOTA_DEM),
        "fonti": FONTI_BASE + FONTE_DEM + "; fiumi e laghi Natural Earth (pubblico dominio).",
    }, verifiche


# ---------------------------------------------------------------- mappa della Borgogna
def borgogna():
    DEPB = [f for f in DEP if f["properties"]["code"] in ("21", "71", "89", "69")]
    area = unary_union([f["g"] for f in DEPB])
    PR = Proiezione(area, 560.0, (area.bounds[1] + area.bounds[3]) / 2)
    b = vini[vini.reg == "borgogna"]
    print("AOC di Borgogna:", len(b))
    ids = set(b.id_app.dropna().astype(int))
    P = pyogrio.read_dataframe(D + "parc/2026-11-30_delim-parcellaire-aoc-shp.shp", where="dt IN ('Dijon','Mâcon') AND type_denom = 'appellation'")
    P = P[P.id_app.isin(ids)]
    Z, gem, liv = [], [], {}
    for r in b.itertuples():
        nome = nome_breve(r.app)
        pr = P[P.id_app == r.id_app]
        if len(pr):
            lvp = livello_b(r.app)
            bf, sp = (6, 2) if lvp == "Grand cru" else ((25, 6) if lvp == "AOC comunale" else (120, 80))
            u = unary_union(list(pr.geometry))
            if lvp == "AOC regionale":
                u = u.simplify(20)
            g = _tr(to84, u.buffer(bf).buffer(-bf).simplify(sp)).buffer(0)
            ncom = pr.insee.nunique()
            fonte = "parcellare"
        else:
            g = geom84(r.geometry, 40); ncom = NCOM.get(norm(r.app), 0); fonte = "area geografica"
        lv = livello_b(r.app)
        liv[lv] = liv.get(lv, 0) + 1
        z = {"id": slug(nome), "nome": nome, "tipo": lv, "cl": {"Grand cru": "t-gc", "AOC regionale": "t-reg", "AOC comunale": "t-com"}[lv],
             "ancora": None, "province": dipartimenti(g), "n_comuni": int(ncom), "disciplinare": link_eu(r.app),
             "nota": nota_eu(r.app), "appr": fonte != "parcellare", "ar": round(PR.p(g).area, 2),
             "ha": int(round(_tr(laea, g).area / 10000)), "d": PR.path(g, {"Grand cru": 0.015, "AOC comunale": 0.06}.get(lv, 0.9), 2 if lv != "AOC regionale" else 1, 0.0005 if lv == "Grand cru" else (0.004 if lv == "AOC comunale" else 1.5))}
        if r.app != nome:
            z["nota"] = ((z["nota"] + " ") if z["nota"] else "") + "Nome completo: " + r.app + "."
        z["lx"], z["ly"] = PR.punto(g)
        Z.append(z)
        gem.append((round(g.area, 7), g, z))
    punti_gemelli(PR, gem)
    assert liv == {"AOC regionale": 7, "AOC comunale": 44, "Grand cru": 33}, liv
    alt = terreno(PR, [(area, 600)], 0.9)
    fiumi, laghi = acqua(PR, area, 20)
    cit = citta(PR, [("Dijon", "21"), ("Beaune", "21"), ("Nuits-Saint-Georges", "21"), ("Auxerre", "89"), ("Chalon-sur-Saône", "71"),
                     ("Mâcon", "71"), ("Villefranche-sur-Saône", "69"), ("Lyon", "69")])
    Z.sort(key=lambda z: z["nome"].lower())
    ordine = ["Grand cru", "AOC comunale", "AOC regionale"]
    tit = {"Grand cru": "I {n} grands crus", "AOC comunale": "Le {n} AOC comunali", "AOC regionale": "Le {n} AOC regionali"}
    return {
        "regione": "Borgogna", "slug": "borgogna", "ill": "chateau", "prep": "della Borgogna", "titolo": "La Borgogna del vino", "paese": "francia",
        "soglia": 1.5, "acqua": 1.5, "viewBox": PR.vb(), "contorno": PR.path(area, 0.5),
        "province": [PR.path(f["g"], 0.9) for f in DEPB], "citta": cit, "zone": Z,
        "altimetria": alt, "fiumi": fiumi, "laghi": laghi, "cime": [],
        "conteggi": {"aoc": len(Z)}, "approfondimento": "borgogna-climat", "max": 160,
        "testi": {
            "titolo_seo": "Geografia del vino: le AOC della Borgogna",
            "descr": "Mappa delle 84 AOC della Borgogna, dai 33 grands crus alle AOC regionali: le vigne delimitate dall’INAO, i dipartimenti, il disciplinare.",
            "lead": "Le 84 AOC della Borgogna sulla mappa, vigna per vigna: 33 grands crus, 44 AOC comunali e 7 regionali, da Chablis al Mâconnais.",
            "legenda": [["l-pianura", "Pianura"], ["l-collina", "Collina"], ["l-montagna", "Montagna"], ["l-fiume", "Fiumi e laghi"],
                        ["l-gc", "Grand cru"], ["l-com", "AOC comunale"], ["l-reg", "AOC regionale"]],
            "filtri": [["Grand cru", "Grands crus"], ["AOC comunale", "Comunali"], ["AOC regionale", "Regionali"], ["tutte", "Tutte"]],
            "vista": "tutte", "ordine": "Grand cru,AOC comunale,AOC regionale",
            "soglie": {"Grand cru": 6, "AOC comunale": 2.2, "AOC regionale": 1},
            "unita": "Dipartimento|Dipartimenti",
            "gruppi": gruppo_elenco(Z, "tipo", ordine, tit, lambda k: k),
            "collegamenti": [["/approfondimenti/borgogna-climat", "Approfondimento sulla Borgogna"], ["/geografia-del-vino/francia", "La mappa della Francia"], ["/mondo", "Il vino nel mondo"]],
            "briciole": [["Mondo", "/mondo"], ["La Francia del vino", "/geografia-del-vino/francia"]],
            "come": "Ingrandisci la mappa con le dita, la rotella o il pulsante +: compaiono i nomi delle AOC, i grands crus solo da molto vicino. Tocca un nome o una zona: la mappa la inquadra e qui trovi dipartimenti, comuni e disciplinare.",
        },
        "intro": ("Le 84 AOC della Borgogna, disegnate sulle vigne che hanno diritto all’appellazione secondo la delimitazione parcellare dell’INAO. "
                  "Ci sono tre livelli: 7 AOC regionali, che coprono quasi tutta la regione; 44 AOC comunali, che prendono il nome dal villaggio; 33 grands crus, singoli vigneti con un’AOC propria. "
                  "I premiers crus non sono AOC a sé ma una menzione dell’AOC comunale, per questo non hanno una zona sulla mappa. Il Beaujolais, che per alcune regole rientra nell’AOC Bourgogne, ha le sue AOC sulla mappa della Francia."),
        "nota": ("Le zone sono le vigne delimitate parcella per parcella dall’INAO, non i comuni interi: per questo sono più piccole e frastagliate delle aree della mappa della Francia. "
                 "Le linee tratteggiate sono i confini dei dipartimenti (Yonne, Côte-d’Or, Saône-et-Loire e Rhône, dove l’AOC Bourgogne arriva nel Beaujolais). " + NOTA_DEM.replace(" (700 in Corsica)", "")),
        "fonti": FONTI_BASE + FONTE_DEM + "; fiumi e laghi Natural Earth (pubblico dominio).",
    }


if __name__ == "__main__" and "--solo-borgogna" not in sys.argv:
    d, ver = francia()
    s = json.dumps(d, ensure_ascii=False, separators=(",", ":")); assert "\\" not in s
    open(OUT + "francia.json", "w").write(s)
    print("francia zone", len(d["zone"]), "byte", len(s))
    json.dump(ver, open(OUT + "verifiche-francia.json", "w"), ensure_ascii=False, indent=1)
if __name__ == "__main__" and "--solo-francia" not in sys.argv:
    d = borgogna()
    s = json.dumps(d, ensure_ascii=False, separators=(",", ":")); assert "\\" not in s
    open(OUT + "borgogna.json", "w").write(s)
    print("borgogna zone", len(d["zone"]), "byte", len(s))
