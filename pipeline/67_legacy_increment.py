#!/usr/bin/env python3
"""Project the 1,254 domain_legacy_like cells that lie outside domain_main with the SAME
frozen full models, 200 bootstrap models, 104 members, fixed land-cover fractions and
method mix as 63. Writes per-member cell deltas and per-boot sums for those cells only.
Exact legacy_like = strict_water part of 63 (x_strict_water_*) + this increment.
Resumable (skips members whose outputs exist)."""
from __future__ import annotations
import importlib.util, json, sys, time
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
import revutil as U
spec = importlib.util.spec_from_file_location("p63", U.REV / "pipeline" / "63_stream_project.py")
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
REV = U.REV; OUT = REV / "proj_revision" / "legacy_increment"; (OUT / "members").mkdir(parents=True, exist_ok=True); (OUT / "boot").mkdir(exist_ok=True)
PG = 1e-6

def main():
    t0 = time.perf_counter()
    meta = json.loads((REV / "models" / "xgb_full_meta.json").read_text())
    train = pd.read_csv(REV / "covariates" / "training_table_main_exact1e6_complete.csv")
    method_prev = train["method"].value_counts(normalize=True).to_dict()
    mask = pd.read_parquet(REV / "covariates" / "domain_mask_0p5.parquet")
    dom = mask.loc[mask.domain_legacy_like & ~mask.domain_main].reset_index(drop=True)
    n = len(dom); assert n == 1254, n
    gi = dom.grid_idx_0p5.to_numpy(int); area = dom.area_km2.to_numpy(float)
    frac = P.lc_fractions(dom); veg = frac.sum(1) * area
    bd = [dom[f"sg_bdod_{l}"].to_numpy(float) for l, *_ in U.LAYERS]
    cf = [dom[f"sg_cfvo_{l}"].to_numpy(float) for l, *_ in U.LAYERS]
    th = [t for *_, t in U.LAYERS]
    Xd, cols, ci, n = P.build_template(dom, meta, method_prev)
    X = P.SparseX(Xd, frac, n); del Xd
    full = {p: P.load_model(meta["models"][p]["path"]) for p in P.POOLS}
    smf = {p: float(meta["models"][p]["smear"]) for p in P.POOLS}
    pb, _ = P.predict_stock(full["POC_g_kg"], smf["POC_g_kg"], X, n, bd, cf, th, frac)
    mb, _ = P.predict_stock(full["MAOC_g_kg"], smf["MAOC_g_kg"], X, n, bd, cf, th, frac)
    nboot = int(json.loads((REV / "ensembles" / "boot_meta.json").read_text())["NBOOT"])
    bm, bs = P.load_boots(nboot)
    bpb = np.zeros((nboot, n), np.float32); bmb = np.zeros((nboot, n), np.float32)
    for b in range(nboot):
        bpb[b], _ = P.predict_stock(bm["POC_g_kg"][b], bs["POC_g_kg"][b], X, n, bd, cf, th, frac)
        bmb[b], _ = P.predict_stock(bm["MAOC_g_kg"][b], bs["MAOC_g_kg"][b], X, n, bd, cf, th, frac)
    base = {"n": n, "area_Mkm2": float(area.sum()/1e6), "veg_area_Mkm2": float(veg.sum()/1e6),
            "POC_Pg": float((pb*area).sum()*PG), "MAOC_Pg": float((mb*area).sum()*PG),
            "n_lc_rows_predicted": int(len(X.sel))}
    U.dump_json(OUT / "baseline.json", base); print("baseline", base, flush=True)
    files = sorted(Path("/workspace/topic1_TC/data/interim/v2").glob("clim_gwl*.parquet"))
    for k, f in enumerate(files):
        info = U.parse_clim_filename(f.name); tag = f"{info['ssp']}_{info['gwl']}_{info['gcm']}"
        if (OUT / "boot" / f"{tag}.parquet").exists():
            continue
        c = pd.read_parquet(f).iloc[gi]
        fields, usable = P.climate_fields(c.MAT, c.DTR, c.TSEAS, c.MAP, c.PSEAS, c.PET)
        valid = np.asarray(usable) & np.all(np.column_stack([np.isfinite(fields[q]) for q in fields]), axis=1)
        P.set_climate(X, ci, fields, n)
        pf, _ = P.predict_stock(full["POC_g_kg"], smf["POC_g_kg"], X, n, bd, cf, th, frac)
        mf, _ = P.predict_stock(full["MAOC_g_kg"], smf["MAOC_g_kg"], X, n, bd, cf, th, frac)
        pd.DataFrame({"grid_idx_0p5": gi, "dPOC_kgm2": (pf-pb).astype(np.float32), "dMAOC_kgm2": (mf-mb).astype(np.float32),
                      "valid": valid}).to_parquet(OUT / "members" / f"{tag}_cell_delta.parquet", index=False)
        rows = [{"boot": -1, "base_POC_Pg": float((pb[valid]*area[valid]).sum()*PG), "base_MAOC_Pg": float((mb[valid]*area[valid]).sum()*PG),
                 "fut_POC_Pg": float((pf[valid]*area[valid]).sum()*PG), "fut_MAOC_Pg": float((mf[valid]*area[valid]).sum()*PG),
                 "n_valid": int(valid.sum())}]
        for b in range(nboot):
            p2, _ = P.predict_stock(bm["POC_g_kg"][b], bs["POC_g_kg"][b], X, n, bd, cf, th, frac)
            m2, _ = P.predict_stock(bm["MAOC_g_kg"][b], bs["MAOC_g_kg"][b], X, n, bd, cf, th, frac)
            v = valid
            rows.append({"boot": b, "base_POC_Pg": float((bpb[b][v]*area[v]).sum()*PG), "base_MAOC_Pg": float((bmb[b][v]*area[v]).sum()*PG),
                         "fut_POC_Pg": float((p2[v]*area[v]).sum()*PG), "fut_MAOC_Pg": float((m2[v]*area[v]).sum()*PG), "n_valid": int(v.sum())})
        pd.DataFrame(rows).to_parquet(OUT / "boot" / f"{tag}.parquet", index=False)
        print(f"  {k+1}/{len(files)} {tag} dPOC={rows[0]['fut_POC_Pg']-rows[0]['base_POC_Pg']:.4f} wall={time.perf_counter()-t0:.0f}s", flush=True)
    print("DONE", time.perf_counter()-t0, flush=True)

if __name__ == "__main__":
    main()
