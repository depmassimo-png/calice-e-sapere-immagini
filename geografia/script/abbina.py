import json,re,unicodedata,sys
sys.path.insert(0,'/home/claude/italia')
from catalogo import CAT
det=json.load(open('/home/claude/ext/owa/web/data/details-it.json'))
det={k:v for k,v in det.items() if 'official_name' in v and k.startswith('it-eupdo-PDO')}
def n(s):
    s=unicodedata.normalize('NFD',s.lower().replace('’',"'")); s=''.join(c for c in s if unicodedata.category(c)!='Mn'); return re.sub('[^a-z]','',s)
idx={}
for k,v in det.items(): idx.setdefault(n(v['official_name']),[]).append(k)
MAN={"Asti e Moscato d’Asti":"Asti","Asolo Prosecco":"Colli Asolani - Prosecco / Asolo - Prosecco","Bagnoli Friularo":"Bagnoli Friularo / Friularo di Bagnoli",
"Colli Euganei Fior d'Arancio":"Colli Euganei Fior d'Arancio / Fior d'Arancio Colli Euganei","Conegliano Valdobbiadene Prosecco":"Conegliano Valdobbiadene - Prosecco / Valdobbiadene - Prosecco / Conegliano - Prosecco",
"Montello":"Montello Rosso / Montello","Piave Malanotte":"Piave Malanotte / Malanotte del Piave","Colli Bolognesi Pignoletto":"Colli Bolognesi Classico Pignoletto",
"Elba Aleatico Passito":"Elba Aleatico Passito / Aleatico Passito dell'Elba","Val di Cornia Rosso":"Val di Cornia Rosso / Rosso della Val di Cornia",
"Colline Teramane Montepulciano d’Abruzzo":"Montepulciano d'Abruzzo Colline Teramane","Brachetto d’Acqui o Acqui":"Brachetto d'Acqui / Acqui",
"Dolcetto di Diano d’Alba o Diano d’Alba":"Dolcetto di Diano d'Alba / Diano d'Alba","Dolcetto di Ovada Superiore o Ovada":"Dolcetto di Ovada Superiore / Ovada",
"Erbaluce di Caluso o Caluso":"Erbaluce di Caluso / Caluso","Gavi o Cortese di Gavi":"Gavi / Cortese di Gavi"}
out=[]
for r,l in CAT.items():
    for d in l:
        on=MAN.get(d)
        ks=idx.get(n(on),[]) if on else [k for kk in [n(d.replace(' o ',' / '))]+[n(x) for x in d.split(' o ')] for k in idx.get(kk,[])]
        ks=sorted(set(ks))
        e={"regione":r,"nome":d}
        if ks:
            v=det[ks[0]]; e.update(pdo=ks[0][9:],ufficiale=v['official_name'],comuni=v['communes'],n=len(v['communes']))
        out.append(e)
json.dump(out,open('docg.json','w'),ensure_ascii=False,indent=0)
for e in out: print(e['regione'][:10],'|',e['nome'],'|',e.get('pdo'),e.get('n'))
