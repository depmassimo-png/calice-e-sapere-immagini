import json,sys,re,unicodedata
def norm(n):
    n=unicodedata.normalize("NFD",n.lower().replace("’","'"))
    n="".join(c for c in n if unicodedata.category(c)!="Mn")
    n=re.sub(r"\bs\.\s*","san",n)
    return re.sub("[^a-z]","",n)
ALIAS={"castellinaldo":"castellinaldodalba","monta":"montaroero" ,"santastefanoroero":"santostefanoroero","sanvittoriadalba":"santavittoriadalba","sanstefanoroero":"santostefanoroero","sanstefanobelbo":"santostefanobelbo","grana":"granamonferrato","montemagno":"montemagnomonferrato","calliano":"callianomonferrato","casorzo":"casorzomonferrato","camo":"santostefanobelbo","acqui":"acquiterme","lumonferrato":"luecuccaromonferrato","cuccaromonferrato":"luecuccaromonferrato","moransengo":"moransengotonengo","tonengo":"moransengotonengo","murisengo":"murisengomonferrato","castagnolelanze":"castagnoledellelanze","borghettoborbera":"borghettodiborbera","castellania":"castellaniacoppi","mongiardino":"mongiardinoligure","roccaforte":"roccaforteligure","sansebastiano":"sansebastianocurone","gavazzana":"cassanospinola","gattico":"gatticoveruno","veruno":"gatticoveruno","quaregna":"quaregnacerreto","cerretocastello":"quaregnacerreto","viganella":"borgomezzavalle","alicesuperiore":"valdichy","lugnacco":"valdichy","pecco":"valdichy","castellar":"saluzzo"}
def k(n):
    x=norm(n); return ALIAS.get(x,x)
dv={z['nome']:z for z in json.load(open('da-verificare.json'))}
try: R=json.load(open('risultati.json'))
except: R={}
def confronta(nome):
    z=dv[nome]; r=R[nome]
    a={k(x) for x in z['comuni']}; b={k(x) for x in r['comuni']}
    print(nome,"| mappa",len(a),"disciplinare",len(b),"| solo mappa:",sorted(a-b),"| solo disciplinare:",sorted(b-a))
if __name__=="__main__":
    for n in (sys.argv[1:] or R): confronta(n)
