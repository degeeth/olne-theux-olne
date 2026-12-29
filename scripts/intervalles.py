# -*- coding: utf-8 -*-
"""Lit une activité en connaissant la séance prévue : répétitions, repos, régularité, échauffement et retour au calme.

La structure vient du champ « intervalles » de la séance du catalogue (ou de l'option --intervalles) :
  « 10 x 45 s côte », « 3 x 8 min plat »
Les répétitions sont prises dans les tours marqués à la montre s'ils correspondent, sinon, en côte, dans le relief.
Sur le plat sans tours marqués, elles ne sont pas devinées. Les tours automatiques (au km) ne comptent pas comme marqués.
La pente vient de l'altimètre de la montre : à recouper avec une carte sur une côte courte.
"""
import re, statistics
import activite as A


def structure(texte):
    """« 10 x 45 s côte » -> (10, 45, True) ; None si vide."""
    if not (texte or "").strip():
        return None
    m = re.fullmatch(r"(\d+) x (?:(\d+) min)? ?(?:(\d+)(?: s)?)? (côte|plat)", texte.strip())
    if not m or not (m.group(2) or m.group(3)) or int(m.group(1)) < 1:
        raise ValueError(f"intervalles illisibles : « {texte} » (attendu : « 10 x 45 s côte » ou « 3 x 8 min plat »)")
    return int(m.group(1)), 60 * int(m.group(2) or 0) + int(m.group(3) or 0), m.group(4) == "côte"


def _tours_marques(a):
    """Tours délimités par un appui (ou une séance programmée) : [(début, durée, genre)]. Un tour automatique au km tombé
    pendant une répétition est rattaché au tour marqué qui le suit. Vide si aucun tour n'a été marqué."""
    tours = [t for t in a["tours"] if t["debut"] and t["duree"]]
    km = [t for t in tours[:-1] if t["dist"] and min(abs(t["dist"] - 1000), abs(t["dist"] - 1609)) < 15]
    if len(tours) > 2 and len(km) >= .8 * (len(tours) - 1):
        return []  # presque tous les tours font 1 km (ou 1 mile) : automatiques, même si le fichier ne le dit pas
    res, attente = [], []
    for t in tours:
        attente.append(t)
        if not t["auto"]:
            res.append((attente[0]["debut"], sum(x["duree"] for x in attente), t["genre"]))
            attente = []
    return res if len(res) > 1 else []


def _depuis_tours(a, n, cible, cote):
    res = []
    for debut, duree, genre in _tours_marques(a):
        if not .75 * cible <= duree <= 1.3 * cible or genre in ("récup", "échauffement", "retour au calme"):
            continue
        s0 = (debut - a["debut"]).total_seconds()
        seg = A.tranche(a["points"], s0, float("inf"))
        fin = next((p for p in seg if p["actif"] - seg[0]["actif"] >= duree - .5), seg[-1]) if seg else None
        m = A.mesurer(a, seg[0], fin) if fin and fin["s"] > s0 else None
        if m and (not cote or m["dplus"] >= A.SEUIL_MONTEE):  # en côte, une descente de même durée n'est pas une répétition
            res.append(m)
    if not cote and res:  # sur le plat, les récups et l'échauffement de même durée sont nettement plus lents
        rapides = sorted((m["vitesse"] for m in res), reverse=True)[:n]
        res = [m for m in res if m["vitesse"] >= .88 * rapides[(len(rapides) - 1) // 2]]
    return res


def _fenetre(pts, i, j, cible):
    """Dans une montée trop longue (approche ou suite en montée), la portion de la durée visée qui grimpe le plus."""
    mieux, k = None, i
    for d in range(i, j):
        while k < j and pts[k]["actif"] - pts[d]["actif"] < cible:
            k += 1
        if pts[k]["actif"] - pts[d]["actif"] < cible:
            break
        gain = pts[k]["alt"] - pts[d]["alt"]
        if mieux is None or gain > mieux[0]:
            mieux = (gain, d, k)
    return mieux and (pts[mieux[1]], pts[mieux[2]])


def _depuis_relief(a, n, cible):
    """Montées dont la durée est proche de la cible et qui se ressemblent. Une montée trop longue est coupée à un arrêt du
    chronomètre, sinon réduite à sa portion la plus raide, retenue seulement s'il manque des répétitions."""
    pts, res, doute = a["points"], [], []
    for i, j in A.montees_brutes(a):
        if pts[j]["actif"] - pts[i]["actif"] > 1.6 * cible:
            for x, _ in a["pauses_s"]:
                k = next((k for k in range(i, j) if pts[k + 1]["s"] > x), None)
                if k and k > i and .6 * cible <= pts[k]["actif"] - pts[i]["actif"] <= 1.6 * cible and pts[k]["alt"] - pts[i]["alt"] >= A.SEUIL_MONTEE:
                    j = k
                    break
        m = A.mesurer(a, *A.bornes(pts, i, j))
        if m and .6 * cible <= m["duree"] <= 1.6 * cible:
            res.append(m)
        elif pts[j]["actif"] - pts[i]["actif"] > 1.6 * cible:
            f = _fenetre(pts, i, j, cible)
            m = f and A.mesurer(a, *f)
            if m:
                doute.append(m)
    if len(res) < 2:
        return res
    med = statistics.median(m["dplus"] for m in res)
    res = [m for m in res if .6 * med <= m["dplus"] <= 1.6 * med]
    milieu = statistics.median(m["s0"] for m in res)
    doute = sorted((m for m in doute if .7 * med <= m["dplus"] <= 1.4 * med), key=lambda m: abs(m["s0"] - milieu))
    res = sorted(res + doute[:max(0, n - len(res))], key=lambda m: m["s0"])
    actif = lambda x: next(p["actif"] for p in pts if p["s"] >= x)
    while len(res) > 3:  # une bosse isolée avant ou après la série n'en fait pas partie
        trous = [actif(y["s0"]) - actif(x["s1"]) for x, y in zip(res, res[1:])]
        limite = max(90, 3 * statistics.median(trous))
        if trous[0] > limite:
            res = res[1:]
        elif trous[-1] > limite:
            res = res[:-1]
        else:
            break
    return res


def analyser(a, texte, plafond_ef=None):
    """Répétitions mesurées, avec le repos qui suit chacune, et les phases autour. None si aucune structure."""
    st = structure(texte)
    if not st:
        return None
    n, cible, cote = st
    cote = cote and a["a_alt"] and a["a_dist"]  # sans altitude, une côte se lit comme du plat
    reps, source = _depuis_tours(a, n, cible, cote), "tours de la montre"
    if cote and len(reps) < n:
        autres = _depuis_relief(a, n, cible)
        if len(autres) > len(reps):
            reps, source = autres, "relief"
    pts = a["points"]
    for r, s in zip(reps, reps[1:] + [None]):
        r["arret"] = sum(max(0, min(y, r["s1"]) - max(x, r["s0"])) for x, y in a["pauses_s"])
        r["repos"] = s["s0"] - r["s1"] if s else None  # temps réel, arrêts compris
        r["repos_arret"] = sum(max(0, min(y, s["s0"]) - max(x, r["s1"])) for x, y in a["pauses_s"]) if s else 0
        if r["repos"] is not None and r["repos"] < 55:
            r["fc_1min"] = None  # la répétition suivante a déjà commencé
    phases, autres_arrets = [], []
    if reps:
        autres_arrets = [(x, y - x) for x, y in a["pauses_s"] if y - x >= 5 and (y <= reps[0]["s0"] + 5 or x >= reps[-1]["s1"] - 5)]
        for nom, s0, s1 in (("Échauffement", 0, reps[0]["s0"]), ("Répétitions et repos", reps[0]["s0"], reps[-1]["s1"]),
                            ("Retour au calme", reps[-1]["s1"], pts[-1]["s"])):
            seg = A.tranche(pts, s0, s1)
            if len(seg) < 2 or seg[-1]["actif"] - seg[0]["actif"] < 30:
                continue
            total = seg[-1]["actif"] - seg[0]["actif"]
            haut = sum(q["actif"] - p["actif"] for p, q in zip(seg, seg[1:]) if q["fc"] and plafond_ef and q["fc"] >= plafond_ef)
            phases.append({"nom": nom, "duree": total, "dist": seg[-1]["dist"] - seg[0]["dist"], "dplus": A.denivele(seg),
                           "fc": A.moyenne_fc(seg), "haut": 100 * haut / total if plafond_ef and A.moyenne_fc(seg) else None})
    return {"prevu": texte, "n": n, "cible": cible, "cote": cote, "source": source, "reps": reps, "phases": phases, "arrets": autres_arrets, "plafond": plafond_ef}


def _moy(l):
    l = [x for x in l if x is not None]
    return statistics.fmean(l) if l else None


def texte(b):
    """Tableaux et synthèse pour la fiche."""
    nb, mmss, reps, cote = A.nb, A.mmss, b["reps"], b["cote"]
    o = ["### Intervalles", ""]
    if not reps:
        return "\n".join(o + [f"Prévu : {b['prevu']}. Répétitions non repérées : il faut marquer un tour (bouton Lap) au début et à la fin de chacune, "
                              "ou programmer la séance dans la montre."])
    o += [f"Prévu : {b['prevu']}. Repéré : {len(reps)} pour {b['n']} prévue(s), d'après : {b['source']}"
          + (" (quelques secondes d'incertitude)." if b["source"] == "relief" else "."), "",
          A.tableau(["N°", "Temps", "Distance"] + (["D+", "Pente", "m D+/h"] if cote else []) + ["Allure", "FC départ", "FC max", "Repos", "dont arrêt", "FC à 1 min"],
                    [[str(i), mmss(r["duree"]), nb(r["dist"]) + " m"]
                     + ([nb(r["dplus"]) + " m", nb(r["pente"], 1) + " %", nb(r["vam"])] if cote else [])
                     + [A.allure(r["duree"], r["dist"]), nb(r["fc_debut"]), nb(r["fc_max"]), mmss(r["repos"]) if r["repos"] is not None else "",
                        mmss(r["repos_arret"]) if r["repos_arret"] >= 1 else "", nb(r["fc_1min"])] for i, r in enumerate(reps, 1)]), ""]
    cle, unite = ("vam", "m D+/h") if cote else ("vitesse", "km/h")
    v = [r[cle] for r in reps]
    dec, fc = 0 if cote else 1, any(r["fc_max"] for r in reps)
    o.append(f"- Moyennes : {mmss(_moy([r['duree'] for r in reps]))}, {nb(_moy([r['dist'] for r in reps]))} m, {nb(_moy(v), dec)} {unite}"
             + (f", FC max {nb(_moy([r['fc_max'] for r in reps]))}" if fc else "")
             + (f". Repos médian : {mmss(statistics.median(r['repos'] for r in reps[:-1]))}." if len(reps) > 1 else "."))
    if len(reps) >= 4:
        k = max(2, len(reps) // 3)
        d, f = _moy(v[:k]), _moy(v[-k:])
        o.append(f"- Régularité ({k} premières, {k} dernières) : {nb(d, dec)} puis {nb(f, dec)} {unite} ({round(100 * (f / d - 1)) + 0:+d} %)".replace(".", ",")
                 + (f", FC max {nb(_moy([r['fc_max'] for r in reps[:k]]))} puis {nb(_moy([r['fc_max'] for r in reps[-k:]]))}." if fc else "."))
        w = [r.get("puis") for r in reps]
        if all(w):
            d, f = _moy(w[:k]), _moy(w[-k:])
            o.append(f"- Puissance estimée par la montre ({k} premières, {k} dernières) : {nb(d)} puis {nb(f)} W ({round(100 * (f / d - 1)) + 0:+d} %).")
    for i, r in enumerate(reps, 1):
        if r["arret"] >= 5:
            o.append(f"- Répétition {i} : chronomètre arrêté {mmss(r['arret'])} pendant l'effort (non compté dans le temps).")
    for x, d in b["arrets"]:
        o.append(f"- Arrêt de {mmss(d)} {'avant la première' if x < reps[0]['s0'] else 'après la dernière'} répétition.")
    entete = ["Phase", "Temps", "Distance", "D+", "Allure", "FC moy."] + ([f"FC ≥ {b['plafond']}"] if b["plafond"] else [])
    o += ["", "### Phases", "", A.tableau(entete, [[p["nom"], mmss(p["duree"]), nb(p["dist"] / 1000, 2) + " km", nb(p["dplus"]) + " m", A.allure(p["duree"], p["dist"]), nb(p["fc"])]
          + ([nb(p["haut"]) + " %" if p["haut"] is not None else ""] if b["plafond"] else []) for p in b["phases"]])]
    return "\n".join(o)
