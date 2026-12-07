#!/usr/bin/env python3
"""Faithful V6: user txt → Nature-styled docx. No abstract trim, no added Methods equations."""
from __future__ import annotations
import re, json, hashlib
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

# Private-use shields against docx_memo.runs TOK (^...^ and ~...~)
SH_CARET = '\uE010'
SH_TILDE = '\uE011'

MAIN_FIGS = [
    ('Fig. 1 |', FIG / 'Fig1_baseline_maps_AOA.png'),
    ('Fig. 2 |', FIG / 'Fig2_saturation_controls.png'),
    ('Fig. 3 |', FIG / 'Fig3_relative_absolute_zones_AOA.png'),
    ('Fig. 4 |', FIG / 'Fig4_transient_committed_deficit.png'),
]
ED_FIGS = [
    ('Extended Data Fig. 1 |', ED / 'Extended_Data_Fig1_fPOC_change.png'),
]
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

def is_h3(line: str) -> bool:
    s = line.strip()
    if s.startswith('Supplementary Note '):
        return True
    return any(s.startswith(p) for p in H3_PREFIXES)

def is_equation_line(s: str) -> bool:
    st = s.strip()
    if re.search(r'\(\d+\)\s*$', st) and ('=' in st or '~' in st or st.startswith('AOA')):
        return True
    # two-line fPOC defs without trailing number on same conventions
    if re.match(r'^f_(area|stock)\s*=', st):
        return True
    if re.match(r'^D\s*=\s*MOC_max', st) or re.match(r'^s\s*=\s*MAOC', st):
        return True
    return False

def shield(s: str) -> str:
    """Neutralize docx_memo TOK metacharacters while keeping author/fig intentional markup for later."""
    return s.replace('^', SH_CARET).replace('~', SH_TILDE)

def escape_author_stars(s: str) -> str:
    # Keep corresponding-author asterisks as literals for runs()
    return s.replace('*', '\\*')

def expand_refs_placeholder(line: str, kind: str) -> str | None:
    if 'unchanged from V4' in line and 'References' in line:
        if kind == 'main':
            return (R/'manuscript_v3/derived/v5_diff/v4_refs_main_block.txt').read_text().strip()
        return (R/'manuscript_v3/derived/v5_diff/v4_refs_si_block.txt').read_text().strip()
    return None

def pipe_table_rows(lines: list[str], start: int) -> tuple[list[str], int]:
    rows = []
    i = start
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

def rows_to_md_table(rows: list[str]) -> str:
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
    header = parsed[0]
    body = parsed[1:] if len(parsed) > 1 else []
    md = ['| ' + ' | '.join(header) + ' |', '| ' + ' | '.join(['---'] * ncols) + ' |']
    for r in body:
        md.append('| ' + ' | '.join(r) + ' |')
    return '\n'.join(md)

def emit_body_line(out: list[str], st: str):
    """Append a body line; isolate equations; shield TOK chars."""
    if is_equation_line(st):
        if out and out[-1].strip() != '':
            out.append('')
        out.append(shield(st))
        out.append('')
    else:
        out.append(shield(st))

def build_main_md(src: Path) -> str:
    lines = src.read_text(encoding='utf-8').splitlines()
    out = []
    i = 0
    title = lines[0].strip()
    out.append(f'::title {title}')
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
        elif s.startswith('ᵃ') or ('Northeast Institute' in s):
            out.append(f'::affil {s}')
        elif s.startswith('ᵇ') or 'College of Economics' in s:
            out.append(f'::affil {s}')
        elif 'Corresponding' in s:
            out.append(f'::corr {s}')
        else:
            out.append(f'::plain {s}')
        i += 1
    out.append('')
    out.append('\\newpage')
    out.append('')

    while i < len(lines):
        st = lines[i].strip()
        if not st:
            out.append('')
            i += 1
            continue
        exp = expand_refs_placeholder(st, 'main')
        if exp is not None:
            # refs may contain *italic* — leave markdown; shield carets/tildes only outside emphasis is hard
            # V4 refs use *journal* and **volume** — do not shield those lines' asterisks
            out.append(shield(exp).replace(SH_CARET, '^'))  # refs rarely need caret shield; keep ^ for DOIs? DOIs have no ^
            # Actually shield breaks nothing in refs if we unshield ^ — refs don't use ^...^ pairs often
            # Re-emit refs without shield for *italics*, but replace ~ if any
            out.append(exp.replace('~', SH_TILDE))
            # Wait we appended twice — fix below by rewriting this block properly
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
                    # Bold caption head; shield body for TOK
                    out.append(f'**{shield(m.group(1))}** {shield(m.group(2))}'.rstrip())
                else:
                    emit_body_line(out, st)
                i += 1
                handled = True
                break
        if handled:
            continue
        emit_body_line(out, st)
        i += 1

    # Fix double-append bug: rebuild refs handling cleanly by post-filter
    return '\n'.join(out) + '\n'


def build_main_md_fixed(src: Path) -> str:
    lines = src.read_text(encoding='utf-8').splitlines()
    out: list[str] = []
    i = 0
    out.append(f'::title {lines[0].strip()}')
    out.append('')
    while i < len(lines) and lines[i].strip() != 'Abstract':
        s = lines[i].strip()
        if not s:
            i += 1; continue
        if i == 0:
            i += 1; continue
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
            out.append(''); i += 1; continue
        exp = expand_refs_placeholder(st, 'main')
        if exp is not None:
            # Keep *italics*/**bold** for journals; only shield tildes
            for ref_line in exp.splitlines():
                out.append(ref_line.replace('~', SH_TILDE) if ref_line.strip() else '')
            i += 1; continue
        if st in H2:
            out.append(f'## {st}'); i += 1; continue
        if is_h3(st):
            out.append(f'### {st}'); i += 1; continue
        handled = False
        for prefix, path in MAIN_FIGS + ED_FIGS:
            if st.startswith(prefix):
                if path.exists():
                    out.append(f'![{path.stem}]({path}){{width=165}}')
                    out.append('')
                m = re.match(r'((?:Extended Data )?Fig\. \d+ \|.+?\.)\s*(.*)', st)
                if m:
                    out.append(f'**{shield(m.group(1))}** {shield(m.group(2))}'.rstrip())
                else:
                    emit_body_line(out, st)
                i += 1; handled = True; break
        if handled:
            continue
        emit_body_line(out, st); i += 1
    return '\n'.join(out) + '\n'


def build_si_md(src: Path) -> str:
    lines = src.read_text(encoding='utf-8').splitlines()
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
        out.append(f'::title {lines[i].strip()}'); i += 1
    while i < len(lines):
        st = lines[i].strip()
        if not st:
            i += 1; continue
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
        out.append(f"::plain {lines[i].strip()}"); i += 1
    out += ['', '\\newpage', '']
    while i < len(lines):
        st = lines[i].strip()
        if not st:
            out.append(''); i += 1; continue
        exp = expand_refs_placeholder(st, 'si')
        if exp is not None:
            for ref_line in exp.splitlines():
                out.append(ref_line.replace('~', SH_TILDE) if ref_line.strip() else '')
            i += 1; continue
        if st in H2:
            out.append(f'## {st}'); i += 1; continue
        if st.startswith('Supplementary Note '):
            out.append(f'### {st}'); i += 1; continue
        handled = False
        for prefix, path in SI_FIGS:
            if st.startswith(prefix):
                if path.exists():
                    out.append(f'![{path.stem}]({path}){{width=165}}')
                    out.append('')
                m = re.match(r'(Supplementary Fig\. \d+ \|.+?\.)\s*(.*)', st)
                if m:
                    out.append(f'**{shield(m.group(1))}** {shield(m.group(2))}'.rstrip())
                else:
                    emit_body_line(out, st)
                i += 1; handled = True; break
        if handled:
            continue
        if st.startswith('Supplementary Table '):
            out.append(f'**{shield(st)}**'); i += 1
            while i < len(lines) and not lines[i].strip():
                i += 1
            if i < len(lines) and '|' in lines[i]:
                rows, i = pipe_table_rows(lines, i)
                # shield table cells
                shielded = []
                for r in rows:
                    shielded.append(shield(r))
                out.append(rows_to_md_table(shielded))
                out.append('')
            continue
        emit_body_line(out, st); i += 1
    return '\n'.join(out) + '\n'


def unshield_docx(path: Path):
    d = Document(str(path))
    def fix(s: str) -> str:
        return s.replace(SH_CARET, '^').replace(SH_TILDE, '~')
    for p in d.paragraphs:
        for r in p.runs:
            if r.text and (SH_CARET in r.text or SH_TILDE in r.text):
                r.text = fix(r.text)
    for tbl in d.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for r in p.runs:
                        if r.text and (SH_CARET in r.text or SH_TILDE in r.text):
                            r.text = fix(r.text)
    d.save(str(path))


def word_count_sections(md: str) -> dict:
    parts = re.split(r'^## ', md, flags=re.M)
    wc = {}
    for p in parts[1:]:
        name = p.split('\n', 1)[0].strip()
        body = p.split('\n', 1)[1] if '\n' in p else ''
        body = re.sub(r'!\[.*?\]\([^)]+\)(\{[^}]*\})?', ' ', body)
        body = re.sub(r'^[:\\].*$', ' ', body, flags=re.M)
        body = body.replace('**', '').replace(SH_CARET, '^').replace(SH_TILDE, '~')
        words = re.findall(r"[A-Za-z0-9α-ωΑ-Ω][A-Za-z0-9α-ωΑ-Ω\.\-–'′%°₀-₉⁰-⁹]*", body)
        wc[name] = len(words)
    return wc


def main():
    main_txt = R / 'user_texts_V5/Main_text_user.txt'
    si_txt = R / 'user_texts_V5/SI_user.txt'
    main_md = build_main_md_fixed(main_txt)
    si_md = build_si_md(si_txt)
    (OUT / 'Main_text_V6.md').write_text(main_md, encoding='utf-8')
    (OUT / 'Supplementary_Information_V6.md').write_text(si_md, encoding='utf-8')
    (OUT / '.main_v6_abs.md').write_text(main_md, encoding='utf-8')
    (OUT / '.si_v6_abs.md').write_text(si_md, encoding='utf-8')
    convert(str(OUT / '.main_v6_abs.md'), str(OUT / 'Main_text_V6.docx'), linenum=True)
    convert(str(OUT / '.si_v6_abs.md'), str(OUT / 'Supplementary_Information_V6.docx'), linenum=False)
    unshield_docx(OUT / 'Main_text_V6.docx')
    unshield_docx(OUT / 'Supplementary_Information_V6.docx')

    u = main_txt.read_text()
    i = u.find('Abstract'); j = u.find('Introduction')
    abs_wc = len(u[i + 8:j].split())
    report = {
        'abstract_words_user_txt': abs_wc,
        'section_words_md_approx': word_count_sections(main_md),
        'main_md5': hashlib.md5((OUT/'Main_text_V6.docx').read_bytes()).hexdigest(),
        'si_md5': hashlib.md5((OUT/'Supplementary_Information_V6.docx').read_bytes()).hexdigest(),
        'main_bytes': (OUT/'Main_text_V6.docx').stat().st_size,
        'si_bytes': (OUT/'Supplementary_Information_V6.docx').stat().st_size,
    }
    (OUT / 'build_report_V6.json').write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False))

if __name__ == '__main__':
    main()
