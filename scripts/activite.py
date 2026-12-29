# -*- coding: utf-8 -*-
"""Partie commune à lire_fit.py et lire_tcx.py : calculs, fiche et classement dans data/athletes/.

Format commun d'une activité : points [{t, dist, alt, fc...}] (voir MESURES), tours [{debut, duree, dist, fc, genre, auto}],
pauses [(début, fin)], et totaux de la montre (duree, dist, fc, dplus), None s'ils sont absents. Unités : s, m, bpm.

Ce que fait main() :
  1. lit le fichier et affiche le bilan : tours, temps par tranche de FC, et les répétitions de la séance prévue
     (intervalles.py) ou, sans intervalles prévus, toutes les montées ;
  2. range le fichier dans data/athletes/<id>/realise/AAAA-MM-JJ/trace.fit (ou .tcx) :
     déplacé s'il est déjà dans ce dossier, copié sinon ;
  3. crée fiche.md préremplie depuis le template. Une fiche existante n'est jamais modifiée ;
  4. contrôle les fiches et met data/INDEX.md à jour (donnees.py).
"""
import argparse, bisect, glob, gzip, io, os, re, statistics, sys, zipfile, zlib
from zoneinfo import ZoneInfo
import donnees, intervalles

FUSEAU = ZoneInfo("Europe/Brussels")
TYPES = ["course", "sortie longue", "qualité", "endurance", "renforcement", "récupération"]
PREFIXES = {"QUA": "qualité", "SL": "sortie longue", "EF": "endurance", "RF": "renforcement", "RC": "récupération"}
# dist (m), alt (m), fc (bpm), lat et lon (degrés), vit (m/s), cad (pas/min), puis (W), pas (m), contact (ms), osc (cm)
MESURES = ("dist", "alt", "fc", "lat", "lon", "vit", "cad", "puis", "pas", "contact", "osc")
TROU = 30          # s : au-delà, l'écart entre deux points est une pause, même si la montre ne la signale pas
SEUIL_DPLUS = 3    # m : variations d'altitude plus petites ignorées dans le D+
SEUIL_MONTEE = 6   # m : D+ minimal d'une montée listée


# ------------------------------------------------------------------ formats
def nb(v, dec=0):
    return "" if v is None else f"{round(v, dec) + 0.0:.{dec}f}".replace(".", ",")  # + 0.0 : pas de « -0 »


def duree(s):
    """5668 -> 1 h 34 min 28 s"""
    if s is None:
        return ""
    s = int(round(s)); h, m = s // 3600, s % 3600 // 60
    return f"{h} h {m:02d} min {s % 60:02d} s" if h else f"{m} min {s % 60:02d} s"


def mmss(s):
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def allure(s, m):
    """Secondes et mètres -> 6:44 (par km), vide si la distance est trop courte."""
    return mmss(s * 1000 / m) if s and m and m >= 10 else ""


# ------------------------------------------------------------------ calculs
def nettoyer(a):
    """Points triés, sans doublon d'horodatage ; distance et altitude manquantes interpolées ; altitude lissée ; t en secondes."""
    uniques = {}
    for p in a["points"]:  # même instant : on complète les valeurs manquantes
        q = uniques.setdefault(p["t"], {"t": p["t"], **dict.fromkeys(MESURES)})
        q.update({k: p[k] for k in MESURES if p.get(k) is not None})
    pts = sorted(uniques.values(), key=lambda p: p["t"])
    if len(pts) < 2:
        raise ValueError("aucune trace dans le fichier (moins de deux points)")
    a["debut"] = pts[0]["t"]
    for p in pts:
        p["s"] = (p["t"] - a["debut"]).total_seconds()
        p["fc"] = p["fc"] or None  # 0 = pas de mesure
    _ecarter_sauts(pts)
    for k in ("dist", "alt"):
        connus = [(p["s"], p[k]) for p in pts if p[k] is not None]
        a["a_" + k] = len(connus) > 1
        for p in pts:
            p[k] = _interp(connus, p["s"]) if a["a_" + k] else 0.0
    haut = 0.0
    for p in pts:  # une distance cumulée ne recule jamais
        haut = p["dist"] = max(haut, p["dist"])
    brut = [p["alt"] for p in pts]
    t = [p["s"] for p in pts]
    for p in pts:  # moyenne glissante sur 5 secondes
        p["alt"] = statistics.fmean(brut[bisect.bisect_left(t, p["s"] - 2):bisect.bisect_right(t, p["s"] + 2)])
    a["points"] = pts
    # temps en mouvement cumulé : les pauses ne comptent pas
    a["pauses_s"] = pauses = [((x - a["debut"]).total_seconds(), (y - a["debut"]).total_seconds()) for x, y in a["pauses"]]
    actif = 0.0
    pts[0]["actif"] = 0.0
    for p, q in zip(pts, pts[1:]):
        if q["s"] - p["s"] <= TROU:
            arret = sum(max(0, min(y, q["s"]) - max(x, p["s"])) for x, y in pauses)
            actif += max(0, q["s"] - p["s"] - arret)
        q["actif"] = actif
    return a


def _ecarter_sauts(pts):
    """Altitude aberrante (souvent au départ, avant calage du capteur) : à plus de 15 m de la médiane des points voisins."""
    alts = [p["alt"] for p in pts]
    for i, p in enumerate(pts):
        voisins = [x for x in alts[max(0, i - 8):i + 9] if x is not None]
        if p["alt"] is not None and abs(p["alt"] - statistics.median(voisins)) > 15:
            p["alt"] = None


def _interp(connus, x):
    i = bisect.bisect_left(connus, (x,))
    if i == 0:
        return connus[0][1]
    if i == len(connus):
        return connus[-1][1]
    (x0, y0), (x1, y1) = connus[i - 1], connus[i]
    return y1 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def extremes(pts, seuil):
    """Indices des creux et sommets successifs, en ignorant les variations plus petites que le seuil."""
    bas = haut = 0
    sens, res = 0, []
    for i, p in enumerate(pts):
        if p["alt"] < pts[bas]["alt"]:
            bas = i
        if p["alt"] > pts[haut]["alt"]:
            haut = i
        if sens >= 0 and pts[haut]["alt"] - p["alt"] >= seuil:
            res.append(haut); sens, bas = -1, i
        elif sens <= 0 and p["alt"] - pts[bas]["alt"] >= seuil:
            res.append(bas); sens, haut = 1, i
    if sens:
        res.append(haut if sens > 0 else bas)
    return res


def denivele(pts, seuil=SEUIL_DPLUS):
    e = extremes(pts, seuil)
    return sum(max(0, pts[j]["alt"] - pts[i]["alt"]) for i, j in zip(e, e[1:]))


def facteur_pente(pts):
    """Coût moyen de la pente (1 = plat), par tronçons d'environ 20 m. Formule proche de la VAP de Strava :
    sur les sorties de décembre 2026, 8 à 10 s/km plus lente en moyenne, environ 20 s/km d'écart moyen sur un tour."""
    total = somme = 0.0
    i = 0
    for j in range(1, len(pts)):
        d = pts[j]["dist"] - pts[i]["dist"]
        if d >= 20 or (j == len(pts) - 1 and d > 0):
            g = max(-.4, min(.4, (pts[j]["alt"] - pts[i]["alt"]) / max(d, 5)))
            somme += d * (1 + 2.869556 * g + 15.20768 * g * g); total += d
            i = j
    return somme / total if total else 1.0


def tranche(pts, s0, s1):
    """Points entre deux instants (bornes comprises)."""
    t = [p["s"] for p in pts]
    return pts[bisect.bisect_left(t, s0):bisect.bisect_right(t, s1)]


def moyenne_fc(pts):
    """FC moyenne pondérée par le temps, hors pauses."""
    n = d = 0.0
    for p, q in zip(pts, pts[1:]):
        x = q["actif"] - p["actif"]
        if q["fc"] is not None and x > 0:
            n += q["fc"] * x; d += x
    return n / d if d else None


def bilan_tours(a):
    pts, res = a["points"], []
    tours = [t for t in a["tours"] if t["debut"] and t["duree"]]
    debuts = [(t["debut"] - a["debut"]).total_seconds() for t in tours] + [float("inf")]
    for i, t in enumerate(tours):
        seg = tranche(pts, debuts[i], debuts[i + 1])
        ok = len(seg) > 1
        dist = t["dist"] if t["dist"] is not None else seg[-1]["dist"] - seg[0]["dist"] if ok else None
        res.append({"n": i, "dist": dist, "duree": t["duree"], "genre": t["genre"],
                    "fc": t["fc"] or (moyenne_fc(seg) if ok else None),
                    "alt": seg[-1]["alt"] - seg[0]["alt"] if ok and a["a_alt"] else None,
                    "facteur": facteur_pente(seg) if ok and a["a_alt"] and a["a_dist"] else None})
    return res


def montees_brutes(a):
    """(creux, sommet) de chaque montée d'au moins SEUIL_MONTEE mètres, en indices de points."""
    pts = a["points"]
    if not (a["a_alt"] and a["a_dist"]):
        return []
    e = extremes(pts, 4)
    return [(i, j) for i, j in zip(e, e[1:]) if pts[j]["alt"] - pts[i]["alt"] >= SEUIL_MONTEE]


def bornes(pts, i, j):
    """Début et fin réels d'une montée. Le creux et le sommet peuvent être loin de la côte (plat avant ou après) : on repère
    les instants à 20 % et 80 % du gain, nets même si l'altitude est bruitée, puis on prolonge d'un tiers de chaque côté."""
    bas, gain = pts[i]["alt"], pts[j]["alt"] - pts[i]["alt"]
    k2 = next(k for k in range(i, j + 1) if pts[k]["alt"] >= bas + .8 * gain)
    k1 = max(k for k in range(i, k2) if pts[k]["alt"] <= bas + .2 * gain)
    marge = (pts[k2]["actif"] - pts[k1]["actif"]) / 3  # pauses exclues
    zone = range(i, j + 1)
    return (pts[min(zone, key=lambda k: abs(pts[k]["actif"] - (pts[k1]["actif"] - marge)))],
            pts[min(zone, key=lambda k: abs(pts[k]["actif"] - (pts[k2]["actif"] + marge)))])


def mesurer(a, p, q):
    """Mesures d'un effort entre deux points, None s'il est trop court. fc_1min : FC une minute après la fin."""
    pts = a["points"]
    dist, dp, temps = q["dist"] - p["dist"], q["alt"] - p["alt"], q["actif"] - p["actif"]
    if dist < 20 or temps <= 0:
        return None
    fcs = [x["fc"] for x in tranche(pts, p["s"], q["s"] + 15) if x["fc"] is not None]  # la FC culmine après l'effort
    apres = [x["fc"] for x in tranche(pts, q["s"] + 55, q["s"] + 65) if x["fc"] is not None]
    mx, fc1 = max(fcs) if fcs else None, statistics.fmean(apres) if apres else None
    w = [x["puis"] for x in tranche(pts, p["s"], q["s"]) if x["puis"]]
    return {"s0": p["s"], "s1": q["s"], "puis": statistics.fmean(w) if w else None, "km": p["dist"] / 1000, "duree": temps, "dist": dist, "dplus": dp, "pente": 100 * dp / dist,
            "vam": 3600 * dp / temps, "vitesse": 3.6 * dist / temps, "fc_debut": p["fc"], "fc_max": mx, "fc_1min": fc1,
            "recup": mx - fc1 if mx and fc1 else None}


def bilan_montees(a):
    """Toutes les montées de la sortie, sans connaître la séance."""
    return [m for m in (mesurer(a, *bornes(a["points"], i, j)) for i, j in montees_brutes(a)) if m]


def temps_fc(a):
    """Secondes par tranche de 10 bpm."""
    res = {}
    for p, q in zip(a["points"], a["points"][1:]):
        if q["fc"] is not None:
            k = int(q["fc"] // 10 * 10)
            res[k] = res.get(k, 0) + q["actif"] - p["actif"]
    return res


def bilan(a):
    nettoyer(a)
    pts, tours = a["points"], bilan_tours(a)
    b = {"date": a["debut"].astimezone(FUSEAU), "tours": tours, "montees": bilan_montees(a), "temps_fc": temps_fc(a)}
    b["duree"] = a["duree"] or sum(t["duree"] for t in tours) or pts[-1]["actif"]
    b["dist"] = a["dist"] or sum(t["dist"] or 0 for t in tours) or pts[-1]["dist"] - pts[0]["dist"]
    b["dplus"] = a["dplus"] if a["dplus"] is not None else denivele(pts) if a["a_alt"] else None
    b["dplus_montre"] = a["dplus"] is not None
    b["fc"] = a["fc"] or moyenne_fc(pts)
    b["facteur"] = facteur_pente(pts) if a["a_alt"] and a["a_dist"] else None
    if b["duree"] > pts[-1]["actif"] * 1.05 + 60:
        print(f"Attention : durée annoncée {duree(b['duree'])}, mais {duree(pts[-1]['actif'])} de points en mouvement. "
              "Les pauses sont peut-être comptées dans la durée et l'allure.", file=sys.stderr)
    for cle, nom in (("a_dist", "de distance"), ("a_alt", "d'altitude")):
        if not a[cle]:
            print(f"Attention : pas {nom} dans la trace, ni VAP ni montées.", file=sys.stderr)
    return b


# ------------------------------------------------------------------ textes
def tableau(entete, lignes):
    return "\n".join(["| " + " | ".join(entete) + " |", "|" + "---:|" * len(entete)] + ["| " + " | ".join(l) + " |" for l in lignes])


def texte_tours(b):
    """Contenu de la section Tours de la fiche."""
    genres = len({t["genre"] for t in b["tours"]}) > 1  # un genre unique n'apprend rien
    vap = lambda x: allure(x["duree"], x["dist"] * x["facteur"]) if x["dist"] and x["facteur"] else ""
    o = [("VAP estimée (formule proche de Strava, environ 20 s/km d'écart moyen sur un tour). " if b["facteur"] else "")
         + "Alt. : dénivelé net du tour.", "",
         tableau(["Tour", "Distance", "Temps", "Allure", "VAP", "Alt.", "FC"] + (["Genre"] if genres else []),
                 [[str(t["n"]), nb(t["dist"] / 1000, 2) + " km" if t["dist"] is not None else "", mmss(t["duree"]), allure(t["duree"], t["dist"]), vap(t),
                   nb(t["alt"]) + " m" if t["alt"] is not None else "", nb(t["fc"])] + ([t["genre"]] if genres else []) for t in b["tours"]])]
    if b.get("intervalles"):
        o += ["", intervalles.texte(b["intervalles"])]
    elif b["montees"]:
        o += ["", f"### Montées ({SEUIL_MONTEE} m de D+ ou plus)", "",
              "Détectées sur l'altitude, début et fin à quelques secondes près. Récup. : baisse de la FC une minute après le sommet.", "",
              tableau(["N°", "Km", "Temps", "Distance", "D+", "Pente", "Allure", "FC max", "Récup."],
                      [[str(i), nb(m["km"], 1), mmss(m["duree"]), nb(m["dist"]) + " m", nb(m["dplus"]) + " m", nb(m["pente"], 1) + " %",
                        allure(m["duree"], m["dist"]), nb(m["fc_max"]), nb(m["recup"])] for i, m in enumerate(b["montees"], 1)])]
    if b["temps_fc"]:
        total = sum(b["temps_fc"].values()) or 1
        o += ["", "### Temps par tranche de FC", "",
              tableau(["FC", "Temps", "Part"], [[f"{k} à {k + 9}", mmss(v), nb(100 * v / total) + " %"] for k, v in sorted(b["temps_fc"].items()) if v >= 1])]
    return "\n".join(o)


def champs(b, seance, nom, genre):
    """En-tête de la fiche, dans l'ordre du template."""
    valeurs = {
        "date": b["date"].date().isoformat(), "nom": nom, "type": genre, "seance": seance,
        "distance_km": nb(b["dist"] / 1000, 2), "duree": duree(b["duree"]), "allure": allure(b["duree"], b["dist"]),
        "vap": allure(b["duree"], b["dist"] * b["facteur"]) if b["facteur"] else "", "dplus_m": nb(b["dplus"]), "fc_moy": nb(b["fc"]),
        "fc_max_tour": nb(max((t["fc"] for t in b["tours"] if t["fc"]), default=None)), "terrain": ""}
    modele, _, _ = donnees.lire(os.path.join(donnees.DATA, donnees.ATH, "_template", "realise", "AAAA-MM-JJ", "fiche.md"))
    return {k: valeurs.get(k, "") for k in modele}


def texte_fiche(c, b):
    source = "D+ donné par la montre." if b["dplus_montre"] else "D+ calculé sur l'altitude lissée." if b["dplus"] is not None else "Pas d'altitude dans la trace."
    return ("---\n" + "".join(f"{k}: {v}".rstrip() + "\n" for k, v in c.items()) + "---\n\n## À retenir\n\nÀ compléter.\n\n"
            f"## Analyse\n\nÀ compléter. {source}\n\n## Tours\n\n" + texte_tours(b) + "\n")


# ------------------------------------------------------------------ fichiers
def ouvrir(chemin, ext):
    """Octets du fichier, sorti si besoin de son .gz ou de son .zip."""
    with open(chemin, "rb") as f:
        o = f.read()
    if o[:2] == b"\x1f\x8b":
        return gzip.decompress(o)
    if o[:4] == b"PK\x03\x04":
        with zipfile.ZipFile(io.BytesIO(o)) as z:
            noms = [n for n in z.namelist() if n.lower().endswith(ext) and not os.path.basename(n).startswith("._")]
            if len(noms) != 1:
                raise ValueError(f"le zip contient {len(noms)} fichier(s) {ext}, il en faut un seul")
            return z.read(noms[0])
    return o


def athletes():
    return sorted(os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(donnees.DATA, donnees.ATH, "*", "fiche.md"))
                  if "_template" not in f)


def seance_prevue(athlete, date):
    """ID prévu à cette date dans planning.md, vide si aucun."""
    f = os.path.join(donnees.DATA, donnees.ATH, athlete, "planning.md")
    corps = donnees.lire(f)[2] if os.path.exists(f) else ""
    m = re.search(rf"^\| {date} \| (\S+) \|$", corps, re.M)
    return m.group(1) if m else ""


def classer(chemin, octets, ext, dossier):
    """Range le fichier dans le dossier de la sortie sous le nom trace.<ext>, sans jamais écraser une autre trace."""
    cible = os.path.join(dossier, "trace" + ext)
    for autre in {".fit", ".tcx"} - {ext}:
        if os.path.exists(os.path.join(dossier, "trace" + autre)):
            raise ValueError(f"trace{autre} existe déjà à cette date : même sortie dans un autre format, ou deuxième sortie du jour (non géré)")
    if os.path.exists(cible):
        with open(cible, "rb") as f:
            if f.read() != octets:
                raise ValueError(f"une autre trace existe déjà : {os.path.relpath(cible, donnees.DATA)}")
    else:
        os.makedirs(dossier, exist_ok=True)
        with open(cible, "wb") as f:
            f.write(octets)
    if os.path.realpath(os.path.dirname(chemin)) == os.path.realpath(dossier) and not os.path.samefile(chemin, cible):
        with open(chemin, "rb") as f:
            zippe = f.read(4) == b"PK\x03\x04"
        if not zippe:  # un zip peut contenir autre chose : on le laisse
            os.remove(chemin)  # son contenu est maintenant dans trace.<ext>
    return cible


def main(lire, ext, doc):
    p = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("fichier")
    p.add_argument("--athlete", help="id de l'athlète (inutile s'il n'y en a qu'un)")
    p.add_argument("--seance", help="ID de la séance (par défaut : celle du planning à cette date)")
    p.add_argument("--intervalles", help="structure à chercher, ex. « 10 x 45 s côte » (par défaut : celle de la séance)")
    p.add_argument("--nom", help="nom de la sortie (par défaut : celui de la séance)")
    p.add_argument("--type", choices=TYPES, help="par défaut : celui de la séance")
    p.add_argument("--lecture-seule", action="store_true", help="affiche le bilan sans rien écrire")
    o = p.parse_args()
    try:
        octets = ouvrir(o.fichier, ext)
        a = lire(octets)
        b = bilan(a)
        date = b["date"].date().isoformat()
        liste = athletes()
        athlete = o.athlete or (liste[0] if len(liste) == 1 else None)
        if athlete not in liste:
            raise ValueError(f"préciser --athlete parmi : {', '.join(liste)}")
        seance = o.seance if o.seance is not None else seance_prevue(athlete, date)
        prevue = {}
        if seance:
            f = os.path.join(donnees.DATA, donnees.CAT, "seances", seance + ".md")
            if not os.path.exists(f):
                raise ValueError(f"séance inconnue du catalogue : {seance}")
            prevue = donnees.lire(f)[0]
        ef = re.search(r"\d+", donnees.lire(os.path.join(donnees.DATA, donnees.ATH, athlete, "fiche.md"))[0].get("fc_ef", ""))
        b["intervalles"] = intervalles.analyser(a, o.intervalles if o.intervalles is not None else prevue.get("intervalles"),
                                                int(ef.group()) if ef else None)
        c = champs(b, seance, (o.nom or "").replace("|", ",") or prevue.get("nom", "Sortie du " + date), o.type or PREFIXES.get(seance.split("-")[0], ""))
        texte = texte_fiche(c, b)
        print(texte)
        if o.lecture_seule:
            return 0
        dossier = os.path.join(donnees.DATA, donnees.ATH, athlete, "realise", date)
        cible = classer(o.fichier, octets, ext, dossier)
        print("Trace classée :", os.path.relpath(cible, donnees.DATA))
        fiche = os.path.join(dossier, "fiche.md")
        if os.path.exists(fiche):
            print("fiche.md existe déjà : non modifiée, reprendre les chiffres ci-dessus si besoin.")
        else:
            with open(fiche, "w", encoding="utf-8") as f:
                f.write(texte)
            print("Fiche créée :", os.path.relpath(fiche, donnees.DATA))
        import page_calendrier
        print("Calendrier à jour :", page_calendrier.creer(athlete))
        print(f"Page d'analyse, une fois la fiche complétée : python3 scripts/page_seance.py {date} --athlete {athlete}")
    except (ValueError, OSError, EOFError, zipfile.BadZipFile, zlib.error, IndexError) as e:
        print("Erreur :", e or type(e).__name__, file=sys.stderr)
        return 1
    err = donnees.main()
    print("\n".join(err) or "OK : data/INDEX.md à jour")
    return int(bool(err))
