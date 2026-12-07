#!/usr/bin/env python3
"""HM/LM x land cover x zone strata sums for full model and all 200 bootstraps, all 104 members.
Same frozen models/boots/land-cover fractions/method mix as 63. p_HM is a baseline-static
stratifier only (covariates/p_hm_baseline_static_0p5.parquet). Capacity MOCmax = beta*CS
(Georgiou 2022: beta_HM=0.86, beta_LM=0.48 g C kg-1 per % clay+silt), integrated over the
same three layers with SoilGrids BD/cfvo; deficit = capacity - MAOC (texture fixed, so
d(deficit) = -dMAOC identically; used as a check only). Resumable per member."""
from __future__ import annotations
import importlib.util, json, sys, time
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7")
import revutil as U
spec = importlib.util.spec_from_file_location("p63", U.REV / "pipeline" / "stage7" / "63_stream_project_nobd.py")
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
from s7_config import MODELS, PROJ, SUMMARIES, patch_num
U = patch_num()
REV = U.REV; OUT = PROJ / "strata"; OUT.mkdir(parents=True, exist_ok=True)
PG = 1e-6; BETA = {"HM": 0.86, "LM": 0.48}; BETA_CI90 = {"HM": 0.09, "LM": 0.06}

def main():
    t0 = time.perf_counter()
    meta = json.loads((MODELS / "xgb_full_meta.json").read_text())
    train = pd.read_csv(REV / "covariates" / "training_table_main_exact1e6_complete.csv")
    method_prev = train["method"].value_counts(normalize=True).to_dict()
    mask = pd.read_parquet(REV / "covariates" / "domain_mask_0p5.parquet")
    dom = mask.loc[mask.domain_main].reset_index(drop=True)
    ph = pd.read_parquet(REV / "covariates" / "p_hm_baseline_static_0p5.parquet").set_index("grid_idx_0p5")
    n = len(dom); gi = dom.grid_idx_0p5.to_numpy(int); area = dom.area_km2.to_numpy(float)
    cls = ph.loc[gi, "mineral_class"].to_numpy()
    frac = P.lc_fractions(dom)
    bd = [dom[f"sg_bdod_{l}"].to_numpy(float) for l, *_ in U.LAYERS]
    cf = [dom[f"sg_cfvo_{l}"].to_numpy(float) for l, *_ in U.LAYERS]
    th = [t for *_, t in U.LAYERS]
    # capacity stock per cell (kg C m-2), beta by class; NaN for unclassified
    beta = np.where(cls == "HM", BETA["HM"], np.where(cls == "LM", BETA["LM"], np.nan))
    cs_stock = np.zeros(n)
    for j, (lay, _a, _b, t) in enumerate(U.LAYERS):
        cs_stock += dom[f"sg_cs_{lay}"].to_numpy(float) * bd[j] * t * (1 - cf[j] / 100) / 100
    cap = beta * cs_stock  # g C/kg per %CS * %CS = g/kg -> stock via same integration
    zones = {"all": np.ones(n, bool), "clim_temperate_humid": dom.zone_climate.to_numpy() == "temperate_humid",
             "lat_temperate": dom.zone_lat.to_numpy() == "temperate"}
    lcs = list(P.LCS) + ["allveg"]
    names, W, K = [], [], []
    for c in ("HM", "LM"):
        for z, zm in zones.items():
            for k, lc in enumerate(lcs):
                m = (cls == c) & zm
                w = (frac[:, k] if lc != "allveg" else np.ones(n)) * area * m
                names.append(f"{c}|{z}|{lc}"); W.append(w); K.append(k)
    W = np.vstack(W); K = np.array(K)
    capW = (W * np.where(np.isfinite(cap), cap, 0)).sum(1) * PG  # Pg capacity per stratum (fixed)
    capW_lo = (W * np.where(np.isfinite(cap), cap * np.where(cls == "HM", (BETA["HM"]-BETA_CI90["HM"])/BETA["HM"], (BETA["LM"]-BETA_CI90["LM"])/BETA["LM"]), 0)).sum(1) * PG
    capW_hi = (W * np.where(np.isfinite(cap), cap * np.where(cls == "HM", (BETA["HM"]+BETA_CI90["HM"])/BETA["HM"], (BETA["LM"]+BETA_CI90["LM"])/BETA["LM"]), 0)).sum(1) * PG
    strata = pd.DataFrame({"stratum": names, "cap_Pg": capW, "cap_Pg_beta_lo90": capW_lo, "cap_Pg_beta_hi90": capW_hi,
                           "area_Mkm2_fracweighted": W.sum(1) / 1e6})
    strata.to_csv(OUT / "strata_definition_and_capacity.csv", index=False)

    def ssum(cell, stock_k, valid):
        S = np.vstack([stock_k, cell[None, :]])  # (6, n)
        return ((W * valid[None, :]) * S[K]).sum(1) * PG

    Xd, cols, ci, n = P.build_template(dom, meta, method_prev)
    X = P.SparseX(Xd, frac, n); del Xd
    full = {p: P.load_model(meta["models"][p]["path"]) for p in P.POOLS}
    smf = {p: float(meta["models"][p]["smear"]) for p in P.POOLS}
    pb, pkb = P.predict_stock(full["POC_g_kg"], smf["POC_g_kg"], X, n, bd, cf, th, frac)
    mb, mkb = P.predict_stock(full["MAOC_g_kg"], smf["MAOC_g_kg"], X, n, bd, cf, th, frac)
    print("baseline POC Pg", float((pb * area).sum() * PG), flush=True)
    nboot = int(json.loads((REV / "ensembles_v3" / "boot_meta.json").read_text())["NBOOT"])
    bm, bs = P.load_boots(nboot)
    bP = []; bM = []
    for b in range(nboot):
        c1, k1 = P.predict_stock(bm["POC_g_kg"][b], bs["POC_g_kg"][b], X, n, bd, cf, th, frac)
        c2, k2 = P.predict_stock(bm["MAOC_g_kg"][b], bs["MAOC_g_kg"][b], X, n, bd, cf, th, frac)
        bP.append((c1.astype(np.float32), k1.astype(np.float32))); bM.append((c2.astype(np.float32), k2.astype(np.float32)))
    print("boot baselines ready", time.perf_counter() - t0, flush=True)
    files = sorted(Path("/workspace/topic1_TC/data/interim/v2").glob("clim_gwl*.parquet"))
    infos = [(f, U.parse_clim_filename(f.name)) for f in files]
    infos.sort(key=lambda x: (x[1]["ssp"] != "ssp585", x[1]["gwl"], x[1]["gcm"]))
    for i, (f, info) in enumerate(infos):
        tag = f"{info['ssp']}_{info['gwl']}_{info['gcm']}"
        op = OUT / f"{tag}.parquet"
        if op.exists():
            continue
        c = pd.read_parquet(f).iloc[gi]
        fields, usable = P.climate_fields(c.MAT, c.DTR, c.TSEAS, c.MAP, c.PSEAS, c.PET)
        valid = (np.asarray(usable) & np.all(np.column_stack([np.isfinite(fields[q]) for q in fields]), axis=1)).astype(float)
        P.set_climate(X, ci, fields, n)
        rows = []
        pf, pkf = P.predict_stock(full["POC_g_kg"], smf["POC_g_kg"], X, n, bd, cf, th, frac)
        mf, mkf = P.predict_stock(full["MAOC_g_kg"], smf["MAOC_g_kg"], X, n, bd, cf, th, frac)
        rows.append(("full", ssum(pb, pkb, valid), ssum(mb, mkb, valid), ssum(pf, pkf, valid), ssum(mf, mkf, valid)))
        for b in range(nboot):
            p2, pk2 = P.predict_stock(bm["POC_g_kg"][b], bs["POC_g_kg"][b], X, n, bd, cf, th, frac)
            m2, mk2 = P.predict_stock(bm["MAOC_g_kg"][b], bs["MAOC_g_kg"][b], X, n, bd, cf, th, frac)
            rows.append((b, ssum(bP[b][0].astype(float), bP[b][1].astype(float), valid), ssum(bM[b][0].astype(float), bM[b][1].astype(float), valid),
                         ssum(p2, pk2, valid), ssum(m2, mk2, valid)))
        recs = []
        for rid, a, bb, cc, dd in rows:
            for s in range(len(names)):
                recs.append((str(rid), names[s], a[s], bb[s], cc[s], dd[s]))
        pd.DataFrame(recs, columns=["boot", "stratum", "base_POC_Pg", "base_MAOC_Pg", "fut_POC_Pg", "fut_MAOC_Pg"]).to_parquet(op, index=False)
        print(f"  {i+1}/{len(infos)} {tag} wall={time.perf_counter()-t0:.0f}s", flush=True)
    print("DONE", time.perf_counter() - t0, flush=True)

if __name__ == "__main__":
    main()
