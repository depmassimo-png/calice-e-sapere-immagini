import json, math
from shapely.geometry import shape
from shapely.ops import unary_union, polylabel
from shapely import affinity
from confronta import k, ALIAS
from piemonte_doc import TUTTI
ALIAS.update({"camagna":"camagnamonferrato","cerrina":"cerrinamonferrato","ottigliomonferrato":"ottiglio","ozzano":"ozzanomonferrato","ponzano":"ponzanomonferrato","valenzapo":"valenza","fubine":"fubinemonferrato","murisengo":"murisengomonferrato","vistrorio":"valchiusa"})
D="/home/claude/ext/dati/"
reg=[r for r in json.load(open(D+"regioni.geojson"))["features"] if r["properties"]["reg_name"]=="Piemonte"][0]
com=json.load(open(D+"comuni_pie.geojson"))["features"]
PIE=shape(reg["geometry"]).buffer(0)
minx,miny,maxx,maxy=PIE.bounds
K=math.cos(math.radians(45.2)); W=520.0; scala=W/((maxx-minx)*K); PAD=8
def proietta(g):
    g=affinity.translate(g,-minx,-maxy); g=affinity.scale(g,K*scala,-scala,origin=(0,0)); return affinity.translate(g,PAD,PAD)
def percorso(g,tol=0.9):
    g=proietta(g).simplify(tol,preserve_topology=True); parti=[]
    polys=[g] if g.geom_type=="Polygon" else list(getattr(g,"geoms",[]))
    for p in polys:
        if p.geom_type!="Polygon" or p.area<1.5: continue
        for an in [p.exterior]+list(p.interiors):
            pts=list(an.coords)[:-1]
            if len(pts)<3: continue
            s="M"+"L".join("%d %d"%(round(x),round(y)) for x,y in pts)+"Z"
            parti.append(s.replace(".0 "," ").replace(".0L","L").replace(".0Z","Z"))
    return "".join(parti)
def etichetta(g):
    gp=proietta(g); p=max(getattr(gp,"geoms",[gp]),key=lambda q:q.area); pt=polylabel(p,0.5); return round(pt.x,1),round(pt.y,1)
G={}; PROV={}
for c in com:
    kk=k(c['properties']['name']); G[kk]=shape(c['geometry']).buffer(0); PROV[kk]=c['properties']['prov_name']
def zona(nomi):
    ks=[]
    for n in nomi:
        x=k(n)
        assert x in G, n
        if x not in ks: ks.append(x)
    g=unary_union([G[x] for x in ks])
    return g, ks
P="/home/claude/arch/geografia/piemonte.json"
pie=json.load(open(P))
nuove={"Rubino di Cantavenna":["Gabiano","Moncestino","Villamiroglio","Camino"],
       "Piemonte":[x for l in TUTTI.values() for x in l]}
# controllo: la zona attuale della DOC Piemonte si riproduce con i 400 comuni del dataset
dv={z['nome']:z for z in json.load(open('da-verificare.json'))}
for z in pie['zone']:
    if z['nome'] in nuove:
        g0,_=zona(dv[z['nome']]['comuni'])
        print(z['nome'],"riproduzione attuale identica:",percorso(g0)==z['d'])
        g,ks=zona(nuove[z['nome']])
        prima=(z['n_comuni'],len(z['d']),z['ar'],z['province'])
        z['d']=percorso(g); z['n_comuni']=len(ks); z['ar']=round(proietta(g).area)
        z['lx'],z['ly']=etichetta(g); z['province']=sorted({PROV[x] for x in ks})
        print("  prima",prima,"dopo",(z['n_comuni'],len(z['d']),z['ar'],z['province']))
pie['fonti']=pie['fonti']
json.dump(pie,open('/home/claude/pie/piemonte-nuovo.json','w'),ensure_ascii=False,separators=(",",":"))
