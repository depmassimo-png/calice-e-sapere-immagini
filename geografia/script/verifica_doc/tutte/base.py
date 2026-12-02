import json,re,unicodedata,glob,os
from shapely.geometry import shape, Point
D="/home/claude/ext/dati/"
def norm(n):
    n=unicodedata.normalize("NFD",n.lower().replace("’","'"))
    n="".join(c for c in n if unicodedata.category(c)!="Mn"); return re.sub("[^a-z]","",n)
COM=[]
for r in range(1,21):
    for f in json.load(open(D+f"limits_R_{r}_municipalities.geojson"))["features"]:
        p=f["properties"]; g=shape(f["geometry"]).buffer(0)
        COM.append({"name":p["name"],"k":norm(p["name"].split("/")[0]),"k2":norm(p["name"]),"reg":r,"prov":p["prov_name"],"g":g,"c":g.representative_point()})
BYK={}
for c in COM:
    BYK.setdefault(c["k"],[]).append(c)
    if c["k2"]!=c["k"]: BYK.setdefault(c["k2"],[]).append(c)
DS=json.load(open(D+"details-it.json"))
DS={k:v for k,v in DS.items() if 'official_name' in v and 'PDO' in k}
NOMI={}
for k,v in DS.items():
    for part in re.split(r' / ',v['official_name']): NOMI.setdefault(norm(part),k)
TXT=sorted(os.path.basename(f)[:-4] for f in glob.glob('/home/claude/masaf/txt/*.txt'))
def ds_di(t):
    for p in [t]+re.split(r' o | / |, ',t):
        if norm(p) in NOMI: return NOMI[norm(p)]
    return None
MAN={'Casavecchia di Pomtelatone':'Casavecchia di Pontelatone','Cinque Terre e Cinque Terre Sciacchetrà':'Cinque Terre','Colli Bolognesi Pignoletto':'Colli Bolognesi Classico Pignoletto',"Colline Teramane Montepulciano d'Abruzzo":"Montepulciano d'Abruzzo Colline Teramane",'Piave Malanotte Malanotte del Piave disciplinare':'Piave Malanotte','Rimini':'Colli di Rimini','Riviera del Garda Classico':'Riviera del Garda Bresciano','DOC Rubino di Cantavenna':'Rubino di Cantavenna','Ruchè di Castagnole MonferratoDOCG disciplinare di produzione':'Ruchè di Castagnole Monferrato'}
_old=ds_di
def ds_di(t):
    return _old(MAN.get(t,t))
def testo(t): return open('/home/claude/masaf/txt/'+t+'.txt').read()
def tipo(t):
    h=re.sub(r'\s+',' ',testo(t)[:2500]).upper()
    return 'DOCG' if 'GARANTITA' in h else 'DOC'
ALIAS_DS={'popoli':'popoliterme','montagnamontan':'montagnasullastradadelvinomontananderweinstrae'}
def localizza(nomi, lat, lon):
    """nomi del dataset -> comuni ISTAT (disambigua per distanza dal centro della DOP)"""
    p=Point(lon,lat); out=[]; manca=[]
    for n in nomi:
        k=norm(n.split('#')[0]); c=BYK.get(k) or BYK.get(ALIAS_DS.get(k,''))
        if not c:
            try:
                import json as _j; F=_j.load(open('/home/claude/tutte/fusioni.json'))
                if k in F: c=[x for x in COM if x['name']==F[k]['new']]
            except Exception: pass
        if not c: manca.append(n); continue
        out.append(min(c,key=lambda x:x['c'].distance(p)))
    return out,manca
def art3(t):
    x=testo(t)
    m=[a.start() for a in re.finditer(r'(?im)^\s*(articolo|art\.)\s*3\b',x)]
    if not m: m=[a.start() for a in re.finditer(r'(?i)zona di produzione',x)][:1]
    s=m[0] if m else 0
    e=[a.start() for a in re.finditer(r'(?im)^\s*(articolo|art\.)\s*4\b',x) if a.start()>s]
    return x[s:(e[0] if e else s+20000)]
def piatto(s):
    s=s.lower().replace("’","'").replace("`","'")
    s=unicodedata.normalize("NFD",s); s="".join(c for c in s if unicodedata.category(c)!="Mn")
    s=re.sub(r'-\s*\n\s*','',s)
    s=re.sub(r'\bs\.\s*','san ',s); s=re.sub(r'\bsta\.\s*','santa ',s)
    s=re.sub(r"[^a-z']+",' ',s)
    return ' '+re.sub(r'\s+',' ',s)+' '
def forme(c):
    out=set()
    for part in re.split(r'/',c['name']):
        f=piatto(part).strip()
        if f: out.add(f)
    return out
