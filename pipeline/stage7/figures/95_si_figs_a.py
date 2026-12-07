"""SI Figs S1–S5: CV, GAM boundary artefacts, BCC check, 15 vs 16, legacy-like domain."""
import sys
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7/figures")
from figstyle import *
import matplotlib.colors as mcolors
import matplotlib.ticker as mt

cv = J("summaries_v3/cv_summary.json")["cv"]
oof = pd.read_csv(R / "validation_v3" / "cv_oof_predictions.csv")
tr = pd.read_csv(R / "covariates" / "training_table_main_exact1e6_complete.csv")
oof = oof.merge(tr[["observation_id", "POC_g_kg", "MAOC_g_kg"]], on="observation_id")

# S1
fig = plt.figure(figsize=(W, 62 * MM))
ax = fig.add_axes([0.06, 0.18, 0.25, 0.72]); letter(ax, "a", x=-0.15)
sch = [("site", "Site\n10-fold"), ("block200", "200-km\nblocks"), ("block500", "500-km\nblocks")]
for i, (p, col) in enumerate([("POC_g_kg", C_POC), ("MAOC_g_kg", C_MAOC)]):
    ax.bar(np.arange(3) + (i - 0.5) * 0.38, [cv[s][p]["oof"]["R2"] for s, _ in sch], 0.38, color=col, label=p.split("_")[0])
ax.set_xticks(range(3), [l for _, l in sch])
ax.set_ylabel("Out-of-fold R$^2$")
ax.legend(frameon=False)
ax.set_ylim(0, 0.6)
for k, (p, lt, x0) in enumerate([("POC_g_kg", "b", 0.39), ("MAOC_g_kg", "c", 0.745)]):
    ax = fig.add_axes([x0, 0.18, 0.18, 0.72]); letter(ax, lt, x=-0.25)
    o = oof[p]; pr = oof[f"oof_site_{p}"]
    hb = ax.hexbin(o, pr, gridsize=35, xscale="log", yscale="log", mincnt=1, cmap="cividis", norm=mcolors.LogNorm(), linewidths=0.1)
    lim = [0.08, 120]
    ax.plot(lim, lim, "k:", lw=0.5)
    ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel(f"Observed {p.split('_')[0]} (g C kg$^{{-1}}$)")
    ax.set_ylabel("Site-CV prediction (g C kg$^{-1}$)")
    cax = fig.add_axes([x0 + 0.19, 0.18, 0.008, 0.72])
    cb = fig.colorbar(hb, cax=cax); cb.set_label("Count"); cb.outline.set_linewidth(0.3)
print(save(fig, "FigS1_cv", "si"))

# S2 GAM vs XGB on full MAT range; shade outside training 5th–95th; mark artefacts
g = J("validation_v3/gam_report_full_MAT.json")
fig, axs = plt.subplots(2, 5, figsize=(W, 75 * MM), sharex=True)
fig.subplots_adjust(left=0.085, right=0.99, bottom=0.14, top=0.92, wspace=0.35, hspace=0.28)
q05, q95 = g["training_MAT_p5"], g["training_MAT_p95"]
# stable land-cover order
order = ["Cropland", "Grassland", "Shrubland", "Forest", "Tundra"]
for r, p in enumerate(["POC_g_kg", "MAOC_g_kg"]):
    curves = {cu["landcover"]: cu for cu in g["curves"][p]}
    for c, lc in enumerate(order):
        ax = axs[r, c]
        cu = curves[lc]
        ax.axvspan(g["MAT_grid_min"], q05, color="#eeeeee", lw=0)
        ax.axvspan(q95, g["MAT_grid_max"], color="#eeeeee", lw=0)
        ax.axvline(q05, color="#bbbbbb", lw=0.4, ls=":")
        ax.axvline(q95, color="#bbbbbb", lw=0.4, ls=":")
        ax.plot(cu["MAT"], cu["XGB"], color=C_POC if r == 0 else C_MAOC, label="XGBoost")
        ax.plot(cu["MAT"], cu["GAM"], color="k", ls="--", lw=0.7, label="GAM")
        if cu.get("unbounded_cold_artefact") or cu.get("unbounded_hot_artefact"):
            # open circle at the out-of-support extreme that exploded
            mat = np.asarray(cu["MAT"]); gamv = np.asarray(cu["GAM"])
            if cu.get("unbounded_cold_artefact"):
                ax.plot(mat[0], gamv[0], marker="o", ms=3.5, mfc="white", mec="k", mew=0.6, zorder=5)
            if cu.get("unbounded_hot_artefact"):
                ax.plot(mat[-1], gamv[-1], marker="o", ms=3.5, mfc="white", mec="k", mew=0.6, zorder=5)
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, p: f"{v:g}"))
        ax.yaxis.set_major_locator(mt.FixedLocator([5, 10, 20, 50, 100, 200, 500, 1000, 2000]))
        ax.yaxis.set_minor_formatter(mt.NullFormatter())
        if r == 1:
            ax.set_xlabel(f"MAT (°C) — {lc}")
        if c == 0:
            ax.set_ylabel(f"{p.split('_')[0]} partial (g C kg$^{{-1}}$)")
        letter(ax, "abcdefghij"[r * 5 + c], x=-0.1)
axs[0, 0].legend(frameon=False, fontsize=5.5)
print(save(fig, "FigS2_gam_boundary", "si"))

# S3 BCC (GCM precipitation diagnostic; independent of the no-BD retrain)
bc = J("validation/bcc_raw_cmip6_vs_worldclim.json")
Glist = list(bc)
fig = plt.figure(figsize=(W, 70 * MM))
for k, (per, wk, rk, lt, x0) in enumerate([
    ("2021–2040", "worldclim_bio12_delta_2021_2040_mm", "raw_delta_mm", "a", 0.07),
    ("2081–2100", "worldclim_bio12_delta_2081_2100_mm", "raw_delta_2081_2100_mm", "b", 0.55),
]):
    ax = fig.add_axes([x0, 0.32, 0.42, 0.6]); letter(ax, lt, x=-0.08)
    y = np.arange(len(Glist))
    ax.bar(y - 0.2, [bc[x][wk] for x in Glist], 0.4,
           color=[OI["verm"] if x == "BCC-CSM2-MR" else OI["grey"] for x in Glist],
           label="WorldClim 2.1 BIO12 − baseline")
    ax.bar(y + 0.2, [bc[x][rk] for x in Glist], 0.4, color=OI["sky"],
           label="Raw CMIP6 pr, ssp585 − historical 1970–2000")
    ax.set_xticks(y, Glist, rotation=60, ha="right", fontsize=5.5)
    ax.set_ylabel(f"Land-mean ΔP, {per} (mm yr$^{{-1}}$)")
    ax.legend(frameon=False, fontsize=5.5, loc="upper right")
print(save(fig, "FigS3_bcc_check", "si"))

# S4 15 vs 16 and SSP245 — boot × GCM median
Q = J("summaries_v3/bcc_15v16_aggregate.json")["groups"]
GW = [1.5, 2.0, 3.0, 4.0]
fig = plt.figure(figsize=(W, 65 * MM))
for k, (p, lt, x0) in enumerate([("POC", "a", 0.07), ("MAOC", "b", 0.57)]):
    ax = fig.add_axes([x0, 0.16, 0.4, 0.76]); letter(ax, lt, x=-0.1)
    for i, (ssp, st, mk, col, lab) in enumerate([
        ("ssp585", "15_noBCC", "o", "k", "SSP5-8.5, 15 GCMs (main)"),
        ("ssp585", "16", "D", OI["verm"], "SSP5-8.5, 16 GCMs (with BCC)"),
        ("ssp245", "15_noBCC", "s", OI["sky"], "SSP2-4.5, 15 GCMs"),
        ("ssp245", "16", "^", OI["purple"], "SSP2-4.5, 16 GCMs"),
    ]):
        v = [Q[f"{ssp}_{g}|{st}"][f"g|{p}"]["d_bootxGCM95"] for g in GW]
        xx = np.arange(4) + (i - 1.5) * 0.12
        ax.vlines(xx, [t[0] for t in v], [t[2] for t in v], color=col, lw=0.8, alpha=0.5)
        ax.plot(xx, [t[1] for t in v], mk, color=col, ms=3, mfc="white" if ssp == "ssp245" else col, label=lab)
    ax.axhline(0, color="k", lw=0.4)
    ax.set_xticks(range(4), [f"{g:g} °C" for g in GW])
    ax.set_ylabel(f"Δ{p} (Pg C)")
    if k == 0:
        ax.legend(frameon=False, fontsize=5.5, loc="lower left")
print(save(fig, "FigS4_15v16_ssp245", "si"))

# S5 legacy-like domain vs domain_main, 15-GCM boot × GCM, SSP5-8.5
# Compute legacy_like from boot_globals (no BCC)
mb = pd.read_csv(R / "summaries_v3" / "member_budgets_v2.csv")
BOOT = R / "proj_revision_v3" / "boot_globals"

def bootx(ssp, gwl, prefix, pool, no_bcc=True):
    h = mb[(mb.ssp == ssp) & (mb.gwl == gwl)]
    if no_bcc:
        h = h[h.gcm != "BCC-CSM2-MR"]
    rels, ds = [], []
    for t in h.tag:
        b = pd.read_parquet(BOOT / f"{t}.parquet")
        d = b[f"{prefix}_fut_{pool}_Pg"] - b[f"{prefix}_base_{pool}_Pg"]
        r = d / b[f"{prefix}_base_{pool}_Pg"]
        ds.append(d.to_numpy()); rels.append(r.to_numpy())
    d = np.concatenate(ds); r = np.concatenate(rels) * 100
    return dict(p2_5=float(np.percentile(r, 2.5)), median=float(np.median(r)), p97_5=float(np.percentile(r, 97.5)), n=len(r))

legacy = {g: {p: bootx("ssp585", g, "legacy_like", p) for p in ("POC", "MAOC")} for g in GW}
fig = plt.figure(figsize=(W, 62 * MM))
for k, (p, lt, x0) in enumerate([("POC", "a", 0.07), ("MAOC", "b", 0.57)]):
    ax = fig.add_axes([x0, 0.16, 0.4, 0.76]); letter(ax, lt, x=-0.1)
    for i, (lab, col, get) in enumerate([
        ("Main domain (110.0 Mkm$^2$)", "k",
         lambda g, p=p: dict(p2_5=Q[f"ssp585_{g}|15_noBCC"][f"g|{p}"]["rel_bootxGCM95_pct"][0],
                             median=Q[f"ssp585_{g}|15_noBCC"][f"g|{p}"]["rel_bootxGCM95_pct"][1],
                             p97_5=Q[f"ssp585_{g}|15_noBCC"][f"g|{p}"]["rel_bootxGCM95_pct"][2])),
        ("legacy-like (72.4 Mkm$^2$)", OI["orange"], lambda g, p=p: legacy[g][p]),
    ]):
        v = [get(g) for g in GW]
        xx = np.arange(4) + (i - 0.5) * 0.18
        ax.vlines(xx, [a["p2_5"] for a in v], [a["p97_5"] for a in v], color=col, lw=1.2, alpha=0.4)
        ax.plot(xx, [a["median"] for a in v], "o", color=col, ms=3, label=lab)
    ax.axhline(0, color="k", lw=0.4)
    ax.set_xticks(range(4), [f"{g:g} °C" for g in GW])
    ax.set_ylabel(f"Relative Δ{p} (%), SSP5-8.5, 15 GCMs")
    if k == 0:
        ax.legend(frameon=False, fontsize=5.5, loc="lower left")
# persist the computed legacy numbers
(R / "summaries_v3" / "legacy_like_v3_bootx.json").write_text(json.dumps(legacy, indent=1))
print(save(fig, "FigS5_legacy_like", "si"))
