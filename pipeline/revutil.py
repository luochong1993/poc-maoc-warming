#!/usr/bin/env python3
"""Shared utilities for Stage-4 revision training and projection.

All writes must stay under revision_2026-11-25/. Legacy figures/numbers/models/proj
are forbidden.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd

REV = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25")
SEED = 20261125
R_EARTH_KM = 6371.0
SOC_ORG_G_KG = 120.0

NUM = [
    "clim_MAT", "clim_DTR", "clim_TSEAS", "clim_MAP", "clim_PSEAS", "clim_PET",
    "moisture_deficit", "clim_AI", "elev",
    "sg_phh2o_interval_weighted", "sg_bdod_interval_weighted", "sg_cfvo_interval_weighted",
    "sg_clay_interval_weighted", "sg_silt_interval_weighted", "sg_sand_interval_weighted",
    "sg_cs_interval_weighted", "depth_top_cm", "depth_bot_cm", "thickness_cm",
]
CAT = ["method", "landcover"]
LAYERS = [
    ("0-5cm", 0.0, 5.0, 5.0),
    ("5-15cm", 5.0, 15.0, 10.0),
    ("15-30cm", 15.0, 30.0, 15.0),
]
LC_CLASSES = ["Forest", "Shrubland", "Grassland", "Cropland", "Tundra"]
# grid fraction columns corresponding to the first four; tundra reassigns herb/shrub at baseline MAT<0
LC_FRAC = {"Forest": "lc_tree", "Shrubland": "lc_shrub", "Grassland": "lc_herb", "Cropland": "lc_crop"}

FORBIDDEN = (
    "/topic2_POC_MAOC/figures",
    "/topic2_POC_MAOC/numbers.json",
    "/topic2_POC_MAOC/manuscript",
    "/topic2_POC_MAOC/models",
    "/topic2_POC_MAOC/proj",
    "/topic2_POC_MAOC/data/",
)


def assert_rev_path(path: Path):
    s = str(Path(path).resolve())
    root = str(REV.resolve())
    if not s.startswith(root + "/") and s != root:
        raise RuntimeError(f"Refusing to write outside revision: {path}")
    if "/revision_2026-11-25/" not in s + "/":
        for bad in FORBIDDEN:
            if bad in s:
                raise RuntimeError(f"Refusing legacy path: {path}")


def jdefault(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o) if np.isfinite(o) else None
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, Path):
        return str(o)
    if pd.isna(o):
        return None
    raise TypeError(type(o))


def dump_json(path, obj):
    path = Path(path)
    assert_rev_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=jdefault))


def metrics(y, p):
    y = np.asarray(y, float)
    p = np.asarray(p, float)
    m = np.isfinite(y) & np.isfinite(p)
    y, p = y[m], p[m]
    if len(y) == 0:
        return {"n": 0, "R2": None, "RMSE": None, "MAE": None, "bias": None,
                "mean_obs": None, "mean_pred": None}
    ss_res = np.sum((y - p) ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    return {
        "n": int(len(y)),
        "R2": float(1 - ss_res / ss_tot) if ss_tot > 0 else None,
        "RMSE": float(np.sqrt(np.mean((y - p) ** 2))),
        "MAE": float(np.mean(np.abs(y - p))),
        "bias": float(np.mean(p - y)),
        "mean_obs": float(np.mean(y)),
        "mean_pred": float(np.mean(p)),
    }


def design(df, dummy_cols=None, feature_order=None):
    Xn = df[NUM].astype(float).reset_index(drop=True)
    Xc = pd.get_dummies(df[CAT], prefix=CAT, drop_first=False)
    if dummy_cols is not None:
        Xc = Xc.reindex(columns=dummy_cols, fill_value=0)
    else:
        dummy_cols = list(Xc.columns)
    X = pd.concat([Xn, Xc.reset_index(drop=True)], axis=1)
    if feature_order is not None:
        X = X.reindex(columns=feature_order, fill_value=0)
    return X, list(dummy_cols)


def smear_factor(y_log, pred_log):
    """Duan (1983) smearing estimator, training residuals only."""
    r = np.asarray(y_log, float) - np.asarray(pred_log, float)
    r = r[np.isfinite(r)]
    return float(np.mean(np.exp(r))) if len(r) else 1.0


def inv_log(pred_log, smear):
    return np.exp(np.asarray(pred_log, float)) * float(smear)


def lat_zone(lat):
    a = np.abs(np.asarray(lat, float))
    z = np.full(a.shape, "unknown", dtype=object)
    z[np.isfinite(a)] = "temperate"
    z[np.isfinite(a) & (a < 23.5)] = "tropical"
    z[np.isfinite(a) & (a >= 50.0)] = "boreal_polar"
    return z


def climate_zone(mat, ai):
    """MAT/AI zones. AI must already be MAP/PET with PET>1; undefined AI is not dryland."""
    mat = np.asarray(mat, float)
    ai = np.asarray(ai, float)
    z = np.full(mat.shape, "unclassified", dtype=object)
    ok = np.isfinite(mat) & np.isfinite(ai)
    z[ok] = "temperate_humid"
    z[ok & (ai < 0.65)] = "dryland"
    z[ok & (mat >= 20) & (ai >= 0.65)] = "tropical_humid"
    z[ok & (mat < 0)] = "boreal_polar"
    return z


def depth_group(interval_class, top, bot):
    out = np.array(["other"] * len(top), dtype=object)
    bot = np.asarray(bot, float)
    top = np.asarray(top, float)
    ic = np.asarray(interval_class).astype(str)
    out[bot <= 10] = "shallow_bot_le_10"
    out[(bot > 10) & (bot <= 20) & (top < 15)] = "upper_bot_10_20"
    out[np.isin(ic, ["int_0_30_bulk"])] = "bulk_0_30"
    out[np.isin(ic, ["int_15_30", "other_contained_15_30", "int_20_30"])] = "deep_15_30_like"
    return out


def spatial_block_ids(lat, lon, block_km: float):
    """Distance-based blocks. lon/lat are not km.

    Latitude bins have width block_km along a meridian. Longitude bin width at
    each latitude is block_km / (R cos lat), wrapped across the date line so
    blocks are not split at ±180°. Near the poles cos(lat)→0 and a whole
    parallel falls into one longitude bin.
    """
    lat = np.asarray(lat, float)
    lon = np.asarray(lon, float)
    lon = ((lon + 180.0) % 360.0) - 180.0
    dlat_deg = (block_km / R_EARTH_KM) * (180.0 / np.pi)
    lat_bin = np.floor((lat + 90.0) / dlat_deg).astype(np.int64)
    coslat = np.cos(np.radians(np.clip(lat, -89.9, 89.9)))
    coslat = np.maximum(coslat, 1e-6)
    dlon_deg = (block_km / (R_EARTH_KM * coslat)) * (180.0 / np.pi)
    dlon_deg = np.minimum(dlon_deg, 360.0)
    lon_w = (lon + 180.0) % 360.0
    lon_bin = np.floor(lon_w / dlon_deg).astype(np.int64)
    # pack into a single int64 id
    return lat_bin * 10_000_000 + lon_bin


def site_index_maps(site_ids):
    """site -> integer row indices; preserves all layers/repeats."""
    site_ids = np.asarray(site_ids).astype(str)
    buckets = {}
    for i, s in enumerate(site_ids):
        buckets.setdefault(s, []).append(i)
    return {s: np.asarray(ix, dtype=np.int64) for s, ix in buckets.items()}


def bootstrap_row_indices(buckets, site_order, rng):
    """Resample sites with replacement; concatenate all rows of each drawn site.

    site_order is the frozen unique-site list so POC and MAOC share the same
    sequence when the same rng state (or pre-drawn sites) is used.
    """
    take = rng.choice(site_order, size=len(site_order), replace=True)
    return np.concatenate([buckets[s] for s in take]), take


def climate_from_fields(mat, dtr, tseas, map_, pseas, pet):
    mat = np.asarray(mat, float)
    map_ = np.asarray(map_, float)
    pet = np.asarray(pet, float)
    deficit = pet - map_
    ai = np.full(mat.shape, np.nan)
    ok = np.isfinite(pet) & (pet > 1.0) & np.isfinite(map_)
    ai[ok] = map_[ok] / pet[ok]
    return {
        "clim_MAT": mat,
        "clim_DTR": np.asarray(dtr, float),
        "clim_TSEAS": np.asarray(tseas, float),
        "clim_MAP": map_,
        "clim_PSEAS": np.asarray(pseas, float),
        "clim_PET": pet,
        "moisture_deficit": deficit,
        "clim_AI": ai,
        "AI_usable_PET_gt_1": ok,
    }


def stock_layers_kgm2(conc_by_layer, grid):
    """kg C m-2 over 0-30 cm from layer interval-mean concentrations (g/kg)."""
    acc = np.zeros(len(grid), dtype=float)
    for lay, _t, _b, thick in LAYERS:
        conc = np.asarray(conc_by_layer[lay], float)
        bd = grid[f"sg_bdod_{lay}"].to_numpy(float)
        cf = grid[f"sg_cfvo_{lay}"].to_numpy(float)
        acc += conc * bd * thick * (1.0 - cf / 100.0) / 100.0
    return acc


def parse_clim_filename(name: str):
    m = re.match(r"clim_gwl([0-9.]+)_(.+)_ssp(245|585)\.parquet$", name)
    if not m:
        return None
    return {"gwl": float(m.group(1)), "gcm": m.group(2), "ssp": "ssp" + m.group(3)}
