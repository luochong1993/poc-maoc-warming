"""Extra manuscript metrics from stored V3 boot_globals (no re-projection, no BD in concentration models).
Pooled bootstrap x GCM (200 paired boots per member), SSP5-8.5 and SSP2-4.5, 15 GCMs (BCC-CSM2-MR excluded).
Outputs derived/ms_extra_numbers.json. Every value is a pooled boot x GCM quantile unless named *_full_base_share (baseline full-model ratio)."""
import json, numpy as np, pandas as pd
from pathlib import Path
R = Path('/workspace/topic2_POC_MAOC/revision_2026-11-25')
mb = pd.read_csv(R/'summaries_v3/member_budgets_v2.csv')
SUB = ['AOA_in','AOA_out','clim_boreal_polar','clim_dryland','clim_temperate_humid','clim_tropical_humid',
       'lc_Forest','lc_Shrubland','lc_Grassland','lc_Cropland','lc_Tundra']
def q(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return {'p2.5': float(np.percentile(v, 2.5)), 'median': float(np.median(v)), 'p97.5': float(np.percentile(v, 97.5)),
            'frac_negative': float((v < 0).mean()), 'frac_gt_1': float((v > 1).mean()), 'n': int(len(v))}
out = {'definition': __doc__, 'groups': {}}
for ssp in ['ssp585', 'ssp245']:
    for g in [1.5, 2.0, 3.0, 4.0]:
        h = mb[(mb.ssp == ssp) & (mb.gwl == g) & (mb.gcm != 'BCC-CSM2-MR')]
        if not len(h): continue
        acc = {k: [] for k in ['ratio_MAOC_to_POC_loss', 'MAOC_share_of_net_loss', 'dSOC_Pg', 'rel_SOC_pct']}
        for s in SUB:
            acc[f'{s}|MAOC_loss_share'] = []; acc[f'{s}|POC_loss_share'] = []; acc[f'{s}|POC_share_within'] = []
            acc[f'{s}|ratio_MAOC_to_POC_loss'] = []
        for t in h.tag:
            b = pd.read_parquet(R/f'proj_revision_v3/boot_globals/{t}.parquet').sort_values('boot')
            dP = b.g_fut_POC_Pg - b.g_base_POC_Pg; dM = b.g_fut_MAOC_Pg - b.g_base_MAOC_Pg
            acc['ratio_MAOC_to_POC_loss'] += list(dM/dP); acc['MAOC_share_of_net_loss'] += list(dM/(dP+dM))
            acc['dSOC_Pg'] += list(dP+dM); acc['rel_SOC_pct'] += list(100*(dP+dM)/(b.g_base_POC_Pg+b.g_base_MAOC_Pg))
            for s in SUB:
                sP = b[f'{s}_fut_POC_Pg'] - b[f'{s}_base_POC_Pg']; sM = b[f'{s}_fut_MAOC_Pg'] - b[f'{s}_base_MAOC_Pg']
                acc[f'{s}|MAOC_loss_share'] += list(sM/dM); acc[f'{s}|POC_loss_share'] += list(sP/dP)
                acc[f'{s}|POC_share_within'] += list(sP/(sP+sM)); acc[f'{s}|ratio_MAOC_to_POC_loss'] += list(sM/sP)
        G = {'n_gcm': int(len(h)), 'n_draws': int(len(acc['dSOC_Pg']))}
        G.update({k: q(v) for k, v in acc.items()})
        out['groups'][f'{ssp}_{g}|15_noBCC'] = G
# baseline (full model) stock shares by subset: ratio of full-model baselines, not a projection statistic
B = json.loads((R/'summaries_v3/bcc_15v16_aggregate.json').read_text())['groups']['ssp585_4.0|15_noBCC']
out['baseline_full_share'] = {s: {p: B[f'{s}|{p}']['base_full']/B[f'g|{p}']['base_full'] for p in ['POC','MAOC']} for s in SUB}
(R/'manuscript_v3/derived/ms_extra_numbers.json').write_text(json.dumps(out, indent=1))
G4 = out['groups']['ssp585_4.0|15_noBCC']
for k in ['ratio_MAOC_to_POC_loss','MAOC_share_of_net_loss','dSOC_Pg','rel_SOC_pct','AOA_in|POC_share_within','AOA_out|POC_share_within',
          'clim_boreal_polar|POC_loss_share','clim_boreal_polar|MAOC_loss_share','clim_temperate_humid|MAOC_loss_share','clim_dryland|MAOC_loss_share','lc_Cropland|MAOC_loss_share','AOA_out|POC_loss_share','AOA_in|ratio_MAOC_to_POC_loss']:
    print(k, {a: round(b, 3) for a, b in G4[k].items()})
print(out['baseline_full_share'])
