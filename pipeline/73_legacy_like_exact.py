"""Stage5-A aggregation: exact legacy_like sensitivity domain = strict_water (= legacy_like ∩ domain_main, from 63)
+ 1,254-cell increment outside domain_main (from 67; same full/boot models, same members, same boot index).
Full model: x_strict_water_* (member_budgets_v2.csv) + increment boot=-1. Boot b: boot_globals strict_water_* + increment boot=b."""
import pandas as pd, numpy as np, json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
mb=pd.read_csv(R/'summaries/member_budgets_v2.csv')
def st(v): v=np.asarray(v,float); return {'mean':float(v.mean()),'median':float(np.median(v)),'p2.5':float(np.percentile(v,2.5)),'p97.5':float(np.percentile(v,97.5))}
out={'definition':__doc__,'units':'PgC, 0-30 cm; rel = % of baseline','groups':{}}
recs=[]
for t,r in mb.set_index('tag').iterrows():
    inc=pd.read_parquet(R/f'proj_revision/legacy_increment/boot/{t}.parquet').set_index('boot')
    bg=pd.read_parquet(R/f'proj_revision/boot_globals/{t}.parquet').set_index('boot')
    rec={'tag':t,'ssp':r.ssp,'gwl':r.gwl,'gcm':r.gcm}
    for p in ['POC','MAOC']:
        fb=r[f'x_strict_water_base_{p}_Pg']+inc.loc[-1,f'base_{p}_Pg']; ff=r[f'x_strict_water_fut_{p}_Pg']+inc.loc[-1,f'fut_{p}_Pg']
        bb=bg[f'strict_water_base_{p}_Pg']+inc.loc[bg.index,f'base_{p}_Pg']; bf=bg[f'strict_water_fut_{p}_Pg']+inc.loc[bg.index,f'fut_{p}_Pg']
        rec.update({f'base_{p}':fb,f'd{p}':ff-fb,f'rel_{p}':100*(ff-fb)/fb,f'boot_d{p}':(bf-bb).to_numpy(),f'boot_rel_{p}':(100*(bf-bb)/bb).to_numpy(),
                    f'inc_d{p}':inc.loc[-1,f'fut_{p}_Pg']-inc.loc[-1,f'base_{p}_Pg']})
    recs.append(rec)
df=pd.DataFrame(recs)
for (ssp,g),h in df.groupby(['ssp','gwl']):
    for nob in [False,True]:
        hh=h[h.gcm!='BCC-CSM2-MR'] if nob else h
        k=f"{ssp}_{g}"+("_noBCC" if nob else ""); o={'n_gcm':len(hh)}
        for p in ['POC','MAOC']:
            o[p]={'base_Pg_full':float(hh[f'base_{p}'].iloc[0]),'d_full_GCMmean':float(hh[f'd{p}'].mean()),
                  'd_GCM95':[float(np.percentile(hh[f'd{p}'],2.5)),float(np.percentile(hh[f'd{p}'],97.5))],
                  'rel_full_GCMmean_pct':float(hh[f'rel_{p}'].mean()),
                  'd_bootxGCM':st(np.concatenate(hh[f'boot_d{p}'].to_list())),
                  'rel_bootxGCM_pct':st(np.concatenate(hh[f'boot_rel_{p}'].to_list())),
                  'n_gcm_bootmean_negative':int(sum(np.mean(v)<0 for v in hh[f'boot_d{p}'])),
                  'increment_1254cells_d_full_GCMmean':float(hh[f'inc_d{p}'].mean())}
        out['groups'][k]=o
(R/'summaries/legacy_like_exact.json').write_text(json.dumps(out,indent=1))
for k in ['ssp585_4.0','ssp585_2.0','ssp245_2.0']:
    o=out['groups'][k]; print(k,{p:(round(o[p]['base_Pg_full'],2),round(o[p]['d_full_GCMmean'],2),round(o[p]['rel_full_GCMmean_pct'],2),[round(x,2) for x in (o[p]['d_bootxGCM']['p2.5'],o[p]['d_bootxGCM']['p97.5'])]) for p in ['POC','MAOC']})
