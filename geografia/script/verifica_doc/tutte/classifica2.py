from base import *
import json,collections
FUS=json.load(open('fusioni.json'))
def pn(s):
    s=piatto(s)
    s=re.sub(r"\b(sant|santa|santo|san|ss|st)\b",' s ',s)
    s=s.replace("'",' ')
    s=re.sub(r'\b(d|l|dell|dall|nell|all|sull)\b',' ',s)
    return ' '+re.sub(r'\s+',' ',s).strip()+' '
BYNAME={c['name']:c for c in COM}
FORME={}
def add(reg,f,c):
    f=pn(f).strip()
    if f: FORME.setdefault(reg,[]).append((f,c))
import collections as _col
_short=_col.defaultdict(list)
_STOPS=set('isola colle colli monte monti castel castello castelnuovo villa borgo s ponte montagna rocca torre serra fossato terre valle val casal casale porto poggio pieve sasso santo cima campo capo fonte bagno bagni lago marina terra tre san sant'.split())
for c in COM:
    for part in re.split(r'/| - |(?<=[a-zàèéìòù])-(?=[A-Z])',c['name']):
        add(c['reg'],part,c)
        f=pn(part).strip()
        if ' ' in f: FORME.setdefault(c['reg'],[]).append((f.replace(' ',''),c))
        if 'sulla strada del vino' in part: add(c['reg'],part.split(' sulla strada')[0],c)
        m=re.match(r"(.+?) (in|di|del|della|dei|sul|sulla|al|alla|nel|ne|d|de) ",pn(part).strip()+' ')
        if m and len(m.group(1))>=5 and m.group(1).split()[0] not in _STOPS and m.group(1) not in _STOPS: _short[(c['reg'],m.group(1))].append(c)
for (reg,f),cs in _short.items():
    if len({x['name'] for x in cs})==1 and not any(ff==f for ff,_ in FORME.get(reg,[])): FORME[reg].append((f,cs[0]))
for k,v in FUS.items():
    c=[x for x in COM if x['name']==v['new']][0]; add(c['reg'],v['old'],c)
PROV={}
for c in COM: PROV.setdefault(pn(c['prov']).strip(),[]).append(c)
VICINI={1:[2,3,7],2:[1],3:[1,4,5,8],4:[3,5],5:[3,4,6,8],6:[5],7:[1,8,9],8:[3,5,7,9,11],9:[7,8,10,11,12],10:[9,11,12],11:[8,9,10,12,13],12:[9,10,11,13,14,15],13:[11,12,14],14:[12,13,15,16],15:[12,14,16,17],16:[14,15,17],17:[15,16,18],18:[17,19],19:[18],20:[]}
STOP=re.compile(r"(tale|la|detta|questa) zona (e|risulta|viene|resta)? ?(cosi |come segue )?delimitat|cosi delimitat|delimitata come segue|delimitata dalla seguente|cosi circoscritt|la linea di delimitazione|il limite (della zona )?(parte|inizia)|partendo da|delimitazione (della zona )?(e|parte|inizia)")
PROVRE=re.compile(r"(provinc\w*|citta metropolitana) (di )?((?:[a-z]+ ){1,4}?)(?=e |ed |nonche|comprende|in |per |,|;|\.|$)")
def cerca(a,cand):
    tr={}; tutte=[(f,c) for g in cand for f,c in FORME[g] if len(f)>=3]
    tutte.sort(key=lambda x:-len(x[0]))
    for f,c in tutte:
        if ' '+f+' ' in a:
            tr[c['name']+'|'+str(c['reg'])]=c
            a=a.replace(' '+f+' ',' # # ')
    return tr
def lista_di(t):
    full=pn(art3(t)); m=STOP.search(full); return full,(full[:m.start()] if m else full),bool(m)
def togli_prov(s):
    # elimina 'provincia di X' / 'province di X, Y e Z' per non contare i capoluoghi
    s=re.sub(r"(provinc\w*|citta metropolitana|regione|comprensorio|valle|val|fiume|torrente|lago|monte|monti) (di |del |della |dei |delle )?((?:[a-z]+ ){1,3}?)(?=(?:e |ed |o |,? ?[a-z]+ ?(?:e|,) )?)",lambda m: m.group(1)+' X ',s)
    return s
def analizza(t,regs,ds):
    cand=set(regs)|{v for g in regs for v in VICINI[g]}
    full,lista,stop=lista_di(t)
    prov_intere=[]
    for pm in re.finditer(r"(intero|intera|tutto il) (territori\w* )?(amministrativ\w+ )?(delle|della|di) provinc\w+ (di )?([a-z ]{3,120})",lista):
        tail=pm.group(6)[:70]
        for p,cs in PROV.items():
            if len(p)>3 and re.search(r'\b'+re.escape(p)+r'\b',tail): prov_intere.append(p)
    dich=cerca(togli_prov(lista),cand)
    exp=set(dich)
    for p in prov_intere: exp|={c['name']+'|'+str(c['reg']) for c in PROV[p]}
    dset=set()
    if ds:
        v=DS[ds]; cs,_=localizza(v['communes'],v['lat'],v['lon']); dset={c['name']+'|'+str(c['reg']) for c in cs}
    return {'file':t,'regs':sorted(regs),'ds':ds,'n_ds':len(dset),'n_dich':len(dich),'prov_intere':sorted(set(prov_intere)),'solo_ds':sorted(dset-exp),'solo_dich':sorted(exp-dset),'stop':stop,'exp':sorted(exp)}
if __name__=='__main__':
    rows=json.load(open('master.json')); out=[]
    for r in rows:
        if r['tipo']!='DOC' or not r['ds']: continue
        regs={int(k) for k in r['regs']}
        if not regs or regs<={1,3}: continue
        o=analizza(r['file'],regs,r['ds'])
        o['cat']='ok' if not o['solo_ds'] and not o['solo_dich'] else ('confini' if o['n_dich']<=2 and not o['prov_intere'] else 'diff')
        out.append(o)
    json.dump(out,open('classifica.json','w'),ensure_ascii=False,indent=0)
    print(collections.Counter(o['cat'] for o in out))
    c=collections.Counter()
    for x in out:
        if x['cat']!='diff': continue
        for s in x['solo_ds']: c['DS '+s]+=1
        for s in x['solo_dich']: c['T '+s]+=1
    print(c.most_common(40))
