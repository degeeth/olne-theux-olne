# -*- coding: utf-8 -*-
"""Données du site au format JSON, à partir de plan.py (source unique).

Usage : python3 scripts/plan_json.py output

Écrit dans output/ :
  plan-olne-theux-olne.json  toutes les données et tous les textes affichés par la page
  icones.json                les icônes Lucide (SVG) utilisées par la page et par les données
  plan-olne-theux-olne.html  copie du modèle générique scripts/modele/plan.html
  xrunmove.webp              logo XrunMove (LOGO), copié depuis scripts/modele/

Le modèle HTML ne contient aucune donnée : il charge le JSON qui porte le même nom
que la page (plan-x.html charge plan-x.json) et icones.json, puis construit l'affichage.
"""
import datetime as dt, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
import plan as P

ICI = os.path.dirname(os.path.abspath(__file__))
ICONDIR = os.path.join(ICI, "icons")
MODELE = os.path.join(ICI, "modele", "plan.html")
NOM = "plan-olne-theux-olne"

# Type de séance : icône Lucide et libellé court (ordre = ordre de la légende)
ICON_OF = {"renfo": "dumbbell", "ef": "footprints", "qual": "zap", "xrun": "users",
           "long": "mountain", "course": "flag", "recup": "person-standing", "repos": "bed"}
LABEL = {"renfo": "Renfo", "ef": "Endurance", "qual": "Qualité", "xrun": "Entraînement XrunMove",
         "long": "Sortie longue", "course": "Course", "recup": "Récupération", "repos": "Repos"}
# Logo affiché pour un type (fichier de scripts/modele/, copié à côté de la page) : (fichier, texte alternatif)
LOGO = {"xrun": ("xrunmove.webp", "Logo XrunMove")}

# Chiffres clés de l'accueil : (libellé, valeur, précision)
KPIS = [("Course objectif", "14/03/2027", "35 km, 1 200 m D+"),
        ("Chrono visé", "4 h 00", "6 min 50 s/km en moyenne"),
        ("Objectif intermédiaire", "Trail Sitrun", "17 km, dimanche 31/01"),
        ("Plus longue sortie", "3 h (28 km)", "Dimanche 21/02")]

# Textes de l'interface. {n}, {j}, {t}, {s} sont remplacés par la page.
TEXTES = {
    "titre_onglet": "Plan trail Olne-Theux-Olne 35 km",
    "titre": ["Plan d'entraînement", "Olne-Theux-Olne 35 km"],
    "periode": "14 déc. 2026 au 14 mars 2027, 13 semaines",
    "pdf": NOM + ".pdf",
    "stockage": "olne-vue",
    "nav": {"home": "Accueil", "cal": "Calendrier", "tl": "Timeline", "race": "Course", "help": "Aide"},
    "accueil": "Accueil", "aide": "Aide", "calendrier": "Vue calendrier", "timeline": "Timeline verticale",
    "avant_course": "Avant la course", "prochaine_course": "Prochaine course",
    "telecharger": "Télécharger le PDF", "imprimer": "Imprimer",
    "semaine": "Semaine", "semaine_n": "Semaine {n} : {t}", "semaine_courte": "S{n} : {t}", "du_au": "{d} au {f}",
    "semaine_sur": "Semaine {n} sur {s}", "plan_demain": "Le plan commence demain", "plan_dans": "Le plan commence dans {n} j",
    "j_moins": "J-{n}", "jour_j": "Jour J", "dans_n": "Dans {n} j",
    "aujourdhui": "Aujourd'hui", "demain": "Demain", "hier": "Hier", "premiere": "Première séance",
    "colonnes": ["Jour", "Type", "Séance"],
    "masquer_repos": "Masquer les jours de repos complet",
    "calnote": "Repos : on ne fait rien. Récupération : séance légère de mobilité et d'étirements. Le détail de chaque séance est dans la timeline.",
    "idees": "Idées de parcours", "idees_pour": "Idées de parcours pour le {j}", "detail_du": "Détail de la séance du {j}",
    "seance_du": "Séance du {j}", "idees_titre": "Idées de parcours Extratrail", "idees_nb": "{n} parcours balisés", "retour_seance": "Retour à la séance",
    "option": "Option", "fermer": "Fermer", "navigation": "Navigation", "consignes": "Consignes", "deroule": "Déroulé", "infos_pratiques": "Infos pratiques",
    "options": {"titre": "Séances en option", "texte": "Les séances marquées « (option) » peuvent sauter selon la fatigue ou l'agenda. Dans le doute, mieux vaut un repos de plus qu'une séance de trop."},
    "hypotheses": "Hypothèses de cette première version",
    "zones": {"titre": "Intensités (effort sur 10)", "colonnes": ["Zone", "Effort", "Repère"]},
    "chasse": {"avant": "Saison de chasse en battue (jusqu'au 31 janvier) : vérifie la veille sur ", "lien": "ChasseOnWeb",
               "url": P.CHASSE_URL, "apres": " que les bois du parcours ne sont pas fermés."},
    "encouragement": {"titre": "Le plus important, c'est de prendre un maximum de plaisir.",
                      "texte": "Chaque sortie te rapproche du 14 mars : savoure les sentiers, la boue et les côtes, écoute ton corps et fais confiance au travail accumulé. Les jours difficiles font partie du chemin, ce sont eux qui forgent la fin de course. 13 semaines pour construire ta plus belle course : allez, on y va !"},
    "erreur": "Impossible de charger les données du plan ({f}). Ouvre la page depuis un serveur web (GitHub Pages ou python3 -m http.server).",
}


# ------------------------------------------------------------------ fenêtre de détail
def _h(x):
    """1h30 -> 1 h 30"""
    return re.sub(r"(\d)h(\d*)", lambda m: m.group(1) + " h" + (" " + m.group(2) if m.group(2) else ""), x)


def _court(a):
    """5 min 05 à 5 min 20 s/km sur le plat -> 5:05 à 5:20/km"""
    return re.sub(r"(\d+) min (\d+)", r"\1:\2", a.replace(" s/km", "/km").replace(" sur le plat", ""))


DP_COURSE = {"Trail de Noël": "370 m", "Olne-Theux-Olne": "≈ 1 200 m"}
ETAPES = ["Échauffement", "Corps de séance", "Retour au calme"]


def decouper(txt):
    """Une phrase par point de consigne."""
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý0-9«(])", txt) if x.strip()]


def fiche(d, t, ti, de):
    """Infos clés d'une séance pour la fenêtre de détail : titre, option, tuiles, étapes, texte."""
    opt = "(option)" in ti or de.startswith("Facultatif")
    titre = ti.replace(" (option)", "")
    txt = re.sub(r"^Facultatif : ", "", de)
    kv = []
    m = re.search(r"\b(\d+h\d*|\d+ min)\b", titre) if t in ("ef", "long") else None
    if not m and t in ("ef", "recup", "renfo"): m = re.search(r"(\d+ à )?\d+h?\d* min|\b\d+h\d*\b", txt)
    if m: kv.append(("clock", "Durée", _h(m.group(0))))
    m = re.search(r"(\d+(?:,\d+)?) km", titre) if t == "course" else re.search(r"(≈ )?\d+ km", txt) if t in ("ef", "long") else None
    if m: kv.append(("route", "Distance", m.group(0) if t != "course" else m.group(1) + " km"))
    m = re.search(r"(\d+ à )?\d+ m D\+", txt) if t in ("ef", "long") else None
    dp = m.group(0)[:-3] if m else next((v for k, v in DP_COURSE.items() if k in titre), None) if t == "course" else None
    if dp: kv.append(("trending-up", "D+", re.sub(r"\b(\d)(\d{3})\b", "\\1\u202f\\2", dp)))
    m = re.search(r"Résultat : .* en (\d+ h \d+)", txt)
    if m: kv.append(("clock", "Temps", m.group(1)))
    m = re.search(r"Objectif (\d+ h \d+)", txt)
    if m: kv.append(("clock", "Objectif", m.group(1)))
    m = re.search(r"(\d+ à )?\d+/10", txt)
    inten = m.group(0) if m else {"ef": "3 à 4/10", "long": "3 à 4/10", "recup": "Très léger", "xrun": "Fixée par le coach"}.get(t)
    if t == "course" and "à fond" in txt: inten = "À fond"
    if inten: kv.append(("gauge", "Intensité", inten))
    a = P.A_SEUIL if "au seuil" in txt else P.A_OBJ if "à allure objectif" in txt and t == "qual" else P.A_EF if t in ("ef", "long") else None
    if a: kv.append(("timer", "Allure (plat)", _court(a)))
    if t in ("ef", "long"):
        # distance et D+ déjà dans les tuiles : ne pas les répéter dans le texte
        txt = re.sub(r"^(≈ )?\d+ km, (\d+ à )?\d+ m D\+\.\s*", "", txt)
        txt = re.sub(r"^(≈ )?\d+ km(, (\d+ à )?\d+ m D\+)?(, | (?=en ))", "", txt)
        txt = re.sub(r" \((≈ )?\d+ km, (\d+ à )?\d+ m D\+\)", "", txt)
        # durée en tête déjà dans les tuiles : « 45 min EF vallonné. » -> « En endurance fondamentale sur terrain vallonné. »
        if any(k[0] == "clock" for k in kv):
            txt = re.sub(r"^\d+h\d* |^\d+ min ", "", txt)
            txt = re.sub(r"^EF vallonné", "EF sur terrain vallonné", txt)
            txt = re.sub(r"^EF\b", "En endurance fondamentale", txt)
        txt = re.sub(r"^dont ", "inclure ", txt)
        txt = txt[:1].upper() + txt[1:]
    st = []
    if t == "qual" and " + " in txt:
        parts = [x.strip().rstrip(".") for x in txt.split(" + ")]
        for i, x in enumerate(parts):
            nom = ETAPES[min(i, 2)] if len(parts) == 3 or i < 2 else ETAPES[1]
            st.append({"nom": nom, "texte": x[0].upper() + x[1:], "corps": nom == ETAPES[1]})
        txt = ""
    # consignes : une phrase par point, sans celles qui répètent une tuile (« En EF. » quand l'intensité est affichée)
    phrases = decouper(txt)
    if inten:
        phrases = [x for x in phrases if x not in ("En EF.", "En endurance fondamentale.")]
    phrases = [x for x in phrases if not re.fullmatch(r"Objectif \d+ h \d+\.", x)]
    return {"titre": titre, "option": opt, "type_lib": LABEL[t] if not titre.startswith(LABEL[t].split()[0]) else "",
            "tuiles": [{"icone": ic, "libelle": l, "valeur": v} for ic, l, v in kv], "etapes": st, "consignes": phrases}


# ------------------------------------------------------------------ plan de course
def _duree(m):
    """118 -> 1 h 58 ; 34 -> 34 min"""
    m = int(round(m))
    return f"{m // 60} h {m % 60:02d}" if m >= 60 else f"{m} min"


def _heure(m):
    """minutes depuis le départ -> heure de passage (09 h 34, 10 h 58)"""
    h0, m0 = P.COURSE["depart"]
    t = h0 * 60 + m0 + int(round(m))
    return f"{t // 60:02d} h {t % 60:02d}"  # 09 h 40 : heures sur deux chiffres, colonnes alignées


def _allure(minutes, km):
    s = round(minutes * 60 / km)
    return f"{s // 60} min {s % 60:02d} s/km"


def plan_course():
    C = P.COURSE
    tk, tot, aller, obj = C["theux_km"], C["total_km"], C["aller_min"], C["objectif_min"]
    retour = obj - aller

    def temps(km):  # allure constante sur l'aller, puis sur le retour
        return km * aller / tk if km <= tk else aller + (km - tk) * retour / (tot - tk)
    passages = [[nom, str(km).replace(".", ","), _duree(temps(km)), _heure(temps(km))] for km, nom in C["points"]]
    repas = []
    for m in C["repas_min"]:
        quoi = "Ravito de Theux : remplir la flasque, manger" if m == aller else "Gel, barre ou pâte de fruit"
        repas.append([_heure(m), _duree(m), quoi])
    return {
        "titre": "Plan de course", "sous_titre": "Olne-Theux-Olne, objectif " + _duree(obj),
        "infos": [list(x) for x in C["infos"]],
        "passages": {"titre": "Temps de passage pour " + _duree(obj),
                     "colonnes": ["Point", "Km", "Temps", "Heure"], "lignes": passages,
                     "note": f"Aller à {_allure(aller, tk)}, retour à {_allure(retour, tot - tk)} : un léger ralentissement au retour est normal en trail."},
        "nutrition": {"titre": "Manger et boire", "colonnes": ["Heure", "Temps", "Quoi"], "lignes": repas,
                      "note": "Boire 2 ou 3 gorgées toutes les 15 min, même sans soif. Tester exactement ces produits lors des sorties longues."},
        "phases": {"titre": "Stratégie", "liste": [{"titre": a, "texte": b} for a, b in C["phases"]]},
        "materiel": {"titre": "Matériel obligatoire", "liste": C["materiel"]},
        "veille": {"titre": "La veille", "liste": C["veille"]},
        "matin": {"titre": "Le matin", "liste": C["matin"]},
        "profil": {"titre": "Profil du parcours", "texte": C["profil"]},
        "source": C["source"],
    }


# ------------------------------------------------------------------ données
def donnees():
    semaines, courses = [], []
    for wi, w, mon, ds in P.days():
        seances = []
        for d, (t, ti, de) in ds:
            seances.append({"date": d.isoformat(), "type": t, "titre": ti, "detail": de,
                            "titre_cal": ti.replace("Entraînement XrunMove", "XrunMove"),
                            "jour": P.flong(d), "jour_court": P.JC[d.weekday()], "num": d.day, "mois": P.MOIS[d.month - 1],
                            "objectif": d == P.RACE, "consignes": decouper(de), "fiche": fiche(d, t, ti, de)})
            if t == "course" and d < P.RACE:
                courses.append({"date": d.isoformat(), "titre": ti})
        semaines.append({"n": wi + 1, "phase": w[0], "titre": w[1], "focus": w[4], "lundi": mon.isoformat(),
                         "du": P.fdate(mon), "au": P.fdate(mon + dt.timedelta(6)), "seances": seances})
    titres = {s["date"]: s["titre"] for w in semaines for s in w["seances"]}
    idees = {d.isoformat(): {"titre": titres[d.isoformat()], "jour": P.flong(d), "chasse": d <= P.CHASSE_FIN,
                             "parcours": [{"nom": P.EXTRATRAIL[k][0], "couleur": P.EXTRATRAIL[k][1],
                                           "profil": str(P.EXTRATRAIL[k][2]).replace(".", ",") + " km, " + str(P.EXTRATRAIL[k][3]) + " m D+",
                                           "lien": P.EXTRATRAIL[k][4], "raison": r} for k, r in v]}
             for d, v in P.SL_IDEES.items()}
    return {
        "textes": TEXTES,
        "dates": {"debut": P.START.isoformat(), "course": P.RACE.isoformat(), "semaines": len(P.WEEKS)},
        "jours": P.JOURS, "jours_courts": P.JC, "mois": P.MOIS,
        "types": [dict({"id": t, "icone": ICON_OF[t], "libelle": LABEL[t]}, **({"logo": LOGO[t][0], "logo_alt": LOGO[t][1]} if t in LOGO else {}))
                  for t in ICON_OF],
        "kpis": [{"libelle": a, "valeur": b, "precision": c} for a, b, c in KPIS],
        "hypotheses": P.HYPOTHESES,
        "zones": [list(z) for z in P.ZONES],
        "aide": [{"type": t, "quand": q, "texte": x} for t, q, x in P.AIDE],
        "semaines": semaines,
        "courses": courses,
        "idees": idees,
    } | ({"plan_course": plan_course()} if P.COURSE["publie"] else {})


def icones_utilisees(data):
    """Icônes du modèle (ic('nom') dans le JS) + icônes des types et des tuiles."""
    noms = set(re.findall(r"\bic\('([a-z-]+)'", open(MODELE, encoding="utf-8").read()))
    noms |= {t["icone"] for t in data["types"]}
    noms |= {k["icone"] for w in data["semaines"] for s in w["seances"] for k in s["fiche"]["tuiles"]}
    return sorted(noms)


def svg(name):
    s = open(os.path.join(ICONDIR, name + ".svg"), encoding="utf-8").read()
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r'\s+class="[^"]*"', "", s)
    s = s.replace("<svg", '<svg aria-hidden="true" class="ic"', 1)
    return re.sub(r"\s+", " ", s).strip()


def ecrire(out):
    data = donnees()
    with open(os.path.join(out, NOM + ".json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "icones.json"), "w", encoding="utf-8") as f:
        json.dump({n: svg(n) for n in icones_utilisees(data)}, f, ensure_ascii=False, indent=1)
    shutil.copyfile(MODELE, os.path.join(out, NOM + ".html"))
    for f, _ in LOGO.values():
        shutil.copyfile(os.path.join(os.path.dirname(MODELE), f), os.path.join(out, f))


if __name__ == "__main__":
    ecrire(sys.argv[1])
    print("json ok")
