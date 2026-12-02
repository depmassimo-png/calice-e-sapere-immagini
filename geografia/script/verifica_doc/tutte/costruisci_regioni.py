import json, math, re, sys, unicodedata
sys.path.insert(0,'/home/claude/lom'); sys.path.insert(0,'/home/claude/tutte')
from finale import *
from shapely.geometry import shape, box
from shapely.ops import unary_union, polylabel
from shapely import affinity
from shapely.ops import transform as _tr
from pyproj import Transformer
laea=Transformer.from_crs("EPSG:4326","EPSG:3035",always_xy=True).transform
REGF={f["properties"]["reg_istat_code_num"]:shape(f["geometry"]).buffer(0) for f in json.load(open("/home/claude/ext/dati/limits_IT_regions.geojson"))["features"]}
NOMEREG={2:"Valle d’Aosta",4:"Trentino-Alto Adige",5:"Veneto",6:"Friuli Venezia Giulia",7:"Liguria",8:"Emilia-Romagna",9:"Toscana",10:"Umbria",11:"Marche",12:"Lazio",13:"Abruzzo",14:"Molise",15:"Campania",16:"Puglia",17:"Basilicata",18:"Calabria",19:"Sicilia",20:"Sardegna",1:"Piemonte",3:"Lombardia"}
SLUG={2:'valle-d-aosta',4:'trentino-alto-adige',7:'liguria',14:'molise',5:'veneto',6:'friuli-venezia-giulia',8:'emilia-romagna',9:'toscana',10:'umbria',11:'marche',12:'lazio',13:'abruzzo',15:'campania',16:'puglia',17:'basilicata',18:'calabria',19:'sicilia',20:'sardegna',3:'lombardia'}
class PR:
    def __init__(s,area,W,lat0):
        s.minx,s.miny,s.maxx,s.maxy=area.bounds; s.K=math.cos(math.radians(lat0)); s.s=W/((s.maxx-s.minx)*s.K); s.W=W; s.H=(s.maxy-s.miny)*s.s; s.PAD=8
    def p(s,g):
        g=affinity.translate(g,-s.minx,-s.maxy); g=affinity.scale(g,s.K*s.s,-s.s,origin=(0,0)); return affinity.translate(g,s.PAD,s.PAD)
    def vb(s): return "0 0 %d %d"%(round(s.W+2*s.PAD),round(s.H+2*s.PAD))
    def path(s,g,tol=0.9,minarea=0.3,clip=None):
        g=s.p(g)
        if clip is not None: g=g.intersection(clip)
        g=g.simplify(tol,preserve_topology=True); parti=[]
        for q in ([g] if g.geom_type=="Polygon" else list(getattr(g,"geoms",[]))):
            if q.geom_type!="Polygon" or q.area<minarea: continue
            for a in [q.exterior]+list(q.interiors):
                pts=list(a.coords)[:-1]
                if len(pts)<3: continue
                parti.append("M"+"L".join("%d %d"%(round(x),round(y)) for x,y in pts)+"Z")
        return "".join(parti)
    def punto(s,g,clip=None):
        gp=s.p(g)
        if clip is not None: gp=gp.intersection(clip)
        q=max(getattr(gp,"geoms",[gp]),key=lambda a:a.area); pt=polylabel(q,0.3); return round(pt.x,1),round(pt.y,1)
def slug(s):
    s=unicodedata.normalize("NFD",s.lower().replace("’","-").replace("'","-")); s="".join(ch for ch in s if unicodedata.category(ch)!="Mn"); return re.sub("[^a-z0-9]+","-",s).strip("-")
NOMEDOC={'Casavecchia di Pomtelatone':'Casavecchia di Pontelatone','Golfo del Tigullio-Portofino o  Portofino':'Golfo del Tigullio-Portofino o Portofino',
 'Friuli o Friuli Venezia Giulia - Furlanija» o «Furlanija Julijska krajina':'Friuli o Friuli Venezia Giulia','Emilia-Romagna':'Emilia-Romagna',"Valle d'Aosta o Vallee d'Aoste":"Valle d'Aosta o Vallée d'Aoste"}
def nome_doc(t): return NOMEDOC.get(t,t.strip())
AP="Zona disegnata in modo approssimato: il disciplinare la descrive con una linea di confine (strade, torrenti, quote) e non con un elenco di comuni; la mappa colora per intero i comuni che la linea tocca, quindi la zona appare più ampia di quella reale."
VER=json.load(open('/home/claude/calice-e-sapere-immagini/geografia/script/verifiche.json'))
def costruisci(code):
    sl=SLUG[code]; fn=f'/home/claude/calice-e-sapere-immagini/geografia/{sl}.json'
    L=json.load(open(fn)); area=REGF[code]; P=PR(area,520.0,(area.bounds[1]+area.bounds[3])/2)
    assert P.vb()==L['viewBox'],(sl,P.vb(),L['viewBox'])
    W,H=[float(x) for x in L['viewBox'].split()[2:]]; frame=box(0,0,W,H)
    docg=[z for z in L['zone'] if z['tipo']=='DOCG']
    gem=[]; prova=[]
    for z in docg:
        v=VER.get(z['nome'])
        if not v: prova.append((z['nome'],'nessuna verifica')); continue
        pz=v.get('parziali') if isinstance(v.get('parziali'),list) else []
        try:
            cs=[]
            for n in v['comuni']+pz:
                k=ALIAS_DS.get(norm(n),norm(n)); m=[c for c in BYK.get(k,[]) if c['reg']==code] or BYK.get(k,[])
                if not m:
                    F=json.load(open('/home/claude/tutte/fusioni.json'))
                    if k in F: m=[c for c in COM if c['name']==F[k]['new']]
                if m and m[0] not in cs: cs.append(m[0])
            g=unary_union([c['g'] for c in cs])
            ok=P.path(g)==z['d']
        except Exception as e: ok=False
        prova.append((z['nome'],ok))
        if ok: gem.append((frozenset(c['name'] for c in cs),g,z))
    nuove=[]
    for t in tutte_doc():
        if t=='Piemonte': continue
        cs=lista(t)
        if cs is None: continue
        regs=sorted({c['reg'] for c in cs})
        if code not in regs: continue
        g=unary_union([c['g'] for c in cs]); nome=nome_doc(t)
        altre=[NOMEREG[r] for r in regs if r!=code]
        note=[]
        if t in APPR: note.append(AP)
        if altre: note.append("La DOC continua in "+" e ".join(altre)+": la zona è disegnata intera, anche dove esce dal confine "+L['prep']+".")
        z={"id":slug(nome),"nome":nome,"tipo":"DOC","ancora":None,"province":sorted({c['prov'] for c in cs}),"n_comuni":len(cs),"disciplinare":None,
           "fonte":"disciplinare MASAF, art. 3 (archivio Vini DOP, consultato il 2 dicembre 2026)","nota":" ".join(note) or None,"appr":t in APPR,
           "ar":round(P.p(g).intersection(frame).area),"ha":int(round(_tr(laea,g).area/10000,-2)),"d":P.path(g,clip=frame)}
        z["lx"],z["ly"]=P.punto(g,clip=frame)
        if not z['d']: continue
        nuove.append(z); gem.append((frozenset(c['name'] for c in cs),g,z))
    ids=[z['id'] for z in docg+nuove]; assert len(ids)==len(set(ids)),sl
    gr={}
    for ch,g,z in gem: gr.setdefault(ch,[]).append((g,z))
    for lst in gr.values():
        if len(lst)<2: continue
        gp=P.p(lst[0][0]).intersection(frame); x0,y0,x1,y1=gp.bounds; k=len(lst)
        for i,(g,z) in enumerate(lst):
            f=gp.intersection(box(x0,y0+(y1-y0)*i/k,x1,y0+(y1-y0)*(i+1)/k)); q=max(getattr(f,"geoms",[f]),key=lambda a:a.area); pt=polylabel(q,0.3)
            z["lx"],z["ly"]=round(pt.x,1),round(pt.y,1)
    L['zone']=sorted(docg+nuove,key=lambda z:z['nome'].lower())
    L['conteggi']['doc']=len(nuove)
    appr=[z['nome'] for z in nuove if z['appr']]
    inter=[z['nome'] for z in nuove if z['nota'] and 'continua in' in z['nota']]
    intro=L['intro'].replace(" Le DOC si aggiungeranno più avanti.","")
    intro=intro.replace("Sulla mappa ci sono le DOCG "+L['prep']+" di cui abbiamo controllato i comuni sull’articolo 3 del disciplinare.",
        ("Sulla mappa c’è " if len(docg)+len(nuove)==1 else "Sulla mappa ci sono ")+("" if len(docg)==0 else ("l’unica DOCG" if len(docg)==1 else "le "+str(len(docg))+" DOCG")+" e ")+("l’unica DOC" if len(nuove)==1 else "le "+str(len(nuove))+" DOC")+" "+L['prep']+", con i comuni controllati sull’articolo 3 del disciplinare.")
    if len(docg)+len(nuove)>1: intro+=" Le zone si sovrappongono spesso: conviene guardarle una alla volta."
    if inter: intro+=" "+("La DOC " if len(inter)==1 else "Le DOC ")+", ".join(inter[:-1])+(" e " if len(inter)>1 else "")+inter[-1]+(" continua" if len(inter)==1 else " continuano")+" in altre regioni "+("ed è disegnata intera" if len(inter)==1 else "e sono disegnate intere")+"."
    if appr: intro+=" "+("La DOC " if len(appr)==1 else "Le DOC ")+", ".join(appr[:-1])+(" e " if len(appr)>1 else "")+appr[-1]+(" è disegnata" if len(appr)==1 else " sono disegnate")+" in modo approssimato, con il bordo tratteggiato."
    L['intro']=intro
    if "per le DOC l’archivio" not in L['fonti']:
        L['fonti']=L['fonti'].replace("elenchi dei comuni nei disciplinari di produzione (art. 3);","elenchi dei comuni nei disciplinari di produzione (art. 3; per le DOC l’archivio dei disciplinari del MASAF, controllati il 2 dicembre 2026);")
    s=json.dumps(L,ensure_ascii=False,separators=(",",":")); assert "\\" not in s
    open(fn,'w').write(s)
    return sl,len(docg),len(nuove),len(s),prova
if __name__=='__main__':
    for code in [5,6,8,9,10,11,12,13,15,16,17,18,19,20]:
        sl,a,b,n,prova=costruisci(code)
        print(sl,'DOCG',a,'DOC',b,'byte',n,'riproduzione DOCG',[p for p in prova if p[1] is not True])
