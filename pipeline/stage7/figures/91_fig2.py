"""Fig. 2 saturation validation and controls. No-BD full models for SHAP.
Observations: training_table_main_exact1e6_complete.csv (Sun et al. MAOC, CS and
mineral-activity class as reported in the source table; used for validation only, not model features).
Grid: proj_revision_v3/baseline_cells_full_model.parquet.
Writes summaries_v3/fig2_numbers.json.
"""
import sys
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7/figures")
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7")
from figstyle import *
from s7_config import patch_num
U = patch_num()
import xgboost as xgb, matplotlib.colors as mcolors

d = pd.read_csv(R / "covariates" / "training_table_main_exact1e6_complete.csv")
meta = J("models_v3/xgb_full_meta.json")
B = {"HM": (0.86, 0.09), "LM": (0.48, 0.06)}
d = d[d.Calyactivity1_table_covariate.isin(["HM", "LM"])].copy()
d["cap"] = d.Calyactivity1_table_covariate.map({k: v[0] for k, v in B.items()}) * d.CS_table_covariate
d["sat"] = d.MAOC_g_kg / d.cap
num = {}
for c in ["HM", "LM"]:
    x = d[d.Calyactivity1_table_covariate == c]
    num[f"obs_n_{c}"] = len(x)
    num[f"obs_frac_above_cap_{c}"] = float((x.sat > 1).mean())
    num[f"obs_sat_median_{c}"] = float(x.sat.median())
    num[f"obs_sat_p25_{c}"] = float(x.sat.quantile(0.25))
    num[f"obs_sat_p75_{c}"] = float(x.sat.quantile(0.75))
    lo = x.MAOC_g_kg / ((B[c][0] - B[c][1]) * x.CS_table_covariate)
    hi = x.MAOC_g_kg / ((B[c][0] + B[c][1]) * x.CS_table_covariate)
    num[f"obs_frac_above_cap_betaCI90_{c}"] = [float((hi > 1).mean()), float((lo > 1).mean())]
b = pd.read_parquet(R / "proj_revision_v3" / "baseline_cells_full_model.parquet")
for c in ["HM", "LM"]:
    x = b[b.mineral_class == c]
    w = x.area_km2
    srt = np.argsort(x.saturation_0_30.values)
    cw = np.cumsum(w.values[srt]) / w.sum()
    num[f"grid_sat_areamedian_{c}"] = float(x.saturation_0_30.values[srt][np.searchsorted(cw, 0.5)])
    num[f"grid_frac_area_above_cap_{c}"] = float(w[x.saturation_0_30 > 1].sum() / w.sum())

# SHAP on no-BD full models
dfull = pd.read_csv(R / "covariates" / "training_table_main_exact1e6_complete.csv")
Xf, _ = U.design(dfull, meta["dummy_cols"], meta["features"])
imp = {}
for p in ["POC_g_kg", "MAOC_g_kg"]:
    m = xgb.Booster()
    m.load_model(meta["models"][p]["path"])
    sh = m.predict(xgb.DMatrix(Xf.astype(float), feature_names=list(Xf.columns)), pred_contribs=True)[:, :-1]
    imp[p] = pd.Series(np.abs(sh).mean(0), index=Xf.columns)
grp = {
    "MAT": ["clim_MAT"],
    "MAP": ["clim_MAP"],
    "PET / aridity": ["clim_PET", "moisture_deficit", "clim_AI"],
    "Seasonality / DTR": ["clim_DTR", "clim_TSEAS", "clim_PSEAS"],
    "Elevation": ["elev"],
    "pH": ["sg_phh2o_interval_weighted"],
    "Texture (clay, silt, sand, CS)": [
        "sg_clay_interval_weighted", "sg_silt_interval_weighted",
        "sg_sand_interval_weighted", "sg_cs_interval_weighted",
    ],
    "Coarse fragments": ["sg_cfvo_interval_weighted"],
    "Depth": ["depth_top_cm", "depth_bot_cm", "thickness_cm"],
    "Land cover": [c for c in Xf.columns if c.startswith("landcover_")],
    "Method": [c for c in Xf.columns if c.startswith("method_")],
}
G = {p: pd.Series({k: imp[p][v].sum() for k, v in grp.items() if all(x in imp[p].index for x in v)}) for p in imp}
for p in G:
    num[f"shap_rank_{p}"] = list(G[p].sort_values(ascending=False).index)
    num[f"shap_share_{p}"] = {k: float(v / G[p].sum()) for k, v in G[p].items()}
(R / "summaries_v3" / "fig2_numbers.json").write_text(json.dumps(num, indent=1))

fig = plt.figure(figsize=(W, 128 * MM))
ax = fig.add_axes([0.07, 0.6, 0.25, 0.36]); letter(ax, "a", x=-0.15)
cs = np.linspace(0, 100, 50)
for c, col in [("HM", C_HM), ("LM", C_LM)]:
    x = d[d.Calyactivity1_table_covariate == c]
    ax.scatter(x.CS_table_covariate, x.MAOC_g_kg, s=1.5, c=col, alpha=0.45, linewidths=0,
               label=f"{c} observations (n = {len(x)})", rasterized=True)
    ax.plot(cs, B[c][0] * cs, color=col, lw=1)
    ax.fill_between(cs, (B[c][0] - B[c][1]) * cs, (B[c][0] + B[c][1]) * cs, color=col, alpha=0.2, lw=0)
ax.set_xlabel("Clay + silt (%)")
ax.set_ylabel("MAOC (g C kg$^{-1}$)")
ax.set_xlim(0, 100); ax.set_ylim(0, 95)
ax.legend(frameon=False, loc="upper left", markerscale=3, handletextpad=0.2)

ax = fig.add_axes([0.40, 0.6, 0.25, 0.36]); letter(ax, "b", x=-0.15)
bins = np.linspace(0, 2.5, 51)
for c, col in [("HM", C_HM), ("LM", C_LM)]:
    x = d[d.Calyactivity1_table_covariate == c]
    ax.hist(np.clip(x.sat, 0, 2.5), bins=bins, density=True, histtype="stepfilled", alpha=0.45, color=col, label=f"{c}, observations")
    y = b[b.mineral_class == c]
    ax.hist(np.clip(y.saturation_0_30, 0, 2.5), bins=bins, weights=y.area_km2, density=True, histtype="step", color=col, lw=1, label=f"{c}, grid (area-weighted)")
ax.axvline(1, color="k", lw=0.5, ls=":")
ax.set_xlabel("Saturation, MAOC / MOC$_{max}$ (–)")
ax.set_ylabel("Density")
ax.legend(frameon=False, fontsize=5.5)

ax = fig.add_axes([0.80, 0.6, 0.18, 0.36]); letter(ax, "c", x=-0.75)
order = G["MAOC_g_kg"].sort_values().index
y = np.arange(len(order))
ax.barh(y + 0.2, G["POC_g_kg"][order] / G["POC_g_kg"].sum(), 0.4, color=C_POC, label="POC")
ax.barh(y - 0.2, G["MAOC_g_kg"][order] / G["MAOC_g_kg"].sum(), 0.4, color=C_MAOC, label="MAOC")
ax.set_yticks(y, order, fontsize=5.8)
ax.set_xlabel("Share of mean |SHAP|")
ax.legend(frameon=False, loc="lower right")

ax = mapax(fig, [0.03, 0.04, 0.6, 0.46]); letter(ax, "d")
im = pmesh(ax, grid(b.saturation_0_30, b.grid_idx_0p5), cmap="cividis", norm=mcolors.Normalize(0, 1))
cax = fig.add_axes([0.66, 0.12, 0.012, 0.3])
cb = fig.colorbar(im, cax=cax, extend="max")
cb.set_label("Saturation (–), 0–30 cm")
cb.outline.set_linewidth(0.3)

ax = fig.add_axes([0.79, 0.1, 0.19, 0.36]); letter(ax, "e", x=-0.3)
zones = ["boreal_polar", "temperate_humid", "tropical_humid", "dryland"]
zl = ["Boreal–polar", "Temp. humid", "Trop. humid", "Dryland"]
for i, (c, col) in enumerate([("HM", C_HM), ("LM", C_LM)]):
    data = [b[(b.mineral_class == c) & (b.zone_climate == z)].saturation_0_30.dropna().clip(0, 2) for z in zones]
    bp = ax.boxplot(
        data, positions=np.arange(4) + (i - 0.5) * 0.35, widths=0.3, patch_artist=True, showfliers=False,
        medianprops=dict(color="k", lw=0.6), whiskerprops=dict(lw=0.5), capprops=dict(lw=0.5), boxprops=dict(lw=0.5),
    )
    for pa in bp["boxes"]:
        pa.set_facecolor(col); pa.set_alpha(0.7)
ax.set_xticks(range(4), zl, rotation=35, ha="right")
ax.set_ylabel("Grid saturation (–)")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=C_HM, label="HM"), Patch(color=C_LM, label="LM")], frameon=False, loc="upper right")
print(save(fig, "Fig2_saturation_controls"))
