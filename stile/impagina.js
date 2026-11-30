// Calice e Sapere: impaginazione della home su due colonne (laboratorio, 24/11/2026).
// Eseguito da build-tema.js dopo l'aggiunta del tema. Lavora solo su public/index.html.
// Colonna principale: percorso, rubriche, strumenti (e sezioni non riconosciute).
// Colonna laterale: novita, vino della settimana, frase, in vigna questo mese, app.
// Sul telefono il CSS rimette tutto su una colonna, con la laterale in fondo.
// Se manca il percorso o qualcosa non torna, la pagina resta com'era. Nessun backslash.
// Dal 24/11/2026 (punto 2 del confronto con Quanta): ogni scheda delle rubriche riceve la riga della firma
// sotto il titolo, presa dai dati strutturati (JSON-LD Article) della pagina dell'articolo:
// autore Person -> "Di Nome"; altrimenti "Dalla Redazione" (scelta di Massimo). Data: datePublished, se manca dateModified.
const fs = require("fs");
const path = require("path");

function sezioni(h, da, a) {
  const out = [];
  let i = da;
  while (true) {
    const s = h.indexOf("<section", i);
    if (s < 0 || s >= a) break;
    const e = h.indexOf("</section>", s);
    if (e < 0 || e >= a) break;
    const interno = h.slice(s + 8, e);
    if (interno.indexOf("<section") >= 0) return null; // sezioni annidate: non tocco nulla
    out.push({ s: s, e: e + 10, t: h.slice(s, e + 10) });
    i = e + 10;
  }
  return out;
}

function tipo(t) {
  const apertura = t.slice(0, t.indexOf(">") + 1);
  if (t.indexOf('id="tiles"') >= 0) return "percorso";
  if (apertura.indexOf("rubriche-home") >= 0) return "rubriche";
  if (t.indexOf("Strumenti di studio") >= 0) return "strumenti";
  if (apertura.indexOf("vino-home") >= 0) return "vino";
  if (apertura.indexOf("novita") >= 0) return "novita";
  if (t.indexOf("In vigna questo mese") >= 0) return "invigna";
  if (t.indexOf("La frase della settimana") >= 0) return "frase";
  if (apertura.indexOf("qs-home") >= 0) return "quiz";
  if (t.indexOf("ca-shot") >= 0 && t.indexOf('href="/cantinapp"') >= 0) return "cantinapp";
  return "altro";
}

// Nella colonna laterale il titolo di ogni blocco diventa un link alla stessa pagina del primo pulsante del blocco
// (24/11/2026, segnalato da Massimo: "molti titoli non risultano cliccabili").
function titoloCliccabile(t) {
  const a = t.indexOf("<h2");
  if (a < 0) return t;
  const b = t.indexOf("</h2>", a);
  if (b < 0) return t;
  const h2 = t.slice(a, b + 5);
  if (h2.indexOf("<a ") >= 0) return t;
  const m = /<a [^>]*class=.btn[^>]*href=.([^"' >]+)|<a [^>]*href=.([^"' >]+)[^>]*class=.btn/.exec(t);
  const href = m ? (m[1] || m[2]) : "";
  if (!href || href.indexOf("http") === 0) return t;
  const apre = h2.indexOf(">") + 1;
  const nuovo = h2.slice(0, apre) + '<a class="lato-tit" href="' + href + '">' + h2.slice(apre, h2.length - 5) + "</a></h2>";
  return pulsanti(t.slice(0, a) + nuovo + t.slice(b + 5), href);
}

// Uno standard solo per la colonna laterale, come su Quanta: niente pulsanti.
// Il pulsante che porta dove porta gia il titolo sparisce; gli altri (archivio, app) diventano
// un link di servizio uniforme "lato-piu" (maiuscoletto, freccia rossa).
function pulsanti(t, hrefTitolo) {
  return t.replace(/<a [^>]*>[^<]*<[/]a>/g, function (x) {
    const apertura = x.slice(0, x.indexOf(">") + 1);
    if (!/class=.[^"']*btn/.test(apertura)) return x;
    const m = /href=["']([^"']+)["']/.exec(apertura);
    const href = m ? m[1] : "";
    if (href === hrefTitolo) return "";
    return x.replace(/class=["'][^"']*["']/, 'class="lato-piu"');
  });
}

function impagina(h) {
  const m1 = h.indexOf("<main>");
  const m2 = h.indexOf("</main>");
  if (m1 < 0 || m2 < 0) return { h: h, esito: "saltata: main non trovato" };
  const lista = sezioni(h, m1, m2);
  if (!lista || !lista.length) return { h: h, esito: "saltata: sezioni non riconosciute" };
  const per = {};
  const altre = [];
  for (const x of lista) {
    const k = tipo(x.t);
    if (k === "altro" || per[k]) altre.push(x.t); else per[k] = x.t;
  }
  if (!per.percorso) return { h: h, esito: "saltata: percorso non trovato" };
  // 30/11/2026 (home "a porte", seconda prova): le porte sostituiscono in home il percorso a 10 tessere
  // e gli Strumenti di studio (Massimo: erano una ripetizione, con le stesse immagini). Restano nel menu
  // e dentro la porta "Studiare il vino". Nella colonna principale restano le rubriche ("In evidenza").
  const rubriche = per.rubriche ? per.rubriche.replace('<div class="eyebrow">Le rubriche</div>', '<div class="eyebrow">In evidenza</div>') : "";
  const principale = [rubriche].concat(altre).filter(Boolean).join("");
  const novita = per.novita ? per.novita.split('<a href="/novita">').join('<a class="lato-piu" href="/novita">') : "";
  const laterale = [novita, per.vino, per.invigna, per.cantinapp, per.quiz].filter(Boolean).map(titoloCliccabile).join("");
  const blocco = '<div class="home-grid"><div class="home-main">' + principale + '</div><aside class="home-lato" aria-label="In evidenza">' + laterale + "</aside></div>";
  // tolgo le sezioni dalla fine all'inizio, poi metto il blocco al posto della prima
  let out = h;
  for (let j = lista.length - 1; j >= 0; j--) out = out.slice(0, lista[j].s) + (j === 0 ? blocco : "") + out.slice(lista[j].e);
  const usate = Object.keys(per);
  return { h: out, frase: per.frase || "", esito: "ok: principale " + [per.rubriche && "rubriche"].filter(Boolean).join(", ") + " (percorso e strumenti tolti, sostituiti dalle porte)" + (altre.length ? " + " + altre.length + " altre" : "") + "; laterale " + usate.filter(k => ["novita", "vino", "invigna", "cantinapp", "quiz"].indexOf(k) >= 0).join(", ") };
}

const MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"];
function dataIt(d) {
  const m = /^([0-9]{4})-([0-9]{2})-([0-9]{2})/.exec(String(d || ""));
  if (!m) return "";
  return Number(m[3]) + " " + MESI[Number(m[2]) - 1] + " " + m[1];
}
function esc(t) { return String(t).split("&").join("&amp;").split("<").join("&lt;").split(">").join("&gt;"); }

// Legge dalla pagina dell'articolo l'autore e la data dai dati strutturati.
function datiArticolo(PUB, href) {
  const pulito = href.split("#")[0].split("?")[0].replace(/[/]+$/, "");
  const prove = [path.join(PUB, pulito + ".html"), path.join(PUB, pulito, "index.html")];
  const f = prove.find(p => fs.existsSync(p));
  if (!f) return null;
  const h = fs.readFileSync(f, "utf8");
  // tutti i blocchi JSON-LD, qualunque siano gli altri attributi del tag script
  const parti = h.split("application/ld+json");
  let trovato = null;
  for (let i = 1; i < parti.length; i++) {
    const inizio = parti[i].indexOf(">") + 1;
    const testo = parti[i].slice(inizio, parti[i].indexOf("</script>"));
    try {
      const j = JSON.parse(testo);
      if (j["@type"] !== "Article") continue;
      const a = j.author;
      const nome = a && a["@type"] === "Person" && a.name ? a.name : "";
      const dati = { nome: nome, data: dataIt(j.datePublished || j.dateModified) };
      if (nome) return dati; // un autore dichiarato vale piu di un blocco senza autore
      if (!trovato) trovato = dati;
    } catch (e) {}
  }
  const esito = trovato || { nome: "", data: "" };
  if (!esito.data) esito.data = dataDaContenuti(pulito);
  return esito;
}

// Riserva per la data (25/11/2026): se la pagina non ha datePublished nei dati strutturati
// (oggi Voci del vino), la prende dal campo "data" (AAAA-MM-GG) del file sorgente content/<cartella>/<slug>.json.
function dataDaContenuti(href) {
  try {
    const slug = href.split("/").pop();
    if (!slug || !fs.existsSync("content")) return "";
    for (const cartella of fs.readdirSync("content")) {
      const f = path.join("content", cartella, slug + ".json");
      if (!fs.existsSync(f)) continue;
      const j = JSON.parse(fs.readFileSync(f, "utf8"));
      const d = dataIt(j.data);
      if (d) return d;
    }
  } catch (e) {}
  return "";
}

function firme(PUB, h) {
  const r = { firmate: 0, redazione: 0, senza_pagina: 0 };
  const pezzi = h.split('<article class="rub-card">');
  for (let i = 1; i < pezzi.length; i++) {
    const p = pezzi[i];
    if (p.indexOf("rub-firma") >= 0) continue;
    const fineH3 = p.indexOf("</h3>");
    const m = /<h3><a href="([^"]+)"/.exec(p);
    if (fineH3 < 0 || !m) { r.senza_pagina++; continue; }
    const d = datiArticolo(PUB, m[1]);
    if (!d) { r.senza_pagina++; continue; }
    const chi = d.nome ? "Di " + esc(d.nome) : "Dalla Redazione";
    if (d.nome) r.firmate++; else r.redazione++;
    const riga = '<p class="rub-firma">' + chi + (d.data ? ' <span aria-hidden="true">·</span> ' + d.data : "") + "</p>";
    pezzi[i] = p.slice(0, fineH3 + 5) + riga + p.slice(fineH3 + 5);
  }
  return { h: pezzi.join('<article class="rub-card">'), esito: r };
}

// "Esplora il sito" chiuso di default su tutte le pagine (28/11/2026, scelta di Massimo).
// Il blocco resta nell'HTML (link leggibili da Google e dalle AI anche senza JavaScript):
// cambia solo l'involucro, da titolo + elenco a details/summary chiuso.
const MS_DA = '<p class="ms-t">Esplora il sito</p><ul>';
const MS_A = '<details class="ms-det"><summary class="ms-t">Esplora il sito</summary><ul>';
function mappaChiusa(dir, r) {
  for (const n of fs.readdirSync(dir)) {
    const p = path.join(dir, n);
    const s = fs.statSync(p);
    if (s.isDirectory()) { if (n !== "_build") mappaChiusa(p, r); continue; }
    if (!n.endsWith(".html")) continue;
    const h = fs.readFileSync(p, "utf8");
    const i = h.indexOf(MS_DA);
    if (i < 0) { if (h.indexOf("mappa-sito") >= 0 && h.indexOf("ms-det") < 0) r.altro++; continue; }
    const j = h.indexOf("</ul></div></nav>", i);
    if (j < 0) { r.altro++; continue; }
    fs.writeFileSync(p, h.slice(0, i) + MS_A + h.slice(i + MS_DA.length, j) + "</ul></details></div></nav>" + h.slice(j + 17));
    r.chiuse++;
  }
  return r;
}

module.exports = function (PUB) {
  let mappa = "";
  try { const m = mappaChiusa(PUB, { chiuse: 0, altro: 0 }); mappa = "; esplora chiuso " + m.chiuse + (m.altro ? ", non riconosciuto " + m.altro : ""); }
  catch (e) { mappa = "; esplora: errore " + String(e && e.message || e); }
  return home(PUB) + mappa;
};

// Home "a porte" (30/11/2026, prova nel laboratorio su richiesta di Massimo):
// chi arriva deve capire subito quanto e ampia l'offerta, con lo studio come una delle porte e non l'unica.
// Le immagini sono quelle gia approvate nello stile B (tessere 4:3 e un'apertura di rubrica ritagliata).
const PORTE = [
  { cls: "p-territori", tit: "Territori", href: "/italia",
    txt: "Le regioni d'Italia e i grandi paesi del vino, le DOCG regione per regione e le cantine che siamo andati a vedere da vicino.",
    link: [["/italia", "Italia"], ["/docg", "DOCG"], ["/mondo", "Mondo"], ["/visite-in-cantina", "Visite in cantina"]] },
  { cls: "p-vini", tit: "Vitigni e vini", href: "/vitigni",
    txt: "Le schede dei vitigni, un vino alla settimana raccontato in breve, i confronti per non confondere vini dal nome simile.",
    link: [["/vitigni", "Vitigni"], ["/vino-della-settimana", "Vino della settimana"], ["/vitigni-e-vini", "Vitigni e vini"], ["/da-non-confondere", "Da non confondere"]] },
  { cls: "p-cultura", tit: "Storie e cultura", href: "/biografie",
    txt: "Le persone, i libri, i film e le parole che raccontano il vino, e le voci di chi lo fa ogni giorno.",
    link: [["/biografie", "Biografie"], ["/ciak-si-beve", "Ciak, si beve"], ["/biblioteca", "Biblioteca del sommelier"], ["/parole-nel-bicchiere", "Le parole nel bicchiere"], ["/voci-del-vino", "Voci del vino"]] },
  { cls: "p-tavola", tit: "A tavola", href: "/piatti",
    txt: "Come si ragiona un abbinamento e, ogni settimana, un piatto con il vino che gli sta meglio, spiegato passo per passo.",
    link: [["/piatti", "Il piatto e il suo vino"], ["/abbinamento", "L'abbinamento"]] },
  { cls: "p-studio", tit: "Studiare il vino", href: "/vigna",
    txt: "Dieci tappe dalla vigna al calice, il glossario, i numeri da ricordare e le app per allenarsi all'esame.",
    // le dieci tappe (stesso ordine delle tessere di app.js) si aprono dentro la porta (30/11/2026, Massimo:
    // un solo link "Le dieci tappe" portava soltanto alla prima)
    tappe: [["/vigna", "La vigna"], ["/cantina", "La cantina"], ["/bollicine", "Bollicine"], ["/speciali", "Passiti e liquorosi"], ["/degustazione", "Degustazione"], ["/italia", "Italia"], ["/mondo", "Mondo"], ["/abbinamento", "Abbinamento"], ["/responsabile", "Bere responsabile"], ["/quiz", "Quiz"]],
    link: [["/glossario", "Glossario"], ["/numeri", "Numeri da ricordare"], ["/in-vigna", "In vigna questo mese"], ["/quiz-sommelier", "Quiz Sommelier"], ["/cantinapp", "CantinApp"]] }
];

// Varianti di impaginazione delle porte (30/11/2026, prova nel laboratorio): Massimo trova le cinque colonne
// uguali "scolastiche". Ogni porta porta con se anche numero, occhiello, titolo e una riga di richiami in corsivo;
// il foglio di stile mostra solo cio che serve alla variante scelta con ?v=a|b|c (senza parametro: quella attuale).
const PORTE_TITOLO = {
  "p-territori": "Dalle Alpi all&rsquo;Etna, e oltre: i luoghi che fanno il vino",
  "p-vini": "Un vitigno, cento vini",
  "p-cultura": "Chi ha fatto la storia del vino, e chi l&rsquo;ha raccontata",
  "p-tavola": "Il piatto giusto per ogni bicchiere",
  "p-studio": "Dalla vigna al calice, in dieci tappe"
};
const PORTE_SCELTA = '<script>(function(){var v=new URLSearchParams(location.search).get("v");if(v==="a"||v==="b"||v==="c"){document.documentElement.setAttribute("data-porte",v);}})();</script>';
function htmlPorte() {
  const schede = PORTE.map(function (p, i) {
    const voci = p.link.map(l => '<li><a href="' + l[0] + '">' + esc(l[1]).split("'").join("&rsquo;") + "</a></li>").join("");
    const richiami = p.link.map(l => '<a href="' + l[0] + '">' + esc(l[1]).split("'").join("&rsquo;") + "</a>").join('<span class="psep"> · </span>');
    const tappe = p.tappe ? '<details class="porta-tappe"><summary>Le dieci tappe</summary><ol>' + p.tappe.map(l => '<li><a href="' + l[0] + '">' + esc(l[1]) + "</a></li>").join("") + "</ol></details>" : "";
    return '<article class="porta"><a class="pimg ' + p.cls + '" href="' + p.href + '" aria-hidden="true" tabindex="-1"></a>' +
      '<span class="pnum" aria-hidden="true">0' + (i + 1) + "</span>" +
      '<p class="pkick">' + esc(p.tit) + "</p>" +
      '<p class="ptitolo"><a href="' + p.href + '">' + (PORTE_TITOLO[p.cls] || esc(p.tit)) + "</a></p>" +
      '<h3><a href="' + p.href + '">' + esc(p.tit) + "</a></h3>" +
      '<p class="ptesto">' + esc(p.txt).split("'").join("&rsquo;") + "</p>" +
      tappe +
      "<ul>" + voci + "</ul>" +
      '<p class="prich">' + richiami + "</p></article>";
  }).join("");
  const prove = '<p class="porte-prove">Prova di impaginazione: <a href="/?v=">attuale</a> · <a href="/?v=a">A, sommario</a> · <a href="/?v=b">B, indice numerato</a> · <a href="/?v=c">C, mosaico</a></p>';
  return PORTE_SCELTA + '<section class="blk porte" id="porte"><div class="wrap"><div class="head"><div class="eyebrow">Che cosa trovi su Calice e Sapere</div>' +
    '<h2>Parliamo di…</h2>' + prove + '</div><div class="porte-griglia">' + schede + "</div></div></section>";
}

// Nuova apertura della home: la frase proposta da Massimo; lo studio resta tra i pulsanti.
const H1_NUOVO = "Il vino &egrave; molto pi&ugrave; di ci&ograve; che trovi nel bicchiere";
const LEAD_NUOVO = "Storie, territori, persone e cultura per conoscere il vino e goderlo meglio. E, per chi vuole andare a fondo, un percorso di studio dalla vigna al calice.";
const PULSANTI_NUOVI = '<a class="btn" href="#porte">Esplora il sito</a>' + " " + '<a class="btn ghost" href="/vigna">Inizia a studiare</a>';
function apertura(h) {
  const r = { h: h, fatto: [] };
  const b = h.indexOf('<div class="banner"');
  if (b < 0) return r;
  const fine = h.indexOf('<div class="home-grid">', b);
  if (fine < 0) return r;
  let t = h.slice(b, fine);
  const a1 = t.indexOf("<h1>"), a2 = t.indexOf("</h1>");
  if (a1 >= 0 && a2 > a1) { t = t.slice(0, a1 + 4) + H1_NUOVO + t.slice(a2); r.fatto.push("titolo"); }
  const l1 = t.indexOf('<p class="lead">'), l2 = l1 >= 0 ? t.indexOf("</p>", l1) : -1;
  if (l1 >= 0 && l2 > l1) { t = t.slice(0, l1 + 16) + LEAD_NUOVO + t.slice(l2); r.fatto.push("sommario"); }
  const p1 = t.indexOf('<a class="btn"'), p2 = t.indexOf("</div>", p1);
  if (p1 >= 0 && p2 > p1) { t = t.slice(0, p1) + PULSANTI_NUOVI + t.slice(p2); r.fatto.push("pulsanti"); }
  r.h = h.slice(0, b) + t + h.slice(fine);
  return r;
}

function porte(h, frase) {
  if (h.indexOf('id="porte"') >= 0) return { h: h, esito: "porte gia presenti" };
  const i = h.indexOf('<div class="home-grid">');
  if (i < 0) return { h: h, esito: "porte saltate: home-grid non trovata" };
  const ap = apertura(h);
  const j = ap.h.indexOf('<div class="home-grid">');
  const ff = fascia(frase || "");
  return { h: ap.h.slice(0, j) + htmlPorte() + ff.html + ap.h.slice(j), esito: "porte 5; apertura " + (ap.fatto.join(", ") || "non toccata") + "; frase " + ff.esito };
}

// Frase della settimana fuori schema (30/11/2026, scelta B di Massimo): fascia a tutta larghezza
// fra le porte e "In evidenza", parole giganti in Gloock, una parola in corsivo rosso.
// La parola si sceglie in content/frasi-evidenza.json ({"AAAA-MM-GG del campo dal": "parola"});
// se manca, la frase esce tutta nera. Testo e autore da content/frasi.json (voce con lo stesso testo),
// altrimenti dalla sezione costruita da build.js. Corpo in tre misure secondo la lunghezza.
function testoPiano(t) { return String(t).replace(/<[^>]*>/g, "").replace(/&rsquo;/g, "’").replace(/&amp;/g, "&").trim(); }
function leggiJson(f) { try { return JSON.parse(fs.readFileSync(f, "utf8")); } catch (e) { return null; } }
function fascia(sez) {
  if (!sez) return { html: "", esito: "assente" };
  const m = /<h2[^>]*>([^]*?)<[/]h2>/.exec(sez);
  let testo = m ? testoPiano(m[1]) : "";
  testo = testo.replace(/^[«"“]+/, "").replace(/[»"”]+$/, "").trim();
  if (!testo) return { html: "", esito: "testo non trovato" };
  const am = /<strong>([^<]+)<[/]strong>/.exec(sez);
  let autore = am ? testoPiano(am[1]) : "";
  // fonte (30/11/2026, richiesta di Massimo): campo "opera" di frasi.json, altrimenti il resto della riga dopo l'autore
  const fm = /<[/]strong>([^<]*)</.exec(sez);
  let fonte = fm ? testoPiano(fm[1]).replace(/^[,;:. ]+/, "") : "";
  let dal = "";
  const archivio = leggiJson(path.join("content", "frasi.json"));
  if (archivio && Array.isArray(archivio.frasi)) {
    const v = archivio.frasi.find(x => x && x.testo && testoPiano(x.testo) === testo);
    if (v) { dal = v.dal || ""; if (v.autore) autore = v.autore; if (v.opera) fonte = v.opera; }
  }
  const evid = leggiJson(path.join("content", "frasi-evidenza.json")) || {};
  const parola = dal && evid[dal] ? String(evid[dal]) : "";
  let corpo = esc(testo);
  let colorata = false;
  if (parola) {
    const k = corpo.indexOf(esc(parola));
    if (k >= 0) { corpo = corpo.slice(0, k) + '<em class="ff-parola">' + esc(parola) + "</em>" + corpo.slice(k + esc(parola).length); colorata = true; }
  }
  const misura = testo.length <= 40 ? "ff-l" : testo.length <= 80 ? "ff-m" : "ff-s";
  const html = '<section class="blk frase-fascia" id="frase" aria-label="La frase della settimana"><div class="wrap">' +
    '<p class="ff-testo ' + misura + '">' + corpo + "</p>" +
    '<div class="ff-piede"><span class="ff-linea" aria-hidden="true"></span><div class="ff-chi-box"><p class="ff-chi">' + esc(autore) + ' <span aria-hidden="true">·</span> la frase della settimana</p>' +
    (fonte ? '<p class="ff-fonte">' + esc(fonte) + "</p>" : "") + "</div>" +
    '<a class="ff-tutte" href="/frasi">Tutte le frasi</a></div></div></section>';
  return { html: html, esito: misura + (colorata ? ", parola in rosso" : ", senza parola in rosso") + (dal ? ", dal " + dal : "") + (fonte ? ", con fonte" : ", senza fonte") };
}

function home(PUB) {
  const f = path.join(PUB, "index.html");
  if (!fs.existsSync(f)) return "saltata: index.html mancante";
  const h = fs.readFileSync(f, "utf8");
  if (h.indexOf("home-grid") >= 0) return "gia presente";
  const r = impagina(h);
  let esito = r.esito;
  let out = r.h;
  try {
    const pr = porte(out, r.frase);
    out = pr.h;
    esito += "; " + pr.esito;
  } catch (e) { esito += "; porte: errore " + String(e && e.message || e); }
  try {
    const fr = firme(PUB, out);
    out = fr.h;
    esito += "; firme " + JSON.stringify(fr.esito);
  } catch (e) { esito += "; firme: errore " + String(e && e.message || e); }
  if (out !== h) fs.writeFileSync(f, out);
  return esito;
}
module.exports.impagina = impagina;
module.exports.firme = firme;
