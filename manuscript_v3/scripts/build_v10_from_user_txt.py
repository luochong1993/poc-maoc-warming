#!/usr/bin/env python3
"""V10: V7 typography + Fig.5 + typography/tilde fixes + multiline eq14 + t50u abstract."""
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
    11: r"D = \mathrm{MOC}_{\max} - \mathrm{MAOC}, %%% s = \mathrm{MAOC}/\mathrm{MOC}_{\max}",
    12: r"\Delta D = -\Delta \mathrm{MAOC}",
    13: r"\frac{dF'}{dt} = k\,F'_{\mathrm{atm}}(t) - (k+\lambda)\,F'",
    14: r"\log\tau_{i} \sim \mathcal{N}\bigl(\mu + u_{s(i)},\,\sigma_{w}^{2}\bigr), %%% u_{s} \sim \mathcal{N}(0,\sigma_{b}^{2}), %%% \Delta^{14}\mathrm{C}_{i} \sim \mathcal{N}\bigl(\Delta^{14}\mathrm{C}(\tau_{i}),\,\sigma_{m}^{2}\bigr)",
    15: r"\frac{dS}{dt} = \frac{S^{*}(t) - S(t)}{\tau}",
    16: r"\phi(t) = \frac{S(t) - S_{0}}{S^{*}(t_{\mathrm{arr}}) - S_{0}}",
    17: r"\tau(t) = \tau_{0}\,Q_{10}^{-\Delta T(t)/10}",
}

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
    """Unicode/underscore → Word ^sup^ / ~sub~; protect approx/distribution tildes from TOK."""
    if not s:
        return s
    # Protect non-delimiter tildes before introducing ~sub~ markers
    s = re.sub(r'~(\s*\d)', r'≈\1', s)       # ~0.5 → ≈0.5
    s = re.sub(r'~(\s*)N\(', r'∼\1N(', s)   # ~ N( → ∼ N(

    s = s.replace('Δ¹⁴C', 'Δ^14^C')
    s = s.replace('¹⁴C', '^14^C')
    s = s.replace('πₘ', 'π~m~')
    s = s.replace('σₘ', 'σ~m~')
    s = s.replace('Q₁₀', '*Q*~10~')
    s = s.replace('CO₂', 'CO~2~')

    def ten_exp(m):
        return '10^' + m.group(1).translate(SUP_MAP) + '^'
    s = re.sub(r'10([⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)', ten_exp, s)

    # Underscore pseudo-subscripts; avoid \b because unicode ² is \w in Python
    s = re.sub(r'MOC_max(?![A-Za-z0-9_])', 'MOC~max~', s)
    s = re.sub(r'(?<![A-Za-z0-9_])(p|β)_(HM|LM|k)(?![A-Za-z0-9_])', r'\1~\2~', s)
    s = re.sub(r'σ_([wbm])(?![A-Za-z0-9_])', r'σ~\1~', s)
    s = re.sub(r'τ_([0-9]+)(?![A-Za-z0-9_])', r'τ~\1~', s)
    s = re.sub(r'(?<![A-Za-z0-9_])([AcShρvwπ])_([a-z0-9]+)(?![A-Za-z0-9_])', r'\1~\2~', s)
    s = re.sub(r'(?<![A-Za-z0-9_])(POC|MAOC)_([a-z0-9]+)(?![A-Za-z0-9_])', r'\1~\2~', s)
    s = re.sub(r'(?<![A-Za-z0-9_])d_NN(?![A-Za-z0-9_])', 'd~NN~', s)
    s = re.sub(r'(?<![A-Za-z0-9_])e_([jm])(?![A-Za-z0-9_])', r'e~\1~', s)
    s = re.sub(r'(?<![A-Za-z0-9_])Q_10(?![A-Za-z0-9_])', '*Q*~10~', s)
    s = re.sub(r'(?<![A-Za-z0-9_])CO_2(?![A-Za-z0-9_])', 'CO~2~', s)

    s = SUP_RUN.sub(convert_sup_run, s)
    s = SUB_RUN.sub(lambda m: '~' + m.group(0).translate(SUB_MAP) + '~', s)
    s = re.sub(
        r'(~[A-Za-z0-9]+~)([²³¹⁰⁴⁵⁶⁷⁸⁹]+)',
        lambda m: m.group(1) + '^' + m.group(2).translate(SUP_MAP) + '^',
        s,
    )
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


USER_ABSTRACT_V10 = 'Mineral-associated organic carbon (MAOC) is often viewed as the climate-buffered soil carbon pool, and particulate organic carbon (POC) as the fraction at risk. Here we combine 3,012 paired fraction observations with 15 CMIP6 models to project committed changes in 0–30 cm mineral soils across 1.5–4 °C of warming under fixed land cover and texture. Under SSP5-8.5, POC declines more proportionally (6.6–18.1% versus 4.3–13.2%), but MAOC loses more carbon at every warming level—16.6–50.7 Pg C against 14.6–40.3 Pg C (54–56% of net loss)—exceeding POC in 99% of members within the baseline area of applicability at 4 °C. A hierarchical radiocarbon model fitted to 514 heavy-fraction measurements infers a median effective MAOC turnover time of 252 years (95% interval 197–322), implying only 12–18% of committed MAOC loss occurs when each warming level is reached (43–45% a century later). Mineral protection thus delays rather than prevents warming-driven carbon loss, while widening mineral deficits reflect stock depletion rather than new sequestration potential.'

def _replace_abstract(raw: str) -> str:
    """Swap Abstract body for USER_ABSTRACT_V10 verbatim (t51u)."""
    parts = re.split(r'(?m)^(Abstract)\s*$', raw, maxsplit=1)
    if len(parts) < 3:
        raise RuntimeError('Abstract heading not found')
    pre, rest = parts[0], parts[2]
    m = re.match(r'\n(.*?)\nIntroduction\s*\n', rest, flags=re.S)
    if not m:
        raise RuntimeError('Introduction after Abstract not found')
    return pre + 'Abstract\n' + USER_ABSTRACT_V10 + '\nIntroduction\n' + rest[m.end():]


def _apply_v10_main_edits(raw: str) -> str:
    """Precision + innovation wording; keep Extended Data Fig. 1 in Results §3; no Fig. 5."""
    s = raw
    # Ensure ED naming (in case any Fig. 5 leaked)
    s = s.replace('Fig. 5 |', 'Extended Data Fig. 1 |')
    s = s.replace('(Fig. 5)', '(Extended Data Fig. 1)')
    s = re.sub(r'(?<!Supplementary )Fig\. 5\b', 'Extended Data Fig. 1', s)

    # --- Innovation: Intro buffer vs delay after test sentence ---
    needle = 'Here we test whether MAOC is genuinely buffered against global warming.'
    add = (
        ' Here we test whether mineral protection is a shield against warming or merely a buffer that '
        'delays carbon loss on centennial timescales.'
    )
    if needle in s and add.strip() not in s:
        s = s.replace(needle, needle + add, 1)

    # --- Innovation: Discussion §2 opening = double inversion ---
    d2_old = 'This perspective reframes earlier fraction-level syntheses.'
    d2_new = (
        'These results reveal a double inversion of current vulnerability paradigms: shifting from relative '
        'to absolute losses, and from extrapolative cold-region signals to well-constrained temperate and '
        'cropland soils, places MAOC—rather than POC—at the centre of committed mineral-soil carbon loss. '
        'This perspective reframes earlier fraction-level syntheses.'
    )
    if d2_old in s and 'double inversion of current vulnerability paradigms' not in s:
        s = s.replace(d2_old, d2_new, 1)

    # --- Innovation: Discussion §3 second point — POC 14C half-sentence ---
    d3_old = (
        'Second, because MAOC turnover is robustly identifiable from fraction-specific radiocarbon data, '
        'ESMs can benchmark mineral-associated persistence directly rather than relying on bulk-soil '
        'radiocarbon constraints that conflate fast and slow pools^3,25,27^.'
    )
    # In user txt citations are unicode; after typograph they become ^...^. Edits apply BEFORE typograph on raw user txt.
    d3_old_u = (
        'Second, because MAOC turnover is robustly identifiable from fraction-specific radiocarbon data, '
        'ESMs can benchmark mineral-associated persistence directly rather than relying on bulk-soil '
        'radiocarbon constraints that conflate fast and slow pools³,²⁵,²⁷.'
    )
    d3_new_u = (
        'Second, because MAOC turnover is robustly identifiable from fraction-specific radiocarbon data, '
        'ESMs can benchmark mineral-associated persistence directly rather than relying on bulk-soil '
        'radiocarbon constraints that conflate fast and slow pools³,²⁵,²⁷, whereas light-fraction bomb-¹⁴C '
        'observations alone cannot constrain fast POC turnover.'
    )
    if d3_old_u in s and 'whereas light-fraction bomb' not in s:
        s = s.replace(d3_old_u, d3_new_u, 1)

    # --- Innovation: Discussion §4 closing — additionality (numbers already in Results/this para) ---
    d4_tail_u = (
        'Soil carbon stewardship therefore becomes increasingly vital as a defence of existing '
        'mineral-associated stocks rather than a vehicle for net additional sequestration, and '
        'carbon-crediting frameworks targeting deficit-filling must net out warming-driven baseline erosion⁴⁴⁻⁴⁶.'
    )
    d4_new_u = (
        'Soil carbon stewardship therefore becomes increasingly vital as a defence of existing '
        'mineral-associated stocks rather than a vehicle for net additional sequestration: unless '
        'warming-driven baseline erosion is deducted, carbon-crediting frameworks risk counting defensive '
        'stock protection as new sequestration (additionality)⁴⁴⁻⁴⁶.'
    )
    if d4_tail_u in s:
        s = s.replace(d4_tail_u, d4_new_u, 1)

    # --- Precision: fPOC sign consistency ---
    s = s.replace(
        'stock-weighted fPOC declines by 3.56 percentage points (−7.64 to 0.55 percentage points)',
        'stock-weighted fPOC changes by −3.56 percentage points (−7.64 to 0.55 percentage points)',
    )

    # --- Precision: legacy-like → stricter low-water/snow ---
    s = s.replace('legacy-like mineral-soil domain', 'stricter low-water/snow mineral-soil domain')
    s = s.replace('legacy-like sensitivity domain', 'stricter low-water/snow sensitivity domain')
    s = s.replace('legacy-like domain', 'stricter low-water/snow domain')

    # --- Precision: temperate tau rounding ---
    s = s.replace('297.8 years; 234.7–375.4 years', '298 years (235–375 years)')
    s = s.replace('297.8 years (234.7–375.4 years)', '298 years (235–375 years)')

    # --- Precision: Roughly 41.9 → A median of 41.9 ---
    s = s.replace(
        'Roughly 41.9 Pg C of committed MAOC loss remains unrealized',
        'A median of 41.9 Pg C of committed MAOC loss remains unrealized',
    )

    # --- Precision: AOA area-weighted disambiguation ---
    s = s.replace(
        'shrinking the well-supported area to 54% (43–65%) of its baseline extent',
        'shrinking the well-supported area (area-weighted) to 54% (43–65%) of its baseline extent',
    )

    return s


def prepare_main_text(raw: str) -> str:
    """V10: new abstract; ED Fig.1 back in Results §3; innovation/precision edits; no Fig.5 relocation."""
    raw = _replace_abstract(raw)
    # Keep fPOC paragraph in its user-txt position (Results §3), citing Extended Data Fig. 1
    raw = _apply_v10_main_edits(raw)
    return raw


def prepare_si_text(raw: str) -> str:
    """SI precision + clear legacy-like; round 252.4/297.8 where specified."""
    s = raw
    # Do NOT replace inside 'Supplementary Fig. 5'
    s = re.sub(r'(?<!Supplementary )Fig\. 5\b', 'Extended Data Fig. 1', s)
    s = s.replace('legacy-like mineral-soil domain', 'stricter low-water/snow mineral-soil domain')
    s = s.replace('legacy-like domain', 'stricter low-water/snow domain')
    s = s.replace('legacy-like', 'stricter low-water/snow')
    # Note 4 + narrative
    s = s.replace('297.8 years (234.7–375.4 years)', '298 years (235–375 years)')
    s = s.replace('297.8 (234.7–375.4)', '298 (235–375)')
    # Table 8 global 252.4 → 252; temperate row
    s = s.replace('252.4 (197–322)', '252 (197–322)')
    # Strip accidental markdown italic wrappers on table titles
    s = re.sub(r'(?m)^\*+(Supplementary Table \d+ \|.*?)\*+\s*$', r'\1', s)
    s = re.sub(r'(?m)^\*+(Supplementary Fig\. \d+ \|.*?)\*+\s*$', r'\1', s)
    return s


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
    lines = prepare_si_text(src.read_text(encoding='utf-8')).splitlines()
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
                m = re.match(r'(Supplementary Fig\. \d+ \|)\s*(.*)', st)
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
            mcap = re.match(r'(Supplementary Table \d+ \|)\s*(.*)', st)
            if mcap:
                out.append(f'**{typograph(mcap.group(1))}** {typograph(mcap.group(2))}')
            else:
                out.append(typograph(st))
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
    (OUT / 'Main_text_V10.md').write_text(main_md, encoding='utf-8')
    (OUT / 'Supplementary_Information_V10.md').write_text(si_md, encoding='utf-8')
    (OUT / '.main_v10_abs.md').write_text(main_md, encoding='utf-8')
    (OUT / '.si_v10_abs.md').write_text(si_md, encoding='utf-8')
    convert(str(OUT / '.main_v10_abs.md'), str(OUT / 'Main_text_V10.docx'), linenum=True)
    convert(str(OUT / '.si_v10_abs.md'), str(OUT / 'Supplementary_Information_V10.docx'), linenum=False)

    prepared = prepare_main_text(main_txt.read_text())
    i = prepared.find('Abstract')
    j = prepared.find('\nIntroduction')
    abs_wc = len(prepared[i + 8:j].split())
    checks = {
        'main': self_check(OUT / 'Main_text_V10.docx'),
        'si': self_check(OUT / 'Supplementary_Information_V10.docx'),
    }
    report = {
        'abstract_words_user_txt': abs_wc,
        'section_words_md_approx': word_count_sections(main_md),
        'main_md5': hashlib.md5((OUT / 'Main_text_V10.docx').read_bytes()).hexdigest(),
        'si_md5': hashlib.md5((OUT / 'Supplementary_Information_V10.docx').read_bytes()).hexdigest(),
        'main_bytes': (OUT / 'Main_text_V10.docx').stat().st_size,
        'si_bytes': (OUT / 'Supplementary_Information_V10.docx').stat().st_size,
        'self_check': checks,
        'eqs_omml': list(EQ_LATEX.keys()),
    }
    (OUT / 'build_report_V10.json').write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
