# QC: BCC-CSM2-MR historical r1/r2/r3 1970-2000 land-mean precip (rules out member choice as cause of offset)
import xarray as xr, numpy as np, rasterio, json
D='/workspace/topic1_TC/data/'
with rasterio.open(D+'wc_base/wc2.1_10m_bio_12.tif') as s: base=s.read(1); land=base!=s.nodata
basew=base.astype(float); basew[~land]=np.nan
lat10=90-(np.arange(1080)+0.5)/6; w10=np.cos(np.radians(lat10))[:,None]*np.ones(base.shape)
out={'worldclim_baseline_bio12_landmean_mm':float(np.nansum(basew*w10)/w10[land].sum())}
for m,v in [('r1i1p1f1','v20181126'),('r2i1p1f1','v20181115'),('r3i1p1f1','v20181119')]:
    ds=xr.open_zarr(f'https://storage.googleapis.com/cmip6/CMIP6/CMIP/BCC/BCC-CSM2-MR/historical/{m}/Amon/pr/gn/{v}/',consolidated=True)
    pr=ds.pr.sel(time=slice('1970','2000')).mean('time').load().values*86400*365.25
    lat=ds.lat.values; lon=ds.lon.values; ii=np.clip(((90-lat)*6).astype(int),0,1079); jj=np.clip(((np.where(lon>180,lon-360,lon)+180)*6).astype(int),0,2159)
    mk=land[np.ix_(ii,jj)]; w=np.cos(np.radians(lat))[:,None]*np.ones(mk.shape)
    out[m]=float((pr*w)[mk].sum()/w[mk].sum())
print(out); json.dump(out,open('validation/bcc_hist_members_landmean.json','w'),indent=1)
