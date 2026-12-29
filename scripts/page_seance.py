# -*- coding: utf-8 -*-
"""Page HTML d'analyse d'une sortie réalisée (graphiques, carte, répétitions, analyse).

Usage : python3 scripts/page_seance.py AAAA-MM-JJ [--athlete id] [--intervalles "10 x 45 s côte"] [--sans-carte]

Lit data/athletes/<id>/realise/AAAA-MM-JJ/ (trace.fit ou trace.tcx, et fiche.md), remplit le modèle générique
scripts/modele/seance.html et écrit analyse.html dans ce même dossier. Un seul fichier, qui s'ouvre d'un double-clic.
La page contient des données personnelles : elle reste dans data/, jamais publiée.
À relancer après toute modification de fiche.md.

Fond de carte : tuiles OpenStreetMap téléchargées à la création de la page, gardées dans data/.cache/osm et intégrées au
HTML. Le serveur ne voit que les tuiles demandées (la zone), jamais le tracé. Sans réseau, la page se fait sans fond.
"""
import argparse, base64, json, math, os, re, statistics, sys, time, urllib.request
import activite as A, donnees, intervalles, lire_fit, lire_tcx, page_calendrier, prevu

MODELE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "modele", "seance.html")
LECTEURS = {".fit": lire_fit.lire, ".tcx": lire_tcx.lire}
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
# mesure : décimales gardées dans la page
SERIES = {"alt": 1, "fc": 0, "vit": 2, "puis": 0, "cad": 0, "lat": 6, "lon": 6}


OSM = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
CACHE = os.path.join(donnees.DATA, ".cache", "osm")
MAX_COULOIR = 60
MAX_TUILES = 30  # par niveau : usage léger, comme le demande OpenStreetMap


def _tuile(z, x, y):
    """Octets d'une tuile, du cache si elle a moins de 30 jours."""
    f = os.path.join(CACHE, f"{z}-{x}-{y}.png")
    if os.path.exists(f) and time.time() - os.path.getmtime(f) < 30 * 86400:
        with open(f, "rb") as h:
            return h.read()
    r = urllib.request.Request(OSM.format(z=z, x=x, y=y), headers={"User-Agent": "page-seance/1.0 (script personnel, tuiles en cache)"})
    with urllib.request.urlopen(r, timeout=10) as h:
        o = h.read()
    if o[:4] != b"\x89PNG":
        raise OSError("réponse inattendue du serveur de tuiles")
    os.makedirs(CACHE, exist_ok=True)
    with open(f, "wb") as h:
        h.write(o)
    return o


def fond(pts, zmax):
    """Tuiles couvrant un carré autour des points, au niveau le plus fin qui reste sous MAX_TUILES."""
    la, lo = [p["lat"] for p in pts], [p["lon"] for p in pts]
    fx = lambda lon, z: (lon + 180) / 360 * 2 ** z
    fy = lambda lat, z: (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * 2 ** z
    for z in range(zmax, 9, -1):
        cx, cy = (fx(min(lo), z) + fx(max(lo), z)) / 2, (fy(min(la), z) + fy(max(la), z)) / 2
        c = max(fx(max(lo), z) - fx(min(lo), z), fy(min(la), z) - fy(max(la), z)) * .65  # demi-côté, avec une marge
        xs, ys = range(int(cx - c), int(cx + c) + 1), range(int(cy - c), int(cy + c) + 1)
        if len(xs) * len(ys) <= MAX_TUILES:
            return [_case(z, x, y) for x in xs for y in ys]
    return []


def _case(z, x, y):
    lat = lambda y: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / 2 ** z))))
    return {"z": z, "o": x / 2 ** z * 360 - 180, "e": (x + 1) / 2 ** z * 360 - 180, "n": lat(y), "s": lat(y + 1),
            "img": "data:image/png;base64," + base64.b64encode(_tuile(z, x, y)).decode()}


def couloir(pts, zmin, zmax=17):
    """Tuiles plus fines le long du tracé (40 m de part et d'autre), pour agrandir la carte sans flou."""
    for z in range(zmax, zmin, -1):
        cases = set()
        for p in pts:
            m = 40 / (40075017 * math.cos(math.radians(p["lat"])) / 2 ** z)  # 40 m en fraction de tuile
            x, y = (p["lon"] + 180) / 360 * 2 ** z, (1 - math.asinh(math.tan(math.radians(p["lat"]))) / math.pi) / 2 * 2 ** z
            cases |= {(int(x + i), int(y + j)) for i in (-m, m) for j in (-m, m)}
        if len(cases) <= MAX_COULOIR:
            return [_case(z, x, y) for x, y in sorted(cases)]
    return []


def cartes(pts, reps):
    """Un fond pour toute la sortie, un plus fin le long du tracé, un plus fin encore pour la zone des répétitions."""
    ok = [p for p in pts if p["lat"] is not None and p["lon"] is not None]
    zone = [p for p in ok if any(r["s0"] <= p["s"] <= r["s1"] for r in reps)]
    if not ok:
        return []
    try:
        t = fond(ok, 16)
        if t:
            t += couloir(ok, t[0]["z"])
        return t + [x for x in (fond(zone, 18) if zone else []) if x["z"] > t[0]["z"]]
    except OSError as e:
        print("Attention : page sans fond de carte,", e, file=sys.stderr)
        return []


def section(corps, titre):
    """Points d'une section de la fiche : une entrée par ligne."""
    m = re.search(rf"^## {re.escape(titre)}\n(.*?)(?=^## |\Z)", corps, re.S | re.M)
    return [re.sub(r"^- ", "", l.strip()) for l in (m.group(1) if m else "").splitlines() if l.strip()]


def moyennes(pts):
    """Moyennes sur un tronçon, hors arrêts, pondérées par le temps."""
    res, total = {}, pts[-1]["actif"] - pts[0]["actif"] if len(pts) > 1 else 0
    for k in ("fc", "cad", "puis", "pas", "contact", "osc"):
        n = d = 0.0
        for p, q in zip(pts, pts[1:]):
            x = q["actif"] - p["actif"]
            if q[k] and x > 0:  # 0 = pas de mesure (marche ou arrêt)
                n += q[k] * x; d += x
        res[k] = round(n / d, 2) if d else None
    res["duree"] = total
    res["dist"] = pts[-1]["dist"] - pts[0]["dist"] if len(pts) > 1 else 0
    res["vit"] = round(res["dist"] / total, 3) if total else None
    return res


def cumul(liste):
    """Moyenne de plusieurs tronçons, pondérée par leur durée."""
    total = sum(m["duree"] for m in liste)
    res = {"duree": total, "dist": sum(m["dist"] for m in liste)}
    for k in ("fc", "cad", "puis", "pas", "contact", "osc"):
        l = [(m[k], m["duree"]) for m in liste if m[k]]
        res[k] = round(sum(v * d for v, d in l) / sum(d for _, d in l), 2) if l else None
    res["vit"] = round(res["dist"] / total, 3) if total else None
    return res


def donnees_page(athlete, date, texte_intervalles=None, carte=True):
    dossier = os.path.join(donnees.DATA, donnees.ATH, athlete, "realise", date)
    ext = next((x for x in LECTEURS if os.path.exists(os.path.join(dossier, "trace" + x))), None)
    if not ext:
        raise ValueError(f"pas de trace.fit ni trace.tcx pour {athlete} le {date} (un GPX sans heures ne suffit pas)")
    champs, _, corps = donnees.lire(os.path.join(dossier, "fiche.md"))
    a = LECTEURS[ext](A.ouvrir(os.path.join(dossier, "trace" + ext), ext))
    b = A.bilan(a)
    prevue, corps_prevue = {}, ""
    if champs.get("seance"):
        prevue, _, corps_prevue = donnees.lire(os.path.join(donnees.DATA, donnees.CAT, "seances", champs["seance"] + ".md"))
    profil = donnees.lire(os.path.join(donnees.DATA, donnees.ATH, athlete, "fiche.md"))[0]
    ef = re.search(r"\d+", profil.get("fc_ef", ""))
    ef = int(ef.group()) if ef else None
    st = intervalles.analyser(a, texte_intervalles if texte_intervalles is not None else prevue.get("intervalles"), ef)
    pts, reps = a["points"], []
    for r in (st["reps"] if st else []):
        m = moyennes(A.tranche(pts, r["s0"], r["s1"]))
        reps.append({k: round(v, 2) if isinstance(v, float) else v for k, v in r.items()} | {k: m[k] for k in ("cad", "puis", "pas", "contact", "osc")})
    # tronçons comparés : échauffement, efforts, repos, retour au calme (ou toute la sortie)
    blocs = [("Sortie complète", [moyennes(pts)])]
    if reps:
        ef_, rp = [A.tranche(pts, r["s0"], r["s1"]) for r in reps], [A.tranche(pts, r["s1"], s["s0"]) for r, s in zip(reps, reps[1:])]
        blocs = [("Échauffement", [moyennes(A.tranche(pts, 0, reps[0]["s0"]))]), ("Répétitions", [moyennes(x) for x in ef_]),
                 ("Repos entre les répétitions", [moyennes(x) for x in rp]), ("Retour au calme", [moyennes(A.tranche(pts, reps[-1]["s1"], pts[-1]["s"]))])]
    d = b["date"]
    kpis = [("Durée", A.duree(b["duree"]), "hors arrêts"), ("Distance", A.nb(b["dist"] / 1000, 2) + " km", A.allure(b["duree"], b["dist"]) + " /km"),
            ("Dénivelé positif", A.nb(b["dplus"]) + " m" if b["dplus"] is not None else "", "donné par la montre" if b["dplus_montre"] else "calculé"),
            ("FC moyenne", A.nb(b["fc"]) + " bpm" if b["fc"] else "", f"max {max((p['fc'] for p in pts if p['fc']), default=0):.0f} bpm")]
    if reps:
        kpis.append(("Répétitions", f"{len(reps)} sur {st['n']}", "prévu : " + st["prevu"]))
        if len(reps) > 1:
            kpis.append(("Repos médian", A.mmss(statistics.median(r["repos"] for r in reps[:-1])), "entre deux répétitions"))
    presentes = {k: any(p[k] is not None for p in pts) for k in SERIES} | {"alt": a["a_alt"]}
    arrondi = lambda v, n: None if v is None else round(v, n) if n else round(v)
    contenu = " ".join(section(corps_prevue, "Contenu"))
    return {
        "titre": champs.get("nom", ""), "date": f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month - 1]} {d.year}", "heure": f"{d:%H:%M}",
        "type": champs.get("type", ""), "terrain": champs.get("terrain", ""), "consigne": contenu,
        "prevu": prevu.comparer(prevue, contenu, st, b, profil, ef) if prevue else [],
        "kpis": [k for k in kpis if k[1]], "retenir": section(corps, "À retenir"), "analyse": section(corps, "Analyse"),
        "tuiles": cartes(pts, reps) if carte else [], "ef": ef, "cote": bool(st and st["cote"]), "source": st["source"] if st else "",
        "s": [round(p["s"]) for p in pts], "d": [round(p["dist"], 1) for p in pts],
        "series": {k: [arrondi(p[k], n) for p in pts] for k, n in SERIES.items() if presentes[k]},
        "pauses": [[round(x), round(y)] for x, y in a["pauses_s"] if y - x >= 5], "reps": reps,
        "phases": [{k: round(v, 2) if isinstance(v, float) else v for k, v in p.items()} for p in (st["phases"] if st else [])],
        "blocs": [{"nom": n, **cumul(l)} for n, l in blocs if l and sum(m["duree"] for m in l)],
        "fc": [[k, round(v)] for k, v in sorted(b["temps_fc"].items()) if v >= 1],
        "tours": [{"n": t["n"], "dist": t["dist"], "duree": t["duree"], "vap": A.allure(t["duree"], t["dist"] * t["facteur"]) if t["dist"] and t["facteur"] else "",
                   "alt": arrondi(t["alt"], 0), "fc": arrondi(t["fc"], 0)} for t in b["tours"]],
    }, dossier


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("date", help="AAAA-MM-JJ")
    p.add_argument("--athlete", help="id de l'athlète (inutile s'il n'y en a qu'un)")
    p.add_argument("--intervalles", help="structure à chercher (par défaut : celle de la séance)")
    p.add_argument("--sans-carte", action="store_true", help="ne rien demander à OpenStreetMap")
    o = p.parse_args()
    try:
        liste = A.athletes()
        athlete = o.athlete or (liste[0] if len(liste) == 1 else None)
        if athlete not in liste:
            raise ValueError(f"préciser --athlete parmi : {', '.join(liste)}")
        d, dossier = donnees_page(athlete, o.date, o.intervalles, not o.sans_carte)
        with open(MODELE, encoding="utf-8") as f:
            modele = f.read()
        if modele.count("/*DONNEES*/null") != 1:
            raise ValueError("modèle seance.html sans emplacement /*DONNEES*/null")
        texte = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        cible = os.path.join(dossier, "analyse.html")
        with open(cible, "w", encoding="utf-8") as f:
            f.write(modele.replace("/*DONNEES*/null", texte))
        calendrier = page_calendrier.creer(athlete)
    except (ValueError, OSError) as e:
        print("Erreur :", e, file=sys.stderr)
        return 1
    print("Page créée :", cible)
    print("Calendrier à jour :", calendrier)
    return 0


if __name__ == "__main__":
    sys.exit(main())
