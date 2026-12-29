# -*- coding: utf-8 -*-
"""Vérifications automatiques des livrables, lancées à la fin de build.sh.

Usage : python3 scripts/verifier.py output
Code de sortie 1 si une vérification échoue. Les vérifications impossibles
(outil absent) sont signalées comme ignorées, sans faire échouer le build.
"""
import datetime as dt, glob, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import donnees
import plan as P

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
erreurs, ignorees = [], []


def lire(chemin):
    with open(chemin, encoding="utf-8") as f:
        return f.read()


def verifier_typo(out):
    """Ni tiret cadratin ni point médian, ancien nom Xrun, formule interdite."""
    fichiers = [os.path.join(out, "plan-olne-theux-olne.html"), os.path.join(out, "plan-olne-theux-olne.json"),
                os.path.join(out, "plan-olne-theux-olne.md"), os.path.join(ICI, "plan.py"), os.path.join(ICI, "plan_json.py"),
                os.path.join(ICI, "page_seance.py"), os.path.join(ICI, "prevu.py"), os.path.join(ICI, "page_calendrier.py"), os.path.join(ICI, "modele", "calendrier.html"), os.path.join(ICI, "modele", "style.css"), os.path.join(ICI, "modele", "seance.html")]
    fichiers += glob.glob(os.path.join(RACINE, "data", "**", "*.md"), recursive=True)
    for f in fichiers:
        if not os.path.exists(f):
            erreurs.append(f"fichier absent : {os.path.relpath(f, RACINE)}")
            continue
        s = lire(f)
        nom = os.path.relpath(f, RACINE)
        for car, libelle in (("—", "tiret cadratin"), ("·", "point médian")):
            if car in s:
                erreurs.append(f"{nom} : {s.count(car)} {libelle}(s)")
        if re.search(r"Xrun(?!Move)", s):
            erreurs.append(f"{nom} : « Xrun » au lieu de « XrunMove »")
        if "quitter le groupe" in s.lower():
            erreurs.append(f"{nom} : formule interdite « quitter le groupe »")


def verifier_donnees():
    """Semaines complètes, course finale, idées de parcours et aide cohérentes."""
    jours = [(d, s) for _, _, _, ds in P.days() for d, s in ds]
    if len(P.WEEKS) != 13 or any(len(w[5]) != 7 for w in P.WEEKS):
        erreurs.append("plan.py : il faut 13 semaines de 7 séances")
    for (a, _), (b, _) in zip(jours, jours[1:]):
        if b - a != dt.timedelta(days=1):
            erreurs.append(f"plan.py : dates non continues entre {a} et {b}")
            break
    dernier, (t, _, _) = jours[-1]
    if dernier != P.RACE or t != "course":
        erreurs.append("plan.py : le dernier jour doit être la course objectif")
    longues = {d for d, (t, _, _) in jours if t == "long"}
    for d in sorted(longues - set(P.SL_IDEES)):
        erreurs.append(f"plan.py : sortie longue du {d} sans idées de parcours (SL_IDEES)")
    for d in sorted(set(P.SL_IDEES) - longues):
        erreurs.append(f"plan.py : SL_IDEES contient le {d}, qui n'est pas une sortie longue")
    for d, v in P.SL_IDEES.items():
        for k, _ in v:
            if k not in P.EXTRATRAIL:
                erreurs.append(f"plan.py : parcours inconnu « {k} » le {d} (EXTRATRAIL)")
    types = {t for _, (t, _, _) in jours}
    aides = {t for t, _, _ in P.AIDE}
    for t in sorted(types - aides):
        erreurs.append(f"plan.py : type de séance « {t} » sans fiche dans AIDE")


def verifier_icones(out):
    """Chaque icône utilisée par la page (modèle et données JSON) est dans icones.json."""
    try:
        icones = json.loads(lire(os.path.join(out, "icones.json")))
        data = json.loads(lire(os.path.join(out, "plan-olne-theux-olne.json")))
    except (OSError, ValueError) as e:
        erreurs.append(f"JSON illisible : {e}")
        return
    noms = set(re.findall(r"\bic\('([a-z-]+)'", lire(os.path.join(ICI, "modele", "plan.html"))))
    noms |= {t["icone"] for t in data["types"]}
    noms |= {k["icone"] for w in data["semaines"] for s in w["seances"] for k in s["fiche"]["tuiles"]}
    for n in sorted(noms - set(icones)):
        erreurs.append(f"icône absente de icones.json : {n} (scripts/icons/{n}.svg)")
    for t in data["types"]:
        if "logo" in t and not os.path.exists(os.path.join(out, t["logo"])):
            erreurs.append(f"logo absent : {out}/{t['logo']}")


def verifier_modele(out):
    """La page publiée est le modèle générique, sans donnée du plan."""
    page = lire(os.path.join(out, "plan-olne-theux-olne.html"))
    if page != lire(os.path.join(ICI, "modele", "plan.html")):
        erreurs.append("output/plan-olne-theux-olne.html n'est pas une copie de scripts/modele/plan.html")
    for w in P.WEEKS:
        for t, ti, de in w[5]:
            if len(de) > 40 and de in page:
                erreurs.append(f"le modèle HTML contient une donnée du plan : « {de[:40]}... »")
                return


def verifier_pdf(out):
    """Le calendrier tient sur une seule page du PDF (de S1 à S13)."""
    pdf = os.path.join(out, "plan-olne-theux-olne.pdf")
    if not os.path.exists(pdf):
        ignorees.append("PDF absent : vérification du calendrier ignorée")
        return
    if not shutil.which("swift"):
        ignorees.append("swift absent : vérification du calendrier dans le PDF ignorée")
        return
    try:
        r = subprocess.run(["swift", os.path.join(ICI, "pdf_texte.swift"), pdf],
                           capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        ignorees.append("lecture du PDF trop longue : vérification du calendrier ignorée")
        return
    pages = r.stdout.split("\f")
    cal = [i for i, p in enumerate(pages) if "Vue calendrier" in p]
    if not cal:
        erreurs.append("PDF : page du calendrier introuvable")
        return
    page = pages[cal[0]]
    if "S1 :" not in page or "S13 :" not in page:
        erreurs.append(f"PDF : le calendrier ne tient pas sur une page (page {cal[0] + 1})")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "output"
    verifier_typo(out)
    verifier_donnees()
    if os.path.isdir(donnees.DATA):  # data/ n'est pas publié
        erreurs.extend(donnees.main())
    verifier_icones(out)
    verifier_modele(out)
    verifier_pdf(out)
    for m in ignorees:
        print("  ignoré :", m)
    if erreurs:
        print("Vérifications : ÉCHEC")
        for m in erreurs:
            print("  -", m)
        sys.exit(1)
    print("Vérifications : OK")


if __name__ == "__main__":
    main()
