#!/usr/bin/env python3
"""Compare GAM and no-BD XGB committed stock changes under joint CMIP6 climate fields.

Full-data models only (no bootstrap). Global and baseline-MAT in-support subsets.
Optional non-collinear GAM (drops PET, AI, moisture deficit).
Writes validation_v3/gam_xgb_joint_climate.json (+ CSV by GCM).
"""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
import xgboost as xgb
from pygam import LinearGAM, s, f

sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7")
from s7_config import MODELS, PROJ, SUMMARIES, VALIDATION, patch_num
import revutil as U
U = patch_num()

CLIM_DIR = Path("/workspace/topic1_TC/data/interim/v2")
MASK = U.REV / "covariates/domain_mask_0p5.parquet"
META = MODELS / "xgb_full_meta.json"
TRAIN = U.REV / "covariates/training_table_main_exact1e6_complete.csv"
BASE = PROJ / "baseline_cells_full_model.parquet"
OUT = VALIDATION / "gam_xgb_joint_climate.json"
OUT_CSV = VALIDATION / "gam_xgb_joint_climate_by_gcm.csv"
PG = 1e-6
LCS = U.LC_CLASSES
FRAC_COL = {
    "Forest": "lc_tree", "Shrubland": "lc_shrub_fixed", "Grassland": "lc_herb_fixed",
    "Cropland": "lc_crop", "Tundra": "lc_tundra_baseline",
}
POOLS = ("POC_g_kg", "MAOC_g_kg")


def load_xgb(path):
    m = xgb.XGBRegressor(); m.load_model(str(path)); return m


def lc_fractions(dom):
    fr = np.column_stack([dom[FRAC_COL[k]].fillna(0).to_numpy(float) / 100.0 for k in LCS])
    fr = np.clip(fr, 0, None); s = fr.sum(1); over = s > 1; fr[over] /= s[over, None]
    return fr


def build_X_blocks(dom, meta, method_level):
    n = len(dom); rows = []
    for lc in LCS:
        for lay, top, bot, thick in U.LAYERS:
            rows.append(pd.DataFrame({
                "clim_MAT": dom["clim_MAT"].to_numpy(float),
                "clim_DTR": dom["clim_DTR"].to_numpy(float),
                "clim_TSEAS": dom["clim_TSEAS"].to_numpy(float),
                "clim_MAP": dom["clim_MAP"].to_numpy(float),
                "clim_PSEAS": dom["clim_PSEAS"].to_numpy(float),
                "clim_PET": dom["clim_PET"].to_numpy(float),
                "moisture_deficit": dom["moisture_deficit"].to_numpy(float),
                "clim_AI": dom["clim_AI"].to_numpy(float),
                "elev": dom["elev"].to_numpy(float),
                "sg_phh2o_interval_weighted": dom[f"sg_phh2o_{lay}"].to_numpy(float),
                "sg_cfvo_interval_weighted": dom[f"sg_cfvo_{lay}"].to_numpy(float),
                "sg_clay_interval_weighted": dom[f"sg_clay_{lay}"].to_numpy(float),
                "sg_silt_interval_weighted": dom[f"sg_silt_{lay}"].to_numpy(float),
                "sg_sand_interval_weighted": dom[f"sg_sand_{lay}"].to_numpy(float),
                "sg_cs_interval_weighted": dom[f"sg_cs_{lay}"].to_numpy(float),
                "depth_top_cm": np.full(n, top), "depth_bot_cm": np.full(n, bot),
                "thickness_cm": np.full(n, thick), "method": method_level, "landcover": lc,
            }))
    big = pd.concat(rows, ignore_index=True)
    X, _ = U.design(big, dummy_cols=meta["dummy_cols"], feature_order=meta["features"])
    return X.to_numpy(np.float32), list(X.columns), n


def set_clim(X, cols, n, fields):
    nblocks = X.shape[0] // n
    for c, arr in fields.items():
        X[:, cols.index(c)] = np.tile(np.asarray(arr, np.float32), nblocks)


def predict_stock_xgb(model, smear, X, n, bd, cf, frac, method_w, cols):
    method_idx = {c: cols.index(c) for c in cols if c.startswith("method_")}
    pred = None
    for level, w in method_w:
        for c, j in method_idx.items():
            X[:, j] = np.float32(1.0 if c == f"method_{level}" else 0.0)
        p = U.inv_log(model.predict(X), smear)
        pred = p * w if pred is None else pred + p * w
    conc = pred.reshape(len(LCS), len(U.LAYERS), n)
    stock_k = np.zeros((len(LCS), n))
    for j, (_lay, _t, _b, th) in enumerate(U.LAYERS):
        stock_k += conc[:, j, :] * bd[j] * th * (1.0 - cf[j] / 100.0) / 100.0
    return (frac.T * stock_k).sum(0)


def fit_gam(train, collinear=True):
    df = train.copy()
    lc_codes, levels = pd.factorize(df["landcover"].astype(str), sort=True)
    if collinear:
        gam_num = ["clim_MAT", "clim_MAP", "clim_PET", "moisture_deficit", "clim_AI",
                   "clim_DTR", "clim_TSEAS", "clim_PSEAS", "elev",
                   "sg_phh2o_interval_weighted", "sg_cfvo_interval_weighted",
                   "sg_cs_interval_weighted", "depth_top_cm", "depth_bot_cm", "thickness_cm"]
    else:
        gam_num = ["clim_MAT", "clim_MAP", "clim_DTR", "clim_TSEAS", "clim_PSEAS", "elev",
                   "sg_phh2o_interval_weighted", "sg_cfvo_interval_weighted",
                   "sg_cs_interval_weighted", "depth_top_cm", "depth_bot_cm", "thickness_cm"]
    Gx = np.column_stack([df[c].to_numpy(float) for c in gam_num] + [lc_codes])
    models = {}
    for pool in POOLS:
        y = df[pool].to_numpy(float); ok = np.isfinite(Gx).all(1) & (y > 0)
        ylog = np.log(y[ok])
        term = s(0)
        for i in range(1, len(gam_num)):
            term = term + s(i)
        term = term + f(len(gam_num))
        gam = LinearGAM(term, max_iter=400)
        gam.fit(Gx[ok], ylog)
        sm = U.smear_factor(ylog, gam.predict(Gx[ok]))
        models[pool] = {"gam": gam, "smear": float(sm), "gam_num": gam_num, "lc_levels": list(levels)}
    return models


def _clim_vec(name, dom, clim_fields, n, lay, top, bot, thk):
    if clim_fields is not None and name in clim_fields:
        return np.asarray(clim_fields[name], float)
    if name in ("clim_MAT", "clim_DTR", "clim_TSEAS", "clim_MAP", "clim_PSEAS",
                "clim_PET", "moisture_deficit", "clim_AI", "elev"):
        return dom[name].to_numpy(float)
    if "phh2o" in name: return dom[f"sg_phh2o_{lay}"].to_numpy(float)
    if "cfvo" in name: return dom[f"sg_cfvo_{lay}"].to_numpy(float)
    if name.endswith("cs_interval_weighted") or name == "sg_cs_interval_weighted":
        return dom[f"sg_cs_{lay}"].to_numpy(float)
    if name == "depth_top_cm": return np.full(n, top)
    if name == "depth_bot_cm": return np.full(n, bot)
    if name == "thickness_cm": return np.full(n, thk)
    raise KeyError(name)


def predict_stock_gam(gams, dom, n, bd, cf, frac, clim_fields=None):
    out = {}
    for pool, pack in gams.items():
        gam_num = pack["gam_num"]; gam = pack["gam"]; sm = pack["smear"]
        levels = pack["lc_levels"]
        stock_k = np.zeros((len(LCS), n))
        for ki, lc in enumerate(LCS):
            code = levels.index(lc) if lc in levels else 0
            for j, (lay, top, bot, thk) in enumerate(U.LAYERS):
                cols = [_clim_vec(c, dom, clim_fields, n, lay, top, bot, thk) for c in gam_num]
                G = np.column_stack(cols + [np.full(n, code)])
                if not np.isfinite(G).all():
                    G = np.where(np.isfinite(G), G, np.nanmedian(G, axis=0, keepdims=True))
                conc = U.inv_log(gam.predict(G), sm)
                stock_k[ki] += conc * bd[j] * thk * (1.0 - cf[j] / 100.0) / 100.0
        out[pool] = (frac.T * stock_k).sum(0)
    return out


def climate_fields_from_file(path, dom_all, dom):
    clim = pd.read_parquet(path)
    assert len(clim) == len(dom_all)
    d = U.climate_from_fields(
        clim["MAT"].to_numpy(), clim["DTR"].to_numpy(), clim["TSEAS"].to_numpy(),
        clim["MAP"].to_numpy(), clim["PSEAS"].to_numpy(), clim["PET"].to_numpy())
    idx = dom_all.set_index("grid_idx_0p5").index.get_indexer(dom["grid_idx_0p5"])
    out = {}
    for k in ("clim_MAT", "clim_DTR", "clim_TSEAS", "clim_MAP", "clim_PSEAS",
              "clim_PET", "moisture_deficit", "clim_AI"):
        v = np.asarray(d[k], float)[idx]
        # fall back to baseline where future climate is non-finite (e.g. PET≈0 → AI)
        base = dom[k].to_numpy(float)
        bad = ~np.isfinite(v)
        if bad.any():
            v = v.copy(); v[bad] = base[bad]
        out[k] = v
    return out


def main():
    t0 = time.time()
    meta = json.loads(META.read_text())
    train = pd.read_csv(TRAIN)
    mat_p5, mat_p95 = [float(x) for x in np.percentile(train["clim_MAT"].dropna(), [5, 95])]
    print(f"MAT p5–p95: {mat_p5:.3f}–{mat_p95:.3f}", flush=True)

    base = pd.read_parquet(BASE)
    dom_all = pd.read_parquet(MASK)
    dom = dom_all.set_index("grid_idx_0p5").loc[base["grid_idx_0p5"].to_numpy()].reset_index()
    n = len(dom); area = dom["area_km2"].to_numpy(float)
    frac = lc_fractions(dom)
    bd = [dom[f"sg_bdod_{lay}"].to_numpy(float) for lay, *_ in U.LAYERS]
    cf = [dom[f"sg_cfvo_{lay}"].to_numpy(float) for lay, *_ in U.LAYERS]
    vc = train["method"].astype(str).value_counts(normalize=True)
    method_w = [(lev, float(w)) for lev, w in vc.items()]

    xgb_m = {p: load_xgb(meta["models"][p]["path"]) for p in POOLS}
    xgb_sm = {p: meta["models"][p]["smear"] for p in POOLS}
    X0, cols, n2 = build_X_blocks(dom, meta, method_w[0][0]); assert n2 == n
    print("X", X0.shape, flush=True)

    def xgb_stocks(fields=None):
        X = X0.copy()
        if fields is not None:
            set_clim(X, cols, n, fields)
        return {p: predict_stock_xgb(xgb_m[p], xgb_sm[p], X, n, bd, cf, frac, method_w, cols) for p in POOLS}

    print("Fitting GAMs...", flush=True)
    gam_full = fit_gam(train, True)
    gam_nc = fit_gam(train, False)

    print("Baseline...", flush=True)
    xgb_base = xgb_stocks(None)
    gam_base = predict_stock_gam(gam_full, dom, n, bd, cf, frac, None)
    gam_nc_base = predict_stock_gam(gam_nc, dom, n, bd, cf, frac, None)

    def pg(stock, mask=None):
        m = np.ones(n, bool) if mask is None else mask
        return float(np.sum(stock[m] * area[m]) * PG)

    in_mat = (dom["clim_MAT"].to_numpy(float) >= mat_p5) & (dom["clim_MAT"].to_numpy(float) <= mat_p95)

    def deltas(base_s, fut_s, mask=None):
        return {
            "dPOC_Pg": pg(fut_s["POC_g_kg"] - base_s["POC_g_kg"], mask),
            "dMAOC_Pg": pg(fut_s["MAOC_g_kg"] - base_s["MAOC_g_kg"], mask),
            "dSOC_Pg": pg(fut_s["POC_g_kg"] - base_s["POC_g_kg"], mask) + pg(fut_s["MAOC_g_kg"] - base_s["MAOC_g_kg"], mask),
        }

    mb = pd.read_csv(SUMMARIES / "member_budgets.csv")
    rows = []; summary = {
        "training_MAT_p5": mat_p5, "training_MAT_p95": mat_p95,
        "n_cells": n, "n_cells_in_MAT_support": int(in_mat.sum()),
        "baseline_xgb_Pg": {p: pg(xgb_base[p]) for p in POOLS},
        "baseline_gam_Pg": {p: pg(gam_base[p]) for p in POOLS},
        "baseline_gam_noncollinear_Pg": {p: pg(gam_nc_base[p]) for p in POOLS},
        "by_gwl": {},
    }

    for gwl in (2.0, 4.0):
        ok = set(mb[(mb.ssp == "ssp585") & (mb.gwl == gwl) & (~mb.is_BCC.astype(bool))]["gcm"].astype(str))
        files = [f for f in sorted(CLIM_DIR.glob(f"clim_gwl{gwl}_*_ssp585.parquet"))
                 if f.name.split(f"clim_gwl{gwl}_")[1].split("_ssp585")[0] in ok]
        print(f"GWL {gwl}: {len(files)} GCMs", flush=True)
        acc = []
        for f in files:
            gcm = f.name.split(f"clim_gwl{gwl}_")[1].split("_ssp585")[0]
            fields = climate_fields_from_file(f, dom_all, dom)
            xgb_f = xgb_stocks(fields)
            gam_f = predict_stock_gam(gam_full, dom, n, bd, cf, frac, fields)
            gam_nc_f = predict_stock_gam(gam_nc, dom, n, bd, cf, frac, fields)
            rec = {"gwl": gwl, "gcm": gcm}
            for name, b, fut in [("xgb", xgb_base, xgb_f), ("gam", gam_base, gam_f),
                                 ("gam_noncollinear", gam_nc_base, gam_nc_f)]:
                for scope, mask in [("global", None), ("MAT_support", in_mat)]:
                    d = deltas(b, fut, mask)
                    for k, v in d.items():
                        rec[f"{name}_{scope}_{k}"] = v
            acc.append(rec); rows.append(rec)
            print(f"  {gcm}: XGB {rec['xgb_global_dSOC_Pg']:.1f} GAM {rec['gam_global_dSOC_Pg']:.1f} "
                  f"GAMnc {rec['gam_noncollinear_global_dSOC_Pg']:.1f}", flush=True)
        df = pd.DataFrame(acc)
        def ens(col):
            return {"mean": float(df[col].mean()), "median": float(df[col].median()),
                    "p2.5": float(df[col].quantile(0.025)), "p97.5": float(df[col].quantile(0.975)),
                    "n_neg": int((df[col] < 0).sum()), "n": int(len(df)),
                    "all_neg": bool((df[col] < 0).all())}
        block = {}
        for name in ("xgb", "gam", "gam_noncollinear"):
            for scope in ("global", "MAT_support"):
                for k in ("dPOC_Pg", "dMAOC_Pg", "dSOC_Pg"):
                    block[f"{name}_{scope}_{k}"] = ens(f"{name}_{scope}_{k}")
        block["both_global_SOC_loss"] = bool(block["xgb_global_dSOC_Pg"]["all_neg"] and block["gam_global_dSOC_Pg"]["all_neg"])
        block["both_MAT_support_SOC_loss"] = bool(block["xgb_MAT_support_dSOC_Pg"]["all_neg"] and block["gam_MAT_support_dSOC_Pg"]["all_neg"])
        summary["by_gwl"][str(gwl)] = block

    pd.DataFrame(rows).to_csv(OUT_CSV, index=False)
    summary["elapsed_s"] = time.time() - t0
    summary["note"] = ("Full-data no-BD XGB vs LinearGAM under joint CMIP6 climate. "
                       "GAM collinear matches 61_train predictors; noncollinear drops PET/AI/deficit. "
                       "SSP5-8.5, no BCC. Stocks use SoilGrids BD for conversion only.")
    OUT.write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary["by_gwl"], indent=1)[:3500])
    print("Wrote", OUT)


if __name__ == "__main__":
    main()
