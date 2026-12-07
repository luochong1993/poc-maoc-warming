#!/usr/bin/env python3
"""Stage-7: cell maps of full-model member deltas. 15-GCM main set (BCC excluded) and 16-GCM SI set.

Writes only to proj_revision_v3/maps/.
"""
from pathlib import Path
import numpy as np, pandas as pd

REV = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25")
PROJ = REV / "proj_revision_v3"
mb = pd.read_csv(REV / "summaries_v3" / "member_budgets_v2.csv")
base = pd.read_parquet(PROJ / "baseline_cells_full_model.parquet")
O = PROJ / "maps"
O.mkdir(exist_ok=True)
P0 = base.POC_kgm2_0_30.to_numpy()
M0 = base.MAOC_kgm2_0_30.to_numpy()
f0 = P0 / (P0 + M0)
idx = base.grid_idx_0p5

for (ssp, g), h in mb.groupby(["ssp", "gwl"]):
    for setn, hh in [("15", h[h.gcm != "BCC-CSM2-MR"]), ("16", h)]:
        dP, dM = [], []
        for t in hh.tag:
            c = pd.read_parquet(PROJ / "members" / f"{t}_cell_delta.parquet").set_index("grid_idx_0p5").loc[idx]
            dP.append(np.where(c.valid, c.dPOC_kgm2, np.nan))
            dM.append(np.where(c.valid, c.dMAOC_kgm2, np.nan))
        dP = np.array(dP)
        dM = np.array(dM)
        mP = np.nanmean(dP, 0)
        mM = np.nanmean(dM, 0)
        df = (P0 + dP) / (P0 + dP + M0 + dM) - f0
        mdf = np.nanmean(df, 0)
        out = pd.DataFrame({
            "grid_idx_0p5": idx,
            "dPOC_mean": mP,
            "dMAOC_mean": mM,
            "agree_POC": np.nanmean(np.sign(dP) == np.sign(mP)[None], 0),
            "agree_MAOC": np.nanmean(np.sign(dM) == np.sign(mM)[None], 0),
            "dfPOC_mean": mdf,
            "agree_dfPOC": np.nanmean(np.sign(df) == np.sign(mdf)[None], 0),
            "n_gcm": len(hh),
        })
        dest = O / f"map_{ssp}_{g}_{setn}.parquet"
        out.to_parquet(dest, index=False)
        print(ssp, g, setn, len(hh), dest, flush=True)
print("done")
