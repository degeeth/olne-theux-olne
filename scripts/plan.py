# -*- coding: utf-8 -*-
"""Données du plan Olne-Theux-Olne 2027 (source unique) + génération du Markdown."""
import datetime as dt, html, sys, os

START = dt.date(2026, 12, 14)  # lundi
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
JC = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

TYPES = {
    "renfo":  ("Renforcement", "#1E293B", "#F1F5F9"),
    "ef":     ("Endurance fondamentale", "#80B568", "#EDF5EA"),
    "qual":   ("Séance qualité", "#B91C1C", "#FFFFFF"),
    "xrun":   ("Entraînement XrunMove", "#5B6B7F", "#FFFFFF"),
    "long":   ("Sortie longue", "#5A7F49", "#C6DEBB"),
    "course": ("Course", "#B91C1C", "#FFFFFF"),
    "repos":  ("Repos", "#CBD5E1", "#F1F5F9"),
    "recup":  ("Récupération", "#5B6B7F", "#FFFFFF"),
}

# Allures et FC de référence, tirées du Trail de Noël d'Hombourg (19/12/2026) : 13,9 km en 1 h 23,
# 5 min 58 s/km (5 min 19 s/km en allure ajustée à la pente), FC moyenne ≈ 169. Voir la sortie du 2026-12-19 dans data/athletes/.
# Les FC ne figurent que dans le tableau des intensités (ZONES), pas dans le texte des séances.
A_EF = "6 min 40 à 7 min 10 s/km sur le plat"
A_OBJ = "5 min 50 à 6 min 10 s/km sur le plat"
A_SEUIL = "5 min 05 à 5 min 20 s/km sur le plat"
FC_EF, FC_OBJ, FC_SEUIL = "FC sous 150 environ", "FC ≈ 150 à 160", "FC ≈ 165 à 172"

R = ("repos", "Repos", "Repos complet : on ne fait rien.")
RC = ("recup", "Récupération", "Léger, 15 à 30 min : mobilité hanches et chevilles, étirements doux (mollets, ischios, quadriceps, psoas, fessiers), rouleau de massage. Marche possible.")
# Aide : explication de chaque type de séance (type, quand, explication)
AIDE = [
    ("renfo", "Lundi (à la maison pendant les vacances scolaires)", "Gainage, squats, fentes, montées sur banc, mollets et proprioception, 45 à 60 min. Rend les jambes plus solides, surtout en descente, et protège des blessures. Pendant les vacances scolaires, pas de cours : la séance se fait à la maison."),
    ("ef", "Jeudi jusqu'au 14/01, samedi en option", "Footing en endurance fondamentale (3 à 4/10, " + A_EF + ") : tu dois pouvoir tenir une conversation complète. C'est la base du volume, ne cherche pas la vitesse. En côte, l'allure chute : fie-toi à l'effort."),
    ("qual", "Mardi", "Côtes, seuil ou allure objectif. Toujours 20 min d'échauffement en endurance avant les blocs d'effort et 10 min de retour au calme après. Respecte l'intensité indiquée : la régularité compte plus que la vitesse."),
    ("xrun", "Jeudi, à partir du 14/01", "Séance encadrée par le coach XrunMove, qui en fixe le contenu. Elle compte comme la deuxième séance de qualité de la semaine."),
    ("long", "Dimanche", "Sortie longue en endurance sur terrain vallonné. Elle habitue le corps à la durée et au D+, et sert à tester ton ravitaillement et ton équipement de course. Clique sur une sortie longue du calendrier pour des idées de parcours balisés."),
    ("course", "Selon le calendrier", "Le détail précise l'intention : test contrôlé (Trail de Noël), sortie longue encadrée (Tour des Clochers), objectif à fond (Trail Sitrun), puis la course finale."),
    ("recup", "Mercredi et lendemain de course", "Séance légère de 15 à 30 min : mobilité des hanches et des chevilles, étirements doux, rouleau de massage, marche possible. On bouge sans se fatiguer."),
    ("repos", "Vendredi", "On ne fait rien. Le repos fait partie de l'entraînement : c'est pendant le repos que le corps assimile le travail."),
]

def renfo_maison(d):
    """Lundi pendant les vacances scolaires : pas de cours, renforcement à la maison."""
    return ("renfo", "Renfo maison", "Vacances scolaires, pas de cours : séance à la maison. " + d)

def renfo(d="Gainage, squats, fentes, montées sur banc, mollets, proprioception (45 à 60 min)."):
    return ("renfo", "Renforcement", d)

# (phase, titre, volume estimé, D+ semaine, focus, [7 séances])
WEEKS = [
 ("Rodage", "Affûtage léger + Trail de Noël", "≈ 28 km", "≈ 400 m",
  "Arriver frais au 14 km de samedi et s'en servir comme test de forme.",
  [renfo("Séance légère : gainage et mobilité, pas de charges lourdes avant la course."),
   ("ef", "Footing 45 min", "45 min en endurance fondamentale (aisance respiratoire) + 6 lignes droites de 20 s."),
   ("ef", "Footing 7 km", "7 km en endurance fondamentale (3 à 4/10), terrain plat ou peu vallonné. Rester vraiment facile : la course est samedi."),
   ("recup", "Récupération", "15 à 20 min de mobilité et d'étirements doux, ou marche. Pas de course à pied : garder de la fraîcheur pour samedi."),
   R,
   ("course", "Trail de Noël d'Hombourg 14 km", "Course test. 3 premiers km prudents puis effort soutenu mais contrôlé (6 à 7/10). Noter le temps, le D+ et les sensations : c'est la référence de départ. Résultat : 13,9 km en 1 h 23 (5 min 58 s/km)."),
   ("recup", "Récupération", "30 min de marche ou vélo très facile, puis mobilité hanches et chevilles, étirements doux (mollets, ischios, quadriceps, psoas, fessiers), rouleau de massage.")]),
 ("Fondations", "Récupération puis reprise", "≈ 32 km", "≈ 500 m",
  "Récupérer de la course, puis relancer l'endurance malgré les fêtes.",
  [renfo_maison("Séance légère, deux jours après la course : mobilité, gainage, mollets (20 à 30 min)."),
   ("ef", "Footing 40 min", "40 min très facile, juste pour faire tourner les jambes."),
   R,
   ("repos", "Repos (réveillon)", "Réveillon de Noël : rien de prévu."),
   ("ef", "Sortie de Noël 55 min", "55 min en EF sur parcours vallonné, marcher les côtes raides. Idéalement le matin ou en début d'après-midi, avant le repas."),
   ("repos", "Repos", "Repos complet : on ne fait rien. Garder les jambes fraîches pour la sortie longue de dimanche."),
   ("long", "Sortie longue 1h30", "≈ 15 km, 300 à 400 m D+, en EF. Boire toutes les 15 à 20 min.")]),
 ("Fondations", "Construction 1", "≈ 38 km", "≈ 700 m",
  "Introduire les côtes, allonger la sortie longue.",
  [renfo_maison("Gainage, squats, fentes, montées sur une marche, mollets, équilibre sur un pied (40 à 45 min)."),
   ("qual", "Côtes courtes", "20 min EF + 10 x 45 s en côte (6 à 8 %) effort 8/10, retour en trottinant + 10 min retour au calme."),
   R,
   ("repos", "Repos (réveillon)", "Réveillon du Nouvel An : rien de prévu."),
   ("ef", "Footing du Nouvel An 1h", "1h EF vallonné, plutôt l'après-midi. Si la nuit a été courte, réduire à 40 min très facile : l'objectif est de bouger, pas de forcer."),
   ("repos", "Repos", "Repos complet : on ne fait rien. Garder les jambes fraîches pour la sortie longue de dimanche."),
   ("long", "Sortie longue 1h45", "≈ 17 km, 500 m D+. Travailler les descentes en relâchement.")]),
 ("Fondations", "Construction 2", "≈ 42 km", "≈ 800 m",
  "Première séance de seuil, sortie longue de 2h.",
  [renfo(),
   ("qual", "Seuil 3 x 8 min", "20 min EF + 3 x 8 min au seuil (7/10, phrases courtes possibles, " + A_SEUIL + "), récup 2 min + 10 min calme."),
   R,
   ("ef", "Footing 1h + lignes droites", "1h EF + 5 lignes droites."),
   R,
   ("ef", "Footing 40 min (option)", "Facultatif : 40 min EF."),
   ("long", "Sortie longue 2h", "≈ 19 km, 600 m D+. Premier test de ravitaillement (gel ou barre toutes les 45 min).")]),
 ("Spécifique 1", "Arrivée de l'XrunMove", "≈ 44 km", "≈ 900 m",
  "Premier entraînement XrunMove le jeudi 14/01, côtes longues le mardi.",
  [renfo(),
   ("qual", "Côtes longues 6 x 2 min", "20 min EF + 6 x 2 min en côte effort 7 à 8/10, récup descente trottinée + 10 min calme."),
   R,
   ("xrun", "Entraînement XrunMove", "Séance spécifique encadrée par le coach. Premier entraînement du groupe."),
   R,
   ("ef", "Footing 40 min (option)", "Facultatif : 40 min EF, ou repos."),
   ("long", "Sortie longue 2h15", "≈ 21 km, 700 m D+. Inclure 3 descentes techniques à bonne allure.")]),
 ("Courses tests", "Tour des Clochers en sortie longue", "≈ 38 km", "≈ 600 m",
  "Semaine d'entraînement normale : le Tour des Clochers remplace la sortie longue du dimanche.",
  [renfo(),
   ("qual", "Côtes 8 x 1 min 30", "20 min EF + 8 x 1 min 30 en côte effort 7 à 8/10, récup descente trottinée + 10 min calme."),
   R,
   ("xrun", "Entraînement XrunMove", "Séance spécifique encadrée par le coach. Prévenir le coach : Sitrun dans 10 jours."),
   R,
   ("ef", "Footing 40 min (option)", "Facultatif : 40 min EF, ou repos."),
   ("course", "Tour des Clochers 18 km", "Pas un objectif : à courir comme une sortie longue encadrée, en endurance (4 à 5/10), sans regarder le classement. L'occasion de tester le matériel et le ravitaillement en conditions de course. Garder de la fraîcheur pour Sitrun dans 7 jours.")]),
 ("Courses tests", "Récup + Trail Sitrun (objectif intermédiaire)", "≈ 30 km", "≈ 500 m",
  "Récupérer du Tour des Clochers et arriver frais à Sitrun, l'objectif intermédiaire du plan.",
  [renfo("Mobilité et gainage uniquement (récupération)."),
   ("ef", "Footing récup 35 min", "35 min très facile."),
   R,
   ("xrun", "Entraînement XrunMove", "Séance spécifique encadrée par le coach. Prévenir le coach : Sitrun dimanche, garder de la fraîcheur."),
   R,
   R,
   ("course", "Trail Sitrun 17 km", "Objectif intermédiaire : course à fond. Partir sur un rythme soutenu mais tenable (3 premiers km sans se mettre dans le rouge : au Trail de Noël, le départ était trop rapide), accélérer sur le dernier tiers. Le chrono donne un bon repère de forme à six semaines du 14/03.")]),
 ("Spécifique 2", "Récupération active", "≈ 35 km", "≈ 600 m",
  "Absorber les deux courses avant le gros bloc.",
  [renfo("Reprise progressive des charges."),
   ("ef", "Footing 45 min", "45 min EF."),
   R,
   ("xrun", "Entraînement XrunMove", "Séance spécifique encadrée par le coach. Semaine de récupération après Sitrun."),
   R,
   R,
   ("long", "Sortie longue 1h45", "≈ 17 km, 500 m D+, tranquille.")]),
 ("Spécifique 2", "Développement", "≈ 48 km", "≈ 1000 m",
  "Côtes longues et sortie longue de 2h30.",
  [renfo(),
   ("qual", "Côtes longues 5 x 3 min", "20 min EF + 5 x 3 min en côte effort 8/10 (alterner course et marche active si très raide), récup descente + 10 min calme."),
   R,
   ("xrun", "Entraînement XrunMove", "Séance spécifique encadrée par le coach."),
   R,
   ("ef", "Footing 45 min", "45 min EF vallonné."),
   ("long", "Sortie longue 2h30", "≈ 24 km, 800 m D+. Ravitaillement de course (ce que tu prendras le 14/03).")]),
 ("Pic", "Semaine pic 1", "≈ 55 km", "≈ 1300 m",
  "Plus grosse sortie longue du plan.",
  [renfo(),
   ("qual", "Seuil 3 x 10 min", "20 min EF + 3 x 10 min au seuil (" + A_SEUIL + "), récup 2 min 30 + 10 min calme."),
   R,
   ("xrun", "Entraînement XrunMove", "Séance spécifique encadrée par le coach."),
   R,
   ("ef", "Footing 50 min", "50 min EF vallonné."),
   ("long", "Sortie longue 3h", "≈ 28 km, 1000 à 1100 m D+, idéalement sur une partie du parcours. Équipement et nutrition de course. Derniers 45 min à allure objectif.")]),
 ("Pic", "Semaine pic 2 (enchaînement)", "≈ 55 km", "≈ 1300 m",
  "Week-end enchaîné samedi + dimanche pour la fatigue spécifique.",
  [renfo_maison("Gainage, squats, fentes, montées sur une marche, mollets, équilibre sur un pied (40 à 45 min). Rester modéré : côtes le lendemain."),
   ("qual", "Côtes 6 x 3 min", "20 min EF + 6 x 3 min en côte effort 8/10 + 10 min calme."),
   R,
   ("xrun", "Entraînement XrunMove", "Séance spécifique encadrée par le coach. Congé de détente : si le groupe ne s'entraîne pas, la faire seule : 1h en endurance sur terrain vallonné + 6 lignes droites de 20 s (rester facile, côtes mardi et sortie longue dimanche)."),
   R,
   ("ef", "Trail 1h15", "1h15 EF en terrain vallonné (≈ 12 km, 300 m D+)."),
   ("long", "Sortie longue 2h30 allure course", "≈ 24 km, 800 m D+, dont 1h30 à allure objectif sur jambes fatiguées.")]),
 ("Affûtage", "Affûtage 1", "≈ 40 km", "≈ 700 m",
  "Baisser le volume d'environ 30 %, garder l'intensité.",
  [renfo_maison("Séance allégée pour l'affûtage : gainage, mollets, proprioception (20 à 30 min)."),
   ("qual", "Allure course 3 x 8 min", "20 min EF + 3 x 8 min à allure objectif sur terrain vallonné (" + A_OBJ + " : en côte, garde l'effort plutôt que l'allure), récup 2 min + 10 min calme."),
   R,
   ("xrun", "Entraînement XrunMove", "Séance spécifique encadrée par le coach. Prévenir le coach : début de l'affûtage. Congé de détente : si le groupe ne s'entraîne pas, la faire seule : 45 min en endurance + 5 lignes droites de 20 s."),
   R,
   ("ef", "Footing 40 min (option)", "Facultatif : 40 min EF."),
   ("long", "Sortie longue 1h45", "≈ 18 km, 500 m D+, dont 30 min à allure objectif.")]),
 ("Course", "Semaine de course", "≈ 20 km + course", "≈ 200 m + 1200 m",
  "Fraîcheur avant tout. Dormir, bien manger, préparer le matériel.",
  [renfo("Mobilité et gainage léger uniquement, pas de charges."),
   ("qual", "Rappel allure 4 x 2 min", "30 min EF + 4 x 2 min à allure objectif (" + A_OBJ + "), récup 1 min."),
   R,
   ("xrun", "Entraînement XrunMove", "Séance spécifique encadrée par le coach. Prévenir le coach : semaine de course, séance allégée (30 à 40 min, très facile). Sauter si fatigue."),
   R,
   ("ef", "Déblocage 20 min", "20 min très facile + 3 accélérations. Préparer le sac et les ravitos."),
   ("course", "Olne-Theux-Olne 35 km", "Objectif 4 h 00. Partir prudemment (6 à 7 min/km moyens sur la 1re moitié selon le relief, première heure en retenue), marcher les côtes raides, manger toutes les 40 à 45 min, boire régulièrement. Viser l'aller (17,5 km) en ≈ 1h58.")]),
]

for _w in WEEKS:
    if _w[5][2] is R: _w[5][2] = RC

HYPOTHESES = [
    "Volume actuel supposé : 3 à 4 sorties par semaine, environ 25 à 35 km. À ajuster dès que tu me donnes ton volume réel.",
    "Référence du Trail de Noël (19/12) : 13,9 km et 370 m D+ en 1 h 23, soit 5 min 58 s/km (5 min 19 s/km en allure ajustée à la pente), FC moyenne ≈ 169. Les allures et les FC des intensités en découlent : ce sont des repères, à confirmer à Sitrun.",
    "Profil de la course : 35 km pour environ 1200 m de D+ (aller 17,5 km, retour 18,1 km), selon gotrail.run.",
    "Objectif 4 h 00 : environ 6 min 50 s/km en moyenne, D+ compris. Le Trail de Noël (370 m D+) donne une projection de 3 h 55 à 4 h 10 : l'objectif est réaliste. La course de Sitrun (31/01) servira à le confirmer.",
    "Les entraînements XrunMove du jeudi sont des séances spécifiques encadrées par un coach : le plan les compte comme la deuxième séance de qualité de la semaine, après celle du mardi.",
    "Repos = on ne fait rien. Récupération (souvent le mercredi et le lendemain de course) = séance légère de mobilité et d'étirements, à adapter selon les sensations. Les séances marquées (option) peuvent sauter sans problème si la fatigue ou l'agenda l'imposent.",
]

ZONES = [
    ("EF (endurance fondamentale)", "3 à 4/10", "On peut tenir une conversation complète. " + A_EF + ", " + FC_EF + ". 70 à 80 % des sorties."),
    ("Allure objectif course", "5 à 6/10", "Conversation hachée. ≈ 6 min 50 s/km moyens sur le 35 km, D+ compris (" + A_OBJ + ", " + FC_OBJ + ")."),
    ("Seuil", "7/10", "Phrases courtes seulement. Tenable environ 1h en course. " + A_SEUIL + ", " + FC_SEUIL + "."),
    ("Côtes", "8/10", "Effort fort et contrôlé, posture haute, bras actifs. Ne pas regarder l'allure, la FC monte au-dessus de 170 en fin de répétition."),
]

def fdate(d):  return f"{d.day:02d}/{d.month:02d}"
def flong(d):  return f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month-1]}"

def days():
    for wi, w in enumerate(WEEKS):
        mon = START + dt.timedelta(weeks=wi)
        yield wi, w, mon, [(mon + dt.timedelta(days=i), w[5][i]) for i in range(7)]

RACE = dt.date(2027, 3, 14)

# Idées de parcours pour les sorties longues : trails permanents balisés Extratrail
# (distance et D+ repris du catalogue trace-view). clé : (nom, couleur du balisage, km, D+, lien)
EXTRATRAIL = {
    "jalhay-12": ("Vert de Jalhay (Gileppe)", "#2E8B3E", 12.3, 293, "https://www.extratrail.com/fr/trails-balisestrails-jalhay/jalhay-extratrail-12-km"),
    "jalhay-13": ("Bleu de Jalhay", "#1D5FB8", 13.2, 267, "https://www.extratrail.com/fr/trails-balisestrails-jalhay/jalhay-extratrail-13-km"),
    "theux-18": ("Bleu de Theux", "#1D5FB8", 18.1, 564, "https://www.extratrail.com/fr/trails-balisestrails-theux/theux-extratrail-18-km"),
    "theux-26": ("Rouge de Theux", "#C62828", 26.4, 791, "https://www.extratrail.com/fr/trails-balisestrails-theux/theux-extratrail-26-km"),
    "malmedy-19": ("Bleu de Malmedy", "#1D5FB8", 18.8, 518, "https://www.extratrail.com/fr/trails-balisestrails-malmedy/malmedy-extratrail-18-km"),
    "malmedy-27": ("Rouge de Malmedy", "#C62828", 27.2, 901, "https://www.extratrail.com/fr/trails-balisestrails-malmedy/malmedy-extratrail-27-km"),
    "spa-20": ("Rouge de Spa", "#C62828", 21.3, 598, "https://www.extratrail.com/fr/trails-balisestrails-spa/spa-extratrail-20-km"),
    "stoumont-21": ("Rouge de Stoumont", "#C62828", 20.3, 605, "https://www.extratrail.com/fr/trails-balisestrails-stoumont/stoumont-extratrail-21-km"),
    "stavelot-23": ("Rouge de Stavelot", "#C62828", 23.4, 791, "https://www.extratrail.com/fr/trails-balisestrails-stavelot/stavelot-extratrail-23-km"),
    "trois-ponts-17": ("Bleu de Trois-Ponts", "#1D5FB8", 17.7, 500, "https://www.extratrail.com/fr/trails-balisestrails-trois-ponts/trois-ponts-extratrail-17-km"),
}
# Pour chaque sortie longue : les parcours qui collent à la séance, avec la raison.
SL_IDEES = {
    dt.date(2026, 12, 27): [("jalhay-12", "Proche de la séance, un peu court : ajoute 2 à 3 km autour du lac pour arriver à 1h30."),
                            ("jalhay-13", "Profil semblable, autre départ : ajoute 2 km.")],
    dt.date(2027, 1, 3): [("theux-18", "Distance et D+ presque identiques à la séance."),
                          ("trois-ponts-17", "Même distance, D+ équivalent.")],
    dt.date(2027, 1, 10): [("malmedy-19", "Distance juste, D+ un peu inférieur."),
                           ("spa-20", "D+ conforme, 2 km de plus : garder une allure facile."),
                           ("theux-18", "Un peu court : ajoute 1 km.")],
    dt.date(2027, 1, 17): [("spa-20", "Distance et D+ proches de la séance."),
                           ("stoumont-21", "Distance juste, D+ un peu inférieur.")],
    dt.date(2027, 2, 7): [("theux-18", "Distance et D+ proches de la séance, à faire tranquille."),
                          ("malmedy-19", "Profil un peu plus doux.")],
    dt.date(2027, 2, 14): [("stavelot-23", "Presque exactement la séance."),
                           ("theux-26", "Même D+, 2 km de plus.")],
    dt.date(2027, 2, 21): [("malmedy-27", "Le plus proche de la séance."),
                           ("theux-26", "Un peu moins de D+ : ajoute une côte pour compléter.")],
    dt.date(2027, 2, 28): [("theux-26", "Distance et D+ proches de la séance, sur un terrain voisin de la course."),
                           ("stavelot-23", "Même D+, un peu plus court.")],
    dt.date(2027, 3, 7): [("theux-18", "Distance et D+ proches de la séance d'affûtage."),
                          ("malmedy-19", "Profil un peu plus doux.")],
}
# Chasse en battue au bois : jusqu'au 31 janvier. Avant cette date, vérifier les fermetures.
CHASSE_FIN = dt.date(2027, 1, 31)
CHASSE_URL = "https://chasseonweb.be"

# Plan de course Olne-Theux-Olne (écran « Course » du HTML et page du PDF).
# Sources (20/12/2026) : courirpourleplaisir.be (Cercle Sportif Olnois, organisateur), gotrail.run, followmysport.com.
# Trace GPX pas encore publiée (parcours modifié, en boucle) : temps de passage sans profil, à ajuster quand elle sortira.
COURSE = {
    "publie": False,                       # False : écran « Course » masqué (absent du JSON, du menu et du PDF)
    "depart": (9, 0),                      # heure de départ
    "objectif_min": 240,                   # 4 h 00
    "theux_km": 17.5, "total_km": 35,      # ravito de Theux vers la mi-course
    "aller_min": 118,                      # passage visé à Theux : 1 h 58
    "points": [(5, "Km 5"), (10, "Km 10"), (17.5, "Theux (ravito)"), (25, "Km 25"), (30, "Km 30"), (35, "Arrivée à Olne")],
    "repas_min": [40, 85, 118, 160, 200],  # prises alimentaires (minutes de course) ; 118 = ravito de Theux
    "infos": [
        ("Date", "Dimanche 14 mars 2027, départ à 9 h 00"),
        ("Lieu", "Hall omnisport d'Olne, Chemin des Écoliers 5, 4877 Olne (départ et arrivée)"),
        ("Parcours", "35 km pour environ 1 200 m D+, en boucle par Theux"),
        ("Ravitaillements", "Theux, vers la mi-course, et l'arrivée à Olne"),
        ("Inscription", "Préinscription 15 € jusqu'au jeudi 11 mars 2027 à 23 h (Global Pacing), 20 € sur place"),
    ],
    "materiel": ["Téléphone portable", "Couverture de survie",
                 "Gobelet ou flasque personnel : aucun gobelet aux ravitaillements"],
    "phases": [
        ("Du départ à Theux", "Première heure en retenue : au Trail de Noël, le départ était trop rapide. 6 à 7 min/km selon le relief, marche dans les côtes raides, effort 5/10. Vise Theux vers 1 h 58 sans t'être mise dans le rouge."),
        ("Ravitaillement de Theux", "2 à 3 min maximum : remplis la flasque, mange, puis repars en marchant le temps de finir."),
        ("De Theux à l'arrivée", "Garde le même effort, l'allure baisse un peu (environ 7 min/km). À partir du km 25, si les jambes répondent, relance sur le plat et dans les descentes."),
        ("Si le plan déraille", "Plus de 10 min de retard à Theux ou mauvaises sensations : oublie le chrono et cours à l'effort. Finir avec plaisir reste l'objectif."),
    ],
    "veille": ["Préparer le sac, le dossard et le matériel obligatoire",
               "Repas du soir riche en glucides (pâtes, riz), sans excès",
               "Se coucher tôt"],
    "matin": ["Petit-déjeuner vers 6 h 00, 3 h avant le départ",
              "Arriver vers 8 h 15 pour le retrait du dossard",
              "10 min d'échauffement très facile vers 8 h 45"],
    "profil": "La trace GPX du nouveau parcours en boucle n'est pas encore publiée. Les temps de passage sont calculés sans le relief : dès qu'elle sera disponible, ils seront ajustés aux côtes et aux descentes.",
    "source": "Infos de l'organisateur (courirpourleplaisir.be), à revérifier la semaine de la course.",
}
TODAY = dt.date(2026, 12, 13)

# ------------------------------------------------------------------ Markdown
def build_md():
    o = ["# Plan d'entraînement<br>Olne-Theux-Olne 35 km", "",
         "Du lundi 14 décembre 2026 au dimanche 14 mars 2027, 13 semaines, **objectif 4 h 00** (6 min 50 s/km en moyenne, 35 km pour environ 1 200 m D+).", "",
         "## Hypothèses de cette première version", ""]
    o += [f"- {h}" for h in HYPOTHESES]
    o += ["", "## Intensités (effort sur 10)", "", "| Zone | Effort | Repère |", "|---|---|---|"]
    o += [f"| {a} | {b} | {c} |" for a, b, c in ZONES]
    o += ["", "## Vue calendrier", "", "| Semaine | " + " | ".join(JC) + " |", "|---|" + "---|" * 7]
    ico = {"renfo": "[Renfo]", "ef": "[EF]", "qual": "[Qualité]", "xrun": "[XrunMove]", "long": "[Longue]", "course": "[Course]", "repos": "[Repos]", "recup": "[Récup]"}
    for wi, w, mon, ds in days():
        cells = []
        for d, (t, ti, de) in ds:
            cells.append(f"{d.day}/{d.month} {ico[t]} {'**'+ti+'**' if t=='course' else ti}")
        o.append(f"| S{wi+1} {w[0]} | " + " | ".join(cells) + " |")
    o += ["", "Légende :", ""] + ['- [Renfo] renforcement', '- [EF] endurance fondamentale', '- [Qualité] côtes, seuil ou allure', '- [XrunMove] entraînement XrunMove encadré par le coach', '- [Longue] sortie longue', '- [Course] course', '- [Récup] récupération (mobilité, étirements)', '- [Repos] repos complet'] + ["",
          "## Timeline verticale", ""]
    for wi, w, mon, ds in days():
        o += [f"### Semaine {wi+1} : {w[1]} ({w[0]})", "",
              f"*{flong(mon)} au {flong(mon+dt.timedelta(6))}*", "",
              f"Objectif de la semaine : {w[4]}", ""]
        o += ["| Jour | Type | Séance |",
              "|" + "-"*14 + "|" + "-"*10 + "|" + "-"*46 + "|"]
        for d, (t, ti, de) in ds:
            o.append(f"| {flong(d)} | {ico[t]} | **{ti}**. {de} |")
        o.append("")
    o += ["---", "", "> **Le plus important, c'est de prendre un maximum de plaisir.**", ">", "> Chaque sortie te rapproche du 14 mars : savoure les sentiers, la boue et les côtes, écoute ton corps et fais confiance au travail accumulé. Les jours difficiles font partie du chemin, ce sont eux qui forgent la fin de course. 13 semaines pour construire ta plus belle course : allez, on y va !"]
    return "\n".join(o)

if __name__ == "__main__":
    out = sys.argv[1]
    open(os.path.join(out, "plan-olne-theux-olne.md"), "w", encoding="utf-8").write(build_md())
    print("ok")
