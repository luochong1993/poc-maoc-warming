"""Stage5-C aggregation: HM/LM x zone x land-cover strata. p_HM (Ito & Wagai 2017 topsoil) is a fixed baseline
stratifier, not a model feature. capacity = beta*CS (Georgiou 2022), fixed in time (texture fixed);
deficit = capacity - MAOC; d_deficit = -d_MAOC (identity, checked numerically); saturation = MAOC/capacity.
beta 90% CI (Georgiou 2022) used as capacity sensitivity on full-model saturation.
Intervals: GCM 95% of full-model member values; pooled boot x GCM 95% (200 paired boots per member)."""
import pandas as pd, numpy as np, json, glob
from pathlib import Path
R=Path('/workspace/topic2_POC_MAOC/revision_2026-11-25'); S=R/'proj_revision_v3/strata'
cap=pd.read_csv(S/'strata_definition_and_capacity.csv').set_index('stratum')
mb=pd.read_csv(R/'summaries_v3/member_budgets_v2.csv').set_index('tag')
files=sorted(glob.glob(str(S/'ssp*.parquet'))); tags=[Path(f).stem for f in files]
def q(v): v=np.asarray(v,float); v=v[np.isfinite(v)]; return [float(np.percentile(v,2.5)),float(np.median(v)),float(np.percentile(v,97.5))] if len(v) else None
recs=[]; maxid=0.0
for f,t in zip(files,tags):
    d=pd.read_parquet(f); d['dMAOC']=d.fut_MAOC_Pg-d.base_MAOC_Pg; d['dPOC']=d.fut_POC_Pg-d.base_POC_Pg
    c=cap.loc[d.stratum,'cap_Pg'].to_numpy()
    d['ddef']=(c-d.fut_MAOC_Pg)-(c-d.base_MAOC_Pg); maxid=max(maxid,float(np.abs(d.ddef+d.dMAOC).max()))
    d['tag']=t; recs.append(d)
D=pd.concat(recs); D['ssp']=D.tag.map(mb.ssp); D['gwl']=D.tag.map(mb.gwl); D['gcm']=D.tag.map(mb.gcm)
out={'definition':__doc__,'n_members_available':len(tags),'identity_check_max_abs(d_deficit+d_MAOC)_Pg':maxid,'groups':{}}
for (ssp,g),h in D.groupby(['ssp','gwl']):
    for nob in [False,True]:
        hh=h[h.gcm!='BCC-CSM2-MR'] if nob else h
        key=f"{ssp}_{g}"+("_noBCC" if nob else ""); G={}
        for st,x in hh.groupby('stratum'):
            fu=x[x.boot=='full']; bo=x[x.boot!='full']
            cp=cap.loc[st]; ok=cp.cap_Pg>0
            o={'area_Mkm2':float(cp.area_Mkm2_fracweighted),'capacity_Pg':float(cp.cap_Pg),'capacity_beta90_Pg':[float(cp.cap_Pg_beta_lo90),float(cp.cap_Pg_beta_hi90)],
               'n_gcm':int(fu.tag.nunique()),'base_MAOC_Pg_full':float(fu.base_MAOC_Pg.iloc[0]),'base_POC_Pg_full':float(fu.base_POC_Pg.iloc[0]),
               'dMAOC_full_GCMmean':float(fu.dMAOC.mean()),'dMAOC_GCM95':[float(np.percentile(fu.dMAOC,2.5)),float(np.percentile(fu.dMAOC,97.5))],
               'dMAOC_bootxGCM_95':q(bo.dMAOC),'rel_dMAOC_pct_bootxGCM_95':q(100*bo.dMAOC/bo.base_MAOC_Pg),
               'n_gcm_bootmean_dMAOC_negative':int((bo.groupby('tag').dMAOC.mean()<0).sum()),
               'dPOC_full_GCMmean':float(fu.dPOC.mean()),'dPOC_bootxGCM_95':q(bo.dPOC),
               'd_deficit_full_GCMmean':float(fu.ddef.mean()),'d_deficit_bootxGCM_95':q(bo.ddef)}
            if ok:
                o['deficit_base_Pg_full']=float(cp.cap_Pg-fu.base_MAOC_Pg.iloc[0])
                o['saturation_base_full']=float(fu.base_MAOC_Pg.iloc[0]/cp.cap_Pg)
                o['saturation_fut_full_GCMmean']=float((fu.fut_MAOC_Pg/cp.cap_Pg).mean())
                o['d_saturation_bootxGCM_95']=q((bo.fut_MAOC_Pg-bo.base_MAOC_Pg)/cp.cap_Pg)
                o['saturation_base_beta90_range']=[float(fu.base_MAOC_Pg.iloc[0]/cp.cap_Pg_beta_hi90),float(fu.base_MAOC_Pg.iloc[0]/cp.cap_Pg_beta_lo90)]
                o['saturation_base_bootxGCM_95']=q(bo.base_MAOC_Pg/cp.cap_Pg)
            G[st]=o
        out['groups'][key]=G
(R/'summaries_v3/strata_hm_lm_landuse.json').write_text(json.dumps(out,indent=1))
print('members',len(tags),'identity',maxid)
for k in ['ssp585_2.0','ssp585_4.0']:
    if k not in out['groups']: continue
    for st in ['HM|clim_temperate_humid|Cropland','LM|clim_temperate_humid|Cropland','HM|lat_temperate|Cropland','LM|lat_temperate|Cropland','HM|all|allveg','LM|all|allveg']:
        o=out['groups'][k][st]; print(k,st,'n',o['n_gcm'],'area',round(o['area_Mkm2'],2),'dMAOC',round(o['dMAOC_full_GCMmean'],3),[round(x,3) for x in o['dMAOC_bootxGCM_95']],'sat0',round(o.get('saturation_base_full',np.nan),3),'dsat',[round(x,4) for x in o.get('d_saturation_bootxGCM_95') or []],'neg',o['n_gcm_bootmean_dMAOC_negative'])
