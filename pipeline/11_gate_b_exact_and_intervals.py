#!/usr/bin/env python3
"""Addendum to Gate B: exact 1e-6 identity set and interval-class support.

Does not change the preset PRIMARY_REL=1e-3 high-quality definition.
Writes additional tables so both sets are script-derived and comparable.
"""
from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd

# Reuse functions by importing the parent script
import sys
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
from importlib.machinery import SourceFileLoader
gb = SourceFileLoader("gateb", "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/10_gate_b_sun_identity.py").load_module()

OUT = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25/observations")
EXACT = gb.EXACT_REL
SOC_ORG = gb.SOC_ORG


def interval_class(top, bot):
    if not (np.isfinite(top) and np.isfinite(bot) and bot > top and top >= 0):
        return "invalid_or_unknown"
    # exact common intervals first
    pair = (round(float(top), 6), round(float(bot), 6))
    named = {
        (0, 5): "int_0_5",
        (0, 10): "int_0_10",
        (0, 15): "int_0_15",
        (0, 20): "int_0_20",
        (0, 30): "int_0_30_bulk",
        (5, 15): "int_5_15",
        (15, 30): "int_15_30",
        (10, 20): "int_10_20",
        (10, 30): "int_10_30",
        (20, 30): "int_20_30",
        (5, 10): "int_5_10",
        (5, 30): "int_5_30",
    }
    if pair in named:
        return named[pair]
    if bot <= 5:
        return "other_contained_0_5"
    if top >= 15 and bot <= 30:
        return "other_contained_15_30"
    if top >= 5 and bot <= 15:
        return "other_contained_5_15"
    if bot <= 30:
        return "other_contained_0_30"
    return "extends_below_30"


def assign_at_tol(poc, maoc, target, method_p, method_m, maoc_vals, tol):
    n = len(poc)
    cands = []
    cls = []
    for i in range(n):
        mask = gb.keys_equal(poc.iloc[i], maoc) & (method_m == method_p[i])
        js = np.flatnonzero(mask)
        if len(js):
            js = js[gb.rel_err(maoc_vals[js], target[i]) <= tol]
        vals = maoc_vals[js] if len(js) else np.array([])
        cands.append(js)
        cls.append(gb.classify_candidates(vals))
    assigned = np.full(n, -1, dtype=int)
    used = np.zeros(len(maoc), dtype=bool)
    identity_class = np.array(["none"] * n, dtype=object)
    claimed = {}
    n_conflict = 0
    flags = np.array([""] * n, dtype=object)
    for i in range(n):
        if cls[i] != "unique":
            continue
        j = int(cands[i][0])
        if j in claimed:
            n_conflict += 1
            flags[i] = "unique_but_maoc_already_claimed"
            flags[claimed[j]] = "unique_but_maoc_shared_with_another_poc"
        else:
            claimed[j] = i
    for j, i in claimed.items():
        if flags[i] == "":
            assigned[i] = j
            used[j] = True
            identity_class[i] = "unique"
    n_same = 0
    for i in range(n):
        if assigned[i] >= 0:
            continue
        if cls[i] != "multi_same_value":
            continue
        js = [int(j) for j in cands[i] if not used[int(j)]]
        if js:
            assigned[i] = js[0]
            used[js[0]] = True
            identity_class[i] = "multi_same_value"
            n_same += 1
        else:
            identity_class[i] = "multi_same_value_exhausted"
    for i in range(n):
        if assigned[i] < 0 and cls[i] == "multi_different_value":
            identity_class[i] = "multi_different_value"
        elif assigned[i] < 0 and cls[i] == "none":
            identity_class[i] = "none"
    return assigned, identity_class, {"unique_claim_conflicts": n_conflict, "same_value_assigned": n_same,
                                      "class_raw": {str(k): int(v) for k, v in pd.Series(cls).value_counts().items()}}


def main():
    env = pd.read_excel(gb.XLSX, sheet_name="Environmental factors")
    poc = pd.read_excel(gb.XLSX, sheet_name="POC")
    maoc = pd.read_excel(gb.XLSX, sheet_name="MAOC")
    soc = pd.read_excel(gb.XLSX, sheet_name="SOC")
    pub = pd.read_excel(gb.XLSX, sheet_name="publications")
    n = len(env)
    target = soc["SOC"].to_numpy(float) * soc["C recovery"].to_numpy(float) - poc["POC"].to_numpy(float)
    maoc_vals = maoc["MAOC"].to_numpy(float)
    method_p = poc["method"].astype(str).to_numpy()
    method_m = maoc["method"].astype(str).to_numpy()
    assigned, iclass, meta = assign_at_tol(poc, maoc, target, method_p, method_m, maoc_vals, EXACT)

    obs = pd.read_csv(OUT / "sun_observation_identity.csv")
    assert len(obs) == n
    obs["interval_class"] = [interval_class(t, b) for t, b in zip(obs.depth_top_cm, obs.depth_bot_cm)]
    obs["exact_1e-6_maoc_src_row"] = assigned
    obs["exact_1e-6_identity_class"] = iclass
    ok = assigned >= 0
    maoc_a = np.full(n, np.nan)
    maoc_a[ok] = maoc_vals[assigned[ok]]
    rec = gb.rel_err(maoc_a, target)
    method_agree = np.array([(method_m[assigned[i]] == method_p[i]) if ok[i] else False for i in range(n)])
    soc_v = soc["SOC"].to_numpy(float)
    poc_v = poc["POC"].to_numpy(float)
    finite = np.isfinite(soc_v) & np.isfinite(poc_v) & np.isfinite(maoc_a) & np.isfinite(soc["C recovery"].to_numpy(float))
    positive = (soc_v > 0) & (poc_v >= 0) & (maoc_a > 0)
    exact_hq = ok & method_agree & (rec <= EXACT) & finite & positive & np.isin(iclass, ["unique", "multi_same_value"])
    mineral = soc_v <= SOC_ORG
    depth_ok = obs["depth_contained_0_30"].to_numpy()
    exact_min = exact_hq & mineral & depth_ok
    obs["hq_identity_assigned_at_1e-6"] = exact_hq
    obs["hq_mineral_0_30_assigned_at_1e-6"] = exact_min
    obs.to_csv(OUT / "sun_observation_identity.csv", index=False)

    exact_tab = obs[exact_min].copy()
    exact_path = OUT / "sun_high_quality_mineral_0_30_assigned_at_1e-6.csv"
    exact_tab.to_csv(exact_path, index=False)

    # interval support for both sets
    def iv_support(df, label):
        rows = []
        for c, g in df.groupby("interval_class"):
            rows.append({
                "set": label, "interval_class": c,
                "n_rows": int(len(g)), "n_sites": int(g.site_id.nunique()),
                "n_publications": int(g.publication.nunique()),
            })
        rows.append({"set": label, "interval_class": "ALL", "n_rows": int(len(df)),
                     "n_sites": int(df.site_id.nunique()), "n_publications": int(df.publication.nunique())})
        # vegetation x whether truly deep 15-30 vs 0-30 bulk
        deepish = df.interval_class.isin(["int_15_30", "other_contained_15_30", "int_20_30"])
        bulk030 = df.interval_class.eq("int_0_30_bulk")
        rows.append({"set": label, "interval_class": "TRUE_DEEP_15_30_LIKE",
                     "n_rows": int(deepish.sum()), "n_sites": int(df.loc[deepish, "site_id"].nunique()),
                     "n_publications": int(df.loc[deepish, "publication"].nunique())})
        rows.append({"set": label, "interval_class": "BULK_0_30_ONLY",
                     "n_rows": int(bulk030.sum()), "n_sites": int(df.loc[bulk030, "site_id"].nunique()),
                     "n_publications": int(df.loc[bulk030, "publication"].nunique())})
        return rows

    iv_rows = iv_support(obs[obs.hq_mineral_0_30], "primary_1e-3") + iv_support(exact_tab, "exact_1e-6")
    iv_path = OUT / "interval_class_support.csv"
    pd.DataFrame(iv_rows).to_csv(iv_path, index=False)

    summary = json.loads((OUT / "gate_b_summary.json").read_text())
    summary["exact_1e-6_assignment"] = {
        "note": "Separate assignment using EXACT_REL=1e-6 (keys+method). Not a post-hoc replacement of the preset primary 1e-3 HQ definition. At 1e-6, candidate sets contain no different-value multiples; loosening to 1e-3 creates different-value ambiguity and those rows stay out of primary HQ.",
        "meta": meta,
        "n_assigned": int(ok.sum()),
        "identity_class_counts": {str(k): int(v) for k, v in pd.Series(iclass).value_counts().items()},
        "hq_identity": int(exact_hq.sum()),
        "hq_mineral_0_30": int(exact_min.sum()),
        "hq_mineral_0_30_sites": int(obs.loc[exact_min, "site_id"].nunique()),
        "hq_mineral_0_30_publications": int(obs.loc[exact_min, "publication"].nunique()),
        "massbalance_relerr_max": float(rec[ok].max()) if ok.any() else None,
        "table": str(exact_path),
    }
    summary["interval_class_support_path"] = str(iv_path)
    summary["interval_class_primary_1e-3"] = [r for r in iv_rows if r["set"] == "primary_1e-3"]
    summary["updated_local"] = datetime.now().isoformat(timespec="seconds")
    (OUT / "gate_b_summary.json").write_text(json.dumps(summary, indent=2, default=gb.jdefault))
    print(json.dumps(summary["exact_1e-6_assignment"], indent=2, default=gb.jdefault))
    print("interval", iv_path)
    print(pd.DataFrame(iv_rows).to_string(index=False))


if __name__ == "__main__":
    main()
