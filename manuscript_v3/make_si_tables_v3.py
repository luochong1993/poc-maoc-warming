"""Generate parts/si_tables.md as a {{KEY}} template (no numbers typed). All projected values: pooled bootstrap x GCM medians (95% intervals)."""
from pathlib import Path
L = []
G = ['1.5', '2.0', '3.0', '4.0']; gl = lambda g: f"{float(g):g} °C"; t = lambda g: g.replace('.', '')
K = lambda k: '{{' + k + '}}'
L += ["**Supplementary Table 1 | Global committed changes in 0–30 cm POC and MAOC stocks.** Pooled bootstrap × GCM medians (95% intervals) of the change (Pg C) and relative change (%). The {{NGCM_SSP585_20}}-model SSP5-8.5 ensemble is the main result.", "",
      "| Scenario | Ensemble | GWL | *n* GCMs | ΔPOC (Pg C) | ΔPOC (%) | ΔMAOC (Pg C) | ΔMAOC (%) |", "|---|---|---|---|---|---|---|---|"]
for ssp, S in [('SSP585', 'SSP5-8.5'), ('SSP245', 'SSP2-4.5')]:
    for e, E in [('', '15 (main)' if ssp == 'SSP585' else '15'), ('_16', '16 (with BCC-CSM2-MR)')]:
        for g in G:
            T = f"{ssp}_{t(g)}{e}"
            L.append(f"| {S} | {E} | {gl(g)} | {K('NGCM_'+T)} | {K('DPOC_'+T+'_S')} ({K('DPOC_'+T+'_CI')}) | {K('RELPOC_'+T+'_S')} ({K('RELPOC_'+T+'_CI')}) | {K('DMAOC_'+T+'_S')} ({K('DMAOC_'+T+'_CI')}) | {K('RELMAOC_'+T+'_S')} ({K('RELMAOC_'+T+'_CI')}) |")
L += ["", "**Supplementary Table 2 | Committed changes by climate zone, land cover and AOA (SSP5-8.5, {{NGCM_SSP585_20}}-model ensemble).** Pooled bootstrap × GCM medians (95% intervals).", "",
      "| Subset | GWL | ΔPOC (Pg C) | ΔPOC (%) | ΔMAOC (Pg C) | ΔMAOC (%) |", "|---|---|---|---|---|---|"]
for k, n in [('BOREAL_POLAR', 'Boreal–polar'), ('TEMPERATE_HUMID', 'Temperate humid'), ('TROPICAL_HUMID', 'Tropical humid'), ('DRYLAND', 'Dryland'),
             ('CROPLAND', 'Cropland'), ('FOREST', 'Forest'), ('GRASSLAND', 'Grassland'), ('SHRUBLAND', 'Shrubland'), ('TUNDRA', 'Tundra'), ('AOA_IN', 'Inside AOA'), ('AOA_OUT', 'Outside AOA')]:
    for g in ['2.0', '4.0']:
        T = f"SSP585_{t(g)}_{k}"
        L.append(f"| {n} | {gl(g)} | {K('DPOC_'+T)} ({K('DPOC_'+T+'_CI')}) | {K('RELPOC_'+T)} | {K('DMAOC_'+T)} ({K('DMAOC_'+T+'_CI')}) | {K('RELMAOC_'+T)} |")
L += ["", "**Supplementary Table 3 | Partitioning metrics (SSP5-8.5, {{NGCM_SSP585_20}}-model ensemble).** Pooled bootstrap × GCM medians (95% intervals); ratios and shares were computed within each member before pooling.", "",
      "| GWL | MAOC:POC loss ratio | MAOC:POC ratio inside AOA | MAOC share of net loss | POC share of net loss | rel. POC − rel. MAOC (pp) | ΔfPOC area (pp) | ΔfPOC stock (pp) |", "|---|---|---|---|---|---|---|---|"]
for g in G:
    T = f"SSP585_{t(g)}"
    L.append(f"| {gl(g)} | {K('RATIO_MP_'+T)} ({K('RATIO_MP_'+T+'_CI')}) | {K('RATIO_MP_IN_'+T)} ({K('RATIO_MP_IN_'+T+'_CI')}) | {K('MSHARE_'+T)} ({K('MSHARE_'+T+'_CI')}) | {K('SHARE_'+T)} ({K('SHARE_'+T+'_CI')}) | {K('RELDIFF_'+T)} ({K('RELDIFF_'+T+'_CI')}) | {K('DFPOC_AREA_'+T)} ({K('DFPOC_AREA_'+T+'_CI')}) | {K('DFPOC_STOCK_'+T)} ({K('DFPOC_STOCK_'+T+'_CI')}) |")
L += ["", "**Supplementary Table 4 | Hierarchical radiocarbon turnover times by fraction and assumed measurement error σₘ.** exp(μ) is the population median turnover time (years; 95% posterior interval); the new-site interval is the 95% posterior predictive interval.", "",
      "| Fraction | *n* obs. | *n* studies | σₘ (‰) | exp(μ) (yr) | New site (yr) | Held-out 90% coverage (%) |", "|---|---|---|---|---|---|---|"]
for k, n in [('MAOC', 'MAOC (heavy fraction)'), ('POCFO', 'POC, free + occluded light (C-weighted)'), ('POCLU', 'POC, light (unspecified)'), ('POCFL', 'POC, free light'), ('POCOL', 'POC, occluded light')]:
    for sm in ['10', '20', '40']:
        L.append(f"| {n} | {K('C14_NOBS_'+k)} | {K('C14_NSTUD_'+k)} | {sm} | {K(f'TAU_{k}_SM{sm}')} ({K(f'TAU_{k}_SM{sm}_CI')}) | {K(f'TAUNEW_{k}_SM{sm}_CI')} | {K(f'HOLD_COV_{k}_SM{sm}')} |")
L += ["", "**Supplementary Table 5 | Conditional relaxation scenarios (SSP5-8.5, {{NGCM_SSP585_20}}-model ensemble).** Committed and realized changes (Pg C) and realized fractions (%); pooled bootstrap × GCM × τ medians (95% intervals). POC rows are sensitivity analyses because τ is not identified for POC. 'Single τ' uses τ = exp(μ) instead of the population distribution.", "",
      "| Fraction (τ) | GWL | Arrival years | Committed (Pg C) | Realized at arrival (Pg C) | Realized at arrival (%) | Realized +100 yr (%) | Single τ: at arrival / +100 yr (%) |", "|---|---|---|---|---|---|---|---|"]
for k, n in [('MAOC', 'MAOC'), ('POC', 'POC (free + occluded; sensitivity)'), ('POCLU', 'POC (light unspecified; sensitivity)')]:
    for g in G:
        T = f"{k}_{t(g)}"
        L.append(f"| {n} | {gl(g)} | {K('ARR_'+T)} | {K('COMM_'+T+'_S')} ({K('COMM_'+T+'_CI')}) | {K('RARR_'+T+'_S')} ({K('RARR_'+T+'_CI')}) | {K('FARR_'+T)} ({K('FARR_'+T+'_CI')}) | {K('F100_'+T)} ({K('F100_'+T+'_CI')}) | {K('FARR_'+T+'_X')} / {K('F100_'+T+'_X')} |")
L += ["", "**Supplementary Table 6 | MAOC loss, saturation and deficit by mineral class (SSP5-8.5, {{NGCM_SSP585_20}}-model ensemble).** Pooled bootstrap × GCM medians (95% intervals). Δdeficit equals −ΔMAOC. Baseline deficit and saturation are from the full-data models.", "",
      "| Stratum | GWL | ΔMAOC (%) | Decline in saturation (pp) | Δdeficit (Pg C) | Baseline saturation | Baseline deficit (Pg C) |", "|---|---|---|---|---|---|---|"]
for k, n in [('HM_ALL', 'HM, all vegetated'), ('LM_ALL', 'LM, all vegetated'), ('HM_TCROP', 'HM, temperate humid cropland'), ('LM_TCROP', 'LM, temperate humid cropland'), ('HM_TFOR', 'HM, temperate humid forest'), ('LM_TFOR', 'LM, temperate humid forest')]:
    for g in ['2.0', '4.0']:
        T = f"{k}_{t(g)}"
        L.append(f"| {n} | {gl(g)} | {K('RELDMAOC_'+T)} ({K('RELDMAOC_'+T+'_CI')}) | {K('DSAT_'+T)} ({K('DSAT_'+T+'_ABSCI')}) | {K('DDEF_'+T)} ({K('DDEF_'+T+'_CI')}) | {K('SAT0_'+k)} | {K('DEF0_'+k)} |")
L += ["", "**Supplementary Table 7 | Cross-validated skill.** Out-of-fold R^{2} and RMSE (g C kg^{−1}) on the original concentration scale. The last column gives R^{2} for the earlier configuration with bulk density as a predictor (POC/MAOC; Supplementary Note 7).", "",
      "| Scheme | Groups | POC R^{2} | POC RMSE | MAOC R^{2} | MAOC RMSE | R^{2} with bulk density |", "|---|---|---|---|---|---|---|"]
for S, n in [('SITE', 'Site-grouped tenfold'), ('B200', '200 km blocks'), ('B500', '500 km blocks')]:
    L.append(f"| {n} | {K('NGRP_'+S+'_POC')} | {K('R2_'+S+'_POC')} | {K('RMSE_'+S+'_POC')} | {K('R2_'+S+'_MAOC')} | {K('RMSE_'+S+'_MAOC')} | {K('V1_R2_'+S+'_POC')}/{K('V1_R2_'+S+'_MAOC')} |")
L.append("| GAM, site-grouped | {{NGRP_SITE_POC}} | {{R2_GAM_POC}} | – | {{R2_GAM_MAOC}} | – | – |")
L.append("| Full-data model, in-sample | – | {{R2_INS_POC}} | – | {{R2_INS_MAOC}} | – | – |")
L += ["", "**Supplementary Table 8 | MAOC radiocarbon turnover time by climate zone.** Hierarchical fit with σₘ = 20‰; exp(μ) in years (95% posterior interval).", "",
      "| Zone | *n* obs. | *n* studies | *n* sites | exp(μ) (yr) |", "|---|---|---|---|---|",
      "| All (global) | {{C14_NOBS_MAOC}} | {{C14_NSTUD_MAOC}} | {{C14_NSITE_MAOC}} | {{C14G_TAU}} ({{TAU_MAOC_SM20_CI}}) |",
      "| Temperate humid | {{C14TH_N_OBS}} | {{C14TH_N_STUDIES}} | {{C14TH_N_SITES}} | {{C14TH_TAU}} ({{C14TH_CI}}) |",
      "| Tropical humid | {{C14TR_N_OBS}} | {{C14TR_N_STUDIES}} | {{C14TR_N_SITES}} | {{C14TR_TAU}} ({{C14TR_CI}}) |",
      "| Dryland | {{C14DRY_N_OBS}} | {{C14DRY_N_STUDIES}} | {{C14DRY_N_SITES}} | {{C14DRY_TAU}} ({{C14DRY_CI}}) |",
      "| Boreal–polar | {{C14BP_NOBS}} | {{C14BP_NSTUD}} | – | not fitted |"]
L += ["", "**Supplementary Table 9 | Sensitivity of the realized MAOC fraction to temperature-dependent turnover.** Same population-τ integrator as the main scenarios (equation ({{EQ:relax}})) with equation ({{EQ:q10}}) embedded; *Q₁₀* = 1 recovers the main-text realized fractions. Δ*T* rises linearly from 1985 to (GWL − 0.5) °C at arrival (accounting for ≈0.5 °C of warming by 1985).", "",
      "| *Q₁₀* | 2 °C: at arrival (%) | 2 °C: +100 yr (%) | 4 °C: at arrival (%) | 4 °C: +100 yr (%) |", "|---|---|---|---|---|"]
for q, Q in [('10', '1 (constant τ)'), ('15', '1.5'), ('20', '2')]:
    L.append(f"| {Q} | {K(f'Q10_{q}_20_ARR')} | {K(f'Q10_{q}_20_100')} | {K(f'Q10_{q}_40_ARR')} | {K(f'Q10_{q}_40_100')} |")
L += ["", "**Supplementary Table 10 | Effect of removing bulk density from the concentration predictors.** Baseline stocks from the full-data models; changes are pooled bootstrap × GCM medians (95% intervals) for SSP5-8.5 with {{NGCM_SSP585_20}} GCMs.", "",
      "| Quantity | With bulk density (earlier configuration) | Without bulk density (this study) |", "|---|---|---|",
      "| Baseline POC (Pg C) | {{V1_POC0}} | {{POC0}} |", "| Baseline MAOC (Pg C) | {{V1_MAOC0}} | {{MAOC0}} |",
      "| ΔPOC at 2 °C (Pg C) | {{V1_DPOC_20}} ({{V1_DPOC_20_CI}}) | {{DPOC_SSP585_20_S}} ({{DPOC_SSP585_20_CI}}) |",
      "| ΔMAOC at 2 °C (Pg C) | {{V1_DMAOC_20}} ({{V1_DMAOC_20_CI}}) | {{DMAOC_SSP585_20_S}} ({{DMAOC_SSP585_20_CI}}) |",
      "| ΔPOC at 4 °C (Pg C) | {{V1_DPOC_40}} ({{V1_DPOC_40_CI}}) | {{DPOC_SSP585_40_S}} ({{DPOC_SSP585_40_CI}}) |",
      "| ΔMAOC at 4 °C (Pg C) | {{V1_DMAOC_40}} ({{V1_DMAOC_40_CI}}) | {{DMAOC_SSP585_40_S}} ({{DMAOC_SSP585_40_CI}}) |",
      "| ΔPOC at 4 °C (%) | {{V1_RELPOC_40}} ({{V1_RELPOC_40_CI}}) | {{RELPOC_SSP585_40_S}} ({{RELPOC_SSP585_40_CI}}) |",
      "| ΔMAOC at 4 °C (%) | {{V1_RELMAOC_40}} ({{V1_RELMAOC_40_CI}}) | {{RELMAOC_SSP585_40_S}} ({{RELMAOC_SSP585_40_CI}}) |",
      "| AOA area (Mkm^{2}) | {{V1_AREA_AOA_IN}} | {{AREA_AOA_IN}} |"]
Path('/workspace/topic2_POC_MAOC/revision_2026-11-25/manuscript_v3/parts/si_tables.md').write_text("\n".join(L) + "\n")
print(len(L), 'lines')
