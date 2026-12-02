from classifica2 import *
import json
ROWS={r['file']:r for r in json.load(open('master.json'))}
def reg_tutta(*rs): return [c for c in COM if c['reg'] in rs]
def prov(*ps): return [c for c in COM if c['prov'] in ps]
def nomi(reg,*ns):
    out=[]
    for n in ns:
        k=norm(n); cs=[c for c in COM if (c['k']==k or c['k2']==k) and (reg is None or c['reg'] in (reg if isinstance(reg,tuple) else (reg,)))]
        assert len(cs)==1,(n,len(cs)); out+=cs
    return out
CHIETI15="Carunchio, Civitella Messer Raimondo, Dogliola, Fara San Martino, Gessopalena, Guilmi, Lama dei Peligni, Liscia, Palombaro, Pennapiedimonte, Pretoro, Rapino, Roccascalegna, Tornareccio, Tufillo".split(', ')
FIX={
 'Abruzzo':{'add':['Cocullo']},
 "Cerasuolo d'Abruzzo":{'add':CHIETI15},
 "Montepulciano d'Abruzzo":{'add':CHIETI15},
 "Trebbiano d'Abruzzo":{'add':CHIETI15,'del':['Fagnano Alto','Gagliano Aterno','Morino']},
 "Alto Adige o dell'Alto Adige":{'add':['Laives/Leifers']},
 "Cacc'e mmitte di Lucera":{'del':['Pietramontecorvino']},
 'Cilento':{'del':['Orria']},
 "Colli d'Imola":{'add':['Fontanelice']},
 'Etna':{'add':['Ragalna'],'del':['Paternò']},
 'Gutturnio':{'add':['Ziano Piacentino']},
 'Lambrusco di Sorbara':{'add':['Campogalliano']},
 'Martina o Martina Franca':{'del':['Massafra']},
 'Girò di Cagliari':{'add':['Boroneddu']},'Nasco di Cagliari':{'add':['Boroneddu']},'Nuragus di Cagliari':{'add':['Boroneddu']},
 'Gioia del Colle':{'add':['Altamura']},
 'San Severo':{'del':['Pietramontecorvino']},
 'Tavoliere delle Puglie o Tavoliere':{'del':['Pietramontecorvino','San Giovanni Rotondo']},
 'Valdadige o Etschtaler':{'del':['Fiè allo Sciliar/Völs am Schlern']},
 'Vesuvio':{'add':['Massa di Somma']},
 'Vigneti della Serenissima o Serenissima':{'del':['Avio','Caneva']},
 'Trentino':{'add':['Comano Terme']},
}
DERIV={
 'Aleatico di Puglia':lambda: reg_tutta(16),
 'Cannonau di Sardegna':lambda: reg_tutta(20),'Monica di Sardegna':lambda: reg_tutta(20),'Moscato di Sardegna':lambda: reg_tutta(20),
 'Vermentino di Sardegna':lambda: reg_tutta(20),'Sardegna Semidano':lambda: reg_tutta(20),'Sicilia':lambda: reg_tutta(19),
 'Falerio':lambda: prov('Ascoli Piceno','Fermo'),
 'Prosecco':lambda: prov('Belluno','Gorizia','Padova','Pordenone','Treviso','Trieste','Udine','Venezia','Vicenza'),
 'delle Venezie':lambda: prov('Trento')+reg_tutta(5,6),
 'Rimini':lambda: [c for c in prov('Rimini') if c['name']!='Bellaria-Igea Marina'],
 'Elba':lambda: nomi(9,'Campo nell\'Elba','Capoliveri','Marciana','Marciana Marina','Porto Azzurro','Portoferraio','Rio'),
 'Capri':lambda: nomi(15,'Capri','Anacapri'),
 'Malvasia delle Lipari':lambda: nomi(19,'Lipari','Leni','Malfa','Santa Marina Salina'),
 'Marsala':lambda: [c for c in prov('Trapani') if c['name'] not in ('Pantelleria','Favignana','Alcamo')],
 'Colli Maceratesi':lambda: prov('Macerata')+nomi(11,'Loreto'),
 'Colli Piacentini':lambda: nomi(8,'Alta Val Tidone','Pianello Val Tidone','Piozzano','Ziano Piacentino','Agazzano','Alseno','Bettola','Bobbio','Borgonovo Val Tidone','Carpaneto Piacentino',"Castell'Arquato",'Castel San Giovanni','Coli','Gazzola','Gropparello',"Lugagnano Val d'Arda",'Ponte dell\'Olio','Rivergaro','San Giorgio Piacentino','Travo','Vernasca','Vigolzone'),
 'Garda':'LOMB','Lugana':'LOMB','San Martino della Battaglia':'LOMB',
}
APPR={'Collio Goriziano o Collio','Friuli Colli Orientali','Golfo del Tigullio-Portofino o  Portofino','Rosso Piceno o Piceno','Verdicchio dei Castelli di Jesi',
      'Vigneti della Serenissima o Serenissima',"Colli dell'Etruria Centrale",'Vin Santo del Chianti','Lugana'}
def lista(t):
    if t in DERIV:
        d=DERIV[t]
        if d=='LOMB': return None
        return d()
    r=ROWS[t]; v=DS[r['ds']]; cs,manca=localizza(v['communes'],v['lat'],v['lon'])
    f=FIX.get(t,{})
    regs={c['reg'] for c in cs}
    for n in f.get('del',[]): 
        before=len(cs); cs=[c for c in cs if c['name']!=n]; assert len(cs)<before,(t,n)
    for n in f.get('add',[]):
        cs+= [x for x in nomi(tuple(regs),n) if x not in cs]
    return cs
ER=json.load(open('/home/claude/tutte/emilia_romagna_doc.json'))+['Monte San Pietro']
DERIV['Emilia-Romagna']=lambda: nomi(8,*ER)
def tutte_doc():
    o=json.load(open('/home/claude/tutte/classifica.json'))
    return [x['file'] for x in o]+['Emilia-Romagna']
import sys as _s; _s.path.insert(0,'/home/claude/lom')
import art3_lom as _L
def _lomb(lst):
    out=[]
    for n in lst:
        k=norm(n); k={'puegnagosulgarda':'puegnagodelgarda'}.get(k,k)
        m=[c for c in COM if (c['k']==k or c['k2']==k) and c['reg'] in (3,5)]
        assert len(m)==1,(n,len(m)); out.append(m[0])
    return out
DERIV['Garda']=lambda: _lomb(_L.A['Garda'])
DERIV['San Martino della Battaglia']=lambda: _lomb(_L.A['San Martino della Battaglia'])
DERIV['Lugana']=lambda: _lomb(_L.APPROX['Lugana'])
