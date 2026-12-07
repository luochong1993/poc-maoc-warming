"""SI Figs S6–S11: tau posterior, sigma_m, all-GWL maps, sign agreement, GCM spread, p_HM, depth layers."""
import sys
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7/figures")
from figstyle import *
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D

# S6 — 14C fit is unchanged from the original hierarchical operator (read-only V1 fit files)
C = J("validation/c14_tau_hierarchical.json")
hd = pd.read_parquet(R / "proj_revision" / "c14" / "tau_hyper_draws_sm20.parquet")
PL = [
    ("MAOC_heavy", "MAOC (heavy fraction)", C_MAOC),
    ("POC_free_plus_occluded_Cweighted", "POC free+occluded (C-share weighted)", C_POC),
    ("POC_light_unspecified", "POC light, unspecified", OI["orange"]),
    ("POC_free_light", "POC free light", OI["purple"]),
    ("POC_occluded_light", "POC occluded light", OI["grey"]),
]
LG = np.linspace(0, np.log(1e5), 400)
fig = plt.figure(figsize=(W, 65 * MM))
ax = fig.add_axes([0.07, 0.18, 0.4, 0.74]); letter(ax, "a", x=-0.1)
for p, lab, col in PL:
    h = hd[hd.pool == p]
    sd = np.sqrt(h.sigma_within ** 2 + h.sigma_between ** 2).to_numpy()
    dens = np.mean([np.exp(-0.5 * ((LG - m) / s) ** 2) / s for m, s in zip(h.mu, sd)], 0)
    dens /= np.trapezoid(dens, LG)
    ax.plot(np.exp(LG), dens, color=col, label=lab, lw=1.2 if p == "MAOC_heavy" else 0.8)
ax.set_xscale("log")
ax.set_xlabel("Effective single-pool turnover time τ for a new site (yr)")
ax.set_ylabel("Posterior predictive density (per ln τ)")
ax.legend(frameon=False, fontsize=5.5, loc="upper right")
ax.set_xlim(1, 1e5)
ax.set_ylim(0, 0.55)

ax = fig.add_axes([0.57, 0.18, 0.41, 0.74]); letter(ax, "b", x=-0.1)
for i, (p, lab, col) in enumerate(PL):
    for j, sm in enumerate(["10.0", "20.0", "40.0"]):
        s = C["pools"][p]["by_sm"][sm]
        x = i + (j - 1) * 0.22
        ax.vlines(x, *s["exp_mu_95"], color=col, lw=1.2)
        ax.plot(x, s["tau_median_exp_mu_yr"], ["v", "o", "^"][j], color=col, ms=3.5, mfc="white" if j != 1 else col)
ax.set_yscale("log")
ax.set_xticks(range(len(PL)), ["MAOC", "POC f+o", "POC light", "POC free", "POC occl."], fontsize=6)
ax.set_ylabel("exp(μ) (yr), 95% posterior")
ax.legend(
    handles=[Line2D([], [], marker=m, ls="", color="k", mfc=f, label=fr"$\sigma_m$ = {s} ‰")
             for m, f, s in [("v", "white", "10"), ("o", "k", "20"), ("^", "white", "40")]],
    frameon=False, fontsize=5.5, loc="lower left",
)
print(save(fig, "FigS6_tau_posterior_sigma_m", "si"))

# S7 all-GWL maps SSP585 15 GCMs — symmetric scale, same across panels
GW = [1.5, 2.0, 3.0, 4.0]
maps = {g: pd.read_parquet(R / f"proj_revision_v3/maps/map_ssp585_{g}_15.parquet") for g in GW}
norm, vmax = sym_norm([maps[g][c] for g in GW for c in ("dPOC_mean", "dMAOC_mean")], q=98)
fig = plt.figure(figsize=(W, 165 * MM))
for r, g in enumerate(GW):
    mp = maps[g]
    for c, p in enumerate(["POC", "MAOC"]):
        ax = mapax(fig, [0.06 + c * 0.44, 0.745 - r * 0.215, 0.42, 0.195])
        letter(ax, "abcdefgh"[r * 2 + c])
        im = pmesh(ax, grid(mp[f"d{p}_mean"], mp.grid_idx_0p5), cmap="PuOr", norm=norm)
        if c == 0:
            fig.text(0.03, 0.84 - r * 0.215, f"{g:g} °C", rotation=90, va="center")
        if r == 0:
            fig.text(0.06 + c * 0.44 + 0.21, 0.975, f"Δ{p}", ha="center", va="top")
cax = fig.add_axes([0.25, 0.06, 0.5, 0.012])
cb = fig.colorbar(im, cax=cax, orientation="horizontal", extend="both")
cb.set_label("Δ stock, 0–30 cm (kg C m$^{-2}$), SSP5-8.5, ensemble mean")
cb.outline.set_linewidth(0.3)
print(save(fig, "FigS7_all_gwl_maps", "si"), "sym_vmax", vmax)

# S8 sign agreement
fig = plt.figure(figsize=(W, 90 * MM))
cm = plt.get_cmap("cividis", 6)
for r, g in enumerate([2.0, 4.0]):
    mp = maps[g]
    for c, p in enumerate(["POC", "MAOC"]):
        ax = mapax(fig, [0.06 + c * 0.44, 0.53 - r * 0.4, 0.42, 0.37])
        letter(ax, "abcd"[r * 2 + c])
        im = pmesh(ax, grid(mp[f"agree_{p}"], mp.grid_idx_0p5), cmap=cm, vmin=0.5, vmax=1.0)
        if c == 0:
            fig.text(0.03, 0.715 - r * 0.4, f"{g:g} °C", rotation=90, va="center")
        if r == 0:
            fig.text(0.06 + c * 0.44 + 0.21, 0.975, f"Δ{p}", ha="center", va="top")
cax = fig.add_axes([0.25, 0.09, 0.5, 0.02])
cb = fig.colorbar(im, cax=cax, orientation="horizontal")
cb.set_label("Fraction of GCMs agreeing with the sign of the ensemble mean")
cb.outline.set_linewidth(0.3)
print(save(fig, "FigS8_sign_agreement", "si"))

# S9 GCM spread (full-model member values; BCC highlighted)
mb = pd.read_csv(R / "summaries_v3" / "member_budgets_v2.csv")
fig = plt.figure(figsize=(W, 62 * MM))
for k, (p, lt, x0) in enumerate([("POC", "a", 0.07), ("MAOC", "b", 0.57)]):
    ax = fig.add_axes([x0, 0.16, 0.4, 0.76]); letter(ax, lt, x=-0.1)
    for i, g in enumerate(GW):
        h = mb[(mb.ssp == "ssp585") & (mb.gwl == g)]
        nb = h[h.gcm != "BCC-CSM2-MR"]
        bc = h[h.gcm == "BCC-CSM2-MR"]
        ax.scatter(i + np.linspace(-0.2, 0.2, len(nb)), nb[f"d{p}_Pg"], s=6, color="k", linewidths=0,
                   label="15 GCMs" if i == 0 else None)
        if len(bc):
            ax.scatter([i + 0.28], bc[f"d{p}_Pg"], s=10, marker="D", color=OI["verm"],
                       label="BCC-CSM2-MR" if i == 0 else None)
    ax.axhline(0, color="k", lw=0.4)
    ax.set_xticks(range(4), [f"{g:g} °C" for g in GW])
    ax.set_ylabel(f"Full-model Δ{p} (Pg C), SSP5-8.5")
    ax.legend(frameon=False, fontsize=5.5)
print(save(fig, "FigS9_gcm_spread", "si"))

# S10 p_HM classes
b = pd.read_parquet(R / "proj_revision_v3" / "baseline_cells_full_model.parquet")
fig = plt.figure(figsize=(W, 80 * MM))
ax = mapax(fig, [0.05, 0.08, 0.58, 0.85]); letter(ax, "a", x=0.02, y=0.98)
im = pmesh(ax, grid(b.p_HM, b.grid_idx_0p5), cmap="BrBG", vmin=0, vmax=1)
cax = fig.add_axes([0.64, 0.2, 0.012, 0.6])
cb = fig.colorbar(im, cax=cax)
cb.set_label("p$_{HM}$ (Ito & Wagai topsoil), HM if ≥ 0.5")
cb.outline.set_linewidth(0.3)
cap = pd.read_csv(R / "proj_revision_v3" / "strata" / "strata_definition_and_capacity.csv")
ax = fig.add_axes([0.8, 0.15, 0.18, 0.75]); letter(ax, "b", x=-0.45)
LC = ["Forest", "Shrubland", "Grassland", "Cropland", "Tundra"]
y = np.arange(5)
for i, (c, col) in enumerate([("HM", C_HM), ("LM", C_LM)]):
    ax.barh(y + (i - 0.5) * 0.38,
            [cap.set_index("stratum").loc[f"{c}|all|{l}", "area_Mkm2_fracweighted"] for l in LC],
            0.38, color=col, label=c)
ax.set_yticks(y, LC)
ax.invert_yaxis()
ax.set_xlabel("Land-cover area (Mkm$^2$)")
ax.legend(frameon=False)
print(save(fig, "FigS10_phm_strata", "si"))

# S11 depth-layer baseline maps (moved out of main Fig. 1)
fig = plt.figure(figsize=(W, 145 * MM))
L = ["0-5cm", "5-15cm", "15-30cm"]
LL = ["0–5 cm", "5–15 cm", "15–30 cm"]
cw, mh = 0.305, 0.22
x0 = [0.045, 0.37, 0.695]
ys = [0.74, 0.48, 0.22]
# per-10 cm for comparability across layers
bb = b.copy()
TH = {"0-5cm": 5, "5-15cm": 10, "15-30cm": 15}
for v in ["POC", "MAOC"]:
    for l, t in TH.items():
        bb[f"{v}_kgm2_{l}"] = bb[f"{v}_kgm2_{l}"] * 10 / t
vmaxL = {
    "POC": np.nanpercentile(bb[[f"POC_kgm2_{l}" for l in L]].values, 98),
    "MAOC": np.nanpercentile(bb[[f"MAOC_kgm2_{l}" for l in L]].values, 98),
}
k = 0
lets = "abcdefghi"
for r in range(3):
    for c, (var, cm) in enumerate([("POC", "cividis"), ("MAOC", "cividis"), ("fPOC", "viridis")]):
        ax = mapax(fig, [x0[c], ys[r], cw, mh])
        col = f"{var}_kgm2_{L[r]}" if var != "fPOC" else f"fPOC_{L[r]}"
        norm = mcolors.Normalize(0, 0.8) if var == "fPOC" else mcolors.Normalize(0, vmaxL[var])
        im = pmesh(ax, grid(bb[col], bb.grid_idx_0p5), cmap=cm, norm=norm)
        letter(ax, lets[k]); k += 1
        if c == 0:
            fig.text(0.012, ys[r] + mh / 2, LL[r], rotation=90, va="center", ha="center")
        if r == 2:
            ax.apply_aspect(); _p = ax.get_position()
            cax = fig.add_axes([x0[c] + 0.04, _p.y0 - 0.04, cw - 0.08, 0.012])
            cb = fig.colorbar(im, cax=cax, orientation="horizontal", extend="max" if var != "fPOC" else "neither")
            cb.ax.tick_params(length=1.5, pad=1)
            cb.outline.set_linewidth(0.3)
            lab = {"POC": "POC (kg C m$^{-2}$ per 10 cm)", "MAOC": "MAOC (kg C m$^{-2}$ per 10 cm)", "fPOC": "fPOC (–)"}[var]
            cb.set_label(lab, labelpad=1)
print(save(fig, "FigS11_baseline_layers", "si"))
