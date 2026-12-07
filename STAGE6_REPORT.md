# STAGE 6 REPORT — manuscript_v2 and figures_v2

All paths are under `/workspace/topic2_POC_MAOC/revision_2026-11-25`. The old draft, numbers.json, figures/, models/ and proj/ were read only and not written. Nothing was uploaded, submitted or sent.

## 1. Deliverables
- Main text: `manuscript_v2/output_docs/Main_text.docx` (+ `Main_text.md`)
- SI: `manuscript_v2/output_docs/Supplementary_Information.docx` (+ `.md`)
- Build report (word counts, equation list, ref keys): `manuscript_v2/output_docs/build_report.json`
- Number provenance: `manuscript_v2/number_provenance_used.md` / `.csv` (the 654 placeholders actually used, with source file and JSON pointer); full catalogue `manuscript_v2/number_provenance.csv` (1320 keys)
- Number pipeline: `manuscript_v2/build_numbers.py` → `placeholders.json` (reads only summaries/numbers_revision.json, stage6_derived.json, fig2_numbers.json, relaxation_summary.json, stage6_layer_zone.json, validation/bcc_raw_cmip6_vs_worldclim.json and the β constants in pipeline/69_strata_boot.py). `make_si_tables.py` generates the SI table templates. `build_docs_v2.py` fills them, numbers citations and renders the OMML equations.
- Text templates: `manuscript_v2/parts/*.md` (every number is a `{{KEY}}` placeholder; a scan for typed digits leaves only design constants such as GWLs, depths, SSP names, CI levels and σm settings)
- Figures: `figures_v2/main/Fig1–Fig5_*.{png,pdf,svg}`, `figures_v2/si/FigS1–FigS10_*.{png,pdf,svg}`; scripts `pipeline/stage6/90–96_*.py`, style `figstyle.py`
- Progress log: `logs/stage6_progress.md`

## 2. Title and rationale
**Similar particulate and mineral-associated soil carbon losses but a slow mineral response** (89 characters)

We did not use the candidate title "Divergent spatial and temporal pathways of particulate and mineral-associated soil carbon loss at 1.5–4 °C". The temporal part can be quantified only for MAOC: MAOC exp(μ) is 252 yr (197 to 322) and stable across σm, whereas the POC free+occluded estimate is 20 yr (2 to 104) and moves from 25 to 2 yr with σm, so it is not identified. "Divergent temporal pathways" would therefore claim a POC timescale we do not have. The spatial divergence (boreal POC versus temperate/dryland MAOC) is real in the full-data models but not robust (boreal share 0.51 [0.07, 0.73], largely outside the AOA), so it is not in the title. The title states only the two robust results: losses of similar size (POC share 0.48) and a slow, quantifiable MAOC response (18% realized at 4 °C arrival). It stays under the 90-character limit for NCC titles.

## 3. Word counts (build_docs_v2.py `words()`; equations, citations and figure markup excluded)
| Part | Words |
|---|---:|
| Abstract | 138 (≤150) |
| Introduction (3 paragraphs, no heading) | 446 |
| Results (3 subsections) | 1790 |
| Discussion | 819 |
| **Intro + Results + Discussion** | **3055** (target 3,000–3,500) |
| Methods | 1603 |

## 4. Equations (14, numbered in order of first display, all in Methods)
1. `stock`
2. `pg`
3. `fpoc_area`
4. `fpoc_stock`
5. `smear`
6. `boot`
7. `aoa`
8. `cap`
9. `deficit`
10. `ddef`
11. `c14`
12. `hier`
13. `relax`
14. `frac`

Removed: the old eq.15 fast bound (stock/NPP), the shared bulk-14C slow bound, the ramp-response factor and the 0.02 fPOC threshold equations.

## 5. References
- Main text 55, Methods continuation 22 (numbered 56–77), SI separately numbered 19; **77 unique works**, all from `manuscript_v2/refs/refs_v2_clean.json` (90 DOIs verified via Crossref in `verify_report.json`, 0 failed). No invented references.
- Not cited: liu2025 (main-text dependence removed), cotrufo2022 (no Crossref authors) and the unused keys ['carvalhais2014', 'cotrufo2022', 'davidson2006', 'hemingway2019', 'hwsd2', 'ipcc_ar6_wgii', 'ipcc_sr15', 'kleber2007', 'liu2025', 'muses_npp', 'oneill2017', 'schleussner2016', 'shi2020_data'].
- Cleaned Crossref artefacts: cotrufo2013 ("M icrobial E fficiency" spacing, "( MEMS )"), stuiver1977, valavi2019, and the all-caps titles of jobbagy2000, trumbore2000 and hua2022. Hua et al. is cited for the ISRaD-package annual NH/SH series for 1941–2019 (their title says 1950–2019).

## 6. Requested deletions and fixes
- Old fast/slow τ bounds and the ramp equation: removed; replaced by the 14C hierarchical model and the relaxation equation.
- Liu et al.: no longer cited; fPOC is derived from POC/MAOC stocks with two weightings.
- Companion-paper and Unpaywall text: none in the new parts (checked with grep).
- Hassink: excluded because the particle-size definitions differ (<20 µm vs <63 µm) (Methods; SI Note 6).
- "Calyactivity1" and "20 = 20": do not appear; the mineral class is described as "site labels of the compilation".
- BCC-CSM2-MR exclusion: based only on the WorldClim versus raw-CMIP6 ΔP mismatch (ratio 16.5 vs 0.21–0.96; no erratum). The 16-model ensemble is SI sensitivity.
- Reported throughout: CV (site 10-fold, 200 km and 500 km blocks; GAM), the GAM boundary warning (10 flags) and NBOOT=200.
- ΔfPOC: area- and stock-weighted, in pp and relative %, with 95% CI and sign agreement. No 0.02 line. The text states that both intervals span zero.
- "Stock loss ≠ emission": stated in the Discussion and SI Note 5.

## 7. Figure self-check (each PNG viewed with Read after the final render)
| Figure | Check | Result |
|---|---|---|
| Fig1 baseline maps + AOA | legends, letters, per-10-cm comparability | OK; fixed earlier (legend overlap, clipped letter) |
| Fig2 saturation/controls | bottom labels | OK, nothing clipped |
| Fig3 relative vs absolute, zones, AOA | y-labels, colour bar, in-panel text | OK; stippling = GCM sign agreement <0.8 |
| Fig4 transient→committed + deficit | S* ticks, legend | OK; POC panel labelled "sensitivity; τ not identified" |
| Fig5 ΔfPOC two weightings | no 0.02 line | OK |
| S1 CV | colour bar / label spacing | OK after the spacing fix |
| S2 GAM boundary | GAM blow-up hid the XGB curve; y-label clipped | fixed (log y axis, plain tick labels, wider left margin); OK |
| S3 BCC check | labels | OK |
| S4 15 vs 16 + SSP2-4.5 | n= text removed, points not connected | OK |
| S5 legacy-like | | OK |
| S6 τ posterior + σm | | OK |
| S7 all-GWL maps | top letters and column titles clipped/overlapping | fixed; colour bar not clipped |
| S8 sign agreement | colour-bar label clipped | fixed |
| S9 GCM spread (BCC highlighted) | | OK (BCC has no 4 °C member) |
| S10 p_HM + strata areas | | OK |
Style: Arial 7 pt, 180 mm width, Equal Earth, Okabe–Ito / cividis / PuOr / BrBG palettes, png + pdf + svg.

Docx check: both files converted to PDF with LibreOffice headless; no leftover `{{…}}`, `[@…]` or `??`, and figures are embedded. **The 14 equations are native Word OMML and are present in the XML, but LibreOffice's PDF export draws them blank** (the same happens for the old draft). They need a visual check in MS Word.

## 8. Key numbers (all script outputs; SSP5-8.5, 15-GCM main ensemble)
- Baseline POC 218.6 / MAOC 352.5 Pg C; fPOC area 0.359 / stock 0.383
- 4 °C (12 GCMs): ΔPOC −30.1 Pg (−13.8%; −39.6 to −10.2); ΔMAOC −32.3 Pg (−9.2%; −47.5 to −20.7)
- POC share: full-data 0.48; boot×GCM 0.42 [0.23, 0.58]
- Inside the AOA, relative POC −9.9% vs MAOC −10.5%. POC's higher relative vulnerability comes from outside the AOA.
- ΔfPOC area −0.38 pp [−1.89, 0.88]; stock −0.56 pp [−2.45, 1.18]; both span zero
- MAOC realized at 4 °C arrival: 18% [14 to 22]; +100 yr 45% [40 to 51]

## 9. TODO list (for the authors)
1. Author list, affiliations, corresponding author
2. Acknowledgements and funding
3. Author contributions
4. Competing interests statement
5. Data repository and DOI (derived grids, member budgets, summaries)
6. Code repository URL and DOI
7. Visual check of the OMML equations and line numbering in MS Word
8. Optional: tighten the Results/Discussion. The current word count (3055) is at the lower end of the 3,000–3,500 target.
