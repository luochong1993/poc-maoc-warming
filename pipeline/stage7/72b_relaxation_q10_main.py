#!/usr/bin/env python3
"""Q10 on the SAME operator as 72_relaxation_v3.py (population τ, boot×GCM×τ, centre_true, no BCC).

Uses linearity in S*: for each GCM path, compute unit-node basis responses under time-varying
tau(t)=tau0*Q10^(-(T-T1985)/10), then contract with boot node deltas. Q10=1 must match main fractions.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

R = Path('/workspace/topic2_POC_MAOC/revision_2026-11-25')
O = R / 'proj_revision/c14'; S3 = R / 'summaries_v3'; P3 = R / 'proj_revision_v3'; V3 = R / 'validation_v3'
mb = pd.read_csv(S3 / 'member_budgets.csv')
hd = pd.read_parquet(O / 'tau_hyper_draws_sm20.parquet')
TG = np.exp(np.linspace(np.log(1.0), np.log(1e5), 241)); LT = np.log(TG)
DT = 0.1; Y0 = 1985.0; GWL_OFFSET = 0.5; Q10S = (1.0, 1.5, 2.0); POOL = 'MAOC_heavy'


def weights(mu, sd):
    if sd <= 0:
        w = np.zeros(len(LT)); w[np.argmin(np.abs(LT - mu))] = 1.0; return w
    w = np.exp(-0.5 * ((LT - mu) / sd) ** 2); return w / w.sum()


def basis_q10(node_years, t_arr, q10, gwl):
    """Unit hat-basis responses at [t_arr, t_arr+100] for each node under time-varying tau.
    Returns (n_nodes, n_tau, 2)."""
    ny = np.asarray(node_years, float); nb = len(ny)
    xs = np.r_[Y0, ny]; tmax = t_arr + 100.0
    ts = np.arange(Y0, tmax + DT / 2, DT)
    dT_arr = gwl - GWL_OFFSET
    out = np.zeros((nb, len(TG), 2))
    for j in range(nb):
        vals = np.zeros(len(xs)); vals[j + 1] = 1.0
        S = np.zeros(len(TG))
        for t in ts[:-1]:
            tm = t + DT / 2
            sstar = float(np.interp(tm, xs, vals))
            if tm <= t_arr:
                dT = dT_arr * (tm - Y0) / (t_arr - Y0) if t_arr > Y0 else dT_arr
            else:
                dT = dT_arr
            tau_t = TG * (q10 ** (-dT / 10.0))
            a = np.exp(-DT / tau_t)
            S = sstar + (S - sstar) * a
            if abs(t + DT - t_arr) < DT / 2: out[j, :, 0] = S
            if abs(t + DT - (t_arr + 100)) < DT / 2: out[j, :, 1] = S
    return out


def pct(xs):
    x = np.concatenate([np.atleast_1d(v) for v in xs])
    return [float(np.percentile(x, q)) for q in (2.5, 50, 97.5)]


bootcache = {}
def boots(tag):
    if tag not in bootcache:
        b = pd.read_parquet(P3 / f'boot_globals/{tag}.parquet').sort_values('boot')
        bootcache[tag] = (b['g_fut_MAOC_Pg'] - b['g_base_MAOC_Pg']).to_numpy()
    return bootcache[tag]

H = hd[hd.pool == POOL].sort_values('draw')
mu = H.mu.to_numpy(); sd = np.sqrt(H.sigma_within.to_numpy()**2 + H.sigma_between.to_numpy()**2)
W = np.stack([weights(m, s) for m, s in zip(mu, sd)])[:200]  # 200 x tau

ref = pd.read_json(S3 / 'relaxation_summary.json')
ref = ref[(ref.arrival == 'true') & (ref.ssp == 'ssp585') & (ref.pool == 'MAOC') & (ref.variant == 'population') & (ref.set == 'noBCC')]

rows = []
for gwl in (1.5, 2.0, 3.0, 4.0):
    for q10 in Q10S:
        real_arr_all, real_100_all, comm_all, fr_arr, fr_100, arr_years = [], [], [], [], [], []
        for gcm, g in mb[(mb.ssp == 'ssp585') & (~mb.gcm.eq('BCC-CSM2-MR'))].groupby('gcm'):
            g = g.sort_values('gwl'); g = g[g.gwl <= gwl + 1e-9]
            if len(g) == 0 or g.gwl.max() + 1e-9 < gwl: continue
            ny = g['centre_true'].tolist(); tags = g.tag.tolist(); ta = float(ny[-1])
            B = np.stack([boots(t) for t in tags])  # nb x 200
            br = basis_q10(ny, ta, q10, gwl)        # nb x tau x 2
            # weight over tau per boot: resp[b,n,q] = sum_tau W[b,tau]*br[n,tau,q]
            resp = np.einsum('bt,ntq->bnq', W, br)  # 200 x nb x 2
            real = np.einsum('nb,bnq->bq', B, resp) # 200 x 2
            comm = B[-1]
            real_arr_all.append(real[:, 0]); real_100_all.append(real[:, 1]); comm_all.append(comm)
            fr_arr.append(real[:, 0] / np.where(np.abs(comm) > 1e-9, comm, np.nan))
            fr_100.append(real[:, 1] / np.where(np.abs(comm) > 1e-9, comm, np.nan))
            arr_years.append(ta)
        row = dict(
            q10=q10, gwl=gwl, ssp='ssp585', set='noBCC', n_gcm=len(arr_years),
            arrival_year_min_max=[float(min(arr_years)), float(max(arr_years))],
            arrival_year_median=float(np.median(arr_years)),
            committed_bootxGCM_95=pct(comm_all),
            realized_to_arrival_bootxGCMxtau_95=pct(real_arr_all),
            realized_100yr_bootxGCMxtau_95=pct(real_100_all),
            fraction_realized_at_arrival_bootxGCMxtau_95=pct(fr_arr),
            fraction_realized_100yr_bootxGCMxtau_95=pct(fr_100),
            gwl_1985_assumed_C=GWL_OFFSET,
            deltaT_at_arrival_C=gwl - GWL_OFFSET,
        )
        if abs(q10 - 1.0) < 1e-12:
            r = ref[ref.gwl == gwl].iloc[0]
            row['ref_fraction_arrival'] = list(r['fraction_realized_at_arrival_bootxGCMxtau_95'])
            row['ref_fraction_100'] = list(r['fraction_realized_100yr_bootxGCMxtau_95'])
            row['abs_diff_arrival_median'] = abs(row['fraction_realized_at_arrival_bootxGCMxtau_95'][1] - r['fraction_realized_at_arrival_bootxGCMxtau_95'][1])
            row['matches_main_operator'] = bool(row['abs_diff_arrival_median'] < 0.005)
        rows.append(row)
        print(f'Q10={q10} GWL={gwl} f_arr={row["fraction_realized_at_arrival_bootxGCMxtau_95"]} match={row.get("matches_main_operator")}', flush=True)

out = {'method': {'GWL_offset_C': GWL_OFFSET, 'dt': DT,
                  'note': 'tau(t)=tau0*Q10^(-(T-T1985)/10); T-T1985 linear to (GWL-0.5)°C at arrival (accounting for ~0.5°C of warming by 1985). Q10=1 recovers constant-tau main operator of 72_relaxation_v3.py.'},
       'rows': rows}
(S3 / 'relaxation_q10_main_operator.json').write_text(json.dumps(out, indent=1))
(V3 / 'relaxation_q10_main_meta.json').write_text(json.dumps({'n_rows': len(rows), **out['method']}, indent=1))
print('DONE')
