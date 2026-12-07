# BUILD NOTES — punch-list revision (2026-12-06 Asia/Shanghai)

V2 Main/SI rebuilt after the final-review punch list. Numbers are script-derived only. V1 (`manuscript_v2/`, `figures_v2/`, Drive V1) untouched. No Drive upload.

## A1. GAM vs XGBoost under joint CMIP6 climate
Script: `pipeline/stage7/85_gam_xgb_joint_climate.py`  
Outputs: `validation_v3/gam_xgb_joint_climate.json`, `gam_xgb_joint_climate_by_gcm.csv`

Full-data no-BD XGB vs LinearGAM under SSP5-8.5 joint climate (MAT, MAP, PET, seasonality together; no BCC).
| GWL | XGB ΔSOC median (all GCMs lose?) | collinear GAM | non-collinear GAM (drop PET/AI/deficit) |
|---|---|---|---|
| 2 °C (15) | −43.5 Pg C (15/15) | −98.4 (15/15) | −147.9 (15/15) |
| 4 °C (12) | −94.3 Pg C (12/12) | −165.2 (11/12; CanESM5 unstable +370) | −271.5 (12/12) |

Keys: `GAMJOINT_XGB_*`, `GAMJOINT_GAM_*`, `GAMJOINT_GAMNC_*`.  
Main text + SI Note 1: 1D opposite PDP slopes are a collinearity artefact; joint climate supports warming loss. Do not invite rejection on 1D slopes alone.

## A2. BD removal attribution + Varney
Script outputs: `summaries_v3/bd_shap_climate_attribution.json`
- Training: corr(BD, SOC)=−0.51; corr(BD, MAT)=+0.36 (`BD_CORR_*_TRAIN`)
- Grid: corr(BD, SOC stock)=−0.52; corr(BD, MAT)=+0.60
- Climate SHAP share MAOC 41%→51%, POC 26%→37% when BD removed; BD/gravel was 17%/24% of MAOC/POC SHAP in V1
- Deleted “we did not test this further”
- Discussion: 90.6 Pg C = 15.0% of 0–30 cm stock ≈ 3.8% °C⁻¹ (`RELSOC_PER_C_40`). Varney et al. 2020 constrain ΔC_{s,τ} at 2 °C (0–100 cm) to **−232 ± 52 Pg C** (from the paper). Quantities are not interchangeable; both place warming-driven soil-C change in a large, non-zero range.

## B1. Q10 on main operator
Script: `pipeline/stage7/72b_relaxation_q10_main.py` → `summaries_v3/relaxation_q10_main_operator.json`  
Q10=1 recovers main FARR (match abs diff <0.005). At 4 °C arrival: **18% / 19% / 20%** for Q10=1 / 1.5 / 2 (`Q10_10_40_ARR`…); +100 yr 45/49/51%. Parenthetical on (GWL−0.5) °C ≈ warming by 1985 added in Methods/Note 5/Table 9.

## B2. Paired ΔfPOC
`summaries_v3/fpoc_paired_zone_contrast.json`  
At 4 °C: boreal−temperate_humid stock-weighted ΔfPOC = **−4.32 pp (−8.60 to 0.06)** — interval includes 0 (`DFPOC_PAIRED_BP_TH_40*`). Fig. 5 kept as main figure; text states cancellation as a point estimate, not a significant contrast. BUILD option remains: move to Extended Data if editors prefer four main figures.

## B3. NPP
Methods: ecological/SFT rationale (do not lock baseline NPP). Discussion: CO₂ fertilization and land-use change explicitly out of scope.

## C. Typos / figures / journal format
- Fig. 4 legend: “Open squares mark the committed change” (avoids Markdown eating `S*`)
- SI Fig. 6 / Table 4: σₘ (Unicode subscript)
- Fig. 1e: gridspec gap widened so “Temp. humid” clears panel d
- SI Fig. 10: left padding for panel a
- Results: SHAP “13% (MAT) and 13% (seasonality/DTR), totalling 26%”; comma→period before “In temperate…”
- Methods Uncertainty: median non-additivity sentence
- Nature style: Methods; Acknowledgements; Author contributions; Competing interests; Data availability; Code availability; no phones/other emails on title page; British spelling retained; repository still `[TODO: repository URL and DOI]`

## Rebuild
```
source pipeline/env.sh
$PY pipeline/stage7/72b_relaxation_q10_main.py
$PY pipeline/stage7/85_gam_xgb_joint_climate.py
# (BD/fPOC scripts embedded in punch workflow; outputs already under summaries_v3/)
$PY manuscript_v3/build_numbers_v3.py
$PY manuscript_v3/make_si_tables_v3.py
/usr/bin/python3 manuscript_v3/build_docs_v3.py
/usr/bin/python3 manuscript_v3/scripts/make_provenance_md.py
$PY pipeline/stage7/figures/90_fig1.py
$PY pipeline/stage7/figures/96_si_figs_b.py   # regenerates S6–S11 incl. S10 pad
```

## Outputs
- `manuscript_v3/output_docs/Main_text_v2.{md,docx}`
- `manuscript_v3/output_docs/Supplementary_Information_v2.{md,docx}`
- `manuscript_v3/output_docs/build_report.json`
- `manuscript_v3/number_provenance_v3.{csv,md}`
- Updated figures under `figures_v3/main/` and `figures_v3/si/`

## Remaining TODO
- `[TODO: repository URL and DOI]` in Data availability only.

## Punch list 2026-12-06 14:25 Asia/Shanghai (Option A + pre-submission polish)

- **Title (old kept):** was `Mineral-associated carbon rivals particulate carbon in committed topsoil carbon loss under global warming`; now `Warming commits mineral-associated soil carbon to large but slow losses` (saved in `manuscript_v3/derived/old_title.txt`).
- **Option A:** demoted former Fig. 5 (fPOC) to Extended Data Fig. 1 at `figures_v3/extended/Extended_Data_Fig1_fPOC_change.{png,pdf,svg}`; main figures remain Fig. 1–4. fPOC section compressed into end of “Where the losses occur”; first main-figure citations in Results are Fig. 1 → 2 → 3 → 4 (Extended Data Fig. 1 cited between 3 and 4).
- **Q₁₀:** approx tilde `~0.5 °C` collided with `~10~` subscript tokenizer (`*Q*10` leftovers); changed to `≈0.5 °C` and `*Q₁₀*` (Unicode subscript).
- **Fig. 4 legend:** restored “Filled squares (S^*) mark the committed change” for a,b; panel c explicitly “filled circles … open squares”.
- **Abstract:** last sentence per user; word count 150 (filled).
- **Sun/Georgiou (verified from PDFs):** Sun 2026 — global POC decline 81.34 Pg CO₂-e by 2100 under SSP5-8.5 (≈22.2 Pg C); paper also quotes 119.96 Pg CO₂-e for high-latitude soils (not framed as a subset of 81.34 — wording kept as in Sun). Scenario 2081–2100 / SSP585. No clear global baseline Pg C stock in main text so omitted. Georgiou 2022 — MOC 448 Pg C (296–536) in 0–30 cm topsoils; 899 Pg C to 1 m. Our baselines POC0=219.7, MAOC0=384.5 from placeholders.
- **GAM joint climate:** 2 °C all classes 15/15 negative; 4 °C XGB 12/12, collinear GAM 11/12 (global and MAT-support), non-collinear 12/12 global / 11/12 MAT-support. Non-collinear 4 °C median −271.5 Pg C; caveat that unbounded log-splines inflate magnitude.
- **¹⁴C pools:** Methods sentence citing Lavallee et al. (bib key lavallee2020; printed year 2019) and Poeplau et al. 2018.
- **Methods:** “26 predictor features after one-hot encoding…”; AOA “reduced space of 12 continuous predictors…”.
- **Not done / TODOs:** `[TODO: repository URL and DOI]`; V1 and Drive untouched; no upload.

## V4 punch list 2026-12-06 (t39u) — Asia/Shanghai

Deliverables: `manuscript_v3/output_docs/Main_text_V4.{docx,md}`, `Supplementary_Information_V4.{docx,md}` (also refreshed Main_text_v2 / SI_v2 working copies). Drive staging folders not touched.

1. **Fig. 4 caption:** `docx_memo.runs` now protects `(S*)` / `S*` before markdown tokenization; caption uses Filled squares (S*); removed e*; added tundra LM wide-interval clause (HM≈5.83 vs LM≈0.02 Mkm² in `summaries_v3/strata_hm_lm_landuse.json`).
2. **τ bound:** `1–10⁵ years` (Unicode superscript) in Methods; Word previously already had true superscript via `10^5^`.
3. **AOA weights:** `pipeline/stage7/63_stream_project_nobd.py` `shap_weights_for_aoa`: arithmetic mean of mean |SHAP| from full POC and MAOC models (`acc/2`), then renormalized to sum 1 in `aoa_shap_weighted`. Methods half-sentence added.
4. **Double negation:** subset D/REL and strata RELDMAOC placeholders switched to `absmed=True`; loss-language CIs use `_ABSCI`; fPOC “falls by −” → “changes by −”.
5. **Typography:** Q₁₀ / σₘ / CO₂ unified in SI tables/notes; builder `make_si_tables_v3.py` updated.
6. **Data availability DOI:** no manuscript Zenodo/DOI found in project; **TODO left**; waiting on user. Do not invent.
7. Fig. 4d tundra LM clause — verified.
8. Sun: “random forest”; high-lat vs global CO₂e not nested/additive (PDF does not state mid/low offset).
9. Mineral labels: matches Sun site labels extracted from the same Ito & Wagai map (PHM_AGREE/PHM_NSITES unchanged).
10. GAM 4 °C label; SI Note 1 MAT-support median −43.3 Pg C (`GAMJOINT_GAMNC_40_DSOC_INS`); Intro merged to two questions; Results heading → Spatial decoupling, partitioning and robustness.

## V5 2026-12-06 (t43u) — user full-text polish → Word + Drive

Sources: `user_texts_V5/Main_text_user.txt`, `user_texts_V5/SI_user.txt` (author-polished prose). Parts rebuilt via cite/placeholder mapping; Methods equations recovered from V4 numbered blocks; SI tables still from `make_si_tables_v3.py` for numeric fidelity.

Deliverables: `manuscript_v3/output_docs/Main_text_V5.{docx,md}`, `Supplementary_Information_V5.{docx,md}`; staging `drive_upload_2026-12-06_V5/`.

Abstract trimmed to ≤150 words (user draft was ~163–164). IRD ~2833 (user Discussion shorter than V4). DOI TODO retained (no Zenodo provided). Numbers checked against placeholders; no invented DOI.

