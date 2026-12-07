#!/usr/bin/env python3
"""Freeze baseline-static p_HM from Ito & Wagai (2017) clay-mineral map (PANGAEA 10.1594/PANGAEA.868929),
0.5 deg topsoil fractions (% of clay). p_HM = (illite/mica+smectite+vermiculite+chlorite) /
(those + kaolinite + gibbsite), following Georgiou et al. 2022 HM/LM mineral groups.
HM if p_HM >= 0.5, LM if < 0.5; unclassified where the map has no data (glaciers, shifting sands,
Histosol wetlands) or the 2:1+1:1 sum is 0. Not a model feature; stratification only, fixed in time.
Validation: agreement with Sun table Calyactivity1 at training sites."""
import json, sys, hashlib
from pathlib import Path
import numpy as np, pandas as pd, rasterio
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
import revutil as U
REV = U.REV; SRC = REV / "sources" / "ito_wagai_2017"; F = SRC / "clay_fraction_hd_v1r1.nc4"
def rd(v):
    with rasterio.open(f'netcdf:"{F}":"{v} (topsoil)"') as s:
        a = s.read(1).astype(float); assert s.transform.c == -180 and s.transform.f == 90 and s.transform.a == 0.5
    a[a < -9000] = np.nan
    return a[:300, :]  # 90N..60S rows to match grid_idx (row-major from 89.75N, -179.75E)
hm = sum(rd(v) for v in ("illite,mica", "smectite", "vermiculite", "chlorite"))
lm = rd("kaolinite") + rd("gibbsite")
tot = hm + lm
p = np.where(tot > 0, hm / tot, np.nan).ravel()
cls = np.where(np.isfinite(p), np.where(p >= 0.5, "HM", "LM"), "unclassified")
mask = pd.read_parquet(REV / "covariates" / "domain_mask_0p5.parquet", columns=["grid_idx_0p5", "lat", "lon", "domain_main", "area_km2"])
g = pd.DataFrame({"grid_idx_0p5": np.arange(216000), "p_HM_ito_wagai_topsoil": p, "mineral_class": cls})
out = mask.merge(g, on="grid_idx_0p5")
U.assert_rev_path(REV / "covariates" / "p_hm_baseline_static_0p5.parquet")
out[["grid_idx_0p5", "p_HM_ito_wagai_topsoil", "mineral_class"]].to_parquet(REV / "covariates" / "p_hm_baseline_static_0p5.parquet", index=False)
d = out[out.domain_main]
# validation against Sun Calyactivity1 at training sites
tr = pd.read_csv(REV / "covariates" / "training_table_main_exact1e6_complete.csv")
st = tr.groupby("site_id").agg(lat=("latitude", "first"), lon=("longitude", "first"), sun=("Calyactivity1_table_covariate", "first")).reset_index()
row = np.floor((90 - st.lat) / 0.5).astype(int); col = np.floor((st.lon + 180) / 0.5).astype(int).clip(0, 719)
idx = row * 720 + col
ok = (row >= 0) & (row < 300)
st["ours"] = np.where(ok, cls[idx.clip(0, 215999)], "out")
v = st[st.sun.isin(["HM", "LM"]) & st.ours.isin(["HM", "LM"])]
ct = pd.crosstab(v.sun, v.ours)
res = {
    "source": {"dataset": "Ito, A. & Wagai, R. (2016) Global map of clay minerals in terrestrial soils. PANGAEA, doi:10.1594/PANGAEA.868929 (CC-BY-3.0); paper Sci. Data 4:170103 (2017)",
               "zip_sha256": hashlib.sha256((SRC / "Ito-Wagai_2016_Global_Clay_PANGAEA_868929.zip").read_bytes()).hexdigest(),
               "file": "clay_fraction_hd_v1r1.nc4 (0.5 deg)", "file_sha256": hashlib.sha256(F.read_bytes()).hexdigest(),
               "layer": "topsoil, % of clay"},
    "definition": "p_HM=(illite/mica+smectite+vermiculite+chlorite)/(those+kaolinite+gibbsite); HM if >=0.5. Mineral groups follow Georgiou et al. 2022 (Nat Commun 13:3797). Ito & Wagai assign composition by dominant USDA soil order per 2' cell then average to 0.5 deg, so this is a soil-order-based mineralogy estimate, not a site assay.",
    "role": "baseline-static stratification only; not a model feature; fixed under warming",
    "domain_main": {k: {"n": int((d.mineral_class == k).sum()), "area_Mkm2": float(d.area_km2[d.mineral_class == k].sum() / 1e6)} for k in ("HM", "LM", "unclassified")},
    "p_HM_domain_quantiles": {q: float(np.nanquantile(d.p_HM_ito_wagai_topsoil, q)) for q in (0.05, 0.25, 0.5, 0.75, 0.95)},
    "validation_vs_Sun_Calyactivity1_sites": {"n_sites_both_classified": int(len(v)), "crosstab_rows_Sun_cols_ours": ct.to_dict(),
                                               "agreement": float((v.sun == v.ours).mean()) if len(v) else None,
                                               "n_sites_sun_unclassified_or_missing": int((~st.sun.isin(["HM", "LM"])).sum())},
}
U.dump_json(REV / "covariates" / "p_hm_definition.json", res)
print(json.dumps(res, indent=1))
