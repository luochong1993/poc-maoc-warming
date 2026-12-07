#!/usr/bin/env python3
"""Wider-grid GAM vs XGB partial-response curves for Fig. S2.

Retrains only the GAM check (not XGB) on all training rows, evaluates on the
full observed MAT range (min–max), and flags unbounded log-spline artefacts
outside the training 5th–95th percentiles. Writes validation_v3/gam_report_full_MAT.json only.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np, pandas as pd, xgboost as xgb
from pygam import LinearGAM, s, f

REV = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25")
sys.path.insert(0, str(REV / "pipeline"))
sys.path.insert(0, str(REV / "pipeline" / "stage7"))
from s7_config import MODELS, VALIDATION, patch_num, NUM_NOBD
U = patch_num()

TRAIN = REV / "covariates" / "training_table_main_exact1e6_complete.csv"
meta = json.loads((MODELS / "xgb_full_meta.json").read_text())
insup = json.loads((VALIDATION / "gam_insupport_slopes.json").read_text())
df = pd.read_csv(TRAIN)
features = meta["features"]
dummy_cols = meta["dummy_cols"]
# Exact numeric list and formula from 61_train_cv_gam_nobd.py
gam_num = ["clim_MAT", "clim_MAP", "clim_PET", "moisture_deficit", "clim_AI",
           "sg_phh2o_interval_weighted", "sg_cs_interval_weighted",
           "depth_top_cm", "depth_bot_cm", "elev"]
lc_codes, lc_uniques = pd.factorize(df.landcover)
lc_uniques = list(lc_uniques)
term = s(0) + s(1) + s(2) + s(3) + s(4) + s(5) + s(6) + s(7) + s(8) + s(9) + f(10)

def design_gam(frame):
    codes = np.array([lc_uniques.index(x) if x in lc_uniques else 0 for x in frame.landcover])
    return np.column_stack([frame[c].to_numpy(float) for c in gam_num] + [codes])

p5 = float(insup["training_MAT_p5"])
p95 = float(insup["training_MAT_p95"])
mat_min = float(df.clim_MAT.min())
mat_max = float(df.clim_MAT.max())
mat_grid = np.linspace(mat_min, mat_max, 60)

report = {
    "status": "ok",
    "MAT_grid_min": mat_min,
    "MAT_grid_max": mat_max,
    "training_MAT_p5": p5,
    "training_MAT_p95": p95,
    "note": (
        "Partial dependence holds other features at training medians, so the path may leave joint support. "
        "GAM is a check, not an extrapolation certificate. Values of the log-spline partial outside the "
        "training 5th–95th MAT range can be unbounded artefacts; compare slopes only inside that range."
    ),
    "curves": {},
    "flags": [],
}

med = {c: float(np.nanmedian(df[c])) for c in gam_num}
# fill climate-derived fields consistently
med.setdefault("clim_PET", float(np.nanmedian(df.clim_PET)))
med.setdefault("clim_MAP", float(np.nanmedian(df.clim_MAP)))

for pool in ("POC_g_kg", "MAOC_g_kg"):
    y = df[pool].to_numpy(float)
    ok = np.isfinite(y) & (y > 0)
    Gx = design_gam(df)
    gam = LinearGAM(term, max_iter=200)
    ylog = np.log(y[ok])
    gam.fit(Gx[ok], ylog)
    sm = U.smear_factor(ylog, gam.predict(Gx[ok]))
    mx = xgb.XGBRegressor()
    mx.load_model(meta["models"][pool]["path"])
    smx = float(meta["models"][pool]["smear"])
    curves = []
    for lc in df.landcover.unique():
        rows = []
        for mv in mat_grid:
            rec = {c: med[c] for c in gam_num}
            rec["clim_MAT"] = float(mv)
            rec["method"] = "particle_size"
            rec["landcover"] = lc
            rec["clim_DTR"] = float(np.nanmedian(df.clim_DTR))
            rec["clim_TSEAS"] = float(np.nanmedian(df.clim_TSEAS))
            rec["clim_PSEAS"] = float(np.nanmedian(df.clim_PSEAS))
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
            rec["clim_PET"] = float(np.nanmedian(df.clim_PET))
            rec["clim_MAP"] = float(np.nanmedian(df.clim_MAP))
            rec["moisture_deficit"] = rec["clim_PET"] - rec["clim_MAP"]
            rows.append(rec)
        pdf = pd.DataFrame(rows)
        Xx, _ = U.design(pdf, dummy_cols=dummy_cols, feature_order=features)
        p_xgb = U.inv_log(mx.predict(Xx), smx)
        Gline = design_gam(pdf)
        p_gam = U.inv_log(gam.predict(Gline), sm)
        # artefact: GAM outside p5–p95 exceeds in-support max by a large factor, or is non-finite
        in_s = (mat_grid >= p5) & (mat_grid <= p95)
        out_c = mat_grid < p5
        out_h = mat_grid > p95
        g_in_max = float(np.nanmax(p_gam[in_s]))
        g_in_min = float(np.nanmin(p_gam[in_s]))
        cold_art = bool(np.any(~np.isfinite(p_gam[out_c])) or (out_c.any() and np.nanmax(p_gam[out_c]) > 5 * g_in_max))
        hot_art = bool(np.any(~np.isfinite(p_gam[out_h])) or (out_h.any() and np.nanmax(p_gam[out_h]) > 5 * g_in_max))
        # also flag if GAM is monotonically exploding toward a cold/hot end (log-spline)
        def exploding(mask, toward_low):
            if mask.sum() < 3:
                return False
            x, p = mat_grid[mask], p_gam[mask]
            if toward_low:
                return bool(p[0] > 3 * np.nanmedian(p) and p[0] > g_in_max)
            return bool(p[-1] > 3 * np.nanmedian(p) and p[-1] > g_in_max)
        cold_art = cold_art or exploding(out_c, True)
        hot_art = hot_art or exploding(out_h, False)
        curves.append({
            "landcover": lc,
            "MAT": mat_grid.tolist(),
            "GAM": p_gam.tolist(),
            "XGB": p_xgb.tolist(),
            "unbounded_cold_artefact": cold_art,
            "unbounded_hot_artefact": hot_art,
            "gam_max_in_support": g_in_max,
            "gam_min_in_support": g_in_min,
        })
        if cold_art or hot_art:
            report["flags"].append({"pool": pool, "landcover": lc,
                                    "unbounded_cold_artefact": cold_art,
                                    "unbounded_hot_artefact": hot_art})
    report["curves"][pool] = curves

dest = VALIDATION / "gam_report_full_MAT.json"
dest.write_text(json.dumps(report, indent=1))
print("wrote", dest, "flags", report["flags"], "MAT", mat_min, mat_max, "p5-p95", p5, p95)
