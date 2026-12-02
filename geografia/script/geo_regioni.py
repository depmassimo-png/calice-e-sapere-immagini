"""Calice e Sapere - Geografia del vino: le regioni francesi oltre la Borgogna, con lo stesso metodo.

Uso: python3 geo_regioni.py [slug ...]   (senza argomenti: tutte)
Uscite in out/: per le regioni con zone <slug>.json (insieme) + <slug>-<zona>.json (tavole); per le altre <slug>.json (tavola unica);
I link dalla mappa della Francia alle tavole li calcola geo_francia.py dalla stessa configurazione (regioni_config.py).

Metodo (come geo_borgogna.py):
- AOC disegnate sulla delimitazione parcellare INAO (vigne con diritto all'AOC); se l'INAO non la pubblica (Champagne, Pineau des Charentes,
  Bellet, Cassis, Duché d'Uzès) sull'area geografica (comuni).
- Comuni -> zona: ogni comune va alla zona le cui AOC hanno in quel comune la quota piu' alta della propria superficie; i comuni con sole
  AOC regionali vanno alla zona del comune assegnato piu' vicino. Languedoc-Roussillon: per dipartimento.
- AOC regionali (non elencate in una zona) tagliate sulla zona; AOC di zona intere.
"""
import json, sys, math, warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
from shapely.geometry import shape, box
from shapely.ops import unary_union
import geo_francia as G
import regioni_config as RC

OUT = G.OUT
PARC = G.D + "parc/2026-11-30_delim-parcellaire-aoc-shp.shp"
NOTA_DEM = G.NOTA_DEM.replace(" (700 in Corsica)", "")
FONTE_ACQUA = "; fiumi e laghi Natural Earth (pubblico dominio)."
CL = {"cru": "t-gc", "AOC regionale": "t-reg", "AOC": "t-com"}
_CG = {f["properties"]["code"]: shape(f["geometry"]).buffer(0) for f in G.COMG}
SENZA_PARC = "Nei dati INAO non c’è la delimitazione delle vigne di questa AOC: è disegnata sull’area geografica, cioè sui comuni dove si può produrre."


def rss():
    try:
        return int(open("/proc/self/statm").read().split()[1]) * 4096 // 2**20
    except Exception:
        return 0


def mpu(PR):
    """metri per unita' della mappa"""
    return (PR.maxx - PR.minx) * PR.K * 111320 / PR.W


def carica(reg):
    """AOC della regione: geometria (L93), comuni con quota di superficie, se disegnata sulle vigne."""
    v = G.vini[G.vini.reg == reg]
    ids = sorted(set(v.id_app.dropna().astype(int)))
    nomi = list(v[v.id_app.isna()].app)
    w = "type_denom = 'appellation' AND (id_app IN (" + ",".join(str(i) for i in ids) + ")" + \
        ("".join(" OR app = '" + n.replace("'", "''") + "'" for n in nomi)) + ")"
    P = G.pyogrio.read_dataframe(PARC, where=w, columns=["id_app", "app", "insee", "nomcom", "type_denom"])
    AOC = []
    for r in v.itertuples():
        pr = P[P.id_app == r.id_app] if r.id_app == r.id_app else P[P.app == r.app]
        if len(pr):
            aree = {}
            for q in pr.itertuples():
                aree[q.insee] = aree.get(q.insee, 0) + q.geometry.area
            tot = sum(aree.values())
            AOC.append({"app": r.app, "nome": G.nome_breve(r.app), "g93": unary_union([q.simplify(2) for q in pr.geometry]), "quote": {k: a / tot for k, a in aree.items()},
                        "parc": True, "nomcom": dict(zip(pr.insee, pr.nomcom))})
        else:  # area geografica: comuni coperti per piu' di meta'
            print("   senza delimitazione parcellare:", r.app)
            g84 = G._tr(G.to84, r.geometry.simplify(20)).buffer(0)
            com = [k for k, c in _CG.items() if c.intersects(g84) and c.intersection(g84).area > 0.5 * c.area]
            AOC.append({"app": r.app, "nome": G.nome_breve(r.app), "g93": r.geometry, "quote": {k: 1 / len(com) for k in com}, "parc": False, "nomcom": {}})
    return AOC


LIMITE = 380 * 1024  # peso massimo di una pagina (JSON); oltre, le AOC si semplificano di piu'


from pyproj import Transformer as _T
to93 = _T.from_crs("EPSG:4326", "EPSG:2154", always_xy=True).transform


def geom_aoc(a, PR, regionale, F=1.0, taglio=None):
    """taglio: zona (WGS84) su cui ritagliare prima di chiudere le vigne (AOC regionali nelle tavole delle zone)"""
    m = mpu(PR) * F
    if regionale:
        bf, sp = max(100, 1.0 * m), max(50, 0.6 * m)
        if "g93_reg" not in a:  # una volta sola: geometria valida e semplificata a 25 m (le AOC regionali si disegnano oltre i 50 m)
            import shapely
            p = shapely.simplify(shapely.get_parts(a["g93"]), 25, preserve_topology=False)
            p = [q for q in p if not q.is_empty and q.geom_type == "Polygon"]
            a["g93_reg"] = shapely.make_valid(shapely.MultiPolygon(p))
        u = a["g93_reg"]
        if taglio is not None:
            u = u.intersection(G._tr(to93, box(*taglio.bounds)).buffer(3 * bf))
        u = u.simplify(sp / 2)
    else:
        bf, sp = max(25, 0.3 * m), max(6, 0.08 * m)
        u = a["g93"]
    if not a["parc"]:
        bf, sp = 0, max(20, 0.3 * m)
    g = chiudi_vigne(u, bf, sp) if bf else u.simplify(sp)
    return G._tr(G.to84, g).buffer(0)


def chiudi_vigne(u, bf, sp, lato=20000):
    """buffer(bf).buffer(-bf).simplify(sp); per le AOC con molte parcelle a riquadri di 20 km, per non esaurire la memoria"""
    import shapely
    if not u.is_valid:
        u = shapely.make_valid(u)
    if len(getattr(u, "geoms", [u])) < 3000:
        return u.buffer(bf).buffer(-bf).simplify(sp)
    x0, y0, x1, y1 = u.bounds
    pezzi = []
    for i in range(int((x1 - x0) // lato) + 1):
        for j in range(int((y1 - y0) // lato) + 1):
            b = box(x0 + i * lato, y0 + j * lato, x0 + (i + 1) * lato, y0 + (j + 1) * lato)
            gi = u.intersection(b.buffer(3 * bf))
            if gi.is_empty:
                continue
            c = gi.buffer(bf, quad_segs=4).buffer(-bf, quad_segs=4).intersection(b)
            if not c.is_empty:
                pezzi.append(c)
    return shapely.union_all(pezzi).buffer(0.01).simplify(sp)


def proiezione(area):
    return G.Proiezione(area, 560.0, (area.bounds[1] + area.bounds[3]) / 2)


def zoom_max(area):
    km = (area.bounds[2] - area.bounds[0]) * math.cos(math.radians((area.bounds[1] + area.bounds[3]) / 2)) * 111.32
    return int(min(160, max(40, round(km * 0.8))))


def confini(PR, comuni, area):
    """comuni tratteggiati se non sono troppi, altrimenti i dipartimenti"""
    if len(comuni) <= 150:
        return [PR.path(_CG[k], 0.6) for k in comuni if k in _CG], "comuni"
    return [PR.path(f["g"].intersection(area), 0.6) for f in G.DEP if f["g"].intersects(area)], "dipartimenti"


def voce(a, g, tipo, PR, nota_extra, n_com, F=1.0):
    x = {"id": G.slug(a["nome"]), "nome": a["nome"], "tipo": tipo, "cl": CL["cru"] if tipo not in CL else CL[tipo], "ancora": None,
         "province": G.dipartimenti(g), "n_comuni": n_com, "disciplinare": G.link_eu(a["app"]), "nota": G.nota_eu(a["app"]), "appr": False,
         "ar": round(PR.p(g).area, 2)}
    fine = tipo not in ("AOC regionale",)
    x["d"] = PR.path(g, (0.05 if fine else 0.7) * F, 2 if fine and F < 2 else 1, (0.002 if fine else 0.8) * F)
    note = [n for n in [x["nota"], nota_extra, None if a["parc"] else SENZA_PARC, ("Nome completo: " + a["app"] + ".") if a["app"] != a["nome"] else None] if n]
    x["nota"] = " ".join(note) if note else None
    x["lx"], x["ly"] = PR.punto(g)
    return x


def chiudi(Zt, gem, PR):
    G.punti_gemelli(PR, gem)
    Zt.sort(key=lambda x: x["nome"].lower())
    ids = [z["id"] for z in Zt]
    assert len(ids) == len(set(ids)), ids


def scrivi(k, d):
    s = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    assert "\\" not in s, k
    open(OUT + k + ".json", "w").write(s)
    print("  ", k, len(s) // 1024, "KB", len(d["zone"]), "voci", flush=True)
    return len(s)


def peso(d):
    return len(json.dumps(d, ensure_ascii=False, separators=(",", ":")))


def con_limite(fai, nome):
    """fai(F) -> lista delle voci; F cresce finche' la pagina sta nel limite"""
    F = 1.0
    while True:
        Zt, pagina = fai(F)
        p = peso(pagina)
        if p <= LIMITE or F > 12:
            if F > 1:
                print("   ", nome, "semplificata, fattore", round(F, 2))
            return pagina
        F *= 1.5


ALIAS_CITTA = {"Belleville-en-Beaujolais": "Belleville"}


def citta(PR, nomi):
    out = []
    for nome, dep in nomi:
        cerca = ALIAS_CITTA.get(nome, nome)
        for pref in ("", "Les ", "La ", "Le ", "L'"):
            if pref and not cerca.startswith(pref):
                continue
            f = G.COMI.get(G.norm(cerca[len(pref):]) + "|" + dep)
            if f:
                break
        if not f:
            print("  citta non trovata", nome); continue
        x, y = PR.punto(shape(f["geometry"]))
        out.append({"nome": nome, "x": x, "y": y})
    return out


def intro_zona(C, z, n):
    """prima frase della tavola di una zona"""
    breve, lungo, Art = z[1], z[2], z[4]
    if C["ente_breve"] == "disciplinare":
        return (Art + " è uno dei due dipartimenti del vigneto alsaziano; il disciplinare dell’Alsace grand cru elenca i grands crus dipartimento per dipartimento.")
    return (Art + " è una delle " + str(n) + " zone in cui " + C["ente"] + " " + ("dividono" if C["ente_breve"] == "CIVL e CIVR" else "divide") +
            " i vigneti " + C["prep"] + ((" (nome completo: «" + lungo + "»)") if lungo != breve else "") + ".")


def senza_parc(aoc):
    senza = sorted(a["nome"] for a in aoc if not a["parc"])
    if not senza:
        return ""
    return " (" + elenco(senza) + (" è disegnata" if len(senza) == 1 else " sono disegnate") + " sui comuni dell’area geografica: l’INAO non ne pubblica le vigne)"


def elenco(parti):
    return parti[0] if len(parti) == 1 else ", ".join(parti[:-1]) + " e " + parti[-1]


def pl(n, s, p):
    return str(n) + " " + (s if n == 1 else p)


# ---------------------------------------------------------------- regioni con zone
def carica_cache(reg):
    """carica() con copia su disco (/home/claude/fr/cache): l'ambiente puo' riavviarsi a meta' di una regione lunga"""
    import os, pickle
    f = "/home/claude/fr/cache/" + reg + ".pkl"
    if os.path.exists(f):
        return pickle.load(open(f, "rb"))
    AOC = carica(reg)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    pickle.dump(AOC, open(f, "wb"))
    return AOC


def zonata(reg, C, link, parti=None):
    """parti: None = tutto; altrimenti insieme di "insieme" e slug delle zone. Ogni pagina si scrive appena pronta."""
    AOC = carica_cache(reg)
    print("   caricate, memoria", rss(), "MB", flush=True)
    ZONE = C["zone"]
    a2z = {n: z[0] for z in ZONE for n in z[5]}
    tutte = {a["app"] for a in AOC}
    assert set(a2z) <= tutte, set(a2z) - tutte
    for a in AOC:
        a["zona"] = a2z.get(a["app"])
    print(reg, "AOC", len(AOC), "regionali:", [a["app"] for a in AOC if not a["zona"]])
    # comuni -> zona
    comuni = set(k for a in AOC for k in a["quote"] if k in _CG)
    zona = {}
    if "comuni_file" in C:
        import os
        fisso = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), C["comuni_file"])))
        if C.get("solo_elenco"):
            comuni = set(fisso)
        zona.update({k: v for k, v in fisso.items() if k in comuni})
    if "per_dip" in C:
        for k in comuni:
            zona[k] = C["per_dip"].get(k[:2], C["dip_resto"])
    else:
        for k in comuni:
            voti = {}
            for a in AOC:
                if a["zona"] and k in a["quote"]:
                    voti[a["zona"]] = voti.get(a["zona"], 0) + a["quote"][k]
            if voti and k not in zona:
                zona[k] = max(voti, key=voti.get)
        for k in comuni:
            if k not in zona and not C.get("solo_elenco"):
                c = _CG[k].centroid
                zona[k] = zona[min((j for j in zona if j in _CG), key=lambda j: _CG[j].centroid.distance(c))]
    geo = {z[0]: unary_union([_CG[k] for k in zona if zona[k] == z[0]]).buffer(0.0005).buffer(-0.0005) for z in ZONE}
    nomcom = {}
    for a in AOC:
        nomcom.update(a["nomcom"])
    for z in ZONE:
        print("  ", z[0], sum(1 for k in zona if zona[k] == z[0]), "comuni")
    zone_link = [{"nome": z[1], "slug": reg + "-" + z[0]} for z in ZONE]
    uscite = {}
    for a in AOC:
        link[a["app"]] = (reg + "-" + a["zona"], "La tavola della zona") if a["zona"] else (reg, "La mappa " + C["prep"])
    # ------------------------------------------------ insieme
    if parti is None or "insieme" in parti:
        uscite[reg] = scrivi(reg, insieme_zonata(reg, C, AOC, ZONE, zona, geo, zone_link))
    # ------------------------------------------------ tavole
    for z in ZONE:
        if parti is not None and z[0] not in parti:
            continue
        uscite[reg + "-" + z[0]] = scrivi(reg + "-" + z[0], tavola_zona(reg, C, AOC, ZONE, zona, geo, zone_link, z))
    return uscite


def insieme_zonata(reg, C, AOC, ZONE, zona, geo, zone_link):
    deps = [f for f in G.DEP if any(f["g"].intersects(g) and f["g"].intersection(g).area > 0.0005 for g in geo.values())]
    area = unary_union([f["g"] for f in deps])
    PR = proiezione(area)
    Z = []
    nreg = sum(1 for a in AOC if not a["zona"])
    for i, z in enumerate(ZONE):
        g = geo[z[0]]
        mie = sorted([a for a in AOC if a["zona"] == z[0]], key=lambda a: a["nome"].lower())
        nota = (pl(len(mie), "AOC", "AOC") + ": " + ", ".join(a["nome"] for a in mie) + ".") if mie else "Nessuna AOC propria della zona: la coprono le AOC regionali."
        if z[2] != z[1]:
            nota = "Nome completo nella divisione " + ("della guida" if C["ente_breve"] == "Hachette" else "di " + C["ente_breve"]) + ": " + z[2] + ". " + nota
        x = {"id": z[0], "nome": z[1], "tipo": "Zona", "cl": "t-zona zc-" + str(i + 1), "ancora": None, "province": G.dipartimenti(g),
             "n_comuni": sum(1 for k in zona if zona[k] == z[0]), "disciplinare": None, "nota": nota, "appr": False, "regione_slug": reg + "-" + z[0],
             "regione_link": "Apri la tavola della zona", "ar": round(PR.p(g).area, 1), "d": PR.path(g, 0.5, 1, 0.5)}
        x["lx"], x["ly"] = PR.punto(g)
        Z.append(x)
    print("   insieme: zone pronte, memoria", rss(), "MB", flush=True)
    alt = G.terreno(PR, [(area, 600)], 0.9)
    print("   insieme: terreno, memoria", rss(), "MB", flush=True)
    fiumi, laghi = G.acqua(PR, area, 20)
    cit = citta(PR, [c for z in ZONE for c in z[6][:2]])
    elenco_z = ", ".join(z[1] for z in ZONE[:-1]) + " e " + ZONE[-1][1]
    reg_nomi = sorted(a["nome"] for a in AOC if not a["zona"])
    insieme = {
        "regione": C["nome"], "slug": reg, "ill": "chateau", "prep": C["prep"], "titolo": C["titolo"], "paese": "francia",
        "soglia": 0, "acqua": 1.5, "viewBox": PR.vb(), "contorno": PR.path(area, 0.5),
        "province": [PR.path(f["g"], 0.9) for f in deps], "citta": cit, "zone": Z,
        "altimetria": alt, "fiumi": fiumi, "laghi": laghi, "cime": [],
        "conteggi": {"zone": len(ZONE), "aoc": len(AOC)}, "approfondimento": C["appr"], "max": 12, "regioni": zone_link,
        "testi": {
            "titolo_seo": "Geografia del vino: " + C["nome"] + " e le sue zone",
            "descr": "Le " + str(len(ZONE)) + " zone del vino " + C["prep"] + ": tocca una zona per aprire la sua tavola con le AOC" + (" disegnate sulle vigne." if any(a["parc"] for a in AOC) else "."),
            "lead": str(len(ZONE)) + " zone, " + str(len(ZONE)) + " tavole: " + elenco_z + (", ogni zona con le sue AOC, vigna per vigna." if any(a["parc"] for a in AOC) else ", ogni zona con le sue AOC."),
            "legenda": [["l-pianura", "Pianura"], ["l-collina", "Collina"], ["l-montagna", "Montagna"], ["l-fiume", "Fiumi e laghi"], ["l-zona", "Zona"]],
            "vista": "Zona", "ordine": "Zona", "soglie": {"Zona": 0},
            "unita": "Dipartimento|Dipartimenti",
            "gruppi": [{"titolo": "Le " + str(len(ZONE)) + " zone", "f": "Zona", "ids": [z[0] for z in ZONE]}],
            "regioni_tit": "Le tavole:",
            "collegamenti": ([["/approfondimenti/" + C["appr"], "Approfondimento sulla regione"]] if C["appr"] else []) +
                            [["/geografia-del-vino/francia", "La mappa della Francia"], ["/mondo", "Il vino nel mondo"]],
            "briciole": [["Mondo", "/mondo"], ["La Francia del vino", "/geografia-del-vino/francia"]],
            "come": "Tocca una zona o il suo nome: qui trovi i dipartimenti, i comuni e le AOC della zona, con il link alla sua tavola.",
        },
        "intro": C["intro_insieme"] if "intro_insieme" in C else (C["ente"][0].upper() + C["ente"][1:] + " " + ("divide" if C["ente_breve"] not in ("CIVL e CIVR",) else "dividono") + " i vigneti " + C["prep"] + " in " + str(len(ZONE)) + " zone: " +
                  elenco_z + ". Ogni zona ha qui la sua tavola, con le AOC disegnate sulle vigne delimitate dall’INAO. In tutto le AOC sono " + str(len(AOC)) +
                  ((": " + pl(nreg, "regionale", "regionali") + " (" + ", ".join(reg_nomi) + "), che " + ("copre" if nreg == 1 else "coprono") + " più zone, e " + str(len(AOC) - nreg) + " di zona.") if nreg else ", ognuna in una sola zona.") +
                  C["intro_extra"]),
        "nota": (C["nota_zone"] + " " + NOTA_DEM) if "nota_zone" in C else ("Le zone sono formate dai comuni con vigne AOC " + C["prep"] + ", assegnati con i dati INAO: ogni comune va alla zona le cui AOC vi hanno più vigne" +
                 (" (nel Languedoc-Roussillon: i comuni dei Pirenei Orientali al Roussillon, gli altri al Languedoc)" if "per_dip" in C else "; i comuni con sole AOC regionali vanno alla zona più vicina") +
                 ". I confini tra le zone seguono quindi i confini dei comuni: sono una ricostruzione, non confini ufficiali. " + NOTA_DEM),
        "fonti": C["fonte"] + G.FONTI_BASE + G.FONTE_DEM + FONTE_ACQUA,
    }
    return insieme


def tavola_zona(reg, C, AOC, ZONE, zona, geo, zone_link, z):
    if True:
        zs, breve, lungo, art, Art, _, cz = z
        gz = geo[zs]
        mie = [a for a in AOC if a["zona"] == zs]
        g93 = unary_union([gz] + [G._tr(G.to84, a["g93"].envelope) for a in mie])
        area = g93.buffer(0.015)
        PR = proiezione(area)
        com_z = [k for k in zona if zona[k] == zs]

        def voci(F, zs=zs, gz=gz, PR=PR):
            Zt, gem = [], []
            for a in AOC:
                if a["zona"] == zs:
                    g = geom_aoc(a, PR, False, F)
                    cru = C.get("cru_test", lambda n: False)(a["app"])
                    x = voce(a, g, C["cru"] if cru else "AOC", PR, None, len([k for k in a["quote"] if k in _CG]), F)
                    if cru:
                        x["cl"] = "t-gc"
                elif not a["zona"]:
                    g = geom_aoc(a, PR, True, F, gz).intersection(gz).buffer(0)
                    if g.is_empty or g.area < 1e-7:
                        continue
                    x = voce(a, g, "AOC regionale", PR, "Qui è disegnata solo la parte che cade in questa zona; l’AOC copre anche altre zone " + C["prep"] + ".",
                             len([k for k in a["quote"] if zona.get(k) == zs]), F)
                else:
                    continue
                Zt.append(x)
                gem.append((round(g.area, 8), g, x))
            chiudi(Zt, gem, PR)
            return Zt
        Zt = voci(1.0)
        cru = C.get("cru")
        tipi = [t for t in [cru, "AOC", "AOC regionale"] if t and any(x["tipo"] == t for x in Zt)]
        n = {t: sum(1 for x in Zt if x["tipo"] == t) for t in tipi}
        nz = n.get("AOC", 0) + (n.get(cru, 0) if cru else 0); nr = n.get("AOC regionale", 0)
        nomi_t = {cru: (C.get("cru_leg"), C.get("cru_pl")), "AOC": ("AOC", "AOC"), "AOC regionale": ("AOC regionale", "AOC regionali")}
        prov, tipo_conf = confini(PR, com_z, area)
        alt = G.terreno(PR, [(gz, 600)], 0.6)
        fiumi, laghi = G.acqua(PR, area, 10)
        cit = citta(PR, cz)
        leg = [["l-pianura", "Pianura"], ["l-collina", "Collina"], ["l-montagna", "Montagna"], ["l-fiume", "Fiumi e laghi"]] + \
              [[{"AOC": "l-com", "AOC regionale": "l-reg"}.get(t, "l-gc"), nomi_t[t][0]] for t in tipi]
        filtri = ([[t, {"AOC": "AOC della zona", "AOC regionale": "Regionali"}.get(t, (C.get("cru_pl") or "").capitalize())] for t in tipi] + [["tutte", "Tutte"]]) if len(tipi) > 1 else []
        tit = {"AOC": "Le {n} AOC della zona" if n.get("AOC", 0) > 1 else "L’AOC della zona", "AOC regionale": "Le {n} AOC regionali" if nr > 1 else "L’AOC regionale"}
        if cru:
            tit[cru] = "I {n} " + C["cru_pl"] if n.get(cru, 0) > 1 else "Il " + C["cru_leg"]
        parti = [pl(n[t], t.lower() if t == cru else nomi_t[t][0], nomi_t[t][1]) for t in tipi if t != "AOC regionale"]
        contenuto = elenco(parti) if parti else "nessuna AOC propria"
        vigne = any(a["parc"] for a in mie) or any(a["parc"] for a in AOC if not a["zona"])
        tutte_vigne = all(a["parc"] for a in mie)
        nessuna_vigna = not any(a["parc"] for a in mie)
        genere = "i" if (cru and tipi and tipi[0] == cru) else "e"
        if not parti:
            frase_aoc = "Non ci sono AOC proprie della zona"
        else:
            uno = nz == 1
            frase_aoc = ("C’è " if uno else "Ci sono ") + contenuto + (", disegnat" + ("a" if uno else genere) + " sulle vigne delimitate dall’INAO" + senza_parc(mie) if not nessuna_vigna else "")
        if nr:
            frase_aoc += ("; " if parti else ": ") + pl(nr, "AOC regionale", "AOC regionali") + ", in blu, " + \
                         ("copre anche altre zone ed è disegnata" if nr == 1 else "coprono anche altre zone e sono disegnate") + " solo nella parte che cade qui."
        else:
            frase_aoc += "."
        if not vigne:
            frase_aoc += " Nei dati INAO non c’è la delimitazione delle vigne: le AOC sono disegnate sui comuni."
        pagina = {
            "regione": breve, "slug": reg + "-" + zs, "ill": "chateau", "prep": "", "titolo": breve, "paese": "francia",
            "soglia": 1, "acqua": 1, "viewBox": PR.vb(), "contorno": PR.path(gz, 0.4),
            "province": prov, "citta": cit, "zone": Zt, "altimetria": alt, "fiumi": fiumi, "laghi": laghi, "cime": [],
            "conteggi": {"aoc": len(Zt)}, "approfondimento": C["appr"], "max": zoom_max(area),
            "regioni": [x for x in zone_link if x["slug"] != reg + "-" + zs],
            "testi": {
                "titolo_seo": C["nome"] + ", " + breve + ": la mappa delle AOC",
                "descr": "La tavola della zona " + breve + " " + C["prep"] + ": " + (contenuto if parti else pl(nr, "AOC regionale", "AOC regionali")) + " sulla mappa" + (", con le vigne delimitate dall’INAO." if vigne else ", con i comuni dell’area di produzione."),
                "lead": "Una delle " + str(len(ZONE)) + " zone " + C["prep"] + ": " + (contenuto if parti else pl(nr, "AOC regionale", "AOC regionali")) + (", vigna per vigna." if vigne else ", comune per comune."),
                "legenda": leg, "vista": "tutte", "ordine": ",".join(tipi),
                "soglie": {t: {"AOC": 1, "AOC regionale": 1.5}.get(t, 2.5) for t in tipi},
                "unita": "Dipartimento|Dipartimenti",
                "gruppi": G.gruppo_elenco(Zt, "tipo", tipi, tit, lambda k: k),
                "regioni_tit": "Le altre zone:",
                "collegamenti": [["/geografia-del-vino/" + reg, "Tutte le zone " + C["prep"]]] + ([["/approfondimenti/" + C["appr"], "Approfondimento sulla regione"]] if C["appr"] else []) +
                                [["/geografia-del-vino/francia", "La mappa della Francia"]],
                "briciole": [["Mondo", "/mondo"], ["La Francia del vino", "/geografia-del-vino/francia"], [C["titolo"], "/geografia-del-vino/" + reg]],
                "come": "Ingrandisci la mappa con le dita, la rotella o il pulsante +: compaiono i nomi delle AOC. Tocca un nome o una zona: la mappa la inquadra e qui trovi dipartimenti, comuni e disciplinare.",
            },
            "intro": (intro_zona(C, z, len(ZONE)) + " " + frase_aoc +
                      " La zona comprende " + str(len(com_z)) + (" comuni con vigne AOC " + C["prep"] if not C.get("solo_elenco") else " comuni dell’area di produzione") +
                      (", segnati dalle linee sottili." if tipo_conf == "comuni" else "; le linee sottili sono i confini dei dipartimenti.")),
            "nota": (("Le AOC sono disegnate sulle vigne delimitate parcella per parcella dall’INAO. " if vigne else "Nei dati INAO non c’è la delimitazione delle vigne di queste AOC: sono disegnate sui comuni. ") +
                     "I confini della zona seguono quelli dei comuni (vedi la mappa d’insieme). " + NOTA_DEM),
            "fonti": C["fonte"] + G.FONTI_BASE + G.FONTE_DEM + FONTE_ACQUA,
        }
        if filtri:
            pagina["testi"]["filtri"] = filtri
        F = 1.0
        while peso(pagina) > LIMITE and F < 12:
            F *= 1.5
            pagina["zone"] = voci(F)
        if F > 1:
            print("    semplificata, fattore", round(F, 2))
        print("  ", zs, "AOC", nz, "regionali", nr, "comuni", len(com_z))
        return pagina


# ---------------------------------------------------------------- regioni senza zone
def unica(reg, C, link):
    AOC = carica(reg)
    comuni = sorted(set(k for a in AOC for k in a["quote"] if k in _CG))
    gz = unary_union([_CG[k] for k in comuni]).buffer(0.0005).buffer(-0.0005)
    area = gz.buffer(0.015)
    PR = proiezione(area)
    cru_test = C.get("cru_test", lambda n: False)
    for a in AOC:
        mie = set(k for k in a["quote"] if k in _CG)
        altre = set(k for b in AOC if b is not a for k in b["quote"] if k in _CG)
        regionale = (a["app"] in C["regionali"]) if "regionali" in C else (len(mie) >= 0.6 * len(comuni) and altre and len(mie & altre) >= 0.5 * len(altre))
        a["tipo"] = C["cru"] if cru_test(a["app"]) else ("AOC regionale" if regionale else "AOC")
        link[a["app"]] = (reg, "La mappa " + C["prep"])
    print(reg, "AOC", len(AOC), "comuni", len(comuni), "regionali:", [a["app"] for a in AOC if a["tipo"] == "AOC regionale"])
    def voci(F):
        Zt, gem = [], []
        for a in AOC:
            g = geom_aoc(a, PR, a["tipo"] == "AOC regionale", F)
            x = voce(a, g, a["tipo"], PR, None, len([k for k in a["quote"] if k in _CG]), F)
            if a["tipo"] not in CL:
                x["cl"] = "t-gc"
            Zt.append(x)
            gem.append((round(g.area, 8), g, x))
        chiudi(Zt, gem, PR)
        return Zt
    Zt = voci(1.0)
    tipi = [t for t in [C.get("cru"), "AOC", "AOC regionale"] if t and any(x["tipo"] == t for x in Zt)]
    n = {t: sum(1 for x in Zt if x["tipo"] == t) for t in tipi}
    nomi_t = {C.get("cru"): (C.get("cru_leg"), C.get("cru_pl")), "AOC": ("AOC", "AOC"), "AOC regionale": ("AOC regionale", "AOC regionali")}
    leg = [["l-pianura", "Pianura"], ["l-collina", "Collina"], ["l-montagna", "Montagna"], ["l-fiume", "Fiumi e laghi"]] + \
          [[{"AOC": "l-com", "AOC regionale": "l-reg"}.get(t, "l-gc"), nomi_t[t][0]] for t in tipi]
    filtri = [[t, {"AOC": "AOC", "AOC regionale": "Regionali"}.get(t, (C.get("cru_pl") or "").capitalize())] for t in tipi] + [["tutte", "Tutte"]] if len(tipi) > 1 else []
    tit = {t: ("Le {n} " + nomi_t[t][1] if n[t] > 1 else "L’" + nomi_t[t][0] if t.startswith("AOC") else "Il " + nomi_t[t][0]) for t in tipi}
    if C.get("cru") in n:
        tit[C["cru"]] = ("I {n} " + C["cru_pl"])
    contenuto = elenco([pl(n[t], nomi_t[t][0] if t != C.get("cru") else C["cru"].lower(), nomi_t[t][1]) for t in tipi])
    vigne = any(a["parc"] for a in AOC)
    una = len(Zt) == 1
    prov, tipo_conf = confini(PR, comuni, area)
    soglia = C.get("montagna", 600)
    alt = G.terreno(PR, [(gz, soglia)], 0.6)
    fiumi, laghi = G.acqua(PR, area, 10)
    cit = citta(PR, C["citta"])
    reg_n = [x["nome"] for x in Zt if x["tipo"] == "AOC regionale"]
    d = {
        "regione": C["nome"], "slug": reg, "ill": "chateau", "prep": C["prep"], "titolo": C["titolo"], "paese": "francia",
        "soglia": 1, "acqua": 1, "viewBox": PR.vb(), "contorno": PR.path(gz, 0.4),
        "province": prov, "citta": cit, "zone": Zt, "altimetria": alt, "fiumi": fiumi, "laghi": laghi, "cime": [],
        "conteggi": {"aoc": len(Zt)}, "approfondimento": C["appr"], "max": zoom_max(area),
        "regioni": [],
        "testi": {
            "titolo_seo": "Geografia del vino: le AOC " + C["prep"],
            "descr": ("Mappa dell’AOC " if una else "Mappa delle AOC ") + C["prep"] + ": " + contenuto + (", con le vigne delimitate dall’INAO" if vigne else ", con i comuni dell’area geografica") + ", i dipartimenti e il disciplinare.",
            "lead": ("L’AOC " if una else "Le " + str(len(Zt)) + " AOC ") + C["prep"] + " sulla mappa" + (", vigna per vigna" if vigne else ", sui comuni dove si può produrre") + (": " + contenuto + "." if len(tipi) > 1 else "."),
            "legenda": leg, "vista": "tutte", "ordine": ",".join(tipi),
            "soglie": {t: {"AOC": 1, "AOC regionale": 1.5}.get(t, 2.5) for t in tipi},
            "unita": "Dipartimento|Dipartimenti",
            "gruppi": G.gruppo_elenco(Zt, "tipo", tipi, tit, lambda k: k),
            "collegamenti": ([["/approfondimenti/" + C["appr"], "Approfondimento sulla regione"]] if C["appr"] else []) +
                            [["/geografia-del-vino/francia", "La mappa della Francia"], ["/mondo", "Il vino nel mondo"]],
            "briciole": [["Mondo", "/mondo"], ["La Francia del vino", "/geografia-del-vino/francia"]],
            "come": "Ingrandisci la mappa con le dita, la rotella o il pulsante +: compaiono i nomi delle AOC. Tocca un nome o una zona: la mappa la inquadra e qui trovi dipartimenti, comuni e disciplinare.",
        },
        "intro": (("L’AOC " if una else "Le " + str(len(Zt)) + " AOC ") + C["prep"] + (", disegnata" if una else ", disegnate") +
                  ((" sulle vigne che hanno diritto all’appellazione secondo la delimitazione parcellare dell’INAO" +
                    (" (dove l’INAO non la pubblica, sui comuni dell’area geografica)" if any(not a["parc"] for a in AOC) else "")) if vigne else
                   " sui comuni dell’area geografica, dove si può produrre: nei dati INAO non c’è la delimitazione delle vigne") + ". " +
                  ("" if len(tipi) < 2 else "In tutto: " + contenuto + ". ") +
                  ((("L’AOC regionale " + reg_n[0] + " copre") if len(reg_n) == 1 else ("Le AOC regionali " + ", ".join(reg_n[:-1]) + " e " + reg_n[-1] + " coprono")) + " quasi tutta la regione ed è in blu, sotto le altre. " if reg_n else "").replace("coprono quasi tutta la regione ed è", "coprono quasi tutta la regione e sono") +
                  "La regione comprende " + str(len(comuni)) + (" comuni con vigne AOC" if vigne else (" comuni nell’area dell’AOC" if una else " comuni nell’area delle AOC")) + (", segnati dalle linee sottili." if tipo_conf == "comuni" else "; le linee sottili sono i confini dei dipartimenti.")),
        "nota": (("Le AOC sono disegnate sulle vigne delimitate parcella per parcella dall’INAO, non sui comuni interi. " if vigne else
                  "Nei dati INAO non c’è la delimitazione delle vigne di " + ("questa AOC: è disegnata" if una else "queste AOC: sono disegnate") + " sull’area geografica, cioè sui comuni dove si può produrre. ") +
                 G.NOTA_DEM.replace(" (700 in Corsica)", "").replace("sopra i 600 metri", "sopra i " + str(soglia) + " metri")),
        "fonti": G.FONTI_BASE + G.FONTE_DEM + FONTE_ACQUA,
    }
    if filtri:
        d["testi"]["filtri"] = filtri
    F = 1.0
    while peso(d) > LIMITE and F < 12:
        F *= 1.5
        d["zone"] = voci(F)
    if F > 1:
        print("    semplificata, fattore", round(F, 2))
    print("  ", reg, contenuto)
    return {reg: d}


def main():
    scelte = [a for a in sys.argv[1:] if not a.startswith("-")]
    link = {}
    pesi = {}
    for reg, C in RC.ZONATE.items():
        sc = [a for a in scelte if a.split(":")[0] == reg]
        if scelte and not sc:
            continue
        parti = set(sc[0].split(":")[1].split(",")) if sc and ":" in sc[0] else None
        pesi.update(zonata(reg, C, link, parti))
    for reg, C in RC.UNICHE.items():
        if scelte and reg not in [a.split(":")[0] for a in scelte]:
            continue
        for k, d in unica(reg, C, link).items():
            pesi[k] = scrivi(k, d)
    print("pagine", len(pesi), "totale", sum(pesi.values()) // 1024, "KB", "massimo", max(pesi.items(), key=lambda x: x[1]))


if __name__ == "__main__":
    main()
