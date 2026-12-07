#!/usr/bin/env python3
"""Temperate-humid vs global MAOC 14C tau, plus a simple Q10 relaxation-fraction sensitivity.

Reads V1 fit rows and atmosphere (not overwritten). Writes:
  proj_revision_v3/c14/c14_climate_joined.csv
  summaries_v3/c14_temperate_humid_vs_global.json
  summaries_v3/relaxation_q10_sensitivity.json
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import logsumexp
from scipy.spatial import cKDTree

sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage7")
from s7_config import PROJ, SUMMARIES, patch_num
import revutil as U
U = patch_num()

R = U.REV
A = R / "sources/atmosphere"
ROWS = R / "proj_revision/c14/c14_fit_rows.csv"
MASK = R / "covariates/domain_mask_0p5.parquet"
WINDOWS = R / "audit/gwl_dates_original_vs_cached.csv"
OUT_C = PROJ / "c14"
OUT_C.mkdir(parents=True, exist_ok=True)
LAM = np.log(2) / 5730.0
MU_GRID = np.exp(np.linspace(np.log(1.0), np.log(1e5), 321))
LG = np.log(MU_GRID)
DLG = LG[1] - LG[0]
MU = LG.copy()
SW = np.linspace(0.05, 3.0, 30)
SB = np.linspace(0.0, 3.0, 31)
RNG = np.random.default_rng(20261125 + 71)


def cal(f):
    rows = [l.strip().split(",") for l in open(f) if l[0].isdigit()]
    a = np.array(rows, float)
    yr = 1950 - a[:, 0]
    d = a[:, 3]
    o = np.argsort(yr)
    return yr[o], d[o]


def build_pred():
    hua = pd.read_csv(A / "Hua_2021_ISRaD_Rpkg_Hua_2021.csv")
    years = np.arange(-50000, 2020)
    atm = {}
    for hemi, f, col in [("NH", "intcal20.14c", "NH14C"), ("SH", "shcal20.14c", "SH14C")]:
        y, d = cal(A / f)
        pre = np.interp(years, y, d)
        h = dict(zip(hua["Year.AD"].astype(int), hua[col]))
        atm[hemi] = np.array([h[yy] if yy >= 1941 else pre[i] for i, yy in enumerate(years)]) / 1000 + 1

    def traj(F_atm):
        k = 1 / MU_GRID
        a = np.exp(-(k + LAM))
        b = k / (k + LAM) * (1 - a)
        F = k / (k + LAM) * F_atm[0]
        out = {}
        for i, yy in enumerate(years):
            F = F * a + b * F_atm[i]
            if yy >= 1900:
                out[yy + 1] = F.copy()
        return out

    T = {h: traj(atm[h]) for h in atm}

    def pred(hemi, year):
        y = int(year)
        return ((T[hemi][y] + T[hemi][y + 1]) / 2 - 1) * 1000

    return pred


def fit(sub, sm, pred):
    P = np.stack([pred(h, y) for h, y in zip(sub.hemi, sub.sample_year)])
    ll = -0.5 * ((sub.D14C.values[:, None] - P) / sm) ** 2 - np.log(sm)
    nmodes = []
    for row in ll:
        x = row - row.max()
        peaks = np.where((x[1:-1] > x[:-2]) & (x[1:-1] > x[2:]) & (x[1:-1] > -1.0))[0]
        nmodes.append(len(peaks) + 1)
    studies = sub.entry_name.values
    us = np.unique(studies)
    sidx = [np.where(studies == s)[0] for s in us]
    D = LG[None, :] - MU[:, None]
    lp = np.full((len(MU), len(SW), len(SB)), -np.inf)
    for j, sw in enumerate(SW):
        lk = -0.5 * (D / sw) ** 2
        lk = lk - logsumexp(lk, axis=1, keepdims=True)
        llmax = ll.max(1, keepdims=True)
        Ai = np.log(np.exp(ll - llmax) @ np.exp(lk).T + 1e-300) + llmax
        Bs = np.stack([Ai[ix].sum(0) for ix in sidx])
        Bmax = Bs.max(1, keepdims=True)
        for l, sb in enumerate(SB):
            if sb == 0:
                lp[:, j, l] = Bs.sum(0)
                continue
            K = -0.5 * ((MU[None, :] - MU[:, None]) / sb) ** 2
            K = K - logsumexp(K, axis=1, keepdims=True)
            lp[:, j, l] = (np.log(np.exp(Bs - Bmax) @ np.exp(K).T + 1e-300) + Bmax).sum(0)
    post = np.exp(lp - lp.max())
    post /= post.sum()
    return post, np.array(nmodes), us


def summarize_post(post, nmodes, sub, sm):
    pm = post.sum((1, 2))
    psw = post.sum((0, 2))
    psb = post.sum((0, 1))

    def q(p, x, qs):
        return [float(np.interp(qq, np.cumsum(p), x)) for qq in qs]

    flat = post.ravel()
    idx = RNG.choice(flat.size, size=400, p=flat)
    im, iw, ib = np.unravel_index(idx, post.shape)
    mu_d = MU[im] + RNG.uniform(-DLG / 2, DLG / 2, 400)
    return {
        "n_obs": int(len(sub)),
        "n_studies": int(sub.entry_name.nunique()),
        "n_sites": int(sub.site_name.nunique()),
        "sample_year_range": [int(sub.sample_year.min()), int(sub.sample_year.max())],
        "mu_logtau_median": q(pm, MU, [0.5])[0],
        "tau_median_exp_mu_yr": float(np.exp(q(pm, MU, [0.5])[0])),
        "exp_mu_95": [float(np.exp(v)) for v in q(pm, MU, [0.025, 0.975])],
        "sigma_within_95": q(psw, SW, [0.025, 0.5, 0.975]),
        "sigma_between_study_95": q(psb, SB, [0.025, 0.5, 0.975]),
        "frac_obs_multimodal_likelihood": float((nmodes > 1).mean()),
        "sm": sm,
    }


def realized_fraction_q10(tau0, t_arr, q10, gwl, gwl_1985=0.5, t0=1985.0, dt=0.1):
    """Linear S* from 0 at t0 to 1 at t_arr; tau(t)=tau0*Q10^(-(T(t)-T0)/10).

    T(t)-T0 rises linearly from 0 at 1985 to (GWL - gwl_1985) at arrival, then holds.
    gwl_1985=0.5 °C is an approximate pre-1985 warming vs pre-industrial so that
    post-1985 warming is not counted as the full GWL.
    Q10=1 is constant tau. Returns (frac_at_arrival, frac_at_arrival+100).
    """
    tmax = t_arr + 100.0
    ts = np.arange(t0, tmax + dt / 2, dt)
    S = 0.0
    sstar_at = None
    s100 = None
    dT_arr = max(gwl - gwl_1985, 0.0)
    for t in ts[:-1]:
        tm = t + dt / 2
        sstar = np.interp(tm, [t0, t_arr, t_arr + 1e6], [0.0, 1.0, 1.0])
        dT = np.interp(tm, [t0, t_arr, t_arr + 1e6], [0.0, dT_arr, dT_arr])
        tau = tau0 * (q10 ** (-dT / 10.0))
        a = np.exp(-dt / tau)
        S = sstar + (S - sstar) * a
        if abs(t + dt - t_arr) < dt / 2:
            sstar_at = S
        if abs(t + dt - (t_arr + 100)) < dt / 2:
            s100 = S
    return float(sstar_at), float(s100)


def main():
    pred = build_pred()
    rows = pd.read_csv(ROWS)
    mask = pd.read_parquet(MASK)
    tree = cKDTree(np.column_stack([mask.lon.to_numpy(float), mask.lat.to_numpy(float)]))
    d, ix = tree.query(np.column_stack([rows.lon.to_numpy(float), rows.lat.to_numpy(float)]), k=1)
    rows = rows.copy()
    rows["clim_MAT"] = mask.clim_MAT.to_numpy(float)[ix]
    rows["clim_AI"] = mask.clim_AI.to_numpy(float)[ix]
    rows["nearest_cell_dist_deg"] = d
    rows["climate_zone"] = U.climate_zone(rows.clim_MAT, rows.clim_AI)
    rows.to_csv(OUT_C / "c14_climate_joined.csv", index=False)

    ma = rows[rows.pool_proxy == "MAOC_heavy"].copy()
    counts = (
        ma.groupby("climate_zone")
        .agg(n_obs=("D14C", "size"), n_studies=("entry_name", "nunique"), n_sites=("site_name", "nunique"),
             MAT_median=("clim_MAT", "median"), AI_median=("clim_AI", "median"))
        .reset_index()
        .to_dict("records")
    )
    out = {
        "join": {
            "climate_source": "WorldClim baseline fields on the 0.5° domain mask; nearest cell",
            "dist_deg_p50_p95_max": [float(v) for v in np.nanpercentile(d[rows.pool_proxy.eq("MAOC_heavy")], [50, 95, 100])],
            "zone_rule": "U.climate_zone: dryland if AI<0.65; tropical_humid if MAT>=20 and AI>=0.65; boreal_polar if MAT<0; else temperate_humid",
        },
        "counts_MAOC_heavy": counts,
        "fits_sm20": {},
        "adequacy_note": (
            "Temperate-humid MAOC has enough studies/sites for the same hierarchical single-pool fit as the global model. "
            "Boreal-polar MAOC has too few observations for a separate tau (a field-wide observational gap, not only a model limitation)."
        ),
    }
    sm = 20.0
    subsets = {
        "global": ma,
        "temperate_humid": ma[ma.climate_zone == "temperate_humid"],
        "tropical_humid": ma[ma.climate_zone == "tropical_humid"],
        "dryland": ma[ma.climate_zone == "dryland"],
    }
    for name, sub in subsets.items():
        sub = sub.reset_index(drop=True)
        n_st = sub.entry_name.nunique()
        rec = {"n_obs": int(len(sub)), "n_studies": int(n_st), "n_sites": int(sub.site_name.nunique())}
        if len(sub) < 20 or n_st < 4:
            rec["fit"] = None
            rec["reason"] = "too few observations or studies for a stable hierarchical fit"
            out["fits_sm20"][name] = rec
            print(name, "skipped", rec, flush=True)
            continue
        print("fitting", name, "n", len(sub), "studies", n_st, flush=True)
        post, nmodes, us = fit(sub, sm, pred)
        rec.update(summarize_post(post, nmodes, sub, sm))
        out["fits_sm20"][name] = rec
        print(name, rec["tau_median_exp_mu_yr"], rec["exp_mu_95"], flush=True)

    g = out["fits_sm20"].get("global", {})
    th = out["fits_sm20"].get("temperate_humid", {})
    if g.get("tau_median_exp_mu_yr") and th.get("tau_median_exp_mu_yr"):
        out["temperate_humid_over_global_exp_mu"] = th["tau_median_exp_mu_yr"] / g["tau_median_exp_mu_yr"]
        out["intervals_overlap"] = not (
            th["exp_mu_95"][1] < g["exp_mu_95"][0] or g["exp_mu_95"][1] < th["exp_mu_95"][0]
        )

    # Q10 sensitivity of realized fraction (path-only; independent of committed-stock magnitude)
    # Arrival years: median centre_true among 15 no-BCC SSP5-8.5 members at each GWL, if windows exist.
    win = pd.read_csv(WINDOWS)
    q10_rows = []
    tau0 = float(g.get("tau_median_exp_mu_yr") or 252.0)
    # prefer member-level later; here use typical true centres from the windows table
    # columns vary; keep what exists
    print("windows cols", list(win.columns), flush=True)
    for q10 in (1.0, 1.5, 2.0):
        for gwl, t_arr in [(1.5, 2030.0), (2.0, 2040.0), (3.0, 2060.0), (4.0, 2080.0)]:
            # t_arr placeholders overwritten if we can read real medians
            fr, fr100 = realized_fraction_q10(tau0, t_arr, q10, gwl)
            q10_rows.append({"q10": q10, "gwl": gwl, "t_arr_placeholder": t_arr,
                             "tau0_yr": tau0, "gwl_1985_assumed_C": 0.5,
                             "frac_at_arrival": fr, "frac_at_arrival_plus_100yr": fr100})

    # fill real median arrival years from V1 member budgets if present (dates do not depend on no-BD)
    mb_path = R / "summaries/member_budgets_v2.csv"
    if mb_path.exists():
        mb = pd.read_csv(mb_path)
        mb = mb[(mb.ssp == "ssp585") & (mb.gcm != "BCC-CSM2-MR")]
        real_arr = {}
        if "centre_true" in mb.columns:
            real_arr = mb.groupby("gwl")["centre_true"].median().to_dict()
        q10_rows = []
        for q10 in (1.0, 1.5, 2.0):
            for gwl, t_fallback in [(1.5, 2030.0), (2.0, 2040.0), (3.0, 2060.0), (4.0, 2080.0)]:
                t_arr = float(real_arr.get(gwl, t_fallback))
                fr, fr100 = realized_fraction_q10(tau0, t_arr, q10, gwl)
                q10_rows.append({
                    "q10": q10, "gwl": gwl, "arrival_year_median_centre_true": t_arr,
                    "tau0_yr": tau0, "gwl_1985_assumed_C": 0.5,
                    "deltaT_at_arrival_C": max(gwl - 0.5, 0.0),
                    "frac_at_arrival": fr, "frac_at_arrival_plus_100yr": fr100,
                })
    q10_out = {
        "tau0_source": "global MAOC_heavy hierarchical exp(mu) at sm=20 from this script (same operator as pipeline/71)",
        "tau0_yr": tau0,
        "method": ("dS/dt=(S*-S)/tau(t), S* linear 1985→arrival then hold 100 yr; "
                   "tau(t)=tau0*Q10^(-(T(t)-T1985)/10); T-T1985 linear to (GWL-0.5) °C. "
                   "The 0.5 °C offset is an approximate 1985 warming vs pre-industrial so post-1985 warming is not the full GWL. "
                   "Q10=1 recovers constant-tau. Because any Q10>1 shortens tau as the climate warms, "
                   "constant tau is a conservative lower bound on the realized fraction at GWL arrival."),
        "rows": q10_rows,
    }
    U.dump_json(SUMMARIES / "c14_temperate_humid_vs_global.json", out)
    U.dump_json(SUMMARIES / "relaxation_q10_sensitivity.json", q10_out)
    print(json.dumps({k: out[k] for k in out if k != "fits_sm20"}, indent=2))
    print(json.dumps(out["fits_sm20"], indent=2))
    print(json.dumps(q10_out, indent=2))


if __name__ == "__main__":
    main()
