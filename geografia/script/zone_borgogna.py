"""Zone della Borgogna (divisione BIVB): assegna ogni comune con vigne AOC di Borgogna a una zona.
Regole, in ordine: 1) AOC comunali e grands crus della zona; 2) denominazioni complementari dell'AOC Bourgogne;
3) AOC Mâcon in Saône-et-Loire -> Mâconnais; 4) restanti: Yonne -> Chablis e Grand Auxerrois; Côte-d'Or a nord di 47,55° -> Châtillonnais;
gli altri alla zona del comune assegnato piu vicino. Il Rhône (Beaujolais) resta fuori."""
import json, pyogrio, pandas as pd
from shapely.geometry import shape
D = "/home/claude/fr/dati/"
ZONE = [("chablis", "Chablis e Grand Auxerrois"), ("chatillonnais", "Châtillonnais"), ("cote-de-nuits", "Côte de Nuits e Hautes-Côtes de Nuits"),
        ("cote-de-beaune", "Côte de Beaune e Hautes-Côtes de Beaune"), ("cote-chalonnaise", "Côte Chalonnaise e Couchois"), ("maconnais", "Mâconnais")]
AOC_ZONA = {
 "chablis": ["Chablis", "Chablis Grand Cru", "Petit Chablis", "Irancy", "Saint-Bris", "Vézelay"],
 "cote-de-nuits": ["Marsannay", "Fixin", "Gevrey-Chambertin", "Morey-Saint-Denis", "Chambolle-Musigny", "Vougeot", "Vosne-Romanée", "Nuits-Saint-Georges",
   "Côte de Nuits-Villages ou Vins fins de la Côte de Nuits", "Chambertin", "Chambertin-Clos de Bèze", "Chapelle-Chambertin", "Charmes-Chambertin",
   "Griotte-Chambertin", "Latricières-Chambertin", "Mazis-Chambertin", "Mazoyères-Chambertin", "Ruchottes-Chambertin", "Clos de la Roche", "Clos Saint-Denis",
   "Clos de Tart", "Clos des Lambrays", "Bonnes-Mares", "Musigny", "Clos de Vougeot ou Clos Vougeot", "Echezeaux", "Grands-Echezeaux", "Romanée-Conti",
   "La Romanée", "La Tâche", "Richebourg", "Romanée-Saint-Vivant", "La Grande Rue"],
 "cote-de-beaune": ["Ladoix", "Aloxe-Corton", "Pernand-Vergelesses", "Savigny-lès-Beaune", "Chorey-lès-Beaune", "Beaune", "Côte de Beaune", "Pommard", "Volnay",
   "Monthélie", "Auxey-Duresses", "Saint-Romain", "Meursault", "Blagny", "Puligny-Montrachet", "Chassagne-Montrachet", "Saint-Aubin", "Santenay", "Maranges",
   "Côte de Beaune-Villages", "Corton", "Corton-Charlemagne", "Charlemagne", "Montrachet", "Chevalier-Montrachet", "Bâtard-Montrachet",
   "Bienvenues-Bâtard-Montrachet", "Criots-Bâtard-Montrachet"],
 "cote-chalonnaise": ["Bouzeron", "Rully", "Mercurey", "Givry", "Montagny"],
 "maconnais": ["Pouilly-Fuissé", "Pouilly-Loché", "Pouilly-Vinzelles", "Saint-Véran", "Viré-Clessé"],
}
DGC_ZONA = {"Bourgogne Hautes Côtes de Nuits": "cote-de-nuits", "Bourgogne Le Chapitre": "cote-de-nuits", "Bourgogne Montrecul ou Montre-Cul ou En Montre-Cul": "cote-de-nuits",
            "Bourgogne Hautes Côtes de Beaune": "cote-de-beaune", "Bourgogne La Chapelle Notre-Dame": "cote-de-beaune",
            "Bourgogne Côte Chalonnaise": "cote-chalonnaise", "Bourgogne Côtes du Couchois": "cote-chalonnaise",
            "Bourgogne Chitry": "chablis", "Bourgogne Coulanges-la-Vineuse": "chablis", "Bourgogne Côte Saint-Jacques": "chablis",
            "Bourgogne Côtes d'Auxerre": "chablis", "Bourgogne Epineuil": "chablis", "Bourgogne Tonnerre": "chablis"}


def assegna():
    p = pyogrio.read_dataframe(D + "parc/2026-11-30_delim-parcellaire-aoc-shp.shp", read_geometry=False, where="dt IN ('Dijon','Mâcon')")
    p = p[p.insee.str[:2].isin(["21", "71", "89"])]
    a2z = {n: z for z, l in AOC_ZONA.items() for n in l}
    com = {}
    for ins, g in p.groupby("insee"):
        voti = {}
        for r in g.itertuples():
            z = a2z.get(r.app) if r.type_denom == "appellation" else None
            if z: voti[z] = voti.get(z, 0) + 2
        if not voti:
            for r in g.itertuples():
                z = DGC_ZONA.get(r.denom) if r.type_denom != "appellation" else None
                if z: voti[z] = voti.get(z, 0) + 1
        if not voti and ins[:2] == "71" and (g.app == "Mâcon").any():
            voti["maconnais"] = 1
        com[ins] = (max(voti, key=voti.get) if voti else None, g.nomcom.iloc[0])
    return com, p


if __name__ == "__main__":
    com, p = assegna()
    C = {f["properties"]["code"]: f for f in json.load(open(D + "communes.geojson"))["features"]}
    miss = [k for k in com if k not in C]
    print("comuni", len(com), "senza confine", miss)
    rest = {k: v for k, v in com.items() if v[0] is None}
    print("non assegnati", len(rest))
    for k, v in sorted(rest.items()):
        c = shape(C[k]["geometry"]).centroid if k in C else None
        print(k, v[1], c and (round(c.y, 2), round(c.x, 2)), sorted(set(p[p.insee == k].app)))
