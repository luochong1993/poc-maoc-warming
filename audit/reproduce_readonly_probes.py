#!/usr/bin/env python3
"""Small read-only audit probes. No model fitting, network, writes outside revision.
Run with /workspace/gis-venv/bin/python; writes *_reproduced.json only.
"""
from pathlib import Path
import json,hashlib
import pandas as pd
import numpy as np
P=Path('/workspace/topic2_POC_MAOC');R=P/'revision_2026-11-25';A=R/'audit';T=Path('/workspace/topic1_TC/data');M=Path('/workspace/wosis_ideas/poc_maoc_merge')
def dump(n,v): (A/n).write_text(json.dumps(v,indent=2,ensure_ascii=False,default=str))
s=pd.read_csv(P/'data/sun_mineral_analysis.csv')
out={'sun_rows':len(s),'sun_sites':s.site_id.nunique(),'depth_support':{},'missing':{c:int(s[c].isna().sum()) for c in ['pH','NPP','npp','clim_PET','Calyactivity1','depth_top','depth_bot']}}
for a,b in [(0,5),(5,15),(15,30)]:
 d=s[s.depth_mid.between(a,b,inclusive='left')];out['depth_support'][f'{a}-{b}']={'rows':len(d),'sites':d.site_id.nunique()}
B=pd.read_parquet(T/'interim/grid_baseline.parquet');W=pd.read_csv(T/'interim/v2/gwl_windows_v2.csv');qc=[]
for r in W.itertuples():
 d=pd.read_parquet(T/f'interim/v2/clim_gwl{r.gwl}_{r.gcm}_{r.ssp}.parquet');ok=np.isfinite(B.MAP)&np.isfinite(d.MAP)&(B.MAP>0);a=B.area_km2.to_numpy()[ok]
 qc.append({'gcm':r.gcm,'ssp':r.ssp,'gwl':r.gwl,'ratio_of_area_weighted_mean_MAP_pct':float((np.average(d.MAP.to_numpy()[ok],weights=a)/np.average(B.MAP.to_numpy()[ok],weights=a)-1)*100)})
out['climate_qc']=qc
x=pd.read_excel(M/'sun2026_data.xlsx',sheet_name=None);p=x['POC'];m=x['MAOC'];soc=x['SOC'];asg=np.load(M/'sun_maoc_assign.npy');valid=asg>=0;ai=np.clip(asg,0,None)
out['alignment']={'assigned':int(valid.sum()),'unique_assigned':int(np.unique(asg[valid]).size),'method_equal':float((p.method.to_numpy()[valid]==m.method.to_numpy()[ai[valid]]).mean()),'tolerance_sensitivity':{}}
for tol in [1e-6,.001,.01,.05]:
 counts=[]
 for j in range(len(p)):
  want=soc.SOC.iloc[j]*soc['C recovery'].iloc[j]-p.POC.iloc[j];ok=np.ones(len(m),bool)
  for c in ['DEPTHtop','DEPTHbotton','Thickness','Cβ']:ok&=np.isclose(m[c],p[c].iloc[j],rtol=1e-5,atol=1e-5)
  ok&=(m.method==p.method.iloc[j]).to_numpy();ok&=(np.abs(m.MAOC-want)/max(abs(want),1e-9)<=tol).to_numpy();counts.append(ok.sum())
 c=np.array(counts);out['alignment']['tolerance_sensitivity'][str(tol)]={'none':int((c==0).sum()),'unique':int((c==1).sum()),'multiple':int((c>1).sum())}
f=next((R/'sources/israd_probe').glob('ISRaD_data_flat_fraction*'));d=pd.read_csv(f,low_memory=False).copy()
lat=d.pro_lat.fillna(d.site_lat);lon=d.pro_long.fillna(d.site_long);rr=np.floor((90-lat)/.5);cc=np.floor((lon+180)/.5);ok=rr.between(0,299)&cc.between(0,719);ii=(rr*720+cc).fillna(0).astype(int).clip(0,len(B)-1);mat=B.MAT.to_numpy()[ii];wet=B.AI.to_numpy()[ii];zone=np.full(len(d),'temperate_humid',object);zone[wet<.65]='dryland';zone[(mat>=20)&(wet>=.65)]='tropical_humid';zone[mat<0]='boreal_polar';zone[~ok|~np.isfinite(mat)|~np.isfinite(wet)]='unknown'
d['zone']=zone;d['year']=d.frc_obs_date_y.fillna(d.lyr_obs_date_y);d['pool']=d.frc_property.map({'free light':'fPOC_proxy','occluded light':'oPOC_proxy','heavy':'MAOC_proxy'})
org=d.lyr_hzn.fillna('').str.upper().str.match(r'^[OH]')|d.pro_soil_taxon.fillna('').str.contains('Histosol',case=False)|d.lyr_c_org.gt(12)
keep=(d.frc_scheme=='density')&d.pool.notna()&d.frc_14c.notna()&d.year.notna()&d.lyr_top.ge(0)&d.lyr_bot.le(30)&d.lyr_bot.gt(d.lyr_top)&ok&~org
z=d[keep].copy();z['profile']=z[['entry_name','site_name','pro_name']].fillna('').agg('|'.join,axis=1);z['layer']=z[['entry_name','site_name','pro_name','lyr_name']].fillna('').agg('|'.join,axis=1)
def paired(g):
 vals=g.agg(set);return {'anyPOC_and_MAOC':int(vals.map(lambda v:'MAOC_proxy' in v and bool({'fPOC_proxy','oPOC_proxy'}&v)).sum()),'all3':int(vals.map(lambda v:len(v)==3).sum())}
counts=z.groupby(['zone','pool']).agg(rows=('frc_name','size'),profiles=('profile','nunique'),studies=('entry_name','nunique')).reset_index()
out['israd']={'status':'UNVALIDATED eligibility; NOT fitted tau','rows_total':len(d),'candidate_rows':len(z),'profiles':z.profile.nunique(),'studies':z.entry_name.nunique(),'zone_pool':counts.to_dict('records'),'pairing_by_layer_name_only_upper_bound':paired(z.groupby('layer').pool),'pairing_by_layer_and_sample_year_still_requires_sequence_validation':paired(z.groupby(['layer','year']).pool),'years':[float(z.year.min()),float(z.year.max())]}
dump('probe_results_reproduced.json',out)
# Original files must remain bit-identical.
manifest=json.loads((A/'baseline_manifest.json').read_text());changed=[];missing=[]
for r in manifest:
 q=P/r['path']
 if not q.exists():missing.append(r['path'])
 elif hashlib.sha256(q.read_bytes()).hexdigest()!=r['sha256']:changed.append(r['path'])
original={r['path'] for r in manifest};extra=[str(q.relative_to(P)) for q in P.rglob('*') if q.is_file() and R not in q.parents and str(q.relative_to(P)) not in original]
check={'original_files_checked':len(manifest),'changed':changed,'missing':missing,'new_outside_revision':extra,'pass':not changed and not missing and not extra};dump('legacy_integrity_check.json',check)
print('Audit reproduced. Legacy integrity:',check)
print('ISRaD layer+year provisional pairing:',out['israd']['pairing_by_layer_and_sample_year_still_requires_sequence_validation'])
