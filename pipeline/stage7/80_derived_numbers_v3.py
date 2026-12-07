"""Stage6 derived metrics from stored member/boot outputs (no re-projection).
Per ssp_GWL and set (15_noBCC main, 16 sensitivity), pooled over boot x GCM (200 paired boots per member):
share of net SOC loss from POC, relative-loss contrast, POC-loss shares in boreal/AOA-outside, fPOC (area & stock) changes,
climate-zone stock-weighted fPOC change."""
import pandas as pd, numpy as np, json
from pathlib import Path
R=Path('/workspace/topic2_POC_MAOC/revision_2026-11-25')
mb=pd.read_csv(R/'summaries_v3/member_budgets.csv')
BG={t:pd.read_parquet(R/f'proj_revision_v3/boot_globals/{t}.parquet').sort_values('boot') for t in mb.tag}
def q(v): v=np.asarray(v,float); v=v[np.isfinite(v)]; return {'p2.5':float(np.percentile(v,2.5)),'median':float(np.median(v)),'p97.5':float(np.percentile(v,97.5)),'mean':float(v.mean()),'frac_negative':float((v<0).mean()),'n':int(len(v))}
ZC=['clim_boreal_polar','clim_dryland','clim_temperate_humid','clim_tropical_humid','lat_boreal_polar','lat_temperate','lat_tropical','AOA_in','AOA_out']
out={'definition':__doc__,'groups':{}}
for (ssp,g),h in mb.groupby(['ssp','gwl']):
    for setn,hh in [('16',h),('15_noBCC',h[h.gcm!='BCC-CSM2-MR'])]:
        D={k:[] for k in ['share','relP','relM','relDiff','dfA','dfS','relfA','relfS']}; Z={z:[] for z in ZC}; ZF={z:[] for z in ZC}
        full={'share':[],'dfA':[],'dfS':[],'relfA':[],'relfS':[]}; nneg={'dfA':0,'dfS':0}
        for t in hh.tag:
            b=BG[t]; dP=b.g_fut_POC_Pg-b.g_base_POC_Pg; dM=b.g_fut_MAOC_Pg-b.g_base_MAOC_Pg
            D['share']+=list(dP/(dP+dM)); rp=100*dP/b.g_base_POC_Pg; rm=100*dM/b.g_base_MAOC_Pg
            D['relP']+=list(rp); D['relM']+=list(rm); D['relDiff']+=list(rp-rm)
            for k,c in [('dfA','fPOC_area'),('dfS','fPOC_stock')]:
                d=b[f'g_fut_{c}']-b[f'g_base_{c}']; D[k]+=list(d); D['rel'+k[1:]]+=list(100*d/b[f'g_base_{c}'])
                nneg[k]+=int(d.mean()<0)
            for z in ZC:
                Z[z]+=list((b[f'{z}_fut_POC_Pg']-b[f'{z}_base_POC_Pg'])/dP)
                f0=b[f'{z}_base_POC_Pg']/(b[f'{z}_base_POC_Pg']+b[f'{z}_base_MAOC_Pg']); f1=b[f'{z}_fut_POC_Pg']/(b[f'{z}_fut_POC_Pg']+b[f'{z}_fut_MAOC_Pg'])
                ZF[z]+=list(f1-f0)
            r=mb[mb.tag==t].iloc[0]
            full['share'].append(r.dPOC_Pg/(r.dPOC_Pg+r.dMAOC_Pg))
            for k,c in [('dfA','fPOC_area'),('dfS','fPOC_stock')]:
                full[k].append(r[f'x_g_fut_{c}']-r[f'x_g_base_{c}']); full['rel'+k[1:]].append(100*(r[f'x_g_fut_{c}']-r[f'x_g_base_{c}'])/r[f'x_g_base_{c}'])
        G={'n_gcm':len(hh),'share_of_net_SOC_loss_from_POC':q(D['share']),'share_full_GCM_median':float(np.median(full['share'])),
           'rel_POC_pct':q(D['relP']),'rel_MAOC_pct':q(D['relM']),'rel_POC_minus_rel_MAOC_pp':q(D['relDiff'])}
        for k,c in [('dfA','fPOC_area'),('dfS','fPOC_stock')]:
            G[f'd_{c}']=q(D[k]); G[f'rel_d_{c}_pct']=q(D['rel'+k[1:]]); G[f'd_{c}_full_GCMmean']=float(np.mean(full[k]))
            G[f'rel_d_{c}_full_GCMmean_pct']=float(np.mean(full['rel'+k[1:]])); G[f'n_gcm_bootmean_d_{c}_negative']=nneg[k]
            G[f'd_{c}_GCM95']=[float(np.percentile(full[k],2.5)),float(np.percentile(full[k],97.5))]
        G['POC_loss_share_by_subset']={z:q(Z[z]) for z in ZC}; G['d_fPOC_stock_by_subset']={z:q(ZF[z]) for z in ZC}
        out['groups'][f'{ssp}_{g}|{setn}']=G
(R/'summaries_v3/stage7_derived.json').write_text(json.dumps(out,indent=1))
for k in ['ssp585_2.0|15_noBCC','ssp585_4.0|15_noBCC']:
    G=out['groups'][k]; print(k,'share',{x:round(v,3) for x,v in G['share_of_net_SOC_loss_from_POC'].items()},'full',round(G['share_full_GCM_median'],3))
    print(' relDiff',G['rel_POC_minus_rel_MAOC_pp']); print(' dfA',G['d_fPOC_area'],G['rel_d_fPOC_area_pct']); print(' dfS',G['d_fPOC_stock'],G['rel_d_fPOC_stock_pct'])
    print(' boreal clim',G['POC_loss_share_by_subset']['clim_boreal_polar'],'\n AOA_out',G['POC_loss_share_by_subset']['AOA_out'])
