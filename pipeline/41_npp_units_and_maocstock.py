#!/usr/bin/env python3
"""NPP unit conclusion and the 18-row MAOCstock discrepancy audit."""
from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd

REV = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25")
XLSX = Path("/workspace/wosis_ideas/poc_maoc_merge/sun2026_data.xlsx")
OBS = REV / "observations" / "sun_observation_identity.csv"
OUT = REV / "covariates"


def main():
    # ---- NPP ----
    muses_official = {
        "dataset": "MUSES 500m global annual NPP 2010",
        "doi": "10.5281/zenodo.13346415",
        "zenodo_metadata_unit": "gC/m2/yr",
        "zenodo_scale": "NPP = DN / 10; GeoTIFF is uint16, 86400 x 36000, sinusoidal",
        "file_tags_do_not_store_the_scale": True,
        "land_DN_examples": {
            "amazon_0_-60_DN": 13850,
            "congo_1_20_DN": 13967,
            "germany_51_10_DN": 8505,
        },
        "grid_0p5_examples_same_cells": {
            "amazon_approx": 1375.818115234375,
            "congo_approx": 1424.311767578125,
            "germany_approx": 834.2640991210938,
        },
        "interpretation": (
            "Official unit after scale is gC m-2 yr-1. The topic1 0.5° npp column matches DN/10 "
            "to the precision expected from spatial averaging (Amazon ~1385 vs 1375.8). "
            "topic1 v2_07_analysis.py later divides that column by 1000 to obtain kg C m-2 yr-1, "
            "which is consistent with a stored unit of g C m-2 yr-1."
        ),
        "sun_table": {
            "label_unit": "kg C m-2 yr-1 (Label description sheet)",
            "value_min_max_median": None,  # filled below
            "label_vs_values": (
                "Values of order 6–1800 are physically implausible as kg C m-2 yr-1 and sit on the "
                "same numerical scale as g C m-2 yr-1. The label is not overwritten. Even if the "
                "intended unit is g C m-2 yr-1, the Sun table NPP is a different product from MUSES 2010 "
                "(Stage-1 attribution was MOD17) and must not be mixed with the grid MUSES field."
            ),
        },
        "decision": (
            "MUSES official and the 0.5° column: g C m-2 yr-1 after DN/10. Sun table unit is not "
            "certified (label conflicts with magnitude). Smoke test and main model hold NPP out. "
            "Do not convert the Sun column or blend the two sources."
        ),
    }
    obs = pd.read_csv(OBS)
    npp = obs["NPP_table_covariate"].to_numpy(float)
    muses_official["sun_table"]["value_min_max_median"] = [
        float(np.nanmin(npp)), float(np.nanmax(npp)), float(np.nanmedian(npp))
    ]
    muses_official["sun_table"]["n"] = int(np.isfinite(npp).sum())
    (OUT / "npp_unit_conclusion.json").write_text(json.dumps(muses_official, indent=2))

    # ---- MAOC stock ----
    env = pd.read_excel(XLSX, sheet_name="Environmental factors")
    poc = pd.read_excel(XLSX, sheet_name="POC")
    maoc = pd.read_excel(XLSX, sheet_name="MAOC")
    soc = pd.read_excel(XLSX, sheet_name="SOC")
    hq_flag = obs["hq_mineral_0_30_assigned_at_1e-6"].to_numpy()
    asg = obs["exact_1e-6_maoc_src_row"].to_numpy(int)
    bd = env["Bulk.density"].to_numpy(float)
    thick_p = poc["Thickness"].to_numpy(float)
    fail = []
    for i in np.where(hq_flag)[0]:
        j = int(asg[i])
        if j < 0:
            continue
        pub = float(maoc["MAOCstock"].iloc[j])
        hat = float(maoc["MAOC"].iloc[j]) * bd[i] * thick_p[i] / 100.0
        hat_mthick = float(maoc["MAOC"].iloc[j]) * bd[i] * float(maoc["Thickness"].iloc[j]) / 100.0
        rel = abs(pub - hat) / max(abs(pub), abs(hat), 1e-12)
        if rel > 1e-6:
            fail.append({
                "env_poc_soc_pub_row": int(i),
                "maoc_src_row": j,
                "observation_id": obs["observation_id"].iloc[i],
                "publication": obs["publication"].iloc[i],
                "MAOC_g_kg": float(maoc["MAOC"].iloc[j]),
                "BD_table": float(bd[i]),
                "POC_thickness": float(thick_p[i]),
                "MAOC_thickness": float(maoc["Thickness"].iloc[j]),
                "Cbeta_POC": float(poc["Cβ"].iloc[i]),
                "Cbeta_MAOC": float(maoc["Cβ"].iloc[j]),
                "MAOCstock_published": pub,
                "hat_POC_thickness": hat,
                "hat_MAOC_thickness": hat_mthick,
                "hat_times_Cbeta": float(maoc["MAOC"].iloc[j]) * bd[i] * thick_p[i] * float(poc["Cβ"].iloc[i]) / 100.0,
                "hat_div_Cbeta": float(maoc["MAOC"].iloc[j]) * bd[i] * thick_p[i] / 100.0 / max(float(poc["Cβ"].iloc[i]), 1e-12),
                "MAOCstock30_published": float(maoc["MAOCstock30"].iloc[j]),
                "relerr_hat_POC_thickness": rel,
                "POCstock_relerr": float(obs["POCstock_relerr"].iloc[i]),
                "SOCstock_relerr": float(obs["SOCstock_relerr"].iloc[i]),
            })
    fail_df = pd.DataFrame(fail)
    fail_path = OUT / "maocstock_discrepancy_rows.csv"
    fail_df.to_csv(fail_path, index=False)
    # classify possible formulas
    notes = {
        "n_hq_mineral_0_30_exact": int(hq_flag.sum()),
        "n_discrepant_relerr_gt_1e-6": int(len(fail_df)),
        "relerr_max": float(fail_df.relerr_hat_POC_thickness.max()) if len(fail_df) else None,
        "thickness_key_all_equal": bool(np.allclose(fail_df.POC_thickness, fail_df.MAOC_thickness)) if len(fail_df) else None,
        "n_explained_by_Cbeta_multiplier": int(
            (np.abs(fail_df.MAOCstock_published - fail_df.hat_times_Cbeta)
             / np.maximum(fail_df.MAOCstock_published.abs(), 1e-12) <= 1e-6).sum()
        ) if len(fail_df) else 0,
        "n_explained_by_div_Cbeta": int(
            (np.abs(fail_df.MAOCstock_published - fail_df.hat_div_Cbeta)
             / np.maximum(fail_df.MAOCstock_published.abs(), 1e-12) <= 1e-6).sum()
        ) if len(fail_df) else 0,
        "POC_and_SOC_stock_ok_on_these_rows": (
            bool((fail_df.POCstock_relerr.max() <= 1e-6) and (fail_df.SOCstock_relerr.max() <= 1e-6))
            if len(fail_df) else None
        ),
        "implication": (
            "Targets in the main model are concentrations (g/kg), not these published MAOCstock values. "
            "The discrepancy is recorded; it does not change the 1e-6 concentration identity."
        ),
        "path": str(fail_path),
    }
    (OUT / "maocstock_audit.json").write_text(json.dumps({"generated_local": datetime.now().isoformat(timespec="seconds"),
                                                          "timezone": "Asia/Shanghai (UTC+8)",
                                                          **notes}, indent=2, default=str))
    print(json.dumps({"npp_decision": muses_official["decision"], "maocstock": notes}, indent=2))


if __name__ == "__main__":
    main()
