"""Fig. 1 slim baseline 0–30 cm POC/MAOC/fPOC maps + fixed AOA support + zone stocks.
Depth-layer maps are in Fig. S11. Data: proj_revision_v3/baseline_cells_full_model.parquet.
"""
import sys
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7/figures")
from figstyle import *
import matplotlib.colors as mcolors
from matplotlib.patches import Patch

b = pd.read_parquet(R / "proj_revision_v3" / "baseline_cells_full_model.parquet")
g = b.grid_idx_0p5
fig = plt.figure(figsize=(W, 120 * MM))
cw, mh = 0.30, 0.36
x0 = [0.04, 0.355, 0.67]
# row 1: 0–30 cm maps
vmax = {
    "POC": np.nanpercentile(b.POC_kgm2_0_30, 98),
    "MAOC": np.nanpercentile(b.MAOC_kgm2_0_30, 98),
}
for c, (var, cm, lab) in enumerate([
    ("POC", "cividis", "POC (kg C m$^{-2}$)"),
    ("MAOC", "cividis", "MAOC (kg C m$^{-2}$)"),
    ("fPOC", "viridis", "fPOC (–)"),
]):
    ax = mapax(fig, [x0[c], 0.61, cw, mh])
    col = "fPOC_0_30" if var == "fPOC" else f"{var}_kgm2_0_30"
    norm = mcolors.Normalize(0, 0.8) if var == "fPOC" else mcolors.Normalize(0, vmax[var])
    im = pmesh(ax, grid(b[col], g), cmap=cm, norm=norm)
    letter(ax, "abc"[c])
    ax.apply_aspect(); _p = ax.get_position()
    cax = fig.add_axes([x0[c] + 0.04, _p.y0 - 0.045, cw - 0.08, 0.012])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal", extend="max" if var != "fPOC" else "neither")
    cb.ax.tick_params(length=1.5, pad=1)
    cb.outline.set_linewidth(0.3)
    cb.set_label(lab, labelpad=1)

# AOA map
ax = mapax(fig, [0.04, 0.05, 0.48, 0.44])
letter(ax, "d")
cmap = mcolors.ListedColormap([OI["orange"], OI["sky"]])
pmesh(ax, grid(b.AOA_inside.astype(float), g), cmap=cmap, vmin=-0.5, vmax=1.5)
ax.legend(
    handles=[Patch(color=OI["sky"], label="Inside AOA"), Patch(color=OI["orange"], label="Outside AOA")],
    loc="lower left", frameon=False, handlelength=1, borderaxespad=0.2,
)

# zone stocks
ax = fig.add_axes([0.64, 0.10, 0.31, 0.30])
letter(ax, "e", x=-0.12, y=1.05)
zones = ["boreal_polar", "temperate_humid", "tropical_humid", "dryland"]
zl = ["Boreal–polar", "Temp. humid", "Trop. humid", "Dryland"]
y = np.arange(len(zones))
hgt = 0.38
for i, (pool, colr) in enumerate([("POC", C_POC), ("MAOC", C_MAOC)]):
    st = b[f"{pool}_kgm2_0_30"] * b.area_km2 * 1e-6
    ins = [st[(b.zone_climate == z) & b.AOA_inside].sum() for z in zones]
    out = [st[(b.zone_climate == z) & ~b.AOA_inside].sum() for z in zones]
    ax.barh(y + (i - 0.5) * hgt, ins, hgt, color=colr, label=f"{pool} inside")
    ax.barh(y + (i - 0.5) * hgt, out, hgt, left=ins, color=colr, alpha=0.4, label=f"{pool} outside")
ax.set_yticks(y, zl)
ax.invert_yaxis()
ax.set_xlabel("Baseline stock (Pg C)")
ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.02), ncol=2, fontsize=5.5, handlelength=1, columnspacing=0.6)
print(save(fig, "Fig1_baseline_maps_AOA"))
