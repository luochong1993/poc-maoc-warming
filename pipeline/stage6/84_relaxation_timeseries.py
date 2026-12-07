"""Stage6: yearly conditional relaxation trajectories for Fig.4, same model/pairing as pipeline/72_relaxation.py
(population tau distribution from 71 hyper-draws, sm=20 permil; boot b <-> draw b; S* piecewise-linear from 1985
through member GWL nodes at true window centres, held after arrival). x-axis = years relative to arrival.
Main set: 15 GCMs (BCC excluded); SSP5-8.5."""
import numpy as np, pandas as pd, json
from pathlib import Path
R=Path(__file__).resolve().parents[2]
mb=pd.read_csv(R/'summaries/member_budgets_v2.csv'); hd=pd.read_parquet(R/'proj_revision/c14/tau_hyper_draws_sm20.parquet')
TG=np.exp(np.linspace(np.log(1.0),np.log(1e5),241)); LT=np.log(TG); DT=0.1; Y0=1985.0
REL=np.arange(-60,101,1)
def basis(ny,tev):
    xs=np.r_[Y0,ny]; ts=np.arange(Y0,max(tev)+DT/2,DT); a=np.exp(-DT/TG); out=np.zeros((len(ny),len(TG),len(tev))); idx={round(t,1):q for q,t in enumerate(tev)}
    for j in range(len(ny)):
        v=np.zeros(len(xs)); v[j+1]=1; S=np.zeros(len(TG))
        for t in ts[:-1]:
            s=np.interp(t+DT/2,xs,v); S=s+(S-s)*a; k=round(t+DT,1)
            if k in idx: out[j,:,idx[k]]=S
    return out
def W(mu,sd): w=np.exp(-0.5*((LT[None]-mu[:,None])/sd[:,None])**2); return w/w.sum(1,keepdims=True)
POOLS={'MAOC':'MAOC_heavy','POC':'POC_free_plus_occluded_Cweighted','POC_sens_light_unspecified':'POC_light_unspecified'}
res=[]
h5=mb[(mb.ssp=='ssp585')&(mb.gcm!='BCC-CSM2-MR')]
for gl in [1.5,2.0,3.0,4.0]:
    acc={p:[] for p in POOLS}; com={p:[] for p in POOLS}
    for gcm,g in h5.groupby('gcm'):
        g=g.sort_values('gwl')
        if gl not in g.gwl.values: continue
        k=list(g.gwl).index(gl); ny=g.centre_true.tolist()[:k+1]; tags=g.tag.tolist()[:k+1]; ta=ny[-1]
        tev=[float(ta+r) for r in REL if ta+r>=Y0]; rel_ok=[r for r in REL if ta+r>=Y0]
        br=basis(ny,tev)
        for pk,pool in POOLS.items():
            pp='MAOC' if pk=='MAOC' else 'POC'; H=hd[hd.pool==pool].sort_values('draw').iloc[:200]
            Ww=W(H.mu.to_numpy(),np.sqrt(H.sigma_within.to_numpy()**2+H.sigma_between.to_numpy()**2))
            B=np.stack([(lambda b:(b[f'g_fut_{pp}_Pg']-b[f'g_base_{pp}_Pg']).to_numpy())(pd.read_parquet(R/f'proj_revision/boot_globals/{t}.parquet').sort_values('boot')) for t in tags])
            resp=np.einsum('dt,ntq->dnq',Ww,br)                 # 200 x nb x nt
            traj=np.einsum('bn,bnq->bq',B.T,resp)               # 200 x nt
            full=np.full((200,len(REL)),np.nan); full[:,[list(REL).index(r) for r in rel_ok]]=traj
            acc[pk].append(full); com[pk].append(B[-1])
    for pk in POOLS:
        A=np.concatenate(acc[pk]); C=np.concatenate(com[pk])
        for i,r in enumerate(REL):
            v=A[:,i]; v=v[np.isfinite(v)]
            if len(v)<0.5*len(A): continue
            res.append(dict(gwl=gl,pool=pk,rel_year=int(r),n=len(v),p2_5=np.percentile(v,2.5),median=np.median(v),p97_5=np.percentile(v,97.5)))
        res.append(dict(gwl=gl,pool=pk,rel_year=9999,n=len(C),p2_5=np.percentile(C,2.5),median=np.median(C),p97_5=np.percentile(C,97.5)))
    print(gl,flush=True)
pd.DataFrame(res).to_csv(R/'summaries/relaxation_timeseries_15gcm_ssp585.csv',index=False); print('done')
