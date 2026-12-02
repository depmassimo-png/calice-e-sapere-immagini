from classifica2 import *
import json,collections
rows=json.load(open('master.json'))
STOPW={'monte','santa','villa','castel','castello','borgo','valle','terme','sopra','sotto','superiore','inferiore','marina','montagna','strada','vino','della','delle','degli','abruzzi','abruzzo','italia','calabro','sicula','sardo','romano','veneto','vicentino','trevigiano','veronese','friuli','alta','basso','bassa','alto','nuovo','nuova','vecchio','vecchia','grande','piccolo','mare','lago','fiume'}
def chiave(nome):
    ws=[w for w in pn(nome.split('|')[0].split('/')[0]).split() if len(w)>=4 and w not in STOPW]
    return ws
out=[]
for r in rows:
    if r['tipo']!='DOC' or not r['ds']: continue
    regs={int(k) for k in r['regs']}
    if not regs or regs<={1,3}: continue
    o=analizza(r['file'],regs,r['ds'])
    full,lista,_=lista_di(r['file'])
    # recupero dei nomi scritti in modo diverso: tutte le parole significative del nome compaiono nel testo
    rec=[s for s in o['solo_ds'] if chiave(s) and all(' '+w+' ' in full for w in chiave(s))]
    o['solo_ds']=[s for s in o['solo_ds'] if s not in rec]; o['recuperati']=rec
    o['cat']='ok' if not o['solo_ds'] and not o['solo_dich'] else ('confini' if o['n_dich']<=2 and not o['prov_intere'] else 'diff')
    out.append(o)
json.dump(out,open('classifica.json','w'),ensure_ascii=False,indent=0)
print(collections.Counter(o['cat'] for o in out))
