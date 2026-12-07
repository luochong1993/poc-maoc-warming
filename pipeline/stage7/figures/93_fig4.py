"""Fig. 4 conditional relaxation scenarios (MAOC main; POC sensitivity) and HM/LM × land-cover deficit change.
Data: summaries_v3/relaxation_timeseries_15gcm_ssp585.csv, summaries_v3/strata_hm_lm_landuse.json (*_noBCC).
"""
import sys
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7/figures")
from figstyle import *

T = pd.read_csv(R / "summaries_v3" / "relaxation_timeseries_15gcm_ssp585.csv")
S = J("summaries_v3/strata_hm_lm_landuse.json")["groups"]
fig = plt.figure(figsize=(W, 120 * MM))
cols = {2.0: OI["sky"], 4.0: OI["blue"]}
colsP = {2.0: OI["orange"], 4.0: OI["verm"]}
for k, (pool, cc, lt, x0, ttl) in enumerate([
    ("MAOC", cols, "a", 0.07, "MAOC"),
    ("POC", colsP, "b", 0.40, "POC (sensitivity; τ not identified)"),
]):
    ax = fig.add_axes([x0, 0.58, 0.27, 0.38]); letter(ax, lt, x=-0.17)
    for g in [2.0, 4.0]:
        t = T[(T.pool == pool) & (T.gwl == g) & (T.rel_year < 9000)]
        c = T[(T.pool == pool) & (T.gwl == g) & (T.rel_year == 9999)].iloc[0]
        ax.fill_between(t.rel_year, t.p2_5, t.p97_5, color=cc[g], alpha=0.25, lw=0)
        ax.plot(t.rel_year, t["median"], color=cc[g], label=f"{g:g} °C")
        ax.errorbar(118 + (g - 2) * 2.5, c["median"], yerr=[[c["median"] - c.p2_5], [c.p97_5 - c["median"]]],
                    fmt="s", color=cc[g], ms=3, lw=0.8, capsize=0)
    ax.axvline(0, color="k", lw=0.4, ls=":")
    ax.axhline(0, color="k", lw=0.4)
    ax.set_xlim(-60, 128)
    ax.set_xticks([-50, 0, 50, 100, 121], ["−50", "0", "50", "100", "S*"])
    ax.set_xlabel("Years relative to GWL arrival")
    ax.set_ylabel(f"Δ{pool} (Pg C)")
    ax.legend(frameon=False, loc="lower left", title=ttl, title_fontsize=6.5, alignment="left")

ax = fig.add_axes([0.76, 0.58, 0.22, 0.38]); letter(ax, "c", x=-0.25)
X = pd.read_json(R / "summaries_v3" / "relaxation_summary.json")
X = X[(X.set == "noBCC") & (X.arrival == "true") & (X.variant == "population") & (X.ssp == "ssp585")]
GW = [1.5, 2.0, 3.0, 4.0]
for i, (pool, col) in enumerate([("MAOC", C_MAOC), ("POC", C_POC)]):
    for j, (fld, mk) in enumerate([
        ("fraction_realized_at_arrival_bootxGCMxtau_95", "o"),
        ("fraction_realized_100yr_bootxGCMxtau_95", "s"),
    ]):
        v = [X[(X.pool == pool) & (X.gwl == g)][fld].iloc[0] for g in GW]
        xx = np.arange(4) + (i * 2 + j - 1.5) * 0.12
        ax.vlines(xx, [a[0] for a in v], [a[2] for a in v], color=col, lw=0.8, alpha=0.6 if pool == "MAOC" else 0.35)
        ax.plot(xx, [a[1] for a in v], mk, color=col, ms=3, mfc=col if j == 0 else "white",
                alpha=1 if pool == "MAOC" else 0.6, label=f"{pool}, {'at arrival' if j == 0 else '+100 yr'}")
ax.set_xticks(range(4), [f"{g:g} °C" for g in GW])
ax.set_ylim(0, 1.05)
ax.set_ylabel("Realized fraction of committed (–)")
ax.legend(frameon=False, fontsize=5.5, loc="upper left")

LC = ["Forest", "Shrubland", "Grassland", "Cropland", "Tundra"]
for k, (zone, lt, x0, wd) in enumerate([("all", "d", 0.07, 0.42), ("clim_temperate_humid", "e", 0.60, 0.38)]):
    ax = fig.add_axes([x0, 0.09, wd, 0.34]); letter(ax, lt, x=-0.12)
    lcs = LC if zone == "all" else ["Forest", "Grassland", "Cropland"]
    key_g = {2.0: "ssp585_2.0_noBCC", 4.0: "ssp585_4.0"}  # 4 °C group has no BCC members
    # strata file: ssp585_4.0 may not have _noBCC suffix if BCC absent
    for gk in ["ssp585_4.0_noBCC", "ssp585_4.0"]:
        if gk in S:
            key_g[4.0] = gk
            break
    for i, (c, col) in enumerate([("HM", C_HM), ("LM", C_LM)]):
        for j, (g, a) in enumerate([(2.0, 0.45), (4.0, 1.0)]):
            v = [S[key_g[g]][f"{c}|{zone}|{lc}"] for lc in lcs]
            m = [-100 * t["d_saturation_bootxGCM_95"][1] for t in v]
            lo = [-100 * t["d_saturation_bootxGCM_95"][2] for t in v]
            hi = [-100 * t["d_saturation_bootxGCM_95"][0] for t in v]
            xx = np.arange(len(lcs)) + (i * 2 + j - 1.5) * 0.19
            ax.bar(xx, m, 0.19, yerr=[np.array(m) - lo, np.array(hi) - m], color=col, alpha=a,
                   error_kw=dict(lw=0.5, capsize=0), label=f"{c}, {g:g} °C")
    ax.axhline(0, color="k", lw=0.4)
    ax.set_xticks(range(len(lcs)), lcs)
    ax.set_ylabel("Δ deficit (% of capacity)")
    ax.set_xlabel("All climate zones" if zone == "all" else "Temperate humid zone")
    ax.legend(frameon=False, fontsize=5.5, ncol=2, loc="upper left")
print(save(fig, "Fig4_transient_committed_deficit"))
