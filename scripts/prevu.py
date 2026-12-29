# -*- coding: utf-8 -*-
"""Compare la séance prévue (catalogue) à ce qui a été couru : une ligne par élément, avec une lecture en clair.

Le prévu est lu dans l'en-tête de la séance (durée, distance, D+, intervalles) et dans sa section « Contenu »
(« 20 min EF + ... (6 à 8 %) ..., récup 2 min + 10 min calme »). Un élément absent de la consigne n'a pas de ligne.
État d'une ligne : "ok", "ecart", ou "" quand la comparaison n'aurait pas de sens.
"""
import re, statistics
import activite as A

MARGE = .10  # durée, distance : 10 % d'écart admis
MARGE_PENTE = 2  # points de pente admis : l'altimètre d'une montre n'est pas plus précis sur une côte courte


def _nombres(t):
    """« ≈ 17 » -> (17, 17), « 1 000 à 1 100 » -> (1000, 1100), None si vide."""
    l = [float(re.sub(r"\s", "", x).replace(",", ".")) for x in re.findall(r"\d+(?:\s\d{3})*(?:,\d+)?", t or "")]  # \s : espaces insécables compris
    return (l[0], l[-1]) if l else None


def _secondes(t):
    """« 1 h 30 » -> (5400, 5400), « 15 à 20 min » -> (900, 1200), None si vide."""
    m = re.fullmatch(r"(\d+) ?h(?: ?(\d+))?", (t or "").strip())
    if m:
        return (3600 * int(m[1]) + 60 * int(m[2] or 0),) * 2
    n = _nombres(t) if "min" in (t or "") else None
    return n and (60 * n[0], 60 * n[1])


def _lire(v, bornes, marge, moins, plus):
    """État et lecture d'une valeur face à une fourchette élargie de la marge."""
    if v < bornes[0] - marge:
        return "ecart", moins
    if v > bornes[1] + marge:
        return "ecart", plus
    return "ok", "conforme"


def comparer(prevue, contenu, st, bilan, profil, plafond):
    """[{nom, prevu, fait, etat, lecture}] ; vide si aucune séance n'était prévue."""
    o = []
    def ligne(nom, prevu, fait, etat="", lecture=""):
        o.append({"nom": nom, "prevu": prevu, "fait": fait, "etat": etat, "lecture": lecture})

    def phase(nom, titre, minutes):
        p = next((p for p in st["phases"] if p["nom"] == nom), None)
        if not p:
            ligne(titre, f"{minutes} min", "non repéré")
            return
        ligne(titre + " : durée", f"{minutes} min", A.mmss(p["duree"]), *_lire(p["duree"], (60 * minutes,) * 2, 60 * minutes * MARGE, "plus court", "plus long"))
        if p["fc"] and plafond:
            ok = p["fc"] < plafond
            ligne(titre + " : intensité", f"facile, sous {plafond} bpm", f"{A.nb(p['fc'])} bpm en moyenne, {A.nb(p['haut'])} % du temps à {plafond} ou plus",
                  "ok" if ok else "ecart", "conforme" if ok else "trop appuyé")

    if not st:  # sortie sans répétitions : durée, distance et D+ de l'en-tête
        for nom, champ, v, f, texte in (("Durée", "duree", bilan["duree"], _secondes, A.duree), ("Distance", "distance_km", bilan["dist"], _nombres, lambda x: A.nb(x / 1000, 2) + " km"),
                                        ("Dénivelé positif", "dplus_m", bilan["dplus"], _nombres, lambda x: A.nb(x) + " m")):
            n = f(prevue.get(champ))
            if n and v is not None:
                n = tuple(1000 * x for x in n) if champ == "distance_km" else n
                ligne(nom, prevue[champ] + {"distance_km": " km", "dplus_m": " m"}.get(champ, ""), texte(v),
                      *_lire(v, n, (.2 if champ == "dplus_m" else MARGE) * n[1], "moins que prévu", "plus que prévu"))
        # l'aisance n'est comparée que si toute la sortie devait être facile
        if prevue.get("type") in ("endurance", "sortie longue") and "allure objectif" not in contenu and bilan["fc"] and plafond:
            ok = bilan["fc"] < plafond
            ligne("Intensité", f"facile, sous {plafond} bpm", f"{A.nb(bilan['fc'])} bpm en moyenne", "ok" if ok else "ecart", "conforme" if ok else "trop appuyé")
        return o

    reps, n, cible = st["reps"], st["n"], st["cible"]
    m = re.search(r"(\d+) min EF\b", contenu)
    if m:
        phase("Échauffement", "Échauffement", int(m[1]))
    if not reps:
        ligne("Répétitions", str(n), "non repérées", "", "tours à marquer à la montre")
        return o
    ligne("Répétitions", str(n), str(len(reps)), *(("ok", "conforme") if len(reps) == n else ("ecart", "moins que prévu" if len(reps) < n else "plus que prévu")))
    t = [r["duree"] for r in reps]
    ligne("Durée d'une répétition", A.mmss(cible), f"{A.mmss(statistics.fmean(t))} en moyenne ({A.mmss(min(t))} à {A.mmss(max(t))})",
          *_lire(statistics.fmean(t), (cible, cible), cible * MARGE, "plus court", "plus long"))
    m = re.search(r"\((\d+(?: à \d+)?) %\)", contenu)
    if m and st["cote"]:
        p = statistics.fmean(r["pente"] for r in reps)
        ligne("Pente", m[1] + " %", A.nb(p, 1) + " % selon l'altimètre", *_lire(p, _nombres(m[1]), MARGE_PENTE, "moins raide", "plus raide"))
    cle = "allure_seuil" if "au seuil" in contenu else "allure_objectif" if "allure objectif" in contenu else None
    b = re.findall(r"(\d+):(\d\d)", profil.get(cle, "")) if cle else []
    if b and not st["cote"]:
        vise = [60 * int(x) + int(y) for x, y in b]
        v = 1000 * sum(t) / sum(r["dist"] for r in reps)
        ligne("Allure des répétitions", profil[cle] + " /km", A.mmss(v) + " /km",
              *(("", "terrain vallonné : l'effort compte plus que l'allure") if "vallonné" in contenu else _lire(v, (vise[0], vise[-1]), 5, "plus rapide", "plus lent")))
    if len(reps) > 1:
        repos = [r["repos"] for r in reps[:-1]]
        arret = max(r["repos_arret"] for r in reps[:-1])
        fait = f"{A.mmss(statistics.median(repos))} en général" + (f", {A.mmss(max(repos))} au plus long" if max(repos) > 1.5 * statistics.median(repos) else "")
        m = re.search(r"récup (\d+) min(?: (\d+))?", contenu)
        if m:
            vise = 60 * int(m[1]) + int(m[2] or 0)
            ligne("Repos", A.mmss(vise), fait, *_lire(statistics.median(repos), (vise, vise), .2 * vise, "plus court", "plus long"))
        else:
            m = re.search(r"(retour en trottinant|récup descente(?: trottinée)?)", contenu)
            if m:
                ligne("Repos", m[1], fait, "", f"chronomètre arrêté jusqu'à {A.mmss(arret)}" if arret >= 30 else "")
    m = re.search(r"(\d+) min (?:de )?(?:retour au )?calme", contenu)
    if m:
        phase("Retour au calme", "Retour au calme", int(m[1]))
    return o
