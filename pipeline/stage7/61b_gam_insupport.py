#!/usr/bin/env python3
"""Annotate the no-BD GAM report: in-support (5th-95th MAT) slopes vs unbounded tails."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7")
from s7_config import VALIDATION, SUMMARIES, patch_num
import revutil as U
U = patch_num()

TRAIN = U.REV / "covariates" / "training_table_main_exact1e6_complete.csv"
REP = VALIDATION / "gam_report.json"
OUT = VALIDATION / "gam_insupport_slopes.json"


def slope(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 3:
        return None
    return float(np.polyfit(x[ok], y[ok], 1)[0])


def main():
    df = pd.read_csv(TRAIN)
    mat = df.clim_MAT.to_numpy(float)
    q05, q95 = [float(v) for v in np.nanpercentile(mat, [5, 95])]
    mat_min, mat_max = float(np.nanmin(mat)), float(np.nanmax(mat))
    report = json.loads(REP.read_text())
    out = {
        "training_MAT_p5": q05, "training_MAT_p95": q95,
        "training_MAT_min": mat_min, "training_MAT_max": mat_max,
        "note": ("GAM slopes for comparison are computed only inside the training 5th-95th percentile MAT range. "
                 "Values of the log-spline partial outside that range can be unbounded artefacts and are flagged; "
                 "they are not used for slope comparisons."),
        "pools": {},
    }
    for pool in ("POC_g_kg", "MAOC_g_kg"):
        if pool not in report:
            continue
        curves = report[pool].get("curves", [])
        recs = []
        for c in curves:
            x = np.array(c["MAT"], float)
            y = np.array(c["GAM"], float)
            yx = np.array(c.get("XGB", [np.nan]*len(x)), float)
            inside = (x >= q05) & (x <= q95)
            cold = x < q05
            warm = x > q95
            rec = {
                "landcover": c.get("landcover"),
                "gam_slope_in_p5_p95_g_kg_per_C": slope(x[inside], y[inside]),
                "xgb_slope_in_p5_p95_g_kg_per_C": slope(x[inside], yx[inside]) if np.isfinite(yx).any() else None,
                "gam_max_in_support": float(np.nanmax(y[inside])) if inside.any() else None,
                "gam_min_in_support": float(np.nanmin(y[inside])) if inside.any() else None,
                "gam_max_below_p5": float(np.nanmax(y[cold])) if cold.any() else None,
                "gam_max_above_p95": float(np.nanmax(y[warm])) if warm.any() else None,
                "xgb_max_below_p5": float(np.nanmax(yx[cold])) if cold.any() and np.isfinite(yx).any() else None,
                "unbounded_cold_artefact": bool(cold.any() and np.nanmax(y[cold]) > max(np.nanmax(y[inside]) * 2 if inside.any() else 0, 200)),
            }
            recs.append(rec)
        out["pools"][pool] = recs
    U.dump_json(OUT, out)
    print(json.dumps({k: out[k] for k in ("training_MAT_p5","training_MAT_p95")}, indent=2))
    for p, recs in out["pools"].items():
        print(p)
        for r in recs:
            print(" ", r["landcover"], "slope", r["gam_slope_in_p5_p95_g_kg_per_C"],
                  "cold_max", r["gam_max_below_p5"], "artefact", r["unbounded_cold_artefact"])


if __name__ == "__main__":
    main()
