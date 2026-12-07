#!/usr/bin/env python3
"""Post-aggregation of 63 outputs (no re-projection).

Inputs: summaries/member_budgets.csv (x_* columns), proj_revision/boot_globals/*.parquet,
proj_revision/members/*_cell_delta.parquet. Output: summaries/post_aggregate.json.
Intervals:
  - GCM: 2.5-97.5 percentile of full-model member deltas (equal member weight).
  - pooled boot x GCM: 2.5-97.5 percentile of all member x bootstrap deltas (each boot paired
    with its own bootstrap baseline; equal weight per member).
Sign agreement: number of members with negative full-model delta; per-cell agreement as the
vegetation-weighted area share where >=80% of members agree on sign.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7")
import revutil as U
from s7_config import MODELS, ENSEMBLES, PROJ, SUMMARIES, VALIDATION, patch_num
U = patch_num()

REV = U.REV
S, PR = SUMMARIES, PROJ
LCS = U.LC_CLASSES


def stats(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if not len(x):
        return None
    return {"n": int(len(x)), "mean": float(x.mean()), "median": float(np.median(x)),
            "p2.5": float(np.percentile(x, 2.5)), "p97.5": float(np.percentile(x, 97.5)),
            "min": float(x.min()), "max": float(x.max()),
            "n_negative": int((x < 0).sum()), "n_positive": int((x > 0).sum())}


def main():
    bud = pd.read_csv(S / "member_budgets.csv")
    mask = pd.read_parquet(REV / "covariates" / "domain_mask_0p5.parquet")
    dom = mask.loc[mask.domain_main].reset_index(drop=True)
    gidx = dom.grid_idx_0p5.to_numpy()
    veg_lookup = None

    subsets = ["g"] + [c[len("x_"):-len("_base_POC_Pg")] for c in bud.columns
                       if c.startswith("x_") and c.endswith("_base_POC_Pg") and not c.startswith("x_g_")]
    # subset 'g' uses g_base_POC_Pg naming
    def cols(s, pool, which):
        return f"x_{s}_{which}_{pool}_Pg"

    res = {"units": "Pg C (relative = delta / same-subset baseline of the same member/boot)",
           "subsets": subsets, "groups": {}}
    aoa = pd.read_parquet(PR / "aoa_fixed_support.parquet")
    veg = aoa.set_index("grid_idx_0p5").loc[gidx, "veg_area_km2"].to_numpy()

    for (ssp, gwl), g in bud.groupby(["ssp", "gwl"], sort=False):
        key = f"{ssp}_{gwl}"
        r = {"n_members": int(len(g)), "gcms": list(g.gcm), "has_BCC": bool(g.is_BCC.any())}
        # bootstrap pooled
        bl = []
        for tag in g.tag:
            f = PR / "boot_globals" / f"{tag}.parquet"
            if f.exists():
                b = pd.read_parquet(f); b["tag"] = tag; b["is_BCC"] = "BCC-CSM2-MR" in tag; bl.append(b)
        B = pd.concat(bl, ignore_index=True) if bl else None
        r["n_members_with_boot"] = len(bl)
        r["n_boot_per_member"] = int(B.groupby("tag").size().iloc[0]) if B is not None else 0

        def block(df_full, df_boot, s, exclude_bcc=False):
            out = {}
            if exclude_bcc:
                df_full = df_full[~df_full.is_BCC]
                df_boot = df_boot[~df_boot.is_BCC] if df_boot is not None else None
            for pool in ("POC", "MAOC"):
                b0, b1 = cols(s, pool, "base"), cols(s, pool, "fut")
                if b0 not in df_full:
                    continue
                d = df_full[b1] - df_full[b0]
                out[f"d{pool}_Pg"] = stats(d)
                out[f"rel_{pool}"] = stats(d / df_full[b0])
                out[f"base_{pool}_Pg_mean"] = float(df_full[b0].mean())
                if df_boot is not None and b0 in df_boot:
                    db = df_boot[b1] - df_boot[b0]
                    out[f"d{pool}_Pg_pooled_boot_gcm"] = stats(db)
                    out[f"rel_{pool}_pooled_boot_gcm"] = stats(db / df_boot[b0])
            # SOC
            if cols(s, "POC", "base") in df_full:
                d0 = df_full[cols(s, "POC", "base")] + df_full[cols(s, "MAOC", "base")]
                d1 = df_full[cols(s, "POC", "fut")] + df_full[cols(s, "MAOC", "fut")]
                out["dSOC_Pg"] = stats(d1 - d0); out["rel_SOC"] = stats((d1 - d0) / d0)
                if df_boot is not None:
                    e0 = df_boot[cols(s, "POC", "base")] + df_boot[cols(s, "MAOC", "base")]
                    e1 = df_boot[cols(s, "POC", "fut")] + df_boot[cols(s, "MAOC", "fut")]
                    out["rel_SOC_pooled_boot_gcm"] = stats((e1 - e0) / e0)
            return out

        # rename boot columns to x_ style for reuse
        Bx = None
        if B is not None:
            Bx = B.rename(columns={c: f"x_{c}" for c in B.columns if c not in ("boot", "tag", "is_BCC")})
        r["global"] = block(g, Bx, "g")
        r["global_noBCC"] = block(g, Bx, "g", exclude_bcc=True)
        # fPOC
        for kind in ("fPOC_area", "fPOC_stock"):
            d = g[f"x_g_fut_{kind}"] - g[f"x_g_base_{kind}"]
            r[f"d{kind}"] = stats(d); r[f"rel_d{kind}"] = stats(d / g[f"x_g_base_{kind}"])
            if Bx is not None:
                db = Bx[f"x_g_fut_{kind}"] - Bx[f"x_g_base_{kind}"]
                r[f"d{kind}_pooled_boot_gcm"] = stats(db)
                r[f"rel_d{kind}_pooled_boot_gcm"] = stats(db / Bx[f"x_g_base_{kind}"])
        r["share_of_dSOC_from_POC_unclipped"] = stats(g.share_of_dSOC_from_POC)
        r["subsets"] = {s: block(g, Bx, s) for s in subsets if s != "g"}
        r["landcover_fraction_weighted"] = {lc: block(g, Bx, f"lc_{lc}") for lc in LCS}
        r["BCC_member"] = (g[g.is_BCC][["dPOC_Pg", "dMAOC_Pg", "rel_POC", "rel_MAOC", "dfPOC_area", "dfPOC_stock"]]
                           .iloc[0].to_dict() if g.is_BCC.any() else None)
        # per-cell sign agreement
        P, M = [], []
        for tag in g.tag:
            f = PR / "members" / f"{tag}_cell_delta.parquet"
            if f.exists():
                c = pd.read_parquet(f)
                v = c.valid.to_numpy(bool)
                p = c.dPOC_kgm2.to_numpy(float); p[~v] = np.nan
                m = c.dMAOC_kgm2.to_numpy(float); m[~v] = np.nan
                P.append(p); M.append(m)
        if P:
            P = np.vstack(P); M = np.vstack(M)
            def agree(A):
                nfin = np.isfinite(A).sum(0)
                neg = (A < 0).sum(0) / np.maximum(nfin, 1)
                pos = (A > 0).sum(0) / np.maximum(nfin, 1)
                ok = nfin > 0
                w = veg * ok
                return {"veg_area_share_ge80pct_members_negative": float((w * (neg >= 0.8)).sum() / w.sum()),
                        "veg_area_share_ge80pct_members_positive": float((w * (pos >= 0.8)).sum() / w.sum()),
                        "veg_area_share_no_80pct_agreement": float((w * ((neg < 0.8) & (pos < 0.8))).sum() / w.sum())}
            r["cell_sign_agreement"] = {"POC": agree(P), "MAOC": agree(M), "n_members": int(P.shape[0])}
        res["groups"][key] = r

    res["limitations"] = [
        "HM/LM split not available: p_HM was not frozen as a projection feature this round.",
        "Pooled boot x GCM interval combines parameter (site bootstrap) and GCM spread with equal member weight; it does not include CV-measured prediction error or structural (GAM vs XGB) uncertainty.",
        "Domain-sensitivity subsets (legacy_like, strict_water) are sub-domains of domain_main computed with the same models and paired deltas.",
    ]
    U.dump_json(S / "post_aggregate.json", res)
    g = res["groups"].get("ssp585_4.0", {})
    print(json.dumps({k: g.get("subsets", {}).get(k) for k in ("legacy_like",)}, indent=1)[:1500])
    print(json.dumps(g.get("global"), indent=1)[:1500])


if __name__ == "__main__":
    main()
