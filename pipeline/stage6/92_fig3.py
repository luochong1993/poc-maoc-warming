"""Fig.3 relative vs absolute losses, POC share, climate zones, AOA inside/outside, cell maps (SSP5-8.5, 15 GCMs, BCC excluded).
Data: summaries/bcc_15v16_aggregate.json, summaries/stage6_derived.json, proj_revision/maps/map_ssp585_2.0_15.parquet."""
import sys; sys.path.insert(0,'/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline/stage6')
from figstyle import *
import matplotlib.colors as mcolors
Q=J('summaries/bcc_15v16_aggregate.json')['groups']; Dv=J('summaries/stage6_derived.json')['groups']
GW=[1.5,2.0,3.0,4.0]; K=lambda g:f'ssp585_{g}|15_noBCC'
fig=plt.figure(figsize=(W,150*MM))
def errpts(ax,x,key,col,lab,rel=False,off=0):
    m=[Q[K(g)][key]['rel_GCMmean_pct' if rel else 'd_GCMmean'] for g in GW]
    lo=[Q[K(g)][key]['rel_bootxGCM95_pct' if rel else 'd_bootxGCM95'][0] for g in GW]; hi=[Q[K(g)][key]['rel_bootxGCM95_pct' if rel else 'd_bootxGCM95'][2] for g in GW]
    xx=np.array(x)+off; ax.vlines(xx,lo,hi,color=col,lw=1.6,alpha=0.35); ax.plot(xx,m,'o-',color=col,ms=3,label=lab)
x=np.arange(4)
ax=fig.add_axes([0.07,0.62,0.24,0.34]); letter(ax,'a',x=-0.2)
errpts(ax,x,'g|POC',C_POC,'POC',off=-0.08); errpts(ax,x,'g|MAOC',C_MAOC,'MAOC',off=0.08)
ax.axhline(0,color='k',lw=0.4); ax.set_xticks(x,[f'{g:g} °C' for g in GW]); ax.set_ylabel('Δ stock (Pg C)'); ax.legend(frameon=False,loc='lower left')
ax=fig.add_axes([0.40,0.62,0.24,0.34]); letter(ax,'b',x=-0.2)
errpts(ax,x,'g|POC',C_POC,'POC',True,-0.08); errpts(ax,x,'g|MAOC',C_MAOC,'MAOC',True,0.08)
ax.axhline(0,color='k',lw=0.4); ax.set_xticks(x,[f'{g:g} °C' for g in GW]); ax.set_ylabel('Relative change (%)')
ax=fig.add_axes([0.73,0.62,0.25,0.34]); letter(ax,'c',x=-0.2)
s=[Dv[K(g)]['share_of_net_SOC_loss_from_POC'] for g in GW]
ax.vlines(x,[v['p2.5'] for v in s],[v['p97.5'] for v in s],color=OI['grey'],lw=1.6,alpha=0.6)
ax.plot(x,[v['median'] for v in s],'o',color='k',ms=3,label='boot × GCM median')
ax.plot(x,[Dv[K(g)]['share_full_GCM_median'] for g in GW],'D',color=C_POC,ms=3,mfc='none',label='full model, GCM median')
ax.axhline(0.5,color='k',lw=0.4,ls=':'); ax.set_ylim(0,1); ax.set_xticks(x,[f'{g:g} °C' for g in GW]); ax.set_ylabel('POC share of net SOC loss (–)'); ax.legend(frameon=False,loc='upper left')
# zones at 4 C
ax=fig.add_axes([0.115,0.08,0.23,0.4]); letter(ax,'d',x=-0.3)
Z=['clim_boreal_polar','clim_temperate_humid','clim_tropical_humid','clim_dryland']; ZL=['Boreal–polar','Temp. humid','Trop. humid','Dryland']
y=np.arange(4)
for i,(p,col) in enumerate([('POC',C_POC),('MAOC',C_MAOC)]):
    for j,(g,a) in enumerate([(2.0,0.45),(4.0,1.0)]):
        v=[Q[K(g)][f'{z}|{p}'] for z in Z]; m=[t['d_GCMmean'] for t in v]; e=np.array([[t['d_GCMmean']-t['d_bootxGCM95'][0],t['d_bootxGCM95'][2]-t['d_GCMmean']] for t in v]).T
        ax.barh(y+(i*2+j-1.5)*0.19,m,0.19,xerr=e,color=col,alpha=a,error_kw=dict(lw=0.5,capsize=0),label=f'{p}, {g:g} °C')
ax.axvline(0,color='k',lw=0.4); ax.set_yticks(y,ZL); ax.invert_yaxis(); ax.set_xlabel('Δ stock (Pg C)'); ax.legend(frameon=False,loc='lower left',fontsize=5.5)
ax=fig.add_axes([0.425,0.08,0.12,0.4]); letter(ax,'e',x=-0.4)
for i,(p,col) in enumerate([('POC',C_POC),('MAOC',C_MAOC)]):
    for j,(sub,a) in enumerate([('AOA_in',1.0),('AOA_out',0.45)]):
        t=Q[K(4.0)][f'{sub}|{p}']; ax.bar(i*2.4+j,t['d_GCMmean'],0.9,yerr=[[t['d_GCMmean']-t['d_bootxGCM95'][0]],[t['d_bootxGCM95'][2]-t['d_GCMmean']]],color=col,alpha=a,error_kw=dict(lw=0.5,capsize=0))
ax.set_xticks([0,1,2.4,3.4],['in','out','in','out']); ax.set_xlabel('AOA, 4 °C'); ax.set_ylabel('Δ stock (Pg C)'); ax.axhline(0,color='k',lw=0.4)
ax.text(0.5,1.0,'POC',color=C_POC,ha='center',transform=ax.get_xaxis_transform(),va='bottom'); ax.text(2.9,1.0,'MAOC',color=C_MAOC,ha='center',transform=ax.get_xaxis_transform(),va='bottom')
mp=pd.read_parquet(R/'proj_revision/maps/map_ssp585_2.0_15.parquet')
norm=mcolors.TwoSlopeNorm(vmin=-0.4,vcenter=0,vmax=0.1)
for k,(p,lt,yy) in enumerate([('POC','f',0.29),('MAOC','g',0.04)]):
    ax=mapax(fig,[0.585,yy,0.315,0.23]); letter(ax,lt)
    im=pmesh(ax,grid(mp[f'd{p}_mean'],mp.grid_idx_0p5),cmap='PuOr',norm=norm)
    stipple(ax,grid((mp[f'agree_{p}']<0.8).astype(float),mp.grid_idx_0p5)==1,step=3)
    fig.text(0.585,yy+0.115,f'Δ{p}',rotation=90,va='center',ha='right')
cax=fig.add_axes([0.905,0.08,0.01,0.4]); cb=fig.colorbar(im,cax=cax,extend='both'); cb.set_label('Δ stock at 2 °C (kg C m$^{-2}$)'); cb.outline.set_linewidth(0.3)
print(save(fig,'Fig3_relative_absolute_zones_AOA'))
