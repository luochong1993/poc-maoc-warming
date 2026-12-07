"""Markdown -> DOCX converter.

Headings, paragraphs with **bold**/*italic*/superscript ^x^/subscript ~x~,
bullet & numbered lists, pipe tables, images ![caption](path){width=mm},
page breaks '\\newpage', and numbered display equations:

    $$1
    latex
    $$

Equations are rendered as Office Math (OMML) via latex2mathml + a MathML-to-OMML
converter. Arial 11 pt, 1.5 spacing, optional line numbers.
"""
from __future__ import annotations

import html
import re
import sys

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Mm, Pt, RGBColor, Twips
from lxml import etree
from latex2mathml.converter import convert as latex_to_mathml

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
NSMAP = {"w": W_NS, "m": M_NS}

TOK = re.compile(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|\^[^^]+\^|~[^~]+~)")

# Operators that should be n-ary when they carry sub/sup
NARY = {
    "\u2211",  # sum
    "\u220f",  # prod
    "\u222b",  # int
    "\u222c",
    "\u222d",
    "\u222e",
}

# Multi-letter mi treated as upright function names
FUNCS = {
    "exp", "clip", "log", "ln", "sin", "cos", "tan", "min", "max",
    "mean", "sup", "inf", "det", "dim", "ker", "tr", "sign", "abs",
    "var", "cov", "Pr", "lim", "arg", "mod",
}


def qn_m(tag: str) -> str:
    return f"{{{M_NS}}}{tag}"


def qn_w(tag: str) -> str:
    return f"{{{W_NS}}}{tag}"


def m_el(tag: str, attrib=None, text=None):
    el = etree.Element(qn_m(tag), nsmap=NSMAP)
    if attrib:
        for k, v in attrib.items():
            if not k.startswith("{"):
                k = qn_m(k)
            el.set(k, v)
    if text is not None:
        el.text = text
    return el


def w_el(tag: str, attrib=None, text=None):
    el = etree.Element(qn_w(tag), nsmap=NSMAP)
    if attrib:
        for k, v in attrib.items():
            if not k.startswith("{"):
                k = qn_w(k)
            el.set(k, v)
    if text is not None:
        el.text = text
    return el


def _text_content(el) -> str:
    return "".join(el.itertext())


def _local(el) -> str:
    return etree.QName(el).localname


def _sty_run(text: str, style: str | None):
    """OMML run. style: 'p' plain (upright), 'i' italic, None default italic for letters."""
    r = m_el("r")
    rpr = m_el("rPr")
    # Use Cambria Math, the standard OMML face
    sty = m_el("sty")
    if style == "p":
        sty.set(qn_m("val"), "p")
    elif style == "i":
        sty.set(qn_m("val"), "i")
    else:
        # default: italic for a single letter, plain otherwise
        if text and all(ch.isalpha() or ch in " " for ch in text) and len(text) == 1:
            sty.set(qn_m("val"), "i")
        else:
            sty.set(qn_m("val"), "p")
    rpr.append(sty)
    r.append(rpr)
    t = m_el("t", text=text)
    # preserve spaces if needed
    if text.startswith(" ") or text.endswith(" "):
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    r.append(t)
    return r


def _wrap_e(children):
    e = m_el("e")
    if not children:
        e.append(_sty_run("", "p"))
        return e
    for c in children:
        e.append(c)
    return e


def _convert_children(el):
    out = []
    for child in list(el):
        out.extend(mathml_to_omml_nodes(child))
    return out


def mathml_to_omml_nodes(el):
    """Return a list of OMML nodes for a MathML element."""
    if not isinstance(el.tag, str):
        return []
    tag = _local(el)
    mv = el.get("mathvariant")

    if tag in {"math", "mrow", "mstyle", "semantics"}:
        # skip annotation children of semantics
        nodes = []
        for child in list(el):
            if _local(child) in {"annotation", "annotation-xml"}:
                continue
            nodes.extend(mathml_to_omml_nodes(child))
        return nodes

    if tag == "mtext":
        return [_sty_run(_text_content(el), "p")]

    if tag == "mi":
        txt = _text_content(el)
        if mv in {"normal", "upright"} or len(txt) > 1 or txt in FUNCS:
            return [_sty_run(txt, "p")]
        return [_sty_run(txt, "i")]

    if tag == "mn":
        return [_sty_run(_text_content(el), "p")]

    if tag == "mo":
        txt = _text_content(el)
        # typographic operators
        txt = txt.replace("-", "\u2212")
        return [_sty_run(txt, "p")]

    if tag == "mspace":
        return [_sty_run(" ", "p")]

    if tag == "ms":
        return [_sty_run(_text_content(el), "p")]

    if tag == "mfrac":
        kids = list(el)
        f = m_el("f")
        num = m_el("num")
        den = m_el("den")
        for n in mathml_to_omml_nodes(kids[0]) if kids else []:
            num.append(n)
        for n in mathml_to_omml_nodes(kids[1]) if len(kids) > 1 else []:
            den.append(n)
        f.append(num)
        f.append(den)
        return [f]

    if tag in {"msub", "msup", "msubsup"}:
        kids = list(el)
        base_nodes = mathml_to_omml_nodes(kids[0]) if kids else []
        # n-ary?
        base_text = _text_content(kids[0]) if kids else ""
        is_nary = any(ch in NARY for ch in base_text)
        if is_nary:
            nary = m_el("nary")
            pr = m_el("naryPr")
            chr_el = m_el("chr")
            # first nary char
            ch = next((c for c in base_text if c in NARY), base_text)
            chr_el.set(qn_m("val"), ch)
            pr.append(chr_el)
            nary.append(pr)
            sub = m_el("sub")
            sup = m_el("sup")
            if tag in {"msub", "msubsup"} and len(kids) > 1:
                for n in mathml_to_omml_nodes(kids[1]):
                    sub.append(n)
            else:
                sub.append(_sty_run("", "p"))
            if tag == "msup" and len(kids) > 1:
                for n in mathml_to_omml_nodes(kids[1]):
                    sup.append(n)
            elif tag == "msubsup" and len(kids) > 2:
                for n in mathml_to_omml_nodes(kids[2]):
                    sup.append(n)
            else:
                sup.append(_sty_run("", "p"))
            nary.append(sub)
            nary.append(sup)
            # the summand is NOT in msubsup in LaTeX \sum_{}^{} X; it follows as siblings.
            # We leave e empty; the following nodes sit after the nary, which is correct
            # for "sum_j exp(e_j)" written as nary then exp(...).
            nary.append(_wrap_e([]))
            return [nary]
        kind = {"msub": "sSub", "msup": "sSup", "msubsup": "sSubSup"}[tag]
        node = m_el(kind)
        node.append(_wrap_e(base_nodes))
        if tag == "msub":
            sub = m_el("sub")
            for n in mathml_to_omml_nodes(kids[1]) if len(kids) > 1 else []:
                sub.append(n)
            node.append(sub)
        elif tag == "msup":
            sup = m_el("sup")
            for n in mathml_to_omml_nodes(kids[1]) if len(kids) > 1 else []:
                sup.append(n)
            node.append(sup)
        else:
            sub = m_el("sub")
            sup = m_el("sup")
            for n in mathml_to_omml_nodes(kids[1]) if len(kids) > 1 else []:
                sub.append(n)
            for n in mathml_to_omml_nodes(kids[2]) if len(kids) > 2 else []:
                sup.append(n)
            node.append(sub)
            node.append(sup)
        return [node]

    if tag in {"mover", "munder", "munderover"}:
        kids = list(el)
        base = mathml_to_omml_nodes(kids[0]) if kids else []
        acc_char = _text_content(kids[1]) if len(kids) > 1 else ""
        # hat / bar / tilde accents
        accent_map = {
            "^": "\u0302",
            "\u005e": "\u0302",
            "\u00af": "\u00af",
            "\u0304": "\u00af",
            "_": "\u00af",
            "~": "\u0303",
            "\u02dc": "\u0303",
            "\u2192": "\u2192",
            ".": "\u0307",
            "\u02d9": "\u0307",
        }
        if tag == "mover" and acc_char.strip() in accent_map:
            acc = m_el("acc")
            pr = m_el("accPr")
            chr_el = m_el("chr")
            chr_el.set(qn_m("val"), accent_map[acc_char.strip()])
            pr.append(chr_el)
            acc.append(pr)
            acc.append(_wrap_e(base))
            return [acc]
        # fallback: stacked script
        kind = "sBar" if tag == "munder" else "sBar"
        # use limLow / limUpp
        if tag == "munder":
            node = m_el("limLow")
            node.append(_wrap_e(base))
            lim = m_el("lim")
            for n in mathml_to_omml_nodes(kids[1]) if len(kids) > 1 else []:
                lim.append(n)
            node.append(lim)
            return [node]
        if tag == "mover":
            node = m_el("limUpp")
            node.append(_wrap_e(base))
            lim = m_el("lim")
            for n in mathml_to_omml_nodes(kids[1]) if len(kids) > 1 else []:
                lim.append(n)
            node.append(lim)
            return [node]
        node = m_el("nary")  # shouldn't usually hit
        return base

    if tag in {"mfenced"}:
        beg = el.get("open", "(")
        end = el.get("close", ")")
        d = m_el("d")
        pr = m_el("dPr")
        b = m_el("begChr")
        b.set(qn_m("val"), beg)
        e = m_el("endChr")
        e.set(qn_m("val"), end)
        pr.append(b)
        pr.append(e)
        d.append(pr)
        d.append(_wrap_e(_convert_children(el)))
        return [d]

    if tag in {"mtable", "mtr", "mtd"}:
        # eq array / matrix
        if tag == "mtd":
            return _convert_children(el)
        if tag == "mtr":
            mr = m_el("mr")
            for child in list(el):
                e = m_el("e")
                for n in mathml_to_omml_nodes(child):
                    e.append(n)
                mr.append(e)
            return [mr]
        # mtable
        mmat = m_el("m")
        for child in list(el):
            for n in mathml_to_omml_nodes(child):
                mmat.append(n)
        return [mmat]

    if tag == "msqrt":
        rad = m_el("rad")
        pr = m_el("radPr")
        deghide = m_el("degHide")
        deghide.set(qn_m("val"), "on")
        pr.append(deghide)
        rad.append(pr)
        rad.append(m_el("deg"))
        rad.append(_wrap_e(_convert_children(el)))
        return [rad]

    if tag == "mphantom":
        return []

    if tag == "mpadded":
        return _convert_children(el)

    # default: take text or children
    kids = _convert_children(el)
    if kids:
        return kids
    txt = _text_content(el)
    return [_sty_run(txt, "p")] if txt else []


def _group_delimiters(nodes):
    """Wrap stretchy or plain paren pairs into m:d where they appear as runs of '(' ... ')'."""
    # Keep it simple: the MathML from latex2mathml often emits mo ( / ) rather than mfenced.
    # We scan for matching paren runs at the top level.
    out = []
    i = 0
    opens = {"(": ")", "[": "]", "{": "}"}
    while i < len(nodes):
        n = nodes[i]
        text = n.findtext(qn_m("t")) if n.tag == qn_m("r") else None
        if text in opens:
            # find matching closer at same level
            need = opens[text]
            depth = 1
            j = i + 1
            while j < len(nodes):
                t2 = nodes[j].findtext(qn_m("t")) if nodes[j].tag == qn_m("r") else None
                if t2 in opens:
                    depth += 1
                elif t2 in opens.values():
                    depth -= 1
                    if depth == 0 and t2 == need:
                        d = m_el("d")
                        pr = m_el("dPr")
                        b = m_el("begChr")
                        b.set(qn_m("val"), text)
                        e = m_el("endChr")
                        e.set(qn_m("val"), need)
                        pr.append(b)
                        pr.append(e)
                        d.append(pr)
                        inner = _group_delimiters(nodes[i + 1:j])
                        d.append(_wrap_e(inner))
                        out.append(d)
                        i = j + 1
                        break
                j += 1
            else:
                out.append(n)
                i += 1
            continue
        out.append(n)
        i += 1
    return out


def _is_plain_letter_run(n) -> bool:
    if n.tag != qn_m("r"):
        return False
    sty = n.find(f"{qn_m('rPr')}/{qn_m('sty')}")
    if sty is not None and sty.get(qn_m("val")) == "i":
        return False
    t = n.find(qn_m("t"))
    if t is None or not t.text:
        return False
    return t.text.isalpha()


def _merge_plain_letter_runs(nodes):
    out = []
    for n in nodes:
        if out and _is_plain_letter_run(out[-1]) and _is_plain_letter_run(n):
            t = out[-1].find(qn_m("t"))
            t.text = (t.text or "") + (n.find(qn_m("t")).text or "")
        else:
            out.append(n)
    return out


def _is_empty_nary_e(nary) -> bool:
    e = nary.find(qn_m("e"))
    if e is None:
        return True
    texts = "".join(e.itertext()).strip()
    return not texts


def _is_func_run(n) -> bool:
    if n.tag != qn_m("r"):
        return False
    t = n.find(qn_m("t"))
    return t is not None and (t.text or "") in FUNCS or (t is not None and (t.text or "") in {"exp", "clip"})


def _absorb_nary_summands(nodes):
    out = []
    i = 0
    while i < len(nodes):
        n = nodes[i]
        if n.tag == qn_m("nary") and _is_empty_nary_e(n):
            j = i + 1
            absorbed = []
            if j < len(nodes) and _is_func_run(nodes[j]):
                absorbed.append(nodes[j])
                j += 1
                if j < len(nodes) and nodes[j].tag == qn_m("d"):
                    absorbed.append(nodes[j])
                    j += 1
            elif j < len(nodes) and nodes[j].tag in {qn_m("d"), qn_m("f"), qn_m("sSub"), qn_m("sSup"), qn_m("sSubSup"), qn_m("acc")}:
                absorbed.append(nodes[j])
                j += 1
            e = n.find(qn_m("e"))
            if e is None:
                e = m_el("e")
                n.append(e)
            else:
                for c in list(e):
                    e.remove(c)
            for a in absorbed:
                e.append(a)
            out.append(n)
            i = j
            continue
        out.append(n)
        i += 1
    return out


def _polish_omml(el):
    """Recursively merge letter runs, group parentheses, and absorb nary summands."""
    for child in list(el):
        _polish_omml(child)
    # only rewrite direct children of these containers
    if el.tag not in {qn_m("oMath"), qn_m("e"), qn_m("num"), qn_m("den"),
                      qn_m("sub"), qn_m("sup"), qn_m("lim")}:
        return
    nodes = list(el)
    for c in nodes:
        el.remove(c)
    nodes = _group_delimiters(nodes)
    nodes = _merge_plain_letter_runs(nodes)
    nodes = _absorb_nary_summands(nodes)
    nodes = _merge_plain_letter_runs(nodes)
    for n in nodes:
        el.append(n)


def latex_to_omath(latex: str):
    """Return an m:oMath element for a LaTeX expression."""
    latex = latex.strip()
    mml = latex_to_mathml(latex)
    root = etree.fromstring(mml.encode("utf-8"))
    nodes = mathml_to_omml_nodes(root)
    omath = m_el("oMath")
    for n in nodes:
        omath.append(n)
    _polish_omml(omath)
    return omath


def add_equation_paragraph(doc, latex: str, number: str):
    """Insert a display equation with a right-aligned number (n)."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.5
    # right tab at the content width: A4 210mm - 25mm*2 margins = 160mm
    pPr = p._p.get_or_add_pPr()
    tabs = OxmlElement("w:tabs")
    tab = OxmlElement("w:tab")
    tab.set(qn("w:val"), "right")
    # 160 mm in twips (1 mm = 56.7 twips): 160*56.7 ≈ 9072
    tab.set(qn("w:pos"), "9072")
    tabs.append(tab)
    pPr.append(tabs)
    # jc center looks worse with a right tab; keep left and center the math via oMathPara
    omath = latex_to_omath(latex)
    omathpara = m_el("oMathPara")
    # justification: center the math, number sits on the right tab after the para
    pr = m_el("oMathParaPr")
    jc = m_el("jc")
    jc.set(qn_m("val"), "center")
    pr.append(jc)
    omathpara.append(pr)
    omathpara.append(omath)
    p._p.append(omathpara)
    # tab + (n)
    run = p.add_run()
    run.add_tab()
    run2 = p.add_run(f"({number})")
    run2.font.name = "Arial"
    run2.font.size = Pt(11)
    return p


def add_runs(p, text, size=None, bold=False):
    for part in TOK.split(text):
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2])
            r.bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = p.add_run(part[1:-1])
            r.italic = True
        elif part.startswith("^"):
            r = p.add_run(part[1:-1])
            r.font.superscript = True
        elif part.startswith("~") and part.endswith("~"):
            r = p.add_run(part[1:-1])
            r.font.subscript = True
        else:
            r = p.add_run(part)
        if bold:
            r.bold = True
        if size:
            r.font.size = Pt(size)


def line_numbers(sec):
    ln = OxmlElement("w:lnNumType")
    ln.set(qn("w:countBy"), "1")
    ln.set(qn("w:restart"), "continuous")
    sec._sectPr.append(ln)


def convert(md, out, linenum=True):
    d = docx.Document()
    st = d.styles["Normal"]
    st.font.name = "Arial"
    st.font.size = Pt(11)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    st.paragraph_format.line_spacing = 1.5
    st.paragraph_format.space_after = Pt(6)
    for h in ["Heading 1", "Heading 2", "Heading 3", "Title"]:
        s = d.styles[h]
        s.font.name = "Arial"
        s.font.color.rgb = RGBColor(0, 0, 0)
        s.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    d.styles["Heading 1"].font.size = Pt(14)
    d.styles["Heading 2"].font.size = Pt(12)
    d.styles["Heading 3"].font.size = Pt(11)
    d.styles["Title"].font.size = Pt(16)
    sec = d.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    for a in ["left_margin", "right_margin", "top_margin", "bottom_margin"]:
        setattr(sec, a, Mm(25))
    if linenum:
        line_numbers(sec)
    lines = open(md, encoding="utf-8").read().split("\n")
    i = 0
    while i < len(lines):
        L = lines[i]
        if L.strip() == "\\newpage":
            d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            i += 1
            continue
        # display equation: $$<number>  then latex  then $$
        m_eq = re.match(r"^\$\$(\S+)\s*$", L.strip())
        if m_eq and not L.strip().startswith("$$$"):
            number = m_eq.group(1)
            i += 1
            buf = []
            while i < len(lines) and lines[i].strip() != "$$":
                buf.append(lines[i])
                i += 1
            if i < len(lines) and lines[i].strip() == "$$":
                i += 1
            latex = "\n".join(buf).strip()
            try:
                add_equation_paragraph(d, latex, number)
            except Exception as e:
                # visible fallback so a build failure is obvious
                p = d.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r = p.add_run(f"[equation ({number}) failed to render: {e}]")
                r.italic = True
                # also put the latex so content is not lost
                p2 = d.add_paragraph()
                p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p2.add_run(latex)
                run_n = p2.add_run(f"  ({number})")
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", L)
        if m:
            lvl = len(m.group(1))
            if lvl == 1 and i < 3:
                p = d.add_paragraph(style="Title")
                add_runs(p, m.group(2))
            else:
                p = d.add_heading(level=min(lvl, 3))
                add_runs(p, m.group(2))
            i += 1
            continue
        m = re.match(r"^!\[(.*?)\]\((.*?)\)(\{width=(\d+)\})?", L.strip())
        if m:
            w = int(m.group(4)) if m.group(4) else 170
            d.add_picture(m.group(2), width=Mm(w))
            d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1
            continue
        if L.strip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                if not re.match(r"^\|\s*:?-", lines[i].strip()):
                    rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            t = d.add_table(rows=len(rows), cols=max(len(r) for r in rows))
            t.style = "Table Grid"
            for ri, r in enumerate(rows):
                for ci, c in enumerate(r):
                    cell = t.cell(ri, ci)
                    cell.text = ""
                    add_runs(cell.paragraphs[0], c, size=8, bold=(ri == 0))
                    cell.paragraphs[0].paragraph_format.line_spacing = 1.0
                    cell.paragraphs[0].paragraph_format.space_after = Pt(0)
            d.add_paragraph()
            continue
        m = re.match(r"^(\s*)[-*]\s+(.*)", L)
        if m:
            p = d.add_paragraph(style="List Bullet")
            add_runs(p, m.group(2))
            i += 1
            continue
        m = re.match(r"^\s*(\d+)\.\s+(.*)", L)
        if m and not L.startswith("    "):
            p = d.add_paragraph()
            add_runs(p, f"{m.group(1)}. {m.group(2)}")
            i += 1
            continue
        if L.strip() == "":
            i += 1
            continue
        buf = [L]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not re.match(r"^(#|\||!\[|\s*[-*]\s|\\newpage|\$\$)", lines[i].strip())
        ):
            buf.append(lines[i])
            i += 1
        p = d.add_paragraph()
        add_runs(p, " ".join(x.strip() for x in buf))
    d.save(out)


if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2], linenum=(len(sys.argv) < 4 or sys.argv[3] != "nolines"))
