"""Stage6: cell maps of full-model member deltas, 15-model main set (BCC excluded) and 16-model set.
mean dPOC/dMAOC (kg C m-2), fraction of GCMs agreeing with the sign of the mean, and dfPOC (cell) mean."""
import pandas as pd, numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[2]
mb=pd.read_csv(R/'summaries/member_budgets_v2.csv'); base=pd.read_parquet(R/'proj_revision/baseline_cells_full_model.parquet')
O=R/'proj_revision/maps'; O.mkdir(exist_ok=True)
P0=base.POC_kgm2_0_30.to_numpy(); M0=base.MAOC_kgm2_0_30.to_numpy(); f0=P0/(P0+M0)
for (ssp,g),h in mb.groupby(['ssp','gwl']):
    for setn,hh in [('15',h[h.gcm!='BCC-CSM2-MR']),('16',h)]:
        dP=[];dM=[]
        for t in hh.tag:
            c=pd.read_parquet(R/f'proj_revision/members/{t}_cell_delta.parquet').set_index('grid_idx_0p5').loc[base.grid_idx_0p5]
            dP.append(np.where(c.valid,c.dPOC_kgm2,np.nan)); dM.append(np.where(c.valid,c.dMAOC_kgm2,np.nan))
        dP=np.array(dP); dM=np.array(dM); mP=np.nanmean(dP,0); mM=np.nanmean(dM,0)
        df=(P0+dP)/(P0+dP+M0+dM)-f0
        out=pd.DataFrame({'grid_idx_0p5':base.grid_idx_0p5,'dPOC_mean':mP,'dMAOC_mean':mM,
            'agree_POC':np.nanmean(np.sign(dP)==np.sign(mP)[None],0),'agree_MAOC':np.nanmean(np.sign(dM)==np.sign(mM)[None],0),
            'dfPOC_mean':np.nanmean(df,0),'agree_dfPOC':np.nanmean(np.sign(df)==np.sign(np.nanmean(df,0))[None],0),'n_gcm':len(hh)})
        out.to_parquet(O/f'map_{ssp}_{g}_{setn}.parquet',index=False); print(ssp,g,setn,len(hh),flush=True)
