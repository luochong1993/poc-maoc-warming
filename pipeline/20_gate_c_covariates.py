#!/usr/bin/env python3
"""Gate C first half: SoilGrids units, pH download, same-source extraction,
PET/moisture-deficit and NPP provenance, finer BCC QC on existing bioclim fields.

Read-only on topic1 rasters and GWL parquets. Writes only under revision_2026-11-25/.
Does not invent a BCC exclusion cause. Does not download raw monthly CMIP6.
"""
from __future__ import annotations

import json, hashlib, re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject, Resampling, transform as rio_transform

REV = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25")
PHDIR = REV / "sources" / "soilgrids_ph"
SG = Path("/workspace/topic1_TC/data/soilgrids")
BASE = Path("/workspace/topic1_TC/data/interim/grid_baseline.parquet")
STATIC = Path("/workspace/topic1_TC/data/interim/v2/grid_static_v2.parquet")
CLIMDIR = Path("/workspace/topic1_TC/data/interim/v2")
OBS = REV / "observations" / "sun_observation_identity.csv"
OUT = REV / "covariates"
OUT.mkdir(parents=True, exist_ok=True)

# Official SoilGrids 2.0 conversion (ISRIC docs): values are integers with scale.
# Confirmed below from raster value ranges, not assumed in conclusions if they disagree.
SG_SCALE = {
    "phh2o": {"divide": 10.0, "unit_after": "pH_H2O", "unit_raw": "pH*10"},
    "bdod": {"divide": 100.0, "unit_after": "g/cm3", "unit_raw": "cg/cm3"},
    "cfvo": {"divide": 10.0, "unit_after": "vol%", "unit_raw": "permille or vol%*10"},
    "clay": {"divide": 10.0, "unit_after": "mass%", "unit_raw": "g/kg"},
    "silt": {"divide": 10.0, "unit_after": "mass%", "unit_raw": "g/kg"},
    "sand": {"divide": 10.0, "unit_after": "mass%", "unit_raw": "g/kg"},
}
LAYERS = ["0-5cm", "5-15cm", "15-30cm"]
RES, NLAT, NLON = 0.5, 300, 720  # 90N to 60S, same as topic1


def sha256(path: Path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def raster_report(path: Path, expected_var: str | None = None):
    rec = {
        "path": str(path),
        "exists": path.exists(),
        "bytes": path.stat().st_size if path.exists() else None,
        "sha256": sha256(path) if path.exists() else None,
    }
    if not path.exists():
        return rec
    with rasterio.open(path) as r:
        a = r.read(1)
        nodata = r.nodata
        rec.update({
            "crs": str(r.crs),
            "dtype": str(r.dtypes[0]),
            "width": int(r.width),
            "height": int(r.height),
            "bounds": [float(r.bounds.left), float(r.bounds.bottom), float(r.bounds.right), float(r.bounds.top)],
            "transform": [float(x) for x in r.transform][:6],
            "nodata": None if nodata is None else float(nodata),
            "count": int(r.count),
            "tags": dict(r.tags()) if r.tags() else {},
        })
        if nodata is not None:
            valid = a[a != nodata]
        else:
            valid = a[np.isfinite(a)]
        rec["n_valid"] = int(valid.size)
        rec["n_nodata_or_nonfinite"] = int(a.size - valid.size)
        if valid.size:
            rec["min"] = float(np.min(valid))
            rec["max"] = float(np.max(valid))
            rec["p01"] = float(np.quantile(valid, 0.01))
            rec["p50"] = float(np.quantile(valid, 0.50))
            rec["p99"] = float(np.quantile(valid, 0.99))
            rec["mean"] = float(np.mean(valid))
        if expected_var and expected_var in SG_SCALE and valid.size:
            d = SG_SCALE[expected_var]["divide"]
            rec["interpreted_unit"] = SG_SCALE[expected_var]["unit_after"]
            rec["scale_divide"] = d
            rec["interpreted_min"] = float(np.min(valid) / d)
            rec["interpreted_max"] = float(np.max(valid) / d)
            rec["interpreted_p50"] = float(np.quantile(valid, 0.50) / d)
            # range sanity
            imin, imax = rec["interpreted_min"], rec["interpreted_max"]
            if expected_var == "phh2o":
                rec["range_sane"] = bool(3 <= imin and imax <= 12)
            elif expected_var == "bdod":
                rec["range_sane"] = bool(0.3 <= imin and imax <= 2.5)
            elif expected_var in {"clay", "silt", "sand", "cfvo"}:
                rec["range_sane"] = bool(0 <= imin and imax <= 100.5)
    return rec


def sample_rasters(paths_vars, lats, lons):
    """Nearest-cell sample at lon/lat. Returns dict of arrays (already scale-converted)."""
    out = {name: np.full(len(lats), np.nan) for name, _p, _v in paths_vars}
    # group by path to open once
    for name, path, var in paths_vars:
        if not path.exists():
            continue
        with rasterio.open(path) as r:
            # transform lon/lat (WGS84) into raster CRS if needed
            if r.crs and str(r.crs) not in {"EPSG:4326", "OGC:CRS84"}:
                xs, ys = rio_transform("EPSG:4326", r.crs, lons, lats)
            else:
                xs, ys = lons, lats
            vals = np.array(list(r.sample(zip(xs, ys))), dtype=float).ravel()
            if r.nodata is not None:
                vals = np.where(vals == r.nodata, np.nan, vals)
            vals = np.where(np.isfinite(vals), vals, np.nan)
            div = SG_SCALE[var]["divide"] if var in SG_SCALE else 1.0
            out[name] = vals / div
    return out


def resample_to_0p5(src_path, divide):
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
    # ---- pH download verification ----
    checksum_file = PHDIR / "checksum.sha256.txt"
    official = {}
    if checksum_file.exists():
        for line in checksum_file.read_text().splitlines():
            parts = line.split()
            if len(parts) >= 2:
                official[parts[1].strip()] = parts[0].strip()
    ph_files = {}
    for lay in LAYERS:
        name = f"phh2o_{lay}_mean_5000.tif"
        p = PHDIR / name
        rep = raster_report(p, "phh2o")
        exp = official.get(name)
        rec_hash = rep.get("sha256")
        ph_files[name] = {
            **rep,
            "official_checksum_sha256": exp,
            "checksum_match": bool(exp and rec_hash and exp == rec_hash),
            "tls": "curl --tlsv1.2 with verification ON; no TLS downgrade",
            "source_url": f"https://files.isric.org/soilgrids/latest/data_aggregated/5000m/phh2o/{name}",
        }

    # ---- existing BD/cfvo/texture rasters ----
    sg_reports = {}
    for var in ["bdod", "cfvo", "clay", "silt", "sand"]:
        for lay in LAYERS:
            name = f"{var}_{lay}_mean_5000.tif"
            sg_reports[name] = raster_report(SG / name, var)

    # ---- same-source extraction design ----
    design = {
        "principle": "Train and predict from the same SoilGrids 5 km layers (0-5, 5-15, 15-30 cm), aggregated or sampled with the same operator. Sun Environmental-factors pH/CS/BD/HM are a sensitivity/contrast source only; do not train on one source and predict on the other with a post-hoc linear correction as the main chain.",
        "layers": LAYERS,
        "midpoints_cm": {"0-5cm": 2.5, "5-15cm": 10.0, "15-30cm": 22.5},
        "layer_weights_for_0_30_integral_cm": {"0-5cm": 5, "5-15cm": 10, "15-30cm": 15},
        "grid": {"target": "0.5 deg, 90N-60S, 300x720", "aggregation": "rasterio reproject average (area-weighted in geographic space is an approximation; documented)"},
        "sites": {"operator": "nearest SoilGrids 5 km cell (same raster as aggregation source), then optional interval-weighted combination using observation depth interval vs layer weights",
                  "not": "midpoint-only at 15 cm with a single 0-30 mean BD/cfvo"},
        "units": SG_SCALE,
        "texture_caveat": "SoilGrids silt/sand uses a mixed USDA 50 um vs ISO/FAO 63 um silt boundary; capacity models keyed to nominal <63 um must state this incompatibility.",
        "pH": "SoilGrids phh2o (pH water), raw/10. Distinct from Sun table pH (source not certified as site-measured; likely an environmental database field).",
        "HM_LM": "Calyactivity1 remains a mapped mineral-activity class, not a site mineralogy assay.",
        "implemented_this_round": "Site-level extraction of 3-layer pH + existing 3-layer BD/cfvo/clay/silt/sand at original Sun coordinates; 0.5 deg pH mean rasters written as parquet columns. Full interval-weighted training table is started, not a completed model input freeze.",
    }

    # ---- extract at all Sun original coordinates ----
    obs = pd.read_csv(OBS)
    lats = obs["latitude"].to_numpy(float)
    lons = obs["longitude"].to_numpy(float)
    paths_vars = []
    for lay in LAYERS:
        paths_vars.append((f"sg_phh2o_{lay}", PHDIR / f"phh2o_{lay}_mean_5000.tif", "phh2o"))
        for var in ["bdod", "cfvo", "clay", "silt", "sand"]:
            paths_vars.append((f"sg_{var}_{lay}", SG / f"{var}_{lay}_mean_5000.tif", var))
    sampled = sample_rasters(paths_vars, lats, lons)
    cov = obs[[
        "observation_id", "env_poc_soc_pub_row", "site_id", "latitude", "longitude",
        "depth_top_cm", "depth_bot_cm", "hq_mineral_0_30", "hq_mineral_0_30_assigned_at_1e-6",
        "pH_table_covariate", "CS_table_covariate", "Bulk_density_table_covariate",
        "Calyactivity1_table_covariate", "NPP_table_covariate", "AI_table_covariate",
        "MAT_table_covariate", "MAP_table_covariate", "ET_table_covariate",
        "POC_g_kg", "MAOC_g_kg", "SOC_g_kg", "vegetation",
    ]].copy()
    for k, v in sampled.items():
        cov[k] = v
    # interval-weighted 0-30 (or observation interval overlap) means
    weights = {"0-5cm": (0.0, 5.0), "5-15cm": (5.0, 15.0), "15-30cm": (15.0, 30.0)}

    def overlap(a0, a1, b0, b1):
        return max(0.0, min(a1, b1) - max(a0, b0))

    def weighted(prefix, top, bot):
        acc = np.zeros(len(top), dtype=float)
        wsum = np.zeros(len(top), dtype=float)
        for lay, (L, U) in weights.items():
            col = f"{prefix}_{lay}"
            if col not in cov:
                continue
            w = np.array([overlap(float(t) if np.isfinite(t) else 0, float(b) if np.isfinite(b) else 0, L, U)
                          for t, b in zip(top, bot)], dtype=float)
            val = cov[col].to_numpy(float)
            ok = np.isfinite(val) & (w > 0)
            acc[ok] += val[ok] * w[ok]
            wsum[ok] += w[ok]
        out = np.full(len(top), np.nan)
        good = wsum > 0
        out[good] = acc[good] / wsum[good]
        return out

    top, bot = cov.depth_top_cm.to_numpy(float), cov.depth_bot_cm.to_numpy(float)
    for prefix, outname in [
        ("sg_phh2o", "sg_phh2o_interval_weighted"),
        ("sg_bdod", "sg_bdod_interval_weighted"),
        ("sg_cfvo", "sg_cfvo_interval_weighted"),
        ("sg_clay", "sg_clay_interval_weighted"),
        ("sg_silt", "sg_silt_interval_weighted"),
        ("sg_sand", "sg_sand_interval_weighted"),
    ]:
        cov[outname] = weighted(prefix, top, bot)
    cov["sg_cs_interval_weighted"] = cov["sg_clay_interval_weighted"] + cov["sg_silt_interval_weighted"]

    # compare table pH vs SoilGrids (descriptive only)
    def corr_stats(a, b):
        m = np.isfinite(a) & np.isfinite(b)
        if m.sum() < 3:
            return {"n": int(m.sum())}
        aa, bb = a[m], b[m]
        return {
            "n": int(m.sum()),
            "pearson": float(np.corrcoef(aa, bb)[0, 1]),
            "mean_table": float(aa.mean()),
            "mean_sg": float(bb.mean()),
            "mean_table_minus_sg": float((aa - bb).mean()),
            "mae": float(np.mean(np.abs(aa - bb))),
        }

    ph_cmp = {
        "all_rows": corr_stats(cov.pH_table_covariate.to_numpy(float), cov.sg_phh2o_interval_weighted.to_numpy(float)),
        "hq_mineral_0_30_primary": corr_stats(
            cov.loc[cov.hq_mineral_0_30, "pH_table_covariate"].to_numpy(float),
            cov.loc[cov.hq_mineral_0_30, "sg_phh2o_interval_weighted"].to_numpy(float),
        ),
        "cs_table_vs_sg_interval": corr_stats(
            cov.CS_table_covariate.to_numpy(float), cov.sg_cs_interval_weighted.to_numpy(float)
        ),
        "bd_table_vs_sg_interval": corr_stats(
            cov.Bulk_density_table_covariate.to_numpy(float), cov.sg_bdod_interval_weighted.to_numpy(float)
        ),
        "note": "Comparisons are diagnostics. They do not license mixing sources in one model.",
    }

    # 0.5° pH aggregation
    ph_grid = {}
    for lay in LAYERS:
        p = PHDIR / f"phh2o_{lay}_mean_5000.tif"
        arr = resample_to_0p5(p, 10.0)
        ph_grid[lay] = arr
    # thickness-weighted 0-30
    ph_030 = (ph_grid["0-5cm"] * 5 + ph_grid["5-15cm"] * 10 + ph_grid["15-30cm"] * 15) / 30.0
    base = pd.read_parquet(BASE)
    assert len(base) == NLAT * NLON
    grid_ph = pd.DataFrame({
        "lon": base["lon"].values,
        "lat": base["lat"].values,
        "sg_phh2o_0_5": ph_grid["0-5cm"].ravel(),
        "sg_phh2o_5_15": ph_grid["5-15cm"].ravel(),
        "sg_phh2o_15_30": ph_grid["15-30cm"].ravel(),
        "sg_phh2o_0_30_wmean": ph_030.ravel(),
    })
    grid_path = OUT / "grid_phh2o_0p5.parquet"
    grid_ph.to_parquet(grid_path, index=False)

    cov_path = OUT / "sun_same_source_soilgrids_covariates.csv"
    cov.to_csv(cov_path, index=False)

    # attach 0.5° cell pH to sites for source-operator comparison
    col = np.floor((lons + 180.0) / RES).astype(int)
    row = np.floor((90.0 - lats) / RES).astype(int)
    okg = (col >= 0) & (col < NLON) & (row >= 0) & (row < NLAT)
    idx = np.full(len(lats), -1, dtype=int)
    idx[okg] = row[okg] * NLON + col[okg]
    cov["grid_idx_0p5"] = idx
    cov["sg_phh2o_0_30_from_0p5_grid"] = np.where(okg, ph_030.ravel()[idx.clip(0)], np.nan)
    # rewrite cov with grid col
    cov.to_csv(cov_path, index=False)
    ph_5km_vs_0p5 = corr_stats(
        cov.sg_phh2o_interval_weighted.to_numpy(float),
        cov.sg_phh2o_0_30_from_0p5_grid.to_numpy(float),
    )

    # ---- PET / AI / moisture deficit provenance ----
    # WorldClim / topic1: AI = MAP/PET (Hargreaves PET). Direction locked here.
    ai_wc = base["AI"].to_numpy(float)
    map_wc = base["MAP"].to_numpy(float)
    pet_wc = base["PET"].to_numpy(float)
    ai_recomputed = map_wc / np.where(np.isfinite(pet_wc) & (pet_wc != 0), pet_wc, np.nan)
    deficit = pet_wc - map_wc  # PET - MAP; positive = moisture deficit
    ai_ok = np.isfinite(ai_wc) & np.isfinite(ai_recomputed)
    pet_prov = {
        "baseline_file": str(BASE),
        "definition_locked": {
            "AI": "MAP/PET (WorldClim/topic1 convention). Higher AI = wetter.",
            "moisture_deficit": "PET - MAP (mm/yr). Positive = atmospheric demand exceeds precipitation. Not 1-AI and not MAP-PET unless explicitly relabelled.",
            "PET": "Hargreaves potential evapotranspiration used in the topic1 baseline construction (see topic1 covariate scripts). Units mm/yr in the baseline table.",
        },
        "AI_equals_MAP_over_PET_on_finite_cells": {
            "n": int(ai_ok.sum()),
            "max_abs_relerr": float(np.nanmax(np.abs(ai_wc[ai_ok] - ai_recomputed[ai_ok]) / np.maximum(np.abs(ai_wc[ai_ok]), 1e-12))),
            "median_abs_diff": float(np.median(np.abs(ai_wc[ai_ok] - ai_recomputed[ai_ok]))),
        },
        "PET_finite": int(np.isfinite(pet_wc).sum()),
        "PET_min_max_median": [float(np.nanmin(pet_wc)), float(np.nanmax(pet_wc)), float(np.nanmedian(pet_wc))],
        "deficit_PET_minus_MAP_min_max_median": [
            float(np.nanmin(deficit)), float(np.nanmax(deficit)), float(np.nanmedian(deficit))
        ],
        "Sun_table_AI_vs_ET": "Sun Environmental-factors has AI and ET (label: Evapotranspiration mm yr-1). Whether Sun AI is MAP/ET, ET/MAP, or another aridity product is checked below against table MAP and ET; it is not assumed identical to WorldClim AI.",
    }
    sun_ai = cov.AI_table_covariate.to_numpy(float)
    sun_map = cov.MAP_table_covariate.to_numpy(float)
    sun_et = cov.ET_table_covariate.to_numpy(float)
    sun_ai_map_over_et = sun_map / np.where(np.isfinite(sun_et) & (sun_et != 0), sun_et, np.nan)
    sun_ai_et_over_map = sun_et / np.where(np.isfinite(sun_map) & (sun_map != 0), sun_map, np.nan)
    pet_prov["sun_table_AI_vs_MAP_over_ET"] = corr_stats(sun_ai, sun_ai_map_over_et)
    pet_prov["sun_table_AI_vs_ET_over_MAP"] = corr_stats(sun_ai, sun_ai_et_over_map)
    # If Sun AI is far from both, it is a different index (do not silently convert).

    # NPP provenance
    static = pd.read_parquet(STATIC)
    npp_grid = static["npp"].to_numpy(float) if "npp" in static.columns else None
    npp_site = np.full(len(lats), np.nan)
    if npp_grid is not None and okg.any():
        npp_site[okg] = npp_grid[idx[okg]]
    cov["muses_npp_2010_0p5"] = npp_site
    cov.to_csv(cov_path, index=False)
    npp_prov = {
        "grid_npp_column": "grid_static_v2.parquet:npp",
        "grid_source_documented_in_topic1": "MUSES 2010 annual NPP, Zenodo 10.5281/zenodo.13346415 (Sun R. 2024). The zip is a single-year 2010 product, not a multi-year mean.",
        "sun_table_NPP": "Environmental-factors NPP, label unit kg C m-2 yr-1. Previous audit attributed Sun site NPP to MOD17; this script does not re-derive that attribution from a new official file. The two series must not be treated as the same product.",
        "unit_note": "Confirm units before combining: MUSES vs table vs MOD17 scale (gC m-2 yr-1 vs kg C m-2 yr-1) can differ by 1000.",
        "sun_table_vs_muses_0p5_as_stored": corr_stats(cov.NPP_table_covariate.to_numpy(float), npp_site),
        "muses_grid_finite": int(np.isfinite(npp_grid).sum()) if npp_grid is not None else 0,
        "muses_grid_min_max_median": (
            [float(np.nanmin(npp_grid)), float(np.nanmax(npp_grid)), float(np.nanmedian(npp_grid))]
            if npp_grid is not None else None
        ),
        "sun_table_NPP_min_max_median": [
            float(np.nanmin(cov.NPP_table_covariate)), float(np.nanmax(cov.NPP_table_covariate)),
            float(np.nanmedian(cov.NPP_table_covariate))
        ],
    }

    # ---- BCC QC on existing 0.5° GWL bioclim (no raw monthly download) ----
    # Use land mask: finite baseline MAP and area_km2.
    area = base["area_km2"].to_numpy(float)
    land = np.isfinite(map_wc) & np.isfinite(area) & (area > 0)
    vars_ = ["MAT", "DTR", "TSEAS", "MAP", "PSEAS", "PET", "AI"]

    def wmean(x, w):
        m = np.isfinite(x) & np.isfinite(w) & (w > 0)
        if not m.any():
            return np.nan
        return float(np.sum(x[m] * w[m]) / np.sum(w[m]))

    base_means = {v: wmean(base[v].to_numpy(float), area) for v in vars_ if v in base.columns}
    rows = []
    pat = re.compile(r"clim_gwl([0-9.]+)_(.+)_ssp(245|585)\.parquet$")
    for f in sorted(CLIMDIR.glob("clim_gwl*.parquet")):
        m = pat.search(f.name)
        if not m:
            continue
        gwl, gcm, ssp = m.group(1), m.group(2), "ssp" + m.group(3)
        d = pd.read_parquet(f)
        rec = {"file": f.name, "gwl": float(gwl), "gcm": gcm, "ssp": ssp, "n_rows": int(len(d))}
        for v in vars_:
            if v not in d.columns:
                rec[f"{v}_missing"] = True
                continue
            x = d[v].to_numpy(float)
            rec[f"{v}_wmean"] = wmean(x, area)
            rec[f"{v}_ratio_to_baseline"] = (
                rec[f"{v}_wmean"] / base_means[v] if base_means.get(v) not in (0, None) and np.isfinite(base_means.get(v, np.nan)) else np.nan
            )
            rec[f"{v}_delta_to_baseline"] = rec[f"{v}_wmean"] - base_means[v] if v in base_means else np.nan
            rec[f"{v}_finite_on_land"] = int(np.isfinite(x[land]).sum()) if len(x) == len(land) else int(np.isfinite(x).sum())
        rec["is_BCC"] = gcm == "BCC-CSM2-MR"
        rows.append(rec)
    qc = pd.DataFrame(rows)
    qc_path = OUT / "bcc_bioclim_qc_existing_0p5.csv"
    qc.to_csv(qc_path, index=False)

    # Ensemble ranks for BCC vs other models, by GWL/SSP/variable
    ranks = []
    for (gwl, ssp), g in qc.groupby(["gwl", "ssp"]):
        for v in vars_:
            col = f"{v}_ratio_to_baseline"
            if col not in g.columns:
                continue
            sub = g[["gcm", "is_BCC", col, f"{v}_delta_to_baseline", f"{v}_wmean"]].dropna(subset=[col])
            if sub.empty:
                continue
            sub = sub.sort_values(col)
            sub["rank_asc_ratio"] = np.arange(1, len(sub) + 1)
            bcc = sub[sub.is_BCC]
            others = sub[~sub.is_BCC][col]
            if bcc.empty:
                continue
            br = bcc.iloc[0]
            ranks.append({
                "gwl": gwl, "ssp": ssp, "variable": v,
                "n_models": int(len(sub)),
                "BCC_wmean": float(br[f"{v}_wmean"]),
                "BCC_ratio_to_baseline": float(br[col]),
                "BCC_delta_to_baseline": float(br[f"{v}_delta_to_baseline"]),
                "BCC_rank_asc_ratio": int(br["rank_asc_ratio"]),
                "ensemble_min_ratio_excl_BCC": float(others.min()) if len(others) else None,
                "ensemble_max_ratio_excl_BCC": float(others.max()) if len(others) else None,
                "ensemble_median_ratio_excl_BCC": float(others.median()) if len(others) else None,
                "BCC_outside_other_models_range": bool(
                    len(others) and ((br[col] < others.min()) or (br[col] > others.max()))
                ),
            })
    ranks_df = pd.DataFrame(ranks)
    ranks_path = OUT / "bcc_ranks_vs_ensemble.csv"
    ranks_df.to_csv(ranks_path, index=False)
    bcc_note = {
        "what_was_tested": "Area-weighted means of already-downscaled WorldClim 2.1 0.5° GWL bioclim fields (MAT, DTR, TSEAS, MAP, PSEAS, PET, AI) versus the historical baseline, for all members present as clim_gwl*.parquet. No raw monthly CMIP6 files were downloaded.",
        "cannot_conclude": "A large MAP (or other) offset versus baseline or versus the ensemble is not by itself proof of a product artifact, a missing variable, or a reason to drop BCC. Official WorldClim 10' listings include BCC-CSM2-MR tn/tx/pr/bc, so 'missing WorldClim variables' remains false. This QC does not invent an exclusion cause.",
        "default_path": "Keep all models plus a 15-model sensitivity unless an independent, documented error is located later.",
        "BCC_outside_range_counts": {
            v: int(ranks_df.loc[ranks_df.variable.eq(v), "BCC_outside_other_models_range"].sum())
            for v in vars_
        } if len(ranks_df) else {},
        "MAP_ratio_BCC_min_max": (
            [float(ranks_df.loc[ranks_df.variable.eq("MAP"), "BCC_ratio_to_baseline"].min()),
             float(ranks_df.loc[ranks_df.variable.eq("MAP"), "BCC_ratio_to_baseline"].max())]
            if (ranks_df.variable.eq("MAP")).any() else None
        ),
    }

    summary = {
        "generated_local": datetime.now().isoformat(timespec="seconds"),
        "timezone": "Asia/Shanghai (UTC+8)",
        "pH_download": ph_files,
        "pH_layers_ok": all(v.get("checksum_match") for v in ph_files.values()),
        "soilgrids_existing_units": {k: {kk: vv for kk, vv in rec.items() if kk in {
            "path", "exists", "crs", "width", "height", "nodata", "min", "max", "p50",
            "interpreted_unit", "scale_divide", "interpreted_min", "interpreted_max",
            "interpreted_p50", "range_sane", "sha256"
        }} for k, rec in sg_reports.items()},
        "same_source_design": design,
        "table_vs_soilgrids": ph_cmp,
        "ph_5km_interval_vs_0p5_grid": ph_5km_vs_0p5,
        "pet_moisture": pet_prov,
        "npp": npp_prov,
        "bcc_qc": bcc_note,
        "outputs": {
            "site_covariates": str(cov_path),
            "grid_phh2o_0p5": str(grid_path),
            "bcc_qc": str(qc_path),
            "bcc_ranks": str(ranks_path),
        },
        "elapsed_s": (datetime.now() - t0).total_seconds(),
    }
    sum_path = OUT / "gate_c_summary.json"
    sum_path.write_text(json.dumps(summary, indent=2, default=lambda o: float(o) if isinstance(o, np.floating) else int(o) if isinstance(o, np.integer) else bool(o) if isinstance(o, np.bool_) else None))
    print(json.dumps({
        "pH_ok": summary["pH_layers_ok"],
        "ph_files": {k: {"match": v["checksum_match"], "p50_pH": v.get("interpreted_p50"), "sane": v.get("range_sane")} for k, v in ph_files.items()},
        "table_vs_sg_pH": ph_cmp["hq_mineral_0_30_primary"],
        "sun_AI_vs_MAP/ET": pet_prov["sun_table_AI_vs_MAP_over_ET"],
        "sun_AI_vs_ET/MAP": pet_prov["sun_table_AI_vs_ET_over_MAP"],
        "npp_cmp": npp_prov["sun_table_vs_muses_0p5_as_stored"],
        "bcc_outside": bcc_note["BCC_outside_range_counts"],
        "MAP_ratio_BCC": bcc_note["MAP_ratio_BCC_min_max"],
        "outputs": summary["outputs"],
        "elapsed_s": summary["elapsed_s"],
    }, indent=2))


if __name__ == "__main__":
    main()
