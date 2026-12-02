/* Calice e Sapere - Geografia del vino: mappa interattiva (zoom, spostamento, nomi dei vini).
   Legge i dati da <script type="application/json" id="geo-dati">. Nessuna libreria esterna. */
(function () {
  var datiEl = document.getElementById("geo-dati");
  var M = document.querySelector(".geo-mappa");
  var K = document.querySelector(".geo-scheda");
  var E = document.querySelector(".geo-elenco");
  if (!datiEl || !M || !K || !E) return;
  var D = JSON.parse(datiEl.textContent);
  var S = M.getAttribute("data-regione");
  var svg = M.querySelector("svg");
  /* Forme uguali scritte una volta sola nella pagina: si copiano qui. */
  Array.prototype.slice.call(svg.querySelectorAll("path[data-come]")).forEach(function (p) {
    var o = svg.querySelector("path[data-z='" + p.getAttribute("data-come") + "']");
    if (o) p.setAttribute("d", o.getAttribute("d"));
  });
  var base = svg.getAttribute("viewBox").split(" ").map(Number);
  var vb = base.slice();
  var vista = M.getAttribute("data-vista") || "DOCG";
  var ORD = (M.getAttribute("data-ordine") || "DOCG").split(",");
  var SG = null;
  try { SG = JSON.parse(M.getAttribute("data-soglie") || "null"); } catch (x) { SG = null; }
  var UN = M.getAttribute("data-unita") ? M.getAttribute("data-unita").split("|") : null;
  function rango(t) { var i = ORD.indexOf(t); return i < 0 ? ORD.length : i; }
  var scelta = null;
  var MAX = +M.getAttribute("data-max") || 8;
  var SOGLIA = +M.getAttribute("data-soglia") || 1.5;
  var SOGLIA_COMUNI = 1.6;
  var ACQUA = +M.getAttribute("data-acqua") || 1;

  function tutti(s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); }
  function scala() { return base[2] / vb[2]; }
  /* Il disegno e' adattato al riquadro mantenendo le proporzioni (preserveAspectRatio "meet"):
     la scala vera e' la minore tra larghezza e altezza, con margini centrati. */
  function adatta() {
    var r = svg.getBoundingClientRect();
    if (!r.width || !r.height) return { k: 1, ox: 0, oy: 0, r: r };
    var k = Math.min(r.width / vb[2], r.height / vb[3]);
    return { k: k, ox: (r.width - vb[2] * k) / 2, oy: (r.height - vb[3] * k) / 2, r: r };
  }
  function pxUtente() { return 1 / adatta().k; }

  function limita() {
    var s = Math.min(MAX, Math.max(1, base[2] / vb[2]));
    var w = base[2] / s, h = base[3] / s;
    var x = Math.min(Math.max(vb[0], base[0]), base[0] + base[2] - w);
    var y = Math.min(Math.max(vb[1], base[1]), base[1] + base[3] - h);
    vb = [x, y, w, h];
  }

  function applica() {
    limita();
    svg.setAttribute("viewBox", vb.join(" "));
    var s = scala();
    var u = pxUtente();
    M.classList.toggle("zoom", s > 1.05);
    svg.style.touchAction = s > 1.05 ? "none" : "pan-y";
    tutti(".citta text, .acqua text, .cime text", svg).forEach(function (t) { t.setAttribute("font-size", (13 * u).toFixed(2)); t.style.strokeWidth = (3 * u).toFixed(2); });
    tutti(".acqua text", svg).forEach(function (t) { t.style.display = s >= ACQUA ? "" : "none"; });
    tutti(".citta circle", svg).forEach(function (c) { c.setAttribute("r", (3.2 * u).toFixed(2)); });
    tutti(".cime path", svg).forEach(function (p) {
      var x = +p.getAttribute("data-x"), y = +p.getAttribute("data-y"), r = 4 * u;
      p.setAttribute("d", "M" + x + " " + (y - r) + "L" + (x + r) + " " + (y + r * 0.7) + "L" + (x - r) + " " + (y + r * 0.7) + "Z");
    });
    tutti(".citta text", svg).forEach(function (t) { t.setAttribute("x", (+t.getAttribute("data-x") + 5 * u).toFixed(1)); t.setAttribute("y", (+t.getAttribute("data-y") + 4 * u).toFixed(1)); });
    tutti(".cime text", svg).forEach(function (t) { t.setAttribute("x", (+t.getAttribute("data-x") + 6 * u).toFixed(1)); t.setAttribute("y", (+t.getAttribute("data-y") + 4 * u).toFixed(1)); });
    etichette(s, u);
  }

  /* Nomi dei vini: DOCG dal primo ingrandimento, DOC piu avanti; mai sovrapposti. */
  function etichette(s, u) {
    var occupati = [];
    var g = svg.querySelector(".nomi");
    var testi = tutti("text", g);
    var ordine = testi.map(function (t) { return t; }).sort(function (a, b) {
      var za = a.getAttribute("data-z"), zb = b.getAttribute("data-z");
      if (za === scelta) return -1;
      if (zb === scelta) return 1;
      var ta = rango(D[za].t), tb = rango(D[zb].t);
      if (ta !== tb) return ta - tb;
      return (+a.getAttribute("data-a")) - (+b.getAttribute("data-a"));
    });
    ordine.forEach(function (t) {
      var id = t.getAttribute("data-z");
      var z = D[id];
      var soglia = SG && SG[z.t] != null ? SG[z.t] : (z.t === "DOCG" ? SOGLIA : 2.6);
      var visibileFiltro = vista === "tutte" || z.t === vista;
      var x = +t.getAttribute("x"), y = +t.getAttribute("y");
      var dentro = x > vb[0] && x < vb[0] + vb[2] && y > vb[1] && y < vb[1] + vb[3];
      var mostra = visibileFiltro && dentro && (s >= soglia || id === scelta);
      t.setAttribute("font-size", ((id === scelta ? 16 : 15) * u).toFixed(2));
      t.style.strokeWidth = (3.5 * u).toFixed(2);
      t.style.display = mostra ? "" : "none";
      if (!mostra) return;
      var b = t.getBBox();
      var m = 2 * u;
      var r = [b.x - m, b.y - m, b.x + b.width + m, b.y + b.height + m];
      var urta = occupati.some(function (o) { return r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1]; });
      if (urta && id !== scelta) { t.style.display = "none"; return; }
      occupati.push(r);
    });
    /* Nomi dei comuni (solo mappe che li hanno): dopo i vini, dal primo ingrandimento, mai sovrapposti. */
    var gc = svg.querySelector(".comuni");
    if (!gc) return;
    tutti(".citta text", svg).forEach(function (t) {
      var b = t.getBBox();
      occupati.push([b.x, b.y, b.x + b.width, b.y + b.height]);
    });
    tutti("text", gc).forEach(function (t) {
      var x = +t.getAttribute("x"), y = +t.getAttribute("y");
      var dentro = x > vb[0] && x < vb[0] + vb[2] && y > vb[1] && y < vb[1] + vb[3];
      var mostra = dentro && s >= SOGLIA_COMUNI;
      t.setAttribute("font-size", (12 * u).toFixed(2));
      t.style.strokeWidth = (3 * u).toFixed(2);
      t.style.display = mostra ? "" : "none";
      if (!mostra) return;
      var b = t.getBBox();
      var m = 2 * u;
      var r = [b.x - m, b.y - m, b.x + b.width + m, b.y + b.height + m];
      if (occupati.some(function (o) { return r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1]; })) { t.style.display = "none"; return; }
      occupati.push(r);
    });
  }

  function zoomA(fattore, cx, cy) {
    var s = Math.min(MAX, Math.max(1, scala() * fattore));
    var w = base[2] / s, h = base[3] / s;
    var fx = (cx - vb[0]) / vb[2], fy = (cy - vb[1]) / vb[3];
    vb = [cx - fx * w, cy - fy * h, w, h];
    applica();
  }

  function puntoUtente(clientX, clientY) {
    var a = adatta();
    return [vb[0] + (clientX - a.r.left - a.ox) / a.k, vb[1] + (clientY - a.r.top - a.oy) / a.k];
  }

  /* Pulsanti */
  tutti(".geo-zoom button").forEach(function (b) {
    b.addEventListener("click", function () {
      var a = b.getAttribute("data-a");
      var cx = vb[0] + vb[2] / 2, cy = vb[1] + vb[3] / 2;
      if (a === "piu") zoomA(1.6, cx, cy);
      else if (a === "meno") zoomA(1 / 1.6, cx, cy);
      else { vb = base.slice(); applica(); }
    });
  });

  /* Rotella */
  svg.addEventListener("wheel", function (e) {
    e.preventDefault();
    var p = puntoUtente(e.clientX, e.clientY);
    zoomA(e.deltaY < 0 ? 1.25 : 0.8, p[0], p[1]);
  }, { passive: false });

  /* Trascinamento e pizzico */
  var punti = {};
  var mosso = 0;
  var inizio = null;
  function quanti() { return Object.keys(punti).length; }
  svg.addEventListener("pointerdown", function (e) {
    punti[e.pointerId] = [e.clientX, e.clientY];
    mosso = 0;
    if (quanti() === 2) {
      var k = Object.keys(punti);
      var a = punti[k[0]], b = punti[k[1]];
      inizio = { d: Math.hypot(a[0] - b[0], a[1] - b[1]), s: scala() };
    }
  });
  svg.addEventListener("pointermove", function (e) {
    if (!punti[e.pointerId]) return;
    var prima = punti[e.pointerId];
    var ora = [e.clientX, e.clientY];
    punti[e.pointerId] = ora;
    if (quanti() === 1) {
      if (scala() <= 1.05 && e.pointerType === "touch") return;
      var u = pxUtente();
      var dx = (ora[0] - prima[0]) * u, dy = (ora[1] - prima[1]) * u;
      mosso += Math.abs(dx) + Math.abs(dy);
      if (mosso > 3 * u) { try { svg.setPointerCapture(e.pointerId); } catch (x) {} }
      vb[0] -= dx; vb[1] -= dy;
      applica();
    } else if (quanti() === 2 && inizio) {
      var k = Object.keys(punti);
      var a = punti[k[0]], b = punti[k[1]];
      var d = Math.hypot(a[0] - b[0], a[1] - b[1]);
      var c = puntoUtente((a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
      var obiettivo = Math.min(MAX, Math.max(1, inizio.s * d / inizio.d));
      zoomA(obiettivo / scala(), c[0], c[1]);
      mosso = 99;
    }
  });
  function fine(e) { delete punti[e.pointerId]; if (quanti() < 2) inizio = null; }
  svg.addEventListener("pointerup", fine);
  svg.addEventListener("pointercancel", fine);

  /* Filtri e scelta della zona */
  function mostra(v) {
    vista = v;
    tutti(".geo-filtri button").forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-v") === v ? "true" : "false"); });
    tutti(".geo-mappa .z").forEach(function (p) { var z = D[p.getAttribute("data-z")]; p.classList.toggle("via", v !== "tutte" && z.t !== v); });
    tutti(".geo-elenco [data-gruppo]").forEach(function (g) { g.classList.toggle("via", v !== "tutte" && g.getAttribute("data-gruppo") !== v); });
    applica();
  }

  function inquadra(p) {
    var b = p.getBBox();
    var pad = Math.max(b.width, b.height) * 0.35 + 8;
    var w = Math.max(b.width + pad * 2, base[2] / MAX), h = Math.max(b.height + pad * 2, base[3] / MAX);
    var s = Math.min(base[2] / w, base[3] / h, MAX);
    s = Math.max(1, s);
    var cx = b.x + b.width / 2, cy = b.y + b.height / 2;
    vb = [cx - base[2] / s / 2, cy - base[3] / s / 2, base[2] / s, base[3] / s];
  }

  function scegli(id, dalHash) {
    var z = D[id];
    if (!z) return;
    scelta = id;
    if (vista !== "tutte" && z.t !== vista) mostra(z.t);
    M.classList.add("scelta");
    var sel = null;
    tutti(".geo-mappa .z").forEach(function (p) {
      var on = p.getAttribute("data-z") === id;
      p.classList.toggle("on", on);
      if (on) { sel = p; p.parentNode.appendChild(p); }
    });
    tutti(".geo-elenco button").forEach(function (b) { b.classList.toggle("on", b.getAttribute("data-z") === id); });
    var h = "<p class=\"et\">" + z.t + "</p><h2>" + z.n + "</h2><p>" + (UN ? (z.p.length > 1 ? UN[1] : UN[0]) + ": " : (z.p.length > 1 ? "Province" : "Provincia") + " di ") + z.p.join(", ") + "</p>" + (z.c ? "<p>" + z.c + (z.c === 1 ? " comune" : " comuni") + " nella zona di produzione</p>" : "");
    if (z.o) h += "<p class=\"geo-verifica\">" + z.o + "</p>";
    if (z.r) h += "<a href=\"/geografia-del-vino/" + z.r + "\">" + (z.rl || "La mappa della regione") + "</a>";
    if (z.a) h += "<a href=\"/docg/" + (z.r || S) + "#" + z.a + "\">La scheda della DOCG</a>";
    if (z.l) h += "<a href=\"" + z.l + "\" rel=\"noopener\" target=\"_blank\">Il disciplinare</a>";
    K.innerHTML = h;
    if (sel) inquadra(sel);
    applica();
    if (!dalHash && history.replaceState) history.replaceState(null, "", "#" + id);
  }

  tutti(".geo-filtri button").forEach(function (b) {
    b.addEventListener("click", function () { scelta = null; M.classList.remove("scelta"); tutti(".geo-mappa .z.on").forEach(function (p) { p.classList.remove("on"); }); mostra(b.getAttribute("data-v")); });
  });
  svg.addEventListener("click", function (e) {
    if (mosso > 3 * pxUtente()) return;
    var t = e.target;
    if (t && t.getAttribute) {
      var id = t.getAttribute("data-z");
      if (id) scegli(id);
    }
  });
  E.addEventListener("click", function (e) {
    var t = e.target;
    if (t && t.getAttribute && t.getAttribute("data-z")) {
      scegli(t.getAttribute("data-z"));
      if (window.innerWidth < 900) M.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  });
  window.addEventListener("resize", applica);

  mostra(vista);
  var h0 = location.hash.slice(1);
  if (h0 && D[h0]) scegli(h0, true);
})();
