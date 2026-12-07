# STAGE 4 report — formal training and full-member projection

Generated 2026-11-26 01:07:18 Asia/Shanghai (UTC+8).
Every global or regional number in this report is script output. Paths are given next to the blocks they describe.
Smoke-test OOF and the 65,055 predictable-cell count are not paper results and are not used as the study domain.
No main-text docx and no final main figures were written in this stage. Diagnostic/preview plots are for checking only.

## 1. Locked sample and domain

- Main modelling sample: `/workspace/topic2_POC_MAOC/revision_2026-11-25/covariates/training_table_main_exact1e6_complete.csv` — **3012 rows / 1786 sites / 432 publications**. The 2829/2599 1e-3 sets were not fitted here (sensitivity only).
- Targets: interval-mean log(POC) and log(MAOC). Predictions use three layer interval means, then BD and cfvo integration to 0–30 cm stocks. There is no independent 15–30 cm model.
- NPP is not in the main model. Sun-table pH/CS/BD/HM are not main features. BCC is not excluded. Land use and texture are held fixed. Method dummies on the grid are a training-prevalence mix, also held fixed, so Δ is climate-only.

### Mineral 0–30 cm mask (frozen before projection)
- Definition file: `/workspace/topic2_POC_MAOC/revision_2026-11-25/covariates/domain_mask_definition.json`. Raster/table: `/workspace/topic2_POC_MAOC/revision_2026-11-25/covariates/domain_mask_0p5.parquet`.
- Land-cover fields in `grid_static_v2` are **percent (0–100)**, not 0–1. Main thresholds: vegetated fraction ≥ **10%**, water < **50%**, snow < **50%**, latitude ≥ −60°, mineral = (SOC 0–30 ≤ 120 g/kg **and** 5 km organic-pixel fraction < 0.50).
- Main domain: **47808 cells**, geometric area **110.000634 Mkm²**, vegetation-fraction-weighted area **93.073370 Mkm²** (lc/100 × cell area, then classes rescaled if they sum over 1).
- Predictable cells on the 0.5° grid: 65055 — **not** the study domain (legacy mineral domain was 29,101 cells / 72.40 Mkm²).
- Organic or peat-ish cells excluded from the mineral layer: 6110 (8.355 Mkm²); they remain a sensitivity/exclusion set, not the main mask.
- Sensitivity, legacy-like thresholds (veg ≥ 0.10% and water/snow < 0.5% on the percent scale): 29090 cells, 72.387043 Mkm², veg-weighted 60.969594 Mkm².
- Sensitivity, veg ≥ 10% with the same near-zero water/snow filter (<0.5%): 27836 cells, 69.009687 Mkm², veg-weighted 60.847662 Mkm².
- The main 10%/50% rule is larger than the legacy vegetated mineral area because many mixed-water cells (0.5–50% water) now enter and are weighted by vegetated fractions, not by dominant-label full-cell area. Cropland area uses `lc_crop/100 × area`, not a cropland dominant label.
- Herb + shrub at **baseline** MAT < 0 °C are reassigned to tundra and that classification is frozen under warming (`lc_tundra_baseline`, `lc_shrub_fixed`, `lc_herb_fixed`).

## 2. Cross-validation (all three schemes reported; none was cherry-picked)

Metrics are original-scale concentrations (g/kg) after a log model and a Duan (1983) smear estimated on that fit's training rows only. Outer test folds were not used for hyperparameter search, tree count, or smear. Spatial blocks use kilometres on the sphere (meridian bin width = block km; longitude width = block km / (R cos latitude), wrapped at the date line; polar parallels collapse to one longitude bin). Latitude and longitude were never treated as kilometres.

Source: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries/cv_summary.json`. Fold-level and subset tables: `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation/cv_oof_predictions.csv`, `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation/cv_metrics_by_subset.csv`.

| Scheme | Groups | Splits | Pool | n | R² | RMSE | MAE | bias | mean obs | mean pred |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| site-grouped 10-fold | 1786 | 10 | POC | 3012 | 0.394 | 11.021 | 5.942 | -1.780 | 11.122 | 9.341 |
| site-grouped 10-fold | 1786 | 10 | MAOC | 3012 | 0.498 | 10.276 | 6.324 | -0.749 | 16.137 | 15.388 |
| 200 km spatial block | 618 | 10 | POC | 3012 | 0.358 | 11.342 | 6.303 | -1.832 | 11.122 | 9.289 |
| 200 km spatial block | 618 | 10 | MAOC | 3012 | 0.416 | 11.092 | 7.029 | -0.887 | 16.137 | 15.250 |
| 500 km spatial block | 295 | 10 | POC | 3012 | 0.317 | 11.699 | 6.600 | -1.832 | 11.122 | 9.290 |
| 500 km spatial block | 295 | 10 | MAOC | 3012 | 0.412 | 11.130 | 7.000 | -1.197 | 16.137 | 14.940 |

Training-sample vs site-OOF gap (full-data in-sample minus site-OOF), same units:
- POC: in-sample R²=0.686, RMSE=7.926; site-OOF R²=0.394, RMSE=11.021; **gap R²=0.293, gap RMSE=3.095 g/kg**.
- MAOC: in-sample R²=0.723, RMSE=7.634; site-OOF R²=0.498, RMSE=10.276; **gap R²=0.225, gap RMSE=2.642 g/kg**.

The in-sample/OOF gap is material. Spatial-block R² is lower than site-grouped R² for both pools, as expected if neighbours share unmeasured structure. All three schemes are kept in the record; a higher site-grouped R² is not selected as the paper number.

Site-scheme outer-fold sample sizes (script: `cv_summary.json` → `chosen_params`):

| Fold | n train rows | n test rows | n train sites | n test sites |
|---:|---:|---:|---:|---:|
| 0 | 2710 | 302 | 1613 | 173 |
| 1 | 2710 | 302 | 1611 | 175 |
| 2 | 2711 | 301 | 1608 | 178 |
| 3 | 2711 | 301 | 1606 | 180 |
| 4 | 2711 | 301 | 1606 | 180 |
| 5 | 2711 | 301 | 1606 | 180 |
| 6 | 2711 | 301 | 1606 | 180 |
| 7 | 2711 | 301 | 1606 | 180 |
| 8 | 2711 | 301 | 1606 | 180 |
| 9 | 2711 | 301 | 1606 | 180 |

Selected subset site-OOF metrics (full table in `cv_metrics_by_subset.csv`):

| Subset | Level | Pool | n | R² | RMSE | MAE | bias |
|---|---|---|---:|---:|---:|---:|---:|
| climate_zone | boreal_polar | MAOC | 92 | 0.103 | 17.001 | 11.603 | -3.186 |
| climate_zone | boreal_polar | POC | 92 | 0.412 | 14.709 | 9.922 | -3.154 |
| climate_zone | dryland | MAOC | 936 | 0.381 | 7.088 | 3.905 | -0.781 |
| climate_zone | dryland | POC | 936 | 0.422 | 6.821 | 3.403 | -0.618 |
| climate_zone | temperate_humid | MAOC | 1770 | 0.478 | 11.388 | 7.381 | -0.744 |
| climate_zone | temperate_humid | POC | 1770 | 0.333 | 12.871 | 7.254 | -2.521 |
| climate_zone | tropical_humid | MAOC | 214 | 0.214 | 8.349 | 5.883 | 0.402 |
| climate_zone | tropical_humid | POC | 214 | 0.259 | 6.556 | 4.482 | -0.148 |
| depth_group | bulk_0_30 | MAOC | 255 | 0.569 | 4.973 | 2.639 | -0.002 |
| depth_group | bulk_0_30 | POC | 255 | 0.278 | 6.790 | 2.437 | -0.903 |
| depth_group | deep_15_30_like | MAOC | 5 | -0.929 | 8.675 | 7.666 | 4.467 |
| depth_group | deep_15_30_like | POC | 5 | -23.375 | 18.239 | 16.189 | 0.942 |
| depth_group | other | MAOC | 32 | 0.128 | 8.112 | 6.773 | 3.714 |
| depth_group | other | POC | 32 | 0.182 | 10.526 | 5.973 | -0.755 |
| depth_group | shallow_bot_le_10 | MAOC | 1688 | 0.472 | 11.550 | 7.465 | -1.133 |
| depth_group | shallow_bot_le_10 | POC | 1688 | 0.332 | 13.208 | 7.551 | -2.686 |
| depth_group | upper_bot_10_20 | MAOC | 1032 | 0.442 | 9.026 | 5.347 | -0.467 |
| depth_group | upper_bot_10_20 | POC | 1032 | 0.339 | 7.262 | 4.124 | -0.561 |
| landcover | Cropland | MAOC | 1015 | 0.313 | 7.920 | 4.580 | 0.059 |
| landcover | Cropland | POC | 1015 | 0.277 | 4.194 | 2.455 | -0.156 |
| landcover | Forest | MAOC | 1084 | 0.500 | 10.932 | 7.107 | -1.051 |
| landcover | Forest | POC | 1084 | 0.275 | 15.137 | 9.073 | -3.489 |
| landcover | Grassland | MAOC | 644 | 0.472 | 12.835 | 8.420 | -1.396 |
| landcover | Grassland | POC | 644 | 0.323 | 10.353 | 6.312 | -1.751 |
| landcover | Shrubland | MAOC | 254 | 0.600 | 6.326 | 3.878 | -0.578 |
| landcover | Shrubland | POC | 254 | 0.371 | 9.497 | 4.897 | -0.614 |
| landcover | Tundra | MAOC | 15 | -0.458 | 23.938 | 19.081 | -8.588 |
| landcover | Tundra | POC | 15 | -0.267 | 22.670 | 17.396 | -9.205 |
| lat_zone | boreal_polar | MAOC | 512 | 0.191 | 13.079 | 9.012 | -1.062 |
| lat_zone | boreal_polar | POC | 512 | 0.111 | 20.163 | 12.755 | -7.631 |
| lat_zone | temperate | MAOC | 2173 | 0.558 | 9.824 | 5.844 | -0.748 |
| lat_zone | temperate | POC | 2173 | 0.446 | 8.001 | 4.545 | -0.731 |
| lat_zone | tropical | MAOC | 327 | 0.426 | 7.969 | 5.302 | -0.262 |
| lat_zone | tropical | POC | 327 | 0.499 | 7.543 | 4.557 | 0.410 |

Frozen full-data models used for projection (majority hyper-parameters from the site scheme; ntree = median of that scheme; smear on all 3012 training rows):
- POC: max_depth=4, min_child_weight=10, λ=8.0, α=0.5, n_estimators=225, smear=1.162302; path `/workspace/topic2_POC_MAOC/revision_2026-11-25/models/xgb_POC_g_kg_full.json`.
- MAOC: max_depth=4, min_child_weight=10, λ=8.0, α=0.5, n_estimators=263, smear=1.076422; path `/workspace/topic2_POC_MAOC/revision_2026-11-25/models/xgb_MAOC_g_kg_full.json`.

## 3. GAM / GLMM-style check (not a guarantee of extrapolation)

Site-grouped GAM OOF vs XGB on the same rows (`/workspace/topic2_POC_MAOC/revision_2026-11-25/validation/gam_report.json`):
- POC GAM: n=3012, R²=0.167, RMSE=12.915 g/kg, MAE=7.049 g/kg, bias=-0.365 g/kg
- POC XGB (same rows): n=3012, R²=0.394, RMSE=11.021 g/kg, MAE=5.942 g/kg, bias=-1.780 g/kg
- MAOC GAM: n=3012, R²=0.316, RMSE=11.996 g/kg, MAE=7.620 g/kg, bias=0.239 g/kg
- MAOC XGB (same rows): n=3012, R²=0.498, RMSE=10.276 g/kg, MAE=6.324 g/kg, bias=-0.749 g/kg

A second diagnostic extends the MAT partial-response path from the training minimum to the maximum (not only the 2nd–98th percentiles), holding other features at training medians. That path can leave the joint support; it is a boundary check only.
Source: `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation/gam_report_full_MAT.json`. Plot (diagnostic, not a main figure): `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation/diag_gam_vs_xgb_MAT_fullrange.png`.

Flags raised on the full-MAT path:
- MAOC / Cropland / hot: sign reversal vs GAM (GAM slope=1.382, XGB slope=-0.044)
- MAOC / Cropland / cold: XGB partial response is flat at MAT<=0 (tree-boundary plateau)
- MAOC / Grassland / hot: sign reversal vs GAM (GAM slope=1.855, XGB slope=-0.056)
- MAOC / Grassland / cold: XGB partial response is flat at MAT<=0 (tree-boundary plateau)
- MAOC / Shrubland / hot: sign reversal vs GAM (GAM slope=1.729, XGB slope=-0.039)
- MAOC / Shrubland / cold: XGB partial response is flat at MAT<=0 (tree-boundary plateau)
- MAOC / Forest / hot: sign reversal vs GAM (GAM slope=1.656, XGB slope=-0.040)
- MAOC / Forest / cold: XGB partial response is flat at MAT<=0 (tree-boundary plateau)
- MAOC / Tundra / hot: sign reversal vs GAM (GAM slope=2.785, XGB slope=-0.041)
- MAOC / Tundra / cold: XGB partial response is flat at MAT<=0 (tree-boundary plateau)

**Interpretation (conservative):** XGB is flatter than GAM at climate extremes, and for MAOC the hot-end slope sign disagrees with GAM (GAM rising, XGB slightly falling). XGB also plateaus at MAT ≤ 0 °C for MAOC in every land-cover class — a tree-boundary artefact, not a process measurement. Global projection numbers below are still produced from the frozen XGB models, but they are **not** to be read as a guarantee that the model supports extrapolation into high-latitude or tropical tails. This lowers confidence in global headline claims, especially at those ends. The weaker GAM OOF R² also means a sign disagreement is a warning, not proof that GAM is the truth.

## 4. Paired site bootstrap

- Actual **NBOOT = 200** (100 completed first, then extended to 200; both finished without timeout or disk pressure).
- Shared site-draw sequence for POC and MAOC; index maps keep every layer and repeat of a drawn site. Seed: `default_rng(20261125 + 50000 + boot_index)`. Frozen hyperparameters from the full models. Smear on bootstrap training rows only.
- Manifest: `/workspace/topic2_POC_MAOC/revision_2026-11-25/ensembles/boot_meta.json`. Draws: `/workspace/topic2_POC_MAOC/revision_2026-11-25/ensembles/boot_site_draws.parquet`. Models live under `/workspace/topic2_POC_MAOC/revision_2026-11-25/ensembles`.

## 5. Projection protocol checks

- Cached climate members used: 104 files (all 104). Inventory and missing-member lists are in `projection_summary.json` → `completeness`.
- Baseline (full model, main domain, vegetation-weighted stocks): POC **218.592179 Pg C**, MAOC **352.513133 Pg C**, SOC **571.105312 Pg C**, area-weighted fPOC **0.359176**, stock-weighted fPOC **0.382753**. Source: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries/projection_summary.json`.
- Clone check (baseline climate copied as 'future'): domain-wide max |Δ| = **0.0 kg C m⁻² (POC)** and **0.0 kg C m⁻² (MAOC)**. This is exact zero.
- Capacity identity check: max |Δdeficit + ΔMAOC| = **0.0 kg C m⁻²** with a dummy fixed field C = MAOC_baseline + 1. This is an algebraic identity under fixed capacity, **not** an independent sink finding, and is not reported as a result.
- Units: stock = Σ_layers (conc g/kg × BD g cm⁻³ × thickness cm × (1 − cfvo/100) / 100) → kg C m⁻²; Pg C = Σ (stock × area_km²) × 10⁻⁶. Land-use budgets use (lc fraction / 100) × cell area.
- Paired subtraction is same-member future minus same-member baseline. Map percentiles are from those paired deltas. GWL windows keep `centre_true` (includes 2091 for two clipped SSP2-4.5 cases) and `centre_clim2090_or_cached` (2090 in those two cases). See `audit/gwl_dates_original_vs_cached.csv`.

### Member completeness (do not fill gaps, do not stitch a continuous SSP2-4.5 3–4 °C headline)

| SSP | GWL | n members | missing GCMs | Role |
|---|---:|---:|---|---|
| ssp585 | 1.5 °C | 16 | none | main |
| ssp585 | 2.0 °C | 16 | none | main |
| ssp585 | 3.0 °C | 16 | none | main |
| ssp585 | 4.0 °C | 12 | BCC-CSM2-MR, INM-CM5-0, MIROC6, MPI-ESM1-2-HR | sensitivity only; do not stitch into a continuous main conclusion |
| ssp245 | 1.5 °C | 16 | none | sensitivity scenario |
| ssp245 | 2.0 °C | 16 | none | sensitivity scenario |
| ssp245 | 3.0 °C | 10 | ACCESS-ESM1-5, BCC-CSM2-MR, INM-CM5-0, MIROC6, MPI-ESM1-2-HR, MRI-ESM2-0 | sensitivity only; do not stitch into a continuous main conclusion |
| ssp245 | 4.0 °C | 2 | ACCESS-CM2, ACCESS-ESM1-5, BCC-CSM2-MR, CMCC-ESM2, CNRM-CM6-1, CNRM-ESM2-1, EC-Earth3-Veg-LR, GISS-E2-1-G, HadGEM3-GC31-LL, INM-CM5-0, IPSL-CM6A-LR, MIROC6, MPI-ESM1-2-HR, MRI-ESM2-0 | sensitivity only; do not stitch into a continuous main conclusion |

## 6. Global and regional absolute / relative losses

Equal-weight member ensembles. Main text candidate is SSP5-8.5 (all available members, BCC included). SSP2-4.5 is sensitivity. SSP2-4.5 3 °C (10 members) and 4 °C (2 members) are incomplete and **must not** be drawn as a continuous warming curve in the main argument. SSP5-8.5 4 °C is missing four GCMs (including BCC); it is still shown, with that caveat.
Source: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries/projection_summary.json` ensemble_summaries, themselves aggregated from `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries/member_budgets.csv`.

| SSP | GWL | n | dPOC mean (p10, p90) Pg C | dMAOC mean (p10, p90) Pg C | dSOC mean Pg C | rel POC mean (p10, p90) | rel MAOC mean (p10, p90) | ΔfPOC area mean | ΔfPOC stock mean | POC share of dSOC |
|---|---:|---:|---|---|---|---|---|---|---|---|
| ssp585 | 1.5 °C | 16 | -10.573 (-11.893, -9.000) | -9.575 (-13.748, -7.761) | -20.148 | -4.84% (-5.44, -4.12) | -2.72% (-3.90, -2.20) | -0.0037 | -0.0052 | 0.7491 |
| ssp585 | 2.0 °C | 16 | -14.550 (-15.742, -12.785) | -13.916 (-18.432, -10.913) | -28.466 | -6.66% (-7.20, -5.85) | -3.95% (-5.23, -3.10) | -0.0046 | -0.0067 | 0.5347 |
| ssp585 | 3.0 °C | 16 | -22.321 (-24.731, -19.692) | -22.905 (-29.311, -18.784) | -45.226 | -10.21% (-11.31, -9.01) | -6.50% (-8.31, -5.33) | -0.0059 | -0.0095 | 0.4997 |
| ssp585 | 4.0 °C | 12 | -30.057 (-31.641, -27.939) | -32.290 (-37.933, -28.515) | -62.348 | -13.75% (-14.47, -12.78) | -9.16% (-10.76, -8.09) | -0.0069 | -0.0122 | 0.4838 |
| ssp245 | 1.5 °C | 16 | -10.155 (-11.142, -8.680) | -9.113 (-12.841, -7.106) | -19.268 | -4.65% (-5.10, -3.97) | -2.59% (-3.64, -2.02) | -0.0036 | -0.0050 | 0.7270 |
| ssp245 | 2.0 °C | 16 | -14.145 (-15.612, -12.182) | -13.305 (-17.345, -11.614) | -27.450 | -6.47% (-7.14, -5.57) | -3.77% (-4.92, -3.29) | -0.0046 | -0.0067 | 0.5428 |
| ssp245 | 3.0 °C | 10 | -21.461 (-22.554, -19.525) | -21.970 (-27.014, -17.826) | -43.431 | -9.82% (-10.32, -8.93) | -6.23% (-7.66, -5.06) | -0.0058 | -0.0092 | 0.4955 |
| ssp245 | 4.0 °C | 2 | -30.595 (-31.406, -29.784) | -30.301 (-33.198, -27.403) | -60.896 | -14.00% (-14.37, -13.63) | -8.60% (-9.42, -7.77) | -0.0075 | -0.0143 | 0.5041 |

Two-pool shares are **not** clipped to 1:1. A share near one half is an outcome, not a constraint.

### BCC sensitivity (members with vs without BCC-CSM2-MR)

| SSP | GWL | dPOC all / no BCC (Pg C) | dMAOC all / no BCC (Pg C) | n all / n no BCC |
|---|---:|---|---|---|
| ssp585 | 1.5 °C | -10.573 / -10.594 | -9.575 / -10.745 | 16 / 15 |
| ssp585 | 2.0 °C | -14.550 / -14.534 | -13.916 / -14.953 | 16 / 15 |
| ssp585 | 3.0 °C | -22.321 / -22.281 | -22.905 / -23.818 | 16 / 15 |
| ssp585 | 4.0 °C | -30.057 / -30.057 | -32.290 / -32.290 | 12 / 12 |
| ssp245 | 1.5 °C | -10.155 / -10.167 | -9.113 / -10.223 | 16 / 15 |
| ssp245 | 2.0 °C | -14.145 / -14.163 | -13.305 / -14.351 | 16 / 15 |
| ssp245 | 3.0 °C | -21.461 / -21.461 | -21.970 / -21.970 | 10 / 10 |
| ssp245 | 4.0 °C | -30.595 / -30.595 | -30.301 / -30.301 | 2 / 2 |

Regional and land-cover tables are in section 6b (from `post_aggregate.json`).

## 7. AOA (fixed baseline support)

- Method: site-level means of baseline climate + thickness-weighted 0–30 cm SoilGrids features, standardized on training sites; grid DI = Euclidean 1-NN to those sites; threshold = 95th percentile of leave-one-site-out training DI. The mask is computed once on baseline features and **held fixed**. Source: `/workspace/topic2_POC_MAOC/revision_2026-11-25/proj_revision/aoa_fixed_support.parquet` and `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries/projection_summary.json`.
- Inside AOA: 29305 cells, 69.604878 Mkm² geometric, 59.781902 Mkm² vegetation-weighted.
- Outside AOA: 18503 cells, 40.395757 Mkm² geometric, 33.263035 Mkm² vegetation-weighted.
- AOA area is not converted to carbon loss. Inside/outside figures below are paired Δ on that fixed support.

| SSP | GWL | dPOC inside (mean Pg C) | dMAOC inside | dPOC outside | dMAOC outside |
|---|---:|---:|---:|---:|---:|
| ssp585 | 1.5 °C | -4.408 | -7.527 | -6.165 | -2.048 |
| ssp585 | 2.0 °C | -6.067 | -10.740 | -8.483 | -3.176 |
| ssp585 | 3.0 °C | -9.240 | -17.013 | -13.080 | -5.893 |
| ssp585 | 4.0 °C | -12.130 | -23.523 | -17.927 | -8.767 |
| ssp245 | 1.5 °C | -4.234 | -7.152 | -5.920 | -1.961 |
| ssp245 | 2.0 °C | -5.867 | -10.209 | -8.279 | -3.096 |
| ssp245 | 3.0 °C | -8.974 | -16.297 | -12.487 | -5.672 |
| ssp245 | 4.0 °C | -12.047 | -21.962 | -18.547 | -8.339 |

Whether the qualitative conclusion (sign of global POC and MAOC loss; direction of ΔfPOC) holds inside AOA is stated from these ensemble means: if inside-AOA dPOC and dMAOC keep the same sign as the domain-wide means, the direction is not an artefact of unsupported cells. Check the table rather than assuming it.

## 6b. Global and regional losses with 95% intervals and sign agreement

Script: `pipeline/65_post_aggregate.py` → `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries/post_aggregate.json`. Inputs: `summaries/member_budgets.csv`, `proj_revision/boot_globals/*.parquet` (per-boot sums, each boot paired with its own bootstrap baseline), `proj_revision/members/*_cell_delta.parquet`.
Intervals: **GCM 95%** = 2.5–97.5 percentile of full-model member Δ; **pooled boot×GCM 95%** = 2.5–97.5 percentile over all member × bootstrap Δ (equal member weight). Sign = members with negative full-model Δ / members. Units Pg C; relative = Δ / same-subset baseline.

### Global (domain_main)

| SSP | GWL | n | ΔPOC mean | GCM 95% | boot×GCM 95% | sign(−) | ΔMAOC mean | GCM 95% | boot×GCM 95% | sign(−) |
|---|---:|---:|---:|---|---|---|---:|---|---|---|
| ssp585 | 1.5 °C | 16 | -10.57 | [-13.29, -8.82] | [-16.60, -3.17] | 16/16 | -9.58 | [-14.11, 2.33] | [-18.44, 11.43] | 15/16 |
| ssp585 | 2.0 °C | 16 | -14.55 | [-16.73, -11.48] | [-21.71, -4.60] | 16/16 | -13.92 | [-18.85, -2.84] | [-23.99, 4.86] | 15/16 |
| ssp585 | 3.0 °C | 16 | -22.32 | [-25.80, -19.46] | [-31.40, -7.50] | 16/16 | -22.91 | [-29.72, -12.74] | [-36.47, -5.85] | 16/16 |
| ssp585 | 4.0 °C | 12 | -30.06 | [-31.95, -26.30] | [-39.56, -10.17] | 12/12 | -32.29 | [-38.31, -25.80] | [-47.50, -20.68] | 12/12 |
| ssp245 | 1.5 °C | 16 | -10.15 | [-12.81, -8.52] | [-15.92, -3.14] | 16/16 | -9.11 | [-13.17, 2.33] | [-17.12, 10.97] | 15/16 |
| ssp245 | 2.0 °C | 16 | -14.15 | [-16.82, -12.09] | [-21.13, -4.54] | 16/16 | -13.31 | [-18.00, -2.84] | [-23.04, 5.69] | 15/16 |
| ssp245 | 3.0 °C | 10 | -21.46 | [-25.28, -17.64] | [-30.23, -7.28] | 10/10 | -21.97 | [-27.74, -17.83] | [-34.10, -14.05] | 10/10 |
| ssp245 | 4.0 °C | 2 | -30.59 | [-31.56, -29.63] | [-40.67, -10.63] | 2/2 | -30.30 | [-33.74, -26.86] | [-45.71, -20.08] | 2/2 |

| SSP | GWL | rel POC mean [boot×GCM 95%] | rel MAOC mean [boot×GCM 95%] | rel SOC mean [boot×GCM 95%] | POC share of ΔSOC median (min–max), unclipped |
|---|---:|---|---|---|---|
| ssp585 | 1.5 °C | -4.84% [-7.60, -1.56]% | -2.72% [-5.11, 3.18]% | -3.53% [-5.65, 0.64]% | 0.498 (0.445–4.490) |
| ssp585 | 2.0 °C | -6.66% [-9.94, -2.26]% | -3.95% [-6.69, 1.37]% | -4.98% [-7.28, -1.08]% | 0.490 (0.439–1.124) |
| ssp585 | 3.0 °C | -10.21% [-14.00, -3.73]% | -6.50% [-10.13, -1.65]% | -7.92% [-10.74, -3.91]% | 0.478 (0.424–0.713) |
| ssp585 | 4.0 °C | -13.75% [-17.79, -5.07]% | -9.16% [-13.05, -5.74]% | -10.92% [-13.79, -6.69]% | 0.477 (0.429–0.561) |
| ssp245 | 1.5 °C | -4.65% [-7.31, -1.56]% | -2.59% [-4.74, 3.06]% | -3.37% [-5.33, 0.53]% | 0.507 (0.449–4.110) |
| ssp245 | 2.0 °C | -6.47% [-9.61, -2.25]% | -3.77% [-6.43, 1.58]% | -4.81% [-7.09, -0.88]% | 0.504 (0.439–1.208) |
| ssp245 | 3.0 °C | -9.82% [-13.69, -3.65]% | -6.23% [-9.49, -3.97]% | -7.60% [-10.33, -4.51]% | 0.489 (0.439–0.554) |
| ssp245 | 4.0 °C | -14.00% [-18.50, -5.23]% | -8.60% [-12.43, -5.54]% | -10.66% [-13.54, -6.32]% | 0.504 (0.482–0.526) |

### ΔfPOC, area-weighted and stock-weighted

| SSP | GWL | ΔfPOC area mean [boot×GCM 95%] | rel. change | sign(−) | ΔfPOC stock mean [boot×GCM 95%] | rel. change | sign(−) |
|---|---:|---|---|---|---|---|---|
| ssp585 | 1.5 °C | -0.0037 [-0.0135, 0.0027] | -1.02% | 16/16 | -0.0052 [-0.0179, 0.0035] | -1.35% | 16/16 |
| ssp585 | 2.0 °C | -0.0046 [-0.0142, 0.0039] | -1.29% | 16/16 | -0.0067 [-0.0185, 0.0051] | -1.75% | 16/16 |
| ssp585 | 3.0 °C | -0.0059 [-0.0173, 0.0068] | -1.66% | 16/16 | -0.0095 [-0.0222, 0.0084] | -2.48% | 16/16 |
| ssp585 | 4.0 °C | -0.0069 [-0.0189, 0.0088] | -1.93% | 12/12 | -0.0122 [-0.0245, 0.0118] | -3.18% | 12/12 |
| ssp245 | 1.5 °C | -0.0036 [-0.0132, 0.0024] | -0.99% | 16/16 | -0.0050 [-0.0176, 0.0033] | -1.31% | 16/16 |
| ssp245 | 2.0 °C | -0.0046 [-0.0140, 0.0035] | -1.28% | 16/16 | -0.0067 [-0.0185, 0.0046] | -1.74% | 16/16 |
| ssp245 | 3.0 °C | -0.0058 [-0.0154, 0.0055] | -1.61% | 10/10 | -0.0092 [-0.0189, 0.0071] | -2.40% | 10/10 |
| ssp245 | 4.0 °C | -0.0075 [-0.0187, 0.0070] | -2.08% | 2/2 | -0.0143 [-0.0249, 0.0090] | -3.73% | 2/2 |

### Per-cell GCM sign agreement (vegetation-weighted area share with ≥80% of members agreeing)

| SSP | GWL | n | POC ≥80% negative | POC ≥80% positive | POC no agreement | MAOC ≥80% negative | MAOC ≥80% positive | MAOC no agreement |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ssp585 | 1.5 °C | 16 | 45.3% | 19.5% | 35.3% | 48.1% | 17.9% | 34.0% |
| ssp585 | 2.0 °C | 16 | 49.0% | 19.1% | 31.8% | 52.9% | 17.3% | 29.8% |
| ssp585 | 3.0 °C | 16 | 53.6% | 17.5% | 28.9% | 59.6% | 14.9% | 25.5% |
| ssp585 | 4.0 °C | 12 | 58.3% | 16.5% | 25.2% | 65.0% | 12.8% | 22.2% |
| ssp245 | 1.5 °C | 16 | 44.8% | 19.5% | 35.6% | 47.6% | 18.3% | 34.1% |
| ssp245 | 2.0 °C | 16 | 48.6% | 19.1% | 32.2% | 52.4% | 17.5% | 30.1% |
| ssp245 | 3.0 °C | 10 | 56.2% | 20.4% | 23.4% | 62.3% | 17.1% | 20.7% |
| ssp245 | 4.0 °C | 2 | 60.5% | 22.2% | 17.4% | 67.2% | 17.1% | 15.7% |

### BCC exclusion sensitivity (16 vs 15 members; only where BCC exists — BCC has no SSP5-8.5 4 °C or SSP2-4.5 ≥3 °C member)

| SSP | GWL | ΔPOC all (n) / no-BCC (n) | ΔMAOC all / no-BCC | rel MAOC all / no-BCC | BCC member ΔPOC, ΔMAOC |
|---|---:|---|---|---|---|
| ssp585 | 1.5 °C | -10.573 (16) / -10.594 (15) | -9.575 / -10.745 | -2.72% / -3.05% | -10.252, 7.968 |
| ssp585 | 2.0 °C | -14.550 (16) / -14.534 (15) | -13.916 / -14.953 | -3.95% / -4.24% | -14.784, 1.627 |
| ssp585 | 3.0 °C | -22.321 (16) / -22.281 (15) | -22.905 / -23.818 | -6.50% / -6.76% | -22.910, -9.221 |
| ssp245 | 1.5 °C | -10.155 (16) / -10.167 (15) | -9.113 / -10.223 | -2.59% / -2.90% | -9.966, 7.541 |
| ssp245 | 2.0 °C | -14.145 (16) / -14.163 (15) | -13.305 / -14.351 | -3.77% / -4.07% | -13.875, 2.391 |

BCC climate-field facts (`pipeline/66_bcc_diagnosis.py` → `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation/bcc_member_diagnosis.json`; vegetation-area-weighted means over domain_main, future minus WorldClim baseline):

| SSP | GWL | BCC ΔMAP mm | other members ΔMAP mean [min, max] mm | BCC rank (1=wettest) | BCC ΔMAT °C | others ΔMAT mean | BCC Δ(PET−MAP) mm | others mean |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| ssp585 | 1.5 °C | 337.8 | 19.2 [2.3, 36.7] | 1/16 | 1.72 | 1.68 | -275.5 | 35.0 |
| ssp585 | 2.0 °C | 332.7 | 24.4 [7.1, 46.5] | 1/16 | 2.47 | 2.33 | -244.8 | 51.0 |
| ssp585 | 3.0 °C | 331.7 | 31.1 [-3.5, 67.1] | 1/16 | 3.84 | 3.68 | -195.3 | 89.4 |
| ssp245 | 1.5 °C | 340.4 | 18.6 [8.2, 39.4] | 1/16 | 1.72 | 1.61 | -276.6 | 33.4 |
| ssp245 | 2.0 °C | 339.3 | 24.5 [6.7, 48.1] | 1/16 | 2.40 | 2.27 | -249.5 | 49.4 |

- ssp585_3.0 BCC ΔMAOC by climate zone (Pg C): boreal_polar +0.85, dryland -3.17, temperate_humid -6.63, tropical_humid -0.26.
- ssp245_1.5 BCC ΔMAOC by climate zone (Pg C): boreal_polar +2.49, dryland +1.68, temperate_humid -0.25, tropical_humid +3.63.
- ssp245_2.0 BCC ΔMAOC by climate zone (Pg C): boreal_polar +2.09, dryland +0.03, temperate_humid -2.31, tropical_humid +2.58.

Facts only: BCC's domain-mean ΔMAP is roughly +330–340 mm at every GWL and in both SSPs (others: tens of mm), with near-typical ΔMAT, so its moisture deficit falls instead of rising. The size barely changes with warming level, which is consistent with a wet offset in the cached BCC fields rather than a warming-scaled signal; this was not tested further here. Its positive or weaker MAOC Δ tracks that wetter climate. BCC stays in the main ensemble per the locked decision; a source check of the BCC precipitation fields (cf. `covariates/bcc_bioclim_qc_existing_0p5.csv`) is recommended before wording.

BCC is retained in the main ensemble (locked decision). Where its MAOC sign differs from the other members it should get a climate-field QC check before wording, not removal.

### Climate zones (MAT/AI: boreal_polar MAT<0 °C; dryland AI<0.65; tropical_humid MAT≥20 °C & AI≥0.65; temperate_humid otherwise), SSP5-8.5

| SSP | GWL | Zone | baseline POC / MAOC Pg | ΔPOC mean [boot×GCM 95%] sign(−) | ΔMAOC mean [boot×GCM 95%] sign(−) | rel POC | rel MAOC |
|---|---:|---|---|---|---|---|---|
| ssp585 | 1.5 °C | boreal_polar | 71.81 / 73.12 | -6.78 [-10.48, 0.15] 16/16 | -0.74 [-3.62, 2.52] 15/16 | -9.44% | -1.01% |
| ssp585 | 1.5 °C | dryland | 40.40 / 84.50 | -1.86 [-2.56, 0.64] 15/16 | -3.38 [-5.44, 3.52] 15/16 | -4.61% | -4.00% |
| ssp585 | 1.5 °C | temperate_humid | 59.03 / 114.55 | -0.99 [-3.17, 0.27] 16/16 | -4.78 [-8.96, 0.99] 15/16 | -1.69% | -4.17% |
| ssp585 | 1.5 °C | tropical_humid | 47.36 / 80.35 | -0.94 [-5.49, 1.01] 15/16 | -0.69 [-3.03, 5.10] 15/16 | -1.98% | -0.85% |
| ssp585 | 2.0 °C | boreal_polar | 71.81 / 73.12 | -9.16 [-13.29, 0.09] 16/16 | -1.21 [-5.11, 2.01] 15/16 | -12.76% | -1.65% |
| ssp585 | 2.0 °C | dryland | 40.40 / 84.50 | -2.65 [-3.50, -0.17] 16/16 | -4.79 [-7.28, 1.61] 16/16 | -6.57% | -5.67% |
| ssp585 | 2.0 °C | temperate_humid | 59.03 / 114.55 | -1.39 [-3.83, 0.17] 16/16 | -6.79 [-11.36, -1.77] 16/16 | -2.36% | -5.93% |
| ssp585 | 2.0 °C | tropical_humid | 47.36 / 80.35 | -1.34 [-6.97, 0.40] 15/16 | -1.13 [-4.30, 4.07] 15/16 | -2.84% | -1.41% |
| ssp585 | 3.0 °C | boreal_polar | 71.81 / 73.12 | -14.21 [-19.42, -0.45] 16/16 | -2.41 [-8.50, 1.13] 15/16 | -19.79% | -3.30% |
| ssp585 | 3.0 °C | dryland | 40.40 / 84.50 | -4.20 [-5.30, -1.49] 16/16 | -7.61 [-10.71, -1.25] 16/16 | -10.40% | -9.01% |
| ssp585 | 3.0 °C | temperate_humid | 59.03 / 114.55 | -2.03 [-4.96, -0.04] 16/16 | -10.40 [-15.67, -5.84] 16/16 | -3.44% | -9.08% |
| ssp585 | 3.0 °C | tropical_humid | 47.36 / 80.35 | -1.87 [-9.32, 0.28] 15/16 | -2.49 [-7.29, 2.06] 16/16 | -3.96% | -3.10% |
| ssp585 | 4.0 °C | boreal_polar | 71.81 / 73.12 | -19.34 [-24.67, -1.06] 12/12 | -3.91 [-11.63, 0.36] 12/12 | -26.94% | -5.34% |
| ssp585 | 4.0 °C | dryland | 40.40 / 84.50 | -5.68 [-6.82, -3.06] 12/12 | -10.19 [-12.96, -5.03] 12/12 | -14.05% | -12.06% |
| ssp585 | 4.0 °C | temperate_humid | 59.03 / 114.55 | -2.78 [-6.02, -0.52] 12/12 | -14.05 [-19.92, -10.01] 12/12 | -4.71% | -12.26% |
| ssp585 | 4.0 °C | tropical_humid | 47.36 / 80.35 | -2.26 [-10.87, 0.28] 12/12 | -4.15 [-10.22, -0.03] 12/12 | -4.77% | -5.16% |

### Latitude bands (tropical |lat|<23.5°, temperate, boreal_polar |lat|≥50°), SSP5-8.5

| SSP | GWL | Band | baseline POC / MAOC Pg | ΔPOC mean [boot×GCM 95%] sign(−) | ΔMAOC mean [boot×GCM 95%] sign(−) | rel POC | rel MAOC |
|---|---:|---|---|---|---|---|---|
| ssp585 | 1.5 °C | boreal_polar | 84.32 / 95.51 | -6.46 [-10.90, 0.15] 16/16 | -1.31 [-5.18, 3.91] 15/16 | -7.66% | -1.37% |
| ssp585 | 1.5 °C | temperate | 68.57 / 138.26 | -2.53 [-3.50, -0.31] 16/16 | -6.61 [-10.44, 0.96] 16/16 | -3.69% | -4.78% |
| ssp585 | 1.5 °C | tropical | 65.70 / 118.74 | -1.58 [-6.41, 1.57] 15/16 | -1.65 [-4.72, 6.75] 15/16 | -2.41% | -1.39% |
| ssp585 | 2.0 °C | boreal_polar | 84.32 / 95.51 | -8.78 [-13.57, 0.21] 16/16 | -2.04 [-6.87, 2.96] 15/16 | -10.41% | -2.14% |
| ssp585 | 2.0 °C | temperate | 68.57 / 138.26 | -3.51 [-4.72, -1.34] 16/16 | -9.27 [-13.36, -3.00] 16/16 | -5.12% | -6.71% |
| ssp585 | 2.0 °C | tropical | 65.70 / 118.74 | -2.26 [-8.16, 0.39] 15/16 | -2.60 [-6.60, 5.25] 15/16 | -3.44% | -2.19% |
| ssp585 | 3.0 °C | boreal_polar | 84.32 / 95.51 | -13.54 [-19.15, 0.01] 16/16 | -3.52 [-10.43, 1.73] 15/16 | -16.06% | -3.68% |
| ssp585 | 3.0 °C | temperate | 68.57 / 138.26 | -5.31 [-6.98, -2.61] 16/16 | -14.25 [-19.36, -9.01] 16/16 | -7.74% | -10.30% |
| ssp585 | 3.0 °C | tropical | 65.70 / 118.74 | -3.47 [-11.14, -0.55] 16/16 | -5.14 [-11.04, 2.37] 16/16 | -5.29% | -4.33% |
| ssp585 | 4.0 °C | boreal_polar | 84.32 / 95.51 | -18.21 [-24.09, -0.14] 12/12 | -5.31 [-13.74, -0.40] 12/12 | -21.60% | -5.56% |
| ssp585 | 4.0 °C | temperate | 68.57 / 138.26 | -7.14 [-9.09, -4.11] 12/12 | -18.96 [-23.92, -14.49] 12/12 | -10.42% | -13.71% |
| ssp585 | 4.0 °C | tropical | 65.70 / 118.74 | -4.71 [-13.50, -1.24] 12/12 | -8.02 [-15.11, -1.13] 12/12 | -7.16% | -6.76% |

### Land cover (fixed baseline fractions × cell area; tundra = herb+shrub at baseline MAT<0), SSP5-8.5

| SSP | GWL | Class | baseline POC / MAOC Pg | ΔPOC mean [boot×GCM 95%] sign(−) | ΔMAOC mean [boot×GCM 95%] sign(−) | rel POC | rel MAOC |
|---|---:|---|---|---|---|---|---|
| ssp585 | 1.5 °C | Forest | 130.52 / 177.87 | -6.11 [-10.91, -1.30] 16/16 | -4.00 [-9.00, 7.03] 15/16 | -4.68% | -2.25% |
| ssp585 | 1.5 °C | Shrubland | 13.40 / 24.95 | -0.70 [-0.92, 0.30] 15/16 | -0.96 [-1.50, 1.19] 15/16 | -5.25% | -3.86% |
| ssp585 | 1.5 °C | Grassland | 16.18 / 31.43 | -0.62 [-1.05, -0.07] 16/16 | -1.43 [-2.58, 0.84] 15/16 | -3.81% | -4.56% |
| ssp585 | 1.5 °C | Cropland | 29.77 / 89.84 | -0.69 [-1.43, 0.27] 15/16 | -2.94 [-5.13, 1.85] 15/16 | -2.31% | -3.27% |
| ssp585 | 1.5 °C | Tundra | 28.72 / 28.42 | -2.45 [-3.96, 0.01] 16/16 | -0.24 [-1.31, 0.82] 15/16 | -8.54% | -0.86% |
| ssp585 | 2.0 °C | Forest | 130.52 / 177.87 | -8.21 [-13.87, -1.95] 16/16 | -5.91 [-11.87, 4.22] 15/16 | -6.29% | -3.32% |
| ssp585 | 2.0 °C | Shrubland | 13.40 / 24.95 | -1.01 [-1.25, -0.04] 16/16 | -1.36 [-2.01, 0.59] 15/16 | -7.53% | -5.45% |
| ssp585 | 2.0 °C | Grassland | 16.18 / 31.43 | -0.88 [-1.39, -0.34] 16/16 | -2.00 [-3.29, -0.02] 16/16 | -5.46% | -6.36% |
| ssp585 | 2.0 °C | Cropland | 29.77 / 89.84 | -0.96 [-1.88, 0.03] 15/16 | -4.21 [-6.58, -0.00] 16/16 | -3.22% | -4.68% |
| ssp585 | 2.0 °C | Tundra | 28.72 / 28.42 | -3.49 [-5.31, -0.03] 16/16 | -0.44 [-1.89, 0.63] 15/16 | -12.14% | -1.56% |
| ssp585 | 3.0 °C | Forest | 130.52 / 177.87 | -11.97 [-18.95, -2.99] 16/16 | -10.12 [-18.36, -1.01] 16/16 | -9.17% | -5.69% |
| ssp585 | 3.0 °C | Shrubland | 13.40 / 24.95 | -1.59 [-1.90, -0.53] 16/16 | -2.11 [-2.93, -0.27] 16/16 | -11.87% | -8.45% |
| ssp585 | 3.0 °C | Grassland | 16.18 / 31.43 | -1.35 [-1.97, -0.69] 16/16 | -3.00 [-4.63, -1.31] 16/16 | -8.33% | -9.55% |
| ssp585 | 3.0 °C | Cropland | 29.77 / 89.84 | -1.43 [-2.63, -0.18] 16/16 | -6.75 [-9.88, -2.66] 16/16 | -4.82% | -7.52% |
| ssp585 | 3.0 °C | Tundra | 28.72 / 28.42 | -5.98 [-8.45, -0.21] 16/16 | -0.92 [-3.21, 0.33] 15/16 | -20.82% | -3.23% |
| ssp585 | 4.0 °C | Forest | 130.52 / 177.87 | -15.20 [-23.06, -3.90] 12/12 | -14.62 [-24.20, -7.77] 12/12 | -11.64% | -8.22% |
| ssp585 | 4.0 °C | Shrubland | 13.40 / 24.95 | -2.11 [-2.43, -1.19] 12/12 | -2.80 [-3.64, -1.70] 12/12 | -15.75% | -11.22% |
| ssp585 | 4.0 °C | Grassland | 16.18 / 31.43 | -1.78 [-2.46, -1.02] 12/12 | -3.87 [-5.40, -2.53] 12/12 | -10.97% | -12.30% |
| ssp585 | 4.0 °C | Cropland | 29.77 / 89.84 | -1.95 [-3.30, -0.56] 12/12 | -9.44 [-12.71, -6.20] 12/12 | -6.56% | -10.51% |
| ssp585 | 4.0 °C | Tundra | 28.72 / 28.42 | -9.02 [-11.53, -0.40] 12/12 | -1.57 [-4.59, -0.27] 12/12 | -31.41% | -5.52% |

HM/LM (high/low mineral-protection) split: **not available** this round — p_HM was not frozen as a projection feature.

### AOA (fixed baseline support), paired Δ inside vs outside



| SSP | GWL | Support | baseline POC / MAOC Pg | ΔPOC mean [boot×GCM 95%] sign(−) | ΔMAOC mean [boot×GCM 95%] sign(−) | rel POC | rel MAOC |
|---|---:|---|---|---|---|---|---|
| ssp585 | 1.5 °C | AOA inside | 122.41 / 224.44 | -4.41 [-7.92, -1.64] 16/16 | -7.53 [-13.63, 6.82] 15/16 | -3.60% | -3.35% |
| ssp585 | 1.5 °C | AOA outside | 96.18 / 128.08 | -6.16 [-9.31, -1.02] 16/16 | -2.05 [-4.97, 4.78] 15/16 | -6.41% | -1.60% |
| ssp585 | 2.0 °C | AOA inside | 122.41 / 224.44 | -6.07 [-10.45, -2.60] 16/16 | -10.74 [-17.63, 2.17] 16/16 | -4.96% | -4.79% |
| ssp585 | 2.0 °C | AOA outside | 96.18 / 128.08 | -8.48 [-12.15, -1.42] 16/16 | -3.18 [-6.94, 3.00] 15/16 | -8.82% | -2.48% |
| ssp585 | 3.0 °C | AOA inside | 122.41 / 224.44 | -9.24 [-15.05, -4.16] 16/16 | -17.01 [-26.00, -5.03] 16/16 | -7.55% | -7.58% |
| ssp585 | 3.0 °C | AOA outside | 96.18 / 128.08 | -13.08 [-17.54, -2.43] 16/16 | -5.89 [-11.32, -0.62] 16/16 | -13.60% | -4.60% |
| ssp585 | 4.0 °C | AOA inside | 122.41 / 224.44 | -12.13 [-18.89, -5.76] 12/12 | -23.52 [-33.29, -16.03] 12/12 | -9.91% | -10.48% |
| ssp585 | 4.0 °C | AOA outside | 96.18 / 128.08 | -17.93 [-22.37, -3.53] 12/12 | -8.77 [-15.23, -4.07] 12/12 | -18.64% | -6.85% |

### Study domain: domain_main vs sensitivity sub-domains (decision left to the parent)

| SSP | GWL | Domain | baseline POC / MAOC Pg (member mean) | ΔPOC mean [boot×GCM 95%] | ΔMAOC mean [boot×GCM 95%] | rel POC | rel MAOC | rel SOC |
|---|---:|---|---|---|---|---|---|---|
| ssp585 | 1.5 °C | domain_main (47,808 cells) | 218.59 / 352.51 | -10.57 [-16.60, -3.17] | -9.58 [-18.44, 11.43] | -4.84% | -2.72% | -3.53% |
| ssp585 | 1.5 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.93 / 212.34 | -5.31 [-9.04, -1.88] | -6.05 [-11.20, 7.21] | -4.18% | -2.85% | -3.35% |
| ssp585 | 2.0 °C | domain_main (47,808 cells) | 218.59 / 352.51 | -14.55 [-21.71, -4.60] | -13.92 [-23.99, 4.86] | -6.66% | -3.95% | -4.98% |
| ssp585 | 2.0 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.93 / 212.34 | -7.53 [-12.06, -2.86] | -8.81 [-14.66, 3.05] | -5.93% | -4.15% | -4.82% |
| ssp585 | 3.0 °C | domain_main (47,808 cells) | 218.59 / 352.51 | -22.32 [-31.40, -7.50] | -22.91 [-36.47, -5.85] | -10.21% | -6.50% | -7.92% |
| ssp585 | 3.0 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.93 / 212.34 | -12.12 [-17.60, -4.74] | -14.59 [-22.44, -3.57] | -9.55% | -6.87% | -7.87% |
| ssp585 | 4.0 °C | domain_main (47,808 cells) | 218.59 / 352.51 | -30.06 [-39.56, -10.17] | -32.29 [-47.50, -20.68] | -13.75% | -9.16% | -10.92% |
| ssp585 | 4.0 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.93 / 212.34 | -16.89 [-22.63, -6.83] | -20.57 [-29.40, -13.27] | -13.31% | -9.69% | -11.04% |
| ssp245 | 1.5 °C | domain_main (47,808 cells) | 218.59 / 352.51 | -10.15 [-15.92, -3.14] | -9.11 [-17.12, 10.97] | -4.65% | -2.59% | -3.37% |
| ssp245 | 1.5 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.93 / 212.34 | -5.10 [-8.81, -1.85] | -5.81 [-10.33, 6.90] | -4.01% | -2.74% | -3.21% |
| ssp245 | 2.0 °C | domain_main (47,808 cells) | 218.59 / 352.51 | -14.15 [-21.13, -4.54] | -13.31 [-23.04, 5.69] | -6.47% | -3.77% | -4.81% |
| ssp245 | 2.0 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.93 / 212.34 | -7.29 [-11.71, -2.78] | -8.50 [-14.15, 3.46] | -5.74% | -4.01% | -4.65% |
| ssp245 | 3.0 °C | domain_main (47,808 cells) | 218.59 / 352.51 | -21.46 [-30.23, -7.28] | -21.97 [-34.10, -14.05] | -9.82% | -6.23% | -7.60% |
| ssp245 | 3.0 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.93 / 212.34 | -11.59 [-17.28, -4.71] | -13.97 [-20.93, -9.14] | -9.13% | -6.58% | -7.53% |
| ssp245 | 4.0 °C | domain_main (47,808 cells) | 218.59 / 352.51 | -30.59 [-40.67, -10.63] | -30.30 [-45.71, -20.08] | -14.00% | -8.60% | -10.66% |
| ssp245 | 4.0 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.93 / 212.34 | -16.82 [-22.84, -6.64] | -19.22 [-26.99, -12.78] | -13.25% | -9.05% | -10.62% |

**Why domain_main is larger than legacy (110.0 vs 72.4 Mkm²).** Land-cover fields in `grid_static_v2` are percent (0–100). Legacy code applied `veg_frac>=0.10` and `lc_water/snow<0.5` to them, i.e. in practice ≥0.1% vegetation and <0.5% water/snow. domain_main (`covariates/domain_mask_definition.json`) applies the stated intent (≥10% vegetation, <50% water/snow). That admits ~19.6k cells with 0.5–50% water and ~3.2k with 0.5–50% snow, and drops ~3.7k sparse-vegetation cells. All budgets weight cells by vegetated fraction × cell area, so mixed cells count only their vegetated share. domain_legacy_like (29,090 cells, 72.387 Mkm²) reproduces the legacy thresholds on top of the new organic-fraction mineral filter; the 11 legacy cells it lacks are organic-fraction boundary cases (organic_pixel_frac ≈ 0.50–0.51). strict_water = ≥10% vegetation with the legacy near-zero water/snow filter (27,836 cells). **The main domain was not changed; the choice is left to the parent/user.**

**Important:** domain_legacy_like is **not** a subset of domain_main. Inside domain_main it reduces exactly to strict_water (27,836 cells; checked cell-by-cell), which is why the projected legacy_like and strict_water rows were identical and only one is shown. The other 1,254 legacy_like cells (veg 0.1–9%; 3.377 Mkm² geometric but only 0.122 Mkm² vegetation-weighted, i.e. 0.2% of legacy_like's 60.970 Mkm² weighted area) lie outside domain_main and were not projected. Their effect on legacy_like totals is expected to be small given that weight, but it was **not computed**. Minimal increment if the parent wants exact legacy_like numbers: run 63 on those 1,254 cells only (all 104 members, full model + 200 boots), roughly 3% of the main run's prediction rows — a few minutes, no rerun of domain_main.

## 8. Resource use and what was not done

- CV + GAM: 90.3 s, peak RSS 283 MB (`61_train_cv_gam.py`).
- Bootstrap: NBOOT=200, last increment wall 25.2 s, RSS 281 MB (`62_paired_bootstrap.py`). Ensemble directory is modest on disk.
- Projection: wall 5700.7 s (95.0 min), peak RSS 1981 MB (`63_stream_project.py`). Member-mean percentile maps were written as compact parquet under `/workspace/topic2_POC_MAOC/revision_2026-11-25/proj_revision`; no member×boot GeoTIFFs were kept.
- Run history: run1 of 63 was killed by a box replacement at ~23:16 (UTC+8) after 32 completed member rows; env/.venv was lost and rebuilt as `env/venv_py313` from the lock file (identical freeze). run2 (sparse prediction of rows with land-cover fraction > 0; numerically identical) recomputed all 104 members; the 32 run1 members were re-checked and matched run1 exactly (max abs diff 0.0 for full-model ΔPOC/ΔMAOC and boot p10/p50/p90; `validation/resume_reproducibility_vs_run1.json`). Baseline globals were unchanged (POC 218.5921793628218, MAOC 352.513133007329 Pg C) and clone Δ = 0. The wall time above is run2 only; run1 used ~38 min before it was killed.
- Disk: per-member cell Δ (`proj_revision/members/`, 104 files) and per-boot sums (`proj_revision/boot_globals/`, 104 files) plus 8 percentile maps: proj_revision ≈ 138 MB; ensembles ≈ 165 MB (du -sh). /workspace still ~26 GB free.
- Bootstrap centre vs full model: pooled boot×GCM means are less negative than full-model member means (e.g. SSP5-8.5 4 °C ΔPOC −24.2 vs −30.1 Pg C, `post_aggregate.json`), and bootstrap baselines are lower (POC mean 210.4 vs 218.6 Pg C; log line in `logs/63_project.log`). Intervals are therefore asymmetric around the full-model value; report both, not only the full-model point.
- No writes to legacy `figures/`, `numbers.json`, `manuscript/`, `models/`, or `proj/`. No Drive upload, submission, or author contact.
- Main-text docx and final main figures were intentionally not produced. Diagnostic plots: `validation/diag_gam_vs_xgb_MAT.png`, `validation/diag_gam_vs_xgb_MAT_fullrange.png`, `validation/diag_preview_delta_ssp585_gwl2.png`.

## 9. Next steps

- Parent decision needed: main domain (domain_main 110.0 Mkm² vs legacy-like / strict-water ≈ 69–72 Mkm²). If legacy_like is chosen, run the 1,254-cell increment described in 6b.
- BCC: check the source of the cached BCC precipitation fields (wet offset ~+330 mm at all GWLs) before wording; it stays in the ensemble.
- Fix the lat/climate `boreal_polar` column-name collision in the legacy-compatible `d_*` columns of member_budgets.csv (the `x_lat_*`/`x_clim_*` columns used by 65 are correct).
- Do not raise global claims at high-latitude or tropical tails without a bounded extrapolation analysis; the GAM/XGB disagreement is already a reason to keep language conservative.
- 1e-3 identity subset (2829/2599) as a fitted sensitivity, not a replacement of the 3012-row main sample.
- SSP2-4.5 3–4 °C stays a fragment: report available members, do not interpolate missing GCMs.
- Final maps and the manuscript should only be drawn from `numbers_revision.json` and the member budget table, after a human pass on wording. Official NCC length limits still need a later flag.
- Realized-loss / 14C τ work remains deferred; do not fill 'years to centuries' or a POC-lead / MAOC-catch-up year.

## 10. File index

- cv_summary: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries/cv_summary.json`
- projection_summary: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries/projection_summary.json`
- member_budgets: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries/member_budgets.csv`
- domain_mask_definition: `/workspace/topic2_POC_MAOC/revision_2026-11-25/covariates/domain_mask_definition.json`
- boot_meta: `/workspace/topic2_POC_MAOC/revision_2026-11-25/ensembles/boot_meta.json`
- gam_report: `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation/gam_report.json`
- gam_report_full_MAT: `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation/gam_report_full_MAT.json`
- cv_subsets: `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation/cv_metrics_by_subset.csv`
- Frozen numbers: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries/numbers_revision.json`
- This report: `/workspace/topic2_POC_MAOC/revision_2026-11-25/STAGE4_REPORT.md`
