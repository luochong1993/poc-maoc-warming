# Stage 7 interim report (2026-12-01, Asia/Shanghai UTC+8)

Work is in progress. V1 outputs were not overwritten. This file will be updated when the no-BD projection and compilers finish.

## Step 0 verification

Completed earlier this turn in `logs/stage7_verification.md`. ACCESS-ESM1-5 stays in the main 15 (late-century wetting understated, not in the same class as BCC). Proceed with script values, not review rounding. Fig. 5d cold-region ΔfPOC 95% CI includes 0.

## Step 1 code and reruns

New isolated scripts: `pipeline/stage7/`. Outputs: `models_v3/`, `ensembles_v3/`, `proj_revision_v3/`, `summaries_v3/`, `validation_v3/`. `revutil.NUM` is not patched globally.

### Done

- **No-BD retrain + CV + GAM** (`61_train_cv_gam_nobd.py`, wall 88.8 s). 26 features; SoilGrids BD removed; cfvo kept. Full models: `models_v3/xgb_{POC,MAOC}_g_kg_full.json`.
  - Site-grouped 10-fold R²: POC 0.392, MAOC 0.489 (V1 with-BD: 0.394 / 0.498).
  - 200 km: 0.354 / 0.406 (V1 0.358 / 0.416).
  - 500 km: 0.352 / 0.399 (V1 0.317 / 0.412). POC 500 km skill rose after dropping BD.
  - GAM site-OOF R²: 0.167 / 0.316 (unchanged; GAM never used BD).
- **Paired bootstrap NBOOT=200** (`62_paired_bootstrap_nobd.py`, wall 43.7 s) in `ensembles_v3/`.
- **GAM in-support slopes** (`validation_v3/gam_insupport_slopes.json`): training MAT 5th–95th = 1.75 to 23.49 °C. Default partial-response grid is still p2–p98; a wider-grid artefact check remains for figures.
- **Method encoding:** projections use a prevalence-weighted average of three hard one-hot predictions (training prevalences unchanged). Fractional one-hots are no longer written into X.
- **SHAP-weighted non-redundant AOA** (baseline climate lock-in; CS is the sole texture axis; clay, silt, sand, and BD excluded). Threshold = 95th percentile of site leave-one-site-out DI.
  - Inside: 27,028 / 47,808 cells; **65.527 Mkm² (59.6% of 110.001 Mkm²)**; veg-weighted 56.767 of 93.045 Mkm². (V1 unweighted 16-feature AOA was 69.6 Mkm², 63%.)
- **4 °C SSP5-8.5 novelty AOA** (12 GCMs that reach 4 °C; no BCC; same baseline threshold, weights, and site μ/σ):
  - Mean fraction of baseline-inside cells leaving: **0.516 (range 0.408–0.611)**.
  - Mean area_inside / baseline AOA area: **0.541 (0.434–0.647)** → mean 4 °C inside area **35.47 Mkm²**.
  - Tables: `proj_revision_v3/aoa_4C_ssp585_by_gcm.parquet`, `aoa_4C_ssp585_cell.parquet`.
- **14C temperate-humid vs global MAOC** (ISRaD rows joined to WorldClim 0.5° MAT/AI; same hierarchical operator as `71_c14_tau.py`, sm=20‰):
  - Global: exp(μ) **252.4 yr [196.7, 321.9]** (matches V1).
  - Temperate-humid (283 obs, 28 studies, 69 sites): **297.8 yr [234.7, 375.4]**; ratio 1.18; **95% intervals overlap**.
  - Tropical-humid (94 / 9 / 14): 38.1 yr [3.7, 185] — too wide to treat as a precise contrast.
  - Dryland (133 / 11 / 40): 156.5 yr [13.6, 401] — likewise wide.
  - Boreal-polar: 4 obs, 2 studies, 2 sites — **not fitted**. This is a field-wide observational gap.
- **Q10=1.5–2 relaxation-fraction sensitivity** (linear S* 1985→arrival, τ(t)=τ0 Q10^(−ΔT/10), ΔT(arrival)=GWL−0.5 °C; median centre_true among 15 no-BCC SSP5-8.5 members). At **4 °C**, arrival year 2072.5, τ0=252.4 yr:
  - Realized at arrival: Q10=1 **15.5%**; Q10=1.5 **16.9%**; Q10=2 **17.9%**.
  - At arrival+100 yr: 43.1% / 47.3% / 50.5%.
  - Constant τ is a conservative lower bound on the realized fraction. The Q10 effect is modest.
- **Area accounts** (domain identity, independent of no-BD): `summaries_v3/area_accounts_SI_note.md`. 110.001 = HM 86.993 + LM 21.694 + unclassified mineral class 1.314. Veg-weighted 93.073; five land-use classes (HM+LM) 92.076. Nothing in the 1.3 or ~17 Mkm² remainder is dropped from the global 110 integral.
- **Authors/format memo** read (`refs_format/AUTHOR_AND_FORMAT_FROM_USER.md`). Will be applied verbatim when the V2 docx is built. No Classification or Significance Statement. NCC numbered-superscript style kept. Data-availability URL/DOI left as [TODO].

### In flight (do not restart)

- **`63_stream_project_nobd.py`** (pid in `logs/stage7_63.pid`, log `logs/stage7_63.log`), started 14:35 CST after a one-line SHAP API fix (`xgb.Booster.predict(..., pred_contribs=True)`). Method-weighted predicts are ~3× V1, expected wall ~5 h. Baseline full-model stocks already computed (no-BD, method-weighted): **POC 219.70 Pg, MAOC 384.47 Pg, SOC 604.17 Pg** (V1 with-BD: 218.59 / 352.51). The MAOC baseline rose by ~32 Pg after removing BD from the concentration model; report this contrast honestly in the SI with-BD sensitivity. First start clone Δ was exactly 0.
- Watcher `pipeline/stage7/run_after_63.sh` (pid in `logs/stage7_after63.pid`) will, after 63 writes `summaries_v3/member_budgets.csv`, run 65 → 70 → 76 → 80 → 72 → 64 → 69 → 74 into V3 paths only. 69 will re-predict (~hours) with the same no-BD models and method weights.

### Not started (waits on 63 + compilers)

- Step 2 figures under `figures_v3/` (slim Fig. 1, unify 4 °C maps, colour-scale and typography fixes).
- Step 3 V2 manuscript under `manuscript_v3/` (offensive Abstract/Discussion frame; boot×GCM median as the sole main statistic; author/format layout from the memo).
- with-BD V1 remains the labelled SI sensitivity; do not overwrite it.

## Headline numbers still pending

4 °C no-BD boot×GCM median losses, AOA-inside MAOC vs POC, Fig. 5d cancellation, and realized MAOC Pg (not just fractions) require the 63 member loop and `80_derived_numbers_v3.py`.

## Still needing the user later

Only the data/code repository URL and DOI. Authors, funding, contributions, and competing interest are in the memo.
