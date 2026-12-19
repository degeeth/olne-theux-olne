# -*- coding: utf-8 -*-
"""Rendu HTML du plan selon le design system Nutricairn."""
import datetime as dt, html, re, os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import plan as P

ICONDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")
ICON_OF = {"renfo": "dumbbell", "ef": "footprints", "qual": "zap", "xrun": "users",
           "long": "mountain", "course": "flag", "recup": "person-standing", "repos": "bed"}
LABEL = {"renfo": "Renfo", "ef": "Endurance", "qual": "Qualité", "xrun": "Entraînement XrunMove",
         "long": "Sortie longue", "course": "Course", "recup": "Récupération", "repos": "Repos"}

def icon(t, size=14):
    return svg(ICON_OF[t], size)

def svg(name, size=14):
    s = open(os.path.join(ICONDIR, name + ".svg")).read()
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r'\s+class="[^"]*"', "", s)
    s = s.replace('width="24"', f'width="{size}"').replace('height="24"', f'height="{size}"')
    s = s.replace("<svg", '<svg aria-hidden="true" class="ic"', 1)
    return re.sub(r"\s+", " ", s).strip()

def _h(x):
    """1h30 -> 1 h 30"""
    return re.sub(r"(\d)h(\d*)", lambda m: m.group(1) + " h" + (" " + m.group(2) if m.group(2) else ""), x)

def _court(a):
    """5 min 05 à 5 min 20 s/km sur le plat -> (5:05 à 5:20/km, None)"""
    al, fc = a, None
    al = re.sub(r"(\d+) min (\d+)", r"\1:\2", al.replace(" s/km", "/km").replace(" sur le plat", ""))
    return al, fc

DP_COURSE = {"Trail de Noël": "370 m", "Olne-Theux-Olne": "≈ 1 200 m"}

def fiche(d, t, ti, de):
    """Infos clés d'une séance pour la fenêtre de détail : titre, option, tuiles, étapes, texte."""
    opt = "(option)" in ti or de.startswith("Facultatif")
    titre = ti.replace(" (option)", "")
    txt = re.sub(r"^Facultatif : ", "", de)
    kv = []
    m = re.search(r"\b(\d+h\d*|\d+ min)\b", titre) if t in ("ef", "long") else None
    if not m and t in ("ef", "recup", "renfo"): m = re.search(r"(\d+ à )?\d+h?\d* min|\b\d+h\d*\b", txt)
    if m: kv.append(("clock", "Durée", _h(m.group(0))))
    m = re.search(r"(\d+(?:,\d+)?) km", titre) if t == "course" else re.search(r"(≈ )?\d+ km", txt) if t in ("ef", "long") else None
    if m: kv.append(("route", "Distance", m.group(0) if t != "course" else m.group(1) + " km"))
    m = re.search(r"(\d+ à )?\d+ m D\+", txt) if t in ("ef", "long") else None
    dp = m.group(0)[:-3] if m else next((v for k, v in DP_COURSE.items() if k in titre), None) if t == "course" else None
    if dp: kv.append(("trending-up", "D+", re.sub(r"\b(\d)(\d{3})\b", "\\1\u202f\\2", dp)))
    m = re.search(r"Résultat : .* en (\d+ h \d+)", txt)
    if m: kv.append(("clock", "Temps", m.group(1)))
    m = re.search(r"Objectif (\d+ h \d+)", txt)
    if m: kv.append(("clock", "Objectif", m.group(1)))
    m = re.search(r"(\d+ à )?\d+/10", txt)
    inten = m.group(0) if m else {"ef": "3 à 4/10", "long": "3 à 4/10", "recup": "Très léger", "xrun": "Fixée par le coach"}.get(t)
    if t == "course" and "à fond" in txt: inten = "À fond"
    if inten: kv.append(("gauge", "Intensité", inten))
    a = P.A_SEUIL if "au seuil" in txt else P.A_OBJ if "à allure objectif" in txt and t == "qual" else P.A_EF if t in ("ef", "long") else None
    if a: kv.append(("timer", "Allure (plat)", _court(a)[0]))
    if t in ("ef", "long"):
        # distance et D+ déjà dans les tuiles : ne pas les répéter dans le texte
        txt = re.sub(r"^(≈ )?\d+ km, (\d+ à )?\d+ m D\+\.\s*", "", txt)
        txt = re.sub(r"^(≈ )?\d+ km(, (\d+ à )?\d+ m D\+)?(, | (?=en ))", "", txt)
        txt = re.sub(r" \((≈ )?\d+ km, (\d+ à )?\d+ m D\+\)", "", txt)
        # durée en tête déjà dans les tuiles : « 45 min EF vallonné. » -> « En endurance fondamentale sur terrain vallonné. »
        if any(k[0] == "clock" for k in kv):
            txt = re.sub(r"^\d+h\d* |^\d+ min ", "", txt)
            txt = re.sub(r"^EF vallonné", "EF sur terrain vallonné", txt)
            txt = re.sub(r"^EF\b", "En endurance fondamentale", txt)
        txt = re.sub(r"^dont ", "inclure ", txt)
        txt = txt[:1].upper() + txt[1:]
    st = []
    if t == "qual" and " + " in txt:
        parts = [x.strip().rstrip(".") for x in txt.split(" + ")]
        noms = ["Échauffement", "Corps de séance", "Retour au calme"]
        st = [[noms[min(i, 2)] if len(parts) == 3 or i < 2 else "Corps de séance", x[0].upper() + x[1:]] for i, x in enumerate(parts)]
        txt = ""
    return {"t": t, "ti": titre, "o": opt, "j": P.flong(d), "lab": LABEL[t] if not titre.startswith(LABEL[t].split()[0]) else "",
            "kv": [[ic, l, v] for ic, l, v in kv], "st": st, "x": txt}

CSS = """
:root{--primary:#80B568;--on-primary:#183A12;--primary-line:#5A7F49;--primary-soft:#C6DEBB;--primary-wash:#EDF5EA;
--ink:#0F172A;--night:#1E293B;--night-hover:#334155;--text:#1F2937;--muted:#5B6B7F;--surface:#FFFFFF;--surface-soft:#F1F5F9;
--surface-alt:#CBD5E1;--border:#E2E8F0;--danger:#B91C1C;--race:#C62034;
--display:Montserrat,system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
--body:Inter,system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;--radius:6px;
--shadow-card:0 1px 11px 0 rgba(172,172,172,.5)}
*{box-sizing:border-box}
/* barre de défilement toujours réservée : même largeur de contenu sur chaque écran */
html{overflow-y:scroll;scrollbar-gutter:stable}
body{margin:0;font-family:var(--body);font-size:14px;line-height:1.5;color:var(--text);background:var(--surface-soft);font-variant-numeric:tabular-nums}
h1,h2,h3{font-family:var(--display);color:var(--ink);font-weight:700;margin:0}
.bar{background:var(--surface);min-height:64px;padding:10px 0;border-bottom:4px solid var(--primary);display:flex;align-items:center}
.bar .in{max-width:1440px;width:100%;margin:0 auto;padding:0 24px;display:flex;align-items:center;gap:16px}
.bar h1{font-size:18px;line-height:1.3;flex:none}.bar .sub{color:var(--muted);font-size:13px;margin-left:auto;text-align:right}
.layout{max-width:1440px;margin:0 auto;display:grid;grid-template-columns:280px minmax(0,1fr)}
.wrap{min-width:0;padding:24px}
.card{background:var(--surface);border-radius:var(--radius);box-shadow:var(--shadow-card);padding:16px 24px;margin-bottom:24px}
.card h2{font-size:12px;letter-spacing:.3px;margin-bottom:8px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:16px;margin-bottom:24px}
.kpi{background:var(--surface);border-radius:var(--radius);box-shadow:var(--shadow-card);padding:12px 16px}
.kpi .l{font-size:12px;font-weight:600;color:var(--muted)}.kpi b{display:block;font-family:var(--display);font-size:22px;color:var(--ink)}
.kpi .s{font-size:13px;color:var(--muted)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.card ul{margin:0;padding-left:18px}.card li{margin:4px 0}
table.t{border-collapse:collapse;width:100%}
table.t th{background:var(--night);color:var(--surface);text-align:left;font-weight:600;padding:6px 12px;font-size:13px}
table.t td{border-bottom:1px solid var(--border);padding:6px 12px}
.calnote{font-size:13px;color:var(--muted);margin:0 0 8px}.legend{display:flex;flex-wrap:wrap;gap:8px 16px;margin:0 0 16px}
.chip{display:inline-flex;align-items:center;gap:4px;font-size:12px;font-weight:600;color:var(--muted)}
.ic{flex:none;vertical-align:-2px}
/* menu : vertical à gauche sur ordinateur */
.side .cd{display:none}
.side{position:sticky;top:24px;align-self:start;margin:24px 0 24px 24px}
.tabs{display:flex;flex-direction:column;gap:8px}
.btn{font:500 14px/1.4 var(--body);padding:8px 16px;border-radius:var(--radius);cursor:pointer;background:var(--surface);color:var(--text);border:2px solid var(--primary);transition:background .15s ease-out}
.btn:hover{background:var(--primary-wash)}
.tabs .btn{display:flex;align-items:center;gap:8px;width:100%;text-align:left}
/* menu latéral ordinateur : panneau, entrées sans bordure, entrée active avec barre verte */
@media screen and (min-width:1025px){
 .tabs{padding:12px;gap:2px;background:var(--surface);border-radius:var(--radius);box-shadow:var(--shadow-card)}
 .tabs .btn{position:relative;border:0;background:transparent;color:var(--text);font-weight:500;padding:10px 12px;transition:background .15s ease-out,color .15s ease-out}
 .tabs .btn .ic{color:var(--muted);transition:color .15s ease-out}
 .tabs .btn:hover{background:var(--surface-soft);color:var(--ink)}.tabs .btn:hover .ic{color:var(--ink)}
 .tabs .btn.on,.tabs .btn.on:hover{background:var(--primary-wash);color:var(--ink);font-weight:600}
 .tabs .btn.on .ic{color:var(--primary-line)}
 .tabs .btn.on::before{content:"";position:absolute;left:0;top:8px;bottom:8px;width:4px;border-radius:var(--radius);background:var(--primary)}
 .tabs .btn:focus-visible{box-shadow:inset 0 0 0 2px var(--primary)}
 .side .cd{display:block;margin-top:16px;box-shadow:var(--shadow-card);background:var(--night);color:var(--surface);border-radius:var(--radius);border-bottom:4px solid var(--primary);padding:12px 14px}
 .side .cd .l{display:flex;align-items:center;gap:6px;font-size:12px;font-weight:600;color:var(--surface-alt)}
 .side .cd b{display:block;font-family:var(--display);font-size:28px;line-height:1.2;margin-top:4px}
 .side .cd .s{display:block;font-size:12px;color:var(--surface-alt)}
 /* accueil : barre PDF discrète, le compte à rebours est dans le menu */
 .hrow{display:flex;align-items:center;justify-content:space-between;gap:16px;margin:0 0 16px}.wrap .hrow h2.sec{margin:0}
 .wrap .hero{background:none;box-shadow:none;border:0;padding:0;margin:0;justify-content:flex-end}
 .wrap .hero>div:first-child{display:none}
 .wrap .hero .btn,.wrap .hero .btn.pdf,.wrap .hero .btn.prt{background:var(--surface);border:1px solid var(--border);color:var(--text);font-size:13px;font-weight:500;padding:6px 12px}
 .wrap .hero .btn .ic{color:var(--muted)}
 .wrap .hero .btn:hover,.wrap .hero .btn.pdf:hover,.wrap .hero .btn.prt:hover{background:var(--primary-wash);border-color:var(--primary)}
}
.btn.on{background:var(--primary);color:var(--on-primary);border-color:var(--primary)}
.btn.on:hover{background:var(--primary-line);border-color:var(--primary-line);color:var(--surface)}
.btn:focus-visible{outline:none;box-shadow:0 0 0 3px var(--primary)}
section h2.sec,.hrow h2.sec{font-size:22px;margin:0 0 16px}
/* calendrier */
.cal{width:100%;border-collapse:separate;border-spacing:4px;table-layout:fixed}
.cal th{font-size:12px;font-weight:600;color:var(--muted);text-align:left;padding:0 8px}
.cal th.wk{width:150px}
.cal td.wk{vertical-align:middle;padding:6px 8px;font-size:12px;color:var(--muted)}
.cal td.wk b{display:block;font-family:var(--display);color:var(--ink);font-size:13px}
.cell{vertical-align:top;background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:6px 8px;height:76px}
.cell .top{display:flex;align-items:center;gap:4px;white-space:nowrap;font-size:12px;color:var(--muted)}
.cell .top .ty{margin-left:auto;display:inline-flex;gap:4px;align-items:center;font-weight:600}
.cell .t{font-weight:600;color:var(--ink);line-height:1.3;margin-top:2px;font-size:13px}
.cell.repos{background:var(--surface-soft)}.cell.repos .t{color:var(--muted);font-weight:500}.cell.recup .t{color:var(--text);font-weight:500}
.cell.long{background:var(--primary-soft)}.cell.long .top{color:var(--on-primary)}
.cell.course{border:2px solid var(--race)}.cell.course .ty{color:var(--race)}
.cell.goal{background:var(--night);border:0;border-bottom:4px solid var(--primary)}
.cell.goal .t,.cell.goal .top,.cell.goal .top .ty{color:var(--surface)}
/* timeline */
.tl{display:grid;gap:16px}
.wkc{background:var(--surface);border-radius:var(--radius);box-shadow:var(--shadow-card);overflow:hidden}
.wkc .hd{background:var(--night);color:var(--surface);border-bottom:4px solid var(--primary);padding:10px 16px;display:flex;flex-wrap:wrap;gap:4px 16px;align-items:baseline}
.wkc .hd h3{color:var(--surface);font-size:16px}.wkc .hd .m{font-size:13px;color:var(--surface-alt)}
.wkc .ph{font-size:12px;font-weight:600;color:var(--on-primary);background:var(--primary);border-radius:9999px;padding:1px 10px}
.wkc .focus{padding:10px 16px 4px;color:var(--muted);font-size:13px}
.row{display:grid;grid-template-columns:130px 130px minmax(0,1fr);gap:12px;padding:8px 16px;border-top:1px solid var(--border)}
.row.head{padding:6px 16px;font-size:12px;font-weight:600;color:var(--muted);background:var(--surface)}
.row .when,.row .ty{align-self:center}.row .when{color:var(--muted);font-size:13px}.row .ty{display:inline-flex;gap:6px;align-items:center;font-size:12px;font-weight:600;color:var(--muted)}
.row .what b{display:block;color:var(--ink)}
.row.course .ty,.row.course .what b{color:var(--race)}
.row.long{background:var(--primary-wash)}
.row.repos{background:var(--surface-soft)}.hiderest .row.repos{display:none}
.opt{font-size:13px;color:var(--muted);display:inline-flex;gap:6px;align-items:center;margin-bottom:12px}
.opt input{accent-color:var(--primary)}
/* bandeau d'accueil : compte à rebours + PDF */
.hero{display:flex;align-items:center;flex-wrap:wrap;gap:16px 32px;background:var(--night);color:var(--surface);border-radius:var(--radius);border-bottom:4px solid var(--primary);padding:16px 24px;margin-bottom:24px;box-shadow:var(--shadow-card)}
.hero .l{display:flex;align-items:center;gap:6px;font-size:13px;font-weight:600;color:var(--surface-alt)}
.hero .n{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.hero b{font-family:var(--display);font-size:36px;line-height:1.15}
.hero .s{font-size:14px;color:var(--surface-alt)}
.hero>div:first-child{flex:1;min-width:220px}
.hero .acts{margin-left:auto;display:flex;gap:8px;flex-wrap:wrap}
.hero .btn{display:inline-flex;align-items:center;gap:8px;text-decoration:none}
.hero .btn.pdf{background:var(--primary);border-color:var(--primary);color:var(--on-primary);font-weight:600}
.hero .btn.pdf:hover{background:var(--primary-soft);border-color:var(--primary-soft)}
.hero .btn.prt{background:transparent;border-color:var(--night-hover);color:var(--surface)}
.hero .btn.prt:hover{background:var(--night-hover)}
/* compte à rebours : progression du plan et prochaine course */
.pg{display:block;height:6px;border-radius:var(--radius);background:var(--night-hover);margin:10px 0 6px;overflow:hidden}
.pg i{display:block;height:100%;width:0;background:var(--primary);border-radius:var(--radius)}
.nx{display:none;margin-top:10px;padding-top:10px;border-top:1px solid var(--night-hover);font-size:12px;color:var(--surface-alt)}
.cd .nx b,.hero .nx b{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-family:var(--body);font-size:14px;font-weight:600;color:var(--surface);margin:4px 0 0;line-height:1.3}
.nx .nh{display:flex;align-items:center;justify-content:space-between;gap:8px}
.nx .q{display:inline-block;flex:none;font-size:12px;font-weight:600;color:var(--on-primary);background:var(--primary);border-radius:var(--radius);padding:1px 8px}
/* détail d'une séance (clic dans le calendrier) et idées de parcours (sorties longues) */
.cell.clk{cursor:pointer;transition:box-shadow .15s ease-out}
.cell.clk:hover,.cell.clk:focus-visible{outline:none;box-shadow:0 0 0 2px var(--primary)}
.cell .top .ib{margin-left:auto;display:inline-flex;color:var(--primary-line)}
.cell.long .top .ib{color:var(--on-primary)}
.cell.clk:hover .ib{color:var(--on-primary)}
.row{position:relative}.row.long .what{padding-right:168px}
.idb{position:absolute;top:8px;right:16px;display:inline-flex;align-items:center;gap:6px;font:600 13px/1.4 var(--body);color:var(--on-primary);background:var(--surface);border:1px solid var(--primary);border-radius:var(--radius);padding:4px 10px;cursor:pointer}
.idb:hover{background:var(--primary-wash)}.idb .ic{color:var(--primary-line)}
dialog#seance{width:min(560px,calc(100vw - 32px));border:0;border-radius:var(--radius);padding:0;box-shadow:0 10px 40px rgba(15,23,42,.35);color:var(--text)}
dialog#seance::backdrop{background:rgba(15,23,42,.5)}
#seance .dh{display:flex;align-items:center;gap:12px;background:var(--night);color:var(--surface);border-bottom:4px solid var(--primary);padding:14px 16px}
#seance .dh>div{flex:1;min-width:0}
#seance .hi{flex:none;width:44px;height:44px;border-radius:var(--radius);background:var(--night-hover);color:var(--surface);display:flex;align-items:center;justify-content:center}
#seance.long .hi{background:var(--primary-soft);color:var(--on-primary)}#seance.course .hi{background:var(--surface);color:var(--race);box-shadow:inset 0 0 0 2px var(--race)}
#seance.course .dh{border-bottom-color:var(--race)}
#seance .dj{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;font-size:12px;font-weight:600;color:var(--surface-alt)}
#seance .bd{font-size:12px;font-weight:600;border-radius:var(--radius);padding:0 8px;line-height:20px}
#seance .bd.rel{background:var(--primary);color:var(--on-primary)}#seance .bd.opt{background:transparent;color:var(--surface);box-shadow:inset 0 0 0 1px var(--surface-alt)}
#seance h3{color:var(--surface);font-size:18px;line-height:1.3;margin-top:2px}
#seance .dx{align-self:flex-start;background:none;border:0;color:var(--surface);cursor:pointer;padding:4px;border-radius:var(--radius);line-height:0}#seance .dx:hover{background:var(--night-hover)}
#seance .db{max-height:calc(100vh - 220px);overflow:auto}
#seance .kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin:16px 16px 0}
#seance .kv>div{display:grid;grid-template-columns:auto minmax(0,1fr);column-gap:8px;align-items:center;background:var(--surface-soft);border-radius:var(--radius);padding:8px 10px}
#seance .kv .ic{grid-row:span 2;color:var(--primary-line)}
#seance .kv span{font-size:12px;color:var(--muted);line-height:1.3}#seance .kv b{font-size:14px;color:var(--ink);line-height:1.3}
#seance.course .kv .ic{color:var(--race)}
#seance .dd{margin:16px;font-size:14px}
#seance ol.st{list-style:none;margin:16px;padding:0;display:grid;gap:0}
#seance ol.st li{position:relative;padding:0 0 12px 24px;font-size:14px}
#seance ol.st li::before{content:"";position:absolute;left:4px;top:6px;width:8px;height:8px;border-radius:9999px;background:var(--primary)}
#seance ol.st li:not(:last-child)::after{content:"";position:absolute;left:7px;top:18px;bottom:0;width:2px;background:var(--border)}
#seance ol.st li b{display:block;font-size:12px;font-weight:600;color:var(--muted)}
#seance ol.st li.main::before{background:var(--night)}
#seance .ds{border-top:1px solid var(--border)}
#seance .dl{display:flex;align-items:center;gap:6px;margin:14px 16px 8px;font-size:13px;font-weight:600;color:var(--ink)}#seance .dl .ic{color:var(--primary-line)}
#seance .df{display:flex;justify-content:space-between;gap:8px;border-top:1px solid var(--border);padding:8px}
#seance .df button{display:inline-flex;align-items:center;gap:6px;background:none;border:0;border-radius:var(--radius);padding:6px 8px;font:500 13px/1.4 var(--body);color:var(--muted);cursor:pointer}
#seance .df button:hover{background:var(--primary-wash);color:var(--ink)}#seance .df button:focus-visible{outline:none;box-shadow:0 0 0 2px var(--primary)}
#seance .df button[hidden]{display:inline-flex;visibility:hidden}
#id-l{list-style:none;margin:0;padding:0 16px;display:grid;gap:8px}
#id-l li{border:1px solid var(--border);border-radius:var(--radius);padding:10px 12px}
#id-l li a{display:grid;grid-template-columns:12px minmax(0,1fr) auto;align-items:center;column-gap:8px;color:var(--ink);text-decoration:none;font-weight:600}
#id-l li a .dot{grid-column:1;grid-row:1}#id-l li a .pn{grid-column:2;grid-row:1}#id-l li a .pk{grid-column:2;grid-row:2}#id-l li a .ic{grid-column:3;grid-row:1 / span 2}
#id-l li a:hover .pn{text-decoration:underline}#id-l li a .ic{color:var(--muted)}
#seance .dot{width:12px;height:12px;border-radius:9999px;flex:none}
#seance .pk{font-weight:500;font-size:13px;color:var(--muted)}
#seance .pw{display:block;font-size:13px;margin-top:4px;padding-left:20px}
#seance .dc{margin:12px 16px 16px;font-size:13px;background:var(--primary-wash);border-left:4px solid var(--primary);border-radius:var(--radius);padding:8px 12px}
#seance .dc a{color:var(--on-primary);font-weight:600}
/* aujourd'hui : cartes de l'accueil et repères dans le calendrier et la timeline */
.jour{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px;margin-bottom:24px}
.jc{position:relative;background:var(--surface);border-radius:var(--radius);box-shadow:var(--shadow-card);padding:16px;border-left:4px solid var(--primary)}
.jc.repos,.jc.recup{border-left-color:var(--surface-alt)}.jc.course{border-left-color:var(--race)}
.jh{display:flex;flex-wrap:wrap;gap:4px 8px;align-items:baseline;font-size:13px;color:var(--muted)}
.jh .jl{font-family:var(--display);font-weight:700;color:var(--ink);font-size:14px}
.jb{display:flex;gap:12px;align-items:center;margin-top:10px}
.jb .ji{flex:none;width:40px;height:40px;border-radius:var(--radius);background:var(--surface-soft);color:var(--ink);display:flex;align-items:center;justify-content:center}
.jc.long .ji{background:var(--primary-soft);color:var(--on-primary)}.jc.course .ji{background:var(--surface);color:var(--race);border:2px solid var(--race)}
.jb b{display:block;font-family:var(--display);font-size:17px;color:var(--ink);line-height:1.3}.jb .jt{font-size:12px;font-weight:600;color:var(--muted)}
.jc p{margin:10px 0 0;font-size:14px}
.jc .idb{top:12px;right:12px}
.cell.today{outline:3px solid var(--primary);outline-offset:1px}.cell.today .top{color:var(--ink);font-weight:700}
.row.today{background:var(--primary-wash);box-shadow:inset 4px 0 0 var(--primary)}
.row.today .when::after{content:"Aujourd'hui";display:block;width:max-content;margin-top:4px;font-size:12px;font-weight:600;color:var(--on-primary);background:var(--primary);border-radius:var(--radius);padding:1px 8px}
/* aide */
.help{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:24px}
.hitem{background:var(--surface);border-radius:var(--radius);box-shadow:var(--shadow-card);padding:16px;display:grid;grid-template-columns:40px minmax(0,1fr);gap:4px 12px;align-items:start;align-content:start}
.hitem .hi{grid-row:span 2;width:40px;height:40px;border-radius:var(--radius);background:var(--surface-soft);color:var(--ink);display:flex;align-items:center;justify-content:center}
.hitem.long .hi{background:var(--primary-soft);color:var(--on-primary)}.hitem.course .hi{color:var(--race);border:2px solid var(--race);background:var(--surface)}
.hitem h3{font-size:15px}.hitem .q{display:block;font-family:var(--body);font-size:12px;font-weight:600;color:var(--muted);margin-top:2px}.hitem p{margin:0;grid-column:2}
.cheer{background:var(--primary-soft);border:1px solid var(--primary-line);border-radius:var(--radius);padding:16px 24px;margin-top:24px;color:var(--ink)}.cheer b{display:block;font-family:var(--display);font-size:18px;font-weight:700}.cheer p{margin:6px 0 0;font-size:14px}
/* responsive : tablette */
/* un seul écran visible à la fois : accueil, calendrier ou timeline */
@media screen{body:not([data-v=help]) #view-help,#view-cal .legend,#view-cal .calnote,body:not([data-v=home]) #view-home,body:not([data-v=home]) .cheer,body:not([data-v=cal]) #view-cal,body:not([data-v=tl]) #view-tl{display:none}}
.cell .dn{display:none}
.cell .t{hyphens:auto;-webkit-hyphens:auto;overflow-wrap:break-word}
@media screen and (max-width:1024px){
 .wrap{padding:16px}.bar .in{padding:0 16px}
 body{padding-bottom:calc(72px + env(safe-area-inset-bottom))}
 .layout{display:block}
 .side{position:static;margin:0}
 /* barre d'onglets en bas : icône au-dessus du libellé, pastille sur l'onglet actif */
 .tabs{position:fixed;left:0;right:0;bottom:0;top:auto;z-index:10;flex-direction:row;justify-content:center;gap:4px;padding:6px 8px calc(6px + env(safe-area-inset-bottom));background:var(--surface);border-top:1px solid var(--border);box-shadow:0 -1px 11px 0 rgba(172,172,172,.35)}
 .tabs .btn{flex:1;max-width:140px;flex-direction:column;justify-content:center;gap:4px;border:0;background:transparent;color:var(--muted);font-size:12px;font-weight:500;padding:4px 2px;-webkit-tap-highlight-color:transparent}
 .tabs .btn .ic{width:56px;height:30px;padding:7px 20px;border-radius:9999px;transition:background .15s ease-out}
 .tabs .btn:hover{background:transparent;color:var(--ink)}.tabs .btn:hover .ic{background:var(--surface-soft)}
 .tabs .btn.on,.tabs .btn.on:hover{background:transparent;color:var(--ink);font-weight:600}
 .tabs .btn.on .ic{background:var(--primary-soft);color:var(--on-primary)}
 .tabs .btn:focus-visible{box-shadow:none}.tabs .btn:focus-visible .ic{box-shadow:0 0 0 2px var(--primary)}
 .cal th.wk{width:104px}.cal td.wk{padding:4px}.cell{height:auto;min-height:76px;padding:6px}
}
@media screen and (max-width:800px){.two{grid-template-columns:1fr}.cal th.wk{width:80px}}
/* responsive : téléphone */
@media screen and (max-width:640px){
 .bar .in{flex-direction:column;align-items:flex-start;gap:4px}.bar .sub{margin-left:0;text-align:left}
 .kpis{grid-template-columns:1fr 1fr;gap:12px}.kpi{padding:10px 12px}.kpi b{font-size:18px}
 .card{padding:16px}table.t th,table.t td{padding:6px 8px}
 section h2.sec,.hrow h2.sec{font-size:18px}
 .cal,.cal tbody,.cal tr,.cal td{display:block}
 .cal tr:first-child{display:none}
 .cal tr{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:16px}
 .cal td.wk{grid-column:1/-1;padding:0}.cal td:last-child{grid-column:1/-1}
 .cell{min-height:0}.cell .dn{display:inline}
 .row{grid-template-columns:1fr;gap:6px;padding:10px 16px}.row.head{display:none}
 .row .when{font-weight:600;color:var(--ink)}
 .row.long .what{padding-right:0}.idb{top:8px;right:12px}
 .jc .idb{position:static;margin-top:10px}
 .hero{padding:16px}.hero b{font-size:30px}.hero .acts{margin-left:0;width:100%}.hero .btn.prt{display:none}.hero .btn.pdf{flex:1;justify-content:center}
 .help{grid-template-columns:1fr}
 #seance .kv{grid-template-columns:1fr 1fr}
}
@media print{
 @page{size:A4 landscape;margin:7mm 10mm}
 body{background:#fff;font-size:12px;-webkit-print-color-adjust:exact;print-color-adjust:exact}
 .bar{min-height:0;padding:0 0 8px;border-bottom:4px solid var(--primary)}.bar .in{padding:0}.bar h1{font-size:22px}
 .layout{display:block}.wrap{padding:16px 0 0}
 .side,.tabs,.opt,.legend-screen,.hrow,.idb,dialog,.jour{display:none}.cell.today{outline:0}.cell.today .top{color:inherit;font-weight:inherit}.row.today{background:none;box-shadow:none}.row.today .when::after{content:none}.cell .ib{display:none}
 .card,.kpi,.wkc{box-shadow:none;border:1px solid var(--border)}
 #view-cal,#view-tl{display:block!important}
 #view-help,#view-cal{break-before:page}.help{gap:6px;margin-bottom:8px}.hitem{box-shadow:none;border:1px solid var(--border);padding:6px 10px;grid-template-columns:28px minmax(0,1fr);break-inside:avoid}.hitem .hi{width:28px;height:28px}.hitem h3{font-size:13px}.hitem p{font-size:12px;line-height:1.35}#view-help .zones{display:none}#view-help h2.sec{font-size:18px;margin:0 0 8px}#view-help .card{padding:8px 16px;margin-bottom:8px}#view-help table.t td,#view-help table.t th{padding:3px 12px}
 #view-cal{break-before:page}#view-tl{break-before:page}
 .cal{border-spacing:2px}.cal tr{break-inside:avoid}.cal th.wk{width:130px}
 .cal td.wk{padding:1px 4px;line-height:1.3}.cal td.wk .v{display:none}.cell{height:auto;padding:2px 6px;line-height:1.25}.cell .t{font-size:12px;line-height:1.25;margin:0}.cell .top{line-height:1.2}
 #view-cal h2.sec{font-size:18px;margin:0 0 4px}.calnote{display:none}#view-cal .legend{margin:0 0 4px}
 .cell .top .ty{display:none}
 .wkc .hd{break-after:avoid}.row{padding:4px 12px}
 .cheer{break-inside:avoid}
 .row{break-inside:avoid;grid-template-columns:110px 120px minmax(0,1fr)}
}
"""

def build():
    e = html.escape
    o = [f"<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1,viewport-fit=cover'>"
         "<title>Plan trail Olne-Theux-Olne 35 km</title>"
         "<link rel='preconnect' href='https://fonts.googleapis.com'><link rel='preconnect' href='https://fonts.gstatic.com' crossorigin>"
         "<link href='https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Montserrat:wght@400;700&display=swap' rel='stylesheet'>"
         f"<style>{CSS}</style></head><body data-v='home'>"]
    o.append("<header class='bar'><div class='in'><h1>Plan d'entraînement<br>Olne-Theux-Olne 35 km</h1>"
             "<span class='sub'>14 déc. 2026 au 14 mars 2027, 13 semaines</span></div></header><div class='layout'>"
             "<div class='side'><nav class='tabs' aria-label='Navigation'>"
             "<button id='b-home' class='btn on' onclick='show(\"home\")'>" + svg("house", 16) + "Accueil</button>"
             "<button id='b-cal' class='btn' onclick='show(\"cal\")'>" + svg("calendar-days", 16) + "Calendrier</button>"
             "<button id='b-tl' class='btn' onclick='show(\"tl\")'>" + svg("list", 16) + "Timeline</button>"
             "<button id='b-help' class='btn' onclick='show(\"help\")'>" + svg("circle-help", 16) + "Aide</button>"
             "</nav><div class='cd'><span class='l'>" + svg("flag", 14) + "Avant la course</span><b class='cd-j'></b><span class='pg'><i class='cd-p'></i></span><span class='s cd-s'></span><span class='nx cd-nx'><span class='nh'><span>Prochaine course</span><span class='q cd-nq'></span></span><b class='cd-nxt'></b></span></div></div>"
             "<main class='wrap'>")
    o.append("<div id='view-home'><div class='hrow'><h2 class='sec'>Accueil</h2><div class='hero'><div><span class='l'>" + svg("flag", 14) + "Avant la course</span>"
             "<div class='n'><b class='cd-j'></b></div><span class='pg'><i class='cd-p'></i></span><span class='s cd-s'></span><span class='nx cd-nx'><span class='nh'><span>Prochaine course</span><span class='q cd-nq'></span></span><b class='cd-nxt'></b></span></div>"
             "<div class='acts'><a class='btn pdf' href='plan-olne-theux-olne.pdf' download>" + svg("download", 16) + "Télécharger le PDF</a>"
             "<button class='btn prt' onclick='window.print()'>" + svg("printer", 16) + "Imprimer</button></div></div></div>"
             "<div class='jour' id='jour'></div><div class='kpis'>"
             "<div class='kpi'><span class='l'>Course objectif</span><b>14/03/2027</b><span class='s'>35 km, 1 200 m D+</span></div>"
             "<div class='kpi'><span class='l'>Chrono visé</span><b>4 h 00</b><span class='s'>6 min 50 s/km en moyenne</span></div>"
             "<div class='kpi'><span class='l'>Objectif intermédiaire</span><b>Trail Sitrun</b><span class='s'>17 km, dimanche 31/01</span></div>"
             "<div class='kpi'><span class='l'>Plus longue sortie</span><b>3 h (28 km)</b><span class='s'>Dimanche 21/02</span></div></div>")
    zones = ("<div class='card zones'><h2>Intensités (effort sur 10)</h2><table class='t'><tr><th>Zone</th><th>Effort</th><th>Repère</th></tr>"
             + "".join(f"<tr><td>{e(a)}</td><td>{e(b)}</td><td>{e(c)}</td></tr>" for a, b, c in P.ZONES) + "</table></div>")
    o.append("<div class='two'><div class='card'><h2>Hypothèses de cette première version</h2><ul>"
             + "".join(f"<li>{e(h)}</li>" for h in P.HYPOTHESES) + "</ul></div>" + zones + "</div></div>")
    o.append("<section id='view-help'><h2 class='sec'>Aide</h2><div class='help'>"
             + "".join(f"<div class='hitem {t}'><span class='hi'>{icon(t, 20)}</span><h3>{e(LABEL[t])}<span class='q'>{e(q)}</span></h3><p>{e(x)}</p></div>" for t, q, x in P.AIDE)
             + "</div><div class='card'><h2>Séances en option</h2><p style='margin:0'>Les séances marquées « (option) » peuvent sauter selon la fatigue ou l'agenda. Dans le doute, mieux vaut un repos de plus qu'une séance de trop.</p></div>"
             + zones + "</section>")
    legend = "<div class='legend'>" + "".join(f"<span class='chip'>{icon(t)}{e(LABEL[t])}</span>" for t in ICON_OF) + "</div>"
    # calendrier
    o.append("<section id='view-cal'><h2 class='sec'>Vue calendrier</h2>" + legend + "<p class='calnote'>Repos : on ne fait rien. Récupération : séance légère de mobilité et d'étirements. Le détail de chaque séance est dans la timeline.</p><table class='cal'><tr><th class='wk'>Semaine</th>"
             + "".join(f"<th>{j}</th>" for j in P.JOURS) + "</tr>")
    for wi, w, mon, ds in P.days():
        o.append(f"<tr data-w='{mon.isoformat()}'><td class='wk'><b>S{wi+1} : {e(w[0])}</b>{P.fdate(mon)} au {P.fdate(mon+dt.timedelta(6))}</td>")
        for d, (t, ti, de) in ds:
            cls = "cell " + t + (" goal" if d == P.RACE else "")
            idee = d in P.SL_IDEES
            cls += " clk"
            attrs = f" data-d='{d.isoformat()}' tabindex='0' role='button' aria-label='Détail de la séance du {P.flong(d)}'"
            o.append(f"<td class='{cls}' data-j='{d.isoformat()}'{attrs}><div class='top'>{icon(t,12)}<span><span class='dn'>{P.JC[d.weekday()]} </span>{d.day} {P.MOIS[d.month-1]}</span>{("<span class='ib' title='Idées de parcours'>" + svg('lightbulb', 14) + '</span>') if idee else ''}</div><div class='t'>{e(ti.replace('Entraînement XrunMove', 'XrunMove'))}</div></td>")
        o.append("</tr>")
    o.append("</table></section>")
    # timeline
    o.append("<section id='view-tl'><h2 class='sec'>Timeline verticale</h2>"
             "<label class='opt'><input type='checkbox' onchange='document.getElementById(\"tl\").classList.toggle(\"hiderest\",this.checked)'>Masquer les jours de repos complet</label>"
             "<div class='tl' id='tl'>")
    for wi, w, mon, ds in P.days():
        o.append(f"<article class='wkc' data-w='{mon.isoformat()}'><div class='hd'><span class='ph'>{e(w[0])}</span><h3>Semaine {wi+1} : {e(w[1])}</h3>"
                 f"<span class='m'>{P.fdate(mon)} au {P.fdate(mon+dt.timedelta(6))}</span></div>"
                 f"<div class='focus'>{e(w[4])}</div>"
                 "<div class='row head'><span>Jour</span><span>Type</span><span>Séance</span></div>")
        for d, (t, ti, de) in ds:
            o.append(f"<div class='row {t}' data-j='{d.isoformat()}'><div class='when'>{P.flong(d)}</div><div class='ty'>{icon(t)}{e(LABEL[t])}</div>"
                     f"<div class='what'><b>{e(ti)}</b>{e(de)}</div>"
                     + (f"<button class='idb' data-d='{d.isoformat()}' aria-label='Idées de parcours pour le {P.flong(d)}'>" + svg("lightbulb", 14) + "Idées de parcours</button>" if d in P.SL_IDEES else "")
                     + "</div>")
        o.append("</article>")
    o.append("</div></section>")
    o.append("<aside class='cheer'><b>Le plus important, c'est de prendre un maximum de plaisir.</b><p>Chaque sortie te rapproche du 14 mars : savoure les sentiers, la boue et les côtes, écoute ton corps et fais confiance au travail accumulé. Les jours difficiles font partie du chemin, ce sont eux qui forgent la fin de course. 13 semaines pour construire ta plus belle course : allez, on y va !</p></aside></main>")
    o.append("</div>")
    nxt = [[d.year, d.month - 1, d.day, ti] for _, _, _, ds in P.days() for d, (t, ti, de) in ds if t == "course" and d < P.RACE]
    NEXT = json.dumps(nxt, ensure_ascii=False)
    idees = {d.isoformat(): {"t": next(ti for _, _, _, ds in P.days() for dd, (tt, ti, de) in ds if dd == d), "j": P.flong(d),
              "c": d <= P.CHASSE_FIN,
              "p": [{"n": P.EXTRATRAIL[k][0], "col": P.EXTRATRAIL[k][1], "km": str(P.EXTRATRAIL[k][2]).replace(".", ","), "dp": P.EXTRATRAIL[k][3], "u": P.EXTRATRAIL[k][4], "w": w} for k, w in v]}
             for d, v in P.SL_IDEES.items()}
    o.append("<dialog id='seance' aria-labelledby='id-t'><div class='dh'><span class='hi' id='id-i'></span><div><span class='dj'><span id='id-j'></span><span class='bd rel' id='id-r'></span><span class='bd opt' id='id-o'>Option</span></span><h3 id='id-t'></h3></div>"
             "<button class='dx' onclick='document.getElementById(\"seance\").close()' aria-label='Fermer'>" + svg("x", 18) + "</button></div><div class='db'>"
             "<div class='kv' id='id-k'></div><ol class='st' id='id-st'></ol><p class='dd' id='id-d'></p>"
             "<div class='ds' id='id-s'><p class='dl'>" + svg("lightbulb", 14) + "Idées de parcours Extratrail, balisés en permanence :</p><ul id='id-l'></ul>"
             "<p class='dc' id='id-c'>Saison de chasse en battue (jusqu'au 31 janvier) : vérifie la veille sur <a href='" + P.CHASSE_URL + "' target='_blank' rel='noopener'>ChasseOnWeb</a> que les bois du parcours ne sont pas fermés.</p></div></div>"
             "<div class='df'><button id='id-p' type='button'>" + svg("chevron-left", 16) + "<span></span></button><button id='id-n' type='button'><span></span>" + svg("chevron-right", 16) + "</button></div></dialog>")
    fiches = {d.isoformat(): fiche(d, t, ti, de) for _, _, _, ds in P.days() for d, (t, ti, de) in ds}
    kvi = sorted({k[0] for f in fiches.values() for k in f["kv"]})
    o.append("<script>var IDEES=" + json.dumps(idees, ensure_ascii=False) + ";"
             "var FICHES=" + json.dumps(fiches, ensure_ascii=False) + ",KVI=" + json.dumps({k: svg(k, 18) for k in kvi}) + ",HICO=" + json.dumps({t: icon(t, 22) for t in ICON_OF}) + ",CUR=null;"
             "function el(tag,cls,txt){var e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e;}"
             "function court(k){var j=new Date(k+'T12:00:00');return ['Dim','Lun','Mar','Mer','Jeu','Ven','Sam'][j.getDay()]+' '+j.getDate()+' '+" + json.dumps(P.MOIS, ensure_ascii=False) + "[j.getMonth()];}"
             "function seance(k){var f=FICHES[k];if(!f)return;CUR=k;var D=document.getElementById('seance'),x=IDEES[k];D.className=f.t;"
             "document.getElementById('id-i').innerHTML=HICO[f.t];document.getElementById('id-j').textContent=f.j+(f.lab?', '+f.lab.toLowerCase():'');"
             "var r=document.getElementById('id-r'),y=iso(new Date(T0.getTime()-864e5));r.textContent=k===TODAY?'Aujourd\\'hui':k===TOMOR?'Demain':k===y?'Hier':'';r.style.display=r.textContent?'':'none';"
             "document.getElementById('id-o').style.display=f.o?'':'none';document.getElementById('id-t').textContent=f.ti;"
             "var K=document.getElementById('id-k');K.innerHTML='';f.kv.forEach(function(v){var c=el('div');c.innerHTML=KVI[v[0]];c.appendChild(el('span',null,v[1]));c.appendChild(el('b',null,v[2]));K.appendChild(c);});K.style.display=f.kv.length?'':'none';"
             "var O=document.getElementById('id-st');O.innerHTML='';f.st.forEach(function(v){var li=el('li',v[0]==='Corps de séance'?'main':null);li.appendChild(el('b',null,v[0]));li.appendChild(document.createTextNode(v[1]));O.appendChild(li);});O.style.display=f.st.length?'':'none';"
             "var P=document.getElementById('id-d');P.textContent=f.x;P.style.display=f.x?'':'none';"
             "var i=DK.indexOf(k);[['id-p',DK[i-1]],['id-n',DK[i+1]]].forEach(function(b){var B=document.getElementById(b[0]);B.hidden=!b[1];B.dataset.k=b[1]||'';B.querySelector('span').textContent=b[1]?court(b[1]):'';B.setAttribute('aria-label',b[1]?'Séance du '+FICHES[b[1]].j:'');});"
             "var S=document.getElementById('id-s'),L=document.getElementById('id-l');L.innerHTML='';S.style.display=x?'block':'none';"
             "if(x){x.p.forEach(function(p){var li=document.createElement('li'),a=document.createElement('a');"
             "a.href=p.u;a.target='_blank';a.rel='noopener';a.innerHTML='<span class=\"dot\"></span><span class=\"pn\"></span><span class=\"pk\"></span>" + svg("external-link", 14).replace('"', '\\"') + "';"
             "a.querySelector('.dot').style.background=p.col;a.querySelector('.pn').textContent=p.n;a.querySelector('.pk').textContent=p.km+' km, '+p.dp+' m D+';"
             "var w=document.createElement('span');w.className='pw';w.textContent=p.w;li.appendChild(a);li.appendChild(w);L.appendChild(li);});"
             "document.getElementById('id-c').style.display=x.c?'block':'none';L.style.marginBottom=x.c?'0':'16px';}if(!D.open)D.showModal();D.querySelector('.db').scrollTop=0;}['id-p','id-n'].forEach(function(b){document.getElementById(b).addEventListener('click',function(ev){ev.stopPropagation();if(this.dataset.k)seance(this.dataset.k);});});document.getElementById('seance').addEventListener('keydown',function(ev){if(ev.key==='ArrowLeft'||ev.key==='ArrowRight'){var b=document.getElementById(ev.key==='ArrowLeft'?'id-p':'id-n');if(b.dataset.k){ev.preventDefault();seance(b.dataset.k);}}});"
             "document.addEventListener('click',function(ev){var c=ev.target.closest('[data-d]');if(c)seance(c.dataset.d);"
             "var D=document.getElementById('seance');if(ev.target===D)D.close();});"
             "document.addEventListener('keydown',function(ev){var c=ev.target.closest&&ev.target.closest('td[data-d]');if(c&&(ev.key==='Enter'||ev.key===' ')){ev.preventDefault();seance(c.dataset.d);}});"
             "</script>")
    jours = {d.isoformat(): [t, ti, de, P.flong(d)] for _, _, _, ds in P.days() for d, (t, ti, de) in ds}
    o.append("<script>var JOURS=" + json.dumps(jours, ensure_ascii=False) + ",ICO=" + json.dumps({t: icon(t, 20) for t in ICON_OF}) + ",LAB=" + json.dumps(LABEL, ensure_ascii=False) + ",BULB=" + json.dumps(svg("lightbulb", 14)) + ";"
             "function iso(x){return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0');}"
             "var T0=new Date();T0=new Date(T0.getFullYear(),T0.getMonth(),T0.getDate());var TODAY=iso(T0),TOMOR=iso(new Date(T0.getTime()+864e5));"
             "var DK=Object.keys(JOURS).sort(),FIRST=DK[0],LAST=DK[DK.length-1];"
             "function carte(lab,k){var j=JOURS[k],c=document.createElement('div');c.className='jc '+j[0];"
             "c.innerHTML='<div class=\"jh\"><span class=\"jl\"></span><span class=\"jd\"></span></div><div class=\"jb\"><span class=\"ji\">'+ICO[j[0]]+'</span><div><b></b><span class=\"jt\"></span></div></div><p></p>';"
             "c.querySelector('.jl').textContent=lab;c.querySelector('.jd').textContent=j[3];c.querySelector('b').textContent=j[1];c.querySelector('.jt').textContent=LAB[j[0]];c.querySelector('p').textContent=j[2];"
             "if(IDEES[k]){var b=document.createElement('button');b.className='idb';b.dataset.d=k;b.innerHTML=BULB+'Idées de parcours';c.appendChild(b);}return c;}"
             "(function(){var J=document.getElementById('jour');if(TODAY>LAST){J.remove();return;}"
             "if(TODAY<FIRST){J.appendChild(carte('Première séance',FIRST));}"
             "else{J.appendChild(carte('Aujourd\\'hui',TODAY));if(JOURS[TOMOR])J.appendChild(carte('Demain',TOMOR));}"
             "document.querySelectorAll('[data-j=\"'+TODAY+'\"]').forEach(function(x){x.classList.add('today');});})();"
             "function semaine(v){if(TODAY<FIRST||TODAY>LAST)return;var w=document.querySelector('#view-'+v+' [data-j=\"'+TODAY+'\"]');if(!w)return;"
             "var a=w.closest('[data-w]');if(!a)return;var r=a.getBoundingClientRect();if(v==='tl'){window.scrollTo({top:Math.max(0,r.top+window.scrollY-16)});}else if(r.bottom>window.innerHeight-90||r.top<0){window.scrollTo({top:Math.max(0,r.top+window.scrollY-window.innerHeight/2+r.height/2)});}}"
             "</script>")
    o.append("<script>var VUES=['home','help','cal','tl'];"
             "function show(v,init){if(VUES.indexOf(v)<0)v='home';document.body.dataset.v=v;"
             "VUES.forEach(function(b){document.getElementById('b-'+b).classList.toggle('on',b===v);});"
             "try{localStorage.setItem('olne-vue',v);}catch(e){}if(!init)window.scrollTo({top:0});if(v==='cal'||v==='tl')semaine(v);}"
             "var v0='home';try{v0=localStorage.getItem('olne-vue')||'home';}catch(e){}show(v0,true);"
             "(function(){var j=864e5,t=new Date();t=new Date(t.getFullYear(),t.getMonth(),t.getDate());"
             "var r=new Date(2027,2,14),d0=new Date(2026,11,14),n=Math.round((r-t)/j),e=Math.round((t-d0)/j),w=Math.floor(e/7)+1;"
             "function set(c,v,p){document.querySelectorAll(c).forEach(function(x){if(p)x.style[p]=v;else x.textContent=v;});}"
             "if(n>1)set('.cd-j','J-'+n);else if(n===1)set('.cd-j','Demain');else if(n===0)set('.cd-j','Jour J');"
             "else{document.querySelectorAll('.cd,.hero>div:first-child').forEach(function(x){x.style.display='none';});return;}"
             "set('.cd-p',Math.max(0,Math.min(100,e/91*100)).toFixed(1)+'%','width');"
             "set('.cd-s',e<0?'Le plan commence '+(e===-1?'demain':'dans '+(-e)+' j'):'Semaine '+Math.min(w,13)+' sur 13');"
             "var C=" + NEXT + ";for(var k=0;k<C.length;k++){var q=Math.round((new Date(C[k][0],C[k][1],C[k][2])-t)/j);"
             "if(q>=0){set('.cd-nxt',C[k][3]);document.querySelectorAll('.cd-nxt').forEach(function(x){x.title=C[k][3];});set('.cd-nq',q===0?'Aujourd\\'hui':q===1?'Demain':'Dans '+q+' j');set('.cd-nx','block','display');break;}}"
             "})();</script></body></html>")
    return "".join(o)

if __name__ == "__main__":
    open(os.path.join(sys.argv[1], "plan-olne-theux-olne.html"), "w", encoding="utf-8").write(build())
    print("html ok")
