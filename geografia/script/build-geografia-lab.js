// Calice e Sapere: sezione "Geografia del vino" (prova nel laboratorio, dal 1 dicembre 2026).
// Crea /geografia-del-vino/<regione> con la mappa delle DOCG e DOC, il rilievo (zone altimetriche ISTAT),
// fiumi, laghi, cime, zoom e nomi dei vini. Dati, script e stile della mappa: archivio GitHub
// depmassimo-png/calice-e-sapere-immagini, cartella geografia/, fissati al commit COMMIT qui sotto.
// Modello della pagina: public/docg/<regione>.html gia' costruita (testata, menu e piede restano quelli del sito).
// Avviato in fondo a build-og.js; il tema (build-tema.js) passa dopo. Esito in /_build/geografia.json.
// Le regioni da costruire sono in geografia/indice.json dell'archivio (slug e pagina modello). Nessun backslash in questo file.
const fs = require("fs");
const path = require("path");
const PUB = "public";
const COMMIT = "bd150eb3d38af2fe9c690ff53fd6b0f021ef7fb5";
const BASE = "https://raw.githubusercontent.com/depmassimo-png/calice-e-sapere-immagini/" + COMMIT + "/geografia/";
const DOMINIO = "https://caliceesapere.it";
const Q = String.fromCharCode(34);
const A = String.fromCharCode(39);
const esito = { commit: COMMIT, pagine: [], file: [], errori: [] };

function esc(s) {
  return String(s).split("&").join("&amp;").split("<").join("&lt;").split(">").join("&gt;").split(Q).join("&quot;").split(A).join("&#39;");
}

function sostituisciTag(html, inizio, fine, nuovo) {
  const a = html.indexOf(inizio);
  if (a < 0) return html;
  const b = html.indexOf(fine, a + inizio.length);
  if (b < 0) return html;
  return html.slice(0, a) + nuovo + html.slice(b + fine.length);
}

function meta(html, attr, nome, valore) {
  const testa = "<meta " + attr + "=" + Q + nome + Q + " content=" + Q;
  const i = html.indexOf(testa);
  if (i < 0) return html;
  const f = html.indexOf(Q, i + testa.length);
  return html.slice(0, i + testa.length) + esc(valore) + html.slice(f);
}

async function scarica(nome) {
  const r = await fetch(BASE + nome);
  if (!r.ok) throw new Error(nome + " non scaricato: " + r.status);
  return await r.text();
}

function svgMappa(d) {
  const p = [];
  p.push("<svg viewBox='" + d.viewBox + "' role='img' aria-labelledby='geo-tit'><title id='geo-tit'>Mappa delle denominazioni " + esc(d.prep || ("del " + d.regione)) + "</title>");
  p.push("<path class='reg' d='" + d.contorno + "'/>");
  p.push("<g class='alt'>");
  for (const k of ["pianura", "collina", "montagna"]) if (d.altimetria && d.altimetria[k]) p.push("<path class='alt-" + k + "' d='" + d.altimetria[k] + "'/>");
  p.push("</g>");
  for (const pr of d.province) p.push("<path class='prov' d='" + pr + "'/>");
  p.push("<g class='zone'>");
  const zone = d.zone.slice().sort(function (a, b) { return b.ar - a.ar; });
  for (const z of zone) {
    const cls = "z" + (z.cl ? " " + z.cl : (z.tipo === "DOC" ? " doc via" : "")) + (z.appr ? " appr" : "");
    p.push("<path class='" + cls + "' data-z='" + z.id + "' d='" + z.d + "'><title>" + esc(z.nome + " " + z.tipo) + "</title></path>");
  }
  p.push("</g><g class='acqua'>");
  for (const l of d.laghi || []) p.push("<path class='lago' d='" + l.d + "'/>");
  for (const f of d.fiumi || []) p.push("<path class='fiume' d='" + f.d + "'/>");
  for (const l of d.laghi || []) p.push("<text x='" + l.lx + "' y='" + l.ly + "' text-anchor='middle' font-size='11'>" + esc(l.nome) + "</text>");
  for (const f of d.fiumi || []) p.push("<text x='" + f.lx + "' y='" + f.ly + "' text-anchor='middle' dy='-3' font-size='11' transform='rotate(" + f.ang + " " + f.lx + " " + f.ly + ")'>" + esc(f.nome) + "</text>");
  p.push("</g><g class='cime' aria-hidden='true'>");
  for (const c of d.cime || []) p.push("<path data-x='" + c.x + "' data-y='" + c.y + "' d=''/><text data-x='" + c.x + "' data-y='" + c.y + "' x='" + (c.x + 6) + "' y='" + (c.y + 4) + "' font-size='11'>" + esc(c.nome + (c.quota ? " " + c.quota + " m" : "")) + "</text>");
  p.push("</g><g class='citta' aria-hidden='true'>");
  for (const c of d.citta) p.push("<circle cx='" + c.x + "' cy='" + c.y + "' r='2.6'/><text data-x='" + c.x + "' data-y='" + c.y + "' x='" + (c.x + 5) + "' y='" + (c.y + 4) + "' font-size='11'>" + esc(c.nome) + "</text>");
  p.push("</g><g class='nomi' aria-hidden='true'>");
  for (const z of d.zone) p.push("<text class='" + (z.cl ? z.cl : (z.tipo === "DOC" ? "doc" : "docg")) + "' data-z='" + z.id + "' data-a='" + z.ar + "' x='" + z.lx + "' y='" + z.ly + "' font-size='11' style='display:none'><tspan x='" + z.lx + "'>" + esc(z.nome) + "</tspan></text>");
  p.push("</g></svg>");
  return p.join("");
}

function elenco(d, tipo) {
  const v = d.zone.filter(function (z) { return z.tipo === tipo; }).sort(function (a, b) { return a.nome.localeCompare(b.nome, "it"); });
  return "<ul>" + v.map(function (z) { return "<li><button type='button' data-z='" + z.id + "'>" + esc(z.nome) + "</button></li>"; }).join("") + "</ul>";
}

function pagina(modello, d, slug) {
  if (d.testi) return paginaTesti(modello, d, slug);
  const R = d.regione;
  const P = d.prep || ("del " + R);
  const conDoc = d.conteggi.doc > 0;
  const titolo = "Geografia del vino: le denominazioni " + P;
  const descr = conDoc ? "Mappa delle " + d.conteggi.docg + " DOCG e delle " + d.conteggi.doc + " DOC " + P + ": dove nascono, su che territorio, in quali province e il disciplinare di ciascuna."
    : "Mappa delle DOCG " + P + " verificate sul disciplinare: dove nascono, su colline, pianure o montagne, in quali province e in quali comuni.";
  const url = DOMINIO + "/geografia-del-vino/" + slug;
  const iMain = modello.indexOf("<main>");
  const fMain = modello.indexOf("</main>");
  if (modello.indexOf("</head>") < 0 || iMain < 0 || fMain < 0) throw new Error("modello senza head o main");
  let testa = modello.slice(0, iMain);
  const coda = modello.slice(fMain);
  testa = sostituisciTag(testa, "<title>", "</title>", "<title>" + esc(titolo) + " · Calice e Sapere</title>");
  testa = meta(testa, "name", "description", descr);
  testa = meta(testa, "property", "og:title", titolo + " · Calice e Sapere");
  testa = meta(testa, "property", "og:description", descr);
  testa = meta(testa, "name", "twitter:title", titolo + " · Calice e Sapere");
  const can = "<link rel=" + Q + "canonical" + Q + " href=" + Q;
  const ic = testa.indexOf(can);
  if (ic >= 0) { const fc = testa.indexOf(Q, ic + can.length); testa = testa.slice(0, ic + can.length) + url + testa.slice(fc); }
  const bs = "<script data-seo-plus type=" + Q + "application/ld+json" + Q + ">";
  const ib = testa.indexOf(bs);
  if (ib >= 0) { const fb = testa.indexOf("</script>", ib); testa = testa.slice(0, ib) + testa.slice(fb + 9); }
  const ld = { "@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
    { "@type": "ListItem", "position": 1, "name": "Calice e Sapere", "item": DOMINIO + "/" },
    { "@type": "ListItem", "position": 2, "name": "Italia", "item": DOMINIO + "/italia" },
    { "@type": "ListItem", "position": 3, "name": titolo, "item": url }] };
  testa = testa.replace("</head>", "<link rel=" + Q + "stylesheet" + Q + " href=" + Q + "/geografia-del-vino/mappa.css" + Q + " data-geografia><script type=" + Q + "application/ld+json" + Q + ">" + JSON.stringify(ld) + "</script></head>");
  const ib2 = testa.indexOf("<body data-page=");
  if (ib2 >= 0) { const fb2 = testa.indexOf(">", ib2); testa = testa.slice(0, ib2) + "<body data-page=" + Q + "geografia" + Q + testa.slice(fb2); }

  const dati = {};
  for (const z of d.zone) { dati[z.id] = { n: z.nome, t: z.tipo, p: z.province, c: z.n_comuni, a: z.ancora, l: z.disciplinare }; if (z.regione_slug) dati[z.id].r = z.regione_slug; if (z.nota) dati[z.id].o = esc(z.nota); if (z.appr) dati[z.id].x = 1; }
  const inVer = (d.conteggi.docg_in_verifica || 0);
  const lead = conDoc ? d.conteggi.docg + " DOCG e " + d.conteggi.doc + " DOC sulla mappa: dove nascono, su colline, pianure o montagne, lungo quali fiumi."
    : d.conteggi.docg + " DOCG sulla mappa" + (inVer ? ", altre " + inVer + " in corso di verifica" : "") + ((d.conteggi.docg_non_disegnabili || 0) ? ", " + d.conteggi.docg_non_disegnabili + " fuori mappa perché la zona non è un elenco di comuni" : "") + ((d.conteggi.docg_approssimate || 0) ? " (" + (d.conteggi.docg_approssimate === 1 ? "una disegnata" : d.conteggi.docg_approssimate + " disegnate") + " in modo approssimato)" : "") + ": dove nascono, su colline, pianure o montagne, lungo quali fiumi.";
  const h1 = d.titolo || ("Il " + R + " del vino");
  const legenda = "<ul class='geo-legenda'><li><i class='l-pianura'></i>Pianura</li><li><i class='l-collina'></i>Collina</li><li><i class='l-montagna'></i>Montagna</li><li><i class='l-fiume'></i>Fiumi e laghi</li><li><i class='l-docg'></i>DOCG</li>" + (conDoc ? "<li><i class='l-doc'></i>DOC (in verifica)</li>" : "") + "</ul>";
  const filtri = conDoc ? "<div class='geo-filtri' role='group' aria-label='Che cosa mostrare'><button type='button' data-v='DOCG' aria-pressed='true'>DOCG</button><button type='button' data-v='DOC' aria-pressed='false'>DOC</button><button type='button' data-v='tutte' aria-pressed='false'>Tutte</button></div>" : "";
  const elencoHtml = "<div class='geo-elenco'><div data-gruppo='DOCG'><h3>Le " + d.conteggi.docg + " DOCG" + (conDoc ? "" : " verificate") + "</h3>" + elenco(d, "DOCG") + "</div>" + (conDoc ? "<div data-gruppo='DOC' class='via'><h3>Le " + d.conteggi.doc + " DOC <small>zone in corso di verifica</small></h3>" + elenco(d, "DOC") + "</div>" : "") + "</div>";
  const regioni = d.regioni ? "<p class='geo-regioni'><span>Le regioni:</span> " + d.regioni.map(function (x) { return PAGINE.indexOf(x.slug) >= 0 ? "<a href='/geografia-del-vino/" + x.slug + "'>" + esc(x.nome) + "</a>" : "<span class='muted'>" + esc(x.nome) + "</span>"; }).join(" · ") + "</p>" : "";
  const collegamenti = "<p class='geo-link'>" + (d.approfondimento ? "<a href='/approfondimenti/" + esc(d.approfondimento) + "'>Approfondimento sulla regione</a><a href='/docg/" + slug + "'>Le DOCG " + esc(P) + "</a><a href='/geografia-del-vino/italia'>La mappa d’Italia</a>" : "<a href='/docg'>Il catalogo delle DOCG</a>") + "<a href='/italia'>Le regioni d’Italia</a></p>";
  const json = JSON.stringify(dati);

  const corpo = [
    "<main>",
    "<div class='page on'><div class='banner'><div class='art' data-ill='langhe'></div><div class='shade'></div>",
    "<div class='wrap'><div class='txt'><div class='eyebrow'>Geografia del vino</div><h1>" + esc(h1) + "</h1>",
    "<p class='lead'>" + esc(lead) + "</p></div></div></div>",
    "<section class='blk chiaro'><div class='wrap'>",
    "<p style='max-width:820px;margin-bottom:26px'>" + esc(d.intro) + "</p>",
    "<div class='geo'>",
    "<div><div class='geo-mappa' data-regione='" + slug + "' data-max='" + (d.max || 8) + "' data-soglia='" + (d.soglia || 1.5) + "' data-acqua='" + (d.acqua || 1) + "'>",
    "<div class='geo-zoom' role='group' aria-label='Ingrandimento della mappa'><button type='button' data-a='piu' aria-label='Ingrandisci'>+</button><button type='button' data-a='meno' aria-label='Riduci'>&#8722;</button><button type='button' data-a='tutto' aria-label='Vista intera'>TUTTA</button></div>",
    svgMappa(d) + "</div>",
    legenda,
    "<p class='geo-nota'>" + esc(d.nota) + (conDoc ? " Le zone delle DOC sono in corso di verifica sui disciplinari." : "") + "</p>" + regioni + "</div>",
    "<div class='geo-lato'>",
    filtri,
    "<div class='geo-scheda' aria-live='polite'><p class='et'>Come si usa</p><p>Ingrandisci la mappa con le dita, la rotella o il pulsante +: compaiono i nomi dei vini. Tocca un nome o una zona: la mappa la inquadra e qui trovi province, comuni e disciplinare.</p></div>",
    elencoHtml,
    "</div></div>",
    collegamenti,
    "<p class='small muted'>Fonti: " + esc(d.fonti) + "</p>",
    "<p class='small muted'>Per i dettagli normativi fa fede il disciplinare in vigore.</p>",
    "</div></section></div>",
    "<script type='application/json' id='geo-dati'>" + json + "</script>",
    "<script src='/geografia-del-vino/mappa.js' defer></script>",
    "</main>"
  ].join("");
  return testa + corpo + coda.slice(7);
}

// Mappe con testi propri (dal 1/12/2026: Francia e Borgogna). Titoli, legenda, filtri, elenco, collegamenti e briciole
// arrivano dal JSON (campo testi); le pagine italiane continuano a usare pagina() qui sopra.
function paginaTesti(modello, d, slug) {
  const T = d.testi;
  const titolo = T.titolo_seo;
  const url = DOMINIO + "/geografia-del-vino/" + slug;
  const iMain = modello.indexOf("<main>");
  const fMain = modello.indexOf("</main>");
  if (modello.indexOf("</head>") < 0 || iMain < 0 || fMain < 0) throw new Error("modello senza head o main");
  let testa = modello.slice(0, iMain);
  const coda = modello.slice(fMain);
  testa = sostituisciTag(testa, "<title>", "</title>", "<title>" + esc(titolo) + " · Calice e Sapere</title>");
  testa = meta(testa, "name", "description", T.descr);
  testa = meta(testa, "property", "og:title", titolo + " · Calice e Sapere");
  testa = meta(testa, "property", "og:description", T.descr);
  testa = meta(testa, "property", "og:url", url);
  testa = meta(testa, "name", "twitter:title", titolo + " · Calice e Sapere");
  testa = meta(testa, "name", "twitter:description", T.descr);
  const can = "<link rel=" + Q + "canonical" + Q + " href=" + Q;
  const ic = testa.indexOf(can);
  if (ic >= 0) { const fc = testa.indexOf(Q, ic + can.length); testa = testa.slice(0, ic + can.length) + url + testa.slice(fc); }
  const bs = "<script data-seo-plus type=" + Q + "application/ld+json" + Q + ">";
  const ib = testa.indexOf(bs);
  if (ib >= 0) { const fb = testa.indexOf("</script>", ib); testa = testa.slice(0, ib) + testa.slice(fb + 9); }
  const voci = [{ "@type": "ListItem", "position": 1, "name": "Calice e Sapere", "item": DOMINIO + "/" }];
  for (const b of T.briciole || []) voci.push({ "@type": "ListItem", "position": voci.length + 1, "name": b[0], "item": DOMINIO + b[1] });
  voci.push({ "@type": "ListItem", "position": voci.length + 1, "name": titolo, "item": url });
  const ld = { "@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": voci };
  testa = testa.replace("</head>", "<link rel=" + Q + "stylesheet" + Q + " href=" + Q + "/geografia-del-vino/mappa.css" + Q + " data-geografia><script type=" + Q + "application/ld+json" + Q + ">" + JSON.stringify(ld) + "</script></head>");
  const ib2 = testa.indexOf("<body data-page=");
  if (ib2 >= 0) { const fb2 = testa.indexOf(">", ib2); testa = testa.slice(0, ib2) + "<body data-page=" + Q + "geografia" + Q + testa.slice(fb2); }

  const dati = {};
  for (const z of d.zone) {
    dati[z.id] = { n: z.nome, t: z.tipo, p: z.province, c: z.n_comuni, a: z.ancora, l: z.disciplinare };
    if (z.regione_slug && z.regione_slug !== slug) dati[z.id].r = z.regione_slug;
    if (z.regione_link) dati[z.id].rl = z.regione_link;
    if (z.nota) dati[z.id].o = esc(z.nota);
    if (z.appr) dati[z.id].x = 1;
  }
  const perId = {};
  for (const z of d.zone) perId[z.id] = z;
  const legenda = "<ul class='geo-legenda'>" + T.legenda.map(function (x) { return "<li><i class='" + x[0] + "'></i>" + esc(x[1]) + "</li>"; }).join("") + "</ul>";
  const filtri = T.filtri ? "<div class='geo-filtri' role='group' aria-label='Che cosa mostrare'>" + T.filtri.map(function (x) { return "<button type='button' data-v='" + esc(x[0]) + "' aria-pressed='" + (x[0] === T.vista ? "true" : "false") + "'>" + esc(x[1]) + "</button>"; }).join("") + "</div>" : "";
  const elencoHtml = "<div class='geo-elenco'>" + (T.titolo_elenco ? "<h3>" + esc(T.titolo_elenco) + "</h3>" : "") + T.gruppi.map(function (g) {
    return "<div data-gruppo='" + esc(g.f) + "'><h3>" + g.titolo + "</h3><ul>" + g.ids.map(function (id) { return "<li><button type='button' data-z='" + id + "'>" + esc(perId[id].nome) + "</button></li>"; }).join("") + "</ul></div>";
  }).join("") + "</div>";
  const regioni = d.regioni ? "<p class='geo-regioni'><span>" + esc(T.regioni_tit || "Le regioni:") + "</span> " + d.regioni.map(function (x) { return PAGINE.indexOf(x.slug) >= 0 ? "<a href='/geografia-del-vino/" + x.slug + "'>" + esc(x.nome) + "</a>" : "<span class='muted'>" + esc(x.nome) + "</span>"; }).join(" · ") + "</p>" : "";
  const collegamenti = "<p class='geo-link'>" + T.collegamenti.map(function (x) { return "<a href='" + esc(x[0]) + "'>" + esc(x[1]) + "</a>"; }).join("") + "</p>";
  const json = JSON.stringify(dati);
  const attr = " data-vista='" + esc(T.vista) + "' data-ordine='" + esc(T.ordine) + "' data-soglie='" + esc(JSON.stringify(T.soglie)) + "' data-unita='" + esc(T.unita) + "'";

  const corpo = [
    "<main>",
    "<div class='page on'><div class='banner'><div class='art' data-ill='" + esc(d.ill || "langhe") + "'></div><div class='shade'></div>",
    "<div class='wrap'><div class='txt'><div class='eyebrow'>Geografia del vino</div><h1>" + esc(d.titolo) + "</h1>",
    "<p class='lead'>" + esc(T.lead) + "</p></div></div></div>",
    "<section class='blk chiaro'><div class='wrap'>",
    "<p style='max-width:820px;margin-bottom:26px'>" + esc(d.intro) + "</p>",
    "<div class='geo'>",
    "<div><div class='geo-mappa' data-regione='" + slug + "' data-max='" + (d.max || 8) + "' data-soglia='" + (d.soglia || 1.5) + "' data-acqua='" + (d.acqua || 1) + "'" + attr + ">",
    "<div class='geo-zoom' role='group' aria-label='Ingrandimento della mappa'><button type='button' data-a='piu' aria-label='Ingrandisci'>+</button><button type='button' data-a='meno' aria-label='Riduci'>&#8722;</button><button type='button' data-a='tutto' aria-label='Vista intera'>TUTTA</button></div>",
    svgMappa(d) + "</div>",
    legenda,
    "<p class='geo-nota'>" + esc(d.nota) + "</p>" + regioni + "</div>",
    "<div class='geo-lato'>",
    filtri,
    "<div class='geo-scheda' aria-live='polite'><p class='et'>Come si usa</p><p>" + esc(T.come) + "</p></div>",
    elencoHtml,
    "</div></div>",
    collegamenti,
    "<p class='small muted'>Fonti: " + esc(d.fonti) + "</p>",
    "<p class='small muted'>Per i dettagli normativi fa fede il disciplinare (cahier des charges) in vigore.</p>",
    "</div></section></div>",
    "<script type='application/json' id='geo-dati'>" + json + "</script>",
    "<script src='/geografia-del-vino/mappa.js' defer></script>",
    "</main>"
  ].join("");
  return testa + corpo + coda.slice(7);
}

// Collegamento dalla pagina DOCG della regione alla mappa: un paragrafo prima delle schede.
// Si scrive dopo aver creato la pagina della mappa, che usa la pagina DOCG come modello.
function rimando(mod, slug, d) {
  let h = fs.readFileSync(mod, "utf8");
  const href = "/geografia-del-vino/" + slug;
  if (h.indexOf("data-geo-rimando") >= 0) return "gia presente";
  const segno = slug === "italia" ? "<div id=" + Q + "catalogo" + Q + ">" : "<div class=" + Q + "grid g2" + Q + ">";
  if (h.split(segno).length !== 2) return "punto di inserimento non trovato";
  const P = d.prep || ("del " + d.regione);
  const testo = slug === "italia" ? "Guarda sulla mappa d’Italia le DOCG verificate (" + d.conteggi.docg + " su " + d.conteggi.docg_totali + ")"
    : d.conteggi.doc > 0 ? "Guarda le " + d.conteggi.docg + " DOCG e le " + d.conteggi.doc + " DOC sulla mappa " + P
    : "Guarda sulla mappa le DOCG " + P + " verificate (" + d.conteggi.docg + " su " + d.conteggi.docg_totali + ")";
  const p = "<p data-geo-rimando style='margin:0 0 26px;font-weight:600'><a href='" + href + "' style='color:#c41e3a'>" + esc(testo) + " &#8594;</a></p>";
  h = h.replace(segno, p + segno);
  fs.writeFileSync(mod, h);
  return "ok";
}

// Riquadro con l'anteprima della mappa nella pagina /italia, prima del catalogo DOCG.
function vetrinaItalia(d) {
  const mod = path.join(PUB, "italia.html");
  if (!fs.existsSync(mod)) return "pagina italia assente";
  let h = fs.readFileSync(mod, "utf8");
  if (h.indexOf("data-geo-italia") >= 0) return "gia presente";
  const segno = "<section class=" + Q + "blk vino" + Q + ">";
  if (h.split(segno).length !== 2) return "punto di inserimento non trovato";
  const vb = String(d.viewBox).split(" ");
  const box = "<section class='blk chiaro' data-geo-italia><div class='wrap'><div class='grid g2' style='align-items:center'>" +
    "<a href='/geografia-del-vino/italia' aria-label='Apri la mappa d’Italia delle DOCG'><img src='/geografia-del-vino/anteprima.svg' width='" + vb[2] + "' height='" + vb[3] + "' alt='Mappa d’Italia con le zone di produzione delle DOCG' loading='lazy' style='width:100%;max-width:420px;height:auto;display:block;margin:0 auto'></a>" +
    "<div><div class='eyebrow'>Geografia del vino</div><h2>Dove nascono le DOCG</h2>" +
    "<p>La mappa d’Italia con le zone di produzione di tutte le " + d.conteggi.docg + " DOCG, disegnate sui comuni indicati nei disciplinari, con colline, pianure, montagne, fiumi e laghi. Si ingrandisce e si apre regione per regione.</p>" +
    "<p><a class='btn' href='/geografia-del-vino/italia'>Apri la mappa d’Italia</a></p></div></div></div></section>";
  h = h.replace(segno, box + segno);
  fs.writeFileSync(mod, h);
  return "ok";
}


// Collegamenti verso le mappe francesi (2/12/2026, punto 22 approvato da Massimo):
// un riquadro nella pagina /mondo e un riquadro nella colonna laterale degli approfondimenti sulle regioni francesi.
// Si scrivono alla fine, perché /mondo fa da modello alle pagine francesi.
function rimandoMondo(fr) {
  const mod = path.join(PUB, "mondo.html");
  if (!fs.existsSync(mod)) return "pagina mondo assente";
  let h = fs.readFileSync(mod, "utf8");
  if (h.indexOf("data-geo-mondo") >= 0) return "gia presente";
  const i = h.indexOf("<div class=" + Q + "eyebrow" + Q + ">Classificazioni</div>");
  if (i < 0) return "punto di inserimento non trovato";
  const j = h.lastIndexOf("<section", i);
  if (j < 0) return "punto di inserimento non trovato";
  const reg = (fr.regioni || []).map(function (r) { return "<a href='/geografia-del-vino/" + esc(r.slug) + "'>" + esc(r.nome) + "</a>"; }).join(" · ");
  const box = "<section class='blk' data-geo-mondo><div class='wrap'><div class='head'><div class='eyebrow'>Geografia del vino</div><h2>La Francia sulla mappa</h2>" +
    "<p>Le " + fr.zone.length + " AOC francesi sulla mappa, con le regioni del vino e, dove ci sono, le loro zone: ogni AOC disegnata con i dati dell’INAO.</p></div>" +
    "<p><a class='btn' href='/geografia-del-vino/francia'>Apri la mappa della Francia</a></p>" +
    (reg ? "<p class='small'>Le regioni: " + reg + "</p>" : "") + "</div></section>";
  h = h.slice(0, j) + box + h.slice(j);
  fs.writeFileSync(mod, h);
  return "ok";
}

function rimandoApprofondimento(appr, slug, d) {
  const mod = path.join(PUB, "approfondimenti", appr + ".html");
  if (!fs.existsSync(mod)) return "pagina assente";
  let h = fs.readFileSync(mod, "utf8");
  if (h.indexOf("data-geo-rimando") >= 0) return "gia presente";
  const segno = "<aside class=" + Q + "lato" + Q + ">";
  if (h.split(segno).length !== 2) return "punto di inserimento non trovato";
  const card = "<div class='card' data-geo-rimando><div class='eyebrow'>Geografia del vino</div>" +
    "<p class='small'>" + esc(d.testi && d.testi.lead ? d.testi.lead : "Le AOC " + (d.prep || "") + " sulla mappa.") + "</p>" +
    "<a class='btn' href='/geografia-del-vino/" + esc(slug) + "'>Apri la mappa</a></div>";
  h = h.replace(segno, segno + card);
  fs.writeFileSync(mod, h);
  return "ok";
}

let PAGINE = [];
let FRANCIA = null;
const APPR_FR = [];
async function main() {
  let indice = [];
  try {
    indice = JSON.parse(await scarica("indice.json"));
    PAGINE = indice.map(function (x) { return x.slug; });
  } catch (e) {
    esito.errori.push("indice: " + String(e && e.message || e));
  }
  try {
    fs.mkdirSync(path.join(PUB, "geografia-del-vino"), { recursive: true });
    for (const f of ["mappa.js", "mappa.css", "anteprima.svg"]) {
      fs.writeFileSync(path.join(PUB, "geografia-del-vino", f), await scarica(f));
      esito.file.push(f);
    }
  } catch (e) {
    esito.errori.push("file della mappa: " + String(e && e.message || e));
  }
  for (const voce of indice) {
    const slug = voce.slug;
    try {
      const d = JSON.parse(await scarica(slug + ".json"));
      const mod = path.join(PUB, voce.modello + ".html");
      if (!fs.existsSync(mod)) throw new Error("modello assente: " + mod);
      const html = pagina(fs.readFileSync(mod, "utf8"), d, slug);
      fs.writeFileSync(path.join(PUB, "geografia-del-vino", slug + ".html"), html);
      const sm = path.join(PUB, "sitemap.xml");
      const loc = DOMINIO + "/geografia-del-vino/" + slug;
      if (fs.existsSync(sm)) {
        let x = fs.readFileSync(sm, "utf8");
        if (x.indexOf("<loc>" + loc + "</loc>") < 0 && x.indexOf("</urlset>") > 0) {
          const oggi = new Date().toISOString().slice(0, 10);
          x = x.replace("</urlset>", "<url><loc>" + loc + "</loc><lastmod>" + oggi + "</lastmod></url>" + String.fromCharCode(10) + "</urlset>");
          fs.writeFileSync(sm, x);
        }
      }
      esito.rimando = d.testi ? "non previsto" : rimando(mod, slug, d);
      if (d.paese === "francia") {
        if (slug === "francia") FRANCIA = d;
        else if (d.approfondimento && d.titolo !== d.regione) APPR_FR.push([d.approfondimento, slug, d]);
      }
      if (slug === "italia") esito.vetrina_italia = vetrinaItalia(d);
      esito.pagine.push({ p: "/geografia-del-vino/" + slug, zone: d.zone.length, docg: d.conteggi.docg, doc: d.conteggi.doc, rimando: esito.rimando, fiumi: (d.fiumi || []).length, laghi: (d.laghi || []).length, byte: html.length });
    } catch (e) {
      esito.errori.push(slug + ": " + String(e && e.message || e));
    }
  }
  try {
    esito.mondo = FRANCIA ? rimandoMondo(FRANCIA) : "mappa della Francia assente";
    esito.approfondimenti_francia = APPR_FR.map(function (x) { return x[0] + ": " + rimandoApprofondimento(x[0], x[1], x[2]); });
  } catch (e) {
    esito.errori.push("collegamenti Francia: " + String(e && e.message || e));
  }
  try { fs.mkdirSync(path.join(PUB, "_build"), { recursive: true }); fs.writeFileSync(path.join(PUB, "_build", "geografia.json"), JSON.stringify(esito, null, 1)); } catch (e) {}
  console.log("geografia: " + JSON.stringify(esito));
}
main();
