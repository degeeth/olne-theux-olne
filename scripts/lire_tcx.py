# -*- coding: utf-8 -*-
"""Lit un fichier TCX (Garmin Connect, Strava...) et classe la sortie dans data/.

Usage : python3 scripts/lire_tcx.py fichier.tcx [options]   (options : voir activite.py ou --help)
Accepte aussi un .tcx.gz ou un .zip. Aucune dépendance.
"""
import datetime as dt, math, sys
import xml.etree.ElementTree as ET
import activite


def _date(s):
    d = dt.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def _nombre(e, chemin):
    x = e.findtext(chemin)
    return float(x) if x and x.strip() else None


def _distances_gps(points, positions):
    """Sans distance dans le fichier : distance cumulée entre les positions GPS."""
    total, avant = 0.0, None
    for p, (lat, lon) in zip(points, positions):
        if lat is None or lon is None:
            continue
        if avant:
            total += 6371000 * math.hypot(math.radians(lat - avant[0]), math.radians(lon - avant[1]) * math.cos(math.radians(lat)))
        avant, p["dist"] = (lat, lon), total


def lire(octets):
    """Octets d'un TCX -> activité au format commun (voir activite.py)."""
    try:
        racine = ET.fromstring(octets.strip())  # certains exports commencent par des espaces
    except ET.ParseError as e:
        raise ValueError(f"fichier TCX illisible ({e})")
    activites = racine.findall("{*}Activities/{*}Activity")
    if len(activites) != 1:
        raise ValueError(f"{len(activites)} activité(s) dans le fichier, il en faut une seule")
    points, positions, tours, pauses = [], [], [], []
    for lap in activites[0].findall("{*}Lap"):
        repos = (lap.findtext("{*}Intensity") or "").strip() == "Resting"
        if not lap.get("StartTime"):
            raise ValueError("fichier TCX incomplet (tour sans heure de début)")
        tours.append({"debut": _date(lap.get("StartTime")), "duree": _nombre(lap, "{*}TotalTimeSeconds"),
                      "dist": _nombre(lap, "{*}DistanceMeters"), "fc": _nombre(lap, "{*}AverageHeartRateBpm/{*}Value"),
                      "genre": "récup" if repos else "",
                      "auto": (lap.findtext("{*}TriggerMethod") or "").strip() == "Distance"})
        fin = None
        for piste in lap.findall("{*}Track"):  # plusieurs Track dans un tour : pauses entre elles
            pts = [p for p in piste.findall("{*}Trackpoint") if p.findtext("{*}Time")]
            if pts and fin:
                pauses.append((fin, _date(pts[0].findtext("{*}Time"))))
            for p in pts:
                fin = _date(p.findtext("{*}Time"))
                cad = _nombre(p, "{*}Extensions/{*}TPX/{*}RunCadence")  # un seul pied
                positions.append((_nombre(p, "{*}Position/{*}LatitudeDegrees"), _nombre(p, "{*}Position/{*}LongitudeDegrees")))
                points.append({"t": _date(p.findtext("{*}Time")), "dist": _nombre(p, "{*}DistanceMeters"),
                               "alt": _nombre(p, "{*}AltitudeMeters"), "fc": _nombre(p, "{*}HeartRateBpm/{*}Value"),
                               "lat": positions[-1][0], "lon": positions[-1][1], "vit": _nombre(p, "{*}Extensions/{*}TPX/{*}Speed"),
                               "cad": 2 * cad if cad is not None else None, "puis": _nombre(p, "{*}Extensions/{*}TPX/{*}Watts")})
    if all(p["dist"] is None for p in points):
        _distances_gps(points, positions)
    return {"points": points, "tours": tours, "pauses": pauses, "duree": None, "dist": None, "fc": None, "dplus": None}


if __name__ == "__main__":
    sys.exit(activite.main(lire, ".tcx", __doc__))
