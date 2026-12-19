# -*- coding: utf-8 -*-
"""Base de séances : toutes les séances du plan, regroupées par type et dédoublonnées."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import plan as P

ORDER = [
    ("qual", "QUA", "Séances qualité", "Côtes, seuil et allure objectif. Effort 7 à 8/10 sur les blocs, toujours avec échauffement et retour au calme."),
    ("long", "SL", "Sorties longues", "La séance clé de la semaine, en endurance avec du dénivelé. Sert aussi à tester le matériel et le ravitaillement."),
    ("ef", "EF", "Endurance fondamentale", "Footings faciles, effort 3 à 4/10 : on peut tenir une conversation."),
    ("xrun", "XR", "Entraînements XrunMove", "Séances spécifiques du jeudi, encadrées par un coach : le contenu est fixé par le coach. Comptent comme séance de qualité."),
    ("renfo", "RF", "Renforcement", "Séance du lundi : gainage, squats, fentes, montées sur banc, mollets, proprioception."),
    ("recup", "RC", "Récupération", "Séance légère de mobilité et d'étirements."),
    ("repos", "RP", "Repos", "Repos complet : on ne fait rien."),
    ("course", "CO", "Courses", "Courses tests et course objectif."),
]

def collect():
    seen = {}
    for wi, w, mon, ds in P.days():
        for d, (t, ti, de) in ds:
            key = (t, ti, de)
            seen.setdefault(key, []).append((d, wi + 1, w[0]))
    return seen

def build():
    seen = collect()
    o = ["# Base de séances : plan Olne-Theux-Olne 35 km", "",
         "Toutes les séances du plan, regroupées par type. Une séance utilisée plusieurs fois n'apparaît qu'une fois, avec la liste de ses dates. "
         "Chaque séance a un identifiant (par exemple QUA-03) pour pouvoir la réutiliser dans un futur plan.", "",
         "## Sommaire", ""]
    for t, code, name, _ in ORDER:
        n = sum(1 for k in seen if k[0] == t)
        o.append(f"- [{name}](#{name.lower().replace(' ', '-')}) : {n} séance{'s' if n > 1 else ''}")
    o.append("")
    for t, code, name, intro in ORDER:
        items = [(k, v) for k, v in seen.items() if k[0] == t]
        items.sort(key=lambda kv: kv[1][0][0])
        o += [f"## {name}", "", intro, "",
              "| ID | Séance | Contenu | Utilisée le | Phase |", "|---|---|---|---|---|"]
        for i, ((_, ti, de), uses) in enumerate(items, 1):
            dates = ", ".join(f"{d.day:02d}/{d.month:02d}" for d, _, _ in uses)
            phases = ", ".join(dict.fromkeys(f"S{wk} {ph}" for _, wk, ph in uses))
            o.append(f"| {code}-{i:02d} | **{ti}** | {de} | {dates} | {phases} |")
        o.append("")
    o += ["## Champs pour enrichir la base", "",
          "Pour transformer ce fichier en vraie base de données (tableur, Notion, Airtable...), chaque séance peut recevoir ces colonnes :", "",
          "- **ID** : identifiant unique (QUA-03).",
          "- **Type** : qualité, sortie longue, endurance, XrunMove, renforcement, récupération, repos, course.",
          "- **Durée** et **distance** prévues.",
          "- **D+** prévu.",
          "- **Intensité** (effort sur 10).",
          "- **Terrain** : route, chemin, sentier, piste.",
          "- **Objectif** : endurance, seuil, puissance en côte, spécifique course, récupération."]
    return "\n".join(o)

if __name__ == "__main__":
    open(os.path.join(sys.argv[1], "base-seances.md"), "w", encoding="utf-8").write(build())
    print("ok")
