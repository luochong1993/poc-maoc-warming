#!/usr/bin/env python3
"""V8: V7 typography + restore fPOC panel as main Fig. 5 (after Fig. 4 in Results)."""
from __future__ import annotations
import re, json, hashlib, zipfile
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from docx_memo import convert
from docx import Document

R = Path('/workspace/topic2_POC_MAOC/revision_2026-11-25')
OUT = R / 'manuscript_v3/output_docs'
FIG = R / 'figures_v3/main'
ED = R / 'figures_v3/extended'
SI_FIG = R / 'figures_v3/si'
OUT.mkdir(exist_ok=True)

# LaTeX for user-numbered eqs (1)–(17); content matches user txt, OMML via V4/V5 pipeline
EQ_LATEX = {
    1: r"c_{l} = \sum_{m=1}^{3} \pi_{m}\,c_{l}(\mathbf{x}, \mathbf{e}_{m})",
    2: r"S_{\mathrm{cell}} = \sum_{l=1}^{3} \frac{c_{l}\,\rho_{l}\,h_{l}\,(1-v_{l}/100)}{100}",
    3: r"S_{\mathrm{Pg}} = 10^{-6}\sum_{i} S_{i}\,A_{i}",
    4: r"f_{\mathrm{area}} = \frac{\sum_{i} A_{i}\,\mathrm{POC}_{i}/(\mathrm{POC}_{i}+\mathrm{MAOC}_{i})}{\sum_{i} A_{i}}",
    5: r"f_{\mathrm{stock}} = \frac{\sum_{i} A_{i}\,\mathrm{POC}_{i}}{\sum_{i} A_{i}\,(\mathrm{POC}_{i}+\mathrm{MAOC}_{i})}",
    6: r"\hat{c} = \exp(\hat{\mu})\,\frac{1}{n}\sum_{j=1}^{n}\exp(e_{j})",
    7: r"\Delta S_{g,b} = S_{b}\bigl(\mathbf{x}^{\mathrm{fut}}_{g}\bigr) - S_{b}\bigl(\mathbf{x}^{\mathrm{base}}\bigr)",
    8: r"d_{\mathrm{NN}}(i) = \min_{s}\Bigl[\sum_{j} w_{j}\,\bigl(z_{ij} - z_{sj}\bigr)^{2}\Bigr]^{1/2}",
    9: r"\mathrm{AOA} = \{\, i : d_{\mathrm{NN}}(i) \le Q_{0.95}\bigl(d^{\mathrm{LOSO}}_{\mathrm{NN}}\bigr) \}",
    10: r"\mathrm{MOC}_{\max} = \beta_{k}\,\mathrm{CS}",
    11: r"D = \mathrm{MOC}_{\max} - \mathrm{MAOC},\qquad s = \mathrm{MAOC}/\mathrm{MOC}_{\max}",
    12: r"\Delta D = -\Delta \mathrm{MAOC}",
    13: r"\frac{dF'}{dt} = k\,F'_{\mathrm{atm}}(t) - (k+\lambda)\,F'",
    14: r"\log\tau_{i} \sim \mathcal{N}\bigl(\mu + u_{s(i)},\,\sigma_{w}^{2}\bigr),\quad u_{s} \sim \mathcal{N}(0,\sigma_{b}^{2}),\quad \Delta^{14}\mathrm{C}_{i} \sim \mathcal{N}\bigl(\Delta^{14}\mathrm{C}(\tau_{i}),\,\sigma_{m}^{2}\bigr)",
    15: r"\frac{dS}{dt} = \frac{S^{*}(t) - S(t)}{\tau}",
    16: r"\phi(t) = \frac{S(t) - S_{0}}{S^{*}(t_{\mathrm{arr}}) - S_{0}}",
    17: r"\tau(t) = \tau_{0}\,Q_{10}^{-\Delta T(t)/10}",
}

MAIN_FIGS = [
    ('Fig. 1 |', FIG / 'Fig1_baseline_maps_AOA.png'),
    ('Fig. 2 |', FIG / 'Fig2_saturation_controls.png'),
    ('Fig. 3 |', FIG / 'Fig3_relative_absolute_zones_AOA.png'),
    ('Fig. 4 |', FIG / 'Fig4_transient_committed_deficit.png'),
    ('Fig. 5 |', FIG / 'Fig5_fPOC_change.png'),
]
ED_FIGS = []  # Option A reversed: former ED Fig.1 is now main Fig.5
SI_FIGS = [
    (f'Supplementary Fig. {i} |', SI_FIG / name)
    for i, name in [
        (1, 'FigS1_cv.png'), (2, 'FigS2_gam_boundary.png'), (3, 'FigS3_bcc_check.png'),
        (4, 'FigS4_15v16_ssp245.png'), (5, 'FigS5_legacy_like.png'), (6, 'FigS6_tau_posterior_sigma_m.png'),
        (7, 'FigS7_all_gwl_maps.png'), (8, 'FigS8_sign_agreement.png'), (9, 'FigS9_gcm_spread.png'),
        (10, 'FigS10_phm_strata.png'), (11, 'FigS11_baseline_layers.png'),
    ]
]

H2 = {
    'Abstract', 'Introduction', 'Results', 'Discussion', 'Methods',
    'Acknowledgements', 'Author contributions', 'Competing interests',
    'Data availability', 'Code availability', 'References', 'Figure Legends',
    'Extended Data', 'Supplementary Notes', 'Supplementary Figure Legends',
    'Supplementary Tables', 'Supplementary References',
}
H3_PREFIXES = (
    'Present-day stocks', 'MAOC losses rival', 'Spatial decoupling', 'Committed versus',
    'Observations and predictors', 'Grid, domain and stocks', 'POC fraction with two weightings',
    'Statistical models and validation', 'Bootstrap', 'Uncertainty', 'Climate projections',
    'Area of applicability', 'Mineral capacity', 'Radiocarbon turnover times',
    'Conditional relaxation scenarios',
)

SUP_MAP = str.maketrans({
    '⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4',
    '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9',
    '⁺': '+', '⁻': '−',  # to unicode minus for superscript run content
})
SUB_MAP = str.maketrans({
    '₀': '0', '₁': '1', '₂': '2', '₃': '3', '₄': '4',
    '₅': '5', '₆': '6', '₇': '7', '₈': '8', '₉': '9',
})

# Unicode superscript run: optional leading ±, digits, then (, or range dash + digits)*
SUP_RUN = re.compile(
    r'[⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+(?:[,，][⁰¹²³⁴⁵⁶⁷⁸⁹]+|[⁻–−\u2212-][⁰¹²³⁴⁵⁶⁷⁸⁹]+)*'
)
SUB_RUN = re.compile(r'[₀₁₂₃₄₅₆₇₈₉]+')


def convert_sup_run(m: re.Match) -> str:
    t = m.group(0)
    out = []
    i = 0
    while i < len(t):
        ch = t[i]
        if ch in ',，':
            out.append(',')
            i += 1
            continue
        # Range marker between citation numbers → en dash (Nature style)
        if ch in '–−−-' or (ch == '⁻' and out and out[-1].isdigit()):
            out.append('–')  # en dash
            i += 1
            continue
        if ch in '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻':
            out.append(ch.translate(SUP_MAP))
            i += 1
            continue
        out.append(ch)
        i += 1
    body = ''.join(out)
    return f'^{body}^'

def typograph(s: str) -> str:
    """Replace Unicode super/subscripts with docx_memo ^x^ / ~x~ markers (Word vertAlign)."""
    if not s:
        return s
    # Chemistry / notation first (consume unicode)
    s = s.replace('Δ¹⁴C', 'Δ^14^C')
    s = s.replace('¹⁴C', '^14^C')
    s = s.replace('Δ¹⁴C', 'Δ^14^C')  # noop duplicate safe
    s = re.sub(r'Δ\s*¹⁴\s*C', 'Δ^14^C', s)
    s = s.replace('Q₁₀', 'Q~10~')
    s = s.replace('CO₂', 'CO~2~')
    s = s.replace('σₘ', 'σ~m~')
    s = s.replace('σᵇ', 'σ~b~')  # unlikely
    # 10ⁿ with unicode exponent
    def ten_exp(m):
        body = m.group(1).translate(SUP_MAP)
        return f'10^{body}^'
    s = re.sub(r'10([⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)', ten_exp, s)
    # Remaining unicode superscript runs (citations, kg⁻¹, R², Mkm², …)
    s = SUP_RUN.sub(convert_sup_run, s)
    # Unicode subscripts → ~n~
    s = SUB_RUN.sub(lambda m: '~' + m.group(0).translate(SUB_MAP) + '~', s)
    # Common ASCII-underscore pseudo-subscripts in prose (not in $$ blocks)
    # σ_w, σ_b, σ_m when still underscore form
    s = re.sub(r'σ_([wbm])\b', r'σ~\1~', s)
    s = re.sub(r'\bQ_10\b', 'Q~10~', s)
    s = re.sub(r'\bCO_2\b', 'CO~2~', s)
    return s


def is_h3(line: str) -> bool:
    s = line.strip()
    if s.startswith('Supplementary Note '):
        return True
    return any(s.startswith(p) for p in H3_PREFIXES)


def eq_number(s: str) -> int | None:
    m = re.search(r'\((\d+)\)\s*$', s.strip())
    if not m:
        return None
    n = int(m.group(1))
    return n if n in EQ_LATEX else None


def is_equation_line(s: str) -> bool:
    st = s.strip()
    n = eq_number(st)
    if n is not None and ('=' in st or '~' in st or st.startswith('AOA') or st.startswith('log')):
        return True
    return False


def escape_author_stars(s: str) -> str:
    return s.replace('*', '\\*')


def expand_refs_placeholder(line: str, kind: str) -> str | None:
    if 'unchanged from V4' in line and 'References' in line:
        path = R / ('manuscript_v3/derived/v5_diff/v4_refs_main_block.txt' if kind == 'main'
                    else 'manuscript_v3/derived/v5_diff/v4_refs_si_block.txt')
        return path.read_text().strip()
    return None


def pipe_table_rows(lines, start):
    rows, i = [], start
    while i < len(lines):
        s = lines[i].rstrip('\n')
        if not s.strip():
            if rows:
                break
            i += 1
            continue
        if '|' not in s:
            break
        rows.append(s)
        i += 1
    return rows, i


def rows_to_md_table(rows):
    def cells(r):
        parts = [c.strip() for c in r.split('|')]
        if parts and parts[0] == '':
            parts = parts[1:]
        if parts and parts[-1] == '':
            parts = parts[:-1]
        return parts
    parsed = [cells(r) for r in rows]
    ncols = max(len(r) for r in parsed)
    for r in parsed:
        while len(r) < ncols:
            r.append('')
    header, body = parsed[0], parsed[1:]
    md = ['| ' + ' | '.join(header) + ' |', '| ' + ' | '.join(['---'] * ncols) + ' |']
    for r in body:
        md.append('| ' + ' | '.join(r) + ' |')
    return '\n'.join(md)


def emit_body_line(out: list[str], st: str):
    if is_equation_line(st):
        n = eq_number(st)
        if out and out[-1].strip() != '':
            out.append('')
        out.append(f'$${n}')
        out.append(EQ_LATEX[n])
        out.append('$$')
        out.append('')
        return
    out.append(typograph(st))



FPOC_PARA_START = "Because both fractions decline substantially, carbon partitioning shifts far less than total stocks"


def prepare_main_text(raw: str) -> str:
    """Move fPOC/ED Fig.1 results paragraph to after Fig.4 section; rename to Fig. 5."""
    lines = raw.splitlines(keepends=True)
    fpoc_idx = None
    for i, L in enumerate(lines):
        if L.lstrip().startswith(FPOC_PARA_START):
            fpoc_idx = i
            break
    if fpoc_idx is None:
        raise RuntimeError('fPOC paragraph not found')
    fpoc_line = lines[fpoc_idx]
    drop = {fpoc_idx}
    if fpoc_idx + 1 < len(lines) and lines[fpoc_idx + 1].strip() == '':
        drop.add(fpoc_idx + 1)
    new_lines = [L for i, L in enumerate(lines) if i not in drop]
    text = ''.join(new_lines)
    text = text.replace('Extended Data Fig. 1', 'Fig. 5')
    fpoc_moved = fpoc_line.replace('Extended Data Fig. 1', 'Fig. 5')
    if not fpoc_moved.endswith('\n'):
        fpoc_moved += '\n'
    parts = text.splitlines(keepends=True)
    disc = next(i for i, L in enumerate(parts) if L.strip() == 'Discussion')
    block = []
    if disc > 0 and parts[disc - 1].strip() != '':
        block.append('\n')
    block.append(fpoc_moved)
    block.append('\n')
    parts[disc:disc] = block
    return ''.join(parts)


def build_main_md(src: Path) -> str:
    lines = prepare_main_text(src.read_text(encoding='utf-8')).splitlines()
    out: list[str] = []
    i = 0
    out.append(f'::title {lines[0].strip()}')
    out.append('')
    while i < len(lines) and lines[i].strip() != 'Abstract':
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if i == 0:
            i += 1
            continue
        if 'Chong Luo' in s:
            out.append(f'::authors {escape_author_stars(s)}')
        elif s.startswith('ᵃ') or 'Northeast Institute' in s:
            out.append(f'::affil {s}')
        elif s.startswith('ᵇ') or 'College of Economics' in s:
            out.append(f'::affil {s}')
        elif 'Corresponding' in s:
            out.append(f'::corr {s}')
        else:
            out.append(f'::plain {s}')
        i += 1
    out += ['', '\\newpage', '']
    while i < len(lines):
        st = lines[i].strip()
        if not st:
            out.append('')
            i += 1
            continue
        exp = expand_refs_placeholder(st, 'main')
        if exp is not None:
            for ref_line in exp.splitlines():
                out.append(typograph(ref_line) if ref_line.strip() else '')
            i += 1
            continue
        if st in H2:
            out.append(f'## {st}')
            i += 1
            continue
        if is_h3(st):
            out.append(f'### {st}')
            i += 1
            continue
        handled = False
        for prefix, path in MAIN_FIGS + ED_FIGS:
            if st.startswith(prefix):
                if path.exists():
                    out.append(f'![{path.stem}]({path}){{width=165}}')
                    out.append('')
                m = re.match(r'((?:Extended Data )?Fig\. \d+ \|.+?\.)\s*(.*)', st)
                if m:
                    out.append(f'**{typograph(m.group(1))}** {typograph(m.group(2))}'.rstrip())
                else:
                    emit_body_line(out, st)
                i += 1
                handled = True
                break
        if handled:
            continue
        emit_body_line(out, st)
        i += 1
    return '\n'.join(out) + '\n'


def build_si_md(src: Path) -> str:
    lines = src.read_text(encoding='utf-8').replace('Extended Data Fig. 1', 'Fig. 5').splitlines()
    out: list[str] = []
    i = 0
    out.append('::title Supplementary Information for')
    out.append('')
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and lines[i].strip().startswith('Supplementary Information'):
        i += 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines):
        out.append(f'::title {lines[i].strip()}')
        i += 1
    while i < len(lines):
        st = lines[i].strip()
        if not st:
            i += 1
            continue
        if st.startswith('Supplementary Notes') or st.startswith('This file contains'):
            break
        if 'Chong Luo' in st:
            out.append(f'::authors {escape_author_stars(st)}')
        elif st.startswith('ᵃ') or 'Northeast' in st:
            out.append(f'::affil {st}')
        elif st.startswith('ᵇ') or 'College of Economics' in st:
            out.append(f'::affil {st}')
        elif 'Corresponding' in st:
            out.append(f'::corr {st}')
        else:
            out.append(f'::plain {st}')
        i += 1
    out.append('')
    if i < len(lines) and lines[i].strip().startswith('This file contains'):
        out.append(f'::plain {typograph(lines[i].strip())}')
        i += 1
    out += ['', '\\newpage', '']
    while i < len(lines):
        st = lines[i].strip()
        if not st:
            out.append('')
            i += 1
            continue
        exp = expand_refs_placeholder(st, 'si')
        if exp is not None:
            for ref_line in exp.splitlines():
                out.append(typograph(ref_line) if ref_line.strip() else '')
            i += 1
            continue
        if st in H2:
            out.append(f'## {st}')
            i += 1
            continue
        if st.startswith('Supplementary Note '):
            out.append(f'### {typograph(st)}')
            i += 1
            continue
        handled = False
        for prefix, path in SI_FIGS:
            if st.startswith(prefix):
                if path.exists():
                    out.append(f'![{path.stem}]({path}){{width=165}}')
                    out.append('')
                m = re.match(r'(Supplementary Fig\. \d+ \|.+?\.)\s*(.*)', st)
                if m:
                    out.append(f'**{typograph(m.group(1))}** {typograph(m.group(2))}'.rstrip())
                else:
                    emit_body_line(out, st)
                i += 1
                handled = True
                break
        if handled:
            continue
        if st.startswith('Supplementary Table '):
            out.append(f'**{typograph(st)}**')
            i += 1
            while i < len(lines) and not lines[i].strip():
                i += 1
            if i < len(lines) and '|' in lines[i]:
                rows, i = pipe_table_rows(lines, i)
                shielded = [typograph(r) for r in rows]
                out.append(rows_to_md_table(shielded))
                out.append('')
            continue
        emit_body_line(out, st)
        i += 1
    return '\n'.join(out) + '\n'


UNICODE_SUP_OR_SUB = re.compile(r'[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻₀₁₂₃₄₅₆₇₈₉]')
REPLACEMENT_CHAR = '\ufffd'


def self_check(docx_path: Path) -> dict:
    d = Document(str(docx_path))
    # paragraph text checks
    bad_tofu = []
    bad_unicode_sup = []
    underscore_eq = []
    for i, p in enumerate(d.paragraphs):
        t = p.text
        if REPLACEMENT_CHAR in t or '□' in t or '☐' in t:
            bad_tofu.append((i, t[:120]))
        if UNICODE_SUP_OR_SUB.search(t):
            bad_unicode_sup.append((i, t[:120]))
        if re.search(r'\(\d+\)\s*$', t.strip()) and ('_' in t or 'sum_' in t) and 'http' not in t:
            # likely leftover plain eq
            if re.search(r'=\s*', t) and len(t) < 220:
                underscore_eq.append((i, t[:120]))
    # XML: oMath count + vertAlign superscript
    z = zipfile.ZipFile(docx_path)
    xml = z.read('word/document.xml').decode('utf-8')
    omath = xml.count('<m:oMath')
    vert = xml.count('w:vertAlign w:val="superscript"')
    vert_sub = xml.count('w:vertAlign w:val="subscript"')
    uni_in_xml = len(UNICODE_SUP_OR_SUB.findall(xml))
    return {
        'file': str(docx_path),
        'omath': omath,
        'vertAlign_superscript': vert,
        'vertAlign_subscript': vert_sub,
        'unicode_sup_sub_in_xml': uni_in_xml,
        'tofu_paras': bad_tofu[:10],
        'unicode_sup_paras': bad_unicode_sup[:10],
        'underscore_eq_paras': underscore_eq[:10],
        'n_tofu': len(bad_tofu),
        'n_unicode_sup_paras': len(bad_unicode_sup),
        'n_underscore_eq': len(underscore_eq),
    }


def word_count_sections(md: str) -> dict:
    parts = re.split(r'^## ', md, flags=re.M)
    wc = {}
    for p in parts[1:]:
        name = p.split('\n', 1)[0].strip()
        body = p.split('\n', 1)[1] if '\n' in p else ''
        body = re.sub(r'!\[.*?\]\([^)]+\)(\{[^}]*\})?', ' ', body)
        body = re.sub(r'^\$\$.*?\n.*?\n\$\$', ' ', body, flags=re.S | re.M)
        body = re.sub(r'\^[^^]+\^', '', body)
        body = re.sub(r'~[^~]+~', '', body)
        body = body.replace('**', '')
        words = re.findall(r"[A-Za-z0-9α-ωΑ-Ω][A-Za-z0-9α-ωΑ-Ω.\-–'′%°]*", body)
        wc[name] = len(words)
    return wc


def main():
    main_txt = R / 'user_texts_V5/Main_text_user.txt'
    si_txt = R / 'user_texts_V5/SI_user.txt'
    main_md = build_main_md(main_txt)
    si_md = build_si_md(si_txt)
    (OUT / 'Main_text_V8.md').write_text(main_md, encoding='utf-8')
    (OUT / 'Supplementary_Information_V8.md').write_text(si_md, encoding='utf-8')
    (OUT / '.main_v8_abs.md').write_text(main_md, encoding='utf-8')
    (OUT / '.si_v8_abs.md').write_text(si_md, encoding='utf-8')
    convert(str(OUT / '.main_v8_abs.md'), str(OUT / 'Main_text_V8.docx'), linenum=True)
    convert(str(OUT / '.si_v8_abs.md'), str(OUT / 'Supplementary_Information_V8.docx'), linenum=False)

    u = main_txt.read_text()
    i = u.find('Abstract')
    j = u.find('\nIntroduction')
    abs_wc = len(u[i + 8:j].split())
    checks = {
        'main': self_check(OUT / 'Main_text_V8.docx'),
        'si': self_check(OUT / 'Supplementary_Information_V8.docx'),
    }
    report = {
        'abstract_words_user_txt': abs_wc,
        'section_words_md_approx': word_count_sections(main_md),
        'main_md5': hashlib.md5((OUT / 'Main_text_V8.docx').read_bytes()).hexdigest(),
        'si_md5': hashlib.md5((OUT / 'Supplementary_Information_V8.docx').read_bytes()).hexdigest(),
        'main_bytes': (OUT / 'Main_text_V8.docx').stat().st_size,
        'si_bytes': (OUT / 'Supplementary_Information_V8.docx').stat().st_size,
        'self_check': checks,
        'eqs_omml': list(EQ_LATEX.keys()),
    }
    (OUT / 'build_report_V8.json').write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
