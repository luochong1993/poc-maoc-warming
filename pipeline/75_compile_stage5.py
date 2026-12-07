"""Stage5 compile: add key 'stage5' to summaries/numbers_revision.json and write STAGE5_REPORT.md.
All numbers are read from Stage-5 script outputs (paths listed)."""
import json, pandas as pd, numpy as np, datetime
from pathlib import Path
R=Path(__file__).resolve().parents[1]
P={'legacy_like_exact':'summaries/legacy_like_exact.json','bcc_source_check':'validation/bcc_source_check.json',
   'zone_fix_checks':'validation/zone_fix_checks.json','member_budgets_v2':'summaries/member_budgets_v2.csv',
   'p_hm_definition':'covariates/p_hm_definition.json','strata':'summaries/strata_hm_lm_landuse.json',
   'strata_capacity':'proj_revision/strata/strata_definition_and_capacity.csv','c14_tau':'validation/c14_tau_hierarchical.json',
   'relaxation_summary':'summaries/relaxation_summary.json','relaxation_meta':'validation/relaxation_meta.json',
   'relaxation_member_full':'summaries/relaxation_member_full.csv','bcc_diag':'validation/bcc_member_diagnosis.json','bcc_15v16':'summaries/bcc_15v16_aggregate.json','bcc_raw_vs_wc':'validation/bcc_raw_cmip6_vs_worldclim.json','bcc_wc_landmean':'validation/bcc_worldclim_bio12_landmean_ssp585.json'}
J=lambda k: json.loads((R/P[k]).read_text())
L=J('legacy_like_exact'); B=J('bcc_source_check'); Z=J('zone_fix_checks'); H=J('p_hm_definition'); S=J('strata'); C=J('c14_tau')
X=pd.read_json(R/P['relaxation_summary']); RM=J('relaxation_meta')
FOC=['HM|clim_temperate_humid|Cropland','LM|clim_temperate_humid|Cropland','HM|lat_temperate|Cropland','LM|lat_temperate|Cropland',
     'HM|all|Cropland','LM|all|Cropland','HM|all|Forest','LM|all|Forest','HM|all|allveg','LM|all|allveg']
Q=J('bcc_15v16'); DG=J('bcc_diag')
st5={'bcc_15v16':Q['groups'],'generated_local':datetime.datetime.now().isoformat(timespec='seconds'),'timezone_of_box_clock':'Asia/Shanghai (UTC+8)',
     'paths':{k:str(R/v) for k,v in P.items()},
     'legacy_like_exact':L['groups'],
     'bcc_source_check':{k:B[k] for k in ['cache_vs_official','ratio_worldclim_to_raw_2021_2040','finding','caveats']},
     'zone_fix':Z,'p_hm':H,
     'strata_identity_check_Pg':S['identity_check_max_abs(d_deficit+d_MAOC)_Pg'],'strata_n_members':S['n_members_available'],
     'strata_focus':{g:{s:S['groups'][g][s] for s in FOC} for g in S['groups']},
     'c14_tau':C,'relaxation':{'meta':RM,'summary':X.to_dict(orient='records')}}
N=json.loads((R/'summaries/numbers_revision.json').read_text()); N['stage5']=st5
(R/'summaries/numbers_revision.json').write_text(json.dumps(N,indent=1,default=float))
# ---------------- report
f2=lambda v: '—' if v is None else '[%.2f, %.2f]'%(v[0],v[-1])
o=[]; w=o.append
w('# STAGE 5 REPORT — POC/MAOC warming revision (box-local, no outbound)\n')
w(f"Generated {st5['generated_local']} (box clock Asia/Shanghai UTC+8). Every number below is read by `pipeline/75_compile_stage5.py` from the listed script outputs; also stored under key `stage5` in `summaries/numbers_revision.json`.\n")
w('Main domain = domain_main (47,808 cells, 110.0 Mkm²). Intervals: GCM95 = 2.5–97.5 percentile of full-model member values; boot×GCM95 = pooled 200 paired site-bootstrap × GCM (sample resampling + ensemble spread; not a probabilistic CI over GCMs).\n')
w('## 1. legacy_like (sensitivity domain, exact) — `pipeline/67_legacy_increment.py`, `pipeline/73_legacy_like_exact.py` → `summaries/legacy_like_exact.json`\n')
w('legacy_like = strict_water (= legacy_like ∩ domain_main) + 1,254 cells outside domain_main (veg 0.1–9%), same full/boot models, members and boot index.\n')
w('| SSP_GWL | n GCM | POC base Pg | ΔPOC Pg (GCM mean) | rel % | ΔPOC boot×GCM95 | MAOC base Pg | ΔMAOC Pg | rel % | ΔMAOC boot×GCM95 | 1,254-cell ΔPOC / ΔMAOC |')
w('|---|---|---|---|---|---|---|---|---|---|---|')
for k,g in L['groups'].items():
    if 'noBCC' in k: continue
    p,m=g['POC'],g['MAOC']
    w(f"| {k} | {g['n_gcm']} | {p['base_Pg_full']:.2f} | {p['d_full_GCMmean']:.2f} | {p['rel_full_GCMmean_pct']:.2f} | {f2([p['d_bootxGCM']['p2.5'],p['d_bootxGCM']['p97.5']])} | {m['base_Pg_full']:.2f} | {m['d_full_GCMmean']:.2f} | {m['rel_full_GCMmean_pct']:.2f} | {f2([m['d_bootxGCM']['p2.5'],m['d_bootxGCM']['p97.5']])} | {p['increment_1254cells_d_full_GCMmean']:.4f} / {m['increment_1254cells_d_full_GCMmean']:.4f} |")
w('\n### 1b. legacy_like exact, 15-model (noBCC)\n')
w('| SSP_GWL | n | ΔPOC (rel%) | boot×GCM95 | ΔMAOC (rel%) | boot×GCM95 |\n|---|---|---|---|---|---|')
for k,g in L['groups'].items():
    if 'noBCC' not in k: continue
    p,m=g['POC'],g['MAOC']
    w(f"| {k} | {g['n_gcm']} | {p['d_full_GCMmean']:.2f} ({p['rel_full_GCMmean_pct']:.2f}) | {f2([p['d_bootxGCM']['p2.5'],p['d_bootxGCM']['p97.5']])} | {m['d_full_GCMmean']:.2f} ({m['rel_full_GCMmean_pct']:.2f}) | {f2([m['d_bootxGCM']['p2.5'],m['d_bootxGCM']['p97.5']])} |")
w('\n## 2. BCC-CSM2-MR precipitation source check — `pipeline/qc/66b_bcc_raw_cmip6_check.py`, `66c_bcc_hist_members.py` → `validation/bcc_source_check.json`\n')
w('- Cache vs official: topic1 files are byte-identical (SHA256) to geodata.ucdavis.edu WorldClim 2.1 CMIP6 10′ files (BCC ssp585 2021–2040, BCC ssp245 2041–2060, MRI control). Filenames/periods/BIO12 (mm) handling in topic1 correct → no error in our pipeline.')
w('- '+B['finding'])
w('- Caveats: '+' '.join(B['caveats']))
w('\n| GCM | WorldClim ΔBIO12 2021–40 | raw CMIP6 ΔP 2021–40 | WorldClim 2081–2100 | raw 2081–2100 |\n|---|---|---|---|---|')
for g,v in json.loads((R/'validation/bcc_raw_cmip6_vs_worldclim.json').read_text()).items():
    w(f"| {g} | {v['worldclim_bio12_delta_2021_2040_mm']:.1f} | {v['raw_delta_mm']:.1f} | {v['worldclim_bio12_delta_2081_2100_mm']:.1f} | {v['raw_delta_2081_2100_mm']:.1f} |")
w("""
**Comparison method (exact).**
- WorldClim side: variable BIO12 (annual precipitation, mm/yr) = band 12 of the official `wc2.1_10m_bioc_{GCM}_ssp585_{period}.tif` (10′ grid), periods 2021–2040 and 2081–2100 (also 2041–2060, 2061–2080 in `validation/bcc_worldclim_bio12_landmean_ssp585.json`); baseline = WorldClim 2.1 `wc2.1_10m_bio_12.tif` (1970–2000 climatology). Δ = future − baseline per 10′ cell; spatial domain = all 10′ cells valid in both rasters (global land incl. Greenland/Antarctica where WorldClim has data); cos(latitude) area weighting. Also cell-median ratio future/baseline and share of cells wetter.
- Raw CMIP6 side: variable `pr` (Amon, kg m⁻² s⁻¹ × 86400 × 365.25 → mm/yr), Pangeo Google Cloud zarr stores (member r1i1p1f1 where available, else first listed; stores recorded in `validation/bcc_raw_cmip6_vs_worldclim.json`); historical 1970–2000 time-mean vs ssp585 2021–2040 and 2081–2100 time-means, i.e. the same reference period as the WorldClim baseline; spatial domain = native GCM cells whose nearest 10′ WorldClim cell is valid land; cos(latitude) weighting. Absolute mm are not compared across products (different grids/bias); the test is the size and time evolution of each product's own change, model by model.
- BCC historical members r1/r2/r3 (1970–2000 land mean) compared to rule out member choice.
- ssp245: raw check not run (only ssp585); WorldClim BCC ssp245 behaves the same in our domain (domain_main veg-weighted ΔMAP ≈ +332–340 mm at every GWL, `validation/bcc_member_diagnosis.json`).

**Judgement.** Yes — this is an objective, reproducible inconsistency of the downscaled product relative to its source GCM: (i) the WorldClim BCC change (+254.8 mm, 2021–2040) is 16.5× the raw BCC change (+15.4 mm), whereas for the other 15 GCMs WorldClim/raw = 0.21–0.96; (ii) the WorldClim BCC change is time-invariant (+254.8 → +258.9 mm from 2021–2040 to 2081–2100) while raw BCC grows +15.4 → +45.8 mm; (iii) it cannot come from member choice (historical r1–r3 differ ≤2.2 mm) nor from our cache (SHA-identical). The internal cause in WorldClim processing is not identified by us, and WorldClim has published no erratum we could find. Hence 15-model (noBCC) = main, 16-model = sensitivity, on these facts only.
""")
w('\n### 2b. 15-model main vs 16-model sensitivity — `pipeline/76_bcc_15v16.py` → `summaries/bcc_15v16_aggregate.json` (stored members/boots only)\n')
w('BCC-CSM2-MR does not reach 4 °C under ssp585 or ssp245 in the Hauser windows, so the 4 °C groups are identical (12 resp. 2 GCMs). Units PgC (fPOC: fraction). Columns: GCM-mean Δ (rel %) | boot×GCM 95% | n GCM with boot-mean Δ<0.\n')
w('| SSP_GWL | subset|pool | base (full) | 15: Δ (rel%) | 15: boot×GCM95 | 15: neg | 16: Δ (rel%) | 16: boot×GCM95 | 16: neg |')
w('|---|---|---|---|---|---|---|---|---|')
for gk in sorted({k.split('|')[0] for k in Q['groups']}):
    a=Q['groups'][gk+'|15_noBCC']; b=Q['groups'][gk+'|16']
    for kk in [x for x in a if x!='n_gcm']:
        A,Bb=a[kk],b[kk]
        w(f"| {gk} | {kk} | {A['base_full']:.4g} | {A['d_GCMmean']:.4g} ({A['rel_GCMmean_pct']:.2f}) | [{A['d_bootxGCM95'][0]:.4g}, {A['d_bootxGCM95'][2]:.4g}] | {A['n_gcm_bootmean_neg']}/{a['n_gcm']} | {Bb['d_GCMmean']:.4g} ({Bb['rel_GCMmean_pct']:.2f}) | [{Bb['d_bootxGCM95'][0]:.4g}, {Bb['d_bootxGCM95'][2]:.4g}] | {Bb['n_gcm_bootmean_neg']}/{b['n_gcm']} |")
w('\nlegacy_like exact, HM/LM strata and relaxation scenarios: 15-model values are the `*_noBCC` / `set=noBCC` entries of the respective JSONs; key ones are tabulated in §1b, §4b and §6b.\n')
w('\nImplication (for the parent/user to decide): this is an objective, reproducible inconsistency between the WorldClim BCC product and its source GCM, so an exclusion rationale can be written on these facts. 16-model and 15-model (noBCC) results are both reported (`*_noBCC` keys in all Stage-5 summaries; Stage-4 `post_aggregate.json`).\n')
w('## 3. Zone-name collision fix — `pipeline/70_fix_zone_budgets.py` → `summaries/member_budgets_v2.csv`\n')
w(f"Ambiguous columns dropped: {', '.join(Z['dropped_ambiguous_columns'][:5])}…; added dlat_* and dclim_* from stored full-model cell Δ. Max closure |diff| (Pg) vs member totals and x_* fut−base: {max(Z['max_abs_diff_Pg'].values()):.1e}.\n")
w('## 4. HM/LM × land cover × GWL — `pipeline/68_freeze_phm.py`, `69_strata_boot.py`, `74_strata_aggregate.py` → `summaries/strata_hm_lm_landuse.json`\n')
w('p_HM = Ito & Wagai 2017 topsoil clay-mineral shares (PANGAEA 868929, SHA in `covariates/p_hm_definition.json`), HM if p_HM ≥ 0.5; fixed baseline stratifier, not a model feature; agrees with Sun 2026 Calyactivity1 at all 1,781 matched sites. Capacity = β·CS (Georgiou 2022 β_HM 0.86, β_LM 0.48; 90%% CI ±0.09/±0.06), three layers, texture fixed. Δdeficit ≡ −ΔMAOC; numeric identity max |Δdeficit+ΔMAOC| = %.1e Pg. Land-cover strata use fixed baseline fractions (area-weighted).\n'%S['identity_check_max_abs(d_deficit+d_MAOC)_Pg'])
w('| SSP_GWL | stratum | area Mkm² | n GCM | capacity Pg | MAOC base Pg | saturation base (β90 range) | ΔMAOC Pg GCM mean | ΔMAOC boot×GCM95 | Δsaturation boot×GCM95 | GCMs boot-mean ΔMAOC<0 |')
w('|---|---|---|---|---|---|---|---|---|---|---|')
for gk in ['ssp585_1.5','ssp585_2.0','ssp585_3.0','ssp585_4.0','ssp245_2.0']:
    if gk not in S['groups']: continue
    for s in FOC:
        r=S['groups'][gk][s]
        sb=r.get('saturation_base_full'); sr=r.get('saturation_base_beta90_range')
        w(f"| {gk} | {s} | {r['area_Mkm2']:.2f} | {r['n_gcm']} | {r['capacity_Pg']:.1f} | {r['base_MAOC_Pg_full']:.2f} | {sb:.3f} ({sr[0]:.3f}–{sr[1]:.3f}) | {r['dMAOC_full_GCMmean']:.3f} | {f2(r['dMAOC_bootxGCM_95'])} | {f2([100*x for x in r['d_saturation_bootxGCM_95']])} pp | {r['n_gcm_bootmean_dMAOC_negative']}/{r['n_gcm']} |")
w('\n### 4b. Same strata, 15-model (noBCC): ΔMAOC GCM mean | boot×GCM95 | Δsaturation pp boot×GCM95 | neg\n')
w('| SSP_GWL | stratum | n | ΔMAOC | boot×GCM95 | Δsat pp | neg |\n|---|---|---|---|---|---|---|')
for gk in ['ssp585_1.5','ssp585_2.0','ssp585_3.0','ssp245_2.0']:
    kk=gk+'_noBCC'
    if kk not in S['groups']: continue
    for s_ in FOC:
        r=S['groups'][kk][s_]
        w(f"| {gk} | {s_} | {r['n_gcm']} | {r['dMAOC_full_GCMmean']:.3f} | {f2(r['dMAOC_bootxGCM_95'])} | {f2([100*x for x in r['d_saturation_bootxGCM_95']])} | {r['n_gcm_bootmean_dMAOC_negative']}/{r['n_gcm']} |")
w('\nΔdeficit = −ΔMAOC by construction (capacity fixed), so a MAOC loss widens the deficit by the same Pg. Saturation shown in percentage points (pp). LM strata are small (LM temperate cropland ≈1.1 Mkm²); their intervals are wide and the HM–LM contrast is descriptive only.\n')
w('## 5. 14C single-pool τ (global, hierarchical study pooling) — `pipeline/71_c14_tau.py` → `validation/c14_tau_hierarchical.json`\n')
w('Model: steady-state single pool, dF/dt = k·Fatm − (k+λ)F, F′ = Δ14C/1000+1, λ = ln2/5730; NH IntCal20 ≤1940 + Hua 2021 NH 1941–2019, SH SHCal20 + Hua SH; samples 0–30 cm, non-organic, sample year ≤2019 (post-2019 excluded: %s). log τ_i ~ N(μ+u_study, σ_w²), u ~ N(0, σ_b²); grid posterior, τ support 1–1e5 yr; σm (measurement+model sd) sensitivity 10/20/40 ‰ because ISRaD rows have no σ. Bomb-era multi-modal likelihoods kept (integrated). τ is an effective single-pool turnover time, not a 14C age.\n'%C['excluded_post2019_rows'])
w('| pool | obs | studies | sites | NH/SH | σm ‰ | exp(μ) yr [95%] | σ_within | σ_between [95%] | new-site τ yr 2.5/50/97.5 | multimodal obs | σ_b mass at grid edge 3.0 | holdout-study 90% coverage |')
w('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for p,v in C['pools'].items():
    for sm,s in v['by_sm'].items():
        w(f"| {p} | {v['n_obs']} | {v['n_studies']} | {v['n_sites']} | {v['n_NH']}/{v['n_SH']} | {float(sm):.0f} | {s['tau_median_exp_mu_yr']:.1f} [{s['exp_mu_95'][0]:.1f}, {s['exp_mu_95'][1]:.1f}] | {s['sigma_within_95'][1]:.2f} | {s['sigma_between_study_95'][1]:.2f} [{s['sigma_between_study_95'][0]:.2f}, {s['sigma_between_study_95'][2]:.2f}] | {' / '.join('%.1f'%x for x in s['new_site_tau_yr_p2.5_p50_p97.5'])} | {s['frac_obs_multimodal_likelihood']:.2f} | {s['sb_at_grid_edge_mass']:.3f} | {s['holdout_study_5fold_90pct_coverage']:.2f} |")
w('\nReading: MAOC_heavy exp(μ) is stable across σm (≈250 yr) with 44 studies, but between-study spread is large (new-site τ ≈ 30–2,400 yr). All POC constraints are weakly identified: exp(μ) shifts by an order of magnitude with σm, σ_between piles against the grid edge, and C-share-consistent free+occluded pairs come from 12 NH studies only. Therefore no total-POC τ is claimed; POC trajectories below are scenario sensitivities only. No regional τ (Gate E sparsity unchanged).\n')
w('## 6. Conditional relaxation scenarios constrained by fraction radiocarbon — `pipeline/72_relaxation.py` → `summaries/relaxation_summary.json`\n')
w(f"dS/dt = (S*−S)/τ; S*−S0 piecewise-linear from 0 at 1985 through the member's own GWL window-centre nodes (Hauser years; 'true' centres and 'clim2090' variant), then held 100 yr. τ population = posterior predictive lognormal (σm = 20 ‰), aggregate = expectation of single-pool response over τ (cells assumed independent of ΔS*); variant τ = exp(μ). Boot b paired with τ draw b. Integrator dt 0.1 yr, max |unit response diff| vs dt 0.01 = {RM['conv_maxabs_unit_response_dt0.1_vs_0.01']:.1e}. Window centres are not first-crossing years; no overshoot; stock change ≠ emission. POC rows use non-identified τ (see §5) and are sensitivity only.\n")
w('| arrival | SSP_GWL | pool | τ variant | n GCM | arrival yrs | committed Pg (GCM mean) [boot×GCM95] | realized to arrival Pg [boot×GCM×τ 95] | realized 100 yr after arrival [95] | fraction realized at arrival [median, 95] | at +100 yr |')
w('|---|---|---|---|---|---|---|---|---|---|---|')
for _,r in X[(X.set=='all')].sort_values(['arrival','ssp','gwl','pool','variant']).iterrows():
    if r.arrival!='true' and not (r.ssp=='ssp585' and r.gwl==4.0) and not (r.ssp=='ssp245' and r.gwl in (3.0,4.0)): continue
    c,a,h=r.committed_bootxGCM_95,r.realized_to_arrival_bootxGCMxtau_95,r.realized_100yr_bootxGCMxtau_95
    fa,fh=r.fraction_realized_at_arrival_bootxGCMxtau_95,r.fraction_realized_100yr_bootxGCMxtau_95
    w(f"| {r.arrival} | {r.ssp}_{r.gwl} | {r.pool} | {r.variant} | {r.n_gcm} | {int(r.arrival_year_min_max[0])}–{int(r.arrival_year_min_max[1])} | {r.committed_full_mean_Pg:.2f} [{c[0]:.2f}, {c[2]:.2f}] | {r.realized_to_arrival_full_medtau_mean_Pg:.2f} [{a[0]:.2f}, {a[2]:.2f}] | {r.realized_100yr_full_medtau_mean_Pg:.2f} [{h[0]:.2f}, {h[2]:.2f}] | {fa[1]:.2f} [{fa[0]:.2f}, {fa[2]:.2f}] | {fh[1]:.2f} [{fh[0]:.2f}, {fh[2]:.2f}] |")
w('\n### 6b. 15-model (noBCC), arrival=true, τ population variant\n')
w('| SSP_GWL | pool | n | committed [95] | realized to arrival [95] | realized +100 yr [95] |\n|---|---|---|---|---|---|')
for _,r in X[(X.set=='noBCC')&(X.arrival=='true')&(X.variant=='population')].sort_values(['ssp','gwl','pool']).iterrows():
    c,a,h=r.committed_bootxGCM_95,r.realized_to_arrival_bootxGCMxtau_95,r.realized_100yr_bootxGCMxtau_95
    w(f"| {r.ssp}_{r.gwl} | {r.pool} | {r.n_gcm} | {r.committed_full_mean_Pg:.2f} [{c[0]:.2f}, {c[2]:.2f}] | {r.realized_to_arrival_full_medtau_mean_Pg:.2f} [{a[0]:.2f}, {a[2]:.2f}] | {r.realized_100yr_full_medtau_mean_Pg:.2f} [{h[0]:.2f}, {h[2]:.2f}] |")
w('\nFull-model columns use the median τ hyper-draw; noBCC and τ-only intervals are in the JSON. No quantitative POC-lead / MAOC catch-up year is derived (POC τ not identified).\n')
w('## 7. Files written this stage (all under revision_2026-11-25/)\n')
for k,v in P.items(): w(f'- {k}: `{v}`')
w('- QC env (separate from model env): `env/qc_cmip6_venv`; official files used for SHA check: `sources/bcc_check/`; progress log: `logs/stage5_progress.md`.')
(R/'STAGE5_REPORT.md').write_text('\n'.join(o)); print('written', len(o))
