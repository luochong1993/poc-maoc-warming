"""Stage5-D: fix d_* name collision (lat boreal_polar vs climate boreal_polar) in member_budgets.csv
by re-aggregating stored full-model cell deltas (proj_revision/members/{tag}_cell_delta.parquet).
Output: summaries/member_budgets_v2.csv (ambiguous d_boreal_polar_* dropped; dlat_*/dclim_* added),
validation/zone_fix_checks.json (closure vs dPOC_Pg/dMAOC_Pg and vs x_lat_/x_clim_ fut-base)."""
import pandas as pd, numpy as np, json
from pathlib import Path
R=Path('/workspace/topic2_POC_MAOC/revision_2026-11-25')
b=pd.read_csv(R/'summaries_v3/member_budgets.csv')
m=pd.read_parquet(R/'covariates/domain_mask_0p5.parquet')
m=m[m.domain_main][['grid_idx_0p5','area_km2','veg_frac','zone_lat','zone_climate']]
rows=[];chk=[]
for t in b.tag:
    c=pd.read_parquet(R/f'proj_revision_v3/members/{t}_cell_delta.parquet').merge(m,on='grid_idx_0p5',how='left')
    c=c[c.valid]
    r={'tag':t}
    for kind,col in [('lat','zone_lat'),('clim','zone_climate')]:
        for z,g in c.groupby(col):
            k=f'd{kind}_{z}'
            r[k+'_n']=len(g); r[k+'_area_Mkm2']=g.area_km2.sum()/1e6; r[k+'_veg_Mkm2']=(g.area_km2*g.veg_frac).sum()/1e6
            for p in ['POC','MAOC']: r[k+f'_{p}_Pg']=(g[f'd{p}_kgm2']*g.area_km2).sum()*1e-6
    tot={p:(c[f'd{p}_kgm2']*c.area_km2).sum()*1e-6 for p in ['POC','MAOC']}
    br=b[b.tag==t].iloc[0]; e={'tag':t}
    for p in ['POC','MAOC']:
        e[f'global_{p}_absdiff']=abs(tot[p]-br[f'd{p}_Pg'])
        for kind in ['lat','clim']:
            zs=[x for x in r if x.startswith(f'd{kind}_') and x.endswith(f'_{p}_Pg')]
            e[f'{kind}_sum_{p}_absdiff']=abs(sum(r[x] for x in zs)-br[f'd{p}_Pg'])
            e[f'{kind}_vs_x_{p}_maxabsdiff']=max(abs(r[x]-(br[x.replace(f'd{kind}_',f'x_{kind}_').replace(f'_{p}_Pg',f'_fut_{p}_Pg')]-br[x.replace(f'd{kind}_',f'x_{kind}_').replace(f'_{p}_Pg',f'_base_{p}_Pg')])) for x in zs)
    rows.append(r); chk.append(e)
z=pd.DataFrame(rows)
amb=[c for c in b.columns if c.startswith('d_') and not c.startswith('d_AOA')]
v2=b.drop(columns=amb).merge(z,on='tag')
v2.to_csv(R/'summaries_v3/member_budgets_v2.csv',index=False)
ck=pd.DataFrame(chk)
out={'dropped_ambiguous_columns':amb,'n_members':len(v2),'max_abs_diff_Pg':ck.drop(columns='tag').max().to_dict()}
(R/'validation_v3/zone_fix_checks.json').write_text(json.dumps(out,indent=1))
print(json.dumps(out['max_abs_diff_Pg'],indent=1))
