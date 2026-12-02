# Comuni dall'art. 3 dei disciplinari MASAF (archivi 7z del 2/12/2026)
OP_I="Borgo Priolo, Borgoratto Mormorolo, Bosnasco, Calvignano, Canevino, Canneto Pavese, Castana, Cecima, Godiasco, Golferenzo, Lirio, Montalto Pavese, Montecalvo Versiggia, Montescano, Montù Beccaria, Mornico Losana, Oliva Gessi, Pietra de' Giorgi, Rocca de' Giorgi, Rocca Susella, Rovescala, Ruino, San Damiano al Colle, Santa Maria della Versa, Torrazza Coste, Volpara, Zenevredo"
OP_P="Broni, Casteggio, Cigognola, Codevilla, Corvino San Quirico, Fortunago, Montebello della Battaglia, Montesegale, Ponte Nizza, Redavalle, Retorbido, Rivanazzano, Santa Giuletta, Stradella, Torricella Verzate"
S=lambda s:[x.strip() for x in s.split(",") if x.strip()]
A={
"Oltrepò Pavese":S(OP_I)+S(OP_P),
"Bonarda dell'Oltrepò Pavese":S(OP_I)+S(OP_P),
"Pinot nero dell'Oltrepò Pavese":S(OP_I)+S(OP_P),
"Oltrepò Pavese Pinot grigio":S(OP_I)+S(OP_P),
"Casteggio":S("Casteggio, Borgo Priolo, Corvino San Quirico, Montebello della Battaglia, Calvignano, Oliva Gessi, Torrazza Coste"),
"Buttafuoco dell'Oltrepò Pavese / Buttafuoco":S("Stradella, Broni, Canneto Pavese, Montescano, Castana, Cigognola, Pietra de' Giorgi"),
"Curtefranca":S("Paratico, Capriolo, Adro, Erbusco, Corte Franca, Iseo, Ome, Monticelli Brusati, Rodengo Saiano, Paderno Franciacorta, Passirano, Provaglio d'Iseo, Cellatica, Gussago, Cologne, Coccaglio, Rovato, Cazzago San Martino, Brescia"),
"San Colombano al Lambro / San Colombano":S("San Colombano al Lambro, Graffignana, Sant'Angelo Lodigiano, Miradolo Terme, Inverno e Monteleone"),
"Garda Colli Mantovani":S("Castiglione delle Stiviere, Cavriana, Monzambano, Ponti sul Mincio, Solferino, Volta Mantovana"),
"Botticino":S("Brescia, Botticino, Rezzato"),
"Cellatica":S("Rodengo Saiano, Gussago, Cellatica, Collebeato, Brescia"),
"Capriano del Colle":S("Capriano del Colle, Poncarale"),
"Riviera del Garda Bresciano / Garda Bresciano":S("Limone sul Garda, Tremosine sul Garda, Tignale, Gargnano, Capovalle, Idro, Treviso Bresciano, Provaglio Val Sabbia, Sabbio Chiese, Vobarno, Toscolano-Maderno, Gardone Riviera, Salò, Roè Volciano, Villanuova sul Clisi, Gavardo, San Felice del Benaco, Puegnago sul Garda, Muscoline, Manerba del Garda, Polpenazze del Garda, Moniga del Garda, Soiano del Lago, Calvagese della Riviera, Padenghe sul Garda, Bedizzole, Lonato del Garda, Desenzano del Garda, Pozzolengo, Sirmione"),
"San Martino della Battaglia":S("Sirmione, Desenzano del Garda, Lonato del Garda, Pozzolengo, Peschiera del Garda"),
"Garda":S("Bardolino, Castelnuovo del Garda, Cazzano di Tramigna, Garda, Illasi, Lazise, Mezzane di Sotto, Montecchia di Crosara, Roncà, Sant'Ambrogio di Valpolicella, San Giovanni Ilarione, San Pietro in Cariano, Tregnago, Affi, Badia Calavena, Brentino Belluno, Bussolengo, Caldiero, Caprino Veronese, Cerro Veronese, Cavaion Veronese, Colognola ai Colli, Costermano sul Garda, Dolcè, Fumane, Grezzana, Lavagno, Marano di Valpolicella, Monteforte d'Alpone, Negrar di Valpolicella, Pastrengo, Pescantina, Peschiera del Garda, Rivoli Veronese, San Bonifacio, San Martino Buon Albergo, San Mauro di Saline, Soave, Sommacampagna, Sona, Torri del Benaco, Valeggio sul Mincio, Verona, Vestenanova, Villafranca di Verona, Monzambano, Ponti sul Mincio, Castiglione delle Stiviere, Cavriana, Solferino, Volta Mantovana, Limone sul Garda, Tremosine sul Garda, Tignale, Gargnano, Vobarno, Toscolano-Maderno, Gardone Riviera, Salò, Roè Volciano, Villanuova sul Clisi, Gavardo, San Felice del Benaco, Puegnago sul Garda, Muscoline, Manerba del Garda, Polpenazze del Garda, Moniga del Garda, Soiano del Lago, Calvagese della Riviera, Padenghe sul Garda, Bedizzole, Lonato del Garda, Desenzano del Garda, Pozzolengo, Sirmione, Castenedolo"),
"Terre del Colleoni / Colleoni":S("Predore, Sarnico, Viadanica, Adrara San Rocco, Adrara San Martino, Foresto Sparso, Villongo, Gandosso, Credaro, Castelli Calepio, Grumello del Monte, Chiuduno, Carobbio degli Angeli, Zandobbio, Trescore Balneario, Luzzana, Entratico, Vigano San Martino, Borgo di Terzo, Berzo San Fermo, Pradalunga, Cenate Sopra, Cenate Sotto, San Paolo d'Argon, Seriate, Brusaporto, Bagnatica, Montello, Costa di Mezzate, Bolgare, Telgate, Gorle, Pedrengo, Gorlago, Albano Sant'Alessandro, Torre de' Roveri, Scanzorosciate, Villa di Serio, Nembro, Alzano Lombardo, Ranica, Torre Boldone, Bergamo, Ponteranica, Sorisole, Villa d'Almè, Almenno San Salvatore, Almenno San Bartolomeo, Palazzago, Caprino Bergamasco, Cisano Bergamasco, Pontida, Villa d'Adda, Calusco d'Adda, Terno d'Isola, Chignolo d'Isola, Bonate Sotto, Bonate Sopra, Ponte San Pietro, Presezzo, Brembate di Sopra, Mapello, Sotto il Monte Giovanni XXIII, Carvico, Ambivere, Barzana, Paladina, Valbrembo, Almè, Mozzo, Curno"),
}

# DOC descritte solo per confini (zone approssimate, decisione di Massimo 2/12): comuni toccati dal confine
APPROX={
"Lugana":S("Sirmione, Desenzano del Garda, Lonato del Garda, Pozzolengo, Peschiera del Garda"),  # stessa linea del San Martino della Battaglia (che elenca i comuni)
"Valtellina rosso / Rosso di Valtellina":S("Ardenno, Buglio in Monte, Berbenno di Valtellina, Postalesio, Castione Andevenno, Sondrio, Montagna in Valtellina, Poggiridenti, Tresivio, Ponte in Valtellina, Chiuro, Teglio, Bianzone, Villa di Tirano, Tirano, Piateda, Albosaggia"),
}
APPROX["Sangue di Giuda / Sangue di Giuda dell'Oltrepò Pavese"]=S("Stradella, Broni, Cigognola, Canneto Pavese, Castana, Montescano, Montù Beccaria, Zenevredo, Bosnasco, San Damiano al Colle, Santa Maria della Versa, Lirio, Pietra de' Giorgi")  # Rovescala tolta (Massimo 2/12)
import json as _j
_D=_j.load(open('/home/claude/ext/lom_dataset.json'))
APPROX["Lambrusco Mantovano"]=_D["Lambrusco Mantovano"]  # dataset tenuto e segnalato (Massimo 2/12)
APPROX["Valcalepio"]=_D["Valcalepio"]+["Mozzo","Seriate"]  # aggiunti (Massimo 2/12)
