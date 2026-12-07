#!/usr/bin/env python3
"""Freeze the Stage-3 training covariate scheme and 0.5° prediction grid.

Writes only under revision_2026-11-25/. Does not mix Sun-table pH/CS/BD/HM
with SoilGrids in the main feature set. NPP is documented and held out.
"""
from __future__ import annotations

import json, hashlib
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject, Resampling

REV = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25")
HQ = REV / "observations" / "sun_high_quality_mineral_0_30_assigned_at_1e-6.csv"
SENS = REV / "observations" / "sun_high_quality_mineral_0_30.csv"
SITE_COV = REV / "covariates" / "sun_same_source_soilgrids_covariates.csv"
PH_GRID = REV / "covariates" / "grid_phh2o_0p5.parquet"
BASE = Path("/workspace/topic1_TC/data/interim/grid_baseline.parquet")
STATIC = Path("/workspace/topic1_TC/data/interim/v2/grid_static_v2.parquet")
SG = Path("/workspace/topic1_TC/data/soilgrids")
OUT = REV / "covariates"
OUT.mkdir(parents=True, exist_ok=True)

RES, NLAT, NLON = 0.5, 300, 720
LAYERS = [("0-5cm", 0.0, 5.0, 5.0), ("5-15cm", 5.0, 15.0, 10.0), ("15-30cm", 15.0, 30.0, 15.0)]
SG_DIV = {"bdod": 100.0, "cfvo": 10.0, "clay": 10.0, "silt": 10.0, "sand": 10.0}

# Frozen main-model feature contract.
NUM_MAIN = [
    "clim_MAT", "clim_DTR", "clim_TSEAS", "clim_MAP", "clim_PSEAS", "clim_PET",
    "moisture_deficit", "clim_AI",
    "elev",
    "sg_phh2o_interval_weighted",
    "sg_bdod_interval_weighted",
    "sg_cfvo_interval_weighted",
    "sg_clay_interval_weighted",
    "sg_silt_interval_weighted",
    "sg_sand_interval_weighted",
    "sg_cs_interval_weighted",
    "depth_top_cm", "depth_bot_cm", "thickness_cm",
]
CAT_MAIN = ["method", "landcover"]
REQUIRED = NUM_MAIN + CAT_MAIN  # AI may be NaN only if flagged; we require PET>1 for AI users
# Rows with PET<=1 keep moisture_deficit but clim_AI is NaN; those rows are dropped from the
# complete modeling set (not from the identity table).


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resample_to_0p5(src_path: Path, divide: float) -> np.ndarray:
    dst_tr = rasterio.transform.from_origin(-180, 90, RES, RES)
    with rasterio.open(src_path) as r:
        src = r.read(1).astype("float32")
        if r.nodata is not None:
            src[src == r.nodata] = np.nan
        else:
            src[~np.isfinite(src)] = np.nan
        out = np.full((NLAT, NLON), np.nan, dtype="float32")
        reproject(
            src, out,
            src_transform=r.transform, src_crs=r.crs or "EPSG:4326",
            dst_transform=dst_tr, dst_crs="EPSG:4326",
            resampling=Resampling.average, src_nodata=np.nan, dst_nodata=np.nan,
        )
    return out / divide


def main():
    t0 = datetime.now()
    hq = pd.read_csv(HQ)
    sens_ids = set(pd.read_csv(SENS, usecols=["observation_id"])["observation_id"])
    site = pd.read_csv(SITE_COV)
    keep_site = [
        "observation_id", "grid_idx_0p5",
        "sg_phh2o_0-5cm", "sg_phh2o_5-15cm", "sg_phh2o_15-30cm", "sg_phh2o_interval_weighted",
        "sg_bdod_0-5cm", "sg_bdod_5-15cm", "sg_bdod_15-30cm", "sg_bdod_interval_weighted",
        "sg_cfvo_0-5cm", "sg_cfvo_5-15cm", "sg_cfvo_15-30cm", "sg_cfvo_interval_weighted",
        "sg_clay_0-5cm", "sg_clay_5-15cm", "sg_clay_15-30cm", "sg_clay_interval_weighted",
        "sg_silt_0-5cm", "sg_silt_5-15cm", "sg_silt_15-30cm", "sg_silt_interval_weighted",
        "sg_sand_0-5cm", "sg_sand_5-15cm", "sg_sand_15-30cm", "sg_sand_interval_weighted",
        "sg_cs_interval_weighted", "muses_npp_2010_0p5",
        "pH_table_covariate", "CS_table_covariate", "Bulk_density_table_covariate",
        "Calyactivity1_table_covariate", "NPP_table_covariate",
        "sg_phh2o_0_30_from_0p5_grid",
    ]
    site = site[[c for c in keep_site if c in site.columns]]
    df = hq.merge(site, on="observation_id", how="left", suffixes=("", "_site"))
    assert len(df) == len(hq)
    df["in_sensitivity_1e-3_unambiguous"] = df["observation_id"].isin(sens_ids)
    df["landcover"] = df["vegetation"]
    df["method"] = df["POC_method"]

    base = pd.read_parquet(BASE)
    assert len(base) == NLAT * NLON
    idx = df["grid_idx_0p5"].to_numpy(int)
    ok = (idx >= 0) & (idx < len(base))
    for col, new in [
        ("MAT", "clim_MAT"), ("DTR", "clim_DTR"), ("TSEAS", "clim_TSEAS"),
        ("MAP", "clim_MAP"), ("PSEAS", "clim_PSEAS"), ("PET", "clim_PET"),
        ("elev", "elev"),
    ]:
        arr = np.full(len(df), np.nan)
        arr[ok] = base[col].to_numpy(float)[idx[ok]]
        df[new] = arr
    df["moisture_deficit"] = df["clim_PET"] - df["clim_MAP"]  # PET-MAP; positive = deficit
    pet = df["clim_PET"].to_numpy(float)
    mp = df["clim_MAP"].to_numpy(float)
    ai = np.full(len(df), np.nan)
    valid_ai = np.isfinite(pet) & (pet > 1.0) & np.isfinite(mp)
    ai[valid_ai] = mp[valid_ai] / pet[valid_ai]
    df["clim_AI"] = ai
    df["AI_usable_PET_gt_1"] = valid_ai

    # Completeness for the modeling set (does not change identity).
    need_num = [c for c in NUM_MAIN if c != "clim_AI"] + ["clim_AI"]
    complete = np.ones(len(df), dtype=bool)
    missing_counts = {}
    for c in need_num + CAT_MAIN:
        if c == "clim_AI":
            m = df["AI_usable_PET_gt_1"].to_numpy()
        elif c in CAT_MAIN:
            m = df[c].notna() & (df[c].astype(str).str.len() > 0)
        else:
            m = np.isfinite(df[c].to_numpy(float))
        missing_counts[c] = int((~m).sum())
        complete &= m.to_numpy() if hasattr(m, "to_numpy") else m
    df["complete_main_features"] = complete
    # Domain flag already on HQ; climate grid is 90N-60S.
    model = df[df["complete_main_features"]].copy()

    train_path = OUT / "training_table_main_exact1e6.csv"
    cols_out = (
        ["observation_id", "env_poc_soc_pub_row", "site_id", "publication",
         "latitude", "longitude", "landcover", "method", "interval_class",
         "POC_g_kg", "MAOC_g_kg", "SOC_g_kg",
         "in_sensitivity_1e-3_unambiguous", "complete_main_features",
         "AI_usable_PET_gt_1", "in_latlon_domain_90N_60S", "grid_idx_0p5"]
        + NUM_MAIN
        + [c for c in keep_site if c not in {"observation_id", "grid_idx_0p5"} and c in df.columns]
    )
    # unique columns, preserve order
    seen = set(); uniq = []
    for c in cols_out:
        if c in df.columns and c not in seen:
            uniq.append(c); seen.add(c)
    df[uniq].to_csv(train_path, index=False)
    model_path = OUT / "training_table_main_exact1e6_complete.csv"
    model[uniq].to_csv(model_path, index=False)

    # 0.5° three-layer soil + pH + climate for prediction operator
    rec = {
        "lon": base["lon"].values, "lat": base["lat"].values,
        "area_km2": base["area_km2"].values,
        "clim_MAT": base["MAT"].values, "clim_DTR": base["DTR"].values,
        "clim_TSEAS": base["TSEAS"].values, "clim_MAP": base["MAP"].values,
        "clim_PSEAS": base["PSEAS"].values, "clim_PET": base["PET"].values,
        "elev": base["elev"].values,
    }
    rec["moisture_deficit"] = rec["clim_PET"] - rec["clim_MAP"]
    petb = rec["clim_PET"]; mapb = rec["clim_MAP"]
    aib = np.full(len(base), np.nan)
    okai = np.isfinite(petb) & (petb > 1.0) & np.isfinite(mapb)
    aib[okai] = mapb[okai] / petb[okai]
    rec["clim_AI"] = aib
    rec["AI_usable_PET_gt_1"] = okai
    for var, div in SG_DIV.items():
        for lay, _a, _b, _w in LAYERS:
            arr = resample_to_0p5(SG / f"{var}_{lay}_mean_5000.tif", div)
            rec[f"sg_{var}_{lay}"] = arr.ravel()
    ph = pd.read_parquet(PH_GRID)
    assert np.allclose(ph["lon"].values, rec["lon"]) and np.allclose(ph["lat"].values, rec["lat"])
    rec["sg_phh2o_0-5cm"] = ph["sg_phh2o_0_5"].values
    rec["sg_phh2o_5-15cm"] = ph["sg_phh2o_5_15"].values
    rec["sg_phh2o_15-30cm"] = ph["sg_phh2o_15_30"].values
    rec["sg_phh2o_0_30_wmean"] = ph["sg_phh2o_0_30_wmean"].values
    grid = pd.DataFrame(rec)
    for lay, _a, _b, _w in LAYERS:
        grid[f"sg_cs_{lay}"] = grid[f"sg_clay_{lay}"] + grid[f"sg_silt_{lay}"]
    grid["grid_idx_0p5"] = np.arange(len(grid))
    # prediction-domain mask: finite climate + 3-layer soil/pH + area, 90N-60S already the grid
    soil_ok = np.ones(len(grid), dtype=bool)
    for lay, *_ in LAYERS:
        for v in ["bdod", "cfvo", "clay", "silt", "sand", "phh2o"]:
            soil_ok &= np.isfinite(grid[f"sg_{v}_{lay}"] if v != "phh2o" else grid[f"sg_phh2o_{lay}"])
    clim_ok = np.isfinite(grid["clim_MAT"]) & np.isfinite(grid["clim_MAP"]) & np.isfinite(grid["clim_PET"]) & okai
    land = np.isfinite(grid["area_km2"]) & (grid["area_km2"] > 0)
    grid["predictable_0p5"] = soil_ok & clim_ok & land
    grid_path = OUT / "grid_soil_climate_0p5.parquet"
    grid.to_parquet(grid_path, index=False)

    schema = {
        "generated_local": datetime.now().isoformat(timespec="seconds"),
        "timezone": "Asia/Shanghai (UTC+8)",
        "main_analysis_sample": {
            "definition": "Exact 1e-6 identity, mineral SOC<=120 g/kg, depth interval contained in [0,30] cm",
            "source_table": str(HQ),
            "n_identity_mineral_0_30": int(len(hq)),
            "n_sites_identity": int(hq.site_id.nunique()),
            "n_publications_identity": int(hq.publication.nunique()),
            "n_complete_main_features": int(complete.sum()),
            "n_sites_complete": int(model.site_id.nunique()) if len(model) else 0,
            "n_publications_complete": int(model.publication.nunique()) if len(model) else 0,
            "n_dropped_incomplete_features": int((~complete).sum()),
            "n_in_sensitivity_1e-3_and_complete": int(model["in_sensitivity_1e-3_unambiguous"].sum()) if len(model) else 0,
            "missing_by_feature": missing_counts,
            "note": "Rows dropped here lack a required same-source or WorldClim feature (including AI when PET<=1). This is not a change to the identity rule.",
        },
        "target": {
            "POC_g_kg": "Interval-mean concentration over the observed [depth_top, depth_bot] cm, g/kg",
            "MAOC_g_kg": "Same interval, g/kg",
            "not": "A point concentration at depth_mid or at 22.5 cm. 0-30 cm bulk rows are interval means of the whole 0-30 cm, not a mid-point sample.",
        },
        "depth_operator": {
            "training": "Features include depth_top_cm, depth_bot_cm, thickness_cm. Soil covariates are thickness-overlap weighted over SoilGrids 0-5/5-15/15-30 cm layers.",
            "prediction": "Predict interval-mean concentration for each of 0-5, 5-15, 15-30 cm using that interval's bounds and that layer's soil values; 0-30 stock is the thickness-weighted integral of those three predictions times layer BD and (1-cfvo/100). A 0-30 bulk observation is trained as an interval mean, never as a 22.5 cm point.",
            "no_independent_15_30_model": True,
            "observation_support_caveat": "True 15-30 cm-like intervals in the identity set are 5 rows / 1 publication; 0-30 bulk rows also exist. Observation constraint is almost entirely shallow intervals and 0-30 mixed layers.",
        },
        "features_main": {
            "numeric": NUM_MAIN,
            "categorical": CAT_MAIN,
            "climate_source": "WorldClim 2.1 / topic1 0.5° baseline (1970-2000), same grid as GWL fields",
            "moisture_deficit": "PET - MAP (mm/yr); positive = atmospheric demand exceeds precipitation",
            "AI": "MAP/PET only where PET>1 mm/yr; otherwise unused (undefined or equal to MAP in the raw baseline when PET=0)",
            "soil_source": "SoilGrids 2.0 5 km layers, same rasters for site extraction and 0.5° average; units pH=raw/10, bdod=raw/100 g/cm3, cfvo=raw/10 vol%, texture=raw/10 mass%",
            "held_out_of_main": [
                "Sun Environmental-factors pH, CS, Bulk.density, Calyactivity1, NPP, MAP, MAT, AI, ET — table covariates, not certified site-measured; not mixed with SoilGrids/WorldClim in the main chain",
                "NPP (MUSES 2010 and Sun table) — see npp_unit_conclusion; different products, not used in smoke or main until a single frozen source is chosen",
                "p_HM — not a site mineralogy assay. A non-leaking version would be a baseline-only mapped class (Ito & Wagai / Calyactivity1) held fixed under climate change, or a classifier using static soil only. Climate-varying p_HM is not used. Sensitivity only, not in this smoke main model.",
                "depth_mid as the sole depth feature",
            ],
        },
        "paths": {
            "training_all_identity_rows": str(train_path),
            "training_complete_for_model": str(model_path),
            "prediction_grid": str(grid_path),
            "n_predictable_0p5_cells": int(grid["predictable_0p5"].sum()),
            "predictable_area_km2": float(grid.loc[grid.predictable_0p5, "area_km2"].sum()),
        },
        "elapsed_s": (datetime.now() - t0).total_seconds(),
    }
    schema_path = OUT / "predictor_schema.json"
    schema_path.write_text(json.dumps(schema, indent=2, default=lambda o: float(o) if isinstance(o, (np.floating,)) else int(o) if isinstance(o, (np.integer,)) else bool(o) if isinstance(o, (np.bool_,)) else None))
    print(json.dumps({
        "n_identity": int(len(hq)),
        "n_complete": int(complete.sum()),
        "n_sites_complete": int(model.site_id.nunique()) if len(model) else 0,
        "n_dropped": int((~complete).sum()),
        "missing": missing_counts,
        "n_predictable_cells": int(grid["predictable_0p5"].sum()),
        "paths": {"train": str(train_path), "complete": str(model_path), "grid": str(grid_path), "schema": str(schema_path)},
        "elapsed_s": schema["elapsed_s"],
    }, indent=2))


if __name__ == "__main__":
    main()
