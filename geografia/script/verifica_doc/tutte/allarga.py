"""Mappe allargate (decisione di Massimo, 2/12/2026): le DOC che continuano in un'altra regione si disegnano intere
e il riquadro della mappa si allarga fino a contenerle. Nella parte aggiunta si disegna il terreno (modello Copernicus GLO-90,
soglia della montagna della regione a cui appartiene la parte) e si ricalcolano fiumi e laghi.
I disegni gia' presenti (contorno, province, terreno, DOCG, DOC) vengono solo spostati e scalati nel nuovo riquadro."""
import json, re, sys
sys.path.insert(0, '/home/claude/calice-e-sapere-immagini/geografia/script')
from costruisci_regioni import *
from nuove_regioni import fiumi_laghi, NORD
from shapely.ops import unary_union, polylabel
from shapely.geometry import box
import dem

OUT = '/home/claude/calice-e-sapere-immagini/geografia/'


def interregionali(code):
    out = []
    for t in tutte_doc():
        if t == 'Piemonte':
            continue
        cs = lista(t)
        if not cs:
            continue
        regs = {c['reg'] for c in cs}
        if code in regs and len(regs) > 1:
            out.append((t, cs))
    return out


def allarga(code):
    sl = SLUG[code]
    fn = OUT + sl + '.json'
    L = json.load(open(fn))
    area = REGF[code]
    P0 = PR(area, 520.0, (area.bounds[1] + area.bounds[3]) / 2)
    assert P0.vb() == L['viewBox'], (sl, P0.vb(), L['viewBox'])
    inter = interregionali(code)
    if not inter:
        return sl, 'nessuna DOC interregionale'
    ext = unary_union([area] + [unary_union([c['g'] for c in cs]) for _, cs in inter]).buffer(0)
    P1 = PR(ext, 520.0, (ext.bounds[1] + ext.bounds[3]) / 2)

    def tr(x, y):
        lon = (x - P0.PAD) / (P0.K * P0.s) + P0.minx
        lat = P0.maxy - (y - P0.PAD) / P0.s
        return P1.PAD + (lon - P1.minx) * P1.K * P1.s, P1.PAD + (P1.maxy - lat) * P1.s

    num = re.compile(r'(-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)')

    def trd(d):
        def f(m):
            x, y = tr(float(m.group(1)), float(m.group(2)))
            if '.' in m.group(0):
                return '%.1f %.1f' % (x, y)
            return '%d %d' % (round(x), round(y))
        return num.sub(f, d)

    rap = (P1.s / P0.s) ** 2 * (P1.K / P0.K)
    L['contorno'] = trd(L['contorno'])
    L['province'] = [trd(p) for p in L['province']]
    L['altimetria'] = {k: trd(v) for k, v in L['altimetria'].items()}
    for c in L['citta']:
        c['x'], c['y'] = [round(v, 1) for v in tr(c['x'], c['y'])]
    for z in L['zone']:
        z['d'] = trd(z['d'])
        z['lx'], z['ly'] = [round(v, 1) for v in tr(z['lx'], z['ly'])]
        z['ar'] = round(z['ar'] * rap)
    # DOC interregionali: ridisegnate intere (prima erano tagliate al bordo della mappa)
    gem = {}
    rifatte = []
    for t, cs in inter:
        nome = nome_doc(t)
        m = [z for z in L['zone'] if z['id'] == slug(nome)]
        assert len(m) == 1, (sl, nome)
        z = m[0]
        g = unary_union([c['g'] for c in cs])
        z['d'] = P1.path(g)
        z['ar'] = round(P1.p(g).area)
        z['lx'], z['ly'] = P1.punto(g)
        gem.setdefault(frozenset(c['name'] for c in cs), []).append((g, z))
        rifatte.append(nome)
    for lst in gem.values():
        if len(lst) < 2:
            continue
        gp = P1.p(lst[0][0]); x0, y0, x1, y1 = gp.bounds; k = len(lst)
        for i, (g, z) in enumerate(lst):
            f = gp.intersection(box(x0, y0 + (y1 - y0) * i / k, x1, y0 + (y1 - y0) * (i + 1) / k))
            q = max(getattr(f, 'geoms', [f]), key=lambda a: a.area); pt = polylabel(q, 0.3)
            z['lx'], z['ly'] = round(pt.x, 1), round(pt.y, 1)
    # terreno della parte fuori regione
    extra = ext.difference(area.buffer(0.0005))
    quote = {}
    for o, go in REGF.items():
        if o == code:
            continue
        part = extra.intersection(go)
        if part.is_empty or part.area < 1e-6:
            continue
        fd, q = dem.fasce(part, 600 if o in NORD else 700)
        quote[NOMEREG[o]] = q
        for k, g in fd.items():
            pth = P1.path(g, 0.9, 1.5)
            if pth:
                L['altimetria'][k] = L['altimetria'].get(k, '') + pth
    L['fiumi'], L['laghi'] = fiumi_laghi(P1, ext)
    L['viewBox'] = P1.vb()
    s = json.dumps(L, ensure_ascii=False, separators=(',', ':'))
    assert '\\' not in s
    open(fn, 'w').write(s)
    return sl, P0.vb(), '->', P1.vb(), rifatte, quote, len(s)


if __name__ == '__main__':
    for code in [int(x) for x in sys.argv[1:]]:
        print(allarga(code))
