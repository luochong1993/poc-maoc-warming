"""Stage6: baseline (full-model) cell maps per layer for figures: POC, MAOC stocks (kg C m-2) per layer and 0-30 cm,
fPOC, Georgiou capacity (beta*CS, same integration) and saturation; joined with AOA and p_HM class.
Uses the exact template/predict code of pipeline/63_stream_project.py (imported)."""
import importlib.util, json, sys
import numpy as np, pandas as pd
from pathlib import Path
R=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(R/'pipeline'))
spec=importlib.util.spec_from_file_location('P',R/'pipeline/63_stream_project.py'); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
import revutil as U
meta=json.loads(P.META.read_text()); train=pd.read_csv(P.TRAIN); mp=train['method'].value_counts(normalize=True).to_dict()
mask=pd.read_parquet(P.MASK); dom=mask.loc[mask.domain_main].reset_index(drop=True); n=len(dom)
frac=P.lc_fractions(dom); area=dom.area_km2.to_numpy(float)
bd=[dom[f"sg_bdod_{l}"].to_numpy(float) for l,*_ in U.LAYERS]; cf=[dom[f"sg_cfvo_{l}"].to_numpy(float) for l,*_ in U.LAYERS]
Xd,cols,ci,n=P.build_template(dom,meta,mp); X=P.SparseX(Xd,frac,n); del Xd
out=pd.DataFrame({'grid_idx_0p5':dom.grid_idx_0p5,'lon':dom.lon,'lat':dom.lat,'area_km2':area,'veg_frac_used':frac.sum(1)})
for p,key in [('POC','POC_g_kg'),('MAOC','MAOC_g_kg')]:
    m=P.load_model(meta['models'][key]['path']); sm=float(meta['models'][key]['smear'])
    pred=np.zeros(X.nfull); pred[X.sel]=U.inv_log(m.predict(X.X),sm)
    conc=pred.reshape(len(P.LCS),len(U.LAYERS),n); tot=np.zeros(n)
    for j,(lay,_a,_b,th) in enumerate(U.LAYERS):
        s=(frac.T*(conc[:,j,:]*bd[j]*th*(1-cf[j]/100)/100)).sum(0); out[f'{p}_kgm2_{lay}']=s; tot+=s
    out[f'{p}_kgm2_0_30']=tot
    chk,_=P.predict_stock(m,sm,X,n,bd,cf,[t for *_,t in U.LAYERS],frac); assert np.allclose(chk,tot)
out['fPOC_0_30']=out.POC_kgm2_0_30/(out.POC_kgm2_0_30+out.MAOC_kgm2_0_30)
for lay,*_ in U.LAYERS: out[f'fPOC_{lay}']=out[f'POC_kgm2_{lay}']/(out[f'POC_kgm2_{lay}']+out[f'MAOC_kgm2_{lay}'])
ph=pd.read_parquet(R/'covariates/p_hm_baseline_static_0p5.parquet').set_index('grid_idx_0p5')
out['mineral_class']=ph.loc[out.grid_idx_0p5,'mineral_class'].to_numpy(); out['p_HM']=ph.loc[out.grid_idx_0p5,'p_HM_ito_wagai_topsoil'].to_numpy()
beta=np.where(out.mineral_class=='HM',0.86,np.where(out.mineral_class=='LM',0.48,np.nan)); cs=np.zeros(n)
for j,(lay,_a,_b,th) in enumerate(U.LAYERS): cs+=dom[f'sg_cs_{lay}'].to_numpy(float)*bd[j]*th*(1-cf[j]/100)/100
out['capacity_kgm2_0_30']=beta*cs; out['saturation_0_30']=out.MAOC_kgm2_0_30/out.capacity_kgm2_0_30
a=pd.read_parquet(R/'proj_revision/aoa_fixed_support.parquet').set_index('grid_idx_0p5')
out['AOA_inside']=a.loc[out.grid_idx_0p5,'AOA_inside'].to_numpy(); out['DI']=a.loc[out.grid_idx_0p5,'DI'].to_numpy()
out['zone_climate']=dom.zone_climate.values; out['zone_lat']=dom.zone_lat.values
g={'POC_Pg':float((out.POC_kgm2_0_30*area).sum()*1e-6),'MAOC_Pg':float((out.MAOC_kgm2_0_30*area).sum()*1e-6)}
print(g); assert abs(g['POC_Pg']-218.5921793628218)<1e-6 and abs(g['MAOC_Pg']-352.513133007329)<1e-6
out.to_parquet(R/'proj_revision/baseline_cells_full_model.parquet',index=False)
