#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Calendrier des sorties d'un athlète : python3 scripts/page_calendrier.py [--athlete id]

Remplit scripts/modele/calendrier.html avec les fiches de data/athletes/<id>/realise/ et écrit index.html et style.css à la
racine de ce dossier. Un clic sur une sortie ouvre sa page d'analyse (analyse.html), ou ce que dit sa fiche si elle n'en a pas.
Relancé tout seul par l'import d'une sortie et par page_seance.py. Page locale, jamais publiée.
"""
import argparse, datetime as dt, glob, json, os, re, shutil, sys
import donnees

ICI = os.path.dirname(os.path.abspath(__file__))
MODELE = os.path.join(ICI, "modele", "calendrier.html")
STYLE = os.path.join(ICI, "modele", "style.css")  # commun au calendrier et aux pages d'analyse, copié à côté de index.html
ICONES = {"course": "flag", "sortie longue": "mountain", "qualité": "zap", "endurance": "footprints", "renforcement": "dumbbell",
          "récupération": "person-standing", "XrunMove": "users"}


def _nombre(t):
    m = re.search(r"\d+(?:\s\d{3})*(?:,\d+)?", t or "")
    return float(re.sub(r"\s", "", m.group()).replace(",", ".")) if m else None


def _secondes(t):
    """« 1 h 23 min 00 s » -> 4980"""
    m = re.fullmatch(r"(?:(\d+) h)? ?(?:(\d+)(?: min)?)? ?(?:(\d+) s)?", (t or "").strip())
    return sum(int(x or 0) * f for x, f in zip(m.groups(), (3600, 60, 1))) if m else 0


def _points(corps, titre):
    m = re.search(rf"^## {re.escape(titre)}\n(.*?)(?=^## |\Z)", corps, re.S | re.M)
    return [re.sub(r"^- ", "", l.strip()) for l in (m.group(1) if m else "").splitlines() if l.strip()]


def sorties(athlete):
    o = []
    for f in sorted(glob.glob(os.path.join(donnees.DATA, donnees.ATH, athlete, "realise", "*", "fiche.md"))):
        dossier = os.path.dirname(f)
        date = os.path.basename(dossier)
        try:
            dt.date.fromisoformat(date)
        except ValueError:
            continue
        c, _, corps = donnees.lire(f)
        existe = lambda n: os.path.exists(os.path.join(dossier, n))
        o.append({"date": date, "nom": c.get("nom", ""), "type": c.get("type", ""), "distance": c.get("distance_km", ""), "duree": c.get("duree", ""),
                  "allure": c.get("allure", ""), "dplus": c.get("dplus_m", ""), "fc": c.get("fc_moy", ""), "terrain": c.get("terrain", ""),
                  "km": _nombre(c.get("distance_km")) or 0, "s": _secondes(c.get("duree")), "m": _nombre(c.get("dplus_m")) or 0,
                  "retenir": _points(corps, "À retenir"), "page": date + "/analyse.html" if existe("analyse.html") else "",
                  "possible": existe("trace.fit") or existe("trace.tcx")})
    return o


def _icone(nom):
    with open(os.path.join(ICI, "icons", nom + ".svg"), encoding="utf-8") as f:
        s = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S)
    return re.search(r"<svg[^>]*>(.*)</svg>", s, re.S).group(1).strip()


def creer(athlete):
    """Écrit la page et renvoie son chemin."""
    l = sorties(athlete)
    d = {"nom": donnees.lire(os.path.join(donnees.DATA, donnees.ATH, athlete, "fiche.md"))[0].get("nom", athlete), "sorties": l,
         "icones": {t: _icone(ICONES[t]) for t in {x["type"] for x in l} if t in ICONES}}
    with open(MODELE, encoding="utf-8") as f:
        modele = f.read()
    if modele.count("/*DONNEES*/null") != 1:
        raise ValueError("modèle calendrier.html sans emplacement /*DONNEES*/null")
    cible = os.path.join(donnees.DATA, donnees.ATH, athlete, "realise", "index.html")
    with open(cible, "w", encoding="utf-8") as f:
        f.write(modele.replace("/*DONNEES*/null", json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")))
    shutil.copyfile(STYLE, os.path.join(os.path.dirname(cible), "style.css"))
    return cible


def main():
    import activite
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--athlete", help="id de l'athlète (inutile s'il n'y en a qu'un)")
    o = p.parse_args()
    liste = activite.athletes()
    athlete = o.athlete or (liste[0] if len(liste) == 1 else None)
    try:
        if athlete not in liste:
            raise ValueError(f"préciser --athlete parmi : {', '.join(liste)}")
        print("Calendrier créé :", creer(athlete))
    except (ValueError, OSError) as e:
        print("Erreur :", e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
