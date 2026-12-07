#!/usr/bin/env python3
"""Stage-7 no-BD streaming projection. Writes under proj_revision_v3/, summaries_v3/.
Method = prevalence-weighted average of three hard one-hot predictions.
AOA = SHAP-weighted non-redundant features, plus 4 °C novelty.
Baseline is predicted once and reused. Land use and texture are held fixed.
"""
from __future__ import annotations

import gc, json, sys, time, resource
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7")
import revutil as U
from s7_config import MODELS, ENSEMBLES, PROJ, SUMMARIES, VALIDATION, patch_num, AOA_DROP
U = patch_num()

CLIM_DIR = Path("/workspace/topic1_TC/data/interim/v2")
WINDOWS = U.REV / "audit" / "gwl_dates_original_vs_cached.csv"
MASK = U.REV / "covariates" / "domain_mask_0p5.parquet"
META = MODELS / "xgb_full_meta.json"
TRAIN = U.REV / "covariates" / "training_table_main_exact1e6_complete.csv"
ENS = ENSEMBLES
OUT_P = PROJ
OUT_S = SUMMARIES
OUT_V = VALIDATION
for p in (OUT_P, OUT_S, OUT_V):
    p.mkdir(parents=True, exist_ok=True)

POOLS = ("POC_g_kg", "MAOC_g_kg")
LCS = U.LC_CLASSES  # Forest, Shrubland, Grassland, Cropland, Tundra
FRAC_COL = {
    "Forest": "lc_tree",
    "Shrubland": "lc_shrub_fixed",
    "Grassland": "lc_herb_fixed",
    "Cropland": "lc_crop",
    "Tundra": "lc_tundra_baseline",
}
# Pg C = sum(kg m-2 * km2) * 1e6 m2/km2 * 1e-12 Pg/kg
PG_SCALE = 1e-6
METHOD_IDX = {}
METHOD_W = []  # list of (level, weight)


def rss_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def load_model(path):
    m = xgb.XGBRegressor()
    m.load_model(str(path))
    return m


def lc_fractions(dom: pd.DataFrame) -> np.ndarray:
    """(n, 5) fractions 0-1, rescaled if the used classes sum over 1."""
    fr = np.column_stack([dom[FRAC_COL[k]].fillna(0).to_numpy(float) / 100.0 for k in LCS])
    fr = np.clip(fr, 0, None)
    s = fr.sum(axis=1)
    over = s > 1.0
    fr[over] = fr[over] / s[over, None]
    return fr


def build_template(dom, meta, method_prev):
    """Design matrix template: 15 blocks of n rows (5 lc × 3 layers)."""
    n = len(dom)
    rows = []
    for lc in LCS:
        for lay, top, bot, thick in U.LAYERS:
            rec = {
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
                "sg_bdod_interval_weighted": dom[f"sg_bdod_{lay}"].to_numpy(float),
                "sg_cfvo_interval_weighted": dom[f"sg_cfvo_{lay}"].to_numpy(float),
                "sg_clay_interval_weighted": dom[f"sg_clay_{lay}"].to_numpy(float),
                "sg_silt_interval_weighted": dom[f"sg_silt_{lay}"].to_numpy(float),
                "sg_sand_interval_weighted": dom[f"sg_sand_{lay}"].to_numpy(float),
                "sg_cs_interval_weighted": dom[f"sg_cs_{lay}"].to_numpy(float),
                "depth_top_cm": np.full(n, top),
                "depth_bot_cm": np.full(n, bot),
                "thickness_cm": np.full(n, thick),
                "method": np.full(n, next(iter(method_prev))),  # placeholder
                "landcover": np.full(n, lc),
            }
            rows.append(pd.DataFrame(rec))
    big = pd.concat(rows, axis=0, ignore_index=True)
    X, _ = U.design(big, dummy_cols=meta["dummy_cols"], feature_order=meta["features"])
    Xnp = X.to_numpy(np.float32, copy=True)
    cols = list(X.columns)
    # Method dummies are placeholders only. predict_stock sets a hard one-hot
    # for each scheme and averages with training prevalences (not fractional one-hots).
    METHOD_IDX.clear(); METHOD_W.clear()
    for c in cols:
        if c.startswith("method_"):
            METHOD_IDX[c] = cols.index(c)
    # preserve a stable order matching method_prev keys
    for level, w in method_prev.items():
        METHOD_W.append((level, float(w)))
    assert abs(sum(w for _, w in METHOD_W) - 1.0) < 1e-9, METHOD_W
    clim_idx = {k: cols.index(k) for k in
                ("clim_MAT", "clim_DTR", "clim_TSEAS", "clim_MAP", "clim_PSEAS",
                 "clim_PET", "moisture_deficit", "clim_AI")}
    return Xnp, cols, clim_idx, n


def set_climate(Xnp, clim_idx, fields, n):
    """Overwrite climate columns; fields are length-n arrays."""
    if isinstance(Xnp, SparseX):
        for name, arr in fields.items():
            Xnp.X[:, clim_idx[name]] = np.asarray(arr, np.float32)[Xnp.cell]
        return
    nblocks = Xnp.shape[0] // n
    for name, arr in fields.items():
        a = np.asarray(arr, np.float32)
        Xnp[:, clim_idx[name]] = np.tile(a, nblocks)


def climate_fields(mat, dtr, tseas, map_, pseas, pet):
    d = U.climate_from_fields(mat, dtr, tseas, map_, pseas, pet)
    return {k: d[k] for k in
            ("clim_MAT", "clim_DTR", "clim_TSEAS", "clim_MAP", "clim_PSEAS",
             "clim_PET", "moisture_deficit", "clim_AI")}, d["AI_usable_PET_gt_1"]


class SparseX:
    """Only (land-cover, cell) rows with fraction > 0 are predicted.

    Rows with zero fraction contribute frac*stock = 0 exactly, so cell stocks
    are identical to the dense computation; per-row XGB predictions do not
    depend on batch composition.
    """
    def __init__(self, Xfull, frac, n):
        L = len(U.LAYERS)
        keep = []
        for ki in range(len(LCS)):
            nz = np.nonzero(frac[:, ki] > 0)[0]
            for j in range(L):
                keep.append((ki * L + j) * n + nz)
        self.sel = np.concatenate(keep)
        self.X = np.ascontiguousarray(Xfull[self.sel])
        self.cell = self.sel % n
        self.nfull = Xfull.shape[0]


def _set_method_onehot(Xnp, level):
    """Hard one-hot for a single fractionation scheme (values in {0,1})."""
    X = Xnp.X if isinstance(Xnp, SparseX) else Xnp
    for col, j in METHOD_IDX.items():
        X[:, j] = np.float32(1.0 if col == f"method_{level}" else 0.0)


def _predict_conc(model, smear, Xnp):
    if isinstance(Xnp, SparseX):
        pred = np.zeros(Xnp.nfull, dtype=np.float64)
        pred[Xnp.sel] = U.inv_log(model.predict(Xnp.X), smear)
        return pred
    return U.inv_log(model.predict(Xnp), smear)


def predict_stock(model, smear, Xnp, n, bd, cf, thick, frac):
    """Return cell stock (kg C m-2). Method = prevalence-weighted average of three one-hot predictions."""
    pred = None
    for level, w in METHOD_W:
        _set_method_onehot(Xnp, level)
        p = _predict_conc(model, smear, Xnp)
        pred = p * w if pred is None else pred + p * w
    conc = pred.reshape(len(LCS), len(U.LAYERS), n)  # (lc, layer, cell)
    stock_k = np.zeros((len(LCS), n), dtype=np.float64)
    for j, (lay, _t, _b, th) in enumerate(U.LAYERS):
        stock_k += conc[:, j, :] * bd[j] * th * (1.0 - cf[j] / 100.0) / 100.0
    cell = (frac.T * stock_k).sum(axis=0)
    return cell, stock_k


def area_stock_fpoc(poc, maoc, area, veg_area):
    tot = poc + maoc
    with np.errstate(invalid="ignore", divide="ignore"):
        fpoc = np.where(tot > 0, poc / tot, np.nan)
    aw = float(np.nansum(fpoc * veg_area) / np.nansum(veg_area)) if np.nansum(veg_area) else None
    poc_pg = float(np.sum(poc * area) * PG_SCALE)
    maoc_pg = float(np.sum(maoc * area) * PG_SCALE)
    sw = (poc_pg / (poc_pg + maoc_pg)) if (poc_pg + maoc_pg) else None
    return {"POC_Pg": poc_pg, "MAOC_Pg": maoc_pg, "SOC_Pg": poc_pg + maoc_pg,
            "fPOC_area": aw, "fPOC_stock": sw}


def subset_budget(poc, maoc, area, veg_area, mask, prefix):
    if mask.sum() == 0:
        return {f"{prefix}_{k}": None for k in
                ("n", "area_Mkm2", "POC_Pg", "MAOC_Pg", "dPOC_Pg", "dMAOC_Pg")}
    # used for deltas when poc/maoc already are deltas, or for stocks
    out = {
        f"{prefix}_n": int(mask.sum()),
        f"{prefix}_area_Mkm2": float(area[mask].sum() / 1e6),
        f"{prefix}_veg_Mkm2": float(veg_area[mask].sum() / 1e6),
        f"{prefix}_POC_Pg": float(np.sum(poc[mask] * area[mask]) * PG_SCALE),
        f"{prefix}_MAOC_Pg": float(np.sum(maoc[mask] * area[mask]) * PG_SCALE),
    }
    return out


def load_boots(nboot):
    smears = pd.read_csv(ENS / "boot_smears.csv")
    models = {p: [] for p in POOLS}
    sm = {p: [] for p in POOLS}
    for b in range(nboot):
        for p in POOLS:
            models[p].append(load_model(ENS / f"xgb_{p}_boot{b:04d}.json"))
            sm[p].append(float(smears.loc[(smears.boot == b) & (smears.pool == p), "smear"].iloc[0]))
    return models, sm


def aoa_shap_weighted(dom, train, meta, shap_weights, climate_override=None):
    """SHAP-weighted 1-NN DI on non-redundant features.

    Features are standardized with training-site means/sds (baseline sites).
    Texture uses CS only (clay, silt, sand dropped). BD is not a feature.
    climate_override: dict of length-n arrays for climate columns (4 °C novelty).
    Threshold is always the 95th percentile of baseline leave-one-site-out DI.
    """
    tw = 5 + 10 + 15
    def wmean(df, prefix):
        return (df[f"{prefix}_0-5cm"] * 5 + df[f"{prefix}_5-15cm"] * 10 + df[f"{prefix}_15-30cm"] * 15) / tw

    grid_feat = pd.DataFrame({
        "clim_MAT": dom.clim_MAT, "clim_DTR": dom.clim_DTR, "clim_TSEAS": dom.clim_TSEAS,
        "clim_MAP": dom.clim_MAP, "clim_PSEAS": dom.clim_PSEAS, "clim_PET": dom.clim_PET,
        "moisture_deficit": dom.moisture_deficit, "clim_AI": dom.clim_AI, "elev": dom.elev,
        "sg_phh2o": wmean(dom, "sg_phh2o"),
        "sg_cfvo": wmean(dom, "sg_cfvo"),
        "sg_cs": wmean(dom, "sg_cs"),
    })
    if climate_override is not None:
        for k, arr in climate_override.items():
            if k in grid_feat.columns:
                grid_feat[k] = np.asarray(arr, float)
    t = train.rename(columns={
        "sg_phh2o_interval_weighted": "sg_phh2o",
        "sg_cfvo_interval_weighted": "sg_cfvo",
        "sg_cs_interval_weighted": "sg_cs",
    })
    cols = list(grid_feat.columns)
    # drop any residual banned names
    cols = [c for c in cols if c not in AOA_DROP]
    site = t.groupby("site_id")[cols].mean()
    ok = site.notna().all(axis=1)
    site = site.loc[ok]
    mu = site.mean()
    sd = site.std(ddof=1).replace(0, 1.0)
    Zs = ((site - mu) / sd).to_numpy(float)
    Zg = ((grid_feat[cols] - mu) / sd).to_numpy(float)
    # weights: SHAP mean |contrib| mapped onto these names; missing -> small epsilon
    w = np.array([float(shap_weights.get(c, 0.0)) for c in cols], dtype=float)
    if not np.isfinite(w).all() or w.sum() <= 0:
        w = np.ones(len(cols), dtype=float)
    w = np.maximum(w, 0.0)
    w = w / w.sum()
    sw = np.sqrt(w)
    Zs_w = Zs * sw
    Zg_w = Zg * sw
    n_s = len(Zs_w)
    d2 = ((Zs_w[:, None, :] - Zs_w[None, :, :]) ** 2).sum(axis=2)
    np.fill_diagonal(d2, np.inf)
    loo = np.sqrt(d2.min(axis=1))
    thr = float(np.quantile(loo, 0.95))
    di = np.empty(len(Zg_w))
    bs = 4000
    for i0 in range(0, len(Zg_w), bs):
        sl = Zg_w[i0:i0+bs]
        d = ((sl[:, None, :] - Zs_w[None, :, :]) ** 2).sum(axis=2)
        di[i0:i0+bs] = np.sqrt(d.min(axis=1))
    inside = di <= thr
    return {
        "threshold_q95_site_loo": thr,
        "n_sites_used": int(n_s),
        "n_inside": int(inside.sum()),
        "n_outside": int((~inside).sum()),
        "features": cols,
        "shap_weights": {c: float(w[i]) for i, c in enumerate(cols)},
        "di": di,
        "inside": inside,
        "note": "SHAP-weighted standardized Euclidean 1-NN; threshold = 95th percentile of site LOSO DI. CS is the sole texture axis. BD excluded. Support defined on baseline sites; climate_override used for novelty.",
    }


def shap_weights_for_aoa(train, meta):
    """Mean |SHAP| of the two full no-BD models, averaged, mapped to AOA feature names."""
    import xgboost as xgb
    X, _ = U.design(train, dummy_cols=meta["dummy_cols"], feature_order=meta["features"])
    acc = None
    for p in POOLS:
        booster = xgb.Booster()
        booster.load_model(meta["models"][p]["path"])
        sh = booster.predict(xgb.DMatrix(X.astype(float), feature_names=list(X.columns)), pred_contribs=True)[:, :-1]
        s = pd.Series(np.abs(sh).mean(0), index=X.columns)
        acc = s if acc is None else acc + s
    acc = acc / 2.0
    rename = {
        "sg_phh2o_interval_weighted": "sg_phh2o",
        "sg_cfvo_interval_weighted": "sg_cfvo",
        "sg_cs_interval_weighted": "sg_cs",
    }
    out = {}
    for k, v in acc.items():
        name = rename.get(k, k)
        if name.startswith("method_") or name.startswith("landcover_") or name.startswith("depth_"):
            continue
        if name in ("sg_clay_interval_weighted", "sg_silt_interval_weighted", "sg_sand_interval_weighted",
                    "sg_bdod_interval_weighted"):
            continue
        out[name] = out.get(name, 0.0) + float(v)
    return out



def compute_aoa_4c(dom, train, meta, shap_w, thr_baseline, inside_base, grid_idx, area, veg_area):
    """AOA under each SSP5-8.5 4 °C climate field, using the baseline LOSO threshold."""
    files = sorted(CLIM_DIR.glob("clim_gwl4.0_*_ssp585.parquet"))
    rows = []
    # map grid
    # climate files are on the 0.5° grid; align by grid_idx_0p5 if present, else lat/lon
    leave = []
    inside_stack = []
    gcms = []
    for f in files:
        # name clim_gwl4.0_{GCM}_ssp585.parquet
        gcm = f.name.split("clim_gwl4.0_")[1].split("_ssp585")[0]
        if gcm == "BCC-CSM2-MR":
            continue
        clim = pd.read_parquet(f)
        assert len(clim) == 216000, (f, len(clim))
        sl = clim.iloc[grid_idx]
        fields, usable = climate_fields(sl["MAT"], sl["DTR"], sl["TSEAS"], sl["MAP"], sl["PSEAS"], sl["PET"])
        rec = aoa_shap_weighted(dom, train, meta, shap_w, climate_override=fields)
        # force the baseline threshold (do not retune on future climate)
        rec["inside"] = rec["di"] <= thr_baseline
        rec["n_inside"] = int(rec["inside"].sum())
        rec["n_outside"] = int((~rec["inside"]).sum())
        base_in = inside_base
        contr = base_in & (~rec["inside"])
        rows.append({
            "gcm": gcm,
            "n_inside": rec["n_inside"],
            "area_inside_km2": float(area[rec["inside"]].sum()),
            "veg_area_inside_km2": float(veg_area[rec["inside"]].sum()),
            "n_leave_baseline_inside": int(contr.sum()),
            "area_leave_km2": float(area[contr].sum()),
            "frac_baseline_inside_leaving": float(contr.sum() / base_in.sum()) if base_in.sum() else None,
            "area_inside_over_baseline": float(area[rec["inside"]].sum() / area[base_in].sum()) if area[base_in].sum() else None,
        })
        inside_stack.append(rec["inside"])
        gcms.append(gcm)
        print(f"  AOA 4C {gcm}: inside {rec['n_inside']} leave_frac={rows[-1]['frac_baseline_inside_leaving']}", flush=True)
    tab = pd.DataFrame(rows)
    out = {"n_gcm": int(len(tab)), "gcms": gcms, "threshold_used": float(thr_baseline)}
    if len(tab):
        out["frac_leaving_mean"] = float(tab.frac_baseline_inside_leaving.mean())
        out["frac_leaving_min"] = float(tab.frac_baseline_inside_leaving.min())
        out["frac_leaving_max"] = float(tab.frac_baseline_inside_leaving.max())
        out["area_ratio_mean"] = float(tab.area_inside_over_baseline.mean())
        out["area_ratio_min"] = float(tab.area_inside_over_baseline.min())
        out["area_ratio_max"] = float(tab.area_inside_over_baseline.max())
        stack = np.stack(inside_stack, 0)
        out["n_cells_inside_all_gcms"] = int(stack.all(0).sum())
        out["n_cells_inside_any_gcm"] = int(stack.any(0).sum())
        # persist per-cell agreement
        cell = pd.DataFrame({
            "grid_idx_0p5": grid_idx,
            "AOA_inside_baseline": inside_base,
            "n_gcm_inside_4C": stack.sum(0).astype(np.int16),
            "inside_all_4C": stack.all(0),
        })
        U.assert_rev_path(OUT_P / "aoa_4C_ssp585_cell.parquet")
        cell.to_parquet(OUT_P / "aoa_4C_ssp585_cell.parquet", index=False)
    out["table"] = tab
    return out


def main():
    t_all = time.perf_counter()
    meta = json.loads(META.read_text())
    train = pd.read_csv(TRAIN)
    method_prev = train["method"].value_counts(normalize=True).to_dict()
    windows = pd.read_csv(WINDOWS)
    mask = pd.read_parquet(MASK)
    # main domain only
    dom = mask.loc[mask["domain_main"]].reset_index(drop=True)
    n = len(dom)
    assert n == 47808, n
    grid_idx = dom["grid_idx_0p5"].to_numpy(int)
    area = dom["area_km2"].to_numpy(float)
    frac = lc_fractions(dom)
    veg_area = frac.sum(axis=1) * area
    bd = [dom[f"sg_bdod_{lay}"].to_numpy(float) for lay, *_ in U.LAYERS]
    cf = [dom[f"sg_cfvo_{lay}"].to_numpy(float) for lay, *_ in U.LAYERS]
    thick = [th for *_, th in U.LAYERS]

    # NBOOT from ensembles
    boot_meta = json.loads((ENS / "boot_meta.json").read_text())
    nboot = int(boot_meta["NBOOT"])
    print(f"domain n={n} NBOOT={nboot} building template", flush=True)

    Xdense, cols, clim_idx, n = build_template(dom, meta, method_prev)
    Xnp = SparseX(Xdense, frac, n)
    del Xdense
    print(f"sparse rows {len(Xnp.sel)} of {Xnp.nfull}", flush=True)
    # baseline climate already in template
    full = {p: load_model(meta["models"][p]["path"]) for p in POOLS}
    smear_full = {p: float(meta["models"][p]["smear"]) for p in POOLS}

    # Baseline stocks (full model)
    poc_b, poc_k_b = predict_stock(full["POC_g_kg"], smear_full["POC_g_kg"], Xnp, n, bd, cf, thick, frac)
    maoc_b, maoc_k_b = predict_stock(full["MAOC_g_kg"], smear_full["MAOC_g_kg"], Xnp, n, bd, cf, thick, frac)
    base_glob = area_stock_fpoc(poc_b, maoc_b, area, veg_area)
    print("baseline global", base_glob, flush=True)

    # Δ=0 clone check
    poc_c, _ = predict_stock(full["POC_g_kg"], smear_full["POC_g_kg"], Xnp, n, bd, cf, thick, frac)
    maoc_c, _ = predict_stock(full["MAOC_g_kg"], smear_full["MAOC_g_kg"], Xnp, n, bd, cf, thick, frac)
    d0_poc = float(np.nanmax(np.abs(poc_c - poc_b)))
    d0_maoc = float(np.nanmax(np.abs(maoc_c - maoc_b)))
    print(f"clone Δ max |dPOC|={d0_poc} |dMAOC|={d0_maoc}", flush=True)
    if d0_poc != 0.0 or d0_maoc != 0.0:
        # allow tiny float noise only
        if d0_poc > 0 or d0_maoc > 0:
            print("WARNING: clone not exact zero", flush=True)

    # Algebraic capacity check (fixed C): Δdeficit + ΔMAOC == 0
    C = maoc_b + 1.0  # any fixed field; not a scientific capacity estimate
    def_b = C - maoc_b
    def_c = C - maoc_c
    ident = float(np.nanmax(np.abs((def_c - def_b) + (maoc_c - maoc_b))))

    # AOA on baseline support (SHAP-weighted, non-redundant)
    print("computing SHAP-weighted AOA", flush=True)
    shap_w = shap_weights_for_aoa(train, meta)
    aoa = aoa_shap_weighted(dom, train, meta, shap_w)
    aoa["shap_raw_mean_abs"] = shap_w
    aoa["area_inside_km2"] = float(area[aoa["inside"]].sum())
    aoa["area_outside_km2"] = float(area[~aoa["inside"]].sum())
    aoa["veg_area_inside_km2"] = float(veg_area[aoa["inside"]].sum())
    aoa["veg_area_outside_km2"] = float(veg_area[~aoa["inside"]].sum())
    aoa_mask = aoa["inside"]
    # persist AOA mask only (not DI-as-loss)
    aoa_df = pd.DataFrame({
        "grid_idx_0p5": grid_idx, "lon": dom.lon, "lat": dom.lat,
        "area_km2": area, "veg_area_km2": veg_area,
        "DI": aoa["di"], "AOA_inside": aoa["inside"],
        "zone_lat": dom.zone_lat, "zone_climate": dom.zone_climate,
    })
    U.assert_rev_path(OUT_P / "aoa_fixed_support.parquet")
    aoa_df.to_parquet(OUT_P / "aoa_fixed_support.parquet", index=False)
    di = aoa.pop("di"); inside = aoa.pop("inside")  # don't dump arrays into json later

    # 4 °C climate-novelty AOA (SSP5-8.5 members that reach 4 °C), same threshold/weights/site stats
    print("computing 4 °C AOA novelty", flush=True)
    aoa_4c = compute_aoa_4c(dom, train, meta, shap_w, aoa["threshold_q95_site_loo"], inside, grid_idx, area, veg_area)
    aoa["aoa_4C_ssp585"] = {k: aoa_4c[k] for k in aoa_4c if k != "table"}
    if aoa_4c.get("table") is not None:
        U.assert_rev_path(OUT_P / "aoa_4C_ssp585_by_gcm.parquet")
        aoa_4c["table"].to_parquet(OUT_P / "aoa_4C_ssp585_by_gcm.parquet", index=False)

    # ---------- subsets for per-boot / full-model summaries ----------
    zone_lat = dom.zone_lat.to_numpy()
    zone_clim = dom.zone_climate.to_numpy()
    SUBS = {"legacy_like": dom.domain_legacy_like.to_numpy(bool),
            "strict_water": dom.domain_strict_water.to_numpy(bool),
            "AOA_in": aoa_mask, "AOA_out": ~aoa_mask}
    for z in sorted(set(zone_clim)):
        SUBS[f"clim_{z}"] = zone_clim == z
    for z in sorted(set(zone_lat)):
        SUBS[f"lat_{z}"] = zone_lat == z

    def flat_summary(p0, m0, p1, m1, pk0, mk0, pk1, mk1, v):
        """Pg C stocks for baseline/future on valid cells; global, subsets, land cover."""
        a = area
        out = {}
        s0 = area_stock_fpoc(p0[v], m0[v], a[v], veg_area[v])
        s1 = area_stock_fpoc(p1[v], m1[v], a[v], veg_area[v])
        for k in ("POC_Pg", "MAOC_Pg", "fPOC_area", "fPOC_stock"):
            out[f"g_base_{k}"] = s0[k]; out[f"g_fut_{k}"] = s1[k]
        for name, msk in SUBS.items():
            mm = v & msk
            out[f"{name}_base_POC_Pg"] = float(np.sum(p0[mm] * a[mm]) * PG_SCALE)
            out[f"{name}_base_MAOC_Pg"] = float(np.sum(m0[mm] * a[mm]) * PG_SCALE)
            out[f"{name}_fut_POC_Pg"] = float(np.sum(p1[mm] * a[mm]) * PG_SCALE)
            out[f"{name}_fut_MAOC_Pg"] = float(np.sum(m1[mm] * a[mm]) * PG_SCALE)
        if pk0 is not None:
            for ki, lc in enumerate(LCS):
                ak = frac[v, ki] * a[v]
                out[f"lc_{lc}_base_POC_Pg"] = float(np.sum(pk0[ki][v] * ak) * PG_SCALE)
                out[f"lc_{lc}_base_MAOC_Pg"] = float(np.sum(mk0[ki][v] * ak) * PG_SCALE)
                out[f"lc_{lc}_fut_POC_Pg"] = float(np.sum(pk1[ki][v] * ak) * PG_SCALE)
                out[f"lc_{lc}_fut_MAOC_Pg"] = float(np.sum(mk1[ki][v] * ak) * PG_SCALE)
        return out

    # ---------- bootstrap models and baselines ----------
    print("loading boots", flush=True)
    boot_models, boot_smears = load_boots(nboot)
    boot_poc_b = np.zeros((nboot, n), dtype=np.float32)  # same dtype as run1
    boot_maoc_b = np.zeros((nboot, n), dtype=np.float32)
    boot_pk_b = np.zeros((nboot, len(LCS), n), dtype=np.float32)
    boot_mk_b = np.zeros((nboot, len(LCS), n), dtype=np.float32)
    for b in range(nboot):
        boot_poc_b[b], k1 = predict_stock(boot_models["POC_g_kg"][b], boot_smears["POC_g_kg"][b], Xnp, n, bd, cf, thick, frac)
        boot_maoc_b[b], k2 = predict_stock(boot_models["MAOC_g_kg"][b], boot_smears["MAOC_g_kg"][b], Xnp, n, bd, cf, thick, frac)
        boot_pk_b[b] = k1; boot_mk_b[b] = k2
        if (b + 1) % 50 == 0:
            print(f"  baseline boot {b+1}/{nboot} rss={rss_mb():.0f}", flush=True)
    boot_base_glob = [float(np.sum(boot_poc_b[b] * area) * PG_SCALE) for b in range(nboot)]
    print(f"boot baseline POC Pg mean={np.mean(boot_base_glob):.6f} first={boot_base_glob[0]:.9f}", flush=True)

    # ---------- member inventory ----------
    files = sorted(CLIM_DIR.glob("clim_gwl*.parquet"))
    members = []
    for f in files:
        info = U.parse_clim_filename(f.name)
        if not info:
            continue
        w = windows[(windows.gwl == info["gwl"]) & (windows.gcm == info["gcm"]) & (windows.ssp == info["ssp"])]
        rec = {**info, "path": str(f)}
        if len(w):
            wr = w.iloc[0]
            rec.update({
                "centre_clim2090_or_cached": float(wr["centre"]),
                "centre_true": float(wr["actual_window_centre"]),
                "clipped_centre": bool(wr["clipped_centre"]),
                "start_year": int(wr["start_year"]),
                "end_year": int(wr["end_year"]),
                "ensemble": str(wr["ensemble"]),
            })
        else:
            rec.update({k: None for k in ("centre_clim2090_or_cached", "centre_true", "clipped_centre",
                                          "start_year", "end_year", "ensemble")})
        rec["tag"] = f"{rec['ssp']}_{rec['gwl']}_{rec['gcm']}"
        members.append(rec)
    members.sort(key=lambda r: (0 if r["ssp"] == "ssp585" else 1, r["gwl"], r["gcm"]))
    canonical_order = [m["tag"] for m in members]
    print(f"n members cached={len(members)}", flush=True)

    present = defaultdict(list)
    for m in members:
        present[(m["ssp"], m["gwl"])].append(m["gcm"])
    all_gcms = sorted({m["gcm"] for m in members})
    completeness = {}
    for ssp in ("ssp585", "ssp245"):
        for gwl in (1.5, 2.0, 3.0, 4.0):
            have = sorted(present.get((ssp, gwl), []))
            miss = [g for g in all_gcms if g not in have]
            completeness[f"{ssp}_{gwl}"] = {
                "n_have": len(have), "have": have, "n_missing": len(miss), "missing": miss,
                "note": ("sensitivity only; do not stitch into a continuous main conclusion"
                         if (ssp == "ssp245" and gwl >= 3.0) or (ssp == "ssp585" and gwl == 4.0 and miss)
                         else "main" if ssp == "ssp585" else "sensitivity scenario"),
            }

    def pack_member(tag, poc, maoc, poc0, maoc0, valid, extras=None):
        v = valid
        a, va = area, veg_area
        st0 = area_stock_fpoc(poc0[v], maoc0[v], a[v], va[v])
        st1 = area_stock_fpoc(poc[v], maoc[v], a[v], va[v])
        row = {
            "tag": tag,
            "n_valid": int(v.sum()),
            "n_dropped_nonfinite_climate": int((~v).sum()),
            "area_valid_Mkm2": float(a[v].sum() / 1e6),
            "veg_area_valid_Mkm2": float(va[v].sum() / 1e6),
            **{f"base_{k}": st0[k] for k in st0},
            **{f"fut_{k}": st1[k] for k in st1},
            "dPOC_Pg": st1["POC_Pg"] - st0["POC_Pg"],
            "dMAOC_Pg": st1["MAOC_Pg"] - st0["MAOC_Pg"],
            "dSOC_Pg": st1["SOC_Pg"] - st0["SOC_Pg"],
            "rel_POC": (st1["POC_Pg"] - st0["POC_Pg"]) / st0["POC_Pg"] if st0["POC_Pg"] else None,
            "rel_MAOC": (st1["MAOC_Pg"] - st0["MAOC_Pg"]) / st0["MAOC_Pg"] if st0["MAOC_Pg"] else None,
            "rel_SOC": (st1["SOC_Pg"] - st0["SOC_Pg"]) / st0["SOC_Pg"] if st0["SOC_Pg"] else None,
            "dfPOC_area": st1["fPOC_area"] - st0["fPOC_area"],
            "dfPOC_stock": st1["fPOC_stock"] - st0["fPOC_stock"],
        }
        dsoc = row["dSOC_Pg"]
        row["share_of_dSOC_from_POC"] = row["dPOC_Pg"] / dsoc if dsoc else None
        row["share_of_dSOC_from_MAOC"] = row["dMAOC_Pg"] / dsoc if dsoc else None
        dp, dm = (poc - poc0), (maoc - maoc0)
        # legacy-compatible column names (note: lat/climate 'boreal_polar' collide; use x_ columns instead)
        for z in sorted(set(zone_lat)):
            row.update(subset_budget(dp, dm, a, va, v & (zone_lat == z), f"d_{z}"))
        for z in sorted(set(zone_clim)):
            row.update(subset_budget(dp, dm, a, va, v & (zone_clim == z), f"d_{z}"))
        row.update(subset_budget(dp, dm, a, va, v & aoa_mask, "d_AOA_in"))
        row.update(subset_budget(dp, dm, a, va, v & (~aoa_mask), "d_AOA_out"))
        if extras:
            row.update(extras)
        return row

    def read_future(path):
        c = pd.read_parquet(path)
        assert len(c) == 216000
        sl = c.iloc[grid_idx]
        fields, usable = climate_fields(sl["MAT"], sl["DTR"], sl["TSEAS"], sl["MAP"], sl["PSEAS"], sl["PET"])
        valid = np.asarray(usable) & np.all(np.column_stack([np.isfinite(fields[k]) for k in fields]), axis=1)
        return fields, valid

    MEMDIR = OUT_P / "members"; BOOTDIR = OUT_P / "boot_globals"
    MEMDIR.mkdir(exist_ok=True); BOOTDIR.mkdir(exist_ok=True)
    run1_path = OUT_S / "member_budgets_run1_DO_NOT_USE_V1.csv"  # never read V1 run1
    run1 = pd.read_csv(run1_path).set_index("tag") if run1_path.exists() else pd.DataFrame()
    part_path = OUT_S / "member_budgets_partial.csv"
    part = pd.read_csv(part_path) if part_path.exists() else pd.DataFrame()
    done2 = set(part["tag"]) if len(part) else set()
    budgets = part.to_dict("records") if len(part) else []
    verify = []
    # run1 members go last (backfill of per-boot globals)
    order = [m for m in members if m["tag"] not in run1.index] + [m for m in members if m["tag"] in run1.index]
    acc = defaultdict(lambda: {"poc": [], "maoc": [], "gcm": []})
    t_proj = time.perf_counter()
    n_new = 0
    for i, mem in enumerate(order):
        tag = mem["tag"]; key = (mem["ssp"], mem["gwl"])
        cell_path = MEMDIR / f"{tag}_cell_delta.parquet"
        boot_path = BOOTDIR / f"{tag}.parquet"
        if tag in done2 and cell_path.exists() and boot_path.exists():
            cd = pd.read_parquet(cell_path)
            acc[key]["poc"].append((cd.dPOC_kgm2.to_numpy(float), cd.valid.to_numpy(bool), mem["gcm"]))
            acc[key]["maoc"].append((cd.dMAOC_kgm2.to_numpy(float), cd.valid.to_numpy(bool), mem["gcm"]))
            continue
        fields, valid = read_future(mem["path"])
        set_climate(Xnp, clim_idx, fields, n)
        poc_f, poc_k_f = predict_stock(full["POC_g_kg"], smear_full["POC_g_kg"], Xnp, n, bd, cf, thick, frac)
        maoc_f, maoc_k_f = predict_stock(full["MAOC_g_kg"], smear_full["MAOC_g_kg"], Xnp, n, bd, cf, thick, frac)
        extras = {}
        for ki, lc in enumerate(LCS):
            a_k = frac[:, ki] * area
            extras[f"lc_{lc}_area_Mkm2"] = float(a_k[valid].sum() / 1e6)
            extras[f"lc_{lc}_dPOC_Pg"] = float(np.sum((poc_k_f[ki] - poc_k_b[ki])[valid] * a_k[valid]) * PG_SCALE)
            extras[f"lc_{lc}_dMAOC_Pg"] = float(np.sum((maoc_k_f[ki] - maoc_k_b[ki])[valid] * a_k[valid]) * PG_SCALE)
        row = pack_member(tag, poc_f, maoc_f, poc_b, maoc_b, valid, extras)
        row.update({k: mem[k] for k in ("gwl", "gcm", "ssp", "centre_true", "centre_clim2090_or_cached",
                                         "clipped_centre", "start_year", "end_year", "ensemble")})
        row["is_BCC"] = mem["gcm"] == "BCC-CSM2-MR"
        fs = flat_summary(poc_b, maoc_b, poc_f, maoc_f, poc_k_b, maoc_k_b, poc_k_f, maoc_k_f, valid)
        row.update({f"x_{k}": v for k, v in fs.items()})
        # per-member cell deltas (full model) for maps / domain sensitivity
        cd = pd.DataFrame({"grid_idx_0p5": grid_idx, "dPOC_kgm2": (poc_f - poc_b).astype(np.float32),
                           "dMAOC_kgm2": (maoc_f - maoc_b).astype(np.float32), "valid": valid})
        U.assert_rev_path(cell_path); cd.to_parquet(cell_path, index=False)
        # bootstrap: per-boot global/subset/LC sums (no maps)
        brow = []
        for b in range(nboot):
            p_f, pk = predict_stock(boot_models["POC_g_kg"][b], boot_smears["POC_g_kg"][b], Xnp, n, bd, cf, thick, frac)
            m_f, mk = predict_stock(boot_models["MAOC_g_kg"][b], boot_smears["MAOC_g_kg"][b], Xnp, n, bd, cf, thick, frac)
            r = flat_summary(boot_poc_b[b], boot_maoc_b[b], p_f, m_f,
                             boot_pk_b[b].astype(np.float64), boot_mk_b[b].astype(np.float64), pk, mk, valid)
            r["boot"] = b
            brow.append(r)
        bdf = pd.DataFrame(brow)
        U.assert_rev_path(boot_path); bdf.to_parquet(boot_path, index=False)
        dP = bdf.g_fut_POC_Pg - bdf.g_base_POC_Pg
        dM = bdf.g_fut_MAOC_Pg - bdf.g_base_MAOC_Pg
        arrs = {"dPOC_Pg": dP, "dMAOC_Pg": dM, "rel_POC": dP / bdf.g_base_POC_Pg, "rel_MAOC": dM / bdf.g_base_MAOC_Pg,
                "dfPOC_area": bdf.g_fut_fPOC_area - bdf.g_base_fPOC_area,
                "dfPOC_stock": bdf.g_fut_fPOC_stock - bdf.g_base_fPOC_stock}
        for name, arr in arrs.items():
            arr = arr.to_numpy(float)
            for q, lab in ((2.5, "p2.5"), (10, "p10"), (50, "p50"), (90, "p90"), (97.5, "p97.5")):
                row[f"boot_{name}_{lab}"] = float(np.nanpercentile(arr, q))
        # reproducibility check against run1 (interrupted run)
        if tag in run1.index:
            o = run1.loc[tag]
            chk = {"tag": tag,
                   "abs_diff_dPOC_full": abs(row["dPOC_Pg"] - float(o["dPOC_Pg"])),
                   "abs_diff_dMAOC_full": abs(row["dMAOC_Pg"] - float(o["dMAOC_Pg"])),
                   "abs_diff_boot_dPOC_p10": abs(row["boot_dPOC_Pg_p10"] - float(o["boot_dPOC_Pg_p10"])),
                   "abs_diff_boot_dPOC_p50": abs(row["boot_dPOC_Pg_p50"] - float(o["boot_dPOC_Pg_p50"])),
                   "abs_diff_boot_dMAOC_p90": abs(row["boot_dMAOC_Pg_p90"] - float(o["boot_dMAOC_Pg_p90"]))}
            verify.append(chk)
            U.dump_json(OUT_V / "resume_reproducibility_vs_run1.json", verify)
        budgets.append(row); n_new += 1
        acc[key]["poc"].append((poc_f - poc_b, valid, mem["gcm"]))
        acc[key]["maoc"].append((maoc_f - maoc_b, valid, mem["gcm"]))
        pd.DataFrame(budgets).to_csv(part_path, index=False)
        print(f"  member {i+1}/{len(order)} {tag} dPOC={row['dPOC_Pg']:.3f} dMAOC={row['dMAOC_Pg']:.3f} "
              f"wall={time.perf_counter()-t_all:.0f}s rss={rss_mb():.0f}MB"
              + (" [run1 recheck]" if tag in run1.index else ""), flush=True)

    # final budgets in canonical order
    bud_df = pd.DataFrame(budgets)
    bud_df["__o"] = bud_df["tag"].map({t: k for k, t in enumerate(canonical_order)})
    bud_df = bud_df.sort_values("__o").drop(columns="__o")
    assert len(bud_df) == len(members), (len(bud_df), len(members))
    U.assert_rev_path(OUT_S / "member_budgets.csv")
    bud_df.to_csv(OUT_S / "member_budgets.csv", index=False)
    budgets = bud_df.to_dict("records")

    # ensemble-mean / percentile maps from paired deltas (members, not boots)
    map_rows = []
    ens_summaries = []
    for (ssp, gwl), pack in acc.items():
        # common valid across members
        v_all = np.ones(n, dtype=bool)
        for arr, valid, gcm in pack["poc"]:
            v_all &= valid
        mats_p = np.column_stack([arr for arr, valid, gcm in pack["poc"]])
        mats_m = np.column_stack([arr for arr, valid, gcm in pack["maoc"]])
        # where a member is invalid, set nan
        for j, (arr, valid, gcm) in enumerate(pack["poc"]):
            mats_p[~valid, j] = np.nan
            mats_m[~valid, j] = np.nan
        p_mean = np.nanmean(mats_p, axis=1)
        m_mean = np.nanmean(mats_m, axis=1)
        p_p10 = np.nanpercentile(mats_p, 10, axis=1)
        p_p50 = np.nanpercentile(mats_p, 50, axis=1)
        p_p90 = np.nanpercentile(mats_p, 90, axis=1)
        m_p10 = np.nanpercentile(mats_m, 10, axis=1)
        m_p50 = np.nanpercentile(mats_m, 50, axis=1)
        m_p90 = np.nanpercentile(mats_m, 90, axis=1)
        out = pd.DataFrame({
            "grid_idx_0p5": grid_idx, "lon": dom.lon, "lat": dom.lat,
            "area_km2": area, "veg_area_km2": veg_area,
            "dPOC_mean": p_mean, "dPOC_p10": p_p10, "dPOC_p50": p_p50, "dPOC_p90": p_p90,
            "dMAOC_mean": m_mean, "dMAOC_p10": m_p10, "dMAOC_p50": m_p50, "dMAOC_p90": m_p90,
            "n_members_finite": np.isfinite(mats_p).sum(axis=1),
            "AOA_inside": aoa_mask, "zone_lat": zone_lat, "zone_climate": zone_clim,
        })
        path = OUT_P / f"paired_delta_percentiles_{ssp}_gwl{gwl}.parquet"
        U.assert_rev_path(path)
        out.to_parquet(path, index=False)
        map_rows.append(str(path))
        # ensemble summary using member budgets (equal member weight)
        sub = [r for r in budgets if r["ssp"] == ssp and r["gwl"] == gwl]
        def ens(key, exclude_bcc=False):
            xs = [r[key] for r in sub if r[key] is not None and (not exclude_bcc or not r["is_BCC"])]
            if not xs:
                return None
            a = np.array(xs, float)
            return {"n": int(len(a)), "mean": float(np.mean(a)), "p10": float(np.percentile(a, 10)),
                    "p50": float(np.percentile(a, 50)), "p90": float(np.percentile(a, 90)),
                    "min": float(np.min(a)), "max": float(np.max(a))}
        rec = {
            "ssp": ssp, "gwl": gwl, "n_members": len(sub),
            "gcms": [r["gcm"] for r in sub],
            "missing": completeness[f"{ssp}_{gwl}"]["missing"],
            "note": completeness[f"{ssp}_{gwl}"]["note"],
            "path_percentile_map": str(path),
            "ensemble": {k: ens(k) for k in
                         ("dPOC_Pg", "dMAOC_Pg", "dSOC_Pg", "rel_POC", "rel_MAOC", "rel_SOC",
                          "dfPOC_area", "dfPOC_stock", "share_of_dSOC_from_POC", "share_of_dSOC_from_MAOC",
                          "d_AOA_in_POC_Pg", "d_AOA_in_MAOC_Pg", "d_AOA_out_POC_Pg", "d_AOA_out_MAOC_Pg")},
            "ensemble_noBCC": {k: ens(k, True) for k in ("dPOC_Pg", "dMAOC_Pg", "dSOC_Pg", "rel_POC", "rel_MAOC")},
        }
        ens_summaries.append(rec)
        del mats_p, mats_m
        gc.collect()

    # diagnostic preview (not a final main figure) for ssp585 2C
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        p = OUT_P / "paired_delta_percentiles_ssp585_gwl2.0.parquet"
        if p.exists():
            d = pd.read_parquet(p)
            fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
            for a, col, title in ((ax[0], "dPOC_mean", "ΔPOC (kg C m$^{-2}$), member mean — diagnostic"),
                                   (ax[1], "dMAOC_mean", "ΔMAOC (kg C m$^{-2}$), member mean — diagnostic")):
                sc = a.scatter(d.lon, d.lat, c=d[col], s=0.2, cmap="RdBu_r",
                               vmin=np.nanpercentile(d[col], 2), vmax=np.nanpercentile(d[col], 98))
                fig.colorbar(sc, ax=a, shrink=0.8)
                a.set_title(title, fontsize=9)
                a.set_xlim(-180, 180); a.set_ylim(-60, 90)
                a.set_xlabel("lon"); a.set_ylabel("lat")
            fig.tight_layout()
            fp = OUT_V / "diag_preview_delta_ssp585_gwl2.png"
            U.assert_rev_path(fp)
            fig.savefig(fp, dpi=110)
            plt.close()
            preview = str(fp)
        else:
            preview = None
    except Exception as e:
        preview = repr(e)

    # unit check record
    unit_check = {
        "concentration": "g/kg (interval mean, three layers then integrated)",
        "bdod": "g/cm3 (SoilGrids bdod/100 already applied in grid)",
        "cfvo": "vol% (SoilGrids cfvo/10 already applied)",
        "stock_formula": "sum_layers conc_g_kg * bd * thick_cm * (1-cfvo/100) / 100  -> kg C m-2",
        "Pg_formula": "sum(stock_kgm2 * area_km2) * 1e-6",
        "lc_fractions": "percent 0-100 in mask; converted /100 and rescaled if sum>1; land-use budgets use frac*cell area, not dominant-label area",
        "clone_delta_max_abs_kgm2": {"POC": d0_poc, "MAOC": d0_maoc},
        "capacity_identity_max_abs_kgm2": ident,
        "capacity_note": "Δdeficit+ΔMAOC=0 is algebraic for any fixed capacity field; checked with C=MAOC_baseline+1. Not an independent sink finding.",
    }

    aoa_json = {k: aoa[k] for k in aoa if k not in ("di", "inside")}
    summary = {
        "generated_local": datetime.now().isoformat(timespec="seconds"),
        "timezone": "Asia/Shanghai (UTC+8)",
        "NBOOT": nboot,
        "n_domain": n,
        "area_domain_Mkm2": float(area.sum() / 1e6),
        "veg_weighted_area_Mkm2": float(veg_area.sum() / 1e6),
        "baseline_full_model": base_glob,
        "clone_check": unit_check["clone_delta_max_abs_kgm2"],
        "capacity_identity_max_abs": ident,
        "AOA": aoa_json,
        "method_prevalence_fixed": method_prev,
        "completeness": completeness,
        "ensemble_summaries": ens_summaries,
        "unit_check": unit_check,
        "paths": {
            "member_budgets": str(OUT_S / "member_budgets.csv"),
            "aoa": str(OUT_P / "aoa_fixed_support.parquet"),
            "percentile_maps": map_rows,
            "diagnostic_preview": preview,
        },
        "resource": {"wall_s": time.perf_counter() - t_all, "rss_mb": rss_mb(),
                     "projection_only_s": time.perf_counter() - t_proj},
        "notes": [
            "Main scenario is SSP5-8.5; SSP2-4.5 is sensitivity.",
            "SSP2-4.5 3°C and 4°C have missing members and must not be stitched into a continuous main conclusion.",
            "GWL centres keep both actual_window_centre (true, may be 2091) and cached/clim centre (may be 2090).",
            "Map percentiles are from paired member deltas, not unpaired baselines vs futures.",
            "AOA area is not converted to carbon loss. Inside/outside losses are paired Δ on the fixed support.",
            "Two-pool loss shares are not clipped to 1:1.",
            "BCC-CSM2-MR is retained; ensemble_noBCC is a sensitivity only.",
            "65055 predictable cells are not the study domain; the frozen mineral mask is.",
        ],
    }
    U.dump_json(OUT_S / "projection_summary.json", summary)
    print(json.dumps({
        "NBOOT": nboot,
        "n_members": len(budgets),
        "clone": unit_check["clone_delta_max_abs_kgm2"],
        "identity": ident,
        "AOA_inside_n": aoa_json["n_inside"],
        "wall_s": summary["resource"]["wall_s"],
        "rss_mb": summary["resource"]["rss_mb"],
        "ssp585_2C": next((e for e in ens_summaries if e["ssp"]=="ssp585" and e["gwl"]==2.0), None),
    }, indent=2, default=U.jdefault), flush=True)


if __name__ == "__main__":
    main()
