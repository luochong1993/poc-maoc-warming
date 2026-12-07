#!/usr/bin/env python3
"""Stage-3 smoke test: timing and pipeline checks only.

HARD-CODED output root: revision_2026-11-25/pipeline/smoke/
Never writes to legacy figures/, numbers.json, or manuscript/.

Caps: 2 site-grouped folds, 2 paired site bootstraps, 1 GCM, 1 GWL.
Does not report global inventory losses. Models are marked SMOKE_NOT_A_RESULT.
"""
from __future__ import annotations

import json, os, resource, time, tracemalloc
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.model_selection import GroupKFold

REV = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25")
OUT = REV / "pipeline" / "smoke"
TRAIN = REV / "covariates" / "training_table_main_exact1e6_complete.csv"
SCHEMA = REV / "covariates" / "predictor_schema.json"
GRID = REV / "covariates" / "grid_soil_climate_0p5.parquet"
CLIM_FUTURE = Path("/workspace/topic1_TC/data/interim/v2/clim_gwl2.0_CanESM5_ssp585.parquet")
GCM_NAME = "CanESM5"
SSP = "ssp585"
GWL = 2.0

# Smoke-only, not a result configuration.
SEED = 20261125
N_FOLDS = 2
N_BOOT = 2
XGB_SMOKE = dict(
    n_estimators=80,
    max_depth=3,
    learning_rate=0.08,
    subsample=0.8,
    colsample_bytree=0.8,
    min_child_weight=10,
    reg_lambda=2.0,
    reg_alpha=0.5,
    tree_method="hist",
    n_jobs=4,
    random_state=SEED,
    verbosity=0,
)
LAYERS = [
    ("0-5cm", 0.0, 5.0, 5.0),
    ("5-15cm", 5.0, 15.0, 10.0),
    ("15-30cm", 15.0, 30.0, 15.0),
]
NUM = [
    "clim_MAT", "clim_DTR", "clim_TSEAS", "clim_MAP", "clim_PSEAS", "clim_PET",
    "moisture_deficit", "clim_AI", "elev",
    "sg_phh2o_interval_weighted", "sg_bdod_interval_weighted", "sg_cfvo_interval_weighted",
    "sg_clay_interval_weighted", "sg_silt_interval_weighted", "sg_sand_interval_weighted",
    "sg_cs_interval_weighted", "depth_top_cm", "depth_bot_cm", "thickness_cm",
]
CAT = ["method", "landcover"]
# Grid has no fractionation method; use a constant 'unknown' dummy (zeros if drop-in reindex).
# For smoke, predict with the most common training method dummies left at their
# training mix is wrong. We set method dummies to the training prevalence-weighted
# mean only if needed... Better: for grid stock test use a single placeholder
# method='particle_size' (majority in HQ) and also record that landcover must be
# supplied. Landcover on the 0.5° grid is not in the frozen grid file. For the
# Δ=0 identity we compare two predictions on the SAME design matrix, so landcover
# and method can be a fixed placeholder; they cancel in the difference.
PLACEHOLDER_METHOD = "particle_size"
PLACEHOLDER_LANDCOVER = "Forest"

FORBIDDEN_SUBSTRINGS = (
    "/topic2_POC_MAOC/figures",
    "/topic2_POC_MAOC/numbers.json",
    "/topic2_POC_MAOC/manuscript",
    "/topic2_POC_MAOC/models",
    "/topic2_POC_MAOC/proj",
    "/topic2_POC_MAOC/data/",
)


def assert_safe(path: Path):
    s = str(path.resolve())
    if not s.startswith(str(OUT.resolve())):
        raise RuntimeError(f"Refusing to write outside smoke dir: {path}")
    for bad in FORBIDDEN_SUBSTRINGS:
        if bad in s and "/revision_2026-11-25/" not in s:
            raise RuntimeError(f"Refusing legacy path: {path}")


def rss_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0  # Linux: kB


def now():
    return datetime.now().isoformat(timespec="seconds")


def design(df, dummy_cols=None):
    Xn = df[NUM].astype(float).reset_index(drop=True)
    Xc = pd.get_dummies(df[CAT], prefix=CAT, drop_first=False)
    if dummy_cols is not None:
        Xc = Xc.reindex(columns=dummy_cols, fill_value=0)
    X = pd.concat([Xn, Xc.reset_index(drop=True)], axis=1)
    return X, list(Xc.columns)


def metrics(y, p):
    y = np.asarray(y, float); p = np.asarray(p, float)
    ss_res = np.sum((y - p) ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    return {
        "n": int(len(y)),
        "R2": float(1 - ss_res / ss_tot) if ss_tot > 0 else None,
        "RMSE": float(np.sqrt(np.mean((y - p) ** 2))),
        "MAE": float(np.mean(np.abs(y - p))),
    }


def layer_design(grid, dummy_cols, clim: pd.DataFrame, method, landcover):
    """Interval-average design for each SoilGrids layer (not a 22.5 cm point)."""
    frames = []
    for lay, top, bot, thick in LAYERS:
        d = pd.DataFrame({
            "clim_MAT": clim["MAT"].values if "MAT" in clim.columns else clim["clim_MAT"].values,
            "clim_DTR": clim["DTR"].values if "DTR" in clim.columns else clim["clim_DTR"].values,
            "clim_TSEAS": clim["TSEAS"].values if "TSEAS" in clim.columns else clim["clim_TSEAS"].values,
            "clim_MAP": clim["MAP"].values if "MAP" in clim.columns else clim["clim_MAP"].values,
            "clim_PSEAS": clim["PSEAS"].values if "PSEAS" in clim.columns else clim["clim_PSEAS"].values,
            "clim_PET": clim["PET"].values if "PET" in clim.columns else clim["clim_PET"].values,
            "elev": grid["elev"].values,
            "sg_phh2o_interval_weighted": grid[f"sg_phh2o_{lay}"].values,
            "sg_bdod_interval_weighted": grid[f"sg_bdod_{lay}"].values,
            "sg_cfvo_interval_weighted": grid[f"sg_cfvo_{lay}"].values,
            "sg_clay_interval_weighted": grid[f"sg_clay_{lay}"].values,
            "sg_silt_interval_weighted": grid[f"sg_silt_{lay}"].values,
            "sg_sand_interval_weighted": grid[f"sg_sand_{lay}"].values,
            "sg_cs_interval_weighted": grid[f"sg_cs_{lay}"].values,
            "depth_top_cm": top,
            "depth_bot_cm": bot,
            "thickness_cm": thick,
            "method": method,
            "landcover": landcover,
        })
        pet = d["clim_PET"].to_numpy(float)
        mp = d["clim_MAP"].to_numpy(float)
        d["moisture_deficit"] = pet - mp
        ai = np.full(len(d), np.nan)
        ok = np.isfinite(pet) & (pet > 1.0) & np.isfinite(mp)
        ai[ok] = mp[ok] / pet[ok]
        d["clim_AI"] = ai
        frames.append(d)
    # Stack layers then design (same dummy cols)
    X_layers = []
    for d in frames:
        X, _ = design(d, dummy_cols=dummy_cols)
        X_layers.append(X)
    return frames, X_layers


def stocks_from_conc(grid, conc_by_layer):
    """kg C m-2 over 0-30 cm: sum conc(g/kg)*BD(g/cm3)*thick(cm)*(1-cfvo/100)/100."""
    acc = np.zeros(len(grid), dtype=float)
    for lay, _t, _b, thick in LAYERS:
        conc = conc_by_layer[lay]
        bd = grid[f"sg_bdod_{lay}"].to_numpy(float)
        cf = grid[f"sg_cfvo_{lay}"].to_numpy(float)
        acc += conc * bd * thick * (1.0 - cf / 100.0) / 100.0
    return acc


def main():
    t_all = time.perf_counter()
    tracemalloc.start()
    OUT.mkdir(parents=True, exist_ok=True)
    assert_safe(OUT / "touch")
    timings = []
    def mark(name, t1, extra=None):
        rec = {"step": name, "wall_s": round(time.perf_counter() - t1, 3), "rss_mb": round(rss_mb(), 1)}
        if extra:
            rec.update(extra)
        timings.append(rec)
        print(json.dumps(rec), flush=True)

    t = time.perf_counter()
    train = pd.read_csv(TRAIN)
    schema = json.loads(SCHEMA.read_text())
    grid_all = pd.read_parquet(GRID)
    grid = grid_all[grid_all["predictable_0p5"]].reset_index(drop=True)
    future = pd.read_parquet(CLIM_FUTURE)
    assert len(future) == len(grid_all)
    fut = future.iloc[grid["grid_idx_0p5"].to_numpy(int)].reset_index(drop=True)
    base_clim = grid[["clim_MAT", "clim_DTR", "clim_TSEAS", "clim_MAP", "clim_PSEAS", "clim_PET"]].rename(
        columns={c: c.replace("clim_", "") for c in ["clim_MAT", "clim_DTR", "clim_TSEAS", "clim_MAP", "clim_PSEAS", "clim_PET"]}
    )
    mark("load_tables", t, {"n_train": int(len(train)), "n_sites": int(train.site_id.nunique()),
                             "n_grid_predictable": int(len(grid))})

    # --- 2-fold site-grouped CV, both pools, paired groups ---
    t = time.perf_counter()
    groups = train["site_id"].astype(str).to_numpy()
    gkf = GroupKFold(n_splits=N_FOLDS)
    dummy_cols = None
    X_all, dummy_cols = design(train)
    cv = {"POC_g_kg": {"oof": np.full(len(train), np.nan), "folds": []},
          "MAOC_g_kg": {"oof": np.full(len(train), np.nan), "folds": []}}
    fold_ids = np.full(len(train), -1, dtype=int)
    for k, (tr, te) in enumerate(gkf.split(X_all, train["POC_g_kg"], groups)):
        fold_ids[te] = k
        for ycol in ("POC_g_kg", "MAOC_g_kg"):
            model = xgb.XGBRegressor(**XGB_SMOKE)
            model.fit(X_all.iloc[tr], train[ycol].iloc[tr].to_numpy(float))
            pred = model.predict(X_all.iloc[te])
            cv[ycol]["oof"][te] = pred
            cv[ycol]["folds"].append(metrics(train[ycol].iloc[te], pred) | {"fold": k, "n_train": int(len(tr))})
    cv_summary = {y: {"oof": metrics(train[y], cv[y]["oof"]), "folds": cv[y]["folds"]} for y in cv}
    mark("cv_2fold_both_pools", t, {"cv_oof_POC_RMSE": cv_summary["POC_g_kg"]["oof"]["RMSE"],
                                    "cv_oof_MAOC_RMSE": cv_summary["MAOC_g_kg"]["oof"]["RMSE"]})

    # --- 2 paired site bootstraps (same site draw for both pools) ---
    t = time.perf_counter()
    sites = train["site_id"].astype(str).unique()
    rng = np.random.default_rng(SEED)
    boots = []
    boot_models = {"POC_g_kg": [], "MAOC_g_kg": []}
    for b in range(N_BOOT):
        draw = rng.choice(sites, size=len(sites), replace=True)
        # keep all rows of drawn sites; preserve multiplicity of sites
        parts = [train[train.site_id.astype(str) == s] for s in draw]
        boot_df = pd.concat(parts, ignore_index=True)
        Xb, _ = design(boot_df, dummy_cols=dummy_cols)
        rec = {"boot": b, "n_rows": int(len(boot_df)), "n_unique_sites_in_draw": int(len(set(draw)))}
        for ycol in ("POC_g_kg", "MAOC_g_kg"):
            model = xgb.XGBRegressor(**{**XGB_SMOKE, "random_state": SEED + 10 * b})
            model.fit(Xb, boot_df[ycol].to_numpy(float))
            boot_models[ycol].append(model)
        boots.append(rec)
    mark("paired_bootstrap_2_both_pools", t, {"boots": boots})

    # Full smoke fit (for projection timing only)
    t = time.perf_counter()
    full = {}
    for ycol in ("POC_g_kg", "MAOC_g_kg"):
        m = xgb.XGBRegressor(**XGB_SMOKE)
        m.fit(X_all, train[ycol].to_numpy(float))
        full[ycol] = m
    mark("full_fit_both_pools", t)

    # --- Interval operator + Δ=0 when future climate := baseline ---
    t = time.perf_counter()
    _frames, X_base_layers = layer_design(grid, dummy_cols, base_clim, PLACEHOLDER_METHOD, PLACEHOLDER_LANDCOVER)
    # Identity: use the exact same climate table as "future"
    _f2, X_same_layers = layer_design(grid, dummy_cols, base_clim, PLACEHOLDER_METHOD, PLACEHOLDER_LANDCOVER)
    delta0 = {}
    for ycol in ("POC_g_kg", "MAOC_g_kg"):
        conc_b = {}; conc_s = {}
        for (lay, *_), Xb, Xs in zip(LAYERS, X_base_layers, X_same_layers):
            conc_b[lay] = full[ycol].predict(Xb)
            conc_s[lay] = full[ycol].predict(Xs)
        stk_b = stocks_from_conc(grid, conc_b)
        stk_s = stocks_from_conc(grid, conc_s)
        diff = stk_s - stk_b
        delta0[ycol] = {
            "max_abs_delta_kg_m2": float(np.nanmax(np.abs(diff))),
            "n_nonzero_gt_0": int(np.sum(np.abs(diff) > 0)),
            "n_nonzero_gt_1e-12": int(np.sum(np.abs(diff) > 1e-12)),
            "n_cells": int(np.isfinite(diff).sum()),
            "pass": bool(np.nanmax(np.abs(diff)) == 0.0),
        }
    mark("delta0_baseline_cloned_as_future", t, {"delta0": delta0})

    # --- Time one real GCM field through the same operator (no global loss reported) ---
    t = time.perf_counter()
    _ff, X_fut_layers = layer_design(grid, dummy_cols, fut, PLACEHOLDER_METHOD, PLACEHOLDER_LANDCOVER)
    # predict full + 2 boots, both pools, to time the pipeline; store only timing and finite counts
    n_predict = 0
    for ycol in ("POC_g_kg", "MAOC_g_kg"):
        models = [full[ycol]] + boot_models[ycol]
        for model in models:
            for X in X_fut_layers:
                pred = model.predict(X)
                n_predict += int(np.isfinite(pred).sum())
    mark("one_gcm_interval_predict_full_plus_2boots", t, {
        "gcm": GCM_NAME, "ssp": SSP, "gwl": GWL,
        "n_finite_layer_predictions": n_predict,
        "note": "Timing only. No inventory, no global delta, no realised fraction.",
    })

    # Persist fold/boot assignments and OOF (smoke diagnostics, not results)
    t = time.perf_counter()
    pred_path = OUT / "smoke_oof_and_folds.csv"
    assert_safe(pred_path)
    out_df = train[["observation_id", "site_id", "POC_g_kg", "MAOC_g_kg"]].copy()
    out_df["fold"] = fold_ids
    out_df["oof_POC"] = cv["POC_g_kg"]["oof"]
    out_df["oof_MAOC"] = cv["MAOC_g_kg"]["oof"]
    out_df.to_csv(pred_path, index=False)
    # Marked model files — not for reuse as paper results
    for ycol, m in full.items():
        p = OUT / f"SMOKE_NOT_A_RESULT_{ycol}.json"
        assert_safe(p)
        m.save_model(p)
        # prepend a text banner via sidecar
    banner = OUT / "SMOKE_NOT_A_RESULT.txt"
    assert_safe(banner)
    banner.write_text(
        "These XGB JSON files are a Stage-3 pipeline smoke test only.\n"
        "They are not a paper result, not a full model, and must not be reused for figures or numbers.\n"
        f"Params: {json.dumps(XGB_SMOKE)}\nFolds={N_FOLDS} boots={N_BOOT} gcm={GCM_NAME} gwl={GWL} ssp={SSP}\n"
    )
    mark("write_smoke_outputs", t)

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    disk = OUT.stat().st_mtime  # placeholder; compute dir size
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    report = {
        "title": "Stage-3 smoke test (timing and pipeline only)",
        "generated_local": now(),
        "timezone": "Asia/Shanghai (UTC+8)",
        "SMOKE_NOT_A_RESULT": True,
        "caps": {"n_folds": N_FOLDS, "n_boot": N_BOOT, "n_gcm": 1, "n_gwl": 1,
                 "gcm": GCM_NAME, "ssp": SSP, "gwl": GWL,
                 "xgb_smoke": XGB_SMOKE},
        "sample": {
            "table": str(TRAIN),
            "n_rows": int(len(train)),
            "n_sites": int(train.site_id.nunique()),
            "n_publications": int(train.publication.nunique()),
            "n_grid_predictable": int(len(grid)),
        },
        "cv_oof": cv_summary,
        "delta0_test": delta0,
        "delta0_all_pass": all(v["pass"] for v in delta0.values()),
        "timings": timings,
        "resource": {
            "peak_tracemalloc_mb": round(peak / 1024 / 1024, 2),
            "ru_maxrss_mb": round(rss_mb(), 1),
            "smoke_dir_bytes": int(size),
            "total_wall_s": round(time.perf_counter() - t_all, 3),
        },
        "outputs_only_under": str(OUT),
        "did_not_write": ["legacy figures/", "numbers.json", "manuscript/", "models/", "proj/"],
        "interval_operator": "Three-layer interval-mean predictions (0-5, 5-15, 15-30) integrated with layer BD and cfvo; 0-30 bulk is not treated as a 22.5 cm point.",
        "not_reported": "No global Pg loss, no realised-fraction year, no 14C tau.",
    }
    rep_path = OUT / "smoke_report.json"
    assert_safe(rep_path)
    rep_path.write_text(json.dumps(report, indent=2, default=str))
    print(json.dumps({
        "delta0_all_pass": report["delta0_all_pass"],
        "total_wall_s": report["resource"]["total_wall_s"],
        "rss_mb": report["resource"]["ru_maxrss_mb"],
        "smoke_dir_bytes": report["resource"]["smoke_dir_bytes"],
        "report": str(rep_path),
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
