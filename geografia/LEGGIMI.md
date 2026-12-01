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
