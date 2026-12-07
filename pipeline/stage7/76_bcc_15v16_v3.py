"""Stage5-B: 15-model (noBCC) vs 16-model aggregation of stored member results (no re-projection).
Sources: summaries/member_budgets_v2.csv (full model x_* columns), proj_revision/boot_globals/{tag}.parquet (200 paired boots),
legacy_like from summaries/legacy_like_exact.json (boot_globals legacy_like_* columns are NOT used: they equal strict_water).
Per ssp_GWL and set: full-model GCM mean, GCM 95% (2.5-97.5 pct of member full values), pooled boot x GCM 95%,
number of GCMs whose boot-mean change is negative."""
import pandas as pd, numpy as np, json
from pathlib import Path
R=Path('/workspace/topic2_POC_MAOC/revision_2026-11-25')
mb=pd.read_csv(R/'summaries_v3/member_budgets_v2.csv')
SUB=['g','AOA_in','AOA_out','clim_boreal_polar','clim_dryland','clim_temperate_humid','clim_tropical_humid',
     'lat_boreal_polar','lat_temperate','lat_tropical','lc_Forest','lc_Shrubland','lc_Grassland','lc_Cropland','lc_Tundra','strict_water']
BG={t:pd.read_parquet(R/f'proj_revision_v3/boot_globals/{t}.parquet') for t in mb.tag}
def q(v): v=np.asarray(v,float); return [float(np.percentile(v,2.5)),float(np.median(v)),float(np.percentile(v,97.5))]
out={'definition':__doc__,'groups':{}}
for (ssp,g),h in mb.groupby(['ssp','gwl']):
    for setn,hh in [('16',h),('15_noBCC',h[h.gcm!='BCC-CSM2-MR'])]:
        G={'n_gcm':len(hh)}
        for s in SUB:
            for p in ['POC','MAOC']:
                fb=hh[f'x_{s}_base_{p}_Pg']; ff=hh[f'x_{s}_fut_{p}_Pg']; d=ff-fb
                bd=[(BG[t][f'{s}_fut_{p}_Pg']-BG[t][f'{s}_base_{p}_Pg']).to_numpy() for t in hh.tag]
                br=[100*(BG[t][f'{s}_fut_{p}_Pg']-BG[t][f'{s}_base_{p}_Pg']).to_numpy()/BG[t][f'{s}_base_{p}_Pg'].to_numpy() for t in hh.tag]
                G[f'{s}|{p}']={'base_full':float(fb.iloc[0]),'d_GCMmean':float(d.mean()),'rel_GCMmean_pct':float((100*d/fb).mean()),
                    'd_GCM95':[float(np.percentile(d,2.5)),float(np.percentile(d,97.5))],'d_bootxGCM95':q(np.concatenate(bd)),
                    'rel_bootxGCM95_pct':q(np.concatenate(br)),'n_gcm_bootmean_neg':int(sum(np.mean(x)<0 for x in bd))}
        for fk in ['fPOC_area','fPOC_stock']:
            d=hh[f'x_g_fut_{fk}']-hh[f'x_g_base_{fk}']; bd=[(BG[t][f'g_fut_{fk}']-BG[t][f'g_base_{fk}']).to_numpy() for t in hh.tag]
            G[f'g|d{fk}']={'base_full':float(hh[f'x_g_base_{fk}'].iloc[0]),'d_GCMmean':float(d.mean()),'rel_GCMmean_pct':float((100*d/hh[f'x_g_base_{fk}']).mean()),
                'd_GCM95':[float(np.percentile(d,2.5)),float(np.percentile(d,97.5))],'d_bootxGCM95':q(np.concatenate(bd)),'n_gcm_bootmean_neg':int(sum(np.mean(x)<0 for x in bd))}
        out['groups'][f'{ssp}_{g}|{setn}']=G
(R/'summaries_v3/bcc_15v16_aggregate.json').write_text(json.dumps(out,indent=1))
for k in ['ssp585_4.0|16','ssp585_4.0|15_noBCC','ssp245_2.0|16','ssp245_2.0|15_noBCC']:
    G=out['groups'][k]; print(k,G['n_gcm'],{x:(round(G[x]['d_GCMmean'],2),[round(v,2) for v in G[x]['d_bootxGCM95'][::2]]) for x in ['g|POC','g|MAOC']})
