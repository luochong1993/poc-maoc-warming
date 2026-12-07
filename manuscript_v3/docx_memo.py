"""Markdown -> docx with the user's format memo (refs_format/AUTHOR_AND_FORMAT_FROM_USER.md).
Reuses the LaTeX->OMML converter of md2docx_v3 (copied from V1, unchanged)."""
import re
import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor
from md2docx_v3 import latex_to_omath, m_el, qn_m, TOK

FONT = "Times New Roman"

def runs(p, text, size=None, bold=False, italic=False):
    # Protect asterisk markers used as symbols (e.g. S*) before markdown tokenization.
    esc = ""
    text = text.replace("\\*", esc)
    text = re.sub(r"\(S\*\)", "(S" + esc + ")", text)
    text = text.replace("S*", "S" + esc)
    for part in TOK.split(text):
        if not part:
            continue
        part = part.replace(esc, "*")
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = p.add_run(part[1:-1]); r.italic = True
        elif part.startswith("^") and part.endswith("^") and len(part) > 2:
            r = p.add_run(part[1:-1]); r.font.superscript = True
        elif part.startswith("~") and part.endswith("~") and len(part) > 2:
            r = p.add_run(part[1:-1]); r.font.subscript = True
        else:
            r = p.add_run(part)
        if bold: r.bold = True
        if italic: r.italic = True
        r.font.name = FONT
        r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
        if size: r.font.size = Pt(size)

def fmt(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, ls=2.0, indent=None, hanging=None, before=0, after=0):
    pf = p.paragraph_format
    p.alignment = align
    pf.line_spacing = ls
    pf.space_before = Pt(before); pf.space_after = Pt(after)
    if indent is not None: pf.first_line_indent = indent
    if hanging is not None:
        pf.left_indent = hanging; pf.first_line_indent = -hanging

def line_numbers(sec):
    sp = sec._sectPr
    ln = OxmlElement("w:lnNumType"); ln.set(qn("w:countBy"), "1"); ln.set(qn("w:restart"), "continuous")
    pgmar = sp.find(qn("w:pgMar"))
    if pgmar is not None: pgmar.addnext(ln)
    else: sp.append(ln)

def _fix_sim(om):
    for t in om.iter(qn_m('t')):
        if t.text == '~':
            t.text = '∼'  # \sim as U+223C

def equation(d, latex, number):
    """Numbered display equation. Latex may use %%% to split into multi-line m:eqArr rows."""
    p = d.add_paragraph(); fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 1.5, before=6, after=6)
    pPr = p._p.get_or_add_pPr(); tabs = OxmlElement("w:tabs")
    for val, pos in (("center", "4680"), ("right", "9360")):
        tab = OxmlElement("w:tab"); tab.set(qn("w:val"), val); tab.set(qn("w:pos"), pos); tabs.append(tab)
    pPr.append(tabs)
    p.add_run().add_tab()
    parts = [x.strip() for x in latex.split('%%%') if x.strip()]
    if len(parts) > 1:
        omath = m_el('oMath')
        eq_arr = m_el('eqArr')
        for part in parts:
            row_om = latex_to_omath(part)
            _fix_sim(row_om)
            e = m_el('e')
            for child in list(row_om):
                e.append(child)
            eq_arr.append(e)
        omath.append(eq_arr)
        p._p.append(omath)
    else:
        om = latex_to_omath(latex)
        _fix_sim(om)
        p._p.append(om)
    p.add_run().add_tab(); r = p.add_run(f"({number})"); r.font.name = FONT; r.font.size = Pt(12)

def convert(md, out, linenum=True):
    d = docx.Document()
    st = d.styles["Normal"]; st.font.name = FONT; st.font.size = Pt(12)
    st.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
    sec = d.sections[0]
    sec.page_width = Inches(8.5); sec.page_height = Inches(11)
    for a in ["left_margin", "right_margin", "top_margin", "bottom_margin"]:
        setattr(sec, a, Inches(1))
    if linenum: line_numbers(sec)
    lines = open(md, encoding="utf-8").read().split("\n")
    in_refs = False
    i = 0
    while i < len(lines):
        L = lines[i]; s = L.strip()
        if s == "\\newpage":
            d.add_paragraph().add_run().add_break(WD_BREAK.PAGE); i += 1; continue
        m = re.match(r"^::(title|authors|affil|corr|plain|center)\s+(.*)", s)
        if m:
            kind, txt = m.groups(); p = d.add_paragraph()
            if kind == "title":
                fmt(p, WD_ALIGN_PARAGRAPH.CENTER, 1.15, after=12); runs(p, txt, 16, bold=True)
            elif kind == "authors":
                fmt(p, WD_ALIGN_PARAGRAPH.CENTER, 1.15, after=6); runs(p, txt, 12)
            elif kind == "affil":
                fmt(p, WD_ALIGN_PARAGRAPH.CENTER, 1.15, after=0); runs(p, txt, 11)
            elif kind == "center":
                fmt(p, WD_ALIGN_PARAGRAPH.CENTER, 1.15, after=6); runs(p, txt, 12)
            else:
                fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 1.15, before=6 if kind == "corr" else 0, after=6); runs(p, txt, 11)
            i += 1; continue
        m_eq = re.match(r"^\$\$(\S+)\s*$", s)
        if m_eq:
            num = m_eq.group(1); i += 1; buf = []
            while i < len(lines) and lines[i].strip() != "$$":
                buf.append(lines[i]); i += 1
            i += 1
            try:
                equation(d, "\n".join(buf).strip(), num)
            except Exception as e:
                p = d.add_paragraph(); runs(p, f"[TODO: equation ({num}) failed to render: {e}] " + " ".join(buf))
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", L)
        if m:
            lvl = len(m.group(1)); txt = m.group(2)
            p = d.add_paragraph(); fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 2.0 if lvl > 2 else 1.15, before=12 if lvl <= 2 else 6, after=6)
            p.paragraph_format.keep_with_next = True
            runs(p, txt, 12, bold=True, italic=(lvl >= 3))
            in_refs = (lvl == 2 and txt.strip().lower().startswith(("references", "supplementary references")))
            i += 1; continue
        m = re.match(r"^!\[(.*?)\]\((.*?)\)(\{width=(\d+)\})?", s)
        if m:
            w = int(m.group(4)) if m.group(4) else 160
            d.add_picture(m.group(2), width=Mm(w))
            fmt(d.paragraphs[-1], WD_ALIGN_PARAGRAPH.CENTER, 1.0, after=6)
            i += 1; continue
        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                if not re.match(r"^\|\s*:?-", lines[i].strip()):
                    rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            t = d.add_table(rows=len(rows), cols=max(len(r) for r in rows)); t.style = "Table Grid"
            for ri, r in enumerate(rows):
                for ci, c in enumerate(r):
                    t.cell(ri, ci).text = ""; cp = t.cell(ri, ci).paragraphs[0]
                    runs(cp, c, 8, bold=(ri == 0)); fmt(cp, WD_ALIGN_PARAGRAPH.LEFT, 1.0)
            p = d.add_paragraph(); fmt(p, ls=1.0)
            continue
        if s == "":
            i += 1; continue
        if in_refs and re.match(r"^\d+\.\s", s):
            p = d.add_paragraph(); fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 1.0, hanging=Inches(0.35), after=3)
            runs(p, s, 10); i += 1; continue
        buf = [L]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||!\[|\\newpage|\$\$|::)", lines[i].strip()):
            buf.append(lines[i]); i += 1
        txt = " ".join(x.strip() for x in buf)
        p = d.add_paragraph()
        if txt.startswith("**Fig.") or txt.startswith("**Supplementary"):
            fmt(p, WD_ALIGN_PARAGRAPH.JUSTIFY, 2.0, indent=Inches(0))
        else:
            fmt(p, WD_ALIGN_PARAGRAPH.JUSTIFY, 2.0, indent=Inches(0.5))
        runs(p, txt, 12)
    d.save(out)
