"""Stage5-E part 2: conditional relaxation scenarios constrained by fraction radiocarbon.
dS/dt = (S*(t) - S(t))/tau.  S*(t)-S0: piecewise-linear from 0 at 1985 through the member's (same ssp, gcm, boot)
GWL node values at their window-centre years; after arrival at the target GWL S* is held at S*(GWL) for 100 yr.
Outputs per ssp/GWL and pool: committed = S*(GWL)-S0, realized_to_arrival = S(t_arr)-S0,
realized_100yr_after_arrival = S(t_arr+100)-S0, unrealized_at_arrival = committed - realized_to_arrival.
tau: population distribution log tau ~ N(mu, sw^2+sb^2) from 71 hyper-draws (sm=20 permil);
     aggregate response = expectation of single-pool response over that distribution (cells assumed to draw
     tau independently of their Delta S*).  Variant 'tau_eq_exp_mu' uses a single tau = exp(mu).
Pairing: boot b (0..199) uses hyper-draw b for every member (shared index); intervals pool boot x GCM x tau.
Arrival years: 'true' = centre_true, 'clim2090' = centre_clim2090_or_cached. These are 20-yr window centres,
not first-crossing years. No overshoot paths. Stock change is not an emission."""
import numpy as np, pandas as pd, json
from pathlib import Path
R=Path('/workspace/topic2_POC_MAOC/revision_2026-11-25'); O=R/'proj_revision/c14'  # V1 tau draws (unchanged)
S3=R/'summaries_v3'; P3=R/'proj_revision_v3'
mb=pd.read_csv(S3/'member_budgets.csv')
hd=pd.read_parquet(O/'tau_hyper_draws_sm20.parquet')
TG=np.exp(np.linspace(np.log(1.0),np.log(1e5),241)); LT=np.log(TG)  # same support as 71 likelihood grid; LT=np.log(TG)
DT=0.1; Y0=1985.0
def basis_response(node_years, t_eval):
    """response of S-S0 at times t_eval to unit value at each node (hat basis, held after last node)"""
    ny=np.array(node_years,float); tmax=max(t_eval); ts=np.arange(Y0,tmax+DT/2,DT); nb=len(ny)
    xs=np.r_[Y0,ny]
    out=np.zeros((nb,len(TG),len(t_eval)))
    a=np.exp(-DT/TG)
    for j in range(nb):
        vals=np.zeros(len(xs)); vals[j+1]=1.0
        S=np.zeros(len(TG)); rec={}
        for t in ts[:-1]:
            tm=t+DT/2; sstar=np.interp(tm,xs,vals)   # held constant after last node by np.interp
            S=sstar+(S-sstar)*a
            for q,te in enumerate(t_eval):
                if abs(t+DT-te)<DT/2: out[j,:,q]=S
    return out
def weights(mu,sd):
    if sd<=0:
        w=np.zeros(len(LT)); w[np.argmin(np.abs(LT-mu))]=1.0; return w
    w=np.exp(-0.5*((LT-mu)/sd)**2); return w/w.sum()
POOLS={'MAOC':'MAOC_heavy','POC':'POC_free_plus_occluded_Cweighted','POC_sens_light_unspecified':'POC_light_unspecified'}
bootcache={}
def boots(tag):
    if tag not in bootcache:
        b=pd.read_parquet(P3/f'boot_globals/{tag}.parquet').sort_values('boot')
        bootcache[tag]={p:(b[f'g_fut_{p}_Pg']-b[f'g_base_{p}_Pg']).to_numpy() for p in ['POC','MAOC']}
    return bootcache[tag]
# convergence check of the exponential integrator vs DT=0.01 for one path
def conv_check():
    global DT
    r1=basis_response([2030,2050],[2050,2150]); DT0=DT; DT=0.01; r2=basis_response([2030,2050],[2050,2150]); DT=DT0
    return float(np.abs(r1-r2).max())
res={'conv_maxabs_unit_response_dt0.1_vs_0.01':conv_check(),'scenarios':{}}
rows=[]
for arr in ['true','clim2090']:
    col='centre_true' if arr=='true' else 'centre_clim2090_or_cached'
    for (ssp,gcm),g in mb.groupby(['ssp','gcm']):
        g=g.sort_values('gwl'); ny=g[col].tolist(); tags=g.tag.tolist(); gw=g.gwl.tolist()
        tev=sorted(set(ny+[y+100 for y in ny]))
        # basis responses for path truncated at each target: S* through nodes<=target then hold
        for k,(gl,ta) in enumerate(zip(gw,ny)):
            br=basis_response(ny[:k+1],[ta,ta+100])        # nb x tau x 2
            for pk,pool in POOLS.items():
                pp='MAOC' if pk=='MAOC' else 'POC'
                H=hd[hd.pool==pool].sort_values('draw')
                full=np.array([mb.loc[mb.tag==t,f'd{pp}_Pg'].iloc[0] for t in tags[:k+1]])
                B=np.stack([boots(t)[pp] for t in tags[:k+1]])       # nb x 200
                mu=H.mu.to_numpy(); sd=np.sqrt(H.sigma_within.to_numpy()**2+H.sigma_between.to_numpy()**2)
                W=np.stack([weights(m,s) for m,s in zip(mu,sd)])     # 400 x tau
                Wexp=np.stack([weights(m,0) for m in mu])            # single tau = exp(mu)
                medd=np.argsort(mu)[len(mu)//2]
                for var,WW in [('population',W),('tau_eq_exp_mu',Wexp)]:
                    resp=np.einsum('dt,ntq->dnq',WW,br)              # draws x nb x 2
                    # boot x tau paired
                    real=np.einsum('bn,bnq->bq',B.T,resp[:200])
                    # tau-only: full-model deltas, all 400 draws
                    real_tau=np.einsum('n,dnq->dq',full,resp)
                    real_full_med=np.einsum('n,nq->q',full,resp[medd])
                    rows.append(dict(arrival=arr,ssp=ssp,gcm=gcm,gwl=gl,tag=tags[k],pool=pk,variant=var,arrival_year=ta,
                        committed_full=full[-1],realized_arr_full_medtau=real_full_med[0],realized_100_full_medtau=real_full_med[1],
                        committed_boot=B[-1],real_arr_boot=real[:,0],real_100_boot=real[:,1],
                        real_arr_tauonly=real_tau[:,0],real_100_tauonly=real_tau[:,1]))
df=pd.DataFrame(rows)
def pct(x): x=np.concatenate([np.atleast_1d(v) for v in x]); return [float(np.percentile(x,2.5)),float(np.median(x)),float(np.percentile(x,97.5))]
summ=[]
for key,g in df.groupby(['arrival','ssp','gwl','pool','variant']):
    for nob in [False,True]:
        h=g[~g.gcm.eq('BCC-CSM2-MR')] if nob else g
        s=dict(zip(['arrival','ssp','gwl','pool','variant'],key)); s['set']='noBCC' if nob else 'all'; s['n_gcm']=len(h)
        s['arrival_year_min_max']=[float(h.arrival_year.min()),float(h.arrival_year.max())]
        s['committed_full_mean_Pg']=float(h.committed_full.mean())
        s['realized_to_arrival_full_medtau_mean_Pg']=float(h.realized_arr_full_medtau.mean())
        s['realized_100yr_full_medtau_mean_Pg']=float(h.realized_100_full_medtau.mean())
        s['committed_bootxGCM_95']=pct(h.committed_boot); s['realized_to_arrival_bootxGCMxtau_95']=pct(h.real_arr_boot)
        s['realized_100yr_bootxGCMxtau_95']=pct(h.real_100_boot)
        s['realized_to_arrival_tauonly_95']=pct(h.real_arr_tauonly); s['realized_100yr_tauonly_95']=pct(h.real_100_tauonly)
        fr=np.concatenate([a/np.where(np.abs(c)>1e-9,c,np.nan) for a,c in zip(h.real_arr_boot,h.committed_boot)])
        s['fraction_realized_at_arrival_bootxGCMxtau_95']=[float(v) for v in np.nanpercentile(fr,[2.5,50,97.5])]
        fr2=np.concatenate([a/np.where(np.abs(c)>1e-9,c,np.nan) for a,c in zip(h.real_100_boot,h.committed_boot)])
        s['fraction_realized_100yr_bootxGCMxtau_95']=[float(v) for v in np.nanpercentile(fr2,[2.5,50,97.5])]
        summ.append(s)
pd.DataFrame(summ).to_json(S3/'relaxation_summary.json',orient='records',indent=1)
df[['arrival','ssp','gcm','gwl','tag','pool','variant','arrival_year','committed_full','realized_arr_full_medtau','realized_100_full_medtau']].to_csv(S3/'relaxation_member_full.csv',index=False)
res['n_rows']=len(df); (R/'validation_v3'/'relaxation_meta.json').write_text(json.dumps(res,indent=1)); print(json.dumps(res))
