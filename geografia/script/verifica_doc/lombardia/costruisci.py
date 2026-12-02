import json, sys
sys.path.insert(0,'.')
from zone import *
from zone import _tr
from art3_lom import A, APPROX
from shapely.geometry import box
NOMI={  # chiave dataset -> nome sul sito
"Oltrepò Pavese":"Oltrepò Pavese","Bonarda dell'Oltrepò Pavese":"Bonarda dell'Oltrepò Pavese","Pinot nero dell'Oltrepò Pavese":"Pinot Nero dell'Oltrepò Pavese",
"Oltrepò Pavese Pinot grigio":"Oltrepò Pavese Pinot Grigio","Casteggio":"Casteggio","Buttafuoco dell'Oltrepò Pavese / Buttafuoco":"Buttafuoco dell'Oltrepò Pavese o Buttafuoco",
"Sangue di Giuda / Sangue di Giuda dell'Oltrepò Pavese":"Sangue di Giuda dell'Oltrepò Pavese o Sangue di Giuda","Curtefranca":"Curtefranca",
"San Colombano al Lambro / San Colombano":"San Colombano al Lambro o San Colombano","Garda Colli Mantovani":"Garda Colli Mantovani","Lambrusco Mantovano":"Lambrusco Mantovano",
"Botticino":"Botticino","Cellatica":"Cellatica","Capriano del Colle":"Capriano del Colle","Riviera del Garda Bresciano / Garda Bresciano":"Riviera del Garda Classico",
"San Martino della Battaglia":"San Martino della Battaglia","Garda":"Garda","Lugana":"Lugana","Valtellina rosso / Rosso di Valtellina":"Valtellina Rosso o Rosso di Valtellina",
"Terre del Colleoni / Colleoni":"Terre del Colleoni o Colleoni","Valcalepio":"Valcalepio"}
CV="Canevino e Ruino dal 2019 fanno parte di Colli Verdi, che comprende anche Valverde (fuori zona): la mappa colora tutto Colli Verdi"
AP="Zona disegnata in modo approssimato: il disciplinare la descrive con una linea di confine (strade, torrenti, quote) e non con un elenco di comuni; la mappa colora per intero i comuni che la linea tocca, quindi la zona appare più ampia di quella reale."
PESCH="Comprende anche Peschiera del Garda, in provincia di Verona (Veneto): la zona è disegnata intera, anche fuori dal confine della Lombardia."
NOTE={"Oltrepò Pavese":CV,"Bonarda dell'Oltrepò Pavese":CV,"Pinot Nero dell'Oltrepò Pavese":CV,"Oltrepò Pavese Pinot Grigio":CV,
"Riviera del Garda Classico":"Comprende la sottozona Valtènesi (rosso e Chiaretto), che dal 2024 fa parte di questa DOC.",
"San Martino della Battaglia":PESCH,
"Garda":"La DOC continua in Veneto, sulle colline veronesi fino a Soave: la zona è disegnata intera (46 comuni in provincia di Verona), anche fuori dal confine della Lombardia. Castenedolo è entrato nella zona nel 2025.",
"Lugana":AP+" "+PESCH,
"Sangue di Giuda dell'Oltrepò Pavese o Sangue di Giuda":AP,
"Lambrusco Mantovano":AP+" Nell'area Viadanese-Sabbionetano non abbiamo potuto verificare il tracciato del canale Acque Alte, che segna il confine a nord.",
"Valtellina Rosso o Rosso di Valtellina":"Zona disegnata in modo approssimato: il disciplinare comprende i versanti tra la statale 38 e i 700 metri da Ardenno a Tirano sulla destra dell'Adda, più Piateda, Ponte in Valtellina, Albosaggia e Stazzona di Villa di Tirano; la mappa colora per intero i comuni interessati, quindi la zona appare più ampia di quella reale.",
"Valcalepio":AP}
import unicodedata,re
def slug(s):
    s=unicodedata.normalize("NFD",s.lower().replace("’","-").replace("'","-")); s="".join(c for c in s if unicodedata.category(c)!="Mn"); return re.sub("[^a-z0-9]+","-",s).strip("-")
L=json.load(open('/home/claude/repo/geografia/lombardia.json'))
docg=[z for z in L['zone'] if z['tipo']=='DOCG']
V=json.load(open('/home/claude/repo/geografia/script/verifiche.json'))
gem=[]
for z in docg:
    v=V[z['nome']]; pz=v.get('parziali') if isinstance(v.get('parziali'),list) else []
    g,pr=geom(v['comuni']+pz); gem.append((frozenset(c['p']['name'] for c in pr),g,z))
nuove=[]
for k,nome in NOMI.items():
    lista=A.get(k) or APPROX[k]
    g,pr=geom(lista); lx,ly=P.punto(g)
    z={"id":slug(nome),"nome":nome,"tipo":"DOC","ancora":None,"province":sorted({c['p']['prov_name'] for c in pr}),"n_comuni":len(pr),
       "disciplinare":None,"fonte":"disciplinare MASAF, art. 3 (archivio Vini DOP, consultato il 2 dicembre 2026)","nota":NOTE.get(nome),
       "appr":k in APPROX,"lx":lx,"ly":ly,"ar":round(P.p(g).area),"ha":int(round(_tr(laea,g).area/10000,-2)),"d":P.path(g,0.9,0,0.3)}
    z["appr"]= k in APPROX
    nuove.append(z); gem.append((frozenset(c['p']['name'] for c in pr),g,z))
# etichette delle zone con gli stessi comuni (come punti_gemelli in geo_italia.py)
gr={}
for ch,g,z in gem: gr.setdefault(ch,[]).append((g,z))
for lst in gr.values():
    if len(lst)<2: continue
    gp=P.p(lst[0][0]); x0,y0,x1,y1=gp.bounds; k=len(lst)
    for i,(g,z) in enumerate(lst):
        f=gp.intersection(box(x0,y0+(y1-y0)*i/k,x1,y0+(y1-y0)*(i+1)/k)); q=max(getattr(f,"geoms",[f]),key=lambda a:a.area); pt=polylabel(q,0.3)
        z["lx"],z["ly"]=round(pt.x,1),round(pt.y,1)
    print("gemelli:",[z['nome'] for g,z in lst])
L['zone']=sorted(docg+nuove,key=lambda z:z['nome'].lower())
L['conteggi']['doc']=len(nuove)
L['intro']=("Sulla mappa ci sono le 5 DOCG e le "+str(len(nuove))+" DOC della Lombardia, con i comuni controllati sull’articolo 3 del disciplinare. "
 "Le zone si sovrappongono spesso: i comuni dell’Oltrepò Pavese, per esempio, valgono per la DOCG del metodo classico e per quattro DOC. Per questo conviene guardarle una alla volta. "
 "Garda, Lugana e San Martino della Battaglia continuano in Veneto e sono disegnate intere. "
 "Le zone delle DOCG Sforzato di Valtellina e Valtellina Superiore e di cinque DOC (Lambrusco Mantovano, Lugana, Sangue di Giuda, Valcalepio e Valtellina Rosso) sono disegnate in modo approssimato, con il bordo tratteggiato: il disciplinare le descrive con una linea di confine (strade, fiumi, quote) e la mappa colora per intero i comuni che toccano.")
L['fonti']=L['fonti'].replace("elenchi dei comuni nei disciplinari di produzione (art. 3);","elenchi dei comuni nei disciplinari di produzione (art. 3; per le DOC l’archivio dei disciplinari del MASAF, controllati il 2 dicembre 2026);")
s=json.dumps(L,ensure_ascii=False,separators=(",",":")); assert "\\" not in s
open('lombardia-nuovo.json','w').write(s)
for z in nuove: print(z['nome'],z['n_comuni'],z['province'],z['appr'],z['ar'],z['ha'])
import re as _r
xs=[int(m) for z in nuove for m in _r.findall(r'[ML](\d+) ',z['d'])]; print('max x',max(xs),'viewBox',L['viewBox'],'byte',len(s))
