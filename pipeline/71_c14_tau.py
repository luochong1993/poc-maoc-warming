"""Stage5-E part 1: global hierarchical single-pool steady-state 14C turnover (tau) per pool.
Observation operator (SoilR convention, F' = Delta14C/1000 + 1):
  steady state single pool, no lag:  dF/dt = k*Fatm(t) - (k+lambda)*F,  lambda = ln2/5730, tau = 1/k.
Atmosphere: NH = IntCal20 (<=1940, interpolated to annual) + Hua 2021 NH (1941-2019);
            SH = SHCal20 (<=1940) + Hua 2021 SH (1941-2019). No extrapolation after 2019.
Samples: ISRaD v2.9.8-pinned eligible density rows, layer fully within 0-30 cm, non-organic, sample_year<=2019.
Hierarchy: log tau_i ~ N(mu + u_study, sw^2), u_study ~ N(0, sb^2); Delta_obs ~ N(Delta_pred(tau_i), sm^2).
Grid posterior on (mu, sw, sb), flat priors on grids; sm (measurement+model sd, permil) is a sensitivity
because ISRaD rows carry no measurement sigma. Bomb-era multi-modal likelihoods are integrated, never pruned.
tau is an effective turnover time of a single homogeneous pool, not a 14C age."""
import numpy as np, pandas as pd, json, sys
from pathlib import Path
from scipy.special import logsumexp
R=Path(__file__).resolve().parents[1]; A=R/'sources/atmosphere'; O=R/'proj_revision/c14'; O.mkdir(parents=True,exist_ok=True)
LAM=np.log(2)/5730.0
def cal(f):
    rows=[l.strip().split(',') for l in open(f) if l[0].isdigit()]
    a=np.array(rows,float); yr=1950-a[:,0]; d=a[:,3]; o=np.argsort(yr); return yr[o],d[o]
hua=pd.read_csv(A/'Hua_2021_ISRaD_Rpkg_Hua_2021.csv')
Y0=-50000; years=np.arange(Y0,2020)  # annual steps, value applies to year [y, y+1)
atm={}
for hemi,f,col in [('NH','intcal20.14c','NH14C'),('SH','shcal20.14c','SH14C')]:
    y,d=cal(A/f); pre=np.interp(years,y,d)
    h=dict(zip(hua['Year.AD'].astype(int),hua[col]))
    atm[hemi]=np.array([h[yy] if yy>=1941 else pre[i] for i,yy in enumerate(years)])/1000+1
G=np.exp(np.linspace(np.log(1.0),np.log(1e5),321)); LG=np.log(G); dlg=LG[1]-LG[0]
def traj(F_atm):
    k=1/G; a=np.exp(-(k+LAM)); b=k/(k+LAM)*(1-a)
    F=k/(k+LAM)*F_atm[0]; out={}
    for i,yy in enumerate(years):
        F=F*a+b*F_atm[i]
        if yy>=1900: out[yy+1]=F.copy()   # state at start of year yy+1 ~ sampling year mid; see note
    return out
T={h:traj(atm[h]) for h in atm}
def pred(hemi,year):  # state at mid of sample year: average of start/end
    y=int(year); return ((T[hemi][y]+T[hemi][y+1])/2-1)*1000
# ---------- data
d=pd.read_csv(R/'validation/israd_eligible_density_14c_rows.csv')
e0=d[(d.layer_contained_0_30==True)&(d.organic_flag==False)&d.has_14c].copy()
excluded_post2019=e0[e0.sample_year>2019].groupby('pool_proxy').size().to_dict()
e=e0[(e0.sample_year<=2019)&(e0.sample_year>=1900)].copy()
e['D14C']=np.where(e.frc_14c.notna(),e.frc_14c,(e.frc_fraction_modern*np.exp((1950-e.sample_year)/8267)-1)*1000)
e['D14C_source']=np.where(e.frc_14c.notna(),'frc_14c','from_fraction_modern')
e=e[e.D14C.notna()]; e['hemi']=np.where(e.lat>=0,'NH','SH')
# combined POC from paired free+occluded with C shares (C-share weighted F')
fo=e[e.pool_proxy.isin(['POC_free_light','POC_occluded_light'])&e.frc_c_perc.notna()&(e.frc_c_perc>0)]
gp=fo.groupby('pair_key'); comb=[]
for k,g in gp:
    if g.pool_proxy.nunique()!=2 or len(g)!=2: continue
    w=g.frc_c_perc.values; Fp=(g.D14C.values/1000+1)
    r=g.iloc[0].copy(); r['D14C']=(np.sum(w*Fp)/w.sum()-1)*1000; r['pool_proxy']='POC_free_plus_occluded_Cweighted'; comb.append(r)
e=pd.concat([e,pd.DataFrame(comb)],ignore_index=True)
POOLS={'MAOC_heavy':['MAOC_heavy'],'POC_free_plus_occluded_Cweighted':['POC_free_plus_occluded_Cweighted'],
       'POC_light_unspecified':['POC_light_unspecified'],'POC_free_light':['POC_free_light'],'POC_occluded_light':['POC_occluded_light']}
MU=LG.copy(); SW=np.linspace(0.05,3.0,30); SB=np.linspace(0.0,3.0,31)
def fit(sub,sm):
    P=np.stack([pred(h,y) for h,y in zip(sub.hemi,sub.sample_year)])          # n x G
    ll=-0.5*((sub.D14C.values[:,None]-P)/sm)**2-np.log(sm)                 # obs loglik on tau grid
    nmodes=[]
    for row in ll:
        L=np.exp(row-row.max()); pk=[j for j in range(1,len(L)-1) if L[j]>=L[j-1] and L[j]>L[j+1] and L[j]>0.1]
        nmodes.append(len(pk) if pk else 1)
    llmax=ll.max(1,keepdims=True)
    studies=sub.entry_name.values; us=np.unique(studies); sidx=[np.where(studies==s)[0] for s in us]
    D=LG[None,:]-MU[:,None]  # m x g
    lp=np.full((len(MU),len(SW),len(SB)),-np.inf)
    for j,sw in enumerate(SW):
        lk=-0.5*(D/sw)**2; lk=lk-logsumexp(lk,axis=1,keepdims=True)        # normalised on grid
        Ai=np.log(np.exp(ll-llmax)@np.exp(lk).T+1e-300)+llmax               # n x m : log p(y_i|m)
        Bs=np.stack([Ai[ix].sum(0) for ix in sidx])                            # S x m
        Bmax=Bs.max(1,keepdims=True)
        for l,sb in enumerate(SB):
            if sb==0: lp[:,j,l]=Bs.sum(0); continue
            K=-0.5*((MU[None,:]-MU[:,None])/sb)**2; K=K-logsumexp(K,axis=1,keepdims=True)  # mu x m
            lp[:,j,l]=(np.log(np.exp(Bs-Bmax)@np.exp(K).T+1e-300)+Bmax).sum(0)
    post=np.exp(lp-lp.max()); post/=post.sum()
    return post,np.array(nmodes),ll,us
rng=np.random.default_rng(20261125+71)
res={'atmosphere':{'NH':'IntCal20 (<=1940) + Hua2021 NH 1941-2019','SH':'SHCal20 (<=1940) + Hua2021 SH 1941-2019',
     'convention':"F'=Delta14C/1000+1 (SoilR); lambda=ln2/5730; mid-sample-year state; spin-up from 50000 BP at equilibrium"},
     'tau_grid_years':[1,1e5],'note':'population distribution truncated to tau grid support 1-1e5 yr in likelihood, new-site draws and holdout','excluded_post2019_rows':excluded_post2019,'pools':{}}
draws_all=[]
for pool,codes in POOLS.items():
    sub=e[e.pool_proxy.isin(codes)].reset_index(drop=True)
    pr={'n_obs':len(sub),'n_studies':int(sub.entry_name.nunique()),'n_sites':int(sub.site_name.nunique()),
        'n_NH':int((sub.hemi=='NH').sum()),'n_SH':int((sub.hemi=='SH').sum()),
        'sample_year_range':[int(sub.sample_year.min()),int(sub.sample_year.max())],
        'n_pre_bomb_lt1955':int((sub.sample_year<1955).sum()),
        'D14C_from_fraction_modern':int((sub.D14C_source=='from_fraction_modern').sum()),
        'lat_zone_counts':sub.lat_zone.value_counts().to_dict(),'by_sm':{}}
    for sm in [10.0,20.0,40.0]:
        post,nm,ll,us=fit(sub,sm)
        pm=post.sum((1,2)); psw=post.sum((0,2)); psb=post.sum((0,1))
        q=lambda p,x,qs: [float(np.interp(qq,np.cumsum(p),x)) for qq in qs]
        flat=post.ravel(); idx=rng.choice(flat.size,size=400,p=flat)
        im,iw,ib=np.unravel_index(idx,post.shape)
        mu_d=MU[im]+rng.uniform(-dlg/2,dlg/2,400); sw_d=SW[iw]; sb_d=SB[ib]
        stot=np.sqrt(sw_d**2+sb_d**2)
        # new-site tau: draw from population normal truncated to the tau grid support [1, 1e5] yr (same support as likelihood)
        newtau=np.empty(400)
        for i_ in range(400):
            w_=np.exp(-0.5*((LG-mu_d[i_])/stot[i_])**2); w_/=w_.sum(); newtau[i_]=np.exp(rng.choice(LG,p=w_))
        # posterior predictive holdout by study (5 folds, population predictive for new study)
        folds=np.arange(len(us))%5; rng.shuffle(folds); cov=[];ae=[]
        for f in range(5):
            tr=sub[~sub.entry_name.isin(us[folds==f])]; te=sub[sub.entry_name.isin(us[folds==f])]
            if len(te)==0 or tr.entry_name.nunique()<3: continue
            p2,_,_,_=fit(tr,sm); fl=p2.ravel(); ii=rng.choice(fl.size,size=200,p=fl)
            a,b_,c=np.unravel_index(ii,p2.shape); st=np.sqrt(SW[b_]**2+SB[c]**2)
            lt=np.array([rng.choice(LG,p=(lambda w_: w_/w_.sum())(np.exp(-0.5*((LG-MU[a_])/st_)**2))) for a_,st_ in zip(a,st)])
            for h,y,obs in zip(te.hemi,te.sample_year,te.D14C):
                P=pred(h,y); sim=np.interp(lt,LG,P)+sm*rng.standard_normal(200)
                lo,hi=np.percentile(sim,[5,95]); cov.append(lo<=obs<=hi); ae.append(abs(np.median(sim)-obs))
        pr['by_sm'][str(sm)]={'mu_logtau_median':q(pm,MU,[.5])[0],'tau_median_exp_mu_yr':float(np.exp(q(pm,MU,[.5])[0])),
            'exp_mu_95':[float(np.exp(v)) for v in q(pm,MU,[.025,.975])],
            'sigma_within_95':q(psw,SW,[.025,.5,.975]),'sigma_between_study_95':q(psb,SB,[.025,.5,.975]),
            'new_site_tau_yr_p2.5_p50_p97.5':[float(v) for v in np.percentile(newtau,[2.5,50,97.5])],
            'frac_obs_multimodal_likelihood':float((nm>1).mean()),
            'sb_at_grid_edge_mass':float(psb[-1]),'sw_at_grid_edge_mass':float(psw[-1]),
            'holdout_study_5fold_90pct_coverage':float(np.mean(cov)) if cov else None,
            'holdout_median_abs_err_permil':float(np.median(ae)) if ae else None,'n_holdout_obs':len(cov)}
        if sm==20.0:
            draws_all.append(pd.DataFrame({'pool':pool,'draw':np.arange(400),'mu':mu_d,'sigma_within':sw_d,'sigma_between':sb_d}))
        print(pool,sm,json.dumps(pr['by_sm'][str(sm)]),flush=True)
    res['pools'][pool]=pr
pd.concat(draws_all).to_parquet(O/'tau_hyper_draws_sm20.parquet')
e.to_csv(O/'c14_fit_rows.csv',index=False)
(R/'validation/c14_tau_hierarchical.json').write_text(json.dumps(res,indent=1))
print('done')
