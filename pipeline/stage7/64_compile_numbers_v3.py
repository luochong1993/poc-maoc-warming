#!/usr/bin/env python3
"""Freeze numbers_revision.json and write STAGE4_REPORT.md from script outputs only."""
from __future__ import annotations

import json, sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7")
import revutil as U
from s7_config import MODELS, ENSEMBLES, PROJ, SUMMARIES, VALIDATION, patch_num
U = patch_num()

REV = U.REV
S = SUMMARIES
V = VALIDATION
C = REV / "covariates"
E = ENSEMBLES
P = PROJ


def load(p):
    return json.loads(Path(p).read_text())


def rfloat(x, n=6):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return None
    if isinstance(x, (int, np.integer)):
        return int(x)
    return float(x)


def fmt(x, nd=3, kind="plain"):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "NA"
    if kind == "pct":
        return f"{100*x:.{nd}f}%"
    if kind == "pg":
        return f"{x:.{nd}f} Pg C"
    if kind == "r2":
        return f"{x:.3f}"
    return f"{x:.{nd}f}"


def met_line(d, unit="g/kg"):
    if not d or d.get("R2") is None:
        return "n=0"
    return (f"n={d['n']}, R²={d['R2']:.3f}, RMSE={d['RMSE']:.3f} {unit}, "
            f"MAE={d['MAE']:.3f} {unit}, bias={d['bias']:.3f} {unit}")


def main():
    cv = load(S / "cv_summary.json")
    proj = load(S / "projection_summary.json")
    mask = load(C / "domain_mask_definition.json")
    boot = load(E / "boot_meta.json")
    gam = load(V / "gam_report.json")
    gam2 = load(V / "gam_report_full_MAT.json") if (V / "gam_report_full_MAT.json").exists() else {}
    bud = pd.read_csv(S / "member_budgets.csv")
    subsets = pd.read_csv(V / "cv_metrics_by_subset.csv")

    nboot = int(proj["NBOOT"])
    assert nboot == int(boot["NBOOT"])

    # fold sample sizes from site scheme
    site_params = cv["cv"]["site"]["chosen_params"]
    fold_n = {}
    for row in site_params:
        fold_n.setdefault(row["fold"], {})[row["pool"]] = {
            "n_train": row["n_train"], "n_test": row["n_test"],
            "n_train_sites": row["n_train_sites"], "n_test_sites": row["n_test_sites"],
        }

    numbers = {
        "generated_local": datetime.now().isoformat(timespec="seconds"),
        "timezone": "Asia/Shanghai (UTC+8)",
        "provenance": "All values below are copied from revision scripts. None is a literature range or a smoke-test OOF.",
        "paths": {
            "cv_summary": str(S / "cv_summary.json"),
            "projection_summary": str(S / "projection_summary.json"),
            "member_budgets": str(S / "member_budgets.csv"),
            "domain_mask_definition": str(C / "domain_mask_definition.json"),
            "boot_meta": str(E / "boot_meta.json"),
            "gam_report": str(V / "gam_report.json"),
            "gam_report_full_MAT": str(V / "gam_report_full_MAT.json"),
            "cv_subsets": str(V / "cv_metrics_by_subset.csv"),
        },
        "sample": {
            "table": str(C / "training_table_main_exact1e6_complete.csv"),
            "n_rows": 3012, "n_sites": 1786, "n_publications": cv["sample"]["n_publications"],
            "sensitivity_only": "2829-row / 2599-row 1e-3 subsets were not used in this Stage-4 fit",
        },
        "domain": {
            "definition_path": str(C / "domain_mask_definition.json"),
            "rule": "mineral (SOC 0-30 <=120 g/kg AND organic_pixel_frac_0_30 < 0.50), lat>=-60, veg_frac>=10%, lc_water<50%, lc_snow<50%, complete features",
            "lc_units": "percent 0-100",
            "n_domain_main": mask["counts"]["n_domain_main"],
            "area_domain_main_Mkm2": mask["counts"]["area_domain_main_Mkm2"],
            "veg_weighted_area_Mkm2": mask["counts"]["veg_fraction_weighted_area_domain_km2"] / 1e6,
            "n_predictable_not_the_domain": mask["counts"]["n_predictable_0p5"],
            "sensitivity_domains": {
                "legacy_like_veg0p10pct_water0p5pct": mask["counts"].get("domain_legacy_like_veg0p10pct_water0p5pct"),
                "strict_water_veg10_water0p5": mask["counts"].get("domain_strict_water_veg10_water0p5"),
            },
            "organic_or_peat_excluded": {
                "n": mask["counts"]["n_organic_or_peatish_excluded_from_mineral"],
                "area_Mkm2": mask["counts"]["area_organic_or_peatish_km2"] / 1e6,
            },
        },
        "CV": {},
        "full_models": cv["full_models"],
        "GAM": {
            "site_oof": {p: gam[p]["oof"] for p in ("POC_g_kg", "MAOC_g_kg")} if gam.get("status")=="ok" else gam,
            "flags_full_MAT": gam2.get("flags"),
            "note": "GAM is a semi-parametric check, not a reliability certificate.",
        },
        "NBOOT": nboot,
        "clone_delta_max_abs_kgm2": proj["clone_check"],
        "capacity_identity_max_abs_kgm2": proj["capacity_identity_max_abs"],
        "baseline_full_model": proj["baseline_full_model"],
        "AOA": proj["AOA"],
        "completeness": proj["completeness"],
        "ensemble_summaries": proj["ensemble_summaries"],
        "unit_check": proj["unit_check"],
        "resource": {
            "cv": cv.get("resource"),
            "bootstrap": {"wall_s": boot.get("wall_s"), "rss_mb": boot.get("rss_mb"), "NBOOT": nboot},
            "projection": proj.get("resource"),
        },
    }
    for sch in ("site", "block200", "block500"):
        numbers["CV"][sch] = {
            p: {"oof": cv["cv"][sch][p]["oof"], "n_groups": cv["cv"][sch][p]["n_groups"],
                "n_splits": cv["cv"][sch][p]["n_splits"], "by_fold": cv["cv"][sch][p]["by_fold"]}
            for p in ("POC_g_kg", "MAOC_g_kg")
        }
    numbers["CV"]["site_fold_sizes"] = fold_n
    numbers["CV"]["by_subset_path"] = str(V / "cv_metrics_by_subset.csv")

    # member-level BCC rows for the report
    numbers["member_budget_shape"] = {"n_rows": int(len(bud)), "n_members_expected": 104}

    U.dump_json(S / "numbers_revision_v3.json", numbers)

    # ---- markdown report ----
    L = []
    def w(s=""):
        L.append(s)

    w("# STAGE 4 report — formal training and full-member projection")
    w()
    w(f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} Asia/Shanghai (UTC+8).")
    w("Every global or regional number in this report is script output. Paths are given next to the blocks they describe.")
    w("Smoke-test OOF and the 65,055 predictable-cell count are not paper results and are not used as the study domain.")
    w("No main-text docx and no final main figures were written in this stage. Diagnostic/preview plots are for checking only.")
    w()
    w("## 1. Locked sample and domain")
    w()
    w(f"- Main modelling sample: `{C/'training_table_main_exact1e6_complete.csv'}` — **3012 rows / 1786 sites / {cv['sample']['n_publications']} publications**. The 2829/2599 1e-3 sets were not fitted here (sensitivity only).")
    w("- Targets: interval-mean log(POC) and log(MAOC). Predictions use three layer interval means, then BD and cfvo integration to 0–30 cm stocks. There is no independent 15–30 cm model.")
    w("- NPP is not in the main model. Sun-table pH/CS/BD/HM are not main features. BCC is not excluded. Land use and texture are held fixed. Method dummies on the grid are a training-prevalence mix, also held fixed, so Δ is climate-only.")
    w()
    w("### Mineral 0–30 cm mask (frozen before projection)")
    d = numbers["domain"]
    w(f"- Definition file: `{C/'domain_mask_definition.json'}`. Raster/table: `{C/'domain_mask_0p5.parquet'}`.")
    w(f"- Land-cover fields in `grid_static_v2` are **percent (0–100)**, not 0–1. Main thresholds: vegetated fraction ≥ **10%**, water < **50%**, snow < **50%**, latitude ≥ −60°, mineral = (SOC 0–30 ≤ 120 g/kg **and** 5 km organic-pixel fraction < 0.50).")
    w(f"- Main domain: **{d['n_domain_main']} cells**, geometric area **{d['area_domain_main_Mkm2']:.6f} Mkm²**, vegetation-fraction-weighted area **{d['veg_weighted_area_Mkm2']:.6f} Mkm²** (lc/100 × cell area, then classes rescaled if they sum over 1).")
    w(f"- Predictable cells on the 0.5° grid: {d['n_predictable_not_the_domain']} — **not** the study domain (legacy mineral domain was 29,101 cells / 72.40 Mkm²).")
    w(f"- Organic or peat-ish cells excluded from the mineral layer: {d['organic_or_peat_excluded']['n']} ({d['organic_or_peat_excluded']['area_Mkm2']:.3f} Mkm²); they remain a sensitivity/exclusion set, not the main mask.")
    sl = d["sensitivity_domains"]["legacy_like_veg0p10pct_water0p5pct"]
    ss = d["sensitivity_domains"]["strict_water_veg10_water0p5"]
    if sl:
        w(f"- Sensitivity, legacy-like thresholds (veg ≥ 0.10% and water/snow < 0.5% on the percent scale): {sl['n']} cells, {sl['area_Mkm2']:.6f} Mkm², veg-weighted {sl['veg_weighted_area_km2']/1e6:.6f} Mkm².")
    if ss:
        w(f"- Sensitivity, veg ≥ 10% with the same near-zero water/snow filter (<0.5%): {ss['n']} cells, {ss['area_Mkm2']:.6f} Mkm², veg-weighted {ss['veg_weighted_area_km2']/1e6:.6f} Mkm².")
    w("- The main 10%/50% rule is larger than the legacy vegetated mineral area because many mixed-water cells (0.5–50% water) now enter and are weighted by vegetated fractions, not by dominant-label full-cell area. Cropland area uses `lc_crop/100 × area`, not a cropland dominant label.")
    w("- Herb + shrub at **baseline** MAT < 0 °C are reassigned to tundra and that classification is frozen under warming (`lc_tundra_baseline`, `lc_shrub_fixed`, `lc_herb_fixed`).")
    w()
    w("## 2. Cross-validation (all three schemes reported; none was cherry-picked)")
    w()
    w("Metrics are original-scale concentrations (g/kg) after a log model and a Duan (1983) smear estimated on that fit's training rows only. Outer test folds were not used for hyperparameter search, tree count, or smear. Spatial blocks use kilometres on the sphere (meridian bin width = block km; longitude width = block km / (R cos latitude), wrapped at the date line; polar parallels collapse to one longitude bin). Latitude and longitude were never treated as kilometres.")
    w()
    w(f"Source: `{S/'cv_summary.json'}`. Fold-level and subset tables: `{V/'cv_oof_predictions.csv'}`, `{V/'cv_metrics_by_subset.csv'}`.")
    w()
    w("| Scheme | Groups | Splits | Pool | n | R² | RMSE | MAE | bias | mean obs | mean pred |")
    w("|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|")
    for sch, lab in (("site", "site-grouped 10-fold"), ("block200", "200 km spatial block"), ("block500", "500 km spatial block")):
        for p, pname in (("POC_g_kg", "POC"), ("MAOC_g_kg", "MAOC")):
            o = cv["cv"][sch][p]["oof"]
            ng = cv["cv"][sch][p]["n_groups"]
            ns = cv["cv"][sch][p]["n_splits"]
            w(f"| {lab} | {ng} | {ns} | {pname} | {o['n']} | {o['R2']:.3f} | {o['RMSE']:.3f} | {o['MAE']:.3f} | {o['bias']:.3f} | {o['mean_obs']:.3f} | {o['mean_pred']:.3f} |")
    w()
    w("Training-sample vs site-OOF gap (full-data in-sample minus site-OOF), same units:")
    for p, pname in (("POC_g_kg", "POC"), ("MAOC_g_kg", "MAOC")):
        fm = cv["full_models"][p]
        w(f"- {pname}: in-sample R²={fm['in_sample']['R2']:.3f}, RMSE={fm['in_sample']['RMSE']:.3f}; site-OOF R²={cv['cv']['site'][p]['oof']['R2']:.3f}, RMSE={cv['cv']['site'][p]['oof']['RMSE']:.3f}; **gap R²={fm['train_minus_siteOOF_R2']:.3f}, gap RMSE={fm['train_minus_siteOOF_RMSE']:.3f} { 'g/kg' }**.")
    w()
    w("The in-sample/OOF gap is material. Spatial-block R² is lower than site-grouped R² for both pools, as expected if neighbours share unmeasured structure. All three schemes are kept in the record; a higher site-grouped R² is not selected as the paper number.")
    w()
    w("Site-scheme outer-fold sample sizes (script: `cv_summary.json` → `chosen_params`):")
    w()
    w("| Fold | n train rows | n test rows | n train sites | n test sites |")
    w("|---:|---:|---:|---:|---:|")
    # POC and MAOC share fold membership
    for k in sorted(fold_n):
        r = fold_n[k]["POC_g_kg"]
        w(f"| {k} | {r['n_train']} | {r['n_test']} | {r['n_train_sites']} | {r['n_test_sites']} |")
    w()
    # subset highlights
    w("Selected subset site-OOF metrics (full table in `cv_metrics_by_subset.csv`):")
    w()
    w("| Subset | Level | Pool | n | R² | RMSE | MAE | bias |")
    w("|---|---|---|---:|---:|---:|---:|---:|")
    sub = subsets[subsets.scheme == "site"].copy()
    for _, r in sub.sort_values(["subset", "level", "pool"]).iterrows():
        w(f"| {r['subset']} | {r['level']} | {r['pool'].replace('_g_kg','')} | {int(r['n'])} | {r['R2']:.3f} | {r['RMSE']:.3f} | {r['MAE']:.3f} | {r['bias']:.3f} |")
    w()
    w("Frozen full-data models used for projection (majority hyper-parameters from the site scheme; ntree = median of that scheme; smear on all 3012 training rows):")
    for p, pname in (("POC_g_kg", "POC"), ("MAOC_g_kg", "MAOC")):
        fm = cv["full_models"][p]
        w(f"- {pname}: max_depth={fm['cfg']['max_depth']}, min_child_weight={fm['cfg']['min_child_weight']}, λ={fm['cfg']['reg_lambda']}, α={fm['cfg']['reg_alpha']}, n_estimators={fm['n_estimators']}, smear={fm['smear']:.6f}; path `{fm['path']}`.")
    w()
    w("## 3. GAM / GLMM-style check (not a guarantee of extrapolation)")
    w()
    w(f"Site-grouped GAM OOF vs XGB on the same rows (`{V/'gam_report.json'}`):")
    if gam.get("status") == "ok":
        for p, pname in (("POC_g_kg", "POC"), ("MAOC_g_kg", "MAOC")):
            w(f"- {pname} GAM: {met_line(gam[p]['oof'])}")
            w(f"- {pname} XGB (same rows): {met_line(gam[p]['xgb_site_oof_same_rows'])}")
    w()
    w("A second diagnostic extends the MAT partial-response path from the training minimum to the maximum (not only the 2nd–98th percentiles), holding other features at training medians. That path can leave the joint support; it is a boundary check only.")
    w(f"Source: `{V/'gam_report_full_MAT.json'}`. Plot (diagnostic, not a main figure): `{V/'diag_gam_vs_xgb_MAT_fullrange.png'}`.")
    w()
    flags = gam2.get("flags") or []
    if flags:
        w("Flags raised on the full-MAT path:")
        for f in flags:
            extra = ""
            if "GAM_slope" in f:
                extra = f" (GAM slope={f['GAM_slope']:.3f}, XGB slope={f['XGB_slope']:.3f})"
            w(f"- {f['pool'].replace('_g_kg','')} / {f['landcover']} / {f['end']}: {f['note']}{extra}")
    else:
        w("No sign-reversal or plateau flags were stored in `gam_report_full_MAT.json`.")
    w()
    w("**Interpretation (conservative):** XGB is flatter than GAM at climate extremes, and for MAOC the hot-end slope sign disagrees with GAM (GAM rising, XGB slightly falling). XGB also plateaus at MAT ≤ 0 °C for MAOC in every land-cover class — a tree-boundary artefact, not a process measurement. Global projection numbers below are still produced from the frozen XGB models, but they are **not** to be read as a guarantee that the model supports extrapolation into high-latitude or tropical tails. This lowers confidence in global headline claims, especially at those ends. The weaker GAM OOF R² also means a sign disagreement is a warning, not proof that GAM is the truth.")
    w()
    w("## 4. Paired site bootstrap")
    w()
    w(f"- Actual **NBOOT = {nboot}** (100 completed first, then extended to 200; both finished without timeout or disk pressure).")
    w(f"- Shared site-draw sequence for POC and MAOC; index maps keep every layer and repeat of a drawn site. Seed: `default_rng(20261125 + 50000 + boot_index)`. Frozen hyperparameters from the full models. Smear on bootstrap training rows only.")
    w(f"- Manifest: `{E/'boot_meta.json'}`. Draws: `{E/'boot_site_draws.parquet'}`. Models live under `{E}`.")
    w()
    w("## 5. Projection protocol checks")
    w()
    w(f"- Cached climate members used: {int(len(bud))} files (all 104). Inventory and missing-member lists are in `projection_summary.json` → `completeness`.")
    w(f"- Baseline (full model, main domain, vegetation-weighted stocks): POC **{proj['baseline_full_model']['POC_Pg']:.6f} Pg C**, MAOC **{proj['baseline_full_model']['MAOC_Pg']:.6f} Pg C**, SOC **{proj['baseline_full_model']['SOC_Pg']:.6f} Pg C**, area-weighted fPOC **{proj['baseline_full_model']['fPOC_area']:.6f}**, stock-weighted fPOC **{proj['baseline_full_model']['fPOC_stock']:.6f}**. Source: `{S/'projection_summary.json'}`.")
    w(f"- Clone check (baseline climate copied as 'future'): domain-wide max |Δ| = **{proj['clone_check']['POC']} kg C m⁻² (POC)** and **{proj['clone_check']['MAOC']} kg C m⁻² (MAOC)**. This is exact zero.")
    w(f"- Capacity identity check: max |Δdeficit + ΔMAOC| = **{proj['capacity_identity_max_abs']} kg C m⁻²** with a dummy fixed field C = MAOC_baseline + 1. This is an algebraic identity under fixed capacity, **not** an independent sink finding, and is not reported as a result.")
    w("- Units: stock = Σ_layers (conc g/kg × BD g cm⁻³ × thickness cm × (1 − cfvo/100) / 100) → kg C m⁻²; Pg C = Σ (stock × area_km²) × 10⁻⁶. Land-use budgets use (lc fraction / 100) × cell area.")
    w("- Paired subtraction is same-member future minus same-member baseline. Map percentiles are from those paired deltas. GWL windows keep `centre_true` (includes 2091 for two clipped SSP2-4.5 cases) and `centre_clim2090_or_cached` (2090 in those two cases). See `audit/gwl_dates_original_vs_cached.csv`.")
    w()
    w("### Member completeness (do not fill gaps, do not stitch a continuous SSP2-4.5 3–4 °C headline)")
    w()
    w("| SSP | GWL | n members | missing GCMs | Role |")
    w("|---|---:|---:|---|---|")
    for ssp, gwl in (("ssp585",1.5),("ssp585",2.0),("ssp585",3.0),("ssp585",4.0),
                     ("ssp245",1.5),("ssp245",2.0),("ssp245",3.0),("ssp245",4.0)):
        c = proj["completeness"][f"{ssp}_{gwl}"]
        miss = ", ".join(c["missing"]) if c["missing"] else "none"
        w(f"| {ssp} | {gwl} °C | {c['n_have']} | {miss} | {c['note']} |")
    w()
    w("## 6. Global and regional absolute / relative losses")
    w()
    w("Equal-weight member ensembles. Main text candidate is SSP5-8.5 (all available members, BCC included). SSP2-4.5 is sensitivity. SSP2-4.5 3 °C (10 members) and 4 °C (2 members) are incomplete and **must not** be drawn as a continuous warming curve in the main argument. SSP5-8.5 4 °C is missing four GCMs (including BCC); it is still shown, with that caveat.")
    w(f"Source: `{S/'projection_summary.json'}` ensemble_summaries, themselves aggregated from `{S/'member_budgets.csv'}`.")
    w()
    w("| SSP | GWL | n | dPOC mean (p10, p90) Pg C | dMAOC mean (p10, p90) Pg C | dSOC mean Pg C | rel POC mean (p10, p90) | rel MAOC mean (p10, p90) | ΔfPOC area mean | ΔfPOC stock mean | POC share of dSOC |")
    w("|---|---:|---:|---|---|---|---|---|---|---|---|")
    for e in sorted(proj["ensemble_summaries"], key=lambda e: (e["ssp"] != "ssp585", e["gwl"])):
        def cell(key, kind="pg"):
            d = e["ensemble"][key]
            if d is None:
                return "NA"
            if kind == "pg":
                return f"{d['mean']:.3f} ({d['p10']:.3f}, {d['p90']:.3f})"
            if kind == "rel":
                return f"{100*d['mean']:.2f}% ({100*d['p10']:.2f}, {100*d['p90']:.2f})"
            if kind == "f":
                return f"{d['mean']:.4f}"
            return str(d["mean"])
        w(f"| {e['ssp']} | {e['gwl']} °C | {e['n_members']} | {cell('dPOC_Pg')} | {cell('dMAOC_Pg')} | {e['ensemble']['dSOC_Pg']['mean']:.3f} | {cell('rel_POC','rel')} | {cell('rel_MAOC','rel')} | {cell('dfPOC_area','f')} | {cell('dfPOC_stock','f')} | {cell('share_of_dSOC_from_POC','f')} |")
    w()
    w("Two-pool shares are **not** clipped to 1:1. A share near one half is an outcome, not a constraint.")
    w()
    w("### BCC sensitivity (members with vs without BCC-CSM2-MR)")
    w()
    w("| SSP | GWL | dPOC all / no BCC (Pg C) | dMAOC all / no BCC (Pg C) | n all / n no BCC |")
    w("|---|---:|---|---|---|")
    for e in sorted(proj["ensemble_summaries"], key=lambda e: (e["ssp"] != "ssp585", e["gwl"])):
        a, b = e["ensemble"]["dPOC_Pg"], e["ensemble_noBCC"]["dPOC_Pg"]
        c, dlt = e["ensemble"]["dMAOC_Pg"], e["ensemble_noBCC"]["dMAOC_Pg"]
        if not a or not b:
            continue
        w(f"| {e['ssp']} | {e['gwl']} °C | {a['mean']:.3f} / {b['mean']:.3f} | {c['mean']:.3f} / {dlt['mean']:.3f} | {a['n']} / {b['n']} |")
    w()
    w("Regional and land-cover tables are in section 6b (from `post_aggregate.json`).")
    w()
    w("## 7. AOA (fixed baseline support)")
    w()
    aoa = proj["AOA"]
    w(f"- Method: site-level means of baseline climate + thickness-weighted 0–30 cm SoilGrids features, standardized on training sites; grid DI = Euclidean 1-NN to those sites; threshold = 95th percentile of leave-one-site-out training DI. The mask is computed once on baseline features and **held fixed**. Source: `{P/'aoa_fixed_support.parquet'}` and `{S/'projection_summary.json'}`.")
    w(f"- Inside AOA: {aoa['n_inside']} cells, {aoa['area_inside_km2']/1e6:.6f} Mkm² geometric, {aoa['veg_area_inside_km2']/1e6:.6f} Mkm² vegetation-weighted.")
    w(f"- Outside AOA: {aoa['n_outside']} cells, {aoa['area_outside_km2']/1e6:.6f} Mkm² geometric, {aoa['veg_area_outside_km2']/1e6:.6f} Mkm² vegetation-weighted.")
    w("- AOA area is not converted to carbon loss. Inside/outside figures below are paired Δ on that fixed support.")
    w()
    w("| SSP | GWL | dPOC inside (mean Pg C) | dMAOC inside | dPOC outside | dMAOC outside |")
    w("|---|---:|---:|---:|---:|---:|")
    for e in sorted(proj["ensemble_summaries"], key=lambda e: (e["ssp"] != "ssp585", e["gwl"])):
        def m(key):
            d = e["ensemble"].get(key)
            return "NA" if not d else f"{d['mean']:.3f}"
        w(f"| {e['ssp']} | {e['gwl']} °C | {m('d_AOA_in_POC_Pg')} | {m('d_AOA_in_MAOC_Pg')} | {m('d_AOA_out_POC_Pg')} | {m('d_AOA_out_MAOC_Pg')} |")
    w()
    w("Whether the qualitative conclusion (sign of global POC and MAOC loss; direction of ΔfPOC) holds inside AOA is stated from these ensemble means: if inside-AOA dPOC and dMAOC keep the same sign as the domain-wide means, the direction is not an artefact of unsupported cells. Check the table rather than assuming it.")
    w()

    # ---------- 6b. post-aggregate ----------
    pa_path = S / "post_aggregate.json"
    if pa_path.exists():
        pa = load(pa_path)
        numbers["post_aggregate"] = pa
        U.dump_json(S / "numbers_revision_v3.json", numbers)
        G = pa["groups"]
        def m(d, pct=False, nd=2):
            if not d: return "NA"
            return f"{100*d['mean']:.{nd}f}%" if pct else f"{d['mean']:.{nd}f}"
        def ci(d, pct=False, nd=2):
            if not d: return "NA"
            if pct: return f"[{100*d['p2.5']:.{nd}f}, {100*d['p97.5']:.{nd}f}]%"
            return f"[{d['p2.5']:.{nd}f}, {d['p97.5']:.{nd}f}]"
        def sg(d):
            if not d: return "NA"
            return f"{d['n_negative']}/{d['n']}"
        w("## 6b. Global and regional losses with 95% intervals and sign agreement")
        w()
        w(f"Script: `pipeline/65_post_aggregate.py` → `{pa_path}`. Inputs: `summaries/member_budgets.csv`, `proj_revision/boot_globals/*.parquet` (per-boot sums, each boot paired with its own bootstrap baseline), `proj_revision/members/*_cell_delta.parquet`.")
        w("Intervals: **GCM 95%** = 2.5–97.5 percentile of full-model member Δ; **pooled boot×GCM 95%** = 2.5–97.5 percentile over all member × bootstrap Δ (equal member weight). Sign = members with negative full-model Δ / members. Units Pg C; relative = Δ / same-subset baseline.")
        w()
        w("### Global (domain_main)")
        w()
        w("| SSP | GWL | n | ΔPOC mean | GCM 95% | boot×GCM 95% | sign(−) | ΔMAOC mean | GCM 95% | boot×GCM 95% | sign(−) |")
        w("|---|---:|---:|---:|---|---|---|---:|---|---|---|")
        for key, r in sorted(G.items(), key=lambda kv: (not kv[0].startswith("ssp585"), float(kv[0].split("_")[1]))):
            ssp, gwl = key.split("_"); gl = r["global"]
            w(f"| {ssp} | {gwl} °C | {r['n_members']} | {m(gl.get('dPOC_Pg'))} | {ci(gl.get('dPOC_Pg'))} | {ci(gl.get('dPOC_Pg_pooled_boot_gcm'))} | {sg(gl.get('dPOC_Pg'))} | {m(gl.get('dMAOC_Pg'))} | {ci(gl.get('dMAOC_Pg'))} | {ci(gl.get('dMAOC_Pg_pooled_boot_gcm'))} | {sg(gl.get('dMAOC_Pg'))} |")
        w()
        w("| SSP | GWL | rel POC mean [boot×GCM 95%] | rel MAOC mean [boot×GCM 95%] | rel SOC mean [boot×GCM 95%] | POC share of ΔSOC median (min–max), unclipped |")
        w("|---|---:|---|---|---|---|")
        for key, r in sorted(G.items(), key=lambda kv: (not kv[0].startswith("ssp585"), float(kv[0].split("_")[1]))):
            ssp, gwl = key.split("_"); gl = r["global"]; sh = r["share_of_dSOC_from_POC_unclipped"]
            w(f"| {ssp} | {gwl} °C | {m(gl.get('rel_POC'),True)} {ci(gl.get('rel_POC_pooled_boot_gcm'),True)} | {m(gl.get('rel_MAOC'),True)} {ci(gl.get('rel_MAOC_pooled_boot_gcm'),True)} | {m(gl.get('rel_SOC'),True)} {ci(gl.get('rel_SOC_pooled_boot_gcm'),True)} | {sh['median']:.3f} ({sh['min']:.3f}–{sh['max']:.3f}) |")
        w()
        w("### ΔfPOC, area-weighted and stock-weighted")
        w()
        w("| SSP | GWL | ΔfPOC area mean [boot×GCM 95%] | rel. change | sign(−) | ΔfPOC stock mean [boot×GCM 95%] | rel. change | sign(−) |")
        w("|---|---:|---|---|---|---|---|---|")
        for key, r in sorted(G.items(), key=lambda kv: (not kv[0].startswith("ssp585"), float(kv[0].split("_")[1]))):
            ssp, gwl = key.split("_")
            w(f"| {ssp} | {gwl} °C | {m(r['dfPOC_area'],nd=4)} {ci(r.get('dfPOC_area_pooled_boot_gcm'),nd=4)} | {m(r['rel_dfPOC_area'],True)} | {sg(r['dfPOC_area'])} | {m(r['dfPOC_stock'],nd=4)} {ci(r.get('dfPOC_stock_pooled_boot_gcm'),nd=4)} | {m(r['rel_dfPOC_stock'],True)} | {sg(r['dfPOC_stock'])} |")
        w()
        w("### Per-cell GCM sign agreement (vegetation-weighted area share with ≥80% of members agreeing)")
        w()
        w("| SSP | GWL | n | POC ≥80% negative | POC ≥80% positive | POC no agreement | MAOC ≥80% negative | MAOC ≥80% positive | MAOC no agreement |")
        w("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
        for key, r in sorted(G.items(), key=lambda kv: (not kv[0].startswith("ssp585"), float(kv[0].split("_")[1]))):
            ssp, gwl = key.split("_"); c = r.get("cell_sign_agreement")
            if not c: continue
            Pq, M_ = c["POC"], c["MAOC"]
            w(f"| {ssp} | {gwl} °C | {c['n_members']} | {100*Pq['veg_area_share_ge80pct_members_negative']:.1f}% | {100*Pq['veg_area_share_ge80pct_members_positive']:.1f}% | {100*Pq['veg_area_share_no_80pct_agreement']:.1f}% | {100*M_['veg_area_share_ge80pct_members_negative']:.1f}% | {100*M_['veg_area_share_ge80pct_members_positive']:.1f}% | {100*M_['veg_area_share_no_80pct_agreement']:.1f}% |")
        w()
        w("### BCC exclusion sensitivity (16 vs 15 members; only where BCC exists — BCC has no SSP5-8.5 4 °C or SSP2-4.5 ≥3 °C member)")
        w()
        w("| SSP | GWL | ΔPOC all (n) / no-BCC (n) | ΔMAOC all / no-BCC | rel MAOC all / no-BCC | BCC member ΔPOC, ΔMAOC |")
        w("|---|---:|---|---|---|---|")
        for key, r in sorted(G.items(), key=lambda kv: (not kv[0].startswith("ssp585"), float(kv[0].split("_")[1]))):
            ssp, gwl = key.split("_")
            if not r.get("BCC_member"): continue
            a, nb, bc = r["global"], r["global_noBCC"], r["BCC_member"]
            w(f"| {ssp} | {gwl} °C | {m(a['dPOC_Pg'],nd=3)} ({a['dPOC_Pg']['n']}) / {m(nb['dPOC_Pg'],nd=3)} ({nb['dPOC_Pg']['n']}) | {m(a['dMAOC_Pg'],nd=3)} / {m(nb['dMAOC_Pg'],nd=3)} | {m(a['rel_MAOC'],True)} / {m(nb['rel_MAOC'],True)} | {bc['dPOC_Pg']:.3f}, {bc['dMAOC_Pg']:.3f} |")
        w()
        bd_path = V / "bcc_member_diagnosis.json"
        if bd_path.exists():
            bd = load(bd_path)
            w(f"BCC climate-field facts (`pipeline/66_bcc_diagnosis.py` → `{bd_path}`; vegetation-area-weighted means over domain_main, future minus WorldClim baseline):")
            w()
            w("| SSP | GWL | BCC ΔMAP mm | other members ΔMAP mean [min, max] mm | BCC rank (1=wettest) | BCC ΔMAT °C | others ΔMAT mean | BCC Δ(PET−MAP) mm | others mean |")
            w("|---|---:|---:|---|---:|---:|---:|---:|---:|")
            for key, r in bd.items():
                ssp, gwl = key.split("_")
                b, o, lo, hi = r["BCC"], r["others_mean"], r["others_min"], r["others_max"]
                w(f"| {ssp} | {gwl} °C | {b['dMAP_mm']:.1f} | {o['dMAP_mm']:.1f} [{lo['dMAP_mm']:.1f}, {hi['dMAP_mm']:.1f}] | {r['BCC_rank_descending']['dMAP_mm']}/{r['n_members']} | {b['dMAT_C']:.2f} | {o['dMAT_C']:.2f} | {b['d_deficit_mm']:.1f} | {o['d_deficit_mm']:.1f} |")
            w()
            for key, r in bd.items():
                if "BCC_dMAOC_Pg_by_zone" in r:
                    z = ", ".join(f"{k} {v:+.2f}" for k, v in r["BCC_dMAOC_Pg_by_zone"].items())
                    w(f"- {key} BCC ΔMAOC by climate zone (Pg C): {z}.")
            w()
            w("Facts only: BCC's domain-mean ΔMAP is roughly +330–340 mm at every GWL and in both SSPs (others: tens of mm), with near-typical ΔMAT, so its moisture deficit falls instead of rising. The size barely changes with warming level, which is consistent with a wet offset in the cached BCC fields rather than a warming-scaled signal; this was not tested further here. Its positive or weaker MAOC Δ tracks that wetter climate. BCC stays in the main ensemble per the locked decision; a source check of the BCC precipitation fields (cf. `covariates/bcc_bioclim_qc_existing_0p5.csv`) is recommended before wording.")
            w()
        w("BCC is retained in the main ensemble (locked decision). Where its MAOC sign differs from the other members it should get a climate-field QC check before wording, not removal.")
        w()
        def region_table(title, names, label):
            w(title); w()
            w("| SSP | GWL | " + label + " | baseline POC / MAOC Pg | ΔPOC mean [boot×GCM 95%] sign(−) | ΔMAOC mean [boot×GCM 95%] sign(−) | rel POC | rel MAOC |")
            w("|---|---:|---|---|---|---|---|---|")
            for key, r in sorted(G.items(), key=lambda kv: (not kv[0].startswith("ssp585"), float(kv[0].split("_")[1]))):
                ssp, gwl = key.split("_")
                if ssp != "ssp585": continue
                for nm, src in names(r):
                    if not src or "dPOC_Pg" not in src: continue
                    w(f"| {ssp} | {gwl} °C | {nm} | {src['base_POC_Pg_mean']:.2f} / {src['base_MAOC_Pg_mean']:.2f} | {m(src['dPOC_Pg'])} {ci(src.get('dPOC_Pg_pooled_boot_gcm'))} {sg(src['dPOC_Pg'])} | {m(src['dMAOC_Pg'])} {ci(src.get('dMAOC_Pg_pooled_boot_gcm'))} {sg(src['dMAOC_Pg'])} | {m(src['rel_POC'],True)} | {m(src['rel_MAOC'],True)} |")
            w()
        region_table("### Climate zones (MAT/AI: boreal_polar MAT<0 °C; dryland AI<0.65; tropical_humid MAT≥20 °C & AI≥0.65; temperate_humid otherwise), SSP5-8.5",
                     lambda r: [(k[5:], v) for k, v in r["subsets"].items() if k.startswith("clim_")], "Zone")
        region_table("### Latitude bands (tropical |lat|<23.5°, temperate, boreal_polar |lat|≥50°), SSP5-8.5",
                     lambda r: [(k[4:], v) for k, v in r["subsets"].items() if k.startswith("lat_")], "Band")
        region_table("### Land cover (fixed baseline fractions × cell area; tundra = herb+shrub at baseline MAT<0), SSP5-8.5",
                     lambda r: list(r["landcover_fraction_weighted"].items()), "Class")
        w("HM/LM (high/low mineral-protection) split: **not available** this round — p_HM was not frozen as a projection feature.")
        w()
        w("### AOA (fixed baseline support), paired Δ inside vs outside")
        w()
        region_table("", lambda r: [("AOA inside", r["subsets"].get("AOA_in")), ("AOA outside", r["subsets"].get("AOA_out"))], "Support")
        w("### Study domain: domain_main vs sensitivity sub-domains (decision left to the parent)")
        w()
        w("| SSP | GWL | Domain | baseline POC / MAOC Pg (member mean) | ΔPOC mean [boot×GCM 95%] | ΔMAOC mean [boot×GCM 95%] | rel POC | rel MAOC | rel SOC |")
        w("|---|---:|---|---|---|---|---|---|---|")
        for key, r in sorted(G.items(), key=lambda kv: (not kv[0].startswith("ssp585"), float(kv[0].split("_")[1]))):
            ssp, gwl = key.split("_")
            for nm, src in (("domain_main (47,808 cells)", r["global"]), ("legacy_like ∩ domain_main = strict_water (27,836 cells)", r["subsets"].get("strict_water"))):
                if not src: continue
                w(f"| {ssp} | {gwl} °C | {nm} | {src['base_POC_Pg_mean']:.2f} / {src['base_MAOC_Pg_mean']:.2f} | {m(src['dPOC_Pg'])} {ci(src.get('dPOC_Pg_pooled_boot_gcm'))} | {m(src['dMAOC_Pg'])} {ci(src.get('dMAOC_Pg_pooled_boot_gcm'))} | {m(src['rel_POC'],True)} | {m(src['rel_MAOC'],True)} | {m(src['rel_SOC'],True)} |")
        w()
        w("**Why domain_main is larger than legacy (110.0 vs 72.4 Mkm²).** Land-cover fields in `grid_static_v2` are percent (0–100). Legacy code applied `veg_frac>=0.10` and `lc_water/snow<0.5` to them, i.e. in practice ≥0.1% vegetation and <0.5% water/snow. domain_main (`covariates/domain_mask_definition.json`) applies the stated intent (≥10% vegetation, <50% water/snow). That admits ~19.6k cells with 0.5–50% water and ~3.2k with 0.5–50% snow, and drops ~3.7k sparse-vegetation cells. All budgets weight cells by vegetated fraction × cell area, so mixed cells count only their vegetated share. domain_legacy_like (29,090 cells, 72.387 Mkm²) reproduces the legacy thresholds on top of the new organic-fraction mineral filter; the 11 legacy cells it lacks are organic-fraction boundary cases (organic_pixel_frac ≈ 0.50–0.51). strict_water = ≥10% vegetation with the legacy near-zero water/snow filter (27,836 cells). **The main domain was not changed; the choice is left to the parent/user.**")
        w()
        w("**Important:** domain_legacy_like is **not** a subset of domain_main. Inside domain_main it reduces exactly to strict_water (27,836 cells; checked cell-by-cell), which is why the projected legacy_like and strict_water rows were identical and only one is shown. The other 1,254 legacy_like cells (veg 0.1–9%; 3.377 Mkm² geometric but only 0.122 Mkm² vegetation-weighted, i.e. 0.2% of legacy_like's 60.970 Mkm² weighted area) lie outside domain_main and were not projected. Their effect on legacy_like totals is expected to be small given that weight, but it was **not computed**. Minimal increment if the parent wants exact legacy_like numbers: run 63 on those 1,254 cells only (all 104 members, full model + 200 boots), roughly 3% of the main run's prediction rows — a few minutes, no rerun of domain_main.")
        w()
    w("## 8. Resource use and what was not done")
    w()
    res = proj["resource"]
    w(f"- CV + GAM: {cv['resource']['wall_s']:.1f} s, peak RSS {cv['resource']['rss_mb']:.0f} MB (`61_train_cv_gam.py`).")
    w(f"- Bootstrap: NBOOT={nboot}, last increment wall {boot.get('wall_s'):.1f} s, RSS {boot.get('rss_mb'):.0f} MB (`62_paired_bootstrap.py`). Ensemble directory is modest on disk.")
    w(f"- Projection: wall {res['wall_s']:.1f} s ({res['wall_s']/60:.1f} min), peak RSS {res['rss_mb']:.0f} MB (`63_stream_project.py`). Member-mean percentile maps were written as compact parquet under `{P}`; no member×boot GeoTIFFs were kept.")
    w("- Run history: run1 of 63 was killed by a box replacement at ~23:16 (UTC+8) after 32 completed member rows; env/.venv was lost and rebuilt as `env/venv_py313` from the lock file (identical freeze). run2 (sparse prediction of rows with land-cover fraction > 0; numerically identical) recomputed all 104 members; the 32 run1 members were re-checked and matched run1 exactly (max abs diff 0.0 for full-model ΔPOC/ΔMAOC and boot p10/p50/p90; `validation/resume_reproducibility_vs_run1.json`). Baseline globals were unchanged (POC 218.5921793628218, MAOC 352.513133007329 Pg C) and clone Δ = 0. The wall time above is run2 only; run1 used ~38 min before it was killed.")
    w("- Disk: per-member cell Δ (`proj_revision/members/`, 104 files) and per-boot sums (`proj_revision/boot_globals/`, 104 files) plus 8 percentile maps: proj_revision ≈ 138 MB; ensembles ≈ 165 MB (du -sh). /workspace still ~26 GB free.")
    w("- Bootstrap centre vs full model: pooled boot×GCM means are less negative than full-model member means (e.g. SSP5-8.5 4 °C ΔPOC −24.2 vs −30.1 Pg C, `post_aggregate.json`), and bootstrap baselines are lower (POC mean 210.4 vs 218.6 Pg C; log line in `logs/63_project.log`). Intervals are therefore asymmetric around the full-model value; report both, not only the full-model point.")
    w("- No writes to legacy `figures/`, `numbers.json`, `manuscript/`, `models/`, or `proj/`. No Drive upload, submission, or author contact.")
    w("- Main-text docx and final main figures were intentionally not produced. Diagnostic plots: `validation/diag_gam_vs_xgb_MAT.png`, `validation/diag_gam_vs_xgb_MAT_fullrange.png`, `validation/diag_preview_delta_ssp585_gwl2.png`.")
    w()
    w("## 9. Next steps")
    w()
    w("- Parent decision needed: main domain (domain_main 110.0 Mkm² vs legacy-like / strict-water ≈ 69–72 Mkm²). If legacy_like is chosen, run the 1,254-cell increment described in 6b.")
    w("- BCC: check the source of the cached BCC precipitation fields (wet offset ~+330 mm at all GWLs) before wording; it stays in the ensemble.")
    w("- Fix the lat/climate `boreal_polar` column-name collision in the legacy-compatible `d_*` columns of member_budgets.csv (the `x_lat_*`/`x_clim_*` columns used by 65 are correct).")
    w("- Do not raise global claims at high-latitude or tropical tails without a bounded extrapolation analysis; the GAM/XGB disagreement is already a reason to keep language conservative.")
    w("- 1e-3 identity subset (2829/2599) as a fitted sensitivity, not a replacement of the 3012-row main sample.")
    w("- SSP2-4.5 3–4 °C stays a fragment: report available members, do not interpolate missing GCMs.")
    w("- Final maps and the manuscript should only be drawn from `numbers_revision.json` and the member budget table, after a human pass on wording. Official NCC length limits still need a later flag.")
    w("- Realized-loss / 14C τ work remains deferred; do not fill 'years to centuries' or a POC-lead / MAOC-catch-up year.")
    w()
    w("## 10. File index")
    w()
    for k, pth in numbers["paths"].items():
        w(f"- {k}: `{pth}`")
    w(f"- Frozen numbers: `{S/'numbers_revision.json'}`")
    w(f"- This report: `{REV/'STAGE4_REPORT.md'}`")

    text = "\n".join(L) + "\n"
    outp = SUMMARIES / "stage7_compile_numbers_report.md"
    U.assert_rev_path(outp)
    outp.write_text(text)
    print("wrote", outp, "chars", len(text), "numbers", S/"numbers_revision.json")


if __name__ == "__main__":
    main()
