# Geografia del vino – dati delle mappe

Dati delle pagine `/geografia-del-vino/<regione>` di [caliceesapere.it](https://caliceesapere.it), letti da `build-geografia.js` durante la costruzione su Vercel (a un commit preciso).

- `piemonte.json`: contorno della regione, confini delle province, capoluoghi, e per ogni DOCG/DOC il tracciato SVG, le province, il numero di comuni e il link al disciplinare.

Come sono fatte le zone: unione dei confini comunali ISTAT dei comuni elencati nell'art. 3 dei disciplinari. Dove un comune è compreso solo in parte, la mappa lo disegna intero.

Fonti e licenze:
- Confini di comuni, province e regione: ISTAT, tramite openpolis/geojson-italy (CC BY 4.0).
- Elenchi dei comuni: disciplinari di produzione pubblicati dalla Regione Piemonte; per le zone non ancora controllate sul disciplinare, Candiago e altri (2022), *A geospatial inventory of regulatory information for wine protected designations of origin in Europe*, Scientific Data (CC BY 4.0).
