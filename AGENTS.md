# Plan d'entraînement : Olne-Theux-Olne 35 km (14/03/2027)

Ce dossier contient le plan d'entraînement de Thomas pour le trail Olne-Theux-Olne, et les scripts qui produisent ses livrables. Ce fichier explique à un agent IA comment le comprendre, le modifier et le régénérer.

## Langue et ton

- Tout est en français. Tutoiement dans le contenu du plan.
- Jamais de tiret cadratin. Jamais de point médian comme séparateur : utiliser une virgule, deux-points, des parenthèses ou une liste.
- Casse de phrase partout, pas de capitales de décor, pas d'emoji.
- Orthographe : « Entraînement » avec l'accent circonflexe.

## Le coureur et l'objectif

- **Course objectif** : Olne-Theux-Olne, 35 km, environ 1 200 m D+ (aller 17,5 km, retour 18,1 km), dimanche 14/03/2027. Objectif chrono : **4 h 00** (environ 6 min 50 s/km de moyenne, D+ compris).
- **Courses intermédiaires** :
  - Trail de Noël d'Hombourg, 14 km, samedi 19/12/2026 : course test de départ (effort contrôlé, sert de référence).
  - Tour des Clochers, 18 km, dimanche 24/01/2027 : **pas un objectif**. À courir comme une sortie longue encadrée. La semaine d'avant est une semaine normale (pas d'allègement).
  - Trail Sitrun, 17 km, dimanche 31/01/2027 : **objectif intermédiaire**, à fond. Allègement avant, récupération après.
- **Période du plan** : du lundi 14/12/2026 au dimanche 14/03/2027, 13 semaines.
- **Référence du Trail de Noël** (19/12/2026) : 13,9 km et 370 m D+ (Strava) en 1 h 23, 5:58/km (5:19/km en allure ajustée à la pente), FC moyenne ≈ 169. Les allures repères sont dans les constantes `A_EF`, `A_OBJ` et `A_SEUIL` de `plan.py` (utilisées dans les intensités, l'aide et les séances seuil et allure objectif). Les FC repères (`FC_EF`, `FC_OBJ`, `FC_SEUIL`) n'apparaissent que dans le tableau des intensités : pas de FC dans le texte des séances ni dans la fenêtre de détail (demande de Thomas). Les recalculer après Sitrun.
- **Volume hebdo actuel** : inconnu. La version actuelle suppose 3 à 4 sorties par semaine, environ 25 à 35 km. À ajuster si Thomas donne son volume réel.

## Contraintes de la semaine type

- **Lundi** : renforcement. Pendant les vacances scolaires de la Fédération Wallonie-Bruxelles, pas de cours : renfo à la maison. Dans la période du plan : vacances d'hiver du 21/12/2026 au 03/01/2027, congé de détente du 22/02 au 05/03/2027 (source : calendrier scolaire 2026-2027, enseignement.be via jeminforme.be). Ces lundis-là : renforcement à la maison (`renfo_maison(...)` dans `plan.py`), dosé selon la phase (léger après une course et en affûtage).
- **Mardi** : séance qualité (côtes, seuil ou allure objectif).
- **Mercredi** : récupération.
- **Jeudi** : « Entraînement XrunMove » à partir du 14/01/2027. Ce sont des séances spécifiques encadrées par un coach : ne pas en détailler le contenu, le coach le fixe. Le plan les compte comme la deuxième séance de qualité de la semaine. Avant le 14/01, le jeudi est un footing.
- **Vendredi** : repos.
- **Samedi** : footing en option, ou repos.
- **Dimanche** : sortie longue (ou course).

## Vocabulaire imposé

- **Repos** : on ne fait rien.
- **Récupération** : séance légère, avec mobilité et étirements (15 à 30 min).
- **Entraînement XrunMove** : séance du jeudi encadrée par le coach. Ne jamais écrire « quitter le groupe ».
- Les séances « (option) » peuvent sauter selon la fatigue ou l'agenda.

## Préférences de présentation (demandées par Thomas)

- Vue calendrier : une ligne par semaine, une case par jour. Dans chaque case, l'icône et la date sur une même ligne, puis le nom de la séance, sans libellé répété. Première colonne (semaine) centrée verticalement. Le calendrier tient sur une page A4 paysage à l'impression.
- Timeline verticale : une tuile par semaine (bandeau ardoise + filet vert). Colonnes : Jour, Type, Séance (pas de colonne de commentaire ou de ressenti, retirée à la demande de Thomas). Dans la colonne Séance : le nom, puis une section « Consignes » (icône `clipboard-list`) avec le texte complet de la séance, une phrase par point (champ `consignes` du JSON, distance, D+ et durée compris puisqu'il n'y a pas de tuiles), à l'écran et dans le PDF. Dates et type centrés verticalement.
- Pas d'estimation de km ni de D+ par semaine dans les tableaux ou les titres de semaine. Les distances restent dans le détail des séances.
- Titre sur deux lignes : « Plan d'entraînement » puis « Olne-Theux-Olne 35 km ». Dates de la période alignées à droite, sans cadre.
- Navigation HTML : cinq écrans séparés, un seul visible à la fois : Accueil (chiffres clés, hypothèses, intensités, encouragement), Calendrier, Timeline, Course (plan de course, voir plus bas), Aide (une fiche par type de séance, liste `AIDE` dans `plan.py`, séances en option, intensités en double de l'accueil, masquées à l'impression pour ne pas les imprimer deux fois). La légende et le texte Repos/Récupération ne sont plus sur l'écran Calendrier (ils restent dans le PDF). Style moderne, sans boutons encadrés. Sur ordinateur (plus de 1024 px) : panneau latéral collant (carte blanche), entrées icône + libellé, entrée active en `primary-wash` avec barre verte à gauche. Sous le panneau du menu (carte séparée, pas dans le menu), bloc compte à rebours `night` avec filet vert, calculé en JavaScript : « Avant la course », grand J-n, barre de progression du plan (vert sur `night-hover`) avec « Semaine x sur 13 » (ou « Le plan commence demain »), puis « Prochaine course » : la prochaine course intermédiaire (liste générée depuis les séances de type `course` de `plan.py`) avec un badge vert « Dans n j », masquée après Sitrun. En tête de l'Accueil, barre discrète alignée à droite : « Télécharger le PDF » et « Imprimer » (boutons blancs à filet gris). Sur tablette et téléphone (pas de menu latéral), le compte à rebours et le bouton PDF sont réunis dans un bandeau `night` en tête de l'Accueil (Imprimer masqué sur téléphone). Bandeau et barre masqués à l'impression. Le compte à rebours ne répète rien de ce qui est déjà affiché ailleurs (titre, date de course, distance). Sur tablette et téléphone : barre d'onglets fixe en bas, icône au-dessus du libellé, pastille `primary-soft` derrière l'icône active (maison, calendrier, liste, drapeau, point d'interrogation). Le dernier écran consulté est mémorisé dans le navigateur. Le PDF montre tout : accueil, aide, calendrier (une page), timeline, plan de course, encouragement à la fin.
- Aujourd'hui (HTML uniquement, calculé dans le navigateur) : en haut de l'Accueil, carte « Aujourd'hui » et carte « Demain » (avant le début du plan : « Première séance » ; après la course : rien), avec le bouton « Idées de parcours » pour une sortie longue ; case du jour encadrée en vert dans le calendrier ; rangée du jour surlignée avec un badge « Aujourd'hui » dans la timeline. En ouvrant la timeline, la page défile jusqu'à la semaine en cours ; le calendrier ne défile que si la semaine en cours n'est pas visible. Tout cela est masqué à l'impression (le PDF ne dépend pas de la date du build).
- Encadré d'encouragement à la fin (« Le plus important, c'est de prendre un maximum de plaisir. » + texte motivant). Pas de pied de page technique.

## Idées de parcours pour les sorties longues

- Un clic (ou Entrée) sur n'importe quelle case du calendrier ouvre la fenêtre de détail de la séance (`dialog#seance` dans `scripts/modele/plan.html`). En-tête `night` : icône du type (sortie longue sur `primary-soft`, course en rouge), date avec le type s'il n'est pas déjà dans le nom, badge « Aujourd'hui », « Demain » ou « Hier », puis le nom ; badge « Option » à droite, avant le bouton de fermeture (place du logo XrunMove). Corps : tuiles d'infos clés avec icône Lucide (durée `clock`, distance `route`, D+ `trending-up`, intensité `gauge`, allure sur le plat `timer`, temps ou objectif d'une course ; pas de tuile FC, retirée à la demande de Thomas), extraites du texte par `fiche()` dans `scripts/plan_json.py` (allures par défaut tirées de `A_EF`, `A_OBJ`, `A_SEUIL`, D+ des courses dans `DP_COURSE`) ; puis des sections titrées (icône + titre, comme « Idées de parcours ») : « Déroulé » pour une séance qualité (échauffement, corps de séance, retour au calme) et « Consignes » pour le texte, une phrase par point, sans les phrases qui répètent une tuile (« En EF. », « Objectif 4 h 00. »). Pied : jour précédent et suivant (aussi avec les flèches du clavier). Pour une sortie longue, la même fenêtre ajoute les idées de parcours ci-dessous, : sur ordinateur (plus de 1024 px), une seule colonne élargie (880 px, tuiles sur une ligne), avec la section « Idées de parcours Extratrail » sous les consignes et les parcours en cartes côte à côte. Sur tablette et téléphone, une ligne « Idées de parcours Extratrail, n parcours balisés » (chevron) remplace le contenu de la fenêtre par les parcours, avec un bouton « Retour à la séance » ; un bouton « Idées de parcours » (timeline, cartes du jour) ouvre directement cette vue. Si une nouvelle séance est mal lue par `fiche()`, ajuster ses règles.
- Un clic sur une sortie longue (case du calendrier, signalée par une ampoule Lucide `lightbulb` en haut à droite, ou bouton « Idées de parcours » de la timeline, même icône) ouvre la fenêtre de détail, complétée par 2 ou 3 trails permanents balisés Extratrail adaptés à la séance (distance et D+), chacun avec son lien officiel et une phrase sur l'adéquation.
- Données dans `plan.py` : `EXTRATRAIL` (nom, couleur du balisage, km, D+, lien ; repris du catalogue de `~/Dev/source/trace-view`, `source/data/api/courses.json` et `scripts/data/courses/extratrail/*/course.json`) et `SL_IDEES` (date de la sortie longue : liste de parcours et raison). Toute sortie longue ajoutée ou déplacée doit avoir son entrée dans `SL_IDEES`.
- Jusqu'à `CHASSE_FIN` (31/01, fin de la chasse en battue au bois en Wallonie), la fenêtre rappelle de vérifier les fermetures sur ChasseOnWeb la veille.
- Ne rien écrire sur le lieu d'habitation de la traileuse.
- Ces idées n'existent que dans le HTML (rien dans le PDF, le Markdown ou le Word).

## Plan de course (écran « Course »)

- **Masqué pour l'instant** (demande de Thomas, il le publiera au moment voulu) : `COURSE["publie"] = False` dans `plan.py`. Le plan de course n'est alors pas écrit dans le JSON publié, et l'entrée de menu, l'écran et la page du PDF disparaissent. Pour le publier : passer à `True`, `./build.sh`, commit et push.
- Données dans `COURSE` de `plan.py` (heure de départ, objectif, km du ravito de Theux, passage visé à Theux, points de passage, minutes des prises alimentaires, infos pratiques, matériel obligatoire, stratégie, veille, matin) ; `plan_course()` de `plan_json.py` calcule les temps et heures de passage (allure constante sur l'aller puis sur le retour) et les heures des prises alimentaires.
- Sources : courirpourleplaisir.be (organisateur), gotrail.run, followmysport.com, consultées le 20/12/2026. Date confirmée : 14/03/2027, départ 9 h (une FAQ de followmysport dit 7 mars : coquille).
- La trace GPX du nouveau parcours en boucle n'est pas publiée : pas de profil, temps de passage sans relief. Quand elle sortira (ou si Thomas fournit un GPX), ajouter le profil et ajuster les passages aux côtes.

## Charte graphique (design system Nutricairn)

Source : l'artefact « Nutricairn » de Thomas sur claude.ai. Points appliqués :

- Couleurs : accent `primary` #80B568 réservé à l'actif ou au cliquable et au filet de 4 px sous les en-têtes ; texte sur le vert #183A12 (jamais du blanc) ; `primary-line` #5A7F49 ; `primary-soft` #C6DEBB (encarts, sorties longues) ; `primary-wash` #EDF5EA (survol) ; `ink` #0F172A ; `night` #1E293B (bandeaux, en-têtes de tableau) ; `text` #1F2937 ; `text-muted` #5B6B7F ; `surface` #FFFFFF ; `surface-soft` #F1F5F9 ; `border` #E2E8F0. Couleur de donnée `family-races` #C62034 pour les courses : fond rosé `race-wash` #FBEBED, barre rouge de 4 px à gauche (3 px à l'impression), icône et nom en rouge, dans le calendrier et la timeline. Pas d'encadré rouge : l'encadré est réservé au jour en cours (vert). La course finale garde sa case `night`.
- Typo : Montserrat (titres, 700) et Inter (texte), via Google Fonts ; Arial en secours. Aucun texte sous 12 px.
- Un seul arrondi : 6 px. Ombre de carte `0 1px 11px 0 rgba(172,172,172,.5)`.
- Icônes : Lucide (licence ISC), copiées dans `scripts/icons/`. Haltère = renfo, empreintes = endurance, éclair = qualité, groupe = XrunMove, montagne = sortie longue, drapeau = course, silhouette = récupération, lit = repos.
- Word et PDF : fond blanc, titres Montserrat en `ink`, filet vert sous le titre, tableaux à en-tête `night` texte blanc et filets `border`.

## Structure du dossier

```
AGENTS.md            ce fichier
CLAUDE.md            renvoie vers AGENTS.md
build.sh             régénère tout output/
scripts/
  plan.py            SOURCE UNIQUE des données (semaines, séances, hypothèses, zones) + Markdown du plan
  plan_json.py       produit les données JSON de la page (séances, fiches de détail, idées de parcours, textes de l'interface) et icones.json, copie le modèle HTML
  modele/plan.html   page HTML GÉNÉRIQUE (CSS + rendu JS, aucune donnée) : charge le JSON de même nom et icones.json
  modele/xrunmove.webp  logo XrunMove allégé (2,9 Ko), affiché pour les séances XrunMove (`LOGO` dans plan_json.py) : cases du calendrier, timeline, fenêtre de détail, cartes du jour, aide ; aussi dans le PDF (calendrier, aide, timeline), en plus petit
  donnees.py         contrôle les fiches de data/ (template) et régénère data/INDEX.md (lancé par verifier.py)
  lire_fit.py        lit un FIT et classe la sortie dans data/athletes/ (lancement manuel)
  lire_tcx.py        idem pour un TCX
  intervalles.py     répétitions, repos et phases d'une sortie, d'après la structure de la séance prévue
  page_seance.py     page HTML d'analyse d'une sortie (analyse.html, dans le dossier de la sortie, jamais publiée)
  modele/seance.html modèle GÉNÉRIQUE de cette page (graphiques SVG en JS, aucune donnée ni bibliothèque)
  page_calendrier.py calendrier des sorties (realise/index.html, jamais publié) : un clic ouvre l'analyse
  modele/calendrier.html modèle GÉNÉRIQUE de ce calendrier
  modele/style.css   style commun au calendrier et aux pages d'analyse (copié en style.css à la racine de realise/)
  prevu.py           tableau « Prévu et réalisé » de cette page (consigne du catalogue contre sortie)
  activite.py        partie commune aux deux : calculs, fiche préremplie, classement
  docx_post.py       mise en forme du Word après pandoc (tableaux, centrage, titre, encadré)
  verifier.py        vérifications automatiques lancées par build.sh (code de sortie 1 en cas d'échec)
  pdf_texte.swift    extraction du texte du PDF par page (PDFKit), utilisée par verifier.py
  reference.docx     modèle Word pour pandoc (A4 paysage, polices, filet vert sous le titre)
  icons/             SVG Lucide utilisés + licence
output/
  plan-olne-theux-olne.html   copie du modèle générique
  plan-olne-theux-olne.json   données et textes de la page
  icones.json, xrunmove.webp  icônes et logo
  plan-olne-theux-olne.pdf / .docx / .md
data/
  INDEX.md           résumé généré de toutes les fiches : à lire en premier
  catalogue/         bibliothèque neutre, commune à tous les athlètes (un _template.md par dossier)
    seances/  cotes/  parcours/     QUA-03.md, COTE-01.md, theux-18.md + theux-18.gpx...
  athletes/
    _template/       dossier à copier pour un nouvel athlète
    <prénom>/        fiche.md (objectif, allures, FC), planning.md (date, séance), realise/AAAA-MM-JJ/ (fiche.md + trace.fit, .tcx ou .gpx)
```

## Données (`data/`, jamais publié)

- **Lire** : ouvrir d'abord `data/INDEX.md` (une ligne par fiche), puis seulement la fiche utile. Ne pas ouvrir les GPX en entier : les traiter par script.
- **Catalogue** (`catalogue/`) : séances, côtes et parcours valables pour tout athlète. Jamais de date, de nom, d'allure chiffrée ni de FC.
- **Athlète** (`athletes/<prénom>/`) : tout ce qui lui est propre. `fiche.md` (objectif, allures, FC, points d'attention, repères en côte), `planning.md` (quelle séance du catalogue à quelle date), `realise/AAAA-MM-JJ/` (ce qui a été couru, avec l'ID de la séance prévue). Le prénom de l'athlète reste dans `data/` : ne pas l'écrire dans les fichiers publiés.
- **Ajouter** : copier le template, remplir l'en-tête (tous les champs, dans l'ordre, vides si inconnus) et les sections, puis lancer `python3 scripts/donnees.py`. Il refuse une fiche qui ne suit pas son template ou cite une séance inconnue, et met l'index à jour.
- **Importer une sortie** : `python3 scripts/lire_fit.py fichier.fit` ou `python3 scripts/lire_tcx.py fichier.tcx` (`.gz` et `.zip` acceptés, `--lecture-seule` pour ne rien écrire, `--athlete`, `--seance`, `--nom`, `--type` si besoin). Le script range la trace à sa date, retrouve la séance dans `planning.md`, crée `fiche.md` avec l'en-tête, les tours, le temps par tranche de FC et, selon la séance, les intervalles (répétitions, repos, arrêts, régularité, échauffement et retour au calme) ou toutes les montées, puis met l'index à jour. Restent à remplir : terrain, « À retenir » et « Analyse ». Une fiche existante n'est jamais modifiée. Une seule sortie par jour et par athlète. Les intervalles suivent le champ `intervalles` de la séance du catalogue (« 10 x 45 s côte », « 3 x 8 min plat »), ou l'option `--intervalles`. Ils viennent des tours marqués à la montre, sinon du relief en côte (à quelques secondes près). Sur le plat sans tours marqués, ils ne sont pas devinés : demander de marquer les tours ou de programmer la séance dans la montre. La VAP estimée est un peu plus lente que celle de Strava (8 à 10 s/km en moyenne) : ne pas mélanger les deux dans une comparaison.
- **Page d'analyse** : `python3 scripts/page_seance.py AAAA-MM-JJ` (FIT ou TCX requis) remplit `scripts/modele/seance.html` avec la trace et la fiche, et écrit `analyse.html` dans le dossier de la sortie. À relancer après toute modification de `fiche.md`. Contrairement au plan, les données sont dans le HTML : il s'ouvre d'un double-clic (avec `../style.css` à sa place). Il contient la position et la FC de l'athlète : ne jamais le publier. Fond de carte OpenStreetMap : tuiles téléchargées à la création (cache `data/.cache/osm`), intégrées à la page, mention des contributeurs obligatoire ; `--sans-carte` pour s'en passer. Le tableau « Prévu et réalisé » lit la consigne dans la section « Contenu » de la séance : garder ses tournures (« 20 min EF + ... (6 à 8 %), récup 2 min + 10 min calme »). Carte : glisser pour déplacer, boutons, double-clic, pincement ou Ctrl/Cmd + molette pour agrandir. Zone de travail : glisser sur une courbe (un moment, bornes modifiables) ou « Dessiner une zone » sur la carte (un lieu : chaque passage est mesuré, montées et descentes à part). Montées superposées : montées au choix (répétitions repérées, ou passages de la zone dessinée sur la carte), alignées sur leur position GPS ou sur le temps, avec l'écart de temps à une montée de référence. Les graphiques se modifient dans le modèle, jamais dans `analyse.html`, et le style dans `scripts/modele/style.css`.
- **Calendrier des sorties** : `athletes/<prénom>/realise/index.html`, écrit par `python3 scripts/page_calendrier.py`, et tout seul à chaque import ou création de page d'analyse. Un clic sur une sortie ouvre son `analyse.html`, ou le résumé de sa fiche si elle n'en a pas (GPX seul). À relancer après modification d'une fiche ou du style (`scripts/modele/style.css`, commun aux pages d'analyse, jamais la copie `style.css`). Ne jamais le publier.
- **Faire évoluer un genre de fiche** : modifier le template, puis toutes les fiches du genre.
- `scripts/plan.py` reste la source du plan publié. Si une séance ou une allure y change, reporter dans `planning.md` et `fiche.md` de l'athlète.

## Modifier le plan

1. Toute modification de contenu se fait dans `scripts/plan.py`, liste `WEEKS`. Chaque semaine : `(phase, titre, volume, D+, objectif de la semaine, [7 séances du lundi au dimanche])`. Une séance : `(type, titre, détail)`. Types : `renfo`, `ef`, `qual`, `xrun`, `long`, `course`, `recup`, `repos`. Les champs volume et D+ ne sont plus affichés mais restent dans les données.
2. Après la liste, une boucle remplace le repos du mercredi (`R`) par la récupération (`RC`).
3. Architecture du HTML : `scripts/modele/plan.html` est générique (aucune donnée, aucun texte du plan). Toutes les données et tous les textes affichés (y compris libellés de l'interface, chiffres clés `KPIS`, encouragement, rappel chasse) sont dans `output/plan-olne-theux-olne.json`, produit par `scripts/plan_json.py` à partir de `plan.py`. La page charge le JSON qui porte son nom (plan-x.html charge plan-x.json), donc il faut la servir en HTTP (GitHub Pages, ou `python3 -m http.server` en local) : ouverte en double-clic (file://), elle affiche un message d'erreur. Le PDF est imprimé par Chrome avec `--allow-file-access-from-files`. En ligne, la page redemande toujours les JSON à jour (paramètre `?v=`) pour éviter le cache de 10 min de GitHub Pages, avec une seconde tentative en cas d'échec. Le style et le rendu se modifient dans `scripts/modele/plan.html` ; les textes de l'interface dans `TEXTES` de `plan_json.py` ; le Word dans `scripts/reference.docx` et `scripts/docx_post.py`.
4. Lancer `./build.sh` : il régénère les livrables puis lance `scripts/verifier.py`, qui échoue (code 1) si : tiret cadratin ou point médian, « Xrun » sans « Move », « quitter le groupe », semaines incomplètes ou dates non continues, sortie longue sans idées de parcours (ou idée sur un autre jour), parcours absent de `EXTRATRAIL`, type de séance sans fiche dans `AIDE`, icône absente de `icones.json`, logo absent, page publiée différente du modèle ou contenant une donnée du plan, calendrier qui ne tient pas sur une page du PDF. Une vérification impossible (swift absent) est signalée « ignoré » sans faire échouer le build. Contrôler aussi visuellement le rendu.

## Prérequis

- Obligatoires : `python3`, Google Chrome ou Chromium (pour le PDF). Sur macOS, `build.sh` trouve Chrome dans `/Applications`. Sinon : `CHROME=/chemin/vers/chrome ./build.sh`.
- Optionnels : `pandoc` et `python-docx` pour le Word (sans pandoc, `build.sh` le signale et continue ; `brew install pandoc` pour le régénérer) ; `swift` (fourni avec les outils Xcode) pour vérifier que le calendrier tient sur une page du PDF.

## Publication (GitHub Pages)

- Le dossier est un dépôt git. Sont publiés : `index.html` (redirection vers le plan), `output/plan-olne-theux-olne.html`, `.json` et `.pdf`, `output/icones.json`, `output/xrunmove.webp`, les scripts, `build.sh`, `AGENTS.md` et `CLAUDE.md`. Le `.gitignore` garde en local `data/` (GPX de l'athlète avec coordonnées, base de séances), `.idea/` et le Word et le Markdown générés. Ne jamais publier `data/`.
- Pour mettre à jour en ligne : `./build.sh`, puis `git add -A && git commit -m "..." && git push`.
- Pages : branche `main`, dossier `/` (racine).
