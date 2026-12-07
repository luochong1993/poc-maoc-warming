#!/usr/bin/env python3
"""Paired site bootstrap: shared site-draw sequence for POC and MAOC.

Index-map sampling; all layers/repeats of a drawn site are kept.
Hyperparameters and ntree are frozen from the full-data models
(xgb_full_meta.json). Smear is estimated on the bootstrap training rows only.
"""
from __future__ import annotations

import json, sys, time, resource
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7")
import revutil as U
from s7_config import MODELS, ENSEMBLES, patch_num
U = patch_num()

TRAIN = U.REV / "covariates" / "training_table_main_exact1e6_complete.csv"
META = MODELS / "xgb_full_meta.json"
OUT = ENSEMBLES
OUT.mkdir(parents=True, exist_ok=True)
POOLS = ("POC_g_kg", "MAOC_g_kg")


def rss_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def main(nboot: int = 100):
    t0 = time.perf_counter()
    meta = json.loads(META.read_text())
    df = pd.read_csv(TRAIN)
    assert len(df) == 3012
    X, dummy_cols = U.design(df, dummy_cols=meta["dummy_cols"], feature_order=meta["features"])
    buckets = U.site_index_maps(df["site_id"].to_numpy())
    # frozen unique-site order (sorted) so both pools share draws
    site_order = np.array(sorted(buckets.keys()), dtype=object)
    assert len(site_order) == 1786

    # resume if some boots already written
    existing = []
    for i in range(nboot):
        if all((OUT / f"xgb_{p}_boot{i:04d}.json").exists() for p in POOLS):
            existing.append(i)
    start = 0
    draws_path = OUT / "boot_site_draws.parquet"
    if existing and min(existing) == 0 and max(existing) == len(existing) - 1:
        start = len(existing)
        print(f"resuming from boot {start}", flush=True)

    smears = {}
    if (OUT / "boot_smears.csv").exists() and start > 0:
        prev = pd.read_csv(OUT / "boot_smears.csv")
        for _, r in prev.iterrows():
            smears[(int(r.boot), r.pool)] = float(r.smear)

    rng_draws = []
    if draws_path.exists() and start > 0:
        old = pd.read_parquet(draws_path)
        rng_draws = [old[str(i)].to_numpy() for i in range(start)]

    for b in range(start, nboot):
        rng = np.random.default_rng(U.SEED + 50_000 + b)
        idx, take = U.bootstrap_row_indices(buckets, site_order, rng)
        rng_draws.append(take)
        for pool in POOLS:
            cfg = meta["models"][pool]["cfg"]
            ntree = int(meta["models"][pool]["n_estimators"])
            kw = dict(
                n_estimators=ntree,
                max_depth=cfg["max_depth"],
                min_child_weight=cfg["min_child_weight"],
                reg_lambda=cfg["reg_lambda"],
                reg_alpha=cfg["reg_alpha"],
                learning_rate=0.05,
                subsample=0.8,
                colsample_bytree=0.8,
                tree_method="hist",
                n_jobs=4,
                random_state=U.SEED + b,
                verbosity=0,
            )
            y = df[pool].to_numpy(float)[idx]
            ylog = np.log(y)
            m = xgb.XGBRegressor(**kw)
            m.fit(X.iloc[idx], ylog)
            sm = U.smear_factor(ylog, m.predict(X.iloc[idx]))
            path = OUT / f"xgb_{pool}_boot{b:04d}.json"
            U.assert_rev_path(path)
            m.save_model(path)
            smears[(b, pool)] = sm
        if (b + 1) % 10 == 0 or b == start:
            print(f"boot {b+1}/{nboot}  wall={time.perf_counter()-t0:.1f}s  rss={rss_mb():.0f}MB", flush=True)

    # save draws as a table boot0..bootN-1 of site ids
    draw_df = pd.DataFrame({str(i): rng_draws[i] for i in range(nboot)})
    U.assert_rev_path(draws_path)
    draw_df.to_parquet(draws_path, index=False)
    smear_df = pd.DataFrame(
        [{"boot": b, "pool": p, "smear": smears[(b, p)]} for b in range(nboot) for p in POOLS]
    )
    smear_df.to_csv(OUT / "boot_smears.csv", index=False)
    rec = {
        "generated_local": datetime.now().isoformat(timespec="seconds"),
        "timezone": "Asia/Shanghai (UTC+8)",
        "NBOOT": nboot,
        "n_sites": int(len(site_order)),
        "site_order": "sorted unique site_id strings; both pools use the same draw sequence",
        "sampling": "site with replacement; all rows/layers/repeats of a drawn site kept via index maps",
        "hyperparameters_frozen_from": str(META),
        "smear": "Duan 1983 on bootstrap training rows only",
        "seed_formula": "np.random.default_rng(SEED + 50000 + boot_index)",
        "paths": {"models_glob": str(OUT / "xgb_{pool}_bootXXXX.json"), "draws": str(draws_path)},
        "wall_s": time.perf_counter() - t0,
        "rss_mb": rss_mb(),
    }
    U.dump_json(OUT / "boot_meta.json", rec)
    print(json.dumps({k: rec[k] for k in ("NBOOT", "n_sites", "wall_s", "rss_mb")}, indent=2), flush=True)


if __name__ == "__main__":
    n = 100
    if len(sys.argv) > 1:
        n = int(sys.argv[1])
    main(n)
