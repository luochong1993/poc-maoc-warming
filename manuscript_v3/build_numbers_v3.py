"""V2 manuscript numbers: flatten V3 (no-BD) script outputs -> placeholders_v3.json + number_provenance_v3.{csv,md}.
Rule: every projected change is the pooled bootstrap x GCM MEDIAN with its 2.5-97.5% interval (sole main statistic).
Full-model GCM means are not used in the V2 text. V1 (with-BD) values appear only as labelled SI sensitivity keys (prefix V1_)."""
import json, csv, re
from pathlib import Path
R = Path('/workspace/topic2_POC_MAOC/revision_2026-11-25'); OUT = R/'manuscript_v3'
SRC = {'NR': 'summaries_v3/numbers_revision_v3.json', 'BA': 'summaries_v3/bcc_15v16_aggregate.json',
       'D7': 'summaries_v3/stage7_derived.json', 'LZ': 'summaries_v3/layer_zone.json', 'F2': 'summaries_v3/fig2_numbers.json',
       'RX': 'summaries_v3/relaxation_summary.json', 'ST': 'summaries_v3/strata_hm_lm_landuse.json',
       'LG': 'summaries_v3/legacy_like_v3_bootx.json', 'C14TH': 'summaries_v3/c14_temperate_humid_vs_global.json',
       'Q10': 'summaries_v3/relaxation_q10_main_operator.json', 'Q10OLD': 'summaries_v3/relaxation_q10_sensitivity.json', 'BDSH': 'summaries_v3/bd_shap_climate_attribution.json', 'FPR': 'summaries_v3/fpoc_paired_zone_contrast.json', 'GX': 'validation_v3/gam_xgb_joint_climate.json', 'GS': 'validation_v3/gam_insupport_slopes.json',
       'GF': 'validation_v3/gam_report_full_MAT.json', 'RM': 'validation_v3/relaxation_meta.json',
       'EX': 'manuscript_v3/derived/ms_extra_numbers.json',
       'V1': 'summaries/numbers_revision.json', 'BJ': 'validation/bcc_raw_cmip6_vs_worldclim.json'}
DAT = {k: json.load(open(R/v)) for k, v in SRC.items()}
P = {}; ROWS = []
def get(src, ptr):
    d = DAT[src]
    for k in ptr.split('/'):
        d = d[int(k)] if isinstance(d, list) else d[k]
    return d
def m(x, d):
    s = f'{x:,.{d}f}' if abs(x) >= 10000 else f'{x:.{d}f}'
    if s.strip('-0.') == '': s = s.lstrip('-')
    return s.replace('-', '−')
def add(key, val, txt, src, ptr, note=''):
    assert key not in P, key
    P[key] = txt; ROWS.append(dict(key=key, text=txt, raw=json.dumps(val)[:200], source=SRC.get(src, src), pointer=ptr, note=note))
def v(key, src, ptr, d=1, scale=1, absval=False, note=''):
    x = get(src, ptr); y = x*scale; y = abs(y) if absval else y; add(key, x, m(y, d), src, ptr, note)
def tri(key, src, ptr, d=1, scale=1, absmed=False, note='boot x GCM'):
    """ptr -> [p2.5, median, p97.5] list or dict with p2.5/median/p97.5 (or p2_5/median/p97_5)."""
    x = get(src, ptr)
    if isinstance(x, dict):
        a = x.get('p2.5', x.get('p2_5')); md = x['median']; b = x.get('p97.5', x.get('p97_5'))
    else:
        a, md, b = x[0], x[1], x[2]
    add(key, md, m(abs(md*scale) if absmed else md*scale, d), src, ptr+'[median]', note)
    if absmed:
        add(key+'_S', md, m(md*scale, d), src, ptr+'[median] signed', note)
        lo, hi = sorted([abs(a*scale), abs(b*scale)]); add(key+'_ABSCI', [a, b], f'{m(lo, d)}–{m(hi, d)}', src, ptr+'[2.5,97.5] abs', note)
    add(key+'_CI', [a, b], f'{m(a*scale, d)} to {m(b*scale, d)}', src, ptr+'[2.5,97.5]', note)
GW = ['1.5', '2.0', '3.0', '4.0']; T_ = lambda g: g.replace('.', '')
# ---- sample, domain, CV, models
for k, p in [('N_ROWS', 'sample/n_rows'), ('N_SITES', 'sample/n_sites'), ('N_PUBS', 'sample/n_publications'), ('N_CELLS', 'domain/n_domain_main'),
             ('NBOOT', 'NBOOT'), ('N_AOA_IN', 'AOA/n_inside'), ('N_ORG_EXCL', 'domain/organic_or_peat_excluded/n'),
             ('N_LEGACY', 'domain/sensitivity_domains/legacy_like_veg0p10pct_water0p5pct/n')]:
    v(k, 'NR', p, 0)
v('AREA_DOMAIN', 'NR', 'domain/area_domain_main_Mkm2', 1); v('AREA_VEG', 'NR', 'domain/veg_weighted_area_Mkm2', 1)
v('AREA_ORG_EXCL', 'NR', 'domain/organic_or_peat_excluded/area_Mkm2', 1)
v('AREA_LEGACY', 'NR', 'domain/sensitivity_domains/legacy_like_veg0p10pct_water0p5pct/area_Mkm2', 1)
for sch, S in [('site', 'SITE'), ('block200', 'B200'), ('block500', 'B500')]:
    for pool in ['POC', 'MAOC']:
        v(f'R2_{S}_{pool}', 'NR', f'CV/{sch}/{pool}_g_kg/oof/R2', 2); v(f'RMSE_{S}_{pool}', 'NR', f'CV/{sch}/{pool}_g_kg/oof/RMSE', 1)
        v(f'NGRP_{S}_{pool}', 'NR', f'CV/{sch}/{pool}_g_kg/n_groups', 0)
        v(f'V1_R2_{S}_{pool}', 'V1', f'CV/{sch}/{pool}_g_kg/oof/R2', 2, note='V1 with-BD sensitivity')
for pool in ['POC', 'MAOC']:
    v(f'R2_GAM_{pool}', 'NR', f'GAM/site_oof/{pool}_g_kg/R2', 2)
    e = f'full_models/{pool}_g_kg'
    v(f'NTREE_{pool}', 'NR', e+'/n_estimators', 0); v(f'SMEAR_{pool}', 'NR', e+'/smear', 3); v(f'R2_INS_{pool}', 'NR', e+'/in_sample/R2', 2)
    v(f'XGB_DEPTH_{pool}', 'NR', e+'/cfg/max_depth', 0); v(f'XGB_MCW_{pool}', 'NR', e+'/cfg/min_child_weight', 0)
    v(f'XGB_L_{pool}', 'NR', e+'/cfg/reg_lambda', 1); v(f'XGB_A_{pool}', 'NR', e+'/cfg/reg_alpha', 1)
mj = json.load(open(R/'models_v3/xgb_POC_g_kg_full.json'))
fn = mj['learner'].get('feature_names', [])
add('N_FEAT', len(fn), str(len(fn)), 'models_v3/xgb_POC_g_kg_full.json', 'learner/feature_names (len)')
add('BD_IN_FEATURES', any('bdod' in f for f in fn), 'no' if not any('bdod' in f for f in fn) else 'YES', 'models_v3/xgb_POC_g_kg_full.json', 'learner/feature_names contains bdod?')
# ---- GAM diagnostics
v('MAT_P5', 'GS', 'training_MAT_p5', 1); v('MAT_P95', 'GS', 'training_MAT_p95', 1)
nopp = {p: sum((d['gam_slope_in_p5_p95_g_kg_per_C'] > 0) != (d['xgb_slope_in_p5_p95_g_kg_per_C'] > 0) for d in get('GS', f'pools/{p}')) for p in ['POC_g_kg', 'MAOC_g_kg']}
ntot = sum(len(get('GS', f'pools/{p}')) for p in ['POC_g_kg', 'MAOC_g_kg'])
add('GAM_NOPP', nopp, str(sum(nopp.values())), 'GS', 'pools/*/ sign(gam_slope) != sign(xgb_slope)', 'count')
add('GAM_NCOMB', ntot, str(ntot), 'GS', 'pools/* (len)')
nflag = sum(1 for f in get('GF', 'flags') if f.get('unbounded_cold_artefact') or f.get('unbounded_hot_artefact'))
add('GAM_NCOLDFLAG', nflag, str(nflag), 'GF', 'flags (unbounded artefacts outside p5-p95)')
# ---- AOA
v('AREA_AOA_IN', 'NR', 'AOA/area_inside_km2', 1, 1e-6); v('AOA_THR', 'NR', 'AOA/threshold_q95_site_loo', 2)
add('N_AOA_FEAT', len(get('NR', 'AOA/features')), str(len(get('NR', 'AOA/features'))), 'NR', 'AOA/features (len)')
ai, ao = get('NR', 'AOA/area_inside_km2'), get('NR', 'AOA/area_outside_km2')
add('AOA_IN_PCT', [ai, ao], m(100*ai/(ai+ao), 0), 'NR', 'AOA/area_inside_km2 / (inside+outside)', 'derived ratio')
add('V1_N_AOA_FEAT', len(get('V1', 'AOA/features')), str(len(get('V1', 'AOA/features'))), 'V1', 'AOA/features (len)', 'V1 AOA')
v('V1_AREA_AOA_IN', 'V1', 'AOA/area_inside_km2', 1, 1e-6, note='V1 unweighted 16-feature AOA')
A4 = 'AOA/aoa_4C_ssp585'
v('AOA4_NGCM', 'NR', A4+'/n_gcm', 0)
for k, f in [('AOA4_LEAVE', 'frac_leaving_mean'), ('AOA4_LEAVE_MIN', 'frac_leaving_min'), ('AOA4_LEAVE_MAX', 'frac_leaving_max'),
             ('AOA4_RATIO', 'area_ratio_mean'), ('AOA4_RATIO_MIN', 'area_ratio_min'), ('AOA4_RATIO_MAX', 'area_ratio_max')]:
    v(k, 'NR', A4+'/'+f, 0, 100)
add('AOA4_AREA', None, m(get('NR', A4+'/area_ratio_mean')*ai*1e-6, 1), 'NR', A4+'/area_ratio_mean × AOA/area_inside_km2', 'derived')
for z, K in [('boreal_polar', 'BOREAL'), ('dryland', 'DRY'), ('tropical_humid', 'TROP'), ('temperate_humid', 'TEMP')]:
    v(f'AOAOUT_FRAC_{K}', 'LZ', f'zones/{z}/frac_zone_outside_AOA', 0, 100); v(f'AOAOUT_SHARE_{K}', 'LZ', f'zones/{z}/share_of_all_outside_AOA', 0, 100)
# ---- baseline (full model; no GCM involved)
for k, p, d in [('POC0', 'POC_Pg', 1), ('MAOC0', 'MAOC_Pg', 1), ('SOC0', 'SOC_Pg', 1), ('FPOC0_AREA', 'fPOC_area', 2), ('FPOC0_STOCK', 'fPOC_stock', 2)]:
    v(k, 'NR', 'baseline_full_model/'+p, d); v('V1_'+k, 'V1', 'baseline_full_model/'+p, d, note='V1 with-BD')
add('MAOC0_DIFF_V1', None, m(get('NR', 'baseline_full_model/MAOC_Pg')-get('V1', 'baseline_full_model/MAOC_Pg'), 1), 'NR−V1', 'baseline_full_model/MAOC_Pg difference', 'derived')
for L, K in [('0-5cm', 'L1'), ('5-15cm', 'L2'), ('15-30cm', 'L3')]:
    v(f'FPOCST_{K}', 'LZ', f'layers/{L}/fPOC_stock', 2); v(f'POC_{K}', 'LZ', f'layers/{L}/POC_Pg', 1); v(f'MAOC_{K}', 'LZ', f'layers/{L}/MAOC_Pg', 1)
for pool in ['POC', 'MAOC']:
    for feat, K in [('Land cover', 'LC'), ('PET / aridity', 'PET'), ('Texture (clay, silt, sand, CS)', 'TEX'), ('Seasonality / DTR', 'SEAS'),
                    ('MAT', 'MAT'), ('Depth', 'DEPTH'), ('pH', 'PH'), ('Coarse fragments', 'CF')]:
        add(f'SHAP_{pool}_{K}', get('F2', f'shap_share_{pool}_g_kg')[feat], m(100*get('F2', f'shap_share_{pool}_g_kg')[feat], 0), 'F2', f'shap_share_{pool}_g_kg/{feat}', '% of mean |SHAP|')
for c in ['HM', 'LM']:
    v(f'OBS_N_{c}', 'F2', f'obs_n_{c}', 0); v(f'OBS_EXC_{c}', 'F2', f'obs_frac_above_cap_{c}', 0, 100)
    v(f'OBS_SAT_{c}', 'F2', f'obs_sat_median_{c}', 2); v(f'GRID_SAT_{c}', 'F2', f'grid_sat_areamedian_{c}', 2)
for s in ['clim_boreal_polar', 'clim_temperate_humid', 'clim_dryland', 'clim_tropical_humid', 'AOA_out', 'AOA_in', 'lc_Cropland', 'lc_Forest', 'lc_Tundra']:
    K = s.upper().replace('CLIM_', '').replace('LC_', '')
    for pool in ['POC', 'MAOC']:
        v(f'BASESHARE_{pool}_{K}', 'EX', f'baseline_full_share/{s}/{pool}', 0, 100, note='full-model baseline share')
# ---- projections: boot x GCM median (sole statistic)
SUBS = ['AOA_in', 'AOA_out', 'clim_boreal_polar', 'clim_temperate_humid', 'clim_tropical_humid', 'clim_dryland', 'lc_Cropland', 'lc_Forest', 'lc_Tundra', 'lc_Grassland', 'lc_Shrubland']
for ssp in ['ssp585', 'ssp245']:
    for g in GW:
        for setn, S in [('15_noBCC', ''), ('16', '_16')]:
            G = f'groups/{ssp}_{g}|{setn}'; T = f'{ssp.upper()}_{T_(g)}{S}'
            v(f'NGCM_{T}', 'BA', G+'/n_gcm', 0)
            for pool in ['POC', 'MAOC']:
                e = G+f'/g|{pool}'
                tri(f'D{pool}_{T}', 'BA', e+'/d_bootxGCM95', 1, absmed=True); add(f'D{pool}_{T}_ABS', None, P[f'D{pool}_{T}'].lstrip('−'), 'BA', e+'/d_bootxGCM95[median] abs')
                tri(f'REL{pool}_{T}', 'BA', e+'/rel_bootxGCM95_pct', 1, absmed=True); add(f'REL{pool}_{T}_ABS', None, P[f'REL{pool}_{T}'].lstrip('−'), 'BA', e+'/rel_bootxGCM95_pct[median] abs')
                v(f'NNEG{pool}_{T}', 'BA', e+'/n_gcm_bootmean_neg', 0)
                if ssp == 'ssp585' and setn == '15_noBCC' and g in ('2.0', '4.0'):
                    for sub in SUBS:
                        e2 = G+f'/{sub}|{pool}'; K = sub.upper().replace('CLIM_', '').replace('LC_', '')
                        tri(f'D{pool}_{T}_{K}', 'BA', e2+'/d_bootxGCM95', 1, absmed=True); tri(f'REL{pool}_{T}_{K}', 'BA', e2+'/rel_bootxGCM95_pct', 1, absmed=True)
# V1 with-BD 4 C (labelled sensitivity)
for g in ['2.0', '4.0']:
    for pool in ['POC', 'MAOC']:
        e = f'stage5/bcc_15v16/ssp585_{g}|15_noBCC/g|{pool}'
        tri(f'V1_D{pool}_{T_(g)}', 'V1', e+'/d_bootxGCM95', 1, note='V1 with-BD boot x GCM'); tri(f'V1_REL{pool}_{T_(g)}', 'V1', e+'/rel_bootxGCM95_pct', 1, note='V1 with-BD boot x GCM')
# ---- extra (boot x GCM) metrics
for g in GW:
    G = f'groups/ssp585_{g}|15_noBCC'; T = f'SSP585_{T_(g)}'
    tri(f'RATIO_MP_{T}', 'EX', G+'/ratio_MAOC_to_POC_loss', 2); v(f'RATIO_MP_{T}_FGT1', 'EX', G+'/ratio_MAOC_to_POC_loss/frac_gt_1', 0, 100)
    tri(f'MSHARE_{T}', 'EX', G+'/MAOC_share_of_net_loss', 2); tri(f'DSOC_{T}', 'EX', G+'/dSOC_Pg', 1, absmed=True); tri(f'RELSOC_{T}', 'EX', G+'/rel_SOC_pct', 1, absmed=True)
    tri(f'RATIO_MP_IN_{T}', 'EX', G+'/AOA_in|ratio_MAOC_to_POC_loss', 2); v(f'RATIO_MP_IN_{T}_FGT1', 'EX', G+'/AOA_in|ratio_MAOC_to_POC_loss/frac_gt_1', 0, 100)
    tri(f'PSHARE_IN_{T}', 'EX', G+'/AOA_in|POC_share_within', 2); tri(f'PSHARE_OUT_{T}', 'EX', G+'/AOA_out|POC_share_within', 2)
    for s in ['clim_boreal_polar', 'clim_temperate_humid', 'clim_dryland', 'clim_tropical_humid', 'AOA_out', 'lc_Cropland', 'lc_Forest']:
        K = s.upper().replace('CLIM_', '').replace('LC_', '')
        tri(f'MLOSS_{K}_{T}', 'EX', G+f'/{s}|MAOC_loss_share', 0, 100); tri(f'PLOSS_{K}_{T}', 'EX', G+f'/{s}|POC_loss_share', 0, 100)
# ---- derived partition metrics (stage7_derived; boot x GCM)
for ssp, g in [('ssp585', x) for x in GW]+[('ssp245', '2.0')]:
    G = f'groups/{ssp}_{g}|15_noBCC'; T = f'{ssp.upper()}_{T_(g)}'
    tri(f'SHARE_{T}', 'D7', G+'/share_of_net_SOC_loss_from_POC', 2); tri(f'RELDIFF_{T}', 'D7', G+'/rel_POC_minus_rel_MAOC_pp', 1)
    v(f'RELDIFF_{T}_FNEG', 'D7', G+'/rel_POC_minus_rel_MAOC_pp/frac_negative', 0, 100)
    for w in ['area', 'stock']:
        tri(f'DFPOC_{w.upper()}_{T}', 'D7', G+f'/d_fPOC_{w}', 2, 100); tri(f'RELDFPOC_{w.upper()}_{T}', 'D7', G+f'/rel_d_fPOC_{w}_pct', 1)
        v(f'DFPOC_{w.upper()}_{T}_FNEG', 'D7', G+f'/d_fPOC_{w}/frac_negative', 0, 100); v(f'DFPOC_{w.upper()}_{T}_NGNEG', 'D7', G+f'/n_gcm_bootmean_d_fPOC_{w}_negative', 0)
    for s in ['clim_boreal_polar', 'clim_temperate_humid', 'clim_tropical_humid', 'clim_dryland', 'AOA_in', 'AOA_out']:
        K = s.upper().replace('CLIM_', '')
        tri(f'DFPOCST_{K}_{T}', 'D7', G+f'/d_fPOC_stock_by_subset/{s}', 2, 100); v(f'DFPOCST_{K}_{T}_FNEG', 'D7', G+f'/d_fPOC_stock_by_subset/{s}/frac_negative', 0, 100)
# ---- BCC source check (climate inputs; unchanged by the no-BD retrain; V1 files)
S5 = 'stage5/bcc_source_check'
v('BCC_RATIO', 'V1', S5+'/ratio_worldclim_to_raw_2021_2040/BCC-CSM2-MR', 1, note='GCM input diagnostic, model-independent')
v('OTH_RATIO_MIN', 'V1', S5+'/ratio_worldclim_to_raw_2021_2040/other15_min', 2); v('OTH_RATIO_MAX', 'V1', S5+'/ratio_worldclim_to_raw_2021_2040/other15_max', 2)
for f, K in [('worldclim_bio12_delta_2021_2040_mm', 'BCC_WC_2040'), ('raw_delta_mm', 'BCC_RAW_2040'), ('worldclim_bio12_delta_2081_2100_mm', 'BCC_WC_2100'), ('raw_delta_2081_2100_mm', 'BCC_RAW_2100')]:
    v(K, 'BJ', 'BCC-CSM2-MR/'+f, 1)
# ---- legacy-like domain (V3, boot x GCM relative change)
for g in GW:
    for pool in ['POC', 'MAOC']:
        tri(f'LEG_REL{pool}_{T_(g)}', 'LG', f'{g}/{pool}', 1)
# ---- mineral classes and strata (V3)
v('AREA_HM', 'ST', 'groups/ssp585_4.0_noBCC/HM|all|allveg/area_Mkm2', 1); v('AREA_LM', 'ST', 'groups/ssp585_4.0_noBCC/LM|all|allveg/area_Mkm2', 1)
add('AREA_UNCL', None, m(get('NR', 'domain/area_domain_main_Mkm2')-get('ST', 'groups/ssp585_4.0_noBCC/HM|all|allveg/area_Mkm2')-get('ST', 'groups/ssp585_4.0_noBCC/LM|all|allveg/area_Mkm2'), 1), 'NR,ST', 'domain − HM − LM', 'derived')
v('PHM_AGREE', 'V1', 'stage5/p_hm/validation_vs_Sun_Calyactivity1_sites/agreement', 0, 100, note='fixed stratifier; unchanged by retrain')
v('PHM_NSITES', 'V1', 'stage5/p_hm/validation_vs_Sun_Calyactivity1_sites/n_sites_both_classified', 0)
v('STRATA_ID_RAW', 'ST', 'identity_check_max_abs(d_deficit+d_MAOC)_Pg', 3, 1e12); _x = get('ST', 'identity_check_max_abs(d_deficit+d_MAOC)_Pg'); assert abs(_x) < 1e-12; add('STRATA_ID', _x, '<10⁻¹²', 'ST', 'identity_check_max_abs(d_deficit+d_MAOC)_Pg', 'bound asserted in script')
for g in ['2.0', '4.0']:
    for st, K in [('HM|clim_temperate_humid|Cropland', 'HM_TCROP'), ('LM|clim_temperate_humid|Cropland', 'LM_TCROP'), ('HM|all|allveg', 'HM_ALL'), ('LM|all|allveg', 'LM_ALL'),
                  ('HM|clim_temperate_humid|Forest', 'HM_TFOR'), ('LM|clim_temperate_humid|Forest', 'LM_TFOR')]:
        e = f'groups/ssp585_{g}_noBCC/{st}'; T = f'{K}_{T_(g)}'
        tri(f'RELDMAOC_{T}', 'ST', e+'/rel_dMAOC_pct_bootxGCM_95', 1, absmed=True); tri(f'DSAT_{T}', 'ST', e+'/d_saturation_bootxGCM_95', 1, 100, absmed=True)
        tri(f'DDEF_{T}', 'ST', e+'/d_deficit_bootxGCM_95', 1)
        if g == '4.0':
            v(f'DEF0_{K}', 'ST', e+'/deficit_base_Pg_full', 1); v(f'SAT0_{K}', 'ST', e+'/saturation_base_full', 2); v(f'AREA_{K}', 'ST', e+'/area_Mkm2', 1)
_src = open(R/'pipeline/stage7/69_strata_boot_v3.py').read()
_B = eval(re.search(r'BETA = (\{[^}]*\})', _src).group(1)); _BC = eval(re.search(r'BETA_CI90 = (\{[^}]*\})', _src).group(1))
for c in ['HM', 'LM']:
    add(f'BETA_{c}', _B[c], f'{_B[c]:.2f}', 'pipeline/stage7/69_strata_boot_v3.py', 'BETA (Georgiou 2022)'); add(f'BETA_{c}_CI', _BC[c], f'{_BC[c]:.2f}', 'pipeline/stage7/69_strata_boot_v3.py', 'BETA_CI90')
# ---- 14C (pool fits: V1 stage5 c14_tau, re-confirmed in V3 c14 json; independent of soil model)
C = 'stage5/c14_tau/pools'
for pool, K in [('MAOC_heavy', 'MAOC'), ('POC_free_plus_occluded_Cweighted', 'POCFO'), ('POC_light_unspecified', 'POCLU'), ('POC_free_light', 'POCFL'), ('POC_occluded_light', 'POCOL')]:
    v(f'C14_NOBS_{K}', 'V1', f'{C}/{pool}/n_obs', 0); v(f'C14_NSTUD_{K}', 'V1', f'{C}/{pool}/n_studies', 0); v(f'C14_NSITE_{K}', 'V1', f'{C}/{pool}/n_sites', 0)
    for sm in ['10.0', '20.0', '40.0']:
        e = f'{C}/{pool}/by_sm/{sm}'; S = sm.split('.')[0]
        v(f'TAU_{K}_SM{S}', 'V1', e+'/tau_median_exp_mu_yr', 0)
        x = get('V1', e+'/exp_mu_95'); add(f'TAU_{K}_SM{S}_CI', x, f'{m(x[0],0)}–{m(x[-1],0)}', 'V1', e+'/exp_mu_95')
        x = get('V1', e+'/new_site_tau_yr_p2.5_p50_p97.5'); add(f'TAUNEW_{K}_SM{S}_CI', x, f'{m(x[0],0)}–{m(x[2],0)}', 'V1', e+'/new_site_tau_yr_p2.5_p50_p97.5')
        v(f'HOLD_COV_{K}_SM{S}', 'V1', e+'/holdout_study_5fold_90pct_coverage', 0, 100)
        x = get('V1', e+'/sigma_within_95'); add(f'SW_{K}_SM{S}', x, m(x[1], 2), 'V1', e+'/sigma_within_95[1]')
        x = get('V1', e+'/sigma_between_study_95'); add(f'SB_{K}_SM{S}', x, m(x[1], 2), 'V1', e+'/sigma_between_study_95[1]')
v('C14_EXCL_POST2019_MAOC', 'V1', 'stage5/c14_tau/excluded_post2019_rows/MAOC_heavy', 0)
yr = get('V1', f'{C}/MAOC_heavy/sample_year_range'); add('C14_YR_MAOC', yr, f'{yr[0]}–{yr[1]}', 'V1', f'{C}/MAOC_heavy/sample_year_range')
v('C14G_TAU', 'C14TH', 'fits_sm20/global/tau_median_exp_mu_yr', 1, note='re-fit check in V3')
for z, K in [('temperate_humid', 'TH'), ('tropical_humid', 'TR'), ('dryland', 'DRY')]:
    e = f'fits_sm20/{z}'
    v(f'C14{K}_TAU', 'C14TH', e+'/tau_median_exp_mu_yr', 0 if K != 'TH' else 1)
    x = get('C14TH', e+'/exp_mu_95'); add(f'C14{K}_CI', x, f'{m(x[0],0 if K!="TH" else 1)}–{m(x[1],0 if K!="TH" else 1)}', 'C14TH', e+'/exp_mu_95')
    for f in ['n_obs', 'n_studies', 'n_sites']: v(f'C14{K}_{f.upper()}', 'C14TH', e+'/'+f, 0)
v('C14_RATIO_TH', 'C14TH', 'temperate_humid_over_global_exp_mu', 2)
bp = [r for r in get('C14TH', 'counts_MAOC_heavy') if r['climate_zone'] == 'boreal_polar'][0]
add('C14BP_NOBS', bp['n_obs'], str(bp['n_obs']), 'C14TH', 'counts_MAOC_heavy[boreal_polar]/n_obs'); add('C14BP_NSTUD', bp['n_studies'], str(bp['n_studies']), 'C14TH', 'counts_MAOC_heavy[boreal_polar]/n_studies')
# ---- relaxation (V3)
RX = DAT['RX']
for i, a in enumerate(RX):
    if a['set'] != 'noBCC' or a['arrival'] != 'true' or a['ssp'] != 'ssp585' or a['gwl'] not in (1.5, 2.0, 3.0, 4.0): continue
    K = {'MAOC': 'MAOC', 'POC': 'POC', 'POC_sens_light_unspecified': 'POCLU'}[a['pool']]
    T = f"{K}_{str(a['gwl']).replace('.', '')}" + ('' if a['variant'] == 'population' else '_X')
    add(f'ARR_{T}', a['arrival_year_min_max'], f"{int(a['arrival_year_min_max'][0])}–{int(a['arrival_year_min_max'][1])}", 'RX', f'{i}/arrival_year_min_max')
    for f, s, d, sc, ab in [('committed_bootxGCM_95', 'COMM', 1, 1, True), ('realized_to_arrival_bootxGCMxtau_95', 'RARR', 1, 1, True), ('realized_100yr_bootxGCMxtau_95', 'R100', 1, 1, True),
                            ('fraction_realized_at_arrival_bootxGCMxtau_95', 'FARR', 0, 100, False), ('fraction_realized_100yr_bootxGCMxtau_95', 'F100', 0, 100, False)]:
        tri(f'{s}_{T}', 'RX', f'{i}/{f}', d, sc, absmed=ab, note='boot x GCM x tau')
    if a['variant'] == 'population':
        x = a['committed_bootxGCM_95'][1] - a['realized_to_arrival_bootxGCMxtau_95'][1]
        add(f'UNREAL_{T}', None, m(abs(x), 1), 'RX', f'{i}/committed[median] − realized_to_arrival[median]', 'derived difference of medians')
v('RELAX_CONV_RAW', 'RM', 'conv_maxabs_unit_response_dt0.1_vs_0.01', 6); _x = get('RM', 'conv_maxabs_unit_response_dt0.1_vs_0.01'); assert abs(_x) < 1e-4; add('RELAX_CONV', _x, '<10⁻⁴', 'RM', 'conv_maxabs_unit_response_dt0.1_vs_0.01', 'bound asserted in script')
for r_i, r in enumerate(get('Q10', 'rows')):
    if r['gwl'] in (1.5, 2.0, 3.0, 4.0):
        K = f"Q10_{str(r['q10']).replace('.', '')}_{str(r['gwl']).replace('.', '')}"
        # main-operator fractions: use median of boot×GCM×τ (index 1)
        fa = get('Q10', f'rows/{r_i}/fraction_realized_at_arrival_bootxGCMxtau_95')
        f1 = get('Q10', f'rows/{r_i}/fraction_realized_100yr_bootxGCMxtau_95')
        add(K+'_ARR', fa[1], m(100*fa[1], 0), 'Q10', f'rows/{r_i}/fraction_realized_at_arrival_bootxGCMxtau_95[median]', 'main operator; Q10=1 matches FARR')
        add(K+'_100', f1[1], m(100*f1[1], 0), 'Q10', f'rows/{r_i}/fraction_realized_100yr_bootxGCMxtau_95[median]', 'main operator')
        if r['q10'] == 1.0:
            add(f"Q10_ARRYR_{str(r['gwl']).replace('.', '')}", r['arrival_year_median'], m(r['arrival_year_median'], 1), 'Q10', f'rows/{r_i}/arrival_year_median')
# SHAP climate totals and BD correlations
for pool in ['POC', 'MAOC']:
    add(f'SHAP_CLIM_{pool}', get('BDSH', f'pools/{pool}/no_BD_V3_climate_share'), m(100*get('BDSH', f'pools/{pool}/no_BD_V3_climate_share'), 0), 'BDSH', f'pools/{pool}/no_BD_V3_climate_share')
    add(f'V1_SHAP_CLIM_{pool}', get('BDSH', f'pools/{pool}/with_BD_V1_climate_share'), m(100*get('BDSH', f'pools/{pool}/with_BD_V1_climate_share'), 0), 'BDSH', f'pools/{pool}/with_BD_V1_climate_share')
    add(f'V1_SHAP_BD_{pool}', get('BDSH', f'pools/{pool}/with_BD_bulk_density_gravel_share'), m(100*get('BDSH', f'pools/{pool}/with_BD_bulk_density_gravel_share'), 0), 'BDSH', f'pools/{pool}/with_BD_bulk_density_gravel_share')
add('SHAP_MAOC_TEMP_TOT', get('F2','shap_share_MAOC_g_kg')['MAT']+get('F2','shap_share_MAOC_g_kg')['Seasonality / DTR'], m(100*(get('F2','shap_share_MAOC_g_kg')['MAT']+get('F2','shap_share_MAOC_g_kg')['Seasonality / DTR']), 0), 'F2', 'MAT + Seasonality/DTR')
v('BD_CORR_SOC_TRAIN', 'BDSH', 'training/corr_BD_SOC', 2)
v('BD_CORR_MAT_TRAIN', 'BDSH', 'training/corr_BD_MAT', 2)
v('BD_CORR_SOC_GRID', 'BDSH', 'grid_domain/corr_BD_SOC_stock', 2)
v('BD_CORR_MAT_GRID', 'BDSH', 'grid_domain/corr_BD_MAT', 2)
# paired fPOC
for row in get('FPR', 'rows'):
    g = row['gwl']; T = str(g).replace('.', '')
    x = row['paired_dfPOC_stock_boreal_minus_temperate_humid_pp_bootxGCM95']
    add(f'DFPOC_PAIRED_BP_TH_{T}', x[1], m(x[1], 2), 'FPR', f'gwl={g}/paired median')
    add(f'DFPOC_PAIRED_BP_TH_{T}_CI', x, f'{m(x[0],2)} to {m(x[2],2)}', 'FPR', f'gwl={g}/paired 95%')
    add(f'DFPOC_PAIRED_BP_TH_{T}_EX0', row['paired_excludes_zero'], 'yes' if row['paired_excludes_zero'] else 'no', 'FPR', f'gwl={g}/paired_excludes_zero')
# % per °C

# derived punch-list keys
_rel = float(P['RELSOC_SSP585_40']); add('RELSOC_PER_C_40', _rel/4.0, m(_rel/4.0, 1), 'derived', 'RELSOC_SSP585_40 / 4', '% °C−1 of 0–30 cm stock')
_gx = DAT.get('GX')
if _gx and 'by_gwl' in _gx:
    for gwl, block in _gx['by_gwl'].items():
        T = str(float(gwl)).replace('.', '')
        for name, pref in [('xgb','XGB'), ('gam','GAM'), ('gam_noncollinear','GAMNC')]:
            for scope, suf in [('global',''), ('MAT_support','_INS')]:
                k = f'{name}_{scope}_dSOC_Pg'
                if k in block:
                    md = block[k]['median']
                    add(f'GAMJOINT_{pref}_{T}_DSOC{suf}', md, m(md, 1), 'GX', f'by_gwl/{gwl}/{k}/median', 'full-model joint climate; signed')
                    add(f'GAMJOINT_{pref}_{T}_DSOC{suf}_ALLNEG', block[k]['all_neg'], 'yes' if block[k]['all_neg'] else 'no', 'GX', f'by_gwl/{gwl}/{k}/all_neg')
        add(f'GAMJOINT_BOTH_LOSS_{T}', _gx['by_gwl'][gwl]['both_global_SOC_loss'], 'yes' if _gx['by_gwl'][gwl]['both_global_SOC_loss'] else 'no', 'GX', f'by_gwl/{gwl}/both_global_SOC_loss')
        for name, pref in [('xgb','XGB'), ('gam','GAM'), ('gam_noncollinear','GAMNC')]:
            for scope, suf in [('global',''), ('MAT_support','_INS')]:
                k = f'{name}_{scope}_dSOC_Pg'
                if k in _gx['by_gwl'][gwl]:
                    blk = _gx['by_gwl'][gwl][k]
                    add(f'GAMJOINT_{pref}_{T}_NNEG{suf}', blk['n_neg'], str(blk['n_neg']), 'GX', f'by_gwl/{gwl}/{k}/n_neg')
                    add(f'GAMJOINT_{pref}_{T}_N{suf}', blk['n'], str(blk['n']), 'GX', f'by_gwl/{gwl}/{k}/n')

json.dump(P, open(OUT/'placeholders_v3.json', 'w'), ensure_ascii=False, indent=0)
with open(OUT/'number_provenance_v3.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(ROWS[0])); w.writeheader(); w.writerows(ROWS)
print(len(P), 'placeholders')
for k in ['DPOC_SSP585_40', 'DPOC_SSP585_40_CI', 'DMAOC_SSP585_40', 'DMAOC_SSP585_40_CI', 'RELPOC_SSP585_40', 'RELMAOC_SSP585_40', 'SHARE_SSP585_40', 'MSHARE_SSP585_40', 'RATIO_MP_SSP585_40', 'RATIO_MP_IN_SSP585_40', 'RATIO_MP_IN_SSP585_40_CI',
          'FARR_MAOC_40', 'RARR_MAOC_40', 'UNREAL_MAOC_40', 'TAU_MAOC_SM20', 'AOA_IN_PCT', 'AOA4_RATIO', 'AOA4_AREA', 'GAM_NOPP', 'N_FEAT', 'BD_IN_FEATURES', 'DFPOC_STOCK_SSP585_40', 'DFPOC_STOCK_SSP585_40_CI', 'Q10_20_40_ARR', 'V1_DPOC_40', 'V1_DMAOC_40', 'MAOC0_DIFF_V1']:
    print(k, P[k])
