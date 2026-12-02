"""Calice e Sapere - Geografia del vino: configurazione delle regioni francesi (esclusa la Borgogna, che ha geo_borgogna.py).

Due tipi di regione:
- con zone: mappa d'insieme con le zone + una tavola per zona (come la Borgogna). Le AOC elencate in una zona sono AOC "di zona";
  quelle non elencate in nessuna zona sono "AOC regionali" (coprono piu' zone) e nelle tavole si vedono solo nella parte che cade nella zona.
- senza zone: una sola tavola per tutta la regione.

Fonti delle zone (verificate il 2/12/2026):
- Loira: carta "Vignobles de Loire" di InterLoire (2024): Vignobles Nantais, d'Anjou-Saumur, de Touraine (con Vallée du Loir, Haut-Poitou,
  Cheverny, Valençay, Orléans), du Centre-Loire (le 8 AOC del BIVC), d'Auvergne-Rhône-Alpes.
- Bordeaux: Agreste Nouvelle-Aquitaine (DRAAF), Etudes n. 72, giugno 2020: sei regioni viticole della Gironda.
- Rodano: Inter Rhône (Encyclopédie 2025: crus septentrionaux, méridionaux, Clairette de Die e vini del Diois).
- Languedoc-Roussillon: le due interprofessioni, CIVL (Languedoc) e CIVR (Roussillon); comuni per dipartimento (Pirenei Orientali = Roussillon).
- Sud-Ovest: guida Hachette des vins, quattro sottoregioni (non c'e' una divisione dell'interprofessione IVSO). Corrèze aggiunta al Massiccio Centrale.
"""

ZONATE = {
    "loira": {
        "nome": "Loira", "prep": "della Loira", "titolo": "La Loira del vino", "appr": "loira-giardino-di-francia",
        "ente": "InterLoire, l’interprofessione dei vini della Loira,", "ente_breve": "InterLoire",
        "fonte": "zone: carta «Vignobles de Loire» di InterLoire (2024) e Bureau interprofessionnel des vins du Centre (le 8 AOC del Centre-Loire); comuni assegnati con i dati INAO; ",
        "intro_extra": "",
        "zone": [
            ("nantais", "Nantais", "Vignobles Nantais", "il Nantais", "Il Nantais",
             ["Muscadet", "Muscadet Coteaux de la Loire", "Muscadet Côtes de Grandlieu", "Muscadet Sèvre et Maine", "Gros Plant du Pays Nantais", "Coteaux d'Ancenis", "Fiefs Vendéens"],
             [("Nantes", "44"), ("Clisson", "44"), ("Vallet", "44"), ("La Roche-sur-Yon", "85")]),
            ("anjou-saumur", "Anjou-Saumur", "Vignobles d’Anjou-Saumur", "l’Anjou-Saumur", "L’Anjou-Saumur",
             ["Anjou", "Anjou Brissac", "Anjou Villages", "Anjou-Coteaux de la Loire", "Bonnezeaux", "Cabernet d'Anjou", "Coteaux de Saumur", "Coteaux de l'Aubance",
              "Coteaux du Layon", "Coulée de Serrant", "Quarts de Chaume", "Rosé d'Anjou", "Saumur", "Saumur-Champigny", "Savennières", "Savennières Roche aux Moines"],
             [("Angers", "49"), ("Saumur", "49"), ("Thouars", "79")]),
            ("touraine", "Touraine", "Vignobles de Touraine, con la Vallée du Loir e l’Haut-Poitou", "la Touraine", "La Touraine",
             ["Touraine", "Touraine Noble Joué", "Bourgueil", "Saint-Nicolas-de-Bourgueil", "Chinon", "Vouvray", "Montlouis-sur-Loire", "Jasnières", "Coteaux du Loir",
              "Coteaux du Vendômois", "Cheverny", "Cour-Cheverny", "Valençay", "Orléans", "Orléans-Cléry", "Haut-Poitou"],
             [("Tours", "37"), ("Chinon", "37"), ("Amboise", "37"), ("Blois", "41"), ("Vendôme", "41"), ("Orléans", "45"), ("Poitiers", "86")]),
            ("centre-loire", "Centre-Loire", "Vignobles du Centre-Loire", "il Centre-Loire", "Il Centre-Loire",
             ["Sancerre", "Pouilly-Fumé ou Blanc Fumé de Pouilly", "Pouilly-sur-Loire", "Menetou-Salon", "Quincy", "Reuilly", "Coteaux du Giennois", "Châteaumeillant"],
             [("Sancerre", "18"), ("Bourges", "18"), ("Pouilly-sur-Loire", "58"), ("Gien", "45")]),
            ("alta-loira", "Alta Loira", "Vignobles d’Auvergne-Rhône-Alpes", "l’Alta Loira", "L’Alta Loira",
             ["Saint-Pourçain", "Côte roannaise", "Côtes du Forez", "Côtes d'Auvergne"],
             [("Clermont-Ferrand", "63"), ("Saint-Pourçain-sur-Sioule", "03"), ("Roanne", "42"), ("Montbrison", "42")]),
        ],
    },
    "bordeaux": {
        "nome": "Bordeaux", "prep": "di Bordeaux", "titolo": "Bordeaux del vino", "appr": "bordeaux-rive-gauche-rive-droite",
        "ente": "l’Agreste, il servizio statistico del ministero dell’Agricoltura,", "ente_breve": "Agreste",
        "fonte": "zone: Agreste Nouvelle-Aquitaine (DRAAF), Études n. 72, giugno 2020, sei regioni viticole della Gironda; comuni assegnati con i dati INAO; ",
        "intro_extra": "",
        "zone": [
            ("medoc", "Médoc", "Médoc", "il Médoc", "Il Médoc",
             ["Médoc", "Haut-Médoc", "Listrac-Médoc", "Moulis ou Moulis-en-Médoc", "Margaux", "Pauillac", "Saint-Estèphe", "Saint-Julien"],
             [("Pauillac", "33"), ("Margaux-Cantenac", "33"), ("Saint-Estèphe", "33"), ("Lesparre-Médoc", "33")]),
            ("graves", "Graves", "Graves e Pessac-Léognan", "la zona delle Graves", "La zona delle Graves",
             ["Graves", "Pessac-Léognan", "Cérons"],
             [("Bordeaux", "33"), ("Pessac", "33"), ("Léognan", "33"), ("Podensac", "33")]),
            ("sauternais", "Sauternais", "Barsac e Sauternes", "il Sauternais", "Il Sauternais",
             ["Sauternes", "Barsac"],
             [("Sauternes", "33"), ("Barsac", "33"), ("Langon", "33")]),
            ("libournais", "Libournais", "Libournais", "il Libournais", "Il Libournais",
             ["Saint-Emilion", "Saint-Emilion grand cru", "Lussac Saint-Emilion", "Montagne-Saint-Emilion", "Puisseguin Saint-Emilion", "Saint-Georges-Saint-Emilion",
              "Pomerol", "Lalande-de-Pomerol", "Fronsac", "Canon Fronsac"],
             [("Libourne", "33"), ("Saint-Émilion", "33"), ("Castillon-la-Bataille", "33")]),
            ("blaye-bourg", "Blaye e Bourg", "Blayais-Bourgeais", "Blaye e Bourg", "Blaye e Bourg",
             ["Blaye", "Côtes de Bourg, Bourg et Bourgeais"],
             [("Blaye", "33"), ("Bourg", "33")]),
            ("entre-deux-mers", "Entre-deux-Mers", "Entre-deux-Mers", "l’Entre-deux-Mers", "L’Entre-deux-Mers",
             ["Entre-deux-Mers", "Cadillac", "Loupiac", "Sainte-Croix-du-Mont", "Premières Côtes de Bordeaux", "Côtes de Bordeaux-Saint-Macaire", "Graves de Vayres"],
             [("Cadillac", "33"), ("Créon", "33"), ("Sauveterre-de-Guyenne", "33"), ("Sainte-Foy-la-Grande", "33")]),
        ],
    },
    "rodano": {
        "nome": "Valle del Rodano", "prep": "della Valle del Rodano", "titolo": "La Valle del Rodano del vino", "appr": "valle-del-rodano",
        "ente": "Inter Rhône, l’interprofessione dei vini della Valle del Rodano,", "ente_breve": "Inter Rhône",
        "fonte": "zone: Inter Rhône, Encyclopédie des vins de la Vallée du Rhône (2025): crus septentrionali e meridionali, Clairette de Die e vini del Diois; comuni assegnati con i dati INAO; ",
        "intro_extra": "",
        "zone": [
            ("settentrionale", "Rodano settentrionale", "Vallée du Rhône septentrionale", "il Rodano settentrionale", "Il Rodano settentrionale",
             ["Côte Rôtie", "Condrieu", "Château-Grillet", "Saint-Joseph", "Hermitage ou Ermitage ou l'Hermitage ou l'Ermitage", "Crozes-Hermitage ou Crozes-Ermitage", "Cornas", "Saint-Péray"],
             [("Vienne", "38"), ("Ampuis", "69"), ("Tain-l'Hermitage", "26"), ("Tournon-sur-Rhône", "07"), ("Valence", "26")]),
            ("diois", "Diois", "Clairette de Die e vini del Diois", "il Diois", "Il Diois",
             ["Clairette de Die", "Crémant de Die", "Coteaux de Die", "Châtillon-en-Diois"],
             [("Die", "26"), ("Châtillon-en-Diois", "26")]),
            ("meridionale", "Rodano meridionale", "Vallée du Rhône méridionale", "il Rodano meridionale", "Il Rodano meridionale",
             ["Côtes du Rhône Villages", "Châteauneuf-du-Pape", "Gigondas", "Vacqueyras", "Beaumes de Venise", "Muscat de Beaumes-de-Venise", "Rasteau", "Cairanne",
              "Vinsobres", "Lirac", "Tavel", "Laudun", "Grignan-les-Adhémar", "Côtes du Vivarais", "Ventoux", "Luberon", "Pierrevert", "Costières de Nîmes",
              "Clairette de Bellegarde", "Duché d'Uzès"],
             [("Avignon", "84"), ("Orange", "84"), ("Châteauneuf-du-Pape", "84"), ("Carpentras", "84"), ("Nîmes", "30"), ("Montélimar", "26"), ("Apt", "84")]),
        ],
    },
    "languedoc-roussillon": {
        "nome": "Languedoc-Roussillon", "prep": "del Languedoc-Roussillon", "titolo": "Il Languedoc-Roussillon del vino", "appr": None,
        "ente": "le due interprofessioni, quella dei vini del Languedoc (CIVL) e quella dei vini del Roussillon (CIVR),", "ente_breve": "CIVL e CIVR",
        "fonte": "zone: le due interprofessioni, Conseil interprofessionnel des vins du Languedoc (CIVL) e Conseil interprofessionnel des vins du Roussillon (CIVR); comuni dei Pirenei Orientali al Roussillon, gli altri al Languedoc; ",
        "per_dip": {"66": "roussillon"}, "dip_resto": "languedoc",
        "intro_extra": "",
        "zone": [
            ("languedoc", "Languedoc", "Languedoc", "il Languedoc", "Il Languedoc",
             ["Boutenac", "Cabardès", "Clairette du Languedoc", "Corbières", "Crémant de Limoux", "Faugères", "Fitou", "Grés de Montpellier", "La Clape", "La Livinière",
              "Limoux", "Malepère", "Minervois", "Montpeyroux", "Muscat de Frontignan ou Frontignan ou Vin de Frontignan", "Muscat de Lunel", "Muscat de Mireval",
              "Muscat de Saint-Jean-de-Minervois", "Pic Saint-Loup", "Picpoul de Pinet", "Sable de Camargue", "Saint-Chinian", "Terrasses du Larzac"],
             [("Montpellier", "34"), ("Béziers", "34"), ("Narbonne", "11"), ("Carcassonne", "11"), ("Limoux", "11"), ("Pézenas", "34")]),
            ("roussillon", "Roussillon", "Roussillon", "il Roussillon", "Il Roussillon",
             ["Banyuls", "Banyuls grand cru", "Collioure", "Côtes du Roussillon", "Côtes du Roussillon Villages", "Grand Roussillon", "Maury", "Muscat de Rivesaltes", "Rivesaltes"],
             [("Perpignan", "66"), ("Banyuls-sur-Mer", "66"), ("Collioure", "66"), ("Maury", "66"), ("Rivesaltes", "66")]),
        ],
    },
    "sud-ovest": {
        "nome": "Sud-Ovest", "prep": "del Sud-Ovest", "titolo": "Il Sud-Ovest del vino", "appr": None,
        "ente": "la guida Hachette des vins", "ente_breve": "Hachette",
        "fonte": "zone: guida Hachette des vins, quattro sottoregioni del Sud-Ovest (la Corrèze, che la guida non elenca, è unita al Massiccio Centrale); comuni assegnati con i dati INAO; ",
        "intro_extra": " L’interprofessione del Sud-Ovest non ha una divisione in zone: qui si segue quella della guida Hachette des vins.",
        "zone": [
            ("bergerac-duras", "Bergerac e Duras", "Le Bergeracois et Duras", "la zona di Bergerac e Duras", "La zona di Bergerac e Duras",
             ["Bergerac", "Côtes de Bergerac", "Monbazillac", "Montravel", "Côtes de Montravel", "Haut-Montravel", "Pécharmant", "Rosette", "Saussignac", "Côtes de Duras"],
             [("Bergerac", "24"), ("Duras", "47"), ("Monbazillac", "24")]),
            ("media-garonna", "Media Garonna", "La moyenne Garonne", "la media Garonna", "La media Garonna",
             ["Buzet", "Côtes du Marmandais", "Brulhois", "Fronton", "Saint-Sardos"],
             [("Agen", "47"), ("Marmande", "47"), ("Fronton", "31"), ("Toulouse", "31")]),
            ("massiccio-centrale", "Massiccio Centrale", "Le piémont du Massif central", "il pedemonte del Massiccio Centrale", "Il pedemonte del Massiccio Centrale",
             ["Cahors", "Coteaux du Quercy", "Gaillac", "Gaillac premières côtes", "Marcillac", "Entraygues - Le Fel", "Estaing", "Côtes de Millau", "Corrèze"],
             [("Cahors", "46"), ("Gaillac", "81"), ("Albi", "81"), ("Rodez", "12"), ("Millau", "12"), ("Brive-la-Gaillarde", "19")]),
            ("pirenei", "Pirenei", "Le piémont pyrénéen", "il pedemonte pirenaico", "Il pedemonte pirenaico",
             ["Madiran", "Pacherenc du Vic-Bilh", "Saint-Mont", "Tursan", "Béarn", "Jurançon", "Irouléguy", "Floc de Gascogne"],
             [("Pau", "64"), ("Madiran", "65"), ("Saint-Jean-Pied-de-Port", "64"), ("Auch", "32"), ("Mont-de-Marsan", "40")]),
        ],
    },
}

# Regioni senza zone: una tavola. "cru": AOC di livello cru (Grand cru d'Alsace, crus del Beaujolais).
UNICHE = {
    "alsazia": {"nome": "Alsazia", "prep": "dell’Alsazia", "titolo": "L’Alsazia del vino", "appr": "alsazia-bianchi-aromatici",
                "cru": "Grand cru", "cru_pl": "grands crus", "cru_leg": "Grand cru", "cru_test": lambda n: n.startswith("Alsace grand cru"),
                "citta": [("Strasbourg", "67"), ("Obernai", "67"), ("Ribeauvillé", "68"), ("Riquewihr", "68"), ("Colmar", "68"), ("Guebwiller", "68"), ("Thann", "68")]},
    "lorena": {"nome": "Lorena", "prep": "della Lorena", "titolo": "La Lorena del vino", "appr": None,
               "citta": [("Toul", "54"), ("Metz", "57"), ("Nancy", "54")]},
    "champagne": {"nome": "Champagne", "prep": "della Champagne", "titolo": "La Champagne del vino", "appr": "champagne-in-dettaglio",
                  "citta": [("Reims", "51"), ("Épernay", "51"), ("Château-Thierry", "02"), ("Bar-sur-Seine", "10"), ("Les Riceys", "10"), ("Troyes", "10")]},
    "beaujolais": {"nome": "Beaujolais", "prep": "del Beaujolais", "titolo": "Il Beaujolais del vino", "appr": None,
                   "cru": "Cru", "cru_pl": "crus", "cru_leg": "Cru del Beaujolais", "regionali": ["Beaujolais"],
                   "cru_test": lambda n: n in {"Brouilly", "Chiroubles", "Chénas", "Côte de Brouilly", "Fleurie", "Juliénas", "Morgon", "Moulin-à-Vent", "Régnié", "Saint-Amour"},
                   "citta": [("Villefranche-sur-Saône", "69"), ("Lyon", "69"), ("Belleville-en-Beaujolais", "69"), ("Fleurie", "69")]},
    "jura": {"nome": "Jura", "prep": "del Jura", "titolo": "Il Jura del vino", "appr": None,
             "citta": [("Arbois", "39"), ("Poligny", "39"), ("Lons-le-Saunier", "39"), ("Château-Chalon", "39")]},
    "savoia-e-bugey": {"nome": "Savoia e Bugey", "prep": "della Savoia e del Bugey", "titolo": "La Savoia e il Bugey del vino", "appr": None,
                       "citta": [("Chambéry", "73"), ("Annecy", "74"), ("Montmélian", "73"), ("Belley", "01"), ("Thonon-les-Bains", "74"), ("Ambérieu-en-Bugey", "01")]},
    "provenza": {"nome": "Provenza", "prep": "della Provenza", "titolo": "La Provenza del vino", "appr": None,
                 "citta": [("Marseille", "13"), ("Aix-en-Provence", "13"), ("Toulon", "83"), ("Bandol", "83"), ("Brignoles", "83"), ("Saint-Tropez", "83"), ("Nice", "06")]},
    "corsica": {"nome": "Corsica", "prep": "della Corsica", "titolo": "La Corsica del vino", "appr": None, "montagna": 700,
                "citta": [("Ajaccio", "2A"), ("Bastia", "2B"), ("Patrimonio", "2B"), ("Calvi", "2B"), ("Sartène", "2A"), ("Porto-Vecchio", "2A")]},
    "charente": {"nome": "Charente", "prep": "della Charente", "titolo": "La Charente del vino", "appr": None,
                 "citta": [("Cognac", "16"), ("Angoulême", "16"), ("Saintes", "17"), ("La Rochelle", "17"), ("Jarnac", "16")]},
}
