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
const COMMIT = "3c30221ccea06602c96f21ef05f339fe4abf267e";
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

/* Conteggi in parole: "le 4 DOC", "l’unica DOC", ecc. (regioni con una sola DOCG o senza DOCG) */
function contaDocg(n) { return n === 1 ? "della DOCG" : "delle " + n + " DOCG"; }
function contaDoc(n) { return n === 1 ? "della DOC" : "delle " + n + " DOC"; }
function numero(n, t) { return (n === 1 ? "Una " : n + " ") + t; }
function articolo(n, t) { return n === 1 ? "La " + t : "Le " + n + " " + t; }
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
  const giaScritte = {};
  for (const z of zone) {
    const cls = "z" + (z.cl ? " " + z.cl : (z.tipo === "DOC" ? " doc via" : "")) + (z.appr ? " appr" : "");
    /* Forme uguali (es. le DOC estese a tutta la Sardegna): il disegno si scrive una volta sola e mappa.js lo copia. */
    const come = z.d && z.d.length > 400 ? giaScritte[z.d] : null;
    if (z.d && !come) giaScritte[z.d] = z.id;
    p.push("<path class='" + cls + "' data-z='" + z.id + "'" + (come ? " data-come='" + come + "' d=''" : " d='" + z.d + "'") + "><title>" + esc(z.nome + " " + z.tipo) + "</title></path>");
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
  if (d.comuni && d.comuni.length) {
    p.push("</g><g class='comuni' aria-hidden='true'>");
    for (const c of d.comuni) p.push("<text x='" + c.x + "' y='" + c.y + "' text-anchor='middle' font-size='10' style='display:none'>" + esc(c.nome) + "</text>");
  }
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
  const descr = conDoc ? "Mappa " + (d.conteggi.docg > 0 ? contaDocg(d.conteggi.docg) + " e del relativo disciplinare e " : "") + contaDoc(d.conteggi.doc) + " " + P + ": dove nascono, su che territorio, in quali province."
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
  const lead = conDoc ? (d.conteggi.docg > 0 ? numero(d.conteggi.docg, "DOCG") + " e " + d.conteggi.doc + " DOC" : numero(d.conteggi.doc, "DOC")) + " sulla mappa: dove nascono, su colline, pianure o montagne, lungo quali fiumi."
    : d.conteggi.docg + " DOCG sulla mappa" + (inVer ? ", altre " + inVer + " in corso di verifica" : "") + ((d.conteggi.docg_non_disegnabili || 0) ? ", " + d.conteggi.docg_non_disegnabili + " fuori mappa perché la zona non è un elenco di comuni" : "") + ((d.conteggi.docg_approssimate || 0) ? " (" + (d.conteggi.docg_approssimate === 1 ? "una disegnata" : d.conteggi.docg_approssimate + " disegnate") + " in modo approssimato)" : "") + ": dove nascono, su colline, pianure o montagne, lungo quali fiumi.";
  const h1 = d.titolo || ("Il " + R + " del vino");
  const legenda = "<ul class='geo-legenda'><li><i class='l-pianura'></i>Pianura</li><li><i class='l-collina'></i>Collina</li><li><i class='l-montagna'></i>Montagna</li><li><i class='l-fiume'></i>Fiumi e laghi</li>" + (d.conteggi.docg > 0 || !conDoc ? "<li><i class='l-docg'></i>DOCG</li>" : "") + (conDoc ? "<li><i class='l-doc'></i>DOC</li>" : "") + "</ul>";
  const filtri = conDoc && d.conteggi.docg > 0 ? "<div class='geo-filtri' role='group' aria-label='Che cosa mostrare'><button type='button' data-v='DOCG' aria-pressed='true'>DOCG</button><button type='button' data-v='DOC' aria-pressed='false'>DOC</button><button type='button' data-v='tutte' aria-pressed='false'>Tutte</button></div>" : "";
  const elencoHtml = "<div class='geo-elenco'>" + (d.conteggi.docg > 0 || !conDoc ? "<div data-gruppo='DOCG'><h3>" + articolo(d.conteggi.docg, "DOCG") + (conDoc ? "" : " verificate") + "</h3>" + elenco(d, "DOCG") + "</div>" : "") + (conDoc ? "<div data-gruppo='DOC' class='via'><h3>" + articolo(d.conteggi.doc, "DOC") + "</h3>" + elenco(d, "DOC") + "</div>" : "") + "</div>";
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
    "<div><div class='geo-mappa' data-regione='" + slug + "' data-max='" + (d.max || 8) + "' data-soglia='" + (d.soglia || 1.5) + "' data-acqua='" + (d.acqua || 1) + "'" + (conDoc && d.conteggi.docg === 0 ? " data-vista='DOC'" : "") + ">",
    "<div class='geo-zoom' role='group' aria-label='Ingrandimento della mappa'><button type='button' data-a='piu' aria-label='Ingrandisci'>+</button><button type='button' data-a='meno' aria-label='Riduci'>&#8722;</button><button type='button' data-a='tutto' aria-label='Vista intera'>TUTTA</button></div>",
    svgMappa(d) + "</div>",
    legenda,
    "<p class='geo-nota'>" + esc(d.nota) + "</p>" + regioni + "</div>",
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
  const BR = d.paese === "francia" && SEZ ? bricioleFr(d, slug) : null;
  if (BR) {
    for (const b of BR) voci.push({ "@type": "ListItem", "position": voci.length + 1, "name": b[0], "item": DOMINIO + b[1] });
  } else {
    for (const b of T.briciole || []) voci.push({ "@type": "ListItem", "position": voci.length + 1, "name": b[0], "item": DOMINIO + b[1] });
    voci.push({ "@type": "ListItem", "position": voci.length + 1, "name": titolo, "item": url });
  }
  const ld = { "@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": voci };
  testa = testa.replace("</head>", "<link rel=" + Q + "stylesheet" + Q + " href=" + Q + "/geografia-del-vino/mappa.css" + Q + " data-geografia><script type=" + Q + "application/ld+json" + Q + ">" + JSON.stringify(ld) + "</script>" + (BR ? STILE_FR : "") + "</head>");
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
  const RF = BR ? regioneDi(slug) : null;
  const REG_PAG = RF && !RF.zona ? RF.r : null;
  let colleg = T.collegamenti.slice();
  if (BR) {
    colleg = colleg.map(function (x) { return x[0] === "/mondo" ? ["/mondo#francia-regioni", "Le regioni di Francia"] : x; });
    if (REG_PAG) {
      const k = colleg.length && colleg[0][0].indexOf("/approfondimenti/") === 0 ? 1 : 0;
      colleg.splice(k, 0, ["#aoc", (REG_PAG.n_aoc === 1 ? "L’AOC " : "Le AOC ") + (REG_PAG.prep || "")]);
    }
  }
  const collegamenti = "<p class='geo-link'>" + colleg.map(function (x) { return "<a href='" + esc(x[0]) + "'>" + esc(x[1]) + "</a>"; }).join("") + "</p>";
  const json = JSON.stringify(dati);
  const attr = " data-vista='" + esc(T.vista) + "' data-ordine='" + esc(T.ordine) + "' data-soglie='" + esc(JSON.stringify(T.soglie)) + "' data-unita='" + esc(T.unita) + "'";

  const corpo = [
    "<main>",
    "<div class='page on'><div class='banner'><div class='art' data-ill='" + esc(d.ill || "langhe") + "'></div><div class='shade'></div>",
    "<div class='wrap'><div class='txt'>" + (BR ? navBriciole(BR) : "") + "<div class='eyebrow'>Geografia del vino</div><h1>" + esc(d.titolo) + "</h1>",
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
    "<div class='geo-scheda' aria-live='polite'><p class='et'>Come si usa</p><p>" + esc(T.come + (d.comuni && d.comuni.length ? " Ingrandendo compaiono anche i nomi dei comuni del vino." : "")) + "</p></div>",
    elencoHtml,
    "</div></div>",
    collegamenti,
    "<p class='small muted'>Fonti: " + esc(d.fonti) + "</p>",
    "<p class='small muted'>Per i dettagli normativi fa fede il disciplinare (cahier des charges) in vigore.</p>",
    "</div></section>" + (REG_PAG ? elencoAoc(REG_PAG) : "") + "</div>",
    "<script type='application/json' id='geo-dati'>" + json + "</script>",
    "<script src='/geografia-del-vino/mappa.js' defer></script>",
    BR ? SCRIPT_HASH : "",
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
    : d.conteggi.doc > 0 ? (d.conteggi.docg > 0 ? "Guarda le " + d.conteggi.docg + " DOCG e le " + d.conteggi.doc + " DOC sulla mappa " + P : "Guarda sulla mappa " + (d.conteggi.doc === 1 ? "la DOC " : "le " + d.conteggi.doc + " DOC ") + P)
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


// Sezione Francia (2/12/2026): Massimo ha chiesto di replicare la navigazione dell'Italia.
// - /mondo: al posto di «Le regioni in sintesi», la mappa delle regioni del vino cliccabile e le schede delle regioni
//   (sagoma, vitigni e nota presi da app.js, numero di AOC, link a mappa, elenco delle AOC e approfondimento). Nessun filtro.
// - pagine delle regioni: briciole e l'elenco delle AOC prodotte, diviso per zona, con il link alla tavola.
// - tavole delle zone e mappa della Francia: briciole.
// - approfondimenti sulle regioni francesi: briciole e riquadro «La regione sul sito», come per l'Italia.
// - vino della settimana francese: riquadro «Sulla mappa».
// Dati: sezione-francia.json (script/sezione_francia.py). Stessi stili della sezione Italia (classi it-*).
let SEZ = null;
const SEGNO_FR = "data-sezione-francia";
const STILE_FR = "<style " + SEGNO_FR + ">" +
  "html .briciole{font-family:var(--sans,system-ui,sans-serif);font-size:.82rem;line-height:1.4;color:#555;margin:0 0 20px;display:flex;flex-wrap:wrap;gap:4px 8px;align-items:center}" +
  "html .briciole a{color:#111;text-decoration:none;border-bottom:1px solid #c41e3a}" +
  "html .briciole a:hover{color:#c41e3a}" +
  "html .briciole span[aria-hidden]{color:#999}" +
  "html .collega-sito ul{list-style:none;padding:0;margin:8px 0 0;display:grid;gap:6px}" +
  "html .collega-sito a{font-weight:600}" +
  "html .fr-gruppi{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:26px 32px}" +
  "html .fr-gruppi h3{font-size:1.1rem;margin:0 0 8px;padding-top:10px;border-top:1px solid #111}" +
  "html .fr-gruppi h3 a{color:#111;text-decoration:none}" +
  "html .fr-gruppi h3 a:hover{color:#c41e3a}" +
  "html .fr-gruppi ul{list-style:none;padding:0;margin:0;font-family:var(--sans,system-ui,sans-serif);font-size:.92rem;line-height:1.35}" +
  "html .fr-gruppi li{margin:0 0 5px}" +
  "html .fr-gruppi .fr-nota{font-family:var(--sans,system-ui,sans-serif);font-size:.78rem;color:#555;margin:0 0 8px}" +
  "html .fr-uno ul{columns:3 210px;column-gap:32px}" +
  "html .fr-uno li{break-inside:avoid}" +
  "</style>";
const SCRIPT_HASH = "<script " + SEGNO_FR + ">(function(){function va(){var id=location.hash.slice(1);if(!id||id==='aoc')return;" +
  "var b=document.querySelector('.geo-elenco [data-z=' + JSON.stringify(id) + ']');if(!b)return;b.click();" +
  "var m=document.querySelector('.geo-mappa');if(m)m.scrollIntoView({behavior:'smooth',block:'start'});}" +
  "window.addEventListener('hashchange',va);})();</script>";

function regioneDi(slug) {
  if (!SEZ) return null;
  for (const r of SEZ.regioni) if (r.slug === slug) return { r: r, zona: false };
  for (const r of SEZ.regioni) if (r.zonata && slug.indexOf(r.slug + "-") === 0) return { r: r, zona: true };
  return null;
}
// Briciole come quelle dell'Italia (Italia › Toscana): qui la radice e' /mondo, dove sta la sezione Francia.
function bricioleFr(d, slug) {
  const p = "/geografia-del-vino/" + slug;
  if (slug === "francia") return [["Mondo", "/mondo"], ["Geografia del vino", p]];
  const x = regioneDi(slug);
  if (!x) return [["Mondo", "/mondo"], [d.regione, p]];
  if (x.zona) return [["Mondo", "/mondo"], [x.r.nome, "/geografia-del-vino/" + x.r.slug], [d.regione, p]];
  return [["Mondo", "/mondo"], [x.r.nome, p]];
}
function navBriciole(voci) {
  return "<nav class=" + Q + "briciole" + Q + " aria-label=" + Q + "Percorso" + Q + ">" + voci.map(function (v, i) {
    const sep = i ? "<span aria-hidden=" + Q + "true" + Q + ">›</span>" : "";
    return sep + (i === voci.length - 1 ? "<span aria-current=" + Q + "page" + Q + ">" + esc(v[0]) + "</span>" : "<a href=" + Q + v[1] + Q + ">" + esc(v[0]) + "</a>");
  }).join("") + "</nav>";
}
// Briciole su una pagina gia' fatta (approfondimenti): stessa logica di build-sezione-italia.js.
function briciolePagina(h, voci) {
  if (h.indexOf("class=" + Q + "briciole" + Q) >= 0) return h;
  let i = h.indexOf("<div class=" + Q + "txt" + Q + ">");
  const lung = ("<div class=" + Q + "txt" + Q + ">").length;
  if (i < 0) return h;
  h = h.slice(0, i + lung) + navBriciole(voci) + h.slice(i + lung);
  let out = "", p = 0;
  while (true) {
    const a = h.indexOf("<script", p);
    if (a < 0) break;
    const b = h.indexOf(">", a);
    const c = h.indexOf("</script>", b);
    if (b < 0 || c < 0) break;
    const tag = h.slice(a, b);
    const testo = h.slice(b + 1, c);
    if (tag.indexOf("ld+json") >= 0 && testo.indexOf("BreadcrumbList") >= 0) { out += h.slice(p, a); p = c + 9; continue; }
    out += h.slice(p, c + 9);
    p = c + 9;
  }
  h = out + h.slice(p);
  const ld = { "@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [["Calice e Sapere", "/"]].concat(voci).map(function (v, k) {
    return { "@type": "ListItem", "position": k + 1, "name": v[0], "item": DOMINIO + (v[1] || "") };
  }) };
  return h.replace("</head>", "<script type=" + Q + "application/ld+json" + Q + " " + SEGNO_FR + ">" + JSON.stringify(ld) + "</script></head>");
}
function stileFr(h) {
  return h.indexOf("<style " + SEGNO_FR + ">") >= 0 ? h : h.replace("</head>", STILE_FR + "</head>");
}

// Elenco delle AOC nella pagina della regione.
function elencoAoc(r) {
  const n = r.n_aoc;
  const tit = (n === 1 ? "L’AOC " : "Le " + n + " AOC ") + (r.prep || "");
  const testo = r.zonata
    ? "Tutte le AOC della regione, divise per zona: ogni nome apre la tavola della zona con l’AOC in evidenza. Le AOC che coprono più zone si aprono sulla mappa della Francia."
    : (n === 1 ? "Tocca il nome per vederla sulla mappa." : "Tutte le AOC della regione: tocca un nome per vederla sulla mappa.");
  const gr = r.gruppi.map(function (g) {
    const voci = "<ul>" + g.voci.map(function (v) { return "<li><a href='" + esc(v.href) + "'>" + esc(v.nome) + "</a></li>"; }).join("") + "</ul>";
    if (!g.titolo) return "<div>" + voci + "</div>";
    const t = g.href ? "<a href='" + esc(g.href) + "'>" + esc(g.titolo) + "</a>" : esc(g.titolo);
    const nota = g.regionali ? "<p class='fr-nota'>AOC regionali, sulla mappa della Francia</p>" : "";
    return "<div><h3>" + t + "</h3>" + nota + voci + "</div>";
  }).join("");
  const uno = r.gruppi.length === 1 && !r.gruppi[0].titolo;
  return "<section class='blk' id='aoc' " + SEGNO_FR + "><div class='wrap'><div class='head'><div class='eyebrow'>I vini</div><h2>" + esc(tit) + "</h2><p>" + esc(testo) + "</p></div>" +
    "<div class='fr-gruppi" + (uno ? " fr-uno" : "") + "'>" + gr + "</div></div></section>";
}

// Testi delle schede regione gia' pubblicati in /mondo (app.js, elenco «francia»).
const NOMI_APP = { "Giura": "jura", "Linguadoca-Rossiglione": "languedoc-roussillon", "Sud-Ovest": "sud-ovest" };
const TESTI_EXTRA = { "savoia-e-bugey": { vitigni: "Jacquère, Altesse, Mondeuse", nota: "Vigneti alpini, per il 70% bianchi; Seyssel è l’AOC più antica (1942). Nel Bugey il Cerdon, rosato dolce metodo ancestrale.", nome_app: "Savoia e Bugey" } };
function testiApp() {
  const f = path.join(PUB, "app.js");
  if (!fs.existsSync(f)) return {};
  const t = fs.readFileSync(f, "utf8");
  const segno = "a(" + Q + "francia" + Q + ").innerHTML=";
  const a = t.indexOf(segno);
  if (a < 0) return {};
  const b = t.indexOf("].map(", a);
  if (b < 0) return {};
  const v = JSON.parse(t.slice(a + segno.length, b + 1));
  const o = {};
  for (const x of v) o[NOMI_APP[x[0]] || x[0].toLowerCase()] = { vitigni: x[1], nota: x[2], nome_app: x[0] };
  // Regioni senza scheda in app.js: testo approvato da Massimo il 2/12/2026 (dati dall'approfondimento savoia-bugey-vini-alpini).
  for (const k in TESTI_EXTRA) if (!o[k]) o[k] = TESTI_EXTRA[k];
  return o;
}
function riquadroFr(box) {
  const m = Math.max(box[2], box[3]) * 0.06 + 2;
  return [box[0] - m, box[1] - m, box[2] + 2 * m, box[3] + 2 * m].map(function (n) { return Math.round(n * 10) / 10; }).join(" ");
}

function sezioneMondo(S) {
  const mod = path.join(PUB, "mondo.html");
  if (!fs.existsSync(mod)) return "pagina mondo assente";
  let h = fs.readFileSync(mod, "utf8");
  if (h.indexOf("francia-regioni") >= 0) return "gia presente";
  const i = h.indexOf("id=" + Q + "francia" + Q);
  if (i < 0) return "sezione Francia non trovata";
  const a = h.lastIndexOf("<section", i);
  const b = h.indexOf("</section>", i);
  if (a < 0 || b < 0) return "sezione Francia non trovata";
  const vecchia = h.slice(a, b + 10);
  let intro = "";
  const pA = vecchia.indexOf("<p>"), pB = vecchia.indexOf("</p>", pA);
  if (pA >= 0 && pB > pA) intro = vecchia.slice(pA + 3, pB);
  const APP = testiApp();
  const n = S.regioni.reduce(function (t, r) { return t + r.n_aoc; }, 0);
  const etichetta = function (r) { return r.nome + ": " + r.n_aoc + " AOC"; };
  /* Un colore per regione (richiesta di Massimo, 2/12/2026), con legenda accanto alla mappa. */
  const COLORI = { "alsazia": "#e3bf4a", "lorena": "#b7c79a", "champagne": "#f0d9a4", "borgogna": "#9b2335", "beaujolais": "#cf6f8c",
    "jura": "#d6a874", "savoia-e-bugey": "#86aacb", "loira": "#6f9a52", "rodano": "#c0504d", "provenza": "#f1a9b8", "corsica": "#9484c2",
    "languedoc-roussillon": "#e0845f", "sud-ovest": "#a88566", "bordeaux": "#5e2b4f", "charente": "#4f8a8b" };
  const colore = function (r) { return COLORI[r.slug] || "#ebe5d9"; };
  const mappa = ["<svg viewBox='" + S.viewBox + "' role='group' aria-label='Mappa delle regioni del vino di Francia: scegli una regione'>",
    "<path class='fr-paese' fill='#f6f3ee' stroke='#d9d2c4' stroke-width='0.8' vector-effect='non-scaling-stroke' d='" + S.contorno + "'/>",
    "<g class='it-regioni'>"];
  S.regioni.slice().sort(function (x, y) { return y.area - x.area; }).forEach(function (r) {
    mappa.push("<a href='/geografia-del-vino/" + r.slug + "' data-reg='" + r.slug + "' aria-label='" + esc(etichetta(r)) + "'><path class='it-r' id='fr-r-" + r.slug + "' style='--c:" + colore(r) + "' fill='" + colore(r) + "' stroke='#ffffff' stroke-width='0.7' vector-effect='non-scaling-stroke' d='" + r.d + "'/><title>" + esc(etichetta(r)) + "</title></a>");
  });
  mappa.push("</g></svg>");
  const legenda = "<ul class='fr-legenda' aria-label='Legenda: le regioni del vino'>" + S.regioni.slice().sort(function (x, y) { return x.cy - y.cy; }).map(function (r) {
    return "<li><a href='/geografia-del-vino/" + r.slug + "' data-leg='" + r.slug + "'><i style='background:" + colore(r) + "'></i><span>" + esc(r.nome) + "</span><em>" + (r.n_aoc === 1 ? "1 AOC" : r.n_aoc + " AOC") + "</em></a></li>";
  }).join("") + "</ul>";
  const usati = [];
  const carte = S.regioni.slice().sort(function (x, y) { return x.cy - y.cy; }).map(function (r) {
    const geo = "/geografia-del-vino/" + r.slug;
    const app = APP[r.slug] || {};
    if (app.nome_app) usati.push(r.slug);
    const link = ["<a href='" + geo + "'>La mappa</a>", "<a href='" + geo + "#aoc'>" + (r.n_aoc === 1 ? "L’AOC" : "Le " + r.n_aoc + " AOC") + "</a>"];
    if (r.approfondimento) link.push("<a href='/approfondimenti/" + esc(r.approfondimento) + "'>L’approfondimento</a>");
    return "<article class='it-card' id='regione-" + r.slug + "'>" +
      "<a class='it-card-main' href='" + geo + "'><svg class='it-sag' viewBox='" + riquadroFr(r.box) + "' aria-hidden='true'><use href='#fr-r-" + r.slug + "'/></svg>" +
      "<h3>" + esc(r.nome) + "</h3><span class='it-n'>" + r.n_aoc + " AOC</span></a>" +
      (app.vitigni ? "<p class='it-vit'>" + esc(app.vitigni) + "</p>" : "") +
      (app.nota ? "<p class='it-nota'>" + esc(app.nota) + "</p>" : "") +
      "<p class='it-link'>" + link.join("") + "</p></article>";
  }).join("");
  const nuove = [
    "<section class='blk chiaro it-sez-mappa' id='francia-regioni'><div class='wrap'><div class='head'><div class='eyebrow'>Francia</div><h2>Scegli una regione</h2>",
    "<p>Tocca una regione sulla mappa o nell’elenco: si apre la sua pagina geografica, con le zone, le AOC e l’approfondimento. Ogni colore è una regione e raccoglie le aree delle sue AOC (" + n + " in tutto): la legenda dice a quale regione corrisponde.</p></div>",
    "<div class='fr-mappa-leg'><div class='it-mappa'>" + mappa.join("") + "<p class='it-nome' aria-live='polite'></p></div>" + legenda + "</div>",
    "<p class='it-tutta'><a href='/geografia-del-vino/francia'>Apri la mappa delle AOC di Francia, con rilievo, fiumi e laghi &#8594;</a></p>",
    "<p class='small muted' style='max-width:640px;margin:14px auto 0;text-align:center'>Alcune aree appartengono a due regioni: le AOC regionali della Borgogna comprendono anche i comuni del Beaujolais, e Costières de Nîmes (Valle del Rodano) si sovrappone alle AOC Languedoc e Sable de Camargue. Sulla mappa la regione più piccola sta sopra.</p></div></section>",
    "<section class='blk it-sez-regioni'><div class='wrap'><div class='head'><div class='eyebrow'>Le " + S.regioni.length + " regioni</div><h2>Le regioni del vino</h2>",
    "<p>" + (intro ? intro + " " : "") + "Per ogni regione i vitigni simbolo, una nota da ricordare e le strade per approfondire: la mappa, l’elenco delle AOC e l’articolo dedicato.</p></div>",
    "<div class='it-griglia'>" + carte + "</div></div></section>"
  ].join("");
  h = h.slice(0, a) + nuove + h.slice(b + 10);
  const stile = "<style " + SEGNO_FR + "-pagina>" +
    "html .it-mappa{max-width:620px;margin:0 auto}" +
    "html .fr-mappa-leg{display:grid;grid-template-columns:minmax(0,1fr) 240px;gap:28px;align-items:center;max-width:900px;margin:0 auto}" +
    "html .fr-mappa-leg .it-mappa{margin:0;max-width:none}" +
    "html .fr-legenda{list-style:none;margin:0;padding:0;display:grid;gap:2px;font-family:var(--sans,system-ui,sans-serif);font-size:.9rem}" +
    "html .fr-legenda a{display:flex;align-items:center;gap:10px;padding:4px 6px;color:#111;text-decoration:none;border-radius:3px}" +
    "html .fr-legenda a:hover,html .fr-legenda a:focus-visible,html .fr-legenda a.on{background:#f1ece3}" +
    "html .fr-legenda i{flex:0 0 16px;height:16px;border-radius:3px;border:1px solid rgba(0,0,0,.15)}" +
    "html .fr-legenda span{flex:1}" +
    "html .fr-legenda em{font-style:normal;font-size:.75rem;color:#555;white-space:nowrap}" +
    "@media (max-width:700px){html .fr-mappa-leg{grid-template-columns:1fr;gap:14px}html .fr-legenda{grid-template-columns:repeat(2,minmax(0,1fr));gap:0 8px;font-size:.84rem}html .fr-legenda em{display:none}}" +
    "html .it-mappa svg{width:100%;height:auto;display:block}" +
    "html .it-r{fill:var(--c,#ebe5d9);cursor:pointer;transition:opacity .15s,stroke-width .15s}" +
    "html .it-regioni:hover a .it-r{opacity:.55}html .it-regioni a:hover .it-r,html .it-regioni a:focus .it-r,html .it-regioni a.on .it-r{opacity:1;stroke:#111;stroke-width:1.6px}" +
    "html .it-regioni a:focus{outline:none}" +
    "html .it-regioni a:focus-visible .it-r{stroke:#111;stroke-width:2px}" +
    "html .it-nome{min-height:1.6em;text-align:center;font-family:var(--sans,system-ui,sans-serif);font-size:.95rem;margin:10px 0 0}" +
    "html .it-tutta{text-align:center;margin-top:18px;font-family:var(--sans,system-ui,sans-serif)}" +
    "html .it-griglia{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:36px 28px}" +
    "html .it-card{border-top:1px solid #111;padding-top:14px}" +
    "html .it-card-main{display:block;color:#111;text-decoration:none}" +
    "html .it-card-main:hover h3{color:#c41e3a}" +
    "html .it-sag{width:100%;height:130px;display:block;margin-bottom:12px}" +
    "html .it-sag .it-r{cursor:inherit}" +
    "html .it-card h3{margin:0 0 2px;font-size:1.3rem}" +
    "html .it-n{font-family:var(--sans,system-ui,sans-serif);font-size:.74rem;letter-spacing:.1em;text-transform:uppercase;color:#555}" +
    "html .it-vit{font-family:var(--sans,system-ui,sans-serif);font-size:.88rem;font-weight:600;margin:10px 0 4px}" +
    "html .it-nota{font-size:.95rem;line-height:1.5;margin:0 0 8px;color:#333}" +
    "html .it-link{font-family:var(--sans,system-ui,sans-serif);font-size:.82rem;display:flex;flex-wrap:wrap;gap:4px 14px;margin:0}" +
    "@media (max-width:700px){html .it-griglia{grid-template-columns:repeat(2,minmax(0,1fr));gap:28px 16px}html .it-sag{height:92px}html .it-card h3{font-size:1.1rem}html .it-nota{font-size:.88rem}}" +
    "</style>";
  const script = "<script " + SEGNO_FR + ">(function(){" +
    "var m=document.querySelector('.it-mappa');if(!m)return;var n=m.querySelector('.it-nome');" +
    "m.querySelectorAll('.it-regioni a').forEach(function(a){function su(){n.textContent=a.getAttribute('aria-label');}a.addEventListener('mouseenter',su);a.addEventListener('focus',su);a.addEventListener('mouseleave',function(){n.textContent='';});});" +
    "document.querySelectorAll('.fr-legenda a').forEach(function(l){var r=m.querySelector('[data-reg=' + JSON.stringify(l.getAttribute('data-leg')) + ']');if(!r)return;function su(){r.classList.add('on');n.textContent=r.getAttribute('aria-label');}function giu(){r.classList.remove('on');n.textContent='';}l.addEventListener('mouseenter',su);l.addEventListener('focus',su);l.addEventListener('mouseleave',giu);l.addEventListener('blur',giu);});" +
    "m.querySelectorAll('.it-regioni a').forEach(function(a){var l=document.querySelector('.fr-legenda [data-leg=' + JSON.stringify(a.getAttribute('data-reg')) + ']');if(!l)return;a.addEventListener('mouseenter',function(){l.classList.add('on');});a.addEventListener('mouseleave',function(){l.classList.remove('on');});});" +
    "document.querySelectorAll('.it-card').forEach(function(c){var r=m.querySelector('[data-reg=' + JSON.stringify(c.id.slice(8)) + ']');if(!r)return;c.addEventListener('mouseenter',function(){r.classList.add('on');});c.addEventListener('mouseleave',function(){r.classList.remove('on');});});" +
    "})();</script>";
  h = h.replace("</head>", stile + "</head>");
  h = h.replace("</body>", script + "</body>");
  fs.writeFileSync(mod, h);
  esito.mondo_dettagli = { regioni: S.regioni.length, aoc: n, testi_da_app: usati.length, senza_testi: S.regioni.filter(function (r) { return usati.indexOf(r.slug) < 0; }).map(function (r) { return r.slug; }) };
  return "ok";
}

// Approfondimenti sulle regioni francesi: briciole e riquadro «La regione sul sito».
function articoliFr(S) {
  const per = {};
  for (const r of S.regioni) if (r.approfondimento) (per[r.approfondimento] = per[r.approfondimento] || []).push(r);
  const out = [];
  for (const appr in per) {
    const mod = path.join(PUB, "approfondimenti", appr + ".html");
    if (!fs.existsSync(mod)) { out.push(appr + ": pagina assente"); continue; }
    let h = fs.readFileSync(mod, "utf8");
    if (h.indexOf(SEGNO_FR) >= 0) { out.push(appr + ": gia presente"); continue; }
    const segno = "<aside class=" + Q + "lato" + Q + ">";
    if (h.split(segno).length !== 2) { out.push(appr + ": punto di inserimento non trovato"); continue; }
    const regs = per[appr];
    const voci = [];
    for (const r of regs) {
      const geo = "/geografia-del-vino/" + r.slug;
      const pre = regs.length > 1 ? " " + (r.prep || r.nome) : " della regione";
      voci.push("<li><a href='" + geo + "'>La mappa" + esc(pre) + " &#8594;</a></li>");
      voci.push("<li><a href='" + geo + "#aoc'>Le AOC" + esc(pre) + " &#8594;</a></li>");
    }
    voci.push("<li><a href='/geografia-del-vino/francia'>La mappa della Francia &#8594;</a></li>");
    const box = "<div class='card collega-sito' " + SEGNO_FR + "><div class='eyebrow'>La regione sul sito</div><ul class='small'>" + voci.join("") + "</ul></div>";
    h = h.replace(segno, segno + box);
    h = briciolePagina(h, [["Mondo", "/mondo"], [regs[0].nome, "/geografia-del-vino/" + regs[0].slug], ["Approfondimento", "/approfondimenti/" + appr]]);
    h = stileFr(h);
    fs.writeFileSync(mod, h);
    out.push(appr + ": ok");
  }
  return out;
}

// Vino della settimana francese: riquadro «Sulla mappa» dopo la scheda tecnica, come per l'Italia.
function viniFr(S) {
  const dir = path.join(PUB, "vino-della-settimana");
  if (!fs.existsSync(dir)) return ["cartella assente"];
  const dove = {};
  for (const r of S.regioni) for (const g of r.gruppi) for (const v of g.voci) {
    const k = v.href.lastIndexOf("#");
    if (k < 0) continue;
    const id = v.href.slice(k + 1);
    const href = v.href.charAt(0) === "#" ? "/geografia-del-vino/" + r.slug + v.href : v.href;
    if (!dove[id]) dove[id] = { r: r, href: href };
  }
  const out = [];
  for (const f of fs.readdirSync(dir)) {
    if (!f.endsWith(".html")) continue;
    const s = f.slice(0, -5);
    const x = dove[s];
    if (!x) continue;
    const mod = path.join(dir, f);
    let h = fs.readFileSync(mod, "utf8");
    if (h.indexOf(SEGNO_FR) >= 0) { out.push(s + ": gia presente"); continue; }
    const segno = "<aside class=" + Q + "lato" + Q + ">";
    const iSeg = h.indexOf(segno);
    if (iSeg < 0) { out.push(s + ": punto di inserimento non trovato"); continue; }
    const geo = "/geografia-del-vino/" + x.r.slug;
    const voci = ["<li><a href='" + esc(x.href) + "'>La zona sulla mappa &#8594;</a></li>", "<li><a href='" + geo + "#aoc'>Le AOC " + esc(x.r.prep || "") + " &#8594;</a></li>"];
    if (x.r.approfondimento) voci.push("<li><a href='/approfondimenti/" + esc(x.r.approfondimento) + "'>L’approfondimento sulla regione &#8594;</a></li>");
    const box = "<div class='card collega-sito' " + SEGNO_FR + "><div class='eyebrow'>Sulla mappa</div><ul class='small'>" + voci.join("") + "</ul></div>";
    const iTab = h.indexOf("</table>", iSeg);
    const iFine = h.indexOf("</aside>", iSeg);
    const fineScheda = iTab > 0 && iTab < iFine ? h.indexOf("</div>", iTab) : -1;
    const pos = fineScheda > 0 ? fineScheda + 6 : iSeg + segno.length;
    h = h.slice(0, pos) + box + h.slice(pos);
    h = stileFr(h);
    fs.writeFileSync(mod, h);
    out.push(s + ": ok");
  }
  return out;
}

let PAGINE = [];
let FRANCIA = null;
async function main() {
  let indice = [];
  try {
    indice = JSON.parse(await scarica("indice.json"));
    PAGINE = indice.map(function (x) { return x.slug; });
  } catch (e) {
    esito.errori.push("indice: " + String(e && e.message || e));
  }
  try {
    SEZ = JSON.parse(await scarica("sezione-francia.json"));
  } catch (e) {
    SEZ = null;
    esito.errori.push("sezione Francia: " + String(e && e.message || e));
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
      if (slug === "francia") FRANCIA = d;
      if (slug === "italia") esito.vetrina_italia = vetrinaItalia(d);
      esito.pagine.push({ p: "/geografia-del-vino/" + slug, zone: d.zone.length, docg: d.conteggi.docg, doc: d.conteggi.doc, rimando: esito.rimando, fiumi: (d.fiumi || []).length, laghi: (d.laghi || []).length, byte: html.length });
    } catch (e) {
      esito.errori.push(slug + ": " + String(e && e.message || e));
    }
  }
  try {
    esito.mondo = FRANCIA && SEZ ? sezioneMondo(SEZ) : "mappa della Francia o dati della sezione assenti";
    esito.approfondimenti_francia = SEZ ? articoliFr(SEZ) : [];
    esito.vini_francia = SEZ ? viniFr(SEZ) : [];
  } catch (e) {
    esito.errori.push("collegamenti Francia: " + String(e && e.message || e));
  }
  try { fs.mkdirSync(path.join(PUB, "_build"), { recursive: true }); fs.writeFileSync(path.join(PUB, "_build", "geografia.json"), JSON.stringify(esito, null, 1)); } catch (e) {}
  console.log("geografia: " + JSON.stringify(esito));
}
main();
