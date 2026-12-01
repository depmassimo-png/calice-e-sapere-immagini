"""Calice e Sapere - Geografia del vino: la Borgogna per zone (mappa d'insieme + una tavola per zona).

Uso: python3 geo_borgogna.py -> out/borgogna.json (insieme, 6 zone) e out/borgogna-<zona>.json (6 tavole)

Zone: divisione del BIVB (dossier della Cité des Climats et vins de Bourgogne, 2023; stessa divisione nella carta DRAAF Bourgogne-Franche-Comté):
Chablis e Grand Auxerrois, Châtillonnais, Côte de Nuits e Hautes-Côtes de Nuits, Côte de Beaune e Hautes-Côtes de Beaune,
Côte Chalonnaise e Couchois, Mâconnais. I comuni sono assegnati con zone_borgogna.py (dati INAO). Il Beaujolais resta fuori.
"""
import json, sys
from shapely.geometry import shape
from shapely.ops import unary_union
import geo_francia as G
import zone_borgogna as ZB

OUT = G.OUT
LUNGHI = dict(ZB.ZONE)  # nomi del BIVB, nella scheda della zona
BREVI = {"chablis": "Chablis", "chatillonnais": "Châtillonnais", "cote-de-nuits": "Côte de Nuits", "cote-de-beaune": "Côte de Beaune",
         "cote-chalonnaise": "Côte Chalonnaise", "maconnais": "Mâconnais"}  # nomi brevi sulla mappa e nei titoli (scelta di Massimo, 2/12/2026)
ZONE = [(z, BREVI[z]) for z, _ in ZB.ZONE]
COMPRENDE = {"chablis": "con il Grand Auxerrois", "cote-de-nuits": "con le Hautes-Côtes de Nuits", "cote-de-beaune": "con le Hautes-Côtes de Beaune",
             "cote-chalonnaise": "con il Couchois"}
CITTA = {
    "chablis": [("Auxerre", "89"), ("Chablis", "89"), ("Tonnerre", "89"), ("Vézelay", "89")],
    "chatillonnais": [("Châtillon-sur-Seine", "21"), ("Massingy", "21")],
    "cote-de-nuits": [("Dijon", "21"), ("Gevrey-Chambertin", "21"), ("Nuits-Saint-Georges", "21")],
    "cote-de-beaune": [("Beaune", "21"), ("Meursault", "21"), ("Chagny", "71")],
    "cote-chalonnaise": [("Chalon-sur-Saône", "71"), ("Mercurey", "71"), ("Buxy", "71")],
    "maconnais": [("Mâcon", "71"), ("Tournus", "71"), ("Cluny", "71")],
}
FONTE_ZONE = ("zone: divisione del BIVB (Cité des Climats et vins de Bourgogne, dossier stampa 2023; carta DRAAF Bourgogne-Franche-Comté su dati INAO), "
              "comuni assegnati con i dati INAO; ")


def comuni_per_zona():
    com, p = ZB.assegna()
    C = {f["properties"]["code"]: shape(f["geometry"]).buffer(0) for f in json.load(open(G.D + "communes.geojson"))["features"]}
    beauj = {"Beaujolais", "Brouilly", "Chénas", "Chiroubles", "Côte de Brouilly", "Fleurie", "Juliénas", "Morgon", "Moulin-à-Vent", "Régnié", "Saint-Amour"}
    zona = {}
    for k, (z, nome) in com.items():
        if z:
            zona[k] = z
        elif k[:2] == "89":
            zona[k] = "chablis"
        elif k[:2] == "21" and C[k].centroid.y > 47.7:
            zona[k] = "chatillonnais"
    for k, (z, nome) in com.items():
        if k in zona:
            continue
        if set(p[p.insee == k].app) & beauj:
            continue  # comuni del Beaujolais in Saône-et-Loire: fuori dalle zone della Borgogna
        c = C[k].centroid
        vicino = min((j for j in zona), key=lambda j: C[j].centroid.distance(c))
        zona[k] = zona[vicino]
    return zona, C, com


def main():
    zona, C, com = comuni_per_zona()
    geo = {z: unary_union([C[k] for k in zona if zona[k] == z]).buffer(0.0005).buffer(-0.0005) for z, _ in ZONE}
    for z, _ in ZONE:
        print(z, sum(1 for k in zona if zona[k] == z), "comuni")
    a2z = {n: z for z, l in ZB.AOC_ZONA.items() for n in l}
    # geometrie delle 84 AOC (come in geo_francia.borgogna)
    b = G.vini[G.vini.reg == "borgogna"]
    ids = set(b.id_app.dropna().astype(int))
    P = G.pyogrio.read_dataframe(G.D + "parc/2026-11-30_delim-parcellaire-aoc-shp.shp", where="dt IN ('Dijon','Mâcon') AND type_denom = 'appellation'")
    P = P[P.id_app.isin(ids)]
    AOC = []
    for r in b.itertuples():
        pr = P[P.id_app == r.id_app]
        lv = G.livello_b(r.app)
        bf, sp = (6, 2) if lv == "Grand cru" else ((25, 6) if lv == "AOC comunale" else (100, 50))
        u = G.unary_union(list(pr.geometry))
        if lv == "AOC regionale":
            u = u.simplify(8)
        g = G._tr(G.to84, u.buffer(bf).buffer(-bf).simplify(sp)).buffer(0)
        AOC.append({"app": r.app, "nome": G.nome_breve(r.app), "lv": lv, "g": g, "zona": a2z.get(r.app), "insee": set(pr.insee)})
    assert sum(1 for a in AOC if a["zona"]) == 77, [a["app"] for a in AOC if a["lv"] != "AOC regionale" and not a["zona"]]

    # ------------------------------------------------ mappa d'insieme
    DEPB = [f for f in G.DEP if f["properties"]["code"] in ("21", "71", "89")]
    area = unary_union([f["g"] for f in DEPB])
    PR = G.Proiezione(area, 560.0, (area.bounds[1] + area.bounds[3]) / 2)
    Z = []
    for i, (z, nome) in enumerate(ZONE):
        g = geo[z]
        com_z = sorted(com[k][1].title() for k in zona if zona[k] == z)
        mie = [a for a in AOC if a["zona"] == z]
        ncom, ngc = sum(1 for a in mie if a["lv"] == "AOC comunale"), sum(1 for a in mie if a["lv"] == "Grand cru")
        if mie:
            nota = (str(ncom) + (" AOC comunale" if ncom == 1 else " AOC comunali") + (" e " + str(ngc) + (" grand cru" if ngc == 1 else " grands crus") if ngc else "") +
                    ": " + ", ".join(a["nome"] for a in sorted(mie, key=lambda a: (a["lv"] != "AOC comunale", a["nome"]))) + ".")
        else:
            nota = "Solo AOC regionali (Bourgogne, Crémant de Bourgogne e le altre): nessuna AOC comunale e nessun grand cru."
        if z in COMPRENDE:
            nota = "Nome completo nella divisione del BIVB: " + LUNGHI[z] + ". " + nota
        x = {"id": z, "nome": nome, "tipo": "Zona", "cl": "t-zona zc-" + str(i + 1), "ancora": None, "province": G.dipartimenti(g),
             "n_comuni": len(com_z), "disciplinare": None, "nota": nota, "appr": False, "regione_slug": "borgogna-" + z,
             "regione_link": "Apri la tavola della zona", "ar": round(PR.p(g).area, 1), "d": PR.path(g, 0.5, 1, 0.5)}
        x["lx"], x["ly"] = PR.punto(g)
        Z.append(x)
    alt = G.terreno(PR, [(area, 600)], 0.9)
    fiumi, laghi = G.acqua(PR, area, 20)
    cit = G.citta(PR, [("Dijon", "21"), ("Beaune", "21"), ("Auxerre", "89"), ("Chalon-sur-Saône", "71"), ("Mâcon", "71"), ("Châtillon-sur-Seine", "21")])
    zone_link = [{"nome": n, "slug": "borgogna-" + z} for z, n in ZONE]
    insieme = {
        "regione": "Borgogna", "slug": "borgogna", "ill": "chateau", "prep": "della Borgogna", "titolo": "La Borgogna del vino", "paese": "francia",
        "soglia": 0, "acqua": 1.5, "viewBox": PR.vb(), "contorno": PR.path(area, 0.5),
        "province": [PR.path(f["g"], 0.9) for f in DEPB], "citta": cit, "zone": Z,
        "altimetria": alt, "fiumi": fiumi, "laghi": laghi, "cime": [],
        "conteggi": {"zone": 6, "aoc": 84}, "approfondimento": "borgogna-climat", "max": 12, "regioni": zone_link,
        "testi": {
            "titolo_seo": "Geografia del vino: la Borgogna e le sue zone",
            "descr": "Le sei zone del vino della Borgogna, da Chablis al Mâconnais: tocca una zona per aprire la sua tavola con le AOC comunali e i grands crus.",
            "lead": "Sei zone, sei tavole: da Chablis al Mâconnais, ogni zona della Borgogna con le sue AOC comunali e i suoi grands crus, vigna per vigna.",
            "legenda": [["l-pianura", "Pianura"], ["l-collina", "Collina"], ["l-montagna", "Montagna"], ["l-fiume", "Fiumi e laghi"], ["l-zona", "Zona"]],
            "vista": "Zona", "ordine": "Zona", "soglie": {"Zona": 0},
            "unita": "Dipartimento|Dipartimenti",
            "gruppi": [{"titolo": "Le 6 zone", "f": "Zona", "ids": [z for z, _ in ZONE]}],
            "regioni_tit": "Le tavole:",
            "collegamenti": [["/approfondimenti/borgogna-climat", "Approfondimento sulla Borgogna"], ["/geografia-del-vino/francia", "La mappa della Francia"], ["/mondo", "Il vino nel mondo"]],
            "briciole": [["Mondo", "/mondo"], ["La Francia del vino", "/geografia-del-vino/francia"]],
            "come": "Tocca una zona o il suo nome: qui trovi i dipartimenti, i comuni e le AOC comunali e i grands crus della zona, con il link alla sua tavola.",
        },
        "intro": ("Il BIVB, l’ente interprofessionale dei vini di Borgogna, divide i vigneti in sei zone: Chablis (con il Grand Auxerrois), Châtillonnais, Côte de Nuits (con le Hautes-Côtes de Nuits), "
                  "Côte de Beaune (con le Hautes-Côtes de Beaune), Côte Chalonnaise (con il Couchois), Mâconnais. Ogni zona ha qui la sua tavola, con le AOC comunali e i grands crus disegnati vigna per vigna. "
                  "In tutto le AOC sono 84: 7 regionali, che coprono tutte le zone, 44 comunali e 33 grands crus. Il Beaujolais, che il BIVB non comprende nelle sei zone, è sulla mappa della Francia."),
        "nota": ("Le zone sono formate dai comuni con vigne AOC di Borgogna, assegnati con i dati INAO: AOC comunali e denominazioni complementari dell’AOC Bourgogne (Hautes Côtes de Nuits, Hautes Côtes de Beaune, "
                 "Côte Chalonnaise, Côtes du Couchois, Côtes d’Auxerre, Chitry, Épineuil, Tonnerre e altre). I comuni con sole AOC regionali vanno alla zona più vicina; quelli del nord della Côte-d’Or formano il Châtillonnais. "
                 "I confini tra le zone seguono quindi i confini dei comuni: sono una ricostruzione, non confini ufficiali. " + G.NOTA_DEM.replace(" (700 in Corsica)", "")),
        "fonti": FONTE_ZONE + G.FONTI_BASE + G.FONTE_DEM + "; fiumi e laghi Natural Earth (pubblico dominio).",
    }
    uscite = {"borgogna": insieme}

    # ------------------------------------------------ tavole
    for z, nome in ZONE:
        gz = geo[z]
        area = gz.buffer(0.015)
        PR = G.Proiezione(area, 560.0, (area.bounds[1] + area.bounds[3]) / 2)
        Zt, gem = [], []
        for a in AOC:
            if a["lv"] == "AOC regionale":
                g = a["g"].intersection(gz).buffer(0)
                if g.is_empty or g.area < 1e-7:
                    continue
            elif a["zona"] == z:
                g = a["g"]
            else:
                continue
            lv = a["lv"]
            x = {"id": G.slug(a["nome"]), "nome": a["nome"], "tipo": lv, "cl": {"Grand cru": "t-gc", "AOC regionale": "t-reg", "AOC comunale": "t-com"}[lv],
                 "ancora": None, "province": G.dipartimenti(g), "n_comuni": len([k for k in a["insee"] if zona.get(k) == z]) if lv == "AOC regionale" else len(a["insee"]),
                 "disciplinare": G.link_eu(a["app"]), "nota": G.nota_eu(a["app"]), "appr": False, "ar": round(PR.p(g).area, 2),
                 "d": PR.path(g, {"Grand cru": 0.02, "AOC comunale": 0.05}.get(lv, 0.7), 2 if lv != "AOC regionale" else 1, 0.0005 if lv == "Grand cru" else (0.003 if lv == "AOC comunale" else 0.8))}
            if lv == "AOC regionale":
                x["nota"] = ((x["nota"] + " ") if x["nota"] else "") + "Qui è disegnata solo la parte che cade in questa zona; l’AOC copre tutta la Borgogna."
            if a["app"] != a["nome"]:
                x["nota"] = ((x["nota"] + " ") if x["nota"] else "") + "Nome completo: " + a["app"] + "."
            x["lx"], x["ly"] = PR.punto(g)
            Zt.append(x)
            gem.append((round(g.area, 8), g, x))
        G.punti_gemelli(PR, gem)
        Zt.sort(key=lambda x: x["nome"].lower())
        nc = sum(1 for x in Zt if x["tipo"] == "AOC comunale"); ng = sum(1 for x in Zt if x["tipo"] == "Grand cru"); nr = sum(1 for x in Zt if x["tipo"] == "AOC regionale")
        comuni_z = [k for k in zona if zona[k] == z]
        confini = [PR.path(C[k], 0.6) for k in comuni_z]
        alt = G.terreno(PR, [(gz, 600)], 0.6)
        fiumi, laghi = G.acqua(PR, area, 10)
        cit = G.citta(PR, CITTA[z])
        tit = {"Grand cru": "I {n} grands crus", "AOC comunale": "Le {n} AOC comunali", "AOC regionale": "Le {n} AOC regionali"}
        filtri = [[k, e] for k, e in [["Grand cru", "Grands crus"], ["AOC comunale", "Comunali"], ["AOC regionale", "Regionali"]] if any(x["tipo"] == k for x in Zt)] + [["tutte", "Tutte"]]
        contenuto = ((str(nc) + (" AOC comunale" if nc == 1 else " AOC comunali") + (" e " + str(ng) + (" grand cru" if ng == 1 else " grands crus") if ng else "")) if nc else "nessuna AOC comunale e nessun grand cru: solo le AOC regionali")
        leg = [["l-pianura", "Pianura"], ["l-collina", "Collina"], ["l-montagna", "Montagna"], ["l-fiume", "Fiumi e laghi"]] + \
              [[c, e] for c, e, k in [["l-gc", "Grand cru", "Grand cru"], ["l-com", "AOC comunale", "AOC comunale"], ["l-reg", "AOC regionale", "AOC regionale"]] if any(x["tipo"] == k for x in Zt)]
        uscite["borgogna-" + z] = {
            "regione": nome, "slug": "borgogna-" + z, "ill": "chateau", "prep": "", "titolo": nome, "paese": "francia",
            "soglia": 1, "acqua": 1, "viewBox": PR.vb(), "contorno": PR.path(gz, 0.4),
            "province": confini, "citta": cit, "zone": Zt, "altimetria": alt, "fiumi": fiumi, "laghi": laghi, "cime": [],
            "conteggi": {"aoc": len(Zt)}, "approfondimento": "borgogna-climat", "max": 40, "regioni": [x for x in zone_link if x["slug"] != "borgogna-" + z],
            "testi": {
                "titolo_seo": "Borgogna, " + nome + ": la mappa delle AOC",
                "descr": "La tavola della zona " + nome + ": " + contenuto + " sulla mappa, con le vigne delimitate dall’INAO e i confini dei comuni.",
                "lead": "Una delle sei zone della Borgogna: " + contenuto + ", vigna per vigna.",
                "legenda": leg, "filtri": filtri, "vista": "tutte", "ordine": "AOC comunale,Grand cru,AOC regionale",
                "soglie": {"AOC comunale": 1, "Grand cru": 2.5, "AOC regionale": 1.5},
                "unita": "Dipartimento|Dipartimenti",
                "gruppi": G.gruppo_elenco(Zt, "tipo", ["AOC comunale", "Grand cru", "AOC regionale"], tit, lambda k: k),
                "regioni_tit": "Le altre zone:",
                "collegamenti": [["/geografia-del-vino/borgogna", "Tutte le zone della Borgogna"], ["/approfondimenti/borgogna-climat", "Approfondimento sulla Borgogna"], ["/geografia-del-vino/francia", "La mappa della Francia"]],
                "briciole": [["Mondo", "/mondo"], ["La Francia del vino", "/geografia-del-vino/francia"], ["La Borgogna del vino", "/geografia-del-vino/borgogna"]],
                "come": "Ingrandisci la mappa con le dita, la rotella o il pulsante +: compaiono i nomi, i grands crus da più vicino. Tocca un nome o una zona: la mappa la inquadra e qui trovi dipartimenti, comuni e disciplinare.",
            },
            "intro": (("La zona di " if z == "chablis" else ("La " if z.startswith("cote") else "Il ")) + nome + (", " + COMPRENDE[z] + "," if z in COMPRENDE else "") + " è una delle sei zone in cui il BIVB divide i vigneti della Borgogna. " +
                      ("Ci sono " + contenuto + ", disegnati sulle vigne delimitate dall’INAO; " if nc else "Non ci sono AOC comunali né grands crus: ") +
                      "le " + str(nr) + " AOC regionali, in blu, coprono la zona e sono disegnate solo nella parte che vi cade. La zona comprende " + str(len(comuni_z)) +
                      " comuni con vigne AOC di Borgogna, segnati dalle linee sottili."),
            "nota": ("Le zone delle AOC sono le vigne delimitate parcella per parcella dall’INAO. I confini della zona seguono quelli dei comuni (vedi la mappa d’insieme). " +
                     G.NOTA_DEM.replace(" (700 in Corsica)", "")),
            "fonti": FONTE_ZONE + G.FONTI_BASE + G.FONTE_DEM + "; fiumi e laghi Natural Earth (pubblico dominio).",
        }
        print(z, "AOC", len(Zt), "com", nc, "gc", ng, "reg", nr)
    for k, d in uscite.items():
        s = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
        assert "\\" not in s
        open(OUT + k + ".json", "w").write(s)
        print(k, len(s))
    json.dump({k: v for k, v in zona.items()}, open(OUT + "zone-comuni.json", "w"))


if __name__ == "__main__":
    main()
