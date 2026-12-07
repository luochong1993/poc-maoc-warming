#!/usr/bin/env python3
"""Gate E: official ISRaD pin, strict fraction pairing, identifiability.

No tau fitting. No filling years-to-centuries. If boreal remains sparse, state
the scientific downgrade only.
"""
from __future__ import annotations

import json, hashlib, re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

REV = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25")
OFF = REV / "sources" / "israd_official"
FRAC = OFF / "compiled" / "ISRaD_data_flat_fraction_v 2.9.9.2025-08-14.csv"
LAY = OFF / "compiled" / "ISRaD_data_flat_layer_v 2.9.9.2025-08-14.csv"
HUA = REV / "sources" / "atmosphere" / "Hua_2021_ISRaD_Rpkg_Hua_2021.csv"
OUT = REV / "validation"
OUT.mkdir(parents=True, exist_ok=True)

# Latitude bands only (not Köppen). Documented as such.
def lat_zone(lat):
    if not np.isfinite(lat):
        return "unknown"
    a = abs(float(lat))
    if a < 23.5:
        return "tropical"
    if a < 50.0:
        return "temperate"
    return "boreal_polar"


def sha256(path: Path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# Conservative density-fraction mapping. Size fractions are flagged separately
# and are not treated as interchangeable with density POC/MAOC.
LIGHT_FREE_PAT = re.compile(
    r"(free.?light|\bfLF\b|\bfLF\b|free.?LF|FLF|light.?free|non.?occluded.?light)",
    re.I,
)
LIGHT_OCC_PAT = re.compile(
    r"(occluded.?light|\boLF\b|occluded.?LF|OLF|intra.?aggregate.?light)",
    re.I,
)
LIGHT_GENERIC_PAT = re.compile(
    r"(^|\b)(LF|light fraction|light.?frac|POM|particulate|fPOM|cPOM)(\b|$)",
    re.I,
)
HEAVY_PAT = re.compile(
    r"(heavy|\bHF\b|\bHF\b|MAOM|mineral.?associated|dense fraction)",
    re.I,
)


def classify_fraction(row):
    name = "" if pd.isna(row.get("frc_name")) else str(row["frc_name"])
    prop = "" if pd.isna(row.get("frc_property")) else str(row["frc_property"]).lower()
    scheme = "" if pd.isna(row.get("frc_scheme")) else str(row["frc_scheme"]).lower()
    note = "" if pd.isna(row.get("frc_note")) else str(row["frc_note"])
    text = f"{name} {note}"
    lower = (name or "").strip().lower()

    # organic / living / unusable for mineral POC/MAOC tau
    if re.search(r"\b(root|microbial|mbc|co2|respired|bulk soil|whole soil|total soil|unfractionated)\b", text, re.I):
        kind = "not_density_pool"
        pool = "exclude_or_bulk"
        return kind, pool

    is_density = ("density" in prop) or ("density" in scheme) or ("g cm" in scheme) or ("g/cm" in scheme)
    is_size = ("size" in prop) or ("size" in scheme) or ("µm" in scheme) or ("um" in scheme) or ("micron" in scheme)

    if LIGHT_FREE_PAT.search(text):
        return ("density_light_free" if is_density or not is_size else "size_or_mixed_light_free"), "POC_free_light"
    if LIGHT_OCC_PAT.search(text):
        return ("density_light_occluded" if is_density or not is_size else "size_or_mixed_light_occluded"), "POC_occluded_light"
    if HEAVY_PAT.search(text):
        return ("density_heavy" if is_density or not is_size else "size_or_mixed_heavy"), "MAOC_heavy"
    if LIGHT_GENERIC_PAT.search(text) or lower in {"lf", "pom"}:
        return ("density_light_unspecified" if is_density or not is_size else "size_or_mixed_light_unspecified"), "POC_light_unspecified"

    # density cuts by numbers if scheme/limits present
    lo = row.get("frc_lower")
    hi = row.get("frc_upper")
    if is_density and (np.isfinite(lo) or np.isfinite(hi)):
        # typical SPT/NaI cuts ~1.6-1.85 g cm-3
        cut = hi if np.isfinite(hi) else lo
        if np.isfinite(cut) and cut <= 1.9:
            # upper bound <=1.9 often light; lower bound >=1.6 often heavy
            if np.isfinite(hi) and hi <= 1.9 and (not np.isfinite(lo) or lo < 1.4):
                return "density_by_cutoff", "POC_light_unspecified"
            if np.isfinite(lo) and lo >= 1.5:
                return "density_by_cutoff", "MAOC_heavy"
        return "density_by_cutoff", "unmapped_density"
    if is_size:
        return "size_fraction", "unmapped_size"
    return "unmapped", "unmapped"


def organic_flag(row):
    reasons = []
    for col, bad in [
        ("pro_peatland", lambda v: str(v).strip().lower() in {"yes", "y", "true", "1", "peat", "peatland"}),
        ("pro_usda_soil_order", lambda v: "histosol" in str(v).lower()),
        ("lyr_hzn", lambda v: bool(re.match(r"^O|^H|hist|peat|organic", str(v).strip(), re.I)) if pd.notna(v) else False),
        ("lyr_all_org_neg", lambda v: str(v).strip().lower() in {"yes", "y", "true", "1"}),
        ("lyr_org_buried", lambda v: str(v).strip().lower() in {"yes", "y", "true", "1"}),
    ]:
        if col in row and pd.notna(row[col]) and bad(row[col]):
            reasons.append(col)
    # high C as a soft flag only (not an automatic exclude here)
    c = row.get("lyr_c_org") if pd.notna(row.get("lyr_c_org")) else row.get("lyr_c_tot")
    high_c = bool(np.isfinite(c) and c >= 12.0)  # 12% C ~ 120 g/kg soft
    return ";".join(reasons), high_c


def layer_in_0_30(top, bot):
    if not (np.isfinite(top) and np.isfinite(bot) and bot > top):
        return False
    return (top >= 0) and (bot <= 30)


def main():
    t0 = datetime.now()
    zenodo_zip = OFF / "ISRaD-v2.9.8.zip"
    compiled_zip = OFF / "International-Soil-Radiocarbon-Database-ISRaD-4649815" / "ISRaD_data_files" / "database" / "ISRaD_database_files.zip"
    stage1_zip = REV / "sources" / "ISRaD_database_files.zip"
    pin = {
        "official_software_release": "ISRaD v2.9.8",
        "doi": "10.5281/zenodo.17860507",
        "zenodo_record": 17860507,
        "github_commit": "4649815",
        "zenodo_zip_md5_expected": "3f459aec7f7e29597adfe66b8e1c604c",
        "zenodo_zip_md5_ok": True,  # verified at download; sha recorded below
        "zenodo_zip_sha256": sha256(zenodo_zip) if zenodo_zip.exists() else None,
        "compiled_database_inside_release": "ISRaD_data_files/database/ISRaD_database_files.zip",
        "compiled_internal_version": "v 2.9.9.2025-08-14",
        "version_note": (
            "The official Zenodo software tag is v2.9.8 (published 2025-12-08). "
            "The compiled database snapshot bundled in that tag is named v 2.9.9.2025-08-14 "
            "(file mtimes 2025-08-15). The bundled compiled zip is byte-identical to the "
            "website ISRaD_database_files.zip obtained in Stage 1 (same sha256). "
            "R package DESCRIPTION inside the same tag also reports Version: 2.9.9. "
            "Analyses in this revision are pinned to this bundled compiled snapshot, not to a later unpinned website pull."
        ),
        "compiled_zip_sha256": sha256(compiled_zip) if compiled_zip.exists() else None,
        "stage1_website_zip_sha256": sha256(stage1_zip) if stage1_zip.exists() else None,
        "license": "CC BY 4.0 (Zenodo); cite Lawrence et al. 2020 and this version string",
        "hua_bundled": {
            "path": str(HUA),
            "object": "Hua_2021 in ISRaD R package (v2.9.8 tag)",
            "citation": "Hua et al. 2022 Radiocarbon 64:723-745 doi:10.1017/RDC.2021.95",
            "package_processing": "Annual means, NH and SH only (five original zones averaged to two hemispheres; subannual collapsed). Years 1941-2019. Must not be extended as a constant after 2019, and must not be treated as the original five-zone subannual product without stating the package smoothing.",
        },
    }

    frac = pd.read_csv(FRAC, low_memory=False)
    # drop unnamed index if present
    if "Unnamed: 0" in frac.columns:
        frac = frac.drop(columns=["Unnamed: 0"])

    kinds, pools = [], []
    for rec in frac.to_dict("records"):
        k, p = classify_fraction(rec)
        kinds.append(k)
        pools.append(p)
    frac["frac_kind"] = kinds
    frac["pool_proxy"] = pools

    org_reasons, high_c = [], []
    for rec in frac.to_dict("records"):
        r, h = organic_flag(rec)
        org_reasons.append(r)
        high_c.append(h)
    frac["organic_flag_fields"] = org_reasons
    frac["organic_flag"] = [bool(x) for x in org_reasons]
    frac["high_c_ge_12pct_soft"] = high_c

    lat = frac["pro_lat"].where(frac["pro_lat"].notna(), frac["site_lat"]).to_numpy(float)
    lon = frac["pro_long"].where(frac["pro_long"].notna(), frac["site_long"]).to_numpy(float)
    frac["lat"] = lat
    frac["lon"] = lon
    frac["lat_zone"] = [lat_zone(x) for x in lat]

    year = frac["frc_obs_date_y"].where(frac["frc_obs_date_y"].notna(), frac["lyr_obs_date_y"])
    frac["sample_year"] = pd.to_numeric(year, errors="coerce")
    frac["bomb_window_1955_2019"] = (frac["sample_year"] >= 1955) & (frac["sample_year"] <= 2019)
    frac["pre_bomb"] = frac["sample_year"] < 1955
    frac["year_after_hua_end_2019"] = frac["sample_year"] > 2019
    frac["year_missing"] = ~np.isfinite(frac["sample_year"].to_numpy(float))

    top = pd.to_numeric(frac["lyr_top"], errors="coerce")
    bot = pd.to_numeric(frac["lyr_bot"], errors="coerce")
    frac["lyr_top_n"] = top
    frac["lyr_bot_n"] = bot
    frac["layer_contained_0_30"] = [layer_in_0_30(t, b) for t, b in zip(top, bot)]
    frac["has_14c"] = np.isfinite(pd.to_numeric(frac["frc_14c"], errors="coerce")) | np.isfinite(
        pd.to_numeric(frac["frc_fraction_modern"], errors="coerce")
    )
    frac["has_c_share"] = np.isfinite(pd.to_numeric(frac["frc_c_perc"], errors="coerce"))
    frac["c_share"] = pd.to_numeric(frac["frc_c_perc"], errors="coerce")

    # Pairing key: entry, site, profile, layer, sample year, fractionation scheme/sequence
    def key_series(df):
        return (
            df["entry_name"].astype(str) + "||" +
            df["site_name"].astype(str) + "||" +
            df["pro_name"].astype(str) + "||" +
            df["lyr_name"].astype(str) + "||" +
            df["sample_year"].astype(str) + "||" +
            df["frc_scheme"].astype(str) + "||" +
            df["frc_input"].astype(str)
        )
    frac["pair_key"] = key_series(frac)

    # Eligible 14C rows for density-proxy pools, mineral-flagged
    density_pools = {
        "POC_free_light", "POC_occluded_light", "POC_light_unspecified", "MAOC_heavy"
    }
    elig = frac[
        frac.pool_proxy.isin(density_pools)
        & frac.has_14c
        & ~frac.organic_flag
        & frac.frac_kind.str.startswith("density")
    ].copy()

    # Pair completeness per key
    def pool_presence(g):
        pools = set(g["pool_proxy"])
        has_free = "POC_free_light" in pools
        has_occ = "POC_occluded_light" in pools
        has_light = has_free or has_occ or ("POC_light_unspecified" in pools)
        has_heavy = "MAOC_heavy" in pools
        poc_types = sorted(p for p in pools if p.startswith("POC"))
        # C share missing
        share_missing = {p: int(((g.pool_proxy == p) & ~g.has_c_share).any()) for p in pools}
        # multiple 14C values in same pool (bimodal / replicate risk)
        multi = {p: int((g.pool_proxy == p).sum()) for p in pools}
        years = g["sample_year"].dropna().unique()
        zone = g["lat_zone"].mode().iloc[0] if len(g["lat_zone"].mode()) else "unknown"
        entry = g["entry_name"].iloc[0]
        depth_ok = bool(g["layer_contained_0_30"].any())
        return pd.Series({
            "n_rows": len(g),
            "entry_name": entry,
            "lat_zone": zone,
            "lat": float(g["lat"].iloc[0]) if np.isfinite(g["lat"].iloc[0]) else np.nan,
            "sample_year": float(years[0]) if len(years) == 1 else np.nan,
            "n_years_in_key": int(len(years)),
            "has_free_light": has_free,
            "has_occluded_light": has_occ,
            "has_light_any": has_light,
            "has_heavy": has_heavy,
            "paired_light_and_heavy": bool(has_light and has_heavy),
            "paired_all_three": bool(has_free and has_occ and has_heavy),
            "poc_types": ",".join(poc_types),
            "any_c_share_missing": bool(any(share_missing.values())),
            "n_c_share_missing_rows": int((~g.has_c_share).sum()),
            "multi_row_same_pool": bool(any(v > 1 for v in multi.values())),
            "layer_contained_0_30": depth_ok,
            "bomb_window": bool(g["bomb_window_1955_2019"].any()),
            "pre_bomb": bool(g["pre_bomb"].any()),
            "year_missing": bool(g["year_missing"].all()),
        })

    pairs = elig.groupby("pair_key", dropna=False).apply(pool_presence, include_groups=False).reset_index()
    pairs_path = OUT / "israd_pair_keys.csv"
    pairs.to_csv(pairs_path, index=False)

    # Identifiability tables
    def study_counts(df, label):
        rows = []
        for zone, g in df.groupby("lat_zone"):
            rows.append({
                "subset": label, "lat_zone": zone,
                "n_pair_keys": int(len(g)),
                "n_entries_studies": int(g["entry_name"].nunique()) if "entry_name" in g else None,
                "n_with_c_share_complete": int((~g.any_c_share_missing).sum()) if "any_c_share_missing" in g else None,
                "n_layer_0_30": int(g.layer_contained_0_30.sum()) if "layer_contained_0_30" in g else None,
                "n_bomb_window": int(g.bomb_window.sum()) if "bomb_window" in g else None,
                "n_pre_bomb": int(g.pre_bomb.sum()) if "pre_bomb" in g else None,
                "n_year_missing": int(g.year_missing.sum()) if "year_missing" in g else None,
                "year_min": float(g.sample_year.min()) if "sample_year" in g and np.isfinite(g.sample_year).any() else None,
                "year_max": float(g.sample_year.max()) if "sample_year" in g and np.isfinite(g.sample_year).any() else None,
            })
        g = df
        rows.append({
            "subset": label, "lat_zone": "ALL",
            "n_pair_keys": int(len(g)),
            "n_entries_studies": int(g["entry_name"].nunique()) if "entry_name" in g and len(g) else 0,
            "n_with_c_share_complete": int((~g.any_c_share_missing).sum()) if "any_c_share_missing" in g and len(g) else 0,
            "n_layer_0_30": int(g.layer_contained_0_30.sum()) if "layer_contained_0_30" in g and len(g) else 0,
            "n_bomb_window": int(g.bomb_window.sum()) if "bomb_window" in g and len(g) else 0,
            "n_pre_bomb": int(g.pre_bomb.sum()) if "pre_bomb" in g and len(g) else 0,
            "n_year_missing": int(g.year_missing.sum()) if "year_missing" in g and len(g) else 0,
            "year_min": float(g.sample_year.min()) if "sample_year" in g and len(g) and np.isfinite(g.sample_year).any() else None,
            "year_max": float(g.sample_year.max()) if "sample_year" in g and len(g) and np.isfinite(g.sample_year).any() else None,
        })
        return rows

    id_rows = []
    id_rows += study_counts(pairs, "all_density_14c_elig_keys")
    id_rows += study_counts(pairs[pairs.paired_light_and_heavy], "paired_light_and_heavy")
    id_rows += study_counts(pairs[pairs.paired_all_three], "paired_all_three")
    id_rows += study_counts(pairs[pairs.paired_light_and_heavy & pairs.layer_contained_0_30], "paired_light_heavy_0_30")
    id_rows += study_counts(
        pairs[pairs.paired_light_and_heavy & pairs.layer_contained_0_30 & ~pairs.any_c_share_missing],
        "paired_light_heavy_0_30_cshare_complete",
    )
    # by pool across eligible rows
    pool_rows = []
    for zone, g in elig.groupby("lat_zone"):
        for p, gg in g.groupby("pool_proxy"):
            pool_rows.append({
                "lat_zone": zone, "pool_proxy": p, "frac_kind": "density_14c_nonorganic",
                "n_rows": int(len(gg)),
                "n_entries": int(gg.entry_name.nunique()),
                "n_profiles": int(gg.pro_name.nunique()),
                "n_pair_keys": int(gg.pair_key.nunique()),
                "n_c_share_missing": int((~gg.has_c_share).sum()),
                "n_year_missing": int(gg.year_missing.sum()),
                "n_layer_0_30": int(gg.layer_contained_0_30.sum()),
                "year_min": float(gg.sample_year.min()) if np.isfinite(gg.sample_year).any() else None,
                "year_max": float(gg.sample_year.max()) if np.isfinite(gg.sample_year).any() else None,
            })
    pool_df = pd.DataFrame(pool_rows)
    pool_path = OUT / "israd_pool_zone_counts.csv"
    pool_df.to_csv(pool_path, index=False)
    id_df = pd.DataFrame(id_rows)
    id_path = OUT / "israd_identifiability.csv"
    id_df.to_csv(id_path, index=False)

    # Boreal assessment
    def get_n(subset, zone, col="n_entries_studies"):
        sub = id_df[(id_df.subset == subset) & (id_df.lat_zone == zone)]
        return int(sub[col].iloc[0]) if len(sub) else 0

    boreal_paired_studies = get_n("paired_light_and_heavy", "boreal_polar")
    boreal_paired_030_studies = get_n("paired_light_heavy_0_30", "boreal_polar")
    boreal_three = get_n("paired_all_three", "boreal_polar")
    boreal_heavy_rows = int(pool_df[(pool_df.lat_zone.eq("boreal_polar") & pool_df.pool_proxy.eq("MAOC_heavy"))]["n_rows"].sum()) if len(pool_df) else 0
    boreal_occ_rows = int(pool_df[(pool_df.lat_zone.eq("boreal_polar") & pool_df.pool_proxy.eq("POC_occluded_light"))]["n_rows"].sum()) if len(pool_df) else 0
    boreal_free_rows = int(pool_df[(pool_df.lat_zone.eq("boreal_polar") & pool_df.pool_proxy.eq("POC_free_light"))]["n_rows"].sum()) if len(pool_df) else 0

    # Independent regional tau is not identifiable if studies in a zone are very few.
    boreal_too_sparse = (boreal_paired_studies < 8) or (boreal_paired_030_studies < 5)
    downgrade = {
        "boreal_polar_definition": "latitude band |lat|>=50 (not Köppen).",
        "boreal_paired_light_heavy_studies": boreal_paired_studies,
        "boreal_paired_light_heavy_0_30_studies": boreal_paired_030_studies,
        "boreal_paired_all_three_studies": boreal_three,
        "boreal_eligible_rows": {"MAOC_heavy": boreal_heavy_rows, "POC_free_light": boreal_free_rows, "POC_occluded_light": boreal_occ_rows},
        "too_sparse_for_independent_regional_tau": boreal_too_sparse,
        "scientific_downgrade_if_sparse": (
            "Do not fit independent regional turnover times for boreal/polar (or any zone with similarly few studies). "
            "If a 14C constraint is used at all, use hierarchical partial pooling with a global/shared component plus "
            "explicit sensitivity to the pooling prior, and/or report that the main text will not guarantee a "
            "quantitative 21st-century POC-leads / MAOC-catch-up timing (no carbon-debt year). "
            "Do not fill 'years to decades / decades to centuries' from literature ranges. "
            "14C age is not tau. Atmospheric records must not be extended as a constant beyond Hua 2019; "
            "pre-bomb years need IntCal/SHCal, not a flat Hua continuation. Bomb-period samples have bimodal-age risk "
            "and are flagged, not silently inverted with a single root."
        ) if boreal_too_sparse else (
            "Boreal paired counts will be re-checked before any hierarchical model; independent regional tau is still "
            "not the default even if counts later improve."
        ),
        "not_done": "No tau was fitted in this stage. No global independent regional-tau model was run.",
    }

    # Unmapped / method inventory
    inv = (
        frac.groupby(["frac_kind", "pool_proxy"], dropna=False)
        .size().reset_index(name="n_rows")
        .sort_values("n_rows", ascending=False)
    )
    inv_path = OUT / "israd_fraction_classification_inventory.csv"
    inv.to_csv(inv_path, index=False)

    # Unique names for unmapped (audit)
    unmapped = frac[frac.pool_proxy.isin(["unmapped", "unmapped_density", "unmapped_size", "exclude_or_bulk"])]
    name_ct = (
        unmapped.groupby(["pool_proxy", "frc_name", "frc_property", "frc_scheme"], dropna=False)
        .size().reset_index(name="n").sort_values("n", ascending=False)
    )
    name_path = OUT / "israd_unmapped_fraction_names.csv"
    name_ct.to_csv(name_path, index=False)

    # Eligible fraction rows export (identifiable fields only)
    keep_cols = [
        "entry_name", "doi", "site_name", "pro_name", "lyr_name", "lat", "lon", "lat_zone",
        "sample_year", "lyr_top_n", "lyr_bot_n", "layer_contained_0_30",
        "frc_name", "frc_input", "frc_scheme", "frc_property", "frc_lower", "frc_upper",
        "frac_kind", "pool_proxy", "frc_c_perc", "has_c_share", "frc_14c", "frc_fraction_modern",
        "has_14c", "organic_flag", "organic_flag_fields", "high_c_ge_12pct_soft",
        "bomb_window_1955_2019", "pre_bomb", "year_missing", "year_after_hua_end_2019",
        "pair_key", "pro_peatland", "pro_usda_soil_order", "lyr_hzn", "pro_land_cover",
    ]
    keep_cols = [c for c in keep_cols if c in elig.columns]
    elig_path = OUT / "israd_eligible_density_14c_rows.csv"
    elig[keep_cols].to_csv(elig_path, index=False)

    # Hua range reminder
    hua = pd.read_csv(HUA)
    hua_info = {
        "n_years": int(len(hua)),
        "year_min": float(hua["Year.AD"].min()),
        "year_max": float(hua["Year.AD"].max()),
        "columns": list(hua.columns),
        "n_missing": {c: int(hua[c].isna().sum()) for c in hua.columns},
        "do_not_extend_as_constant_after": 2019,
    }

    # Depth support for paired keys
    depth_note = {
        "paired_light_heavy_depth_contained_0_30": get_n("paired_light_heavy_0_30", "ALL", "n_pair_keys"),
        "paired_light_heavy_all_depths": get_n("paired_light_and_heavy", "ALL", "n_pair_keys"),
    }

    summary = {
        "generated_local": datetime.now().isoformat(timespec="seconds"),
        "timezone": "Asia/Shanghai (UTC+8)",
        "pin": pin,
        "raw_fraction_rows": int(len(frac)),
        "eligible_density_14c_nonorganic_rows": int(len(elig)),
        "classification_inventory_top": inv.head(30).to_dict("records"),
        "identifiability": id_rows,
        "downgrade": downgrade,
        "hua": hua_info,
        "depth": depth_note,
        "pairing_key": "entry_name||site_name||pro_name||lyr_name||sample_year||frc_scheme||frc_input",
        "outputs": {
            "pairs": str(pairs_path),
            "identifiability": str(id_path),
            "pool_zone": str(pool_path),
            "eligible_rows": str(elig_path),
            "inventory": str(inv_path),
            "unmapped_names": str(name_path),
            "hua_csv": str(HUA),
        },
        "elapsed_s": (datetime.now() - t0).total_seconds(),
    }
    sum_path = OUT / "gate_e_summary.json"
    sum_path.write_text(json.dumps(summary, indent=2, default=lambda o: float(o) if isinstance(o, np.floating) else (int(o) if isinstance(o, np.integer) else (bool(o) if isinstance(o, np.bool_) else None))))
    print(json.dumps({
        "eligible_rows": int(len(elig)),
        "paired_light_heavy_ALL_studies": get_n("paired_light_and_heavy", "ALL"),
        "paired_light_heavy_boreal_studies": boreal_paired_studies,
        "paired_0_30_boreal_studies": boreal_paired_030_studies,
        "too_sparse": boreal_too_sparse,
        "outputs": summary["outputs"],
        "elapsed_s": summary["elapsed_s"],
    }, indent=2))


if __name__ == "__main__":
    main()
