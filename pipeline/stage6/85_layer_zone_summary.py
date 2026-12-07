"""Stage6: baseline per-layer stocks, stock-weighted fPOC per layer, AOA-outside area by climate zone (from 81 output)."""
import pandas as pd, json
from pathlib import Path
R=Path('/workspace/topic2_POC_MAOC/revision_2026-11-25')
b=pd.read_parquet(R/'proj_revision/baseline_cells_full_model.parquet')
W=b.area_km2*1e-6; out={'source':'proj_revision/baseline_cells_full_model.parquet','layers':{},'zones':{}}
for L in ['0-5cm','5-15cm','15-30cm']:
    p=(b[f'POC_kgm2_{L}']*W).sum(); m=(b[f'MAOC_kgm2_{L}']*W).sum()
    out['layers'][L]={'POC_Pg':p,'MAOC_Pg':m,'fPOC_stock':p/(p+m),'fPOC_area':float((b[f'fPOC_{L}']*b.area_km2).sum()/b.area_km2.sum())}
tot_out=b.area_km2[~b.AOA_inside.astype(bool)].sum()
for z,d in b.groupby('zone_climate'):
    o=d.area_km2[~d.AOA_inside.astype(bool)].sum()
    out['zones'][z]={'area_Mkm2':d.area_km2.sum()/1e6,'area_outside_AOA_Mkm2':o/1e6,'frac_zone_outside_AOA':o/d.area_km2.sum(),'share_of_all_outside_AOA':o/tot_out}
json.dump(out,open(R/'summaries/stage6_layer_zone.json','w'),indent=1)
print(json.dumps(out,indent=1))
