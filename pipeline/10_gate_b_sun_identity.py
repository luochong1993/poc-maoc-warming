#!/usr/bin/env python3
"""Gate B: Sun original-table identity and high-quality review.

Read-only on legacy xlsx / npy / analysis csv. Writes only under revision_2026-11-25/.
Does not assume MAOC row order. Does not loosen thresholds to preserve 3250 rows.
All numbers come from this script.

High-quality identity (preset, not tuned to n=3250):
  - Environmental factors / POC / SOC / publications are row-aligned by original index
  - 1-1 MAOC assignment under exact DEPTHtop, DEPTHbotton, Thickness, Cβ
  - method agreement required
  - mass-balance relative error <= PRIMARY_REL (1e-3); 1e-6 reported as exact-identity
  - SOC, POC, MAOC finite; SOC > 0; POC >= 0; MAOC > 0
  - C recovery finite
5% recovery and legacy npy assignment are sensitivity / discrepancy only.

Mineral 0-30 analysis flag is separate from identity:
  - operational mineral: SOC <= 120 g/kg
  - interval contained in [0, 30] cm (top>=0, bot<=30, bot>top)
in_model_grid is a prediction-domain filter, not an observation-quality filter.

pH, CS, Bulk.density, Calyactivity1, NPP, AI, MAP, MAT, ET, CEC, etc. in the
Environmental factors sheet are recorded as table covariates, not site-measured.
"""
from __future__ import annotations

import json
import hashlib
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

REV = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25")
XLSX = Path("/workspace/wosis_ideas/poc_maoc_merge/sun2026_data.xlsx")
ASSIGN_NPY = Path("/workspace/wosis_ideas/poc_maoc_merge/sun_maoc_assign.npy")
ALIGNED = Path("/workspace/wosis_ideas/poc_maoc_merge/sun2026_aligned_clean.csv")
MINERAL_LEGACY = Path("/workspace/topic2_POC_MAOC/data/sun_mineral_analysis.csv")
OUT = REV / "observations"
OUT.mkdir(parents=True, exist_ok=True)

# Preset thresholds (documented before counting HQ).
PRIMARY_REL = 1e-3
EXACT_REL = 1e-6
SENSITIVITY_RELS = (1e-6, 1e-4, 1e-3, 1e-2, 5e-2)
SOC_ORG = 120.0  # g/kg operational mineral cutoff (legacy constant; not loosened)
EPS = 1e-12
KEY_COLS = ["DEPTHtop", "DEPTHbotton", "Thickness", "Cβ"]


def jdefault(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o) if np.isfinite(o) else None
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if pd.isna(o):
        return None
    raise TypeError(type(o))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel_err(a, b):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    denom = np.maximum(np.maximum(np.abs(a), np.abs(b)), EPS)
    return np.abs(a - b) / denom


def keys_equal(a_row, b_df):
    mask = np.ones(len(b_df), dtype=bool)
    for c in KEY_COLS:
        av = a_row[c]
        bv = b_df[c].to_numpy()
        if pd.isna(av):
            mask &= pd.isna(bv)
        else:
            mask &= np.isfinite(bv) & np.isclose(bv, av, rtol=0.0, atol=1e-12)
    return mask


def classify_candidates(values: np.ndarray) -> str:
    if len(values) == 0:
        return "none"
    if len(values) == 1:
        return "unique"
    # same-value if all pairwise relative diffs <= EXACT_REL or all nan-equal
    if np.all(np.isfinite(values)):
        if np.all(rel_err(values, values[0]) <= EXACT_REL):
            return "multi_same_value"
        return "multi_different_value"
    return "multi_different_value"


def main():
    t0 = datetime.now()
    env = pd.read_excel(XLSX, sheet_name="Environmental factors")
    poc = pd.read_excel(XLSX, sheet_name="POC")
    maoc = pd.read_excel(XLSX, sheet_name="MAOC")
    soc = pd.read_excel(XLSX, sheet_name="SOC")
    pub = pd.read_excel(XLSX, sheet_name="publications")
    labels = pd.read_excel(XLSX, sheet_name="Label description")
    n = len(env)
    assert len(poc) == len(maoc) == len(soc) == len(pub) == n

    # Row-alignment of Env / POC / SOC / publications (MAOC is not assumed aligned).
    align = {
        "n_raw_rows": int(n),
        "env_NO_equals_row_plus_1": bool(np.array_equal(env["NO"].to_numpy(), np.arange(1, n + 1))),
        "pub_NO_equals_env_NO": bool(np.array_equal(env["NO"].to_numpy(), pub["NO"].to_numpy())),
        "poc_soc_key_equality": {
            c: float(np.mean(np.isclose(poc[c].to_numpy(float), soc[c].to_numpy(float), rtol=0, atol=1e-12)
                             | (pd.isna(poc[c]) & pd.isna(soc[c]))))
            for c in KEY_COLS
        },
    }

    target = soc["SOC"].to_numpy(float) * soc["C recovery"].to_numpy(float) - poc["POC"].to_numpy(float)
    maoc_vals = maoc["MAOC"].to_numpy(float)
    method_p = poc["method"].astype(str).to_numpy()
    method_m = maoc["method"].astype(str).to_numpy()

    # Candidate sets at each tolerance, keys only (no method yet) and keys+method.
    cand_summary = {}
    # Store primary (keys, PRIMARY_REL) candidate lists for assignment.
    primary_cands = [None] * n
    method_cands = [None] * n

    for use_method in (False, True):
        tag = "keys_plus_method" if use_method else "keys_only"
        cand_summary[tag] = {}
        for tol in SENSITIVITY_RELS:
            classes = {"none": 0, "unique": 0, "multi_same_value": 0, "multi_different_value": 0}
            n_cand = []
            method_conflict_in_unique = 0
            for i in range(n):
                mask = keys_equal(poc.iloc[i], maoc)
                if use_method:
                    mask &= (method_m == method_p[i])
                if not np.any(mask):
                    js = np.array([], dtype=int)
                    vals = np.array([])
                else:
                    js = np.flatnonzero(mask)
                    re = rel_err(maoc_vals[js], target[i])
                    js = js[re <= tol]
                    vals = maoc_vals[js]
                cls = classify_candidates(vals)
                classes[cls] += 1
                n_cand.append(int(len(js)))
                if (not use_method) and cls == "unique" and method_m[js[0]] != method_p[i]:
                    method_conflict_in_unique += 1
                if (not use_method) and np.isclose(tol, PRIMARY_REL):
                    primary_cands[i] = js
                if use_method and np.isclose(tol, PRIMARY_REL):
                    method_cands[i] = js
            cand_summary[tag][f"{tol:g}"] = {
                "classes": classes,
                "n_candidates_min": int(min(n_cand) if n_cand else 0),
                "n_candidates_max": int(max(n_cand) if n_cand else 0),
                "n_candidates_median": float(np.median(n_cand) if n_cand else 0),
                "rows_with_gt1": int(sum(x > 1 for x in n_cand)),
                "method_conflict_among_unique_when_method_not_required":
                    (method_conflict_in_unique if not use_method else None),
            }

    # One-to-one assignment under keys + method + PRIMARY_REL.
    # Unique first, then same-value multiples, never auto-resolve different-value multiples.
    assigned = np.full(n, -1, dtype=int)
    identity_class = np.array(["none"] * n, dtype=object)
    used = np.zeros(len(maoc), dtype=bool)
    conflict_flags = np.array([""] * n, dtype=object)

    # Precompute method-primary classes
    meth_cls = []
    for i in range(n):
        js = method_cands[i]
        vals = maoc_vals[js] if len(js) else np.array([])
        meth_cls.append(classify_candidates(vals))
    meth_cls = np.array(meth_cls, dtype=object)

    # Pass 1: unique candidates; detect two POC rows claiming the same MAOC.
    claimed_by = {}
    unique_claim_conflict = 0
    for i in range(n):
        if meth_cls[i] != "unique":
            continue
        j = int(method_cands[i][0])
        if j in claimed_by:
            unique_claim_conflict += 1
            conflict_flags[i] = "unique_but_maoc_already_claimed"
            conflict_flags[claimed_by[j]] = "unique_but_maoc_shared_with_another_poc"
        else:
            claimed_by[j] = i
    for j, i in claimed_by.items():
        if conflict_flags[i] == "":
            assigned[i] = j
            used[j] = True
            identity_class[i] = "unique"

    # Pass 2: same-value multiples — assign an unused candidate with the shared value.
    n_same_assigned = 0
    n_same_blocked = 0
    for i in range(n):
        if assigned[i] >= 0:
            continue
        if meth_cls[i] != "multi_same_value":
            continue
        js = [int(j) for j in method_cands[i] if not used[int(j)]]
        if js:
            assigned[i] = js[0]
            used[js[0]] = True
            identity_class[i] = "multi_same_value"
            n_same_assigned += 1
        else:
            identity_class[i] = "multi_same_value_exhausted"
            conflict_flags[i] = "same_value_multi_but_all_candidates_used"
            n_same_blocked += 1

    # Different-value or none: leave unassigned for HQ.
    for i in range(n):
        if assigned[i] >= 0:
            continue
        if meth_cls[i] == "multi_different_value":
            identity_class[i] = "multi_different_value"
            conflict_flags[i] = "different_value_multi_not_resolved"
        elif meth_cls[i] == "none":
            # maybe keys-only had candidates but method disagreed
            js_keys = primary_cands[i]
            if js_keys is not None and len(js_keys):
                kcls = classify_candidates(maoc_vals[js_keys])
                if np.any(method_m[js_keys] != method_p[i]):
                    identity_class[i] = "method_conflict_no_method_agreeing_candidate"
                    conflict_flags[i] = "method_conflict"
                else:
                    identity_class[i] = "none" if kcls == "none" else kcls
            else:
                identity_class[i] = "none"

    # Mass-balance residuals on assigned rows.
    maoc_hat = target
    maoc_assigned = np.full(n, np.nan)
    method_assigned = np.array([None] * n, dtype=object)
    ok_asg = assigned >= 0
    maoc_assigned[ok_asg] = maoc_vals[assigned[ok_asg]]
    method_assigned[ok_asg] = method_m[assigned[ok_asg]]
    rec_rel = rel_err(maoc_assigned, maoc_hat)
    crec_pub = soc["C recovery"].to_numpy(float)
    crec_emp = (poc["POC"].to_numpy(float) + maoc_assigned) / np.maximum(soc["SOC"].to_numpy(float), EPS)
    crec_rel = rel_err(crec_emp, crec_pub)
    method_agree = np.array([
        (method_assigned[i] == method_p[i]) if ok_asg[i] else False for i in range(n)
    ])

    # Stock identities on original row-aligned sheets (POC/SOC vs Env BD).
    bd = env["Bulk.density"].to_numpy(float)
    thick = poc["Thickness"].to_numpy(float)
    pocstock_hat = poc["POC"].to_numpy(float) * bd * thick / 100.0
    socstock_hat = soc["SOC"].to_numpy(float) * bd * thick / 100.0
    # MAOC stock identity only where assigned (MAOC row's thickness should equal POC thickness by key).
    maocstock_hat = np.full(n, np.nan)
    maocstock_pub = np.full(n, np.nan)
    if ok_asg.any():
        maocstock_hat[ok_asg] = maoc_assigned[ok_asg] * bd[ok_asg] * thick[ok_asg] / 100.0
        maocstock_pub[ok_asg] = maoc["MAOCstock"].to_numpy(float)[assigned[ok_asg]]

    # Legacy npy discrepancy (audit only).
    legacy = np.load(ASSIGN_NPY)
    legacy_ok = legacy >= 0
    agree_legacy = ok_asg & legacy_ok & (assigned == legacy)
    # method conflicts in legacy assignment
    legacy_method_conflict = []
    if legacy_ok.any():
        for i in np.flatnonzero(legacy_ok):
            j = int(legacy[i])
            if method_m[j] != method_p[i]:
                legacy_method_conflict.append({
                    "poc_row": int(i),
                    "legacy_maoc_row": j,
                    "poc_method": method_p[i],
                    "maoc_method": method_m[j],
                    "this_assigned": int(assigned[i]),
                    "relerr_legacy": float(rel_err(maoc_vals[j], target[i])),
                })

    # Depth / land use / mineral flags.
    top = poc["DEPTHtop"].to_numpy(float)
    bot = poc["DEPTHbotton"].to_numpy(float)
    mid = (top + bot) / 2.0
    depth_in_0_30 = np.isfinite(top) & np.isfinite(bot) & (top >= 0) & (bot <= 30) & (bot > top)
    depth_intersects_0_30 = np.isfinite(top) & np.isfinite(bot) & (top < 30) & (bot > 0) & (bot > top)
    depth_extends_below_30 = np.isfinite(bot) & (bot > 30)
    soc_v = soc["SOC"].to_numpy(float)
    poc_v = poc["POC"].to_numpy(float)
    mineral = np.isfinite(soc_v) & (soc_v <= SOC_ORG)
    organic = np.isfinite(soc_v) & (soc_v > SOC_ORG)
    finite_targets = np.isfinite(soc_v) & np.isfinite(poc_v) & np.isfinite(maoc_assigned) & np.isfinite(crec_pub)
    positive = (soc_v > 0) & (poc_v >= 0) & (maoc_assigned > 0)
    rec_ok = ok_asg & np.isfinite(rec_rel) & (rec_rel <= PRIMARY_REL)
    exact_ok = ok_asg & np.isfinite(rec_rel) & (rec_rel <= EXACT_REL)

    hq_identity = (
        ok_asg & method_agree & rec_ok & finite_targets & positive
        & np.isin(identity_class, ["unique", "multi_same_value"])
    )
    hq_mineral_0_30 = hq_identity & mineral & depth_in_0_30

    # Domain filter (not quality): 0.5° grid 90N-60S used by legacy models.
    # Computed independently here from lat; clim completeness left to Gate C.
    lat = env["Latitude"].to_numpy(float)
    lon = env["Longitude"].to_numpy(float)
    in_latlon_domain = np.isfinite(lat) & np.isfinite(lon) & (lat >= -60) & (lat <= 90) & (lon >= -180) & (lon <= 180)

    # Compare with legacy mineral analysis / aligned clean without treating them as truth.
    legacy_min = pd.read_csv(MINERAL_LEGACY, usecols=lambda c: c in {
        "NO", "Latitude", "Longitude", "SOC", "POC", "MAOC", "depth_top", "depth_bot",
        "organic_soc120", "in_model_grid", "site_id"
    })
    aligned = pd.read_csv(ALIGNED, usecols=lambda c: c in {
        "NO", "Latitude", "Longitude", "SOC", "POC", "MAOC", "maoc_align_relerr"
    })

    # site / study identifiers from original table.
    site_id = pd.Series(lat).map(lambda x: f"{x:.6f}") + "_" + pd.Series(lon).map(lambda x: f"{x:.6f}")
    veg = env["Vegetation"].astype("string")
    pub_name = pub["Publication"].astype("string")

    # Covariate provenance: these columns are in the Environmental factors sheet;
    # labels do not state they were measured at the sampling site.
    env_covariate_cols = [c for c in env.columns if c not in {"NO", "Latitude", "Longitude", "Vegetation"}]
    labeled = set(labels["Variables"].astype(str))
    covariate_note = {
        "policy": "Do not call pH, CS, Bulk.density, Calyactivity1 (HM/LM), NPP, AI, MAP, MAT, ET, CEC, LAI, TP, N_deposition, TSeasonality, PSeasonality or Elevation 'site-measured'. They are Environmental-factors table covariates; site measurement is not certified here.",
        "environmental_factor_columns": env_covariate_cols,
        "present_in_label_description": sorted(c for c in env_covariate_cols if c in labeled),
        "absent_from_label_description": sorted(c for c in env_covariate_cols if c not in labeled),
        "measured_fraction_targets": ["POC", "MAOC", "SOC", "Thickness", "DEPTHtop", "DEPTHbotton", "method", "C recovery"],
        "matching_key_Cbeta_label": "relative reduction rate of carbon (Cβ); used as a table key, not independently re-derived.",
    }

    # Observation identity table.
    obs = pd.DataFrame({
        "observation_id": [f"sun_xlsx_row_{i:04d}" for i in range(n)],
        "source_xlsx": str(XLSX),
        "env_poc_soc_pub_row": np.arange(n),
        "NO": env["NO"].to_numpy(),
        "publication": pub_name,
        "latitude": lat,
        "longitude": lon,
        "site_id": site_id,
        "vegetation": veg,
        "depth_top_cm": top,
        "depth_bot_cm": bot,
        "thickness_cm": thick,
        "depth_mid_cm": mid,
        "Cbeta": poc["Cβ"].to_numpy(float),
        "POC_g_kg": poc_v,
        "SOC_g_kg": soc_v,
        "C_recovery_published": crec_pub,
        "POC_method": method_p,
        "MAOC_g_kg": maoc_assigned,
        "MAOC_hat_g_kg": maoc_hat,
        "maoc_massbalance_relerr": rec_rel,
        "C_recovery_empirical_assigned": crec_emp,
        "C_recovery_relerr": crec_rel,
        "maoc_src_row": assigned,
        "maoc_method_assigned": method_assigned,
        "method_agree": method_agree,
        "identity_class": identity_class,
        "conflict_flag": conflict_flags,
        "legacy_maoc_src_row": legacy,
        "agrees_with_legacy_assign": agree_legacy,
        "hq_identity": hq_identity,
        "hq_identity_exact_1e-6": hq_identity & exact_ok,
        "mineral_soc_le_120": mineral,
        "organic_soc_gt_120": organic,
        "depth_contained_0_30": depth_in_0_30,
        "depth_intersects_0_30": depth_intersects_0_30,
        "depth_extends_below_30": depth_extends_below_30,
        "hq_mineral_0_30": hq_mineral_0_30,
        "in_latlon_domain_90N_60S": in_latlon_domain,
        "POCstock_published": poc["POCstock"].to_numpy(float),
        "POCstock_hat_POC_x_BD_x_Thick_over_100": pocstock_hat,
        "POCstock_relerr": rel_err(poc["POCstock"].to_numpy(float), pocstock_hat),
        "SOCstock_published": soc["SOCstock"].to_numpy(float),
        "SOCstock_hat_SOC_x_BD_x_Thick_over_100": socstock_hat,
        "SOCstock_relerr": rel_err(soc["SOCstock"].to_numpy(float), socstock_hat),
        "MAOCstock_published_assigned": maocstock_pub,
        "MAOCstock_hat_assigned": maocstock_hat,
        "MAOCstock_relerr": rel_err(maocstock_pub, maocstock_hat),
        "Bulk_density_table_covariate": bd,
        "CS_table_covariate": env["CS"].to_numpy(float),
        "pH_table_covariate": env["pH"].to_numpy(float),
        "Calyactivity1_table_covariate": env["Calyactivity1"].astype("string"),
        "NPP_table_covariate": env["NPP"].to_numpy(float),
        "AI_table_covariate": env["AI"].to_numpy(float),
        "MAT_table_covariate": env["MAT"].to_numpy(float),
        "MAP_table_covariate": env["MAP"].to_numpy(float),
        "ET_table_covariate": env["ET"].to_numpy(float),
        "covariate_pH_CS_BD_HM_not_site_measured": True,
    })
    # fPOC definitions
    obs["fPOC_published_100_POC_over_SOC"] = poc["fPOC"].to_numpy(float)
    obs["fPOC_pm_POC_over_POC_plus_MAOC"] = np.where(
        ok_asg & np.isfinite(poc_v) & np.isfinite(maoc_assigned) & ((poc_v + maoc_assigned) > 0),
        poc_v / (poc_v + maoc_assigned),
        np.nan,
    )

    obs_path = OUT / "sun_observation_identity.csv"
    obs.to_csv(obs_path, index=False)

    hq = obs[obs["hq_mineral_0_30"]].copy()
    hq_path = OUT / "sun_high_quality_mineral_0_30.csv"
    hq.to_csv(hq_path, index=False)

    # Exclusion flow (sequential, documented). Also report non-sequential flag counts.
    flow = []
    remain = np.ones(n, dtype=bool)
    steps = [
        ("raw_xlsx_rows", remain.copy()),
        ("env_poc_soc_pub_row_aligned", remain.copy()),  # alignment is a property of the tables; all rows kept
        ("one_to_one_assigned_keys_method_primary_rel", ok_asg),
        ("identity_unique_or_same_value_multi", np.isin(identity_class, ["unique", "multi_same_value"]) & ok_asg),
        ("method_agree", method_agree),
        ("massbalance_relerr_le_1e-3", rec_ok),
        ("finite_SOC_POC_MAOC_Crecovery", finite_targets & ok_asg),
        ("SOC_gt_0_POC_ge_0_MAOC_gt_0", positive & ok_asg),
        ("hq_identity", hq_identity),
        ("mineral_SOC_le_120_g_kg", hq_identity & mineral),
        ("depth_interval_contained_in_0_30_cm", hq_mineral_0_30),
    ]
    # recompute sequential remain
    seq_masks = {
        "raw_xlsx_rows": np.ones(n, dtype=bool),
        "env_poc_soc_pub_row_aligned": np.ones(n, dtype=bool),
        "one_to_one_assigned_keys_method_primary_rel": ok_asg,
        "identity_unique_or_same_value_multi": np.isin(identity_class, ["unique", "multi_same_value"]) & ok_asg,
        "method_agree": method_agree & np.isin(identity_class, ["unique", "multi_same_value"]) & ok_asg,
        "massbalance_relerr_le_1e-3": rec_ok & method_agree & np.isin(identity_class, ["unique", "multi_same_value"]),
        "finite_SOC_POC_MAOC_Crecovery": rec_ok & method_agree & np.isin(identity_class, ["unique", "multi_same_value"]) & finite_targets,
        "SOC_gt_0_POC_ge_0_MAOC_gt_0": hq_identity,  # includes the above
        "hq_identity": hq_identity,
        "mineral_SOC_le_120_g_kg": hq_identity & mineral,
        "depth_interval_contained_in_0_30_cm": hq_mineral_0_30,
    }
    prev = n
    flow_rows = []
    for name, mask in seq_masks.items():
        kept = int(mask.sum())
        flow_rows.append({
            "step": name,
            "n_remaining": kept,
            "n_excluded_this_step": int(prev - kept),
            "n_sites_remaining": int(site_id[mask].nunique()),
            "n_publications_remaining": int(pub_name[mask].nunique()),
        })
        prev = kept
    flow_df = pd.DataFrame(flow_rows)
    flow_path = OUT / "exclusion_flow.csv"
    flow_df.to_csv(flow_path, index=False)

    # Depth and land-use support on HQ mineral 0-30.
    def depth_bin(mid_v, top_v, bot_v):
        # Support bins by interval mid; also report interval labels.
        out = np.array(["other"] * len(mid_v), dtype=object)
        out[(mid_v >= 0) & (mid_v < 5)] = "mid_0_5"
        out[(mid_v >= 5) & (mid_v < 15)] = "mid_5_15"
        out[(mid_v >= 15) & (mid_v <= 30)] = "mid_15_30"
        return out

    def support_table(df):
        d = df.copy()
        d["depth_bin_mid"] = depth_bin(d["depth_mid_cm"].to_numpy(), d["depth_top_cm"].to_numpy(), d["depth_bot_cm"].to_numpy())
        rows = []
        for keys, g in d.groupby(["depth_bin_mid", "vegetation"], dropna=False):
            rows.append({
                "depth_bin_mid": keys[0],
                "vegetation": keys[1],
                "n_rows": int(len(g)),
                "n_sites": int(g["site_id"].nunique()),
                "n_publications": int(g["publication"].nunique()),
                "depth_mid_min": float(g["depth_mid_cm"].min()),
                "depth_mid_max": float(g["depth_mid_cm"].max()),
                "n_exact_0_5_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 5)).sum()),
                "n_exact_0_10_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 10)).sum()),
                "n_exact_0_15_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 15)).sum()),
                "n_exact_0_20_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 20)).sum()),
                "n_exact_0_30_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 30)).sum()),
                "n_exact_5_15_interval": int(((g.depth_top_cm == 5) & (g.depth_bot_cm == 15)).sum()),
                "n_exact_15_30_interval": int(((g.depth_top_cm == 15) & (g.depth_bot_cm == 30)).sum()),
            })
        # margins
        for b, g in d.groupby("depth_bin_mid"):
            rows.append({
                "depth_bin_mid": b, "vegetation": "ALL",
                "n_rows": int(len(g)), "n_sites": int(g.site_id.nunique()),
                "n_publications": int(g.publication.nunique()),
                "depth_mid_min": float(g.depth_mid_cm.min()), "depth_mid_max": float(g.depth_mid_cm.max()),
                "n_exact_0_5_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 5)).sum()),
                "n_exact_0_10_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 10)).sum()),
                "n_exact_0_15_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 15)).sum()),
                "n_exact_0_20_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 20)).sum()),
                "n_exact_0_30_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 30)).sum()),
                "n_exact_5_15_interval": int(((g.depth_top_cm == 5) & (g.depth_bot_cm == 15)).sum()),
                "n_exact_15_30_interval": int(((g.depth_top_cm == 15) & (g.depth_bot_cm == 30)).sum()),
            })
        for v, g in d.groupby("vegetation", dropna=False):
            rows.append({
                "depth_bin_mid": "ALL", "vegetation": v,
                "n_rows": int(len(g)), "n_sites": int(g.site_id.nunique()),
                "n_publications": int(g.publication.nunique()),
                "depth_mid_min": float(g.depth_mid_cm.min()), "depth_mid_max": float(g.depth_mid_cm.max()),
                "n_exact_0_5_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 5)).sum()),
                "n_exact_0_10_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 10)).sum()),
                "n_exact_0_15_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 15)).sum()),
                "n_exact_0_20_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 20)).sum()),
                "n_exact_0_30_interval": int(((g.depth_top_cm == 0) & (g.depth_bot_cm == 30)).sum()),
                "n_exact_5_15_interval": int(((g.depth_top_cm == 5) & (g.depth_bot_cm == 15)).sum()),
                "n_exact_15_30_interval": int(((g.depth_top_cm == 15) & (g.depth_bot_cm == 30)).sum()),
            })
        rows.append({
            "depth_bin_mid": "ALL", "vegetation": "ALL",
            "n_rows": int(len(d)), "n_sites": int(d.site_id.nunique()),
            "n_publications": int(d.publication.nunique()),
            "depth_mid_min": float(d.depth_mid_cm.min()), "depth_mid_max": float(d.depth_mid_cm.max()),
            "n_exact_0_5_interval": int(((d.depth_top_cm == 0) & (d.depth_bot_cm == 5)).sum()),
            "n_exact_0_10_interval": int(((d.depth_top_cm == 0) & (d.depth_bot_cm == 10)).sum()),
            "n_exact_0_15_interval": int(((d.depth_top_cm == 0) & (d.depth_bot_cm == 15)).sum()),
            "n_exact_0_20_interval": int(((d.depth_top_cm == 0) & (d.depth_bot_cm == 20)).sum()),
            "n_exact_0_30_interval": int(((d.depth_top_cm == 0) & (d.depth_bot_cm == 30)).sum()),
            "n_exact_5_15_interval": int(((d.depth_top_cm == 5) & (d.depth_bot_cm == 15)).sum()),
            "n_exact_15_30_interval": int(((d.depth_top_cm == 15) & (d.depth_bot_cm == 30)).sum()),
        })
        return pd.DataFrame(rows)

    support = support_table(hq)
    support_path = OUT / "depth_landuse_support_hq_mineral_0_30.csv"
    support.to_csv(support_path, index=False)

    # Method inventory (POC table; HQ subset).
    method_counts = pd.DataFrame({
        "scope": ["raw"] * poc["method"].nunique(dropna=False) + ["hq_mineral_0_30"] * hq["POC_method"].nunique(),
    })
    raw_m = poc["method"].value_counts(dropna=False).rename("n").reset_index().rename(columns={"method": "method"})
    raw_m.insert(0, "scope", "raw")
    hq_m = hq["POC_method"].value_counts(dropna=False).rename("n").reset_index().rename(columns={"POC_method": "method"})
    hq_m.insert(0, "scope", "hq_mineral_0_30")
    methods_path = OUT / "method_counts.csv"
    pd.concat([raw_m, hq_m], ignore_index=True).to_csv(methods_path, index=False)

    # Residual diagnostics for C recovery / mass balance.
    def resid_stats(mask, name):
        r = rec_rel[mask]
        c = crec_rel[mask]
        r = r[np.isfinite(r)]
        c = c[np.isfinite(c)]
        return {
            "subset": name,
            "n": int(mask.sum()),
            "massbalance_relerr_max": float(r.max()) if len(r) else None,
            "massbalance_relerr_median": float(np.median(r)) if len(r) else None,
            "massbalance_relerr_p95": float(np.quantile(r, 0.95)) if len(r) else None,
            "massbalance_n_gt_1e-6": int((r > 1e-6).sum()) if len(r) else 0,
            "massbalance_n_gt_1e-3": int((r > 1e-3).sum()) if len(r) else 0,
            "massbalance_n_gt_1e-2": int((r > 1e-2).sum()) if len(r) else 0,
            "massbalance_n_gt_5e-2": int((r > 5e-2).sum()) if len(r) else 0,
            "Crec_relerr_max": float(c.max()) if len(c) else None,
            "Crec_relerr_median": float(np.median(c)) if len(c) else None,
            "C_recovery_pub_min": float(np.nanmin(crec_pub[mask])) if mask.any() else None,
            "C_recovery_pub_max": float(np.nanmax(crec_pub[mask])) if mask.any() else None,
            "C_recovery_pub_median": float(np.nanmedian(crec_pub[mask])) if mask.any() else None,
        }

    # Stock check rates
    stock_poc_ok = float(np.mean(rel_err(poc["POCstock"].to_numpy(float), pocstock_hat) <= 1e-6))
    stock_soc_ok = float(np.mean(rel_err(soc["SOCstock"].to_numpy(float), socstock_hat) <= 1e-6))
    stock_maoc_ok = float(np.mean(rel_err(maocstock_pub[ok_asg], maocstock_hat[ok_asg]) <= 1e-6)) if ok_asg.any() else None

    # Rows that would be kept by a loosened 5% + MAOC>0 rule (legacy-like), for contrast only.
    loose5 = np.zeros(n, dtype=bool)
    # Use legacy assignment if present, else our assignment
    for i in range(n):
        j = int(legacy[i]) if legacy[i] >= 0 else -1
        if j < 0:
            continue
        if maoc_vals[j] > 0 and rel_err(maoc_vals[j], target[i]) <= 0.05:
            loose5[i] = True

    identity_counts = {str(k): int(v) for k, v in pd.Series(identity_class).value_counts().items()}

    summary = {
        "generated_local": datetime.now().isoformat(timespec="seconds"),
        "timezone": "Asia/Shanghai (UTC+8)",
        "sources": {
            "xlsx": str(XLSX),
            "xlsx_sha256": sha256(XLSX),
            "legacy_assign_npy": str(ASSIGN_NPY),
            "legacy_aligned_csv_rows": int(len(aligned)),
            "legacy_mineral_analysis_rows": int(len(legacy_min)),
        },
        "preset_thresholds": {
            "PRIMARY_REL": PRIMARY_REL,
            "EXACT_REL": EXACT_REL,
            "SOC_ORG_g_kg": SOC_ORG,
            "depth_rule": "interval contained in [0, 30] cm (top>=0, bot<=30, bot>top)",
            "not_tuned_to_preserve_3250": True,
        },
        "row_alignment": align,
        "candidate_sensitivity": cand_summary,
        "assignment": {
            "n_assigned": int(ok_asg.sum()),
            "n_unassigned": int((~ok_asg).sum()),
            "identity_class_counts": identity_counts,
            "unique_maoc_indices_used": int(len(set(assigned[ok_asg].tolist()))),
            "unique_claim_conflicts": int(unique_claim_conflict),
            "same_value_multi_assigned": int(n_same_assigned),
            "same_value_multi_exhausted": int(n_same_blocked),
            "method_conflicts_unassigned": int((identity_class == "method_conflict_no_method_agreeing_candidate").sum()),
            "legacy_assigned": int(legacy_ok.sum()),
            "this_equals_legacy_where_both_assigned": int(agree_legacy.sum()),
            "this_assigned_legacy_not": int((ok_asg & ~legacy_ok).sum()),
            "legacy_assigned_this_not": int((legacy_ok & ~ok_asg).sum()),
            "both_assigned_but_different_row": int((ok_asg & legacy_ok & (assigned != legacy)).sum()),
            "legacy_method_conflicts": legacy_method_conflict,
            "legacy_method_conflict_n": len(legacy_method_conflict),
        },
        "mass_balance_and_C_recovery": {
            "assigned": resid_stats(ok_asg, "assigned"),
            "hq_identity": resid_stats(hq_identity, "hq_identity"),
            "hq_mineral_0_30": resid_stats(hq_mineral_0_30, "hq_mineral_0_30"),
            "interpretation_note": (
                "When pairing is unique and residuals are at/under machine/rounding tolerance, "
                "error is consistent with rounding rather than a wrong match. Residuals that appear "
                "only under loosened 1–5% tolerances, or in different-value multi-candidate sets, "
                "are not treated as certified identity."
            ),
            "stock_identity_relerr_le_1e-6_rate": {
                "POCstock_vs_POC_x_BDtable_x_Thickness_over_100": stock_poc_ok,
                "SOCstock_vs_SOC_x_BDtable_x_Thickness_over_100": stock_soc_ok,
                "MAOCstock_assigned_vs_MAOC_x_BDtable_x_Thickness_over_100": stock_maoc_ok,
                "BD_used": "Environmental-factors Bulk.density (table covariate, not certified site-measured).",
            },
        },
        "quality_counts": {
            "raw": n,
            "hq_identity": int(hq_identity.sum()),
            "hq_identity_exact_1e-6": int((hq_identity & exact_ok).sum()),
            "hq_mineral_0_30": int(hq_mineral_0_30.sum()),
            "hq_mineral_0_30_sites": int(site_id[hq_mineral_0_30].nunique()),
            "hq_mineral_0_30_publications": int(pub_name[hq_mineral_0_30].nunique()),
            "hq_mineral_0_30_in_latlon_domain": int((hq_mineral_0_30 & in_latlon_domain).sum()),
            "organic_among_hq_identity": int((hq_identity & organic).sum()),
            "depth_not_contained_0_30_among_hq_identity": int((hq_identity & ~depth_in_0_30).sum()),
            "legacy_aligned_clean_rows": int(len(aligned)),
            "legacy_mineral_analysis_rows": int(len(legacy_min)),
            "legacy_like_5pct_MAOC_gt0_on_legacy_assign": int(loose5.sum()),
            "note": "3250 is the legacy mineral-and-in-grid analysis count, not a re-certified high-quality target. Thresholds were not loosened to match it.",
        },
        "covariate_provenance": covariate_note,
        "outputs": {
            "observation_identity": str(obs_path),
            "high_quality_mineral_0_30": str(hq_path),
            "exclusion_flow": str(flow_path),
            "depth_landuse_support": str(support_path),
            "method_counts": str(methods_path),
        },
        "exclusion_flow": flow_rows,
        "depth_mid_support_hq_mineral_0_30": support[support.vegetation.eq("ALL") & support.depth_bin_mid.ne("ALL")].to_dict("records"),
        "elapsed_s": (datetime.now() - t0).total_seconds(),
    }
    sum_path = OUT / "gate_b_summary.json"
    sum_path.write_text(json.dumps(summary, indent=2, default=jdefault))
    print(json.dumps({
        "hq_identity": int(hq_identity.sum()),
        "hq_mineral_0_30": int(hq_mineral_0_30.sum()),
        "sites": int(site_id[hq_mineral_0_30].nunique()),
        "publications": int(pub_name[hq_mineral_0_30].nunique()),
        "assigned": int(ok_asg.sum()),
        "identity_class": identity_counts,
        "legacy_method_conflicts": len(legacy_method_conflict),
        "agree_legacy": int(agree_legacy.sum()),
        "summary": str(sum_path),
        "obs": str(obs_path),
        "hq": str(hq_path),
        "elapsed_s": summary["elapsed_s"],
    }, indent=2, default=jdefault))


if __name__ == "__main__":
    main()
