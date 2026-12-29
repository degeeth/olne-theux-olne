# -*- coding: utf-8 -*-
"""Vérifie que chaque fiche de data/ suit son template, puis régénère data/INDEX.md.

Usage : python3 scripts/donnees.py   (aussi lancé par verifier.py, donc par build.sh)
"""
import glob, os, re, sys

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
CAT, ATH = "catalogue", "athletes"
# (titre dans l'index, template, fiches, champs affichés dans l'index)
GENRES = [
    ("Athlètes", f"{ATH}/_template/fiche.md", f"{ATH}/*/fiche.md", ["id", "objectif", "date_objectif", "chrono_vise", "allure_ef", "fc_ef"]),
    ("Plannings", f"{ATH}/_template/planning.md", f"{ATH}/*/planning.md", ["athlete", "plan", "debut", "fin"]),
    ("Réalisé", f"{ATH}/_template/realise/AAAA-MM-JJ/fiche.md", f"{ATH}/*/realise/*/fiche.md",
     ["date", "nom", "type", "seance", "distance_km", "duree", "dplus_m", "vap", "fc_moy", "terrain"]),
    ("Catalogue : côtes", f"{CAT}/cotes/_template.md", f"{CAT}/cotes/*.md", ["id", "nom", "longueur_m", "pente_pct", "seances"]),
    ("Catalogue : parcours", f"{CAT}/parcours/_template.md", f"{CAT}/parcours/*.md", ["id", "distance_km", "dplus_m", "sol", "seances"]),
    ("Catalogue : séances", f"{CAT}/seances/_template.md", f"{CAT}/seances/*.md", ["id", "nom", "duree", "distance_km", "dplus_m", "effort"]),
]


def lire(f):
    """Champs de l'en-tête, titres de sections et corps d'une fiche."""
    with open(f, encoding="utf-8") as h:
        m = re.match(r"---\n(.*?)\n---\n(.*)", h.read(), re.S)
    if not m:
        return {}, [], ""
    champs = dict((x.strip() for x in l.split(":", 1)) for l in m.group(1).splitlines() if ":" in l)
    return champs, re.findall(r"^## (.+)$", m.group(2), re.M), m.group(2)


def controler():
    """Renvoie (erreurs, contenu de l'index)."""
    from intervalles import structure  # ici : intervalles importe activite, qui importe donnees
    err, seances, liens = [], set(), []
    o = ["# Index des données", "", "Généré par `python3 scripts/donnees.py`, ne pas modifier. À lire en premier, puis ouvrir seulement la fiche utile."]
    for titre, modele, motif, cols in GENRES:
        champs, sections, _ = lire(os.path.join(DATA, modele))
        entete = (["athlete"] if titre == "Réalisé" else []) + cols
        o += ["", f"## {titre} (`{motif}`)", "", "| " + " | ".join(entete) + " |", "|" + "---|" * len(entete)]
        for f in sorted(glob.glob(os.path.join(DATA, motif))):
            nom = os.path.relpath(f, DATA)
            if "_template" in nom:
                continue
            c, s, corps = lire(f)
            if list(c) != list(champs):
                err.append(f"{nom} : champs différents du template ({', '.join(sorted(set(c) ^ set(champs))) or 'ordre'})")
            if s != sections:
                err.append(f"{nom} : sections différentes du template (attendu : {', '.join(sections)})")
            # identifiant : nom du fichier dans le catalogue, nom du dossier chez un athlète
            cle = os.path.basename(f)[:-3] if nom.startswith(CAT) else os.path.basename(os.path.dirname(f))
            if next(iter(c.values()), None) != cle:
                err.append(f"{nom} : identifiant différent du nom de fichier ou de dossier")
            if "/parcours/" in nom and not os.path.exists(f[:-3] + ".gpx"):
                err.append(f"{nom} : trace absente ({cle}.gpx)")
            if "/realise/" in nom and not any(os.path.exists(os.path.join(os.path.dirname(f), "trace" + x)) for x in (".fit", ".tcx", ".gpx")):
                err.append(f"{nom} : trace absente (trace.fit, trace.tcx ou trace.gpx)")
            if "/seances/" in nom:
                seances.add(cle)
                try:
                    structure(c.get("intervalles"))
                except ValueError as e:
                    err.append(f"{nom} : {e}")
            cites = (c.get("seances") or c.get("seance") or "").split(",") + re.findall(r"^\| \d{4}-\d\d-\d\d \| (\S+) \|$", corps, re.M)
            liens += [(nom, x.strip()) for x in cites if x.strip()]
            o.append("| " + " | ".join(([nom.split(os.sep)[1]] if titre == "Réalisé" else []) + [c.get(k, "") for k in cols]) + " |")
    err += [f"{nom} : séance inconnue « {x} »" for nom, x in liens if x not in seances]
    return err, "\n".join(o) + "\n"


def main():
    err, index = controler()
    if not err:
        with open(os.path.join(DATA, "INDEX.md"), "w", encoding="utf-8") as f:
            f.write(index)
    return err


if __name__ == "__main__":
    e = main()
    print("\n".join(e) or "OK : data/INDEX.md à jour")
    sys.exit(bool(e))
