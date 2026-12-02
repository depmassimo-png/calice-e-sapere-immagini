import json, math, re, unicodedata, sys
from shapely.geometry import shape
from shapely.ops import unary_union, polylabel
from shapely import affinity
from shapely.ops import transform as _tr
from pyproj import Transformer
D="/home/claude/ext/dati/"
def norm(n):
    n=unicodedata.normalize("NFD",n.lower().replace("’","'"))
    n="".join(c for c in n if unicodedata.category(c)!="Mn"); return re.sub("[^a-z]","",n)
ALIAS={"canevino":"colliverdi","ruino":"colliverdi","godiasco":"godiascosaliceterme","rivanazzano":"rivanazzanoterme",
       "puegnagosulgarda":"puegnagodelgarda","tremosine":"tremosinesulgarda"}
COM={}
for r in (3,5):
    for f in json.load(open(D+f"limits_R_{r}_municipalities.geojson"))["features"]:
        COM[norm(f["properties"]["name"])]={"g":shape(f["geometry"]).buffer(0),"p":f["properties"]}
REG=[shape(f["geometry"]).buffer(0) for f in json.load(open(D+"limits_IT_regions.geojson"))["features"] if f["properties"]["reg_istat_code_num"]==3][0]
laea=Transformer.from_crs("EPSG:4326","EPSG:3035",always_xy=True).transform
class PR:
    def __init__(s,area,W,lat0):
        s.minx,s.miny,s.maxx,s.maxy=area.bounds; s.K=math.cos(math.radians(lat0)); s.s=W/((s.maxx-s.minx)*s.K); s.W=W; s.H=(s.maxy-s.miny)*s.s; s.PAD=8
    def p(s,g):
        g=affinity.translate(g,-s.minx,-s.maxy); g=affinity.scale(g,s.K*s.s,-s.s,origin=(0,0)); return affinity.translate(g,s.PAD,s.PAD)
    def vb(s): return "0 0 %d %d"%(round(s.W+2*s.PAD),round(s.H+2*s.PAD))
    def path(s,g,tol=0.9,dec=0,minarea=1.5):
        g=s.p(g).simplify(tol,preserve_topology=True); parti=[]
        for q in ([g] if g.geom_type=="Polygon" else list(getattr(g,"geoms",[]))):
            if q.geom_type!="Polygon" or q.area<minarea: continue
            for a in [q.exterior]+list(q.interiors):
                pts=list(a.coords)[:-1]
                if len(pts)<3: continue
                parti.append("M"+"L".join("%d %d"%(round(x),round(y)) for x,y in pts)+"Z")
        return "".join(parti)
    def punto(s,g):
        gp=s.p(g); q=max(getattr(gp,"geoms",[gp]),key=lambda a:a.area); pt=polylabel(q,0.3); return round(pt.x,1),round(pt.y,1)
P=PR(REG,520.0,(REG.bounds[1]+REG.bounds[3])/2)
def geom(nomi):
    ks=[]
    for n in nomi:
        k=ALIAS.get(norm(n),norm(n))
        assert k in COM,n
        if k not in ks: ks.append(k)
    return unary_union([COM[k]["g"] for k in ks]),[COM[k] for k in ks]
