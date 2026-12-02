# Geografia del vino – dati delle mappe

Dati delle pagine `/geografia-del-vino/<regione>` di [caliceesapere.it](https://caliceesapere.it), letti da `build-geografia.js` durante la costruzione su Vercel (a un commit preciso).

- `piemonte.json`: contorno della regione, confini delle province, capoluoghi, e per ogni DOCG/DOC il tracciato SVG, le province, il numero di comuni e il link al disciplinare.

Come sono fatte le zone: unione dei confini comunali ISTAT dei comuni elencati nell'art. 3 dei disciplinari. Dove un comune è compreso solo in parte, la mappa lo disegna intero.

Fonti e licenze:
- Confini di comuni, province e regione: ISTAT, tramite openpolis/geojson-italy (CC BY 4.0).
- Elenchi dei comuni: disciplinari di produzione pubblicati dalla Regione Piemonte; per le zone non ancora controllate sul disciplinare, Candiago e altri (2022), *A geospatial inventory of regulatory information for wine protected designations of origin in Europe*, Scientific Data (CC BY 4.0).
- `mappa.js` e `mappa.css`: mappa interattiva (zoom con dita, rotella e pulsanti; nomi dei vini che compaiono ingrandendo, senza sovrapposizioni; inquadratura automatica della zona scelta). `build-geografia.js` li copia in `/geografia-del-vino/`.
- Rilievo (colori dal 1/12 su richiesta di Massimo: montagna marrone, collina marrone molto chiaro, pianura verde chiaro): zone altimetriche ISTAT dei comuni (montagna, collina, pianura; dati 2018 da una copia pubblica del file ISTAT, comuni nati da fusioni con la zona dei comuni d'origine).
- Fiumi e laghi: Natural Earth (pubblico dominio), per ora solo i principali (Po, Tanaro, Dora Baltea, Ticino, Varaita, Lago Maggiore, registrato in Natural Earth con il nome sbagliato "Lago di Como"). Cime: Monviso (3841 m) e Monte Rosa.
- Ettari: superficie di tutti i comuni della zona (proiezione equivalente ETRS89-LAEA), arrotondata alle centinaia; non è la superficie vitata. Sotto il nome sulla mappa e nella scheda.

## Francia (dal 1/12/2026, prova nel laboratorio)
- `francia.json`: le 365 AOC dei vini sulla mappa della Francia, disegnate sulle aree geografiche INAO (comuni dei cahiers des charges). `borgogna.json`: le 84 AOC della Borgogna (7 regionali, 44 comunali, 33 grands crus) disegnate sulla delimitazione parcellare INAO (le vigne).
- Script: `script/geo_francia.py` (legge i file INAO scaricati da data.gouv.fr il 1/12/2026, il registro UE eAmbrosia e i riquadri Copernicus; vedi l'intestazione). `script/verifiche-francia.json`: regione del vino, fascicolo UE e comuni di ogni AOC.
- Elenco: le AOC dell'area INAO, confrontate con eAmbrosia. Tolta Graves supérieures (cancellata nel registro UE il 9/11/2026). Aggiunta Blaye (stessi 41 comuni di Côtes de Bordeaux Blaye). Laudun, Grés de Montpellier e Montpeyroux: AOC francesi in attesa di registrazione UE. Fuori mappa: Sainte-Foy-Bordeaux e Cabernet de Saumur (nel registro UE ma non piu' AOC a se' per l'INAO), Côtes de Blaye (in cancellazione).
- Terreno: Copernicus GLO-90, montagna da 600 m (700 in Corsica). dem.py ora legge anche i riquadri a ovest di Greenwich.
- `build-geografia.js`: le mappe con il campo `testi` nel JSON usano paginaTesti() (titoli, legenda, filtri, elenco e briciole dal JSON; modello /mondo). Le pagine italiane escono identiche (verificato byte per byte in locale).
- `mappa.js`: attributi facoltativi data-vista, data-ordine, data-soglie, data-unita; senza attributi si comporta come prima. `mappa.css`: classi nuove t-gc, t-com, t-reg.
- Borgogna per zone (2/12/2026): `borgogna.json` è la mappa d'insieme con le 6 zone del BIVB (nomi brevi), `borgogna-<zona>.json` le 6 tavole. Script `script/geo_borgogna.py` + `script/zone_borgogna.py`.
- Le altre regioni (2/12/2026, stesso metodo): `script/geo_regioni.py` con la configurazione `script/regioni_config.py`.
  - Con zone (mappa d'insieme `<regione>.json` + tavole `<regione>-<zona>.json`): Loira (5 zone, InterLoire/BIVC), Bordeaux (6, Agreste DRAAF 2020), Valle del Rodano (3, Inter Rhône), Languedoc-Roussillon (2, CIVL/CIVR, per dipartimento), Sud-Ovest (4, guida Hachette).
  - Alsazia (2/12, su richiesta di Massimo): 2 zone, Bas-Rhin e Haut-Rhin, come il disciplinare dell'Alsace grand cru (14 + 37 grands crus).
  - Champagne (2/12, su richiesta di Massimo): 4 zone (ministero dell'Agricoltura; Union des Maisons de Champagne: 94/103/58/64 crus). Comuni per zona dall'elenco dei 319 crus di Pépites en Champagne (pepites-en-champagne.fr/fr/blog/atlas-des-crus-de-champagne), scelto da Massimo perché un elenco ufficiale non si trova; i conteggi tornano con l'Union. Copia dell'elenco in `script/champagne_crus.py`, comuni (codici INSEE) in `script/champagne-comuni.json`.
  - Senza zone (una tavola `<regione>.json`): Lorena, Beaujolais (10 crus), Jura, Savoia e Bugey, Provenza, Corsica, Charente.
  - AOC sulle vigne INAO; senza delimitazione parcellare nei dati INAO (Champagne, Coteaux champenois, Rosé des Riceys, Pineau des Charentes, Bellet, Cassis, Duché d'Uzès) sull'area geografica, detto nella scheda.
  - Comuni -> zona: quota piu' alta della superficie delle AOC di zona; comuni con sole AOC regionali alla zona piu' vicina. AOC regionali = non elencate in una zona (nelle regioni senza zone: elenco esplicito o AOC che copre il 60% dei comuni e la meta' di quelli delle altre).
  - Peso: oltre 380 KB le geometrie si semplificano di piu' (fattore 1,5 alla volta). `geo_francia.py` porta ogni AOC alla tavola della sua zona o alla mappa della regione (ZONA_AOC dalla stessa configurazione).
  - Durata: 1-10 minuti per regione; Languedoc-Roussillon e Bordeaux le piu' lente. Non lanciarne due insieme: la memoria non basta.

## Sezione Francia in /mondo (2/12/2026, laboratorio)
Richiesta di Massimo: replicare la navigazione dell'Italia (mappa delle regioni, schede, vini della regione).
Scelte di Massimo: dentro /mondo; Lorena, Savoia e Bugey, Charente senza testi; elenco delle AOC per zona; nessun filtro.
- `script/sezione_francia.py` legge `francia.json` e le pagine delle regioni e scrive `sezione-francia.json`:
  sagome delle 15 regioni (unione delle aree delle loro AOC) ed elenco delle AOC per zona con il link alla tavola.
- `build-geografia-lab.js` lo usa per: /mondo (mappa cliccabile e schede, testi da app.js), elenco «Le AOC» nelle pagine
  delle regioni (#aoc), briciole Mondo › Regione › Zona, riquadro «La regione sul sito» negli approfondimenti francesi,
  riquadro «Sulla mappa» nei vini della settimana francesi (Chablis, Champagne, Sauternes).
