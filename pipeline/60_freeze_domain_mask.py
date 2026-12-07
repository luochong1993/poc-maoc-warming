#!/usr/bin/env python3
"""Freeze the mineral 0-30 cm study domain. Not the smoke-test 65055 predictable cells.

Writes only under revision_2026-11-25/.
"""
from __future__ import annotations

import json, sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject, Resampling

sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
import revutil as U

RES, NLAT, NLON = 0.5, 300, 720
SOC_DIR = Path("/workspace/topic1_TC/data/v2/soilgrids")
STATIC = Path("/workspace/topic1_TC/data/interim/v2/grid_static_v2.parquet")
GRID = U.REV / "covariates" / "grid_soil_climate_0p5.parquet"
LEGACY = Path("/workspace/topic2_POC_MAOC/proj/grid_cells_masked.parquet")
OUT = U.REV / "covariates"


def resample(path, divide, binary_gt=None):
    dst_tr = rasterio.transform.from_origin(-180, 90, RES, RES)
    with rasterio.open(path) as r:
        src = r.read(1).astype("float32")
        if r.nodata is not None:
            src[src == r.nodata] = np.nan
        if binary_gt is not None:
            src = (src / divide > binary_gt).astype("float32")
            src[np.isnan(src)] = np.nan
            divide_out = 1.0
        else:
            divide_out = divide
        out = np.full((NLAT, NLON), np.nan, dtype="float32")
        reproject(src, out, src_transform=r.transform, src_crs=r.crs or "EPSG:4326",
                  dst_transform=dst_tr, dst_crs="EPSG:4326",
                  resampling=Resampling.average, src_nodata=np.nan, dst_nodata=np.nan)
    return out / divide_out if binary_gt is None else out


def main():
    t0 = datetime.now()
    grid = pd.read_parquet(GRID)
    assert len(grid) == NLAT * NLON
    stat = pd.read_parquet(STATIC)
    assert len(stat) == len(grid)
    for c in ["lc_tree", "lc_shrub", "lc_herb", "lc_crop", "lc_wetland", "lc_urban",
              "lc_snow", "lc_barren", "lc_water"]:
        grid[c] = stat[c].to_numpy(float)

    socs, fracs = {}, {}
    for lay, _a, _b, w in U.LAYERS:
        p = SOC_DIR / f"soc_{lay}_mean_5000.tif"
        socs[lay] = resample(p, 10.0).ravel()  # dg/kg -> g/kg
        fracs[lay] = resample(p, 10.0, binary_gt=U.SOC_ORG_G_KG).ravel()
        grid[f"sg_soc_{lay}_gkg"] = socs[lay]
        grid[f"sg_organic_frac_{lay}"] = fracs[lay]
    tw = 5 + 10 + 15
    grid["sg_soc_0_30_gkg"] = (socs["0-5cm"] * 5 + socs["5-15cm"] * 10 + socs["15-30cm"] * 15) / tw
    grid["organic_pixel_frac_0_30"] = (
        fracs["0-5cm"] * 5 + fracs["5-15cm"] * 10 + fracs["15-30cm"] * 15
    ) / tw

    veg = (grid["lc_tree"].fillna(0) + grid["lc_shrub"].fillna(0)
           + grid["lc_herb"].fillna(0) + grid["lc_crop"].fillna(0))
    grid["veg_frac"] = veg
    # tundra flag uses BASELINE MAT only (fixed classification)
    herb_shrub = grid["lc_shrub"].fillna(0) + grid["lc_herb"].fillna(0)
    grid["lc_tundra_baseline"] = np.where(grid["clim_MAT"] < 0, herb_shrub, 0.0)
    # When MAT<0, herb+shrub are counted as tundra for LU weighting; forest/crop unchanged.
    grid["lc_shrub_fixed"] = np.where(grid["clim_MAT"] < 0, 0.0, grid["lc_shrub"].fillna(0))
    grid["lc_herb_fixed"] = np.where(grid["clim_MAT"] < 0, 0.0, grid["lc_herb"].fillna(0))

    finite = (
        grid["predictable_0p5"].to_numpy()
        & np.isfinite(grid["sg_soc_0_30_gkg"])
        & np.isfinite(grid["organic_pixel_frac_0_30"])
        & np.isfinite(grid["area_km2"]) & (grid["area_km2"] > 0)
        & np.isfinite(grid["clim_MAT"]) & grid["AI_usable_PET_gt_1"].to_numpy()
    )
    mineral_mean = finite & (grid["sg_soc_0_30_gkg"] <= U.SOC_ORG_G_KG)
    # 0.5° means rarely exceed 120 after averaging; also require organic pixel fraction < 0.5
    mineral = mineral_mean & (grid["organic_pixel_frac_0_30"] < 0.50)
    # lc_* in grid_static_v2 are percent (0-100), not 0-1.
    # Main thresholds use 10% vegetated and 50% water/snow.
    grid["veg_frac_pct"] = grid["veg_frac"]
    domain = (
        mineral
        & (grid["lat"] >= -60)
        & (grid["lc_water"].fillna(0) < 50.0)
        & (grid["lc_snow"].fillna(0) < 50.0)
        & (grid["veg_frac"] >= 10.0)
    )
    domain_legacy_like = (
        mineral
        & (grid["lat"] >= -60)
        & (grid["lc_water"].fillna(0) < 0.5)
        & (grid["lc_snow"].fillna(0) < 0.5)
        & (grid["veg_frac"] >= 0.10)
    )
    domain_strict_water = (
        mineral
        & (grid["lat"] >= -60)
        & (grid["lc_water"].fillna(0) < 0.5)
        & (grid["lc_snow"].fillna(0) < 0.5)
        & (grid["veg_frac"] >= 10.0)
    )
    organic_excl = finite & (
        (grid["sg_soc_0_30_gkg"] > U.SOC_ORG_G_KG) | (grid["organic_pixel_frac_0_30"] >= 0.50)
    )
    grid["mineral_mean_only"] = mineral_mean
    grid["mineral_main"] = mineral
    grid["domain_main"] = domain
    grid["domain_legacy_like"] = domain_legacy_like
    grid["domain_strict_water"] = domain_strict_water
    grid["organic_or_peatish"] = organic_excl
    grid["zone_climate"] = U.climate_zone(grid["clim_MAT"], grid["clim_AI"])
    grid["zone_lat"] = U.lat_zone(grid["lat"])

    out_path = OUT / "domain_mask_0p5.parquet"
    U.assert_rev_path(out_path)
    # keep columns needed later; file may be large but 216k is fine
    grid.to_parquet(out_path, index=False)

    def area(mask):
        return float(grid.loc[mask, "area_km2"].sum())

    def veg_area(mask):
        return float((grid.loc[mask, "area_km2"] * (grid.loc[mask, "veg_frac"] / 100.0)).sum())

    legacy_n = None
    legacy_area = None
    overlap = {}
    if LEGACY.exists():
        L = pd.read_parquet(LEGACY)
        legacy_n = int(len(L))
        legacy_area = float(L.area_km2.sum())
        leg_idx = set(L.grid_idx.astype(int).tolist())
        ours = set(np.flatnonzero(domain).tolist())
        overlap = {
            "n_legacy": legacy_n,
            "n_ours": int(domain.sum()),
            "n_intersection": int(len(leg_idx & ours)),
            "n_legacy_only": int(len(leg_idx - ours)),
            "n_ours_only": int(len(ours - leg_idx)),
            "legacy_area_km2": legacy_area,
        }

    rec = {
        "generated_local": datetime.now().isoformat(timespec="seconds"),
        "timezone": "Asia/Shanghai (UTC+8)",
        "definition_main": {
            "predictable_same_source_features": True,
            "SOC_0_30_gkg_le": U.SOC_ORG_G_KG,
            "organic_5km_pixel_fraction_0_30_lt": 0.50,
            "lat_ge": -60,
            "lc_units": "percent 0-100 (grid_static_v2)",
            "lc_water_lt_percent": 50,
            "lc_snow_lt_percent": 50,
            "veg_frac_ge_percent": 10,
            "veg_frac": "lc_tree+lc_shrub+lc_herb+lc_crop (EarthEnv-style fractions in grid_static_v2)",
            "SOC_units": "SoilGrids soc mean 5 km, raw/10 = g/kg; 0-30 cm is 5/10/15 cm thickness-weighted",
            "why_organic_fraction": (
                "0.5° averaging of SOC often pulls peat/mineral mixtures below 120 g/kg "
                "(the smoke-test 65055-cell 'predictable' set is not a mineral domain). "
                "organic_pixel_frac_0_30 is the thickness-weighted 0.5° mean of the 5 km binary (SOC>120 g/kg)."
            ),
            "land_use_policy": (
                "Land-use budgets use fixed baseline lc fractions times cell area, not a dominant-class "
                "label times the full cell. Herb+shrub at baseline MAT<0 are treated as tundra for weighting; "
                "this classification is frozen under warming."
            ),
            "not_the_smoke_predictable_set": True,
        },
        "counts": {
            "n_predictable_0p5": int(grid.predictable_0p5.sum()),
            "area_predictable_0p5_km2": area(grid.predictable_0p5),
            "n_finite_soc": int(finite.sum()),
            "n_soc_0_30_gt_120": int((finite & (grid.sg_soc_0_30_gkg > U.SOC_ORG_G_KG)).sum()),
            "area_soc_0_30_gt_120_km2": area(finite & (grid.sg_soc_0_30_gkg > U.SOC_ORG_G_KG)),
            "n_organic_frac_ge_0_50": int((finite & (grid.organic_pixel_frac_0_30 >= 0.50)).sum()),
            "area_organic_frac_ge_0_50_km2": area(finite & (grid.organic_pixel_frac_0_30 >= 0.50)),
            "n_mineral_mean_only": int(mineral_mean.sum()),
            "area_mineral_mean_only_km2": area(mineral_mean),
            "n_mineral_main": int(mineral.sum()),
            "area_mineral_main_km2": area(mineral),
            "n_domain_main": int(domain.sum()),
            "area_domain_main_km2": area(domain),
            "area_domain_main_Mkm2": area(domain) / 1e6,
            "veg_fraction_weighted_area_domain_km2": veg_area(domain),
            "n_organic_or_peatish_excluded_from_mineral": int(organic_excl.sum()),
            "area_organic_or_peatish_km2": area(organic_excl),
        },
        "soc_0_30_gkg_on_predictable": {
            "min": float(np.nanmin(grid.loc[grid.predictable_0p5, "sg_soc_0_30_gkg"])),
            "p50": float(np.nanmedian(grid.loc[grid.predictable_0p5, "sg_soc_0_30_gkg"])),
            "p95": float(np.nanquantile(grid.loc[grid.predictable_0p5, "sg_soc_0_30_gkg"], 0.95)),
            "max": float(np.nanmax(grid.loc[grid.predictable_0p5, "sg_soc_0_30_gkg"])),
        },
        "organic_frac_on_predictable": {
            "min": float(np.nanmin(grid.loc[grid.predictable_0p5, "organic_pixel_frac_0_30"])),
            "p50": float(np.nanmedian(grid.loc[grid.predictable_0p5, "organic_pixel_frac_0_30"])),
            "p95": float(np.nanquantile(grid.loc[grid.predictable_0p5, "organic_pixel_frac_0_30"], 0.95)),
            "max": float(np.nanmax(grid.loc[grid.predictable_0p5, "organic_pixel_frac_0_30"])),
        },
        "legacy_comparison": overlap,
        "by_lat_zone_domain": {
            str(z): {"n": int((domain & (grid.zone_lat == z)).sum()),
                     "area_km2": area(domain & (grid.zone_lat == z)),
                     "veg_area_km2": veg_area(domain & (grid.zone_lat == z))}
            for z in ["tropical", "temperate", "boreal_polar"]
        },
        "paths": {"domain_grid": str(out_path)},
        "elapsed_s": (datetime.now() - t0).total_seconds(),
    }
    U.dump_json(OUT / "domain_mask_definition.json", rec)
    print(json.dumps({k: rec[k] for k in ["counts", "legacy_comparison", "soc_0_30_gkg_on_predictable",
                                          "organic_frac_on_predictable", "elapsed_s"]}, indent=2, default=U.jdefault))


if __name__ == "__main__":
    import json
    main()
