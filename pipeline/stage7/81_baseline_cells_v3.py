#!/usr/bin/env python3
"""Stage-7: baseline (full-model) cell maps per layer for V3 figures.

Writes only to proj_revision_v3/ and summaries_v3/. Does not touch V1 paths.
Uses the same method-weighted predict path as 63_stream_project_nobd.py.
"""
from __future__ import annotations
import importlib.util, json, sys
from pathlib import Path
import numpy as np, pandas as pd

REV = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25")
sys.path.insert(0, str(REV / "pipeline"))
sys.path.insert(0, str(REV / "pipeline" / "stage7"))
spec = importlib.util.spec_from_file_location("P63", REV / "pipeline" / "stage7" / "63_stream_project_nobd.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
import revutil as U

meta = json.loads(P.META.read_text())
train = pd.read_csv(P.TRAIN)
method_prev = train["method"].value_counts(normalize=True).to_dict()
mask = pd.read_parquet(P.MASK)
dom = mask.loc[mask.domain_main].reset_index(drop=True)
n = len(dom)
assert n == 47808, n
frac = P.lc_fractions(dom)
area = dom.area_km2.to_numpy(float)
bd = [dom[f"sg_bdod_{lay}"].to_numpy(float) for lay, *_ in U.LAYERS]
cf = [dom[f"sg_cfvo_{lay}"].to_numpy(float) for lay, *_ in U.LAYERS]
thick = [th for *_, th in U.LAYERS]

Xdense, cols, clim_idx, n = P.build_template(dom, meta, method_prev)
Xnp = P.SparseX(Xdense, frac, n)
del Xdense


def predict_layers(model, smear, Xnp, n, bd, cf, thick, frac):
    """Cell stocks per layer and 0–30 cm, same method weighting as predict_stock."""
    pred = None
    for level, w in P.METHOD_W:
        P._set_method_onehot(Xnp, level)
        p = P._predict_conc(model, smear, Xnp)
        pred = p * w if pred is None else pred + p * w
    conc = pred.reshape(len(P.LCS), len(U.LAYERS), n)
    layers = {}
    tot = np.zeros(n, dtype=np.float64)
    for j, (lay, _a, _b, th) in enumerate(U.LAYERS):
        stock_k = conc[:, j, :] * bd[j] * th * (1.0 - cf[j] / 100.0) / 100.0
        cell = (frac.T * stock_k).sum(axis=0)
        layers[lay] = cell
        tot += cell
    # identity with 63 predict_stock
    chk, _ = P.predict_stock(model, smear, Xnp, n, bd, cf, thick, frac)
    assert np.allclose(chk, tot, atol=1e-12, rtol=0)
    return tot, layers


out = pd.DataFrame({
    "grid_idx_0p5": dom.grid_idx_0p5.to_numpy(),
    "lon": dom.lon.to_numpy(),
    "lat": dom.lat.to_numpy(),
    "area_km2": area,
    "veg_frac_used": frac.sum(1),
})
for pool, key in [("POC", "POC_g_kg"), ("MAOC", "MAOC_g_kg")]:
    m = P.load_model(meta["models"][key]["path"])
    sm = float(meta["models"][key]["smear"])
    tot, layers = predict_layers(m, sm, Xnp, n, bd, cf, thick, frac)
    for lay, arr in layers.items():
        out[f"{pool}_kgm2_{lay}"] = arr
    out[f"{pool}_kgm2_0_30"] = tot

out["fPOC_0_30"] = out.POC_kgm2_0_30 / (out.POC_kgm2_0_30 + out.MAOC_kgm2_0_30)
for lay, *_ in U.LAYERS:
    out[f"fPOC_{lay}"] = out[f"POC_kgm2_{lay}"] / (out[f"POC_kgm2_{lay}"] + out[f"MAOC_kgm2_{lay}"])

ph = pd.read_parquet(REV / "covariates" / "p_hm_baseline_static_0p5.parquet").set_index("grid_idx_0p5")
out["mineral_class"] = ph.loc[out.grid_idx_0p5, "mineral_class"].to_numpy()
out["p_HM"] = ph.loc[out.grid_idx_0p5, "p_HM_ito_wagai_topsoil"].to_numpy()
beta = np.where(out.mineral_class == "HM", 0.86, np.where(out.mineral_class == "LM", 0.48, np.nan))
cs = np.zeros(n)
for j, (lay, _a, _b, th) in enumerate(U.LAYERS):
    cs += dom[f"sg_cs_{lay}"].to_numpy(float) * bd[j] * th * (1.0 - cf[j] / 100.0) / 100.0
out["capacity_kgm2_0_30"] = beta * cs
out["saturation_0_30"] = out.MAOC_kgm2_0_30 / out.capacity_kgm2_0_30

aoa = pd.read_parquet(P.OUT_P / "aoa_fixed_support.parquet").set_index("grid_idx_0p5")
out["AOA_inside"] = aoa.loc[out.grid_idx_0p5, "AOA_inside"].to_numpy()
out["DI"] = aoa.loc[out.grid_idx_0p5, "DI"].to_numpy()
out["zone_climate"] = dom.zone_climate.to_numpy()
out["zone_lat"] = dom.zone_lat.to_numpy()

g = {
    "POC_Pg": float((out.POC_kgm2_0_30 * area).sum() * 1e-6),
    "MAOC_Pg": float((out.MAOC_kgm2_0_30 * area).sum() * 1e-6),
}
target = json.loads((P.OUT_S / "numbers_revision_v3.json").read_text())["baseline_full_model"]
print("baseline computed", g, "target", {k: target[k] for k in ("POC_Pg", "MAOC_Pg")})
assert abs(g["POC_Pg"] - target["POC_Pg"]) < 1e-6, (g, target)
assert abs(g["MAOC_Pg"] - target["MAOC_Pg"]) < 1e-6, (g, target)

dest = P.OUT_P / "baseline_cells_full_model.parquet"
out.to_parquet(dest, index=False)
print("wrote", dest, "n=", len(out))

# layer / zone summary
W = out.area_km2 * 1e-6
summary = {"source": str(dest), "baseline_Pg": g, "layers": {}, "zones": {}}
for L, *_ in U.LAYERS:
    p = float((out[f"POC_kgm2_{L}"] * W).sum())
    m = float((out[f"MAOC_kgm2_{L}"] * W).sum())
    summary["layers"][L] = {
        "POC_Pg": p, "MAOC_Pg": m, "fPOC_stock": p / (p + m),
        "fPOC_area": float((out[f"fPOC_{L}"] * out.area_km2).sum() / out.area_km2.sum()),
    }
tot_out = out.area_km2[~out.AOA_inside.astype(bool)].sum()
for z, d in out.groupby("zone_climate"):
    o = d.area_km2[~d.AOA_inside.astype(bool)].sum()
    summary["zones"][z] = {
        "area_Mkm2": float(d.area_km2.sum() / 1e6),
        "area_outside_AOA_Mkm2": float(o / 1e6),
        "frac_zone_outside_AOA": float(o / d.area_km2.sum()),
        "share_of_all_outside_AOA": float(o / tot_out),
    }
(P.OUT_S / "layer_zone.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
