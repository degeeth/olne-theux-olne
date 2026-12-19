import docx, sys
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import RGBColor, Pt, Mm
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT as V
p=sys.argv[1]
d=docx.Document(p)
for t in d.tables:
    b=OxmlElement('w:tblBorders')
    for e in ("top","left","bottom","right","insideH","insideV"):
        x=OxmlElement('w:'+e); x.set(qn('w:val'),'single'); x.set(qn('w:sz'),'4'); x.set(qn('w:color'),'E2E8F0'); b.append(x)
    t._tbl.tblPr.append(b)
    hdr=[c.text for c in t.rows[0].cells]
    for c in t.rows[0].cells:
        sh=OxmlElement('w:shd'); sh.set(qn('w:fill'),'1E293B'); sh.set(qn('w:val'),'clear'); c._tc.get_or_add_tcPr().append(sh)
        for par in c.paragraphs:
            for r in par.runs: r.font.color.rgb=RGBColor(255,255,255); r.font.bold=True
    tl=hdr[0]=="Jour"; cal=hdr[0]=="Semaine"
    for row in t.rows[1:]:
        if tl:
            for c in row.cells[:2]: c.vertical_alignment=V.CENTER
        if cal: row.cells[0].vertical_alignment=V.CENTER
        for c in row.cells:
            for par in c.paragraphs:
                for r in par.runs: r.font.size=Pt(9.5)
for par in d.paragraphs:
    if par.text.startswith("Plan d") and "Olne" in par.text:
        for r in list(par.runs): r._r.getparent().remove(r._r)
        par.add_run("Plan d’entraînement").add_break(); par.add_run("Olne-Theux-Olne 35 km")
        break
# encadré d'encouragement
for par in d.paragraphs:
    if par.style.name in ("Block Text",):
        pPr=par._p.get_or_add_pPr()
        sh=OxmlElement('w:shd'); sh.set(qn('w:val'),'clear'); sh.set(qn('w:fill'),'C6DEBB'); pPr.append(sh)
        bd=OxmlElement('w:pBdr')
        for e in ("top","left","bottom","right"):
            x=OxmlElement('w:'+e); x.set(qn('w:val'),'single'); x.set(qn('w:sz'),'6'); x.set(qn('w:space'),'8'); x.set(qn('w:color'),'5A7F49'); bd.append(x)
        pPr.append(bd)
        for r in par.runs: r.font.color.rgb=RGBColor(0x0F,0x17,0x2A); r.font.size=Pt(11)
d.save(p)
