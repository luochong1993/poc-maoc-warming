# STAGE 4 report — formal training and full-member projection

Generated 2026-12-02 16:17:51 Asia/Shanghai (UTC+8).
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

Source: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries_v3/cv_summary.json`. Fold-level and subset tables: `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation_v3/cv_oof_predictions.csv`, `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation_v3/cv_metrics_by_subset.csv`.

| Scheme | Groups | Splits | Pool | n | R² | RMSE | MAE | bias | mean obs | mean pred |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| site-grouped 10-fold | 1786 | 10 | POC | 3012 | 0.392 | 11.038 | 5.977 | -1.921 | 11.122 | 9.201 |
| site-grouped 10-fold | 1786 | 10 | MAOC | 3012 | 0.489 | 10.369 | 6.389 | -0.702 | 16.137 | 15.435 |
| 200 km spatial block | 618 | 10 | POC | 3012 | 0.354 | 11.374 | 6.301 | -2.086 | 11.122 | 9.036 |
| 200 km spatial block | 618 | 10 | MAOC | 3012 | 0.406 | 11.187 | 7.023 | -1.031 | 16.137 | 15.106 |
| 500 km spatial block | 295 | 10 | POC | 3012 | 0.352 | 11.392 | 6.387 | -2.045 | 11.122 | 9.077 |
| 500 km spatial block | 295 | 10 | MAOC | 3012 | 0.399 | 11.250 | 7.115 | -1.098 | 16.137 | 15.039 |

Training-sample vs site-OOF gap (full-data in-sample minus site-OOF), same units:
- POC: in-sample R²=0.694, RMSE=7.824; site-OOF R²=0.392, RMSE=11.038; **gap R²=0.303, gap RMSE=3.214 g/kg**.
- MAOC: in-sample R²=0.655, RMSE=8.522; site-OOF R²=0.489, RMSE=10.369; **gap R²=0.166, gap RMSE=1.848 g/kg**.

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
| climate_zone | boreal_polar | MAOC | 92 | 0.062 | 17.386 | 12.113 | -3.214 |
| climate_zone | boreal_polar | POC | 92 | 0.386 | 15.022 | 9.780 | -3.373 |
| climate_zone | dryland | MAOC | 936 | 0.369 | 7.158 | 3.914 | -0.887 |
| climate_zone | dryland | POC | 936 | 0.404 | 6.926 | 3.422 | -0.734 |
| climate_zone | temperate_humid | MAOC | 1770 | 0.468 | 11.498 | 7.483 | -0.601 |
| climate_zone | temperate_humid | POC | 1770 | 0.336 | 12.840 | 7.288 | -2.683 |
| climate_zone | tropical_humid | MAOC | 214 | 0.259 | 8.107 | 5.703 | 0.345 |
| climate_zone | tropical_humid | POC | 214 | 0.233 | 6.672 | 4.669 | -0.182 |
| depth_group | bulk_0_30 | MAOC | 255 | 0.559 | 5.027 | 2.589 | -0.139 |
| depth_group | bulk_0_30 | POC | 255 | 0.269 | 6.829 | 2.423 | -0.891 |
| depth_group | deep_15_30_like | MAOC | 5 | -1.257 | 9.383 | 8.377 | 4.481 |
| depth_group | deep_15_30_like | POC | 5 | -0.089 | 3.855 | 3.105 | 0.885 |
| depth_group | other | MAOC | 32 | 0.069 | 8.386 | 6.256 | 3.148 |
| depth_group | other | POC | 32 | 0.187 | 10.499 | 6.085 | -0.889 |
| depth_group | shallow_bot_le_10 | MAOC | 1688 | 0.477 | 11.503 | 7.429 | -1.039 |
| depth_group | shallow_bot_le_10 | POC | 1688 | 0.331 | 13.213 | 7.595 | -2.821 |
| depth_group | upper_bot_10_20 | MAOC | 1032 | 0.393 | 9.409 | 5.621 | -0.435 |
| depth_group | upper_bot_10_20 | POC | 1032 | 0.310 | 7.418 | 4.218 | -0.749 |
| landcover | Cropland | MAOC | 1015 | 0.325 | 7.853 | 4.460 | -0.072 |
| landcover | Cropland | POC | 1015 | 0.285 | 4.173 | 2.472 | -0.209 |
| landcover | Forest | MAOC | 1084 | 0.467 | 11.284 | 7.394 | -0.786 |
| landcover | Forest | POC | 1084 | 0.270 | 15.186 | 9.186 | -3.757 |
| landcover | Grassland | MAOC | 644 | 0.474 | 12.803 | 8.452 | -1.422 |
| landcover | Grassland | POC | 644 | 0.320 | 10.377 | 6.370 | -1.725 |
| landcover | Shrubland | MAOC | 254 | 0.617 | 6.197 | 3.870 | -0.647 |
| landcover | Shrubland | POC | 254 | 0.390 | 9.352 | 4.685 | -1.032 |
| landcover | Tundra | MAOC | 15 | -0.343 | 22.975 | 18.340 | -7.369 |
| landcover | Tundra | POC | 15 | -0.274 | 22.733 | 16.301 | -8.558 |
| lat_zone | boreal_polar | MAOC | 512 | 0.218 | 12.860 | 8.892 | -0.819 |
| lat_zone | boreal_polar | POC | 512 | 0.133 | 19.909 | 12.560 | -7.695 |
| lat_zone | temperate | MAOC | 2173 | 0.537 | 10.059 | 6.002 | -0.711 |
| lat_zone | temperate | POC | 2173 | 0.419 | 8.198 | 4.620 | -0.911 |
| lat_zone | tropical | MAOC | 327 | 0.467 | 7.682 | 5.039 | -0.460 |
| lat_zone | tropical | POC | 327 | 0.515 | 7.418 | 4.687 | 0.407 |

Frozen full-data models used for projection (majority hyper-parameters from the site scheme; ntree = median of that scheme; smear on all 3012 training rows):
- POC: max_depth=4, min_child_weight=10, λ=2.0, α=0.5, n_estimators=221, smear=1.158411; path `/workspace/topic2_POC_MAOC/revision_2026-11-25/models_v3/xgb_POC_g_kg_full.json`.
- MAOC: max_depth=3, min_child_weight=10, λ=2.0, α=0.5, n_estimators=280, smear=1.098163; path `/workspace/topic2_POC_MAOC/revision_2026-11-25/models_v3/xgb_MAOC_g_kg_full.json`.

## 3. GAM / GLMM-style check (not a guarantee of extrapolation)

Site-grouped GAM OOF vs XGB on the same rows (`/workspace/topic2_POC_MAOC/revision_2026-11-25/validation_v3/gam_report.json`):
- POC GAM: n=3012, R²=0.167, RMSE=12.915 g/kg, MAE=7.049 g/kg, bias=-0.365 g/kg
- POC XGB (same rows): n=3012, R²=0.392, RMSE=11.038 g/kg, MAE=5.977 g/kg, bias=-1.921 g/kg
- MAOC GAM: n=3012, R²=0.316, RMSE=11.996 g/kg, MAE=7.620 g/kg, bias=0.239 g/kg
- MAOC XGB (same rows): n=3012, R²=0.489, RMSE=10.369 g/kg, MAE=6.389 g/kg, bias=-0.702 g/kg

A second diagnostic extends the MAT partial-response path from the training minimum to the maximum (not only the 2nd–98th percentiles), holding other features at training medians. That path can leave the joint support; it is a boundary check only.
Source: `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation_v3/gam_report_full_MAT.json`. Plot (diagnostic, not a main figure): `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation_v3/diag_gam_vs_xgb_MAT_fullrange.png`.

No sign-reversal or plateau flags were stored in `gam_report_full_MAT.json`.

**Interpretation (conservative):** XGB is flatter than GAM at climate extremes, and for MAOC the hot-end slope sign disagrees with GAM (GAM rising, XGB slightly falling). XGB also plateaus at MAT ≤ 0 °C for MAOC in every land-cover class — a tree-boundary artefact, not a process measurement. Global projection numbers below are still produced from the frozen XGB models, but they are **not** to be read as a guarantee that the model supports extrapolation into high-latitude or tropical tails. This lowers confidence in global headline claims, especially at those ends. The weaker GAM OOF R² also means a sign disagreement is a warning, not proof that GAM is the truth.

## 4. Paired site bootstrap

- Actual **NBOOT = 200** (100 completed first, then extended to 200; both finished without timeout or disk pressure).
- Shared site-draw sequence for POC and MAOC; index maps keep every layer and repeat of a drawn site. Seed: `default_rng(20261125 + 50000 + boot_index)`. Frozen hyperparameters from the full models. Smear on bootstrap training rows only.
- Manifest: `/workspace/topic2_POC_MAOC/revision_2026-11-25/ensembles_v3/boot_meta.json`. Draws: `/workspace/topic2_POC_MAOC/revision_2026-11-25/ensembles_v3/boot_site_draws.parquet`. Models live under `/workspace/topic2_POC_MAOC/revision_2026-11-25/ensembles_v3`.

## 5. Projection protocol checks

- Cached climate members used: 104 files (all 104). Inventory and missing-member lists are in `projection_summary.json` → `completeness`.
- Baseline (full model, main domain, vegetation-weighted stocks): POC **219.695849 Pg C**, MAOC **384.470632 Pg C**, SOC **604.166481 Pg C**, area-weighted fPOC **0.343822**, stock-weighted fPOC **0.363635**. Source: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries_v3/projection_summary.json`.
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
Source: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries_v3/projection_summary.json` ensemble_summaries, themselves aggregated from `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries_v3/member_budgets.csv`.

| SSP | GWL | n | dPOC mean (p10, p90) Pg C | dMAOC mean (p10, p90) Pg C | dSOC mean Pg C | rel POC mean (p10, p90) | rel MAOC mean (p10, p90) | ΔfPOC area mean | ΔfPOC stock mean | POC share of dSOC |
|---|---:|---:|---|---|---|---|---|---|---|---|
| ssp585 | 1.5 °C | 16 | -13.511 (-16.369, -11.589) | -17.107 (-25.773, -13.744) | -30.618 | -6.15% (-7.45, -5.28) | -4.45% (-6.70, -3.57) | -0.0032 | -0.0041 | 0.3708 |
| ssp585 | 2.0 °C | 16 | -18.697 (-21.292, -15.138) | -25.116 (-33.806, -19.614) | -43.812 | -8.51% (-9.69, -6.89) | -6.53% (-8.79, -5.10) | -0.0036 | -0.0049 | 0.5127 |
| ssp585 | 3.0 °C | 16 | -28.923 (-32.212, -25.423) | -40.809 (-52.430, -33.532) | -69.732 | -13.17% (-14.66, -11.57) | -10.61% (-13.64, -8.72) | -0.0041 | -0.0066 | 0.4231 |
| ssp585 | 4.0 °C | 12 | -39.324 (-41.574, -36.292) | -57.068 (-67.662, -50.377) | -96.392 | -17.90% (-18.92, -16.52) | -14.84% (-17.60, -13.10) | -0.0043 | -0.0084 | 0.4097 |
| ssp245 | 1.5 °C | 16 | -12.941 (-15.049, -10.955) | -16.122 (-23.709, -12.437) | -29.063 | -5.89% (-6.85, -4.99) | -4.19% (-6.17, -3.23) | -0.0032 | -0.0041 | 0.3693 |
| ssp245 | 2.0 °C | 16 | -18.127 (-20.376, -15.680) | -23.874 (-31.745, -20.280) | -42.001 | -8.25% (-9.27, -7.14) | -6.21% (-8.26, -5.27) | -0.0037 | -0.0050 | 0.5656 |
| ssp245 | 3.0 °C | 10 | -27.945 (-30.495, -25.598) | -39.452 (-48.388, -32.783) | -67.397 | -12.72% (-13.88, -11.65) | -10.26% (-12.59, -8.53) | -0.0041 | -0.0064 | 0.4160 |
| ssp245 | 4.0 °C | 2 | -39.502 (-41.390, -37.613) | -54.617 (-59.262, -49.971) | -94.118 | -17.98% (-18.84, -17.12) | -14.21% (-15.41, -13.00) | -0.0042 | -0.0103 | 0.4207 |

Two-pool shares are **not** clipped to 1:1. A share near one half is an outcome, not a constraint.

### BCC sensitivity (members with vs without BCC-CSM2-MR)

| SSP | GWL | dPOC all / no BCC (Pg C) | dMAOC all / no BCC (Pg C) | n all / n no BCC |
|---|---:|---|---|---|
| ssp585 | 1.5 °C | -13.511 / -14.058 | -17.107 / -19.443 | 16 / 15 |
| ssp585 | 2.0 °C | -18.697 / -19.148 | -25.116 / -27.180 | 16 / 15 |
| ssp585 | 3.0 °C | -28.923 / -29.295 | -40.809 / -42.592 | 16 / 15 |
| ssp585 | 4.0 °C | -39.324 / -39.324 | -57.068 / -57.068 | 12 / 12 |
| ssp245 | 1.5 °C | -12.941 / -13.426 | -16.122 / -18.363 | 16 / 15 |
| ssp245 | 2.0 °C | -18.127 / -18.590 | -23.874 / -25.940 | 16 / 15 |
| ssp245 | 3.0 °C | -27.945 / -27.945 | -39.452 / -39.452 | 10 / 10 |
| ssp245 | 4.0 °C | -39.502 / -39.502 | -54.617 / -54.617 | 2 / 2 |

Regional and land-cover tables are in section 6b (from `post_aggregate.json`).

## 7. AOA (fixed baseline support)

- Method: site-level means of baseline climate + thickness-weighted 0–30 cm SoilGrids features, standardized on training sites; grid DI = Euclidean 1-NN to those sites; threshold = 95th percentile of leave-one-site-out training DI. The mask is computed once on baseline features and **held fixed**. Source: `/workspace/topic2_POC_MAOC/revision_2026-11-25/proj_revision_v3/aoa_fixed_support.parquet` and `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries_v3/projection_summary.json`.
- Inside AOA: 27028 cells, 65.527482 Mkm² geometric, 56.766807 Mkm² vegetation-weighted.
- Outside AOA: 20780 cells, 44.473152 Mkm² geometric, 36.278130 Mkm² vegetation-weighted.
- AOA area is not converted to carbon loss. Inside/outside figures below are paired Δ on that fixed support.

| SSP | GWL | dPOC inside (mean Pg C) | dMAOC inside | dPOC outside | dMAOC outside |
|---|---:|---:|---:|---:|---:|
| ssp585 | 1.5 °C | -6.844 | -11.731 | -6.667 | -5.376 |
| ssp585 | 2.0 °C | -9.521 | -17.003 | -9.176 | -8.112 |
| ssp585 | 3.0 °C | -14.513 | -26.951 | -14.410 | -13.857 |
| ssp585 | 4.0 °C | -19.474 | -37.312 | -19.849 | -19.757 |
| ssp245 | 1.5 °C | -6.538 | -11.071 | -6.404 | -5.050 |
| ssp245 | 2.0 °C | -9.176 | -16.126 | -8.950 | -7.749 |
| ssp245 | 3.0 °C | -14.138 | -26.056 | -13.807 | -13.395 |
| ssp245 | 4.0 °C | -18.998 | -35.572 | -20.503 | -19.044 |

Whether the qualitative conclusion (sign of global POC and MAOC loss; direction of ΔfPOC) holds inside AOA is stated from these ensemble means: if inside-AOA dPOC and dMAOC keep the same sign as the domain-wide means, the direction is not an artefact of unsupported cells. Check the table rather than assuming it.

## 6b. Global and regional losses with 95% intervals and sign agreement

Script: `pipeline/65_post_aggregate.py` → `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries_v3/post_aggregate.json`. Inputs: `summaries/member_budgets.csv`, `proj_revision/boot_globals/*.parquet` (per-boot sums, each boot paired with its own bootstrap baseline), `proj_revision/members/*_cell_delta.parquet`.
Intervals: **GCM 95%** = 2.5–97.5 percentile of full-model member Δ; **pooled boot×GCM 95%** = 2.5–97.5 percentile over all member × bootstrap Δ (equal member weight). Sign = members with negative full-model Δ / members. Units Pg C; relative = Δ / same-subset baseline.

### Global (domain_main)

| SSP | GWL | n | ΔPOC mean | GCM 95% | boot×GCM 95% | sign(−) | ΔMAOC mean | GCM 95% | boot×GCM 95% | sign(−) |
|---|---:|---:|---:|---|---|---|---:|---|---|---|
| ssp585 | 1.5 °C | 16 | -13.51 | [-17.88, -7.64] | [-23.91, -6.77] | 16/16 | -17.11 | [-26.23, 6.26] | [-28.02, 19.56] | 15/16 |
| ssp585 | 2.0 °C | 16 | -18.70 | [-22.42, -12.80] | [-31.00, -10.61] | 16/16 | -25.12 | [-34.96, -3.30] | [-37.23, 9.83] | 15/16 |
| ssp585 | 3.0 °C | 16 | -28.92 | [-34.31, -23.97] | [-44.98, -18.11] | 16/16 | -40.81 | [-53.13, -20.92] | [-56.40, -7.85] | 16/16 |
| ssp585 | 4.0 °C | 12 | -39.32 | [-42.94, -34.74] | [-58.06, -25.92] | 12/12 | -57.07 | [-68.24, -46.65] | [-73.19, -33.62] | 12/12 |
| ssp245 | 1.5 °C | 16 | -12.94 | [-16.96, -7.60] | [-22.71, -6.51] | 16/16 | -16.12 | [-24.63, 6.67] | [-26.01, 19.53] | 15/16 |
| ssp245 | 2.0 °C | 16 | -18.13 | [-22.01, -12.82] | [-29.99, -10.35] | 16/16 | -23.87 | [-33.44, -3.04] | [-35.71, 10.83] | 15/16 |
| ssp245 | 3.0 °C | 10 | -27.95 | [-33.12, -23.48] | [-43.55, -17.74] | 10/10 | -39.45 | [-49.32, -31.96] | [-52.30, -22.98] | 10/10 |
| ssp245 | 4.0 °C | 2 | -39.50 | [-41.74, -37.26] | [-58.83, -25.67] | 2/2 | -54.62 | [-60.13, -49.10] | [-69.48, -33.68] | 2/2 |

| SSP | GWL | rel POC mean [boot×GCM 95%] | rel MAOC mean [boot×GCM 95%] | rel SOC mean [boot×GCM 95%] | POC share of ΔSOC median (min–max), unclipped |
|---|---:|---|---|---|---|
| ssp585 | 1.5 °C | -6.15% [-10.33, -3.18]% | -4.45% [-7.20, 5.21]% | -5.07% [-8.01, 2.07]% | 0.418 (-0.421–0.489) |
| ssp585 | 2.0 °C | -8.51% [-13.24, -5.05]% | -6.53% [-9.58, 2.56]% | -7.25% [-10.44, -0.72]% | 0.411 (0.373–1.961) |
| ssp585 | 3.0 °C | -13.17% [-19.00, -8.67]% | -10.61% [-14.60, -2.04]% | -11.54% [-15.51, -5.53]% | 0.403 (0.365–0.624) |
| ssp585 | 4.0 °C | -17.90% [-24.41, -12.46]% | -14.84% [-18.93, -9.03]% | -15.95% [-19.90, -11.37]% | 0.404 (0.373–0.468) |
| ssp245 | 1.5 °C | -5.89% [-9.80, -3.04]% | -4.19% [-6.68, 5.04]% | -4.81% [-7.44, 1.98]% | 0.424 (-0.480–0.495) |
| ssp245 | 2.0 °C | -8.25% [-12.80, -4.91]% | -6.21% [-9.13, 2.78]% | -6.95% [-10.01, -0.37]% | 0.420 (0.373–2.753) |
| ssp245 | 3.0 °C | -12.72% [-18.50, -8.51]% | -10.26% [-13.50, -6.14]% | -11.16% [-14.58, -7.69]% | 0.412 (0.378–0.459) |
| ssp245 | 4.0 °C | -17.98% [-24.58, -12.33]% | -14.21% [-17.93, -8.85]% | -15.58% [-19.64, -10.90]% | 0.421 (0.409–0.432) |

### ΔfPOC, area-weighted and stock-weighted

| SSP | GWL | ΔfPOC area mean [boot×GCM 95%] | rel. change | sign(−) | ΔfPOC stock mean [boot×GCM 95%] | rel. change | sign(−) |
|---|---:|---|---|---|---|---|---|
| ssp585 | 1.5 °C | -0.0032 [-0.0158, 0.0005] | -0.94% | 16/16 | -0.0041 [-0.0213, 0.0009] | -1.12% | 16/16 |
| ssp585 | 2.0 °C | -0.0036 [-0.0181, 0.0015] | -1.06% | 16/16 | -0.0049 [-0.0229, 0.0017] | -1.34% | 16/16 |
| ssp585 | 3.0 °C | -0.0041 [-0.0234, 0.0044] | -1.19% | 14/16 | -0.0066 [-0.0277, 0.0039] | -1.82% | 16/16 |
| ssp585 | 4.0 °C | -0.0043 [-0.0282, 0.0066] | -1.26% | 10/12 | -0.0084 [-0.0323, 0.0059] | -2.30% | 12/12 |
| ssp245 | 1.5 °C | -0.0032 [-0.0156, 0.0004] | -0.93% | 16/16 | -0.0041 [-0.0209, 0.0007] | -1.12% | 16/16 |
| ssp245 | 2.0 °C | -0.0037 [-0.0178, 0.0011] | -1.08% | 16/16 | -0.0050 [-0.0225, 0.0012] | -1.38% | 16/16 |
| ssp245 | 3.0 °C | -0.0041 [-0.0225, 0.0031] | -1.19% | 9/10 | -0.0064 [-0.0245, 0.0025] | -1.76% | 10/10 |
| ssp245 | 4.0 °C | -0.0042 [-0.0281, 0.0048] | -1.22% | 2/2 | -0.0103 [-0.0348, 0.0026] | -2.84% | 2/2 |

### Per-cell GCM sign agreement (vegetation-weighted area share with ≥80% of members agreeing)

| SSP | GWL | n | POC ≥80% negative | POC ≥80% positive | POC no agreement | MAOC ≥80% negative | MAOC ≥80% positive | MAOC no agreement |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ssp585 | 1.5 °C | 16 | 55.5% | 12.4% | 32.1% | 55.0% | 13.9% | 31.1% |
| ssp585 | 2.0 °C | 16 | 60.8% | 11.2% | 28.0% | 61.9% | 12.4% | 25.6% |
| ssp585 | 3.0 °C | 16 | 67.7% | 9.3% | 23.0% | 70.1% | 9.3% | 20.6% |
| ssp585 | 4.0 °C | 12 | 73.0% | 7.1% | 19.8% | 76.6% | 6.7% | 16.7% |
| ssp245 | 1.5 °C | 16 | 55.1% | 12.4% | 32.5% | 54.5% | 14.1% | 31.4% |
| ssp245 | 2.0 °C | 16 | 60.5% | 11.1% | 28.5% | 61.2% | 12.6% | 26.2% |
| ssp245 | 3.0 °C | 10 | 70.3% | 11.1% | 18.6% | 73.1% | 10.4% | 16.4% |
| ssp245 | 4.0 °C | 2 | 74.1% | 11.8% | 14.1% | 76.6% | 10.4% | 13.0% |

### BCC exclusion sensitivity (16 vs 15 members; only where BCC exists — BCC has no SSP5-8.5 4 °C or SSP2-4.5 ≥3 °C member)

| SSP | GWL | ΔPOC all (n) / no-BCC (n) | ΔMAOC all / no-BCC | rel MAOC all / no-BCC | BCC member ΔPOC, ΔMAOC |
|---|---:|---|---|---|---|
| ssp585 | 1.5 °C | -13.511 (16) / -14.058 (15) | -17.107 / -19.443 | -4.45% / -5.06% | -5.313, 17.931 |
| ssp585 | 2.0 °C | -18.697 (16) / -19.148 (15) | -25.116 / -27.180 | -6.53% / -7.07% | -11.923, 5.844 |
| ssp585 | 3.0 °C | -28.923 (16) / -29.295 (15) | -40.809 / -42.592 | -10.61% / -11.08% | -23.341, -14.057 |
| ssp245 | 1.5 °C | -12.941 (16) / -13.426 (15) | -16.122 / -18.363 | -4.19% / -4.78% | -5.671, 17.498 |
| ssp245 | 2.0 °C | -18.127 (16) / -18.590 (15) | -23.874 / -25.940 | -6.21% / -6.75% | -11.177, 7.117 |

BCC is retained in the main ensemble (locked decision). Where its MAOC sign differs from the other members it should get a climate-field QC check before wording, not removal.

### Climate zones (MAT/AI: boreal_polar MAT<0 °C; dryland AI<0.65; tropical_humid MAT≥20 °C & AI≥0.65; temperate_humid otherwise), SSP5-8.5

| SSP | GWL | Zone | baseline POC / MAOC Pg | ΔPOC mean [boot×GCM 95%] sign(−) | ΔMAOC mean [boot×GCM 95%] sign(−) | rel POC | rel MAOC |
|---|---:|---|---|---|---|---|---|
| ssp585 | 1.5 °C | boreal_polar | 71.04 / 83.59 | -5.78 [-11.66, -0.92] 16/16 | -1.89 [-5.38, 3.08] 15/16 | -8.14% | -2.26% |
| ssp585 | 1.5 °C | dryland | 41.78 / 86.19 | -2.83 [-3.99, 0.85] 15/16 | -5.21 [-7.34, 3.42] 15/16 | -6.78% | -6.05% |
| ssp585 | 1.5 °C | temperate_humid | 62.03 / 124.05 | -3.17 [-6.38, -0.97] 16/16 | -7.83 [-12.80, 2.96] 15/16 | -5.11% | -6.31% |
| ssp585 | 1.5 °C | tropical_humid | 44.83 / 90.64 | -1.72 [-7.82, 2.88] 15/16 | -2.17 [-6.20, 10.91] 15/16 | -3.84% | -2.39% |
| ssp585 | 2.0 °C | boreal_polar | 71.04 / 83.59 | -7.79 [-14.84, -1.46] 16/16 | -2.92 [-7.44, 2.19] 15/16 | -10.96% | -3.50% |
| ssp585 | 2.0 °C | dryland | 41.78 / 86.19 | -3.93 [-5.32, -0.62] 16/16 | -7.25 [-9.81, 0.69] 16/16 | -9.41% | -8.42% |
| ssp585 | 2.0 °C | temperate_humid | 62.03 / 124.05 | -4.39 [-8.05, -1.76] 16/16 | -11.19 [-15.98, -1.42] 16/16 | -7.08% | -9.02% |
| ssp585 | 2.0 °C | tropical_humid | 44.83 / 90.64 | -2.59 [-10.00, 1.04] 15/16 | -3.75 [-9.10, 8.47] 15/16 | -5.78% | -4.14% |
| ssp585 | 3.0 °C | boreal_polar | 71.04 / 83.59 | -12.40 [-22.10, -3.13] 16/16 | -5.43 [-12.37, 0.36] 16/16 | -17.46% | -6.49% |
| ssp585 | 3.0 °C | dryland | 41.78 / 86.19 | -6.06 [-7.80, -2.83] 16/16 | -11.11 [-14.30, -3.22] 16/16 | -14.51% | -12.89% |
| ssp585 | 3.0 °C | temperate_humid | 62.03 / 124.05 | -6.57 [-10.48, -3.25] 16/16 | -16.80 [-21.76, -7.20] 16/16 | -10.58% | -13.54% |
| ssp585 | 3.0 °C | tropical_humid | 44.83 / 90.64 | -3.89 [-13.41, -0.98] 15/16 | -7.47 [-15.70, 3.59] 15/16 | -8.68% | -8.24% |
| ssp585 | 4.0 °C | boreal_polar | 71.04 / 83.59 | -17.15 [-28.64, -5.11] 12/12 | -8.20 [-17.12, -1.99] 12/12 | -24.14% | -9.81% |
| ssp585 | 4.0 °C | dryland | 41.78 / 86.19 | -8.06 [-9.87, -5.27] 12/12 | -14.54 [-17.40, -7.49] 12/12 | -19.29% | -16.87% |
| ssp585 | 4.0 °C | temperate_humid | 62.03 / 124.05 | -9.00 [-13.04, -5.39] 12/12 | -22.52 [-27.40, -14.78] 12/12 | -14.51% | -18.15% |
| ssp585 | 4.0 °C | tropical_humid | 44.83 / 90.64 | -5.11 [-16.04, -3.12] 12/12 | -11.80 [-21.49, -1.80] 12/12 | -11.40% | -13.02% |

### Latitude bands (tropical |lat|<23.5°, temperate, boreal_polar |lat|≥50°), SSP5-8.5

| SSP | GWL | Band | baseline POC / MAOC Pg | ΔPOC mean [boot×GCM 95%] sign(−) | ΔMAOC mean [boot×GCM 95%] sign(−) | rel POC | rel MAOC |
|---|---:|---|---|---|---|---|---|
| ssp585 | 1.5 °C | boreal_polar | 83.72 / 106.62 | -6.15 [-13.17, -1.51] 16/16 | -3.30 [-7.40, 3.82] 15/16 | -7.34% | -3.09% |
| ssp585 | 1.5 °C | temperate | 74.15 / 148.63 | -4.86 [-6.70, -0.09] 16/16 | -9.75 [-14.14, 3.14] 15/16 | -6.56% | -6.56% |
| ssp585 | 1.5 °C | tropical | 61.83 / 129.22 | -2.50 [-9.18, 4.04] 15/16 | -4.06 [-8.98, 13.79] 15/16 | -4.04% | -3.14% |
| ssp585 | 2.0 °C | boreal_polar | 83.72 / 106.62 | -8.32 [-16.37, -2.30] 16/16 | -4.78 [-9.69, 2.36] 15/16 | -9.93% | -4.48% |
| ssp585 | 2.0 °C | temperate | 74.15 / 148.63 | -6.71 [-8.68, -2.34] 16/16 | -13.81 [-18.11, -2.45] 16/16 | -9.04% | -9.29% |
| ssp585 | 2.0 °C | tropical | 61.83 / 129.22 | -3.68 [-11.88, 1.64] 15/16 | -6.53 [-13.02, 10.11] 15/16 | -5.95% | -5.05% |
| ssp585 | 3.0 °C | boreal_polar | 83.72 / 106.62 | -12.92 [-23.56, -4.10] 16/16 | -7.50 [-15.11, -0.60] 16/16 | -15.43% | -7.03% |
| ssp585 | 3.0 °C | temperate | 74.15 / 148.63 | -10.20 [-12.55, -5.75] 16/16 | -21.20 [-26.02, -10.90] 16/16 | -13.75% | -14.26% |
| ssp585 | 3.0 °C | tropical | 61.83 / 129.22 | -5.81 [-15.92, -1.18] 15/16 | -12.11 [-21.78, 4.01] 16/16 | -9.39% | -9.37% |
| ssp585 | 4.0 °C | boreal_polar | 83.72 / 106.62 | -17.60 [-30.48, -5.96] 12/12 | -10.53 [-19.60, -3.72] 12/12 | -21.02% | -9.88% |
| ssp585 | 4.0 °C | temperate | 74.15 / 148.63 | -13.66 [-16.15, -9.04] 12/12 | -28.28 [-32.30, -20.20] 12/12 | -18.42% | -19.02% |
| ssp585 | 4.0 °C | tropical | 61.83 / 129.22 | -8.07 [-19.27, -5.12] 12/12 | -18.26 [-29.08, -3.47] 12/12 | -13.05% | -14.13% |

### Land cover (fixed baseline fractions × cell area; tundra = herb+shrub at baseline MAT<0), SSP5-8.5

| SSP | GWL | Class | baseline POC / MAOC Pg | ΔPOC mean [boot×GCM 95%] sign(−) | ΔMAOC mean [boot×GCM 95%] sign(−) | rel POC | rel MAOC |
|---|---:|---|---|---|---|---|---|
| ssp585 | 1.5 °C | Forest | 127.80 / 195.60 | -7.48 [-14.83, -3.89] 16/16 | -7.71 [-14.07, 13.09] 15/16 | -5.85% | -3.94% |
| ssp585 | 1.5 °C | Shrubland | 12.98 / 26.39 | -0.93 [-1.37, 0.40] 15/16 | -1.54 [-2.18, 1.36] 15/16 | -7.18% | -5.82% |
| ssp585 | 1.5 °C | Grassland | 16.80 / 33.25 | -1.25 [-1.94, -0.02] 16/16 | -2.20 [-3.39, 0.86] 15/16 | -7.45% | -6.61% |
| ssp585 | 1.5 °C | Cropland | 31.69 / 95.69 | -1.46 [-2.78, 0.63] 15/16 | -4.92 [-7.45, 3.85] 15/16 | -4.60% | -5.14% |
| ssp585 | 1.5 °C | Tundra | 30.42 / 33.53 | -2.39 [-4.54, -0.40] 16/16 | -0.75 [-1.98, 1.01] 15/16 | -7.85% | -2.24% |
| ssp585 | 2.0 °C | Forest | 127.80 / 195.60 | -10.31 [-19.07, -5.94] 16/16 | -11.65 [-19.28, 7.95] 15/16 | -8.07% | -5.96% |
| ssp585 | 2.0 °C | Shrubland | 12.98 / 26.39 | -1.32 [-1.87, -0.12] 16/16 | -2.15 [-2.89, 0.51] 15/16 | -10.17% | -8.14% |
| ssp585 | 2.0 °C | Grassland | 16.80 / 33.25 | -1.75 [-2.48, -0.62] 16/16 | -3.07 [-4.32, -0.34] 16/16 | -10.42% | -9.24% |
| ssp585 | 2.0 °C | Cropland | 31.69 / 95.69 | -1.97 [-3.50, -0.14] 15/16 | -7.05 [-9.51, 1.04] 16/16 | -6.23% | -7.37% |
| ssp585 | 2.0 °C | Tundra | 30.42 / 33.53 | -3.34 [-6.05, -0.64] 16/16 | -1.19 [-2.79, 0.75] 15/16 | -10.98% | -3.56% |
| ssp585 | 3.0 °C | Forest | 127.80 / 195.60 | -15.76 [-27.12, -9.82] 16/16 | -19.74 [-29.56, -1.59] 16/16 | -12.33% | -10.09% |
| ssp585 | 3.0 °C | Shrubland | 12.98 / 26.39 | -2.06 [-2.78, -0.87] 16/16 | -3.30 [-4.24, -0.60] 16/16 | -15.85% | -12.50% |
| ssp585 | 3.0 °C | Grassland | 16.80 / 33.25 | -2.59 [-3.40, -1.48] 16/16 | -4.56 [-6.03, -2.11] 16/16 | -15.45% | -13.70% |
| ssp585 | 3.0 °C | Cropland | 31.69 / 95.69 | -2.82 [-4.91, -1.16] 16/16 | -11.00 [-14.24, -2.91] 16/16 | -8.91% | -11.50% |
| ssp585 | 3.0 °C | Tundra | 30.42 / 33.53 | -5.69 [-9.74, -1.35] 16/16 | -2.21 [-4.72, 0.11] 16/16 | -18.71% | -6.58% |
| ssp585 | 4.0 °C | Forest | 127.80 / 195.60 | -20.96 [-34.14, -13.65] 12/12 | -28.21 [-38.92, -14.33] 12/12 | -16.40% | -14.42% |
| ssp585 | 4.0 °C | Shrubland | 12.98 / 26.39 | -2.74 [-3.52, -1.92] 12/12 | -4.37 [-5.30, -2.58] 12/12 | -21.14% | -16.57% |
| ssp585 | 4.0 °C | Grassland | 16.80 / 33.25 | -3.35 [-4.13, -2.17] 12/12 | -5.83 [-7.00, -3.85] 12/12 | -19.94% | -17.52% |
| ssp585 | 4.0 °C | Cropland | 31.69 / 95.69 | -3.74 [-6.06, -2.43] 12/12 | -15.24 [-18.48, -9.33] 12/12 | -11.80% | -15.93% |
| ssp585 | 4.0 °C | Tundra | 30.42 / 33.53 | -8.53 [-13.46, -2.19] 12/12 | -3.42 [-6.61, -0.87] 12/12 | -28.03% | -10.19% |

HM/LM (high/low mineral-protection) split: **not available** this round — p_HM was not frozen as a projection feature.

### AOA (fixed baseline support), paired Δ inside vs outside



| SSP | GWL | Support | baseline POC / MAOC Pg | ΔPOC mean [boot×GCM 95%] sign(−) | ΔMAOC mean [boot×GCM 95%] sign(−) | rel POC | rel MAOC |
|---|---:|---|---|---|---|---|---|
| ssp585 | 1.5 °C | AOA inside | 117.49 / 227.66 | -6.84 [-12.03, -0.78] 16/16 | -11.73 [-18.80, 11.92] 15/16 | -5.83% | -5.15% |
| ssp585 | 1.5 °C | AOA outside | 102.20 / 156.81 | -6.67 [-12.40, -3.30] 16/16 | -5.38 [-9.64, 8.06] 15/16 | -6.52% | -3.43% |
| ssp585 | 2.0 °C | AOA inside | 117.49 / 227.66 | -9.52 [-15.56, -4.39] 16/16 | -17.00 [-24.43, 4.98] 15/16 | -8.10% | -7.47% |
| ssp585 | 2.0 °C | AOA outside | 102.20 / 156.81 | -9.18 [-16.15, -4.61] 16/16 | -8.11 [-13.35, 4.87] 15/16 | -8.98% | -5.17% |
| ssp585 | 3.0 °C | AOA inside | 117.49 / 227.66 | -14.51 [-21.83, -9.28] 16/16 | -26.95 [-36.11, -5.82] 16/16 | -12.35% | -11.84% |
| ssp585 | 3.0 °C | AOA outside | 102.20 / 156.81 | -14.41 [-23.97, -7.70] 16/16 | -13.86 [-20.99, -1.94] 16/16 | -14.10% | -8.84% |
| ssp585 | 4.0 °C | AOA inside | 117.49 / 227.66 | -19.47 [-27.42, -14.14] 12/12 | -37.31 [-46.37, -23.01] 12/12 | -16.57% | -16.39% |
| ssp585 | 4.0 °C | AOA outside | 102.20 / 156.81 | -19.85 [-31.35, -10.71] 12/12 | -19.76 [-28.11, -9.85] 12/12 | -19.42% | -12.60% |

### Study domain: domain_main vs sensitivity sub-domains (decision left to the parent)

| SSP | GWL | Domain | baseline POC / MAOC Pg (member mean) | ΔPOC mean [boot×GCM 95%] | ΔMAOC mean [boot×GCM 95%] | rel POC | rel MAOC | rel SOC |
|---|---:|---|---|---|---|---|---|---|
| ssp585 | 1.5 °C | domain_main (47,808 cells) | 219.69 / 384.47 | -13.51 [-23.91, -6.77] | -17.11 [-28.02, 19.56] | -6.15% | -4.45% | -5.07% |
| ssp585 | 1.5 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.45 / 230.34 | -7.64 [-13.71, -2.40] | -10.60 [-16.87, 13.58] | -6.04% | -4.60% | -5.11% |
| ssp585 | 2.0 °C | domain_main (47,808 cells) | 219.69 / 384.47 | -18.70 [-31.00, -10.61] | -25.12 [-37.23, 9.83] | -8.51% | -6.53% | -7.25% |
| ssp585 | 2.0 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.45 / 230.34 | -10.66 [-17.72, -5.69] | -15.61 [-22.46, 6.82] | -8.43% | -6.78% | -7.36% |
| ssp585 | 3.0 °C | domain_main (47,808 cells) | 219.69 / 384.47 | -28.92 [-44.98, -18.11] | -40.81 [-56.40, -7.85] | -13.17% | -10.61% | -11.54% |
| ssp585 | 3.0 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.45 / 230.34 | -16.64 [-25.53, -10.55] | -25.68 [-34.56, -4.48] | -13.16% | -11.15% | -11.86% |
| ssp585 | 4.0 °C | domain_main (47,808 cells) | 219.69 / 384.47 | -39.32 [-58.06, -25.92] | -57.07 [-73.19, -33.62] | -17.90% | -14.84% | -15.95% |
| ssp585 | 4.0 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.45 / 230.34 | -22.84 [-32.96, -15.58] | -36.11 [-45.29, -20.40] | -18.07% | -15.68% | -16.52% |
| ssp245 | 1.5 °C | domain_main (47,808 cells) | 219.69 / 384.47 | -12.94 [-22.71, -6.51] | -16.12 [-26.01, 19.53] | -5.89% | -4.19% | -4.81% |
| ssp245 | 1.5 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.45 / 230.34 | -7.35 [-12.93, -2.31] | -10.06 [-15.56, 13.26] | -5.81% | -4.37% | -4.88% |
| ssp245 | 2.0 °C | domain_main (47,808 cells) | 219.69 / 384.47 | -18.13 [-29.99, -10.35] | -23.87 [-35.71, 10.83] | -8.25% | -6.21% | -6.95% |
| ssp245 | 2.0 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.45 / 230.34 | -10.32 [-17.24, -5.38] | -14.95 [-21.53, 7.41] | -8.16% | -6.49% | -7.08% |
| ssp245 | 3.0 °C | domain_main (47,808 cells) | 219.69 / 384.47 | -27.95 [-43.55, -17.74] | -39.45 [-52.30, -22.98] | -12.72% | -10.26% | -11.16% |
| ssp245 | 3.0 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.45 / 230.34 | -16.08 [-24.74, -10.70] | -24.79 [-31.71, -14.04] | -12.72% | -10.76% | -11.45% |
| ssp245 | 4.0 °C | domain_main (47,808 cells) | 219.69 / 384.47 | -39.50 [-58.83, -25.67] | -54.62 [-69.48, -33.68] | -17.98% | -14.21% | -15.58% |
| ssp245 | 4.0 °C | legacy_like ∩ domain_main = strict_water (27,836 cells) | 126.45 / 230.34 | -22.50 [-32.95, -15.47] | -34.44 [-41.98, -20.79] | -17.80% | -14.95% | -15.96% |

**Why domain_main is larger than legacy (110.0 vs 72.4 Mkm²).** Land-cover fields in `grid_static_v2` are percent (0–100). Legacy code applied `veg_frac>=0.10` and `lc_water/snow<0.5` to them, i.e. in practice ≥0.1% vegetation and <0.5% water/snow. domain_main (`covariates/domain_mask_definition.json`) applies the stated intent (≥10% vegetation, <50% water/snow). That admits ~19.6k cells with 0.5–50% water and ~3.2k with 0.5–50% snow, and drops ~3.7k sparse-vegetation cells. All budgets weight cells by vegetated fraction × cell area, so mixed cells count only their vegetated share. domain_legacy_like (29,090 cells, 72.387 Mkm²) reproduces the legacy thresholds on top of the new organic-fraction mineral filter; the 11 legacy cells it lacks are organic-fraction boundary cases (organic_pixel_frac ≈ 0.50–0.51). strict_water = ≥10% vegetation with the legacy near-zero water/snow filter (27,836 cells). **The main domain was not changed; the choice is left to the parent/user.**

**Important:** domain_legacy_like is **not** a subset of domain_main. Inside domain_main it reduces exactly to strict_water (27,836 cells; checked cell-by-cell), which is why the projected legacy_like and strict_water rows were identical and only one is shown. The other 1,254 legacy_like cells (veg 0.1–9%; 3.377 Mkm² geometric but only 0.122 Mkm² vegetation-weighted, i.e. 0.2% of legacy_like's 60.970 Mkm² weighted area) lie outside domain_main and were not projected. Their effect on legacy_like totals is expected to be small given that weight, but it was **not computed**. Minimal increment if the parent wants exact legacy_like numbers: run 63 on those 1,254 cells only (all 104 members, full model + 200 boots), roughly 3% of the main run's prediction rows — a few minutes, no rerun of domain_main.

## 8. Resource use and what was not done

- CV + GAM: 88.8 s, peak RSS 280 MB (`61_train_cv_gam.py`).
- Bootstrap: NBOOT=200, last increment wall 43.7 s, RSS 229 MB (`62_paired_bootstrap.py`). Ensemble directory is modest on disk.
- Projection: wall 19666.2 s (327.8 min), peak RSS 1882 MB (`63_stream_project.py`). Member-mean percentile maps were written as compact parquet under `/workspace/topic2_POC_MAOC/revision_2026-11-25/proj_revision_v3`; no member×boot GeoTIFFs were kept.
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

- cv_summary: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries_v3/cv_summary.json`
- projection_summary: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries_v3/projection_summary.json`
- member_budgets: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries_v3/member_budgets.csv`
- domain_mask_definition: `/workspace/topic2_POC_MAOC/revision_2026-11-25/covariates/domain_mask_definition.json`
- boot_meta: `/workspace/topic2_POC_MAOC/revision_2026-11-25/ensembles_v3/boot_meta.json`
- gam_report: `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation_v3/gam_report.json`
- gam_report_full_MAT: `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation_v3/gam_report_full_MAT.json`
- cv_subsets: `/workspace/topic2_POC_MAOC/revision_2026-11-25/validation_v3/cv_metrics_by_subset.csv`
- Frozen numbers: `/workspace/topic2_POC_MAOC/revision_2026-11-25/summaries_v3/numbers_revision.json`
- This report: `/workspace/topic2_POC_MAOC/revision_2026-11-25/STAGE4_REPORT.md`
