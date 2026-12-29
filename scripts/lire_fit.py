# -*- coding: utf-8 -*-
"""Lit un fichier FIT (montre Garmin, Coros, Suunto...) et classe la sortie dans data/.

Usage : python3 scripts/lire_fit.py fichier.fit [options]   (options : voir activite.py ou --help)
Accepte aussi un .fit.gz ou le .zip de « Exporter l'original » de Garmin Connect. Aucune dépendance.
"""
import datetime as dt, struct, sys
import activite

EPOQUE = dt.datetime(1989, 12, 31, tzinfo=dt.timezone.utc)
# type de base FIT (5 bits bas) : (format struct, taille, valeur « absent »)
BASES = {0: ("B", 1, 0xFF), 1: ("b", 1, 0x7F), 2: ("B", 1, 0xFF), 3: ("h", 2, 0x7FFF), 4: ("H", 2, 0xFFFF),
         5: ("i", 4, 0x7FFFFFFF), 6: ("I", 4, 0xFFFFFFFF), 8: ("f", 4, None), 9: ("d", 8, None),
         10: ("B", 1, 0), 11: ("H", 2, 0), 12: ("I", 4, 0), 13: ("B", 1, 0xFF),
         14: ("q", 8, 0x7FFFFFFFFFFFFFFF), 15: ("Q", 8, 0xFFFFFFFFFFFFFFFF), 16: ("Q", 8, 0)}
SESSION, TOUR, POINT, EVENEMENT = 18, 19, 20, 21
INTENSITE = {0: "effort", 1: "récup", 2: "échauffement", 3: "retour au calme", 4: "récup", 5: "effort"}
CRC = [0x0000, 0xCC01, 0xD801, 0x1400, 0xF001, 0x3C00, 0x2800, 0xE401,
       0xA001, 0x6C00, 0x7800, 0xB401, 0x5000, 0x9C01, 0x8801, 0x4400]


def crc16(octets):
    c = 0
    for o in octets:
        c = (c >> 4) ^ CRC[c & 15] ^ CRC[o & 15]
        c = (c >> 4) ^ CRC[c & 15] ^ CRC[o >> 4]
    return c


def valeur(brut, base, boutisme):
    """Première valeur valide d'un champ, None si absente (les champs utiles ici sont simples)."""
    if base & 31 not in BASES:
        return None  # texte ou type inconnu
    f, taille, absent = BASES[base & 31]
    if len(brut) < taille:
        return None
    v = struct.unpack(boutisme + f, brut[:taille])[0]
    return None if v == absent or v != v else v


def messages(o):
    """Parcourt le fichier (éventuellement plusieurs FIT à la suite) : (numéro du message, {champ: valeur})."""
    debut = 0
    while debut < len(o):
        if len(o) - debut < 14 or o[debut + 8:debut + 12] != b".FIT":
            if debut:
                return  # octets de bourrage après un FIT complet
            raise ValueError("ce n'est pas un fichier FIT")
        entete, taille = o[debut], struct.unpack("<I", o[debut + 4:debut + 8])[0]
        i, fin = debut + entete, debut + entete + taille
        if fin + 2 > len(o):
            raise ValueError("fichier FIT tronqué")
        if crc16(o[debut:fin]) != struct.unpack("<H", o[fin:fin + 2])[0]:
            raise ValueError("fichier FIT abîmé (somme de contrôle incorrecte)")
        defs, horo = {}, None
        while i < fin:
            h = o[i]; i += 1
            if h & 0x80:  # en-tête à horodatage compressé
                local, delta = (h >> 5) & 3, h & 31
                if horo is not None:
                    horo += (delta - horo) & 31
            else:
                local, delta = h & 15, None
                if h & 0x40:  # définition
                    b = ">" if o[i + 1] else "<"
                    num, n = struct.unpack(b + "HB", o[i + 2:i + 5]); i += 5
                    champs = [tuple(o[i + 3 * k:i + 3 * k + 3]) for k in range(n)]; i += 3 * n
                    extra = 0
                    if h & 0x20:  # champs développeur : ignorés, mais leur taille compte
                        nd = o[i]; i += 1
                        extra = sum(o[i + 3 * k + 1] for k in range(nd)); i += 3 * nd
                    defs[local] = (b, num, champs, extra)
                    continue
            if local not in defs:
                raise ValueError("fichier FIT incohérent (données sans définition)")
            b, num, champs, extra = defs[local]
            d = {}
            for c, t, base in champs:
                d[c] = valeur(o[i:i + t], base, b); i += t
            i += extra
            if d.get(253) is not None:
                horo = d[253]
            elif delta is not None:
                d[253] = horo
            yield num, d
        debut = fin + 2


def _date(s):
    return None if s is None else EPOQUE + dt.timedelta(seconds=s)


def _ech(v, echelle, decalage=0):
    return None if v is None else v / echelle - decalage


def lire(octets):
    """Octets d'un FIT -> activité au format commun (voir activite.py)."""
    points, tours, sessions, pauses, arret = [], [], [], [], None
    for num, d in messages(octets):
        if num == POINT and d.get(253) is not None:
            alt = d.get(78) if d.get(78) is not None else d.get(2)
            points.append({"t": _date(d[253]), "dist": _ech(d.get(5), 100), "alt": _ech(alt, 5, 500), "fc": d.get(3),
                           "lat": _ech(d.get(0), 2 ** 31 / 180), "lon": _ech(d.get(1), 2 ** 31 / 180),
                           "vit": _ech(d.get(73) if d.get(73) is not None else d.get(6), 1000),
                           "cad": None if d.get(4) is None else 2 * (d[4] + (d.get(53) or 0) / 128),  # la montre compte un pied
                           "puis": d.get(7), "pas": _ech(d.get(85), 10000), "contact": _ech(d.get(41), 10), "osc": _ech(d.get(39), 100)})
        elif num == EVENEMENT and d.get(0) == 0 and d.get(253) is not None:  # chronomètre
            if d.get(1) == 0 and arret:
                pauses.append((arret, _date(d[253]))); arret = None
            elif d.get(1) in (1, 4, 8, 9):
                arret = arret or _date(d[253])
        elif num == TOUR:
            tours.append({"debut": _date(d.get(2)), "duree": _ech(d.get(8) or d.get(7), 1000), "dist": _ech(d.get(9), 100),
                          "fc": d.get(15), "genre": INTENSITE.get(d.get(23), ""), "auto": d.get(24) == 2})  # 2 : tour automatique à la distance
        elif num == SESSION:
            sessions.append({"debut": _date(d.get(2)), "duree": _ech(d.get(8) or d.get(7), 1000), "dist": _ech(d.get(9), 100),
                             "fc": d.get(16), "dplus": d.get(22), "sport": d.get(5)})
    if len(sessions) > 1:
        raise ValueError(f"{len(sessions)} activités dans le même fichier : exporter chaque sortie séparément")
    s = sessions[0] if sessions else {}
    if s.get("sport") not in (None, 0, 1, 11, 17):  # générique, course, marche, randonnée
        print("Attention : la montre n'a pas enregistré cette activité comme de la course à pied.", file=sys.stderr)
    return {"points": points, "tours": tours, "pauses": pauses, "duree": s.get("duree"), "dist": s.get("dist"), "fc": s.get("fc"), "dplus": s.get("dplus")}


if __name__ == "__main__":
    sys.exit(activite.main(lire, ".fit", __doc__))
