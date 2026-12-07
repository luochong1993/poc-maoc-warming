#!/usr/bin/env python3
"""Facts-only diagnosis of BCC-CSM2-MR member climate deltas vs other members on domain_main.
Reports veg-area-weighted mean change in MAT, MAP, PET, deficit, AI vs baseline, BCC rank among members,
and where (zones) the BCC MAOC delta is positive (if its cell-delta file exists)."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
import revutil as U
REV=U.REV; CL=Path("/workspace/topic1_TC/data/interim/v2")
mask=pd.read_parquet(REV/"covariates"/"domain_mask_0p5.parquet")
dom=mask[mask.domain_main].reset_index(drop=True)
gi=dom.grid_idx_0p5.to_numpy()
aoa=pd.read_parquet(REV/"proj_revision"/"aoa_fixed_support.parquet").set_index("grid_idx_0p5").loc[gi]
w=aoa.veg_area_km2.to_numpy()
base={"MAT":dom.clim_MAT.to_numpy(),"MAP":dom.clim_MAP.to_numpy(),"PET":dom.clim_PET.to_numpy()}
def wm(x):
    ok=np.isfinite(x); return float((x[ok]*w[ok]).sum()/w[ok].sum())
out={}
for ssp,gwl in (("ssp585",1.5),("ssp585",2.0),("ssp585",3.0),("ssp245",1.5),("ssp245",2.0)):
    rows=[]
    for f in sorted(CL.glob(f"clim_gwl{gwl}_*_{ssp}.parquet")):
        gcm=f.name.split("_",2)[2].rsplit("_",1)[0]
        c=pd.read_parquet(f,columns=["MAT","MAP","PET"]).iloc[gi]
        dMAT=c.MAT.to_numpy()-base["MAT"]; dMAP=c.MAP.to_numpy()-base["MAP"]; dPET=c.PET.to_numpy()-base["PET"]
        relMAP=dMAP/np.where(base["MAP"]>0,base["MAP"],np.nan)
        r={"gcm":gcm,"dMAT_C":wm(dMAT),"dMAP_mm":wm(dMAP),"relMAP_mean":wm(relMAP),"dPET_mm":wm(dPET),
           "d_deficit_mm":wm(dPET-dMAP)}
        for z in ("dryland","boreal_polar","tropical_humid","temperate_humid"):
            m=dom.zone_climate.to_numpy()==z
            r[f"dMAP_mm_{z}"]=float(np.nansum(dMAP[m]*w[m])/w[m].sum())
            r[f"dMAT_C_{z}"]=float(np.nansum(dMAT[m]*w[m])/w[m].sum())
        rows.append(r)
    df=pd.DataFrame(rows)
    rank={k:int((df[k].rank(ascending=False)[df.gcm=="BCC-CSM2-MR"]).iloc[0]) for k in df.columns if k!="gcm"}
    bcc=df[df.gcm=="BCC-CSM2-MR"].iloc[0].to_dict()
    others=df[df.gcm!="BCC-CSM2-MR"].drop(columns="gcm")
    rec={"n_members":len(df),"BCC":bcc,"BCC_rank_descending":rank,
         "others_mean":others.mean().to_dict(),"others_min":others.min().to_dict(),"others_max":others.max().to_dict()}
    cf=REV/"proj_revision"/"members"/f"{ssp}_{gwl}_BCC-CSM2-MR_cell_delta.parquet"
    if cf.exists():
        cd=pd.read_parquet(cf); v=cd.valid.to_numpy()
        a=dom.area_km2.to_numpy()
        dm=cd.dMAOC_kgm2.to_numpy(float); dp=cd.dPOC_kgm2.to_numpy(float)
        rec["BCC_dMAOC_Pg_by_zone"]={z: float(np.sum((dm*a)[v&(dom.zone_climate.to_numpy()==z)])*1e-6) for z in sorted(dom.zone_climate.unique())}
        rec["BCC_dPOC_Pg_by_zone"]={z: float(np.sum((dp*a)[v&(dom.zone_climate.to_numpy()==z)])*1e-6) for z in sorted(dom.zone_climate.unique())}
    out[f"{ssp}_{gwl}"]=rec
U.dump_json(REV/"validation"/"bcc_member_diagnosis.json",out)
for k,r in out.items():
    print(k,"BCC dMAP",round(r["BCC"]["dMAP_mm"],1),"others",round(r["others_mean"]["dMAP_mm"],1),"[",round(r["others_min"]["dMAP_mm"],1),round(r["others_max"]["dMAP_mm"],1),"] rank",r["BCC_rank_descending"]["dMAP_mm"],
          "| dMAT",round(r["BCC"]["dMAT_C"],2),"others",round(r["others_mean"]["dMAT_C"],2),"| ddef",round(r["BCC"]["d_deficit_mm"],1),"others",round(r["others_mean"]["d_deficit_mm"],1),"rank",r["BCC_rank_descending"]["d_deficit_mm"])
    if "BCC_dMAOC_Pg_by_zone" in r: print("   BCC dMAOC by zone", {z:round(v,2) for z,v in r["BCC_dMAOC_Pg_by_zone"].items()})
