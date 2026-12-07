# QC: compare raw CMIP6 (Pangeo GCS zarr, r1i1p1f1, Amon pr) land-mean precipitation change
# 2021-2040 (ssp585) vs 1970-2000 (historical) with the WorldClim 2.1 downscaled BIO12 change.
import xarray as xr, numpy as np, pandas as pd, json, rasterio, sys
cat=pd.read_csv('/tmp/pangeo-cmip6.csv')
D='/workspace/topic1_TC/data/'
with rasterio.open(D+'wc_base/wc2.1_10m_bio_12.tif') as s: base=s.read(1).astype(float); nd=s.nodata
land=base!=nd
wc=json.load(open('validation/bcc_worldclim_bio12_landmean_ssp585.json'))
out={}
for g in sys.argv[1:]:
  try:
      row={}
      for exp,yrs in [('historical',('1970','2000')),('ssp585',('2021','2040')),('ssp585b',('2081','2100'))]:
          e=exp.rstrip('b'); c=cat[(cat.source_id==g)&(cat.experiment_id==e)&(cat.table_id=='Amon')&(cat.variable_id=='pr')&(cat.member_id=='r1i1p1f1')]
          if len(c)==0: e=exp.rstrip('b'); c=cat[(cat.source_id==g)&(cat.experiment_id==e)&(cat.table_id=='Amon')&(cat.variable_id=='pr')].sort_values('member_id')
          url=c.zstore.iloc[-1].replace('gs://','https://storage.googleapis.com/')
          ds=xr.open_zarr(url,consolidated=True)
          pr=ds.pr.sel(time=slice(yrs[0],yrs[1])).mean('time').load()*86400*365.25
          row[exp]=pr; row[exp+'_store']=url; row[exp+'_member']=c.member_id.iloc[-1]
      lat=row['historical'].lat.values; lon=row['historical'].lon.values
      # land mask on GCM grid: nearest WorldClim 10' cell is land
      ii=np.clip(((90-lat)*6).astype(int),0,1079); lon180=np.where(lon>180,lon-360,lon); jj=np.clip(((lon180+180)*6).astype(int),0,2159)
      m=land[np.ix_(ii,jj)]; w=np.cos(np.radians(lat))[:,None]*np.ones(m.shape)
      h=row['historical'].values; f=row['ssp585'].values; f2=row['ssp585b'].values
      lm=lambda x: float((x*w)[m].sum()/w[m].sum())
      out[g]={'raw_hist_1970_2000_landmean_mm':lm(h),'raw_ssp585_2021_2040_landmean_mm':lm(f),
              'raw_delta_mm':lm(f)-lm(h),'raw_ratio':lm(f)/lm(h),
              'raw_delta_2081_2100_mm':lm(f2)-lm(h),'worldclim_bio12_delta_2081_2100_mm':wc[g]['2081-2100']['dMAP_landmean_mm'],
              'worldclim_bio12_delta_2021_2040_mm':wc[g]['2021-2040']['dMAP_landmean_mm'],
              'members':[row['historical_member'],row['ssp585_member']],'stores':[row['historical_store'],row['ssp585_store']]}
      print(g,flush=True) if 0 else print(g,{k:(round(v,3) if isinstance(v,float) else v) for k,v in out[g].items() if k!='stores'},flush=True)
  except Exception as ex: print(g,'FAILED',repr(ex)[:200],flush=True)
json.dump(out,open('validation/bcc_raw_cmip6_vs_worldclim.json','w'),indent=1)
