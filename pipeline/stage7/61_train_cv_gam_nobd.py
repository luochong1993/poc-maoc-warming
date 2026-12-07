#!/usr/bin/env python3
"""Stage-7 no-BD XGB CV (site, 200 km, 500 km) + GAM comparison.

Writes only under models_v3/, validation_v3/, summaries_v3/. SoilGrids BD is
removed from concentration predictors; cfvo is kept. Outer test folds are never
used for tuning or early stopping.
"""
from __future__ import annotations

import json, sys, time, resource
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.model_selection import GroupKFold

sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7")
import revutil as U
from s7_config import MODELS, VALIDATION, SUMMARIES, patch_num
U = patch_num()

TRAIN = U.REV / "covariates" / "training_table_main_exact1e6_complete.csv"
OUT_M = MODELS
OUT_V = VALIDATION
OUT_S = SUMMARIES
for p in (OUT_M, OUT_V, OUT_S):
    p.mkdir(parents=True, exist_ok=True)

POOLS = ("POC_g_kg", "MAOC_g_kg")
PARAM_GRID = [
    dict(max_depth=d, min_child_weight=mcw, reg_lambda=lam, reg_alpha=0.5)
    for d in (3, 4)
    for mcw in (10, 20)
    for lam in (2.0, 8.0)
]
N_EST = 400
ES_ROUNDS = 30
LEARNING_RATE = 0.05
N_OUTER = 10
INNER_SITE_FRAC = 0.25  # of outer-train sites, for tuning + early stopping only


def rss_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def xgb_params(cfg, seed):
    return dict(
        n_estimators=N_EST,
        max_depth=cfg["max_depth"],
        min_child_weight=cfg["min_child_weight"],
        reg_lambda=cfg["reg_lambda"],
        reg_alpha=cfg["reg_alpha"],
        learning_rate=LEARNING_RATE,
        subsample=0.8,
        colsample_bytree=0.8,
        tree_method="hist",
        n_jobs=4,
        random_state=seed,
        verbosity=0,
        early_stopping_rounds=ES_ROUNDS,
        eval_metric="rmse",
    )


def fit_log(Xtr, ytr, Xva=None, yva=None, cfg=None, seed=U.SEED):
    ytr = np.asarray(ytr, float)
    assert np.all(ytr > 0)
    ylog = np.log(ytr)
    kw = xgb_params(cfg, seed)
    if Xva is None:
        kw.pop("early_stopping_rounds")
        m = xgb.XGBRegressor(**kw)
        m.fit(Xtr, ylog)
        sm = U.smear_factor(ylog, m.predict(Xtr))
        ntree = int(m.n_estimators)
    else:
        m = xgb.XGBRegressor(**kw)
        m.fit(Xtr, ylog, eval_set=[(Xva, np.log(np.asarray(yva, float)))], verbose=False)
        ntree = int(m.best_iteration) + 1 if hasattr(m, "best_iteration") and m.best_iteration is not None else int(m.n_estimators)
        # smear from training fit only (not validation)
        sm = U.smear_factor(ylog, m.predict(Xtr))
    return m, sm, ntree


def predict_log(m, smear, X):
    return U.inv_log(m.predict(X), smear)


def unique_sites_split(sites, frac, rng):
    uniq = np.unique(sites.astype(str))
    rng.shuffle(uniq)
    n_va = max(1, int(round(len(uniq) * frac)))
    va_set = set(uniq[:n_va])
    tr_set = set(uniq[n_va:])
    if not tr_set:
        tr_set, va_set = va_set, set()
    s = sites.astype(str)
    return np.array([i for i, x in enumerate(s) if x in tr_set], dtype=int), \
           np.array([i for i, x in enumerate(s) if x in va_set], dtype=int)


def tune_on_inner(X, y, sites, rng, seed):
    """Pick hyperparams + ntree using an inner site holdout. No outer-test rows."""
    tr, va = unique_sites_split(sites, INNER_SITE_FRAC, rng)
    if len(va) == 0 or len(tr) == 0:
        tr = np.arange(len(y)); va = tr[: max(1, len(y)//5)]
    best = None
    for cfg in PARAM_GRID:
        m, sm, ntree = fit_log(X.iloc[tr], y[tr], X.iloc[va], y[va], cfg, seed)
        pred = predict_log(m, sm, X.iloc[va])
        met = U.metrics(y[va], pred)
        score = met["RMSE"]
        if best is None or score < best["RMSE"]:
            best = {**cfg, "RMSE": score, "ntree": ntree, "val_metrics": met}
    return best


def groups_for_scheme(df, scheme):
    if scheme == "site":
        return df["site_id"].astype(str).to_numpy()
    if scheme == "block200":
        return U.spatial_block_ids(df.latitude.to_numpy(), df.longitude.to_numpy(), 200.0)
    if scheme == "block500":
        return U.spatial_block_ids(df.latitude.to_numpy(), df.longitude.to_numpy(), 500.0)
    raise ValueError(scheme)


def n_splits_ok(groups, requested=10):
    n = len(np.unique(groups))
    return max(2, min(requested, n))


def subset_metrics(df, ycol, pred, key, label_fn):
    rows = []
    labels = label_fn(df)
    for lab in sorted(pd.unique(labels), key=lambda x: str(x)):
        msk = labels == lab
        rows.append({"subset": key, "level": str(lab), "pool": ycol, **U.metrics(df.loc[msk, ycol], pred[msk])})
    return rows


def main():
    t_all = time.perf_counter()
    df = pd.read_csv(TRAIN)
    assert len(df) == 3012
    df["lat_zone"] = U.lat_zone(df.latitude)
    df["climate_zone"] = U.climate_zone(df.clim_MAT, df.clim_AI)
    df["depth_group"] = U.depth_group(df.interval_class, df.depth_top_cm, df.depth_bot_cm)
    df["block200"] = groups_for_scheme(df, "block200")
    df["block500"] = groups_for_scheme(df, "block500")

    X_all, dummy_cols = U.design(df)
    features = list(X_all.columns)
    assert "sg_bdod_interval_weighted" not in features, features
    assert "sg_cfvo_interval_weighted" in features

    fold_tbl = df[["observation_id", "site_id", "latitude", "longitude", "landcover",
                   "interval_class", "depth_group", "lat_zone", "climate_zone"]].copy()
    fold_tbl["block200_id"] = df["block200"]
    fold_tbl["block500_id"] = df["block500"]

    all_subset_rows = []
    cv_store = {}

    for scheme in ("site", "block200", "block500"):
        groups = groups_for_scheme(df, scheme)
        ns = n_splits_ok(groups, N_OUTER)
        print(f"=== CV {scheme} n_groups={len(np.unique(groups))} n_splits={ns}", flush=True)
        gkf = GroupKFold(n_splits=ns)
        oof = {p: np.full(len(df), np.nan) for p in POOLS}
        in_sample = {p: np.full(len(df), np.nan) for p in POOLS}
        fold_id = np.full(len(df), -1, dtype=int)
        chosen = []
        t0 = time.perf_counter()
        for k, (tr, te) in enumerate(gkf.split(X_all, df[POOLS[0]], groups)):
            fold_id[te] = k
            SCHEME_SEED = {"site": 0, "block200": 10000, "block500": 20000}
            rng = np.random.default_rng(U.SEED + SCHEME_SEED[scheme] + k)
            for pool in POOLS:
                y = df[pool].to_numpy(float)
                best = tune_on_inner(X_all.iloc[tr], y[tr], df.site_id.iloc[tr].to_numpy(), rng, U.SEED + k)
                # refit on all outer-train with chosen ntree (no test leakage)
                cfg = {k2: best[k2] for k2 in ("max_depth", "min_child_weight", "reg_lambda", "reg_alpha")}
                cfg_fit = dict(cfg)
                m, sm, _ = fit_log(X_all.iloc[tr], y[tr], cfg=cfg_fit, seed=U.SEED + k)
                # If we refit without ES, use n_estimators=best ntree
                kw = xgb_params(cfg, U.SEED + k)
                kw.pop("early_stopping_rounds")
                kw["n_estimators"] = max(10, int(best["ntree"]))
                m = xgb.XGBRegressor(**kw)
                ylog = np.log(y[tr])
                m.fit(X_all.iloc[tr], ylog)
                sm = U.smear_factor(ylog, m.predict(X_all.iloc[tr]))
                oof[pool][te] = predict_log(m, sm, X_all.iloc[te])
                in_sample[pool][tr] = predict_log(m, sm, X_all.iloc[tr])  # last write wins for overlapping? tr disjoint... actually each row is in tr of other folds; we only need train-fold in-sample for gap: use prediction from the model of the fold when the row is in tr - messy.
                chosen.append({"scheme": scheme, "fold": k, "pool": pool, **best, "ntree_used": kw["n_estimators"],
                               "n_train": int(len(tr)), "n_test": int(len(te)),
                               "n_train_sites": int(df.site_id.iloc[tr].nunique()),
                               "n_test_sites": int(df.site_id.iloc[te].nunique())})
        # in-sample gap: refit each fold already stored oof; compute training metrics from chosen last...
        # Recompute a proper train-OOF gap: overall OOF vs a full in-sample model later.
        fold_tbl[f"fold_{scheme}"] = fold_id
        for pool in POOLS:
            fold_tbl[f"oof_{scheme}_{pool}"] = oof[pool]
            met_oof = U.metrics(df[pool], oof[pool])
            cv_store.setdefault(scheme, {})[pool] = {
                "n_splits": ns,
                "n_groups": int(len(np.unique(groups))),
                "oof": met_oof,
                "by_fold": [],
            }
            for k in range(ns):
                msk = fold_id == k
                cv_store[scheme][pool]["by_fold"].append({"fold": k, **U.metrics(df.loc[msk, pool], oof[pool][msk])})
            for key, fn in (("landcover", lambda d: d.landcover),
                             ("lat_zone", lambda d: d.lat_zone),
                             ("climate_zone", lambda d: d.climate_zone),
                             ("depth_group", lambda d: d.depth_group)):
                rows = subset_metrics(df, pool, oof[pool], key, fn)
                for r in rows:
                    r["scheme"] = scheme
                all_subset_rows += rows
        print(f"  {scheme} done in {time.perf_counter()-t0:.1f}s  POC R2={cv_store[scheme]['POC_g_kg']['oof']['R2']:.3f}  MAOC R2={cv_store[scheme]['MAOC_g_kg']['oof']['R2']:.3f}", flush=True)
        cv_store[scheme]["chosen_params"] = chosen

    # Full-data models for projection: params = mode of site-scheme winners; ntree = median
    def majority(pool):
        rows = [r for r in cv_store["site"]["chosen_params"] if r["pool"] == pool]
        def key(r):
            return (r["max_depth"], r["min_child_weight"], r["reg_lambda"], r["reg_alpha"])
        from collections import Counter
        k, _ = Counter(key(r) for r in rows).most_common(1)[0]
        ntree = int(np.median([r["ntree_used"] for r in rows]))
        cfg = dict(max_depth=k[0], min_child_weight=k[1], reg_lambda=k[2], reg_alpha=k[3])
        return cfg, ntree

    full_models = {}
    for pool in POOLS:
        cfg, ntree = majority(pool)
        kw = xgb_params(cfg, U.SEED)
        kw.pop("early_stopping_rounds")
        kw["n_estimators"] = max(10, ntree)
        m = xgb.XGBRegressor(**kw)
        y = df[pool].to_numpy(float)
        ylog = np.log(y)
        m.fit(X_all, ylog)
        sm = U.smear_factor(ylog, m.predict(X_all))
        pred_is = predict_log(m, sm, X_all)
        is_met = U.metrics(y, pred_is)
        path = OUT_M / f"xgb_{pool}_full.json"
        U.assert_rev_path(path)
        m.save_model(path)
        full_models[pool] = {
            "path": str(path), "smear": sm, "cfg": cfg, "n_estimators": kw["n_estimators"],
            "in_sample": is_met,
            "train_minus_siteOOF_R2": (is_met["R2"] - cv_store["site"][pool]["oof"]["R2"]) if is_met["R2"] is not None else None,
            "train_minus_siteOOF_RMSE": (cv_store["site"][pool]["oof"]["RMSE"] - is_met["RMSE"]) if is_met["RMSE"] is not None else None,
        }
        fold_tbl[f"insample_full_{pool}"] = pred_is

    # --- GAM / semi-parametric check ---
    gam_report = {}
    try:
        from pygam import LinearGAM, s, f
        # numeric climate + soil + depth; landcover as factor
        gam_num = ["clim_MAT", "clim_MAP", "clim_PET", "moisture_deficit", "clim_AI",
                   "sg_phh2o_interval_weighted", "sg_cs_interval_weighted",
                   "depth_top_cm", "depth_bot_cm", "elev"]
        lc_codes, lc_uniques = pd.factorize(df.landcover)
        Gx = np.column_stack([df[c].to_numpy(float) for c in gam_num] + [lc_codes])
        # drop rows with nan
        ok = np.all(np.isfinite(Gx), axis=1)
        term = s(0) + s(1) + s(2) + s(3) + s(4) + s(5) + s(6) + s(7) + s(8) + s(9) + f(10)
        # site-grouped 10-fold OOF for GAM (same site folds)
        site_folds = fold_tbl["fold_site"].to_numpy()
        for pool in POOLS:
            y = df[pool].to_numpy(float)
            oof = np.full(len(df), np.nan)
            for k in range(int(site_folds.max()) + 1):
                tr = ok & (site_folds != k)
                te = ok & (site_folds == k)
                if tr.sum() < 50 or te.sum() == 0:
                    continue
                gam = LinearGAM(term, max_iter=200)
                # fit on log scale then smear
                ylog = np.log(y[tr])
                try:
                    gam.fit(Gx[tr], ylog)
                except Exception as e:
                    gam_report.setdefault("fit_errors", []).append(repr(e))
                    continue
                pred_log = gam.predict(Gx[te])
                sm = U.smear_factor(ylog, gam.predict(Gx[tr]))
                oof[te] = U.inv_log(pred_log, sm)
            fold_tbl[f"oof_site_GAM_{pool}"] = oof
            gam_report[pool] = {
                "oof": U.metrics(y[ok], oof[ok]),
                "xgb_site_oof_same_rows": U.metrics(y[ok], fold_tbl[f"oof_site_{pool}"].to_numpy()[ok]),
            }
            # Partial response vs MAT on a grid, other features at training median, each landcover
            med = {c: float(np.nanmedian(df[c])) for c in gam_num}
            mat_grid = np.linspace(np.nanpercentile(df.clim_MAT, 2), np.nanpercentile(df.clim_MAT, 98), 40)
            # refit GAM on all ok rows
            gam = LinearGAM(term, max_iter=200)
            ylog = np.log(y[ok])
            gam.fit(Gx[ok], ylog)
            sm = U.smear_factor(ylog, gam.predict(Gx[ok]))
            # XGB full along the same path
            mpath = full_models[pool]["path"]
            mx = xgb.XGBRegressor(); mx.load_model(mpath)
            smx = full_models[pool]["smear"]
            curves = []
            for lc in df.landcover.unique():
                code = list(lc_uniques).index(lc) if lc in set(lc_uniques) else 0
                rows = []
                for mv in mat_grid:
                    rec = {c: med[c] for c in gam_num}
                    rec["clim_MAT"] = float(mv)
                    rec["method"] = "particle_size"
                    rec["landcover"] = lc
                    rec["clim_DTR"] = float(np.nanmedian(df.clim_DTR))
                    rec["clim_TSEAS"] = float(np.nanmedian(df.clim_TSEAS))
                    rec["clim_PSEAS"] = float(np.nanmedian(df.clim_PSEAS))
                    rec["sg_bdod_interval_weighted"] = float(np.nanmedian(df.sg_bdod_interval_weighted))
                    rec["sg_cfvo_interval_weighted"] = float(np.nanmedian(df.sg_cfvo_interval_weighted))
                    rec["sg_clay_interval_weighted"] = float(np.nanmedian(df.sg_clay_interval_weighted))
                    rec["sg_silt_interval_weighted"] = float(np.nanmedian(df.sg_silt_interval_weighted))
                    rec["sg_sand_interval_weighted"] = float(np.nanmedian(df.sg_sand_interval_weighted))
                    rec["thickness_cm"] = 10.0
                    rec["depth_top_cm"] = 0.0
                    rec["depth_bot_cm"] = 10.0
                    rec["elev"] = med["elev"]
                    rec["sg_phh2o_interval_weighted"] = med["sg_phh2o_interval_weighted"]
                    rec["sg_cs_interval_weighted"] = med["sg_cs_interval_weighted"]
                    rec["moisture_deficit"] = rec["clim_PET"] - rec["clim_MAP"]
                    rows.append(rec)
                pdf = pd.DataFrame(rows)
                Xx, _ = U.design(pdf, dummy_cols=dummy_cols, feature_order=features)
                p_xgb = predict_log(mx, smx, Xx)
                Gline = np.column_stack([pdf[c].to_numpy(float) for c in gam_num] + [np.full(len(pdf), code)])
                p_gam = U.inv_log(gam.predict(Gline), sm)
                # endpoint slopes (high-lat cold vs tropical hot)
                def slope(x, p, lo, hi):
                    msk = (x >= lo) & (x <= hi)
                    if msk.sum() < 3:
                        return None
                    return float(np.polyfit(x[msk], p[msk], 1)[0])
                x = mat_grid
                curves.append({
                    "landcover": lc,
                    "MAT": mat_grid.tolist(),
                    "GAM": p_gam.tolist(),
                    "XGB": p_xgb.tolist(),
                    "slope_cold_GAM": slope(x, p_gam, x.min(), min(-2, np.quantile(x, 0.2))),
                    "slope_cold_XGB": slope(x, p_xgb, x.min(), min(-2, np.quantile(x, 0.2))),
                    "slope_hot_GAM": slope(x, p_gam, max(20, np.quantile(x, 0.8)), x.max()),
                    "slope_hot_XGB": slope(x, p_xgb, max(20, np.quantile(x, 0.8)), x.max()),
                })
            # sign mismatches at ends
            flags = []
            for c in curves:
                for end, sg, sx in (("cold", c["slope_cold_GAM"], c["slope_cold_XGB"]),
                                    ("hot", c["slope_hot_GAM"], c["slope_hot_XGB"])):
                    if sg is None or sx is None:
                        continue
                    if sg * sx < 0:
                        flags.append({"pool": pool, "landcover": c["landcover"], "end": end,
                                      "GAM_slope": sg, "XGB_slope": sx, "note": "sign reversal vs GAM"})
                # abrupt drop at tree edge: last 3 XGB points fall much faster than GAM
                dx = np.diff(c["XGB"])
                dg = np.diff(c["GAM"])
                if len(dx) >= 3 and (dx[-1] < min(-1e-6, 3 * np.median(dg[-3:]))):
                    flags.append({"pool": pool, "landcover": c["landcover"], "end": "hot_edge",
                                  "note": "XGB last-step drop steeper than GAM median step"})
            gam_report[pool]["curves"] = curves
            gam_report[pool]["flags"] = flags
        gam_report["status"] = "ok"
        gam_report["note"] = (
            "GAM is a semi-parametric check, not a reliability certificate. "
            "Sign reversals or edge drops reduce confidence in global extrapolation; they do not prove the GAM is true."
        )
    except Exception as e:
        gam_report = {"status": "failed", "error": repr(e)}

    # diagnostic plot (not a main figure)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        if gam_report.get("status") == "ok":
            fig, axes = plt.subplots(2, 2, figsize=(8, 7), sharex=True)
            for i, pool in enumerate(POOLS):
                for j, lc in enumerate(["Forest", "Cropland"]):
                    ax = axes[i, j]
                    recs = [c for c in gam_report[pool]["curves"] if c["landcover"] == lc]
                    if not recs:
                        continue
                    c = recs[0]
                    ax.plot(c["MAT"], c["GAM"], color="#222222", label="GAM")
                    ax.plot(c["MAT"], c["XGB"], color="#0072B2", linestyle="--", label="XGB")
                    ax.set_title(f"{pool.split('_')[0]} · {lc} (diagnostic)")
                    if i == 1:
                        ax.set_xlabel("MAT (°C), other features at training median")
                    if j == 0:
                        ax.set_ylabel("Predicted interval-mean concentration (g/kg)")
                    ax.legend(frameon=False, fontsize=7)
            fig.tight_layout()
            figp = OUT_V / "diag_gam_vs_xgb_MAT.png"
            U.assert_rev_path(figp)
            fig.savefig(figp, dpi=120)
            plt.close()
            gam_report["diagnostic_plot"] = str(figp)
    except Exception as e:
        gam_report["plot_error"] = repr(e)

    U.assert_rev_path(OUT_V / "cv_oof_predictions.csv")
    fold_tbl.to_csv(OUT_V / "cv_oof_predictions.csv", index=False)
    U.assert_rev_path(OUT_V / "cv_fold_assignments.parquet")
    fold_tbl.to_parquet(OUT_V / "cv_fold_assignments.parquet", index=False)
    pd.DataFrame(all_subset_rows).to_csv(OUT_V / "cv_metrics_by_subset.csv", index=False)

    # metadata for later projection
    meta = {
        "features": features,
        "dummy_cols": dummy_cols,
        "num": U.NUM,
        "cat": U.CAT,
        "seed": U.SEED,
        "log_y": True,
        "smear": "Duan 1983, estimated on the training rows of the same fit only",
        "models": {p: {k: v for k, v in full_models[p].items() if k != "in_sample"} | {"in_sample": full_models[p]["in_sample"]} for p in POOLS},
        "training_table": str(TRAIN),
        "n_rows": int(len(df)),
        "n_sites": int(df.site_id.nunique()),
        "n_publications": int(df.publication.nunique()),
        "n_blocks_200km": int(df.block200.nunique()),
        "n_blocks_500km": int(df.block500.nunique()),
    }
    U.dump_json(OUT_M / "xgb_full_meta.json", meta)

    summary = {
        "generated_local": datetime.now().isoformat(timespec="seconds"),
        "timezone": "Asia/Shanghai (UTC+8)",
        "sample": meta,
        "cv": cv_store,
        "full_models": full_models,
        "gam": {k: (v if k != "curves" else "see validation/gam_report.json") for k, v in gam_report.items()} if isinstance(gam_report, dict) else gam_report,
        "resource": {"wall_s": time.perf_counter() - t_all, "rss_mb": rss_mb()},
        "paths": {
            "oof": str(OUT_V / "cv_oof_predictions.csv"),
            "subsets": str(OUT_V / "cv_metrics_by_subset.csv"),
            "meta": str(OUT_M / "xgb_full_meta.json"),
        },
        "note": "All CV schemes are reported. None was selected post hoc for being better. Metrics are original-scale (g/kg) after log-model + training-only smear.",
    }
    U.dump_json(OUT_S / "cv_summary.json", summary)
    U.dump_json(OUT_V / "gam_report.json", gam_report)
    print(json.dumps({
        "site_POC": cv_store["site"]["POC_g_kg"]["oof"],
        "site_MAOC": cv_store["site"]["MAOC_g_kg"]["oof"],
        "b200_POC": cv_store["block200"]["POC_g_kg"]["oof"],
        "b200_MAOC": cv_store["block200"]["MAOC_g_kg"]["oof"],
        "b500_POC": cv_store["block500"]["POC_g_kg"]["oof"],
        "b500_MAOC": cv_store["block500"]["MAOC_g_kg"]["oof"],
        "full": {p: full_models[p]["in_sample"] | {"gap_R2": full_models[p]["train_minus_siteOOF_R2"]} for p in POOLS},
        "gam_status": gam_report.get("status") if isinstance(gam_report, dict) else None,
        "wall_s": summary["resource"]["wall_s"],
        "rss_mb": summary["resource"]["rss_mb"],
    }, indent=2, default=U.jdefault), flush=True)


if __name__ == "__main__":
    main()
