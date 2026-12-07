"""Fig.1 baseline multi-layer POC/MAOC/fPOC maps + fixed AOA support. Data: proj_revision/baseline_cells_full_model.parquet."""
import sys; sys.path.insert(0,'/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage6')
from figstyle import *
import matplotlib.colors as mcolors
b=pd.read_parquet(R/'proj_revision/baseline_cells_full_model.parquet'); g=b.grid_idx_0p5
TH={'0-5cm':5,'5-15cm':10,'15-30cm':15}
for v in ['POC','MAOC']:
    for l,t in TH.items(): b[f'{v}_kgm2_{l}']=b[f'{v}_kgm2_{l}']*10/t   # per 10 cm depth for comparability
H=185*MM; fig=plt.figure(figsize=(W,H))
L=['0-5cm','5-15cm','15-30cm']; LL=['0–5 cm','5–15 cm','15–30 cm','0–30 cm']
cw=0.305; x0=[0.045,0.37,0.695]; mh=0.135
ys=[0.83,0.68,0.53,0.335]
cm_s='cividis'; cm_f='viridis'
vmaxL={'POC':np.nanpercentile(b[[f'POC_kgm2_{l}' for l in L]].values,98),'MAOC':np.nanpercentile(b[[f'MAOC_kgm2_{l}' for l in L]].values,98)}
vmaxT={'POC':np.nanpercentile(b.POC_kgm2_0_30,98),'MAOC':np.nanpercentile(b.MAOC_kgm2_0_30,98)}
k=0; lets='abcdefghijklmn'
for r in range(4):
    for c,(var,cm) in enumerate([('POC',cm_s),('MAOC',cm_s),('fPOC',cm_f)]):
        ax=mapax(fig,[x0[c],ys[r],cw,mh]); lay=L[r] if r<3 else '0_30'
        col=f'{var}_kgm2_{lay}' if var!='fPOC' else f'fPOC_{lay}'
        if var=='fPOC': norm=mcolors.Normalize(0,0.8)
        else: norm=mcolors.Normalize(0,vmaxL[var] if r<3 else vmaxT[var])
        im=pmesh(ax,grid(b[col],g),cmap=cm,norm=norm); letter(ax,lets[k]); k+=1
        if c==0: fig.text(0.012,ys[r]+mh/2,LL[r],rotation=90,va='center',ha='center')
        if r in (2,3):
            cax=fig.add_axes([x0[c]+0.04,ys[r]-0.022,cw-0.08,0.009]); cb=fig.colorbar(im,cax=cax,orientation='horizontal',extend='max' if var!='fPOC' else 'neither')
            cb.ax.tick_params(length=1.5,pad=1); cb.outline.set_linewidth(0.3)
            cb.set_label({'POC':'POC (kg C m$^{-2}$'+(' per 10 cm)' if r==2 else ')'),'MAOC':'MAOC (kg C m$^{-2}$'+(' per 10 cm)' if r==2 else ')'),'fPOC':'fPOC (–)'}[var],labelpad=1)
# AOA map
ax=mapax(fig,[x0[0],0.03,cw*2+0.02,0.215]); letter(ax,lets[k]); k+=1
cmap=mcolors.ListedColormap([OI['orange'],OI['sky']])
pmesh(ax,grid(b.AOA_inside.astype(float),g),cmap=cmap,vmin=-0.5,vmax=1.5)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=OI['sky'],label='Inside AOA'),Patch(color=OI['orange'],label='Outside AOA')],loc='lower left',frameon=False,handlelength=1,borderaxespad=0.2)
# bar: baseline stocks by climate zone, inside/outside
ax=fig.add_axes([0.765,0.06,0.215,0.15]); letter(ax,lets[k],x=-0.3,y=1.2)
zones=['boreal_polar','temperate_humid','tropical_humid','dryland']; zl=['Boreal–polar','Temp. humid','Trop. humid','Dryland']
y=np.arange(len(zones)); hgt=0.38
for i,(pool,colr) in enumerate([('POC',C_POC),('MAOC',C_MAOC)]):
    st=b[f'{pool}_kgm2_0_30']*b.area_km2*1e-6
    ins=[st[(b.zone_climate==z)&b.AOA_inside].sum() for z in zones]; out=[st[(b.zone_climate==z)&~b.AOA_inside].sum() for z in zones]
    ax.barh(y+(i-0.5)*hgt,ins,hgt,color=colr,label=f'{pool} inside AOA'); ax.barh(y+(i-0.5)*hgt,out,hgt,left=ins,color=colr,alpha=0.4,label=f'{pool} outside AOA')
ax.set_yticks(y,zl); ax.invert_yaxis(); ax.set_xlabel('Baseline stock (Pg C, 0–30 cm)'); ax.legend(frameon=False,loc='lower left',bbox_to_anchor=(-0.05,1.0),ncol=2,fontsize=5.5,handlelength=1,columnspacing=0.6)
print(save(fig,'Fig1_baseline_maps_AOA'))
