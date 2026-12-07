"""Fig. 5 fPOC change, area- and stock-weighted, SSP5-8.5, 15 GCMs; 4 °C map.
Point estimates are bootstrap × GCM medians. Data: summaries_v3/stage7_derived.json,
proj_revision_v3/maps/map_ssp585_4.0_15.parquet.
"""
import sys
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7/figures")
from figstyle import *
import matplotlib.colors as mcolors

Dv = J("summaries_v3/stage7_derived.json")["groups"]
GW = [1.5, 2.0, 3.0, 4.0]
K = lambda g: f"ssp585_{g}|15_noBCC"
x = np.arange(4)
fig = plt.figure(figsize=(W, 115 * MM))
WT = [("fPOC_area", "Area-weighted", OI["purple"]), ("fPOC_stock", "Stock-weighted", OI["green"])]
for lt, x0, fn, yl in [
    ("a", 0.07, lambda G, c: {k: 100 * v for k, v in G[f"d_{c}"].items() if k in ("p2.5", "median", "p97.5")}, "ΔfPOC (percentage points)"),
    ("b", 0.40, lambda G, c: G[f"rel_d_{c}_pct"], "Relative ΔfPOC (%)"),
]:
    ax = fig.add_axes([x0, 0.58, 0.25, 0.38]); letter(ax, lt, x=-0.2)
    for i, (c, lab, col) in enumerate(WT):
        v = [fn(Dv[K(g)], c) for g in GW]
        xx = x + (i - 0.5) * 0.16
        ax.vlines(xx, [a["p2.5"] for a in v], [a["p97.5"] for a in v], color=col, lw=1.6, alpha=0.4)
        ax.plot(xx, [a["median"] for a in v], "o", color=col, ms=3, label=lab)
    ax.axhline(0, color="k", lw=0.4)
    ax.set_xticks(x, [f"{g:g} °C" for g in GW])
    ax.set_ylabel(yl)
    ax.legend(frameon=False, loc="lower left")

ax = fig.add_axes([0.73, 0.58, 0.25, 0.38]); letter(ax, "c", x=-0.2)
for i, (c, lab, col) in enumerate(WT):
    ax.plot(x + (i - 0.5) * 0.16, [Dv[K(g)][f"d_{c}"]["frac_negative"] for g in GW], "o", color=col, ms=3, label=f"{lab}, boot × GCM draws")
    ax.plot(x + (i - 0.5) * 0.16, [Dv[K(g)][f"n_gcm_bootmean_d_{c}_negative"] / Dv[K(g)]["n_gcm"] for g in GW], "x", color=col, ms=4, label=f"{lab}, GCMs (boot mean)")
ax.set_ylim(0, 1.05)
ax.axhline(0.5, color="k", lw=0.4, ls=":")
ax.set_xticks(x, [f"{g:g} °C" for g in GW])
ax.set_ylabel("Fraction with ΔfPOC < 0")
ax.legend(frameon=False, fontsize=5.5, loc="lower right")

ax = fig.add_axes([0.115, 0.08, 0.28, 0.38]); letter(ax, "d", x=-0.3)
Z = ["clim_boreal_polar", "clim_temperate_humid", "clim_tropical_humid", "clim_dryland", "AOA_in", "AOA_out"]
ZL = ["Boreal–polar", "Temp. humid", "Trop. humid", "Dryland", "Inside AOA", "Outside AOA"]
y = np.arange(len(Z))
for j, (g, a) in enumerate([(2.0, 0.45), (4.0, 1.0)]):
    v = [Dv[K(g)]["d_fPOC_stock_by_subset"][z] for z in Z]
    m = np.array([100 * t["median"] for t in v])
    ax.barh(y + (j - 0.5) * 0.36, m, 0.36,
            xerr=[m - [100 * t["p2.5"] for t in v], [100 * t["p97.5"] for t in v] - m],
            color=OI["green"], alpha=a, error_kw=dict(lw=0.5, capsize=0), label=f"{g:g} °C")
ax.axvline(0, color="k", lw=0.4)
ax.set_yticks(y, ZL)
ax.invert_yaxis()
ax.set_xlabel("Stock-weighted ΔfPOC (pp)")
ax.legend(frameon=False, loc="lower left")

mp = pd.read_parquet(R / "proj_revision_v3" / "maps" / "map_ssp585_4.0_15.parquet")
ax = mapax(fig, [0.47, 0.05, 0.44, 0.42]); letter(ax, "e")
# symmetric colour scale in percentage points
import matplotlib.colors as mcolors
vmax = 8.0
norm = mcolors.TwoSlopeNorm(vmin=-vmax, vcenter=0, vmax=vmax)
im = pmesh(ax, grid(100 * mp.dfPOC_mean, mp.grid_idx_0p5), cmap="PuOr", norm=norm)
stipple(ax, grid((mp.agree_dfPOC < 0.8).astype(float), mp.grid_idx_0p5) == 1, step=3)
cax = fig.add_axes([0.92, 0.1, 0.01, 0.32])
cb = fig.colorbar(im, cax=cax, extend="both")
cb.set_label("Cell ΔfPOC at 4 °C (pp)")
cb.outline.set_linewidth(0.3)
print(save(fig, "Fig5_fPOC_change"), "sym_vmax_pp", vmax)
