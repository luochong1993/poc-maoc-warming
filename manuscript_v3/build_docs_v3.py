#!/usr/bin/env python3
"""Assemble V2 Main text and SI (md + docx) from parts/*.md, placeholders_v3.json (script outputs only) and DOI-verified refs.
Single citation numbering in reading order: Introduction -> Results -> Discussion -> Methods -> Availability -> Figure legends.
SI has its own Supplementary References numbered from 1. Format: refs_format/AUTHOR_AND_FORMAT_FROM_USER.md."""
import json, re, sys
from pathlib import Path
R = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25")
HERE = R / "manuscript_v3"; PARTS = HERE / "parts"
FIG = R / "figures_v3/main"; SI_FIG = R / "figures_v3/si"
OUT = HERE / "output_docs"; OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(HERE))
from docx_memo import convert
REF = json.loads((HERE / "refs/refs_v2_clean.json").read_text())
PH = json.loads((HERE / "placeholders_v3.json").read_text())
missing, used_keys = set(), []
EQ_BLOCK = re.compile(r"\$\$eq:([A-Za-z0-9_]+)\s*\n(.*?)\n\$\$", re.S)

def texify(s):
    out, pos = [], 0
    for m in EQ_BLOCK.finditer(s):
        out.append(_tx(s[pos:m.start()])); out.append(m.group(0)); pos = m.end()
    out.append(_tx(s[pos:])); return "".join(out)
def _tx(s):
    return re.sub(r"_\{([^}]+)\}", r"~\1~", re.sub(r"\^\{([^}]+)\}", r"^\1^", s))
def fill(s, part):
    def rep(m):
        k = m.group(1)
        if k.startswith("EQ:"): return m.group(0)
        if k in PH:
            used_keys.append((k, part)); return re.sub(r"(?<![\w])-(?=\d)", "−", str(PH[k]))
        missing.add(k); return f"[TODO:{k}]"
    return texify(re.sub(r"\{\{([A-Za-z0-9_\.\-:]+)\}\}", rep, s))
def rd(n): return (PARTS / n).read_text(encoding="utf-8")

def collect_eq(*ts):
    o = []
    for t in ts:
        for m in EQ_BLOCK.finditer(t):
            if m.group(1) not in o: o.append(m.group(1))
    return o
def apply_eq(s, eo):
    def num(l):
        if l not in eo: missing.add("EQ:" + l); return "??"
        return str(eo.index(l) + 1)
    s = EQ_BLOCK.sub(lambda m: f"$${num(m.group(1))}\n{m.group(2).strip()}\n$$", s)
    return re.sub(r"\{\{EQ:([A-Za-z0-9_]+)\}\}", lambda m: num(m.group(1)), s)

def cite(s, order):
    def rep(m):
        nums = []
        for k in [x.strip().lstrip("@") for x in m.group(1).split(";")]:
            if k not in REF: missing.add("REF:" + k); continue
            if k not in order: order.append(k)
            nums.append(order.index(k) + 1)
        nums = sorted(set(nums)); out, i = [], 0
        while i < len(nums):
            j = i
            while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1: j += 1
            out.append(f"{nums[i]}–{nums[j]}" if j > i + 1 else (f"{nums[i]},{nums[j]}" if j == i + 1 else str(nums[i])))
            i = j + 1
        return "^" + ",".join(out) + "^"
    return re.sub(r"\[(@[^\]]+)\]", rep, s)

def words(s):
    s = EQ_BLOCK.sub(" ", s); s = re.sub(r"\$\$\S+\s*\n.*?\n\$\$", " ", s, flags=re.S)
    s = re.sub(r"\^[^^]*\^", "", s); s = re.sub(r"~[^~]*~", "", s); s = re.sub(r"^#.*$", "", s, flags=re.M)
    s = re.sub(r"[*|]", "", s); s = re.sub(r"!\[.*?\]\([^)]*\)(\{[^}]*\})?", " ", s)
    return len(re.findall(r"[A-Za-z0-9−\-][A-Za-z0-9\.\-–'′%°]*", s))

names = ["title", "abstract", "intro", "results", "discussion", "methods", "availability", "legends", "si_notes", "si_tables", "si_legends"]
F = {n: fill(rd(n + ".md"), n) for n in names}
eo = collect_eq(*(F[n] for n in names))
latex_map = {m.group(1): m.group(2).strip() for n in names for m in EQ_BLOCK.finditer(F[n])}
F = {n: apply_eq(F[n], eo) for n in names}
title = F["title"].strip()

order = []
C = {}
for n in ["abstract", "intro", "results", "discussion", "methods", "availability", "legends"]:
    C[n] = cite(F[n], order).strip()
if re.search(r"\^\d", C["abstract"]) and "[@" in rd("abstract.md"): missing.add("ABSTRACT_HAS_CITATION")
refs_main = "\n".join(f"{i+1}. {REF[k]}" for i, k in enumerate(order))

FIGS = ["Fig1_baseline_maps_AOA", "Fig2_saturation_controls", "Fig3_relative_absolute_zones_AOA", "Fig4_transient_committed_deficit"]
ED_FIGS = [("Extended_Data_Fig1_fPOC_change", "Extended Data Fig. 1")]
# Split main Fig. N legends; Extended Data legends are separate trailing blocks
parts_leg = re.split(r"\n(?=\*\*(?:Fig\. \d|Extended Data Fig\. \d))", C["legends"])
parts_leg = [b for b in parts_leg if b.strip()]
lb = [b for b in parts_leg if b.strip().startswith("**Fig.")]
lb_ed = [b for b in parts_leg if b.strip().startswith("**Extended Data Fig.")]
if len(lb) != len(FIGS): missing.add(f"LEGEND_BLOCKS:{len(lb)}")
if len(lb_ed) != len(ED_FIGS): missing.add(f"ED_LEGEND_BLOCKS:{len(lb_ed)}")
figmd = ""
for fn, b in zip(FIGS, lb):
    pp = FIG / f"{fn}.png"
    if not pp.exists(): missing.add("FIG:" + fn)
    figmd += f"\n\\newpage\n\n![{fn}]({pp}){{width=165}}\n\n{b.strip()}\n"
ED_FIG = R / "figures_v3" / "extended"
edmd = ""
for (fn, _label), b in zip(ED_FIGS, lb_ed):
    pp = ED_FIG / f"{fn}.png"
    if not pp.exists(): missing.add("EDFIG:" + fn)
    edmd += f"\n\\newpage\n\n![{fn}]({pp}){{width=165}}\n\n{b.strip()}\n"

FRONT = """::title {title}

::authors Chong Luo^a^, Xiangtian Meng^a^, Wenqi Zhang^b,*^, and Huanjun Liu^a,*^

::affil ^a^ Northeast Institute of Geography and Agroecology, Chinese Academy of Sciences, Changchun 130012, China

::affil ^b^ College of Economics and Management, Jilin Agricultural University, Changchun 130118, China
"""
CORR = """::corr *Corresponding authors:* Wenqi Zhang (zhangwenqi@jlau.edu.cn); Huanjun Liu (huanjunliu@yeah.net).
"""
methods = C["methods"]
if not methods.startswith("## Methods"): methods = "## Methods\n\n" + methods
main = f"""{FRONT.format(title=title)}
{CORR}
\\newpage

## Abstract

{C['abstract']}

## Introduction

{C['intro']}

## Results

{C['results']}

## Discussion

{C['discussion']}

{methods}

## Acknowledgements

This work was supported by the National Natural Science Foundation of China (42401460, to Chong Luo).

## Author contributions

Chong Luo conceived the study, developed the methodology, performed the data analysis, prepared the figures, and wrote the original draft. Xiangtian Meng contributed to data processing, analysis, and figure preparation. Wenqi Zhang contributed to study design, interpretation, and manuscript revision. Huanjun Liu contributed to study design, supervision, and manuscript revision. All authors approved the final manuscript.

## Competing interests

The authors declare no competing interests.

## Data availability

{C['availability']}

## Code availability

Analysis and figure code will be deposited with the data products listed under Data availability.

## References

{refs_main}

\\newpage

## Figure Legends
{figmd.replace(chr(92)+"newpage", "", 1)}

\\newpage

## Extended Data

{edmd.replace(chr(92)+"newpage", "", 1)}
"""
(OUT / "Main_text_v2.md").write_text(
    main.replace(str(FIG) + "/", "../../figures_v3/main/").replace(str(ED_FIG) + "/", "../../figures_v3/extended/"),
    encoding="utf-8")
(OUT / ".main_abs.md").write_text(main, encoding="utf-8")
convert(str(OUT / ".main_abs.md"), str(OUT / "Main_text_v2.docx"), linenum=True)

# ---- SI ----
osi = []
S = {n: cite(F[n], osi).strip() for n in ["si_notes", "si_tables", "si_legends"]}
SFIGS = ["FigS1_cv", "FigS2_gam_boundary", "FigS3_bcc_check", "FigS4_15v16_ssp245", "FigS5_legacy_like", "FigS6_tau_posterior_sigma_m",
         "FigS7_all_gwl_maps", "FigS8_sign_agreement", "FigS9_gcm_spread", "FigS10_phm_strata", "FigS11_baseline_layers"]
sl = [b for b in re.split(r"\n(?=\*\*Supplementary Fig\. \d)", S["si_legends"]) if b.strip()]
if len(sl) != len(SFIGS): missing.add(f"SI_LEGEND_BLOCKS:{len(sl)}")
sfmd = ""
for fn, b in zip(SFIGS, sl):
    p = SI_FIG / f"{fn}.png"
    if not p.exists(): missing.add("FIG:" + fn)
    sfmd += f"\n\\newpage\n\n![{fn}]({p}){{width=165}}\n\n{b.strip()}\n"
n_tab = len(re.findall(r"\*\*Supplementary Table \d+", S["si_tables"]))
n_note = len(re.findall(r"^### Supplementary Note \d+", S["si_notes"], flags=re.M))
tabs = re.sub(r"\n(?=\*\*Supplementary Table (?!1 \|))", "\n\\\\newpage\n\n", S["si_tables"])
si = f"""::title Supplementary Information for

::title {title}

::authors Chong Luo^a^, Xiangtian Meng^a^, Wenqi Zhang^b,*^, and Huanjun Liu^a,*^

::affil ^a^ Northeast Institute of Geography and Agroecology, Chinese Academy of Sciences, Changchun 130012, China

::affil ^b^ College of Economics and Management, Jilin Agricultural University, Changchun 130118, China

{CORR}
::plain This file contains Supplementary Notes 1–{n_note}, Supplementary Figs. 1–{len(SFIGS)}, Supplementary Tables 1–{n_tab} and Supplementary References.

\\newpage

## Supplementary Notes

{S['si_notes']}

\\newpage

## Supplementary Figures
{sfmd.replace(chr(92)+"newpage", "", 1)}

\\newpage

## Supplementary Tables

{tabs}

## Supplementary References

{chr(10).join(f"{i+1}. {REF[k]}" for i, k in enumerate(osi))}
"""
(OUT / "Supplementary_Information_v2.md").write_text(si.replace(str(SI_FIG) + "/", "../../figures_v3/si/"), encoding="utf-8")
(OUT / ".si_abs.md").write_text(si, encoding="utf-8")
convert(str(OUT / ".si_abs.md"), str(OUT / "Supplementary_Information_v2.docx"), linenum=False)

for k in re.findall(r"\{\{[^}]+\}\}", main + si): missing.add("LEFT:" + k)
todos = sorted(set(re.findall(r"\[TODO[^\]]*\]", main + si)))
wc = {n: words(C[n]) for n in ["abstract", "intro", "results", "discussion", "methods", "legends"]}
wc["IRD"] = wc["intro"] + wc["results"] + wc["discussion"]
wc["si_notes"] = words(S["si_notes"])
rep = dict(title=title, title_chars=len(title), words=wc, target_IRD="3000-3500", abstract_limit=150,
           equations=[{"n": i + 1, "label": l, "latex": latex_map.get(l, "")} for i, l in enumerate(eo)],
           n_refs_main=len(order), n_refs_si=len(osi), refs_main=order, refs_si=osi, n_refs_corpus=len(REF),
           n_placeholders=len(PH), n_keys_used=len(set(k for k, _ in used_keys)), missing=sorted(missing), todos=todos,
           outputs={x: str(OUT / x) for x in ["Main_text_v2.md", "Main_text_v2.docx", "Supplementary_Information_v2.md", "Supplementary_Information_v2.docx"]})
(OUT / "build_report.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False))
json.dump(sorted(set(used_keys)), open(HERE / "derived/used_keys.json", "w"))
print(json.dumps({k: rep[k] for k in ["words", "n_refs_main", "n_refs_si", "missing", "todos", "n_keys_used"]}, ensure_ascii=False, indent=1))
print("eqs", [e["label"] for e in rep["equations"]])
