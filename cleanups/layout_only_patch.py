#!/usr/bin/env python3
"""Render legacy Fig2/S1/S8/S9 with export margins; never modify legacy files/numbers.
Run: /workspace/gis-venv/bin/python revision_2026-11-25/cleanups/layout_only_patch.py
"""
from pathlib import Path
import importlib.util,inspect,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
P=Path('/workspace/topic2_POC_MAOC');R=P/'revision_2026-11-25';O=R/'cleanups/figures'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
main=module('legacy_t2fig_audit',P/'04_figures.py')
si=module('legacy_t2si_audit',P/'06_si_figures.py')
log=[]
def save(fig,name,outdir=None):
    name+='_LEGACY_layout_only';O.mkdir(parents=True,exist_ok=True)
    for ext in ['png','pdf','svg']:
        fig.savefig(O/f'{name}.{ext}',dpi=300 if ext=='png' else None,bbox_inches='tight',pad_inches=.08,facecolor='white')
    fig.savefig(O/f'preview_{name}.png',dpi=150,bbox_inches='tight',pad_inches=.08,facecolor='white')
    log.append({'name':name,'scientific_values':'unchanged legacy','export':'tight bounding box + 0.08 inch padding'})
    plt.close(fig);return {'status':'layout-only','directory':str(O)}
main.save=save;si.save=save
# Move S1 shared bar further below x-label and reserve sufficient bottom canvas.
src=inspect.getsource(si.figS1)
src=src.replace('16.0, 8.0, 8.0, 12.0','16.0, 8.0, 8.0, 20.0').replace('y_sh - 7.0','y_sh - 14.0')
exec(compile(src,'<isolated_S1_layout_patch>','exec'),si.__dict__)
S,N,Z,G,sun,fpoc=main.load()
main.fig2(S,Z,sun,G);si.figS1(N);si.figS8(Z);si.figS9(Z)
(R/'cleanups/layout_only_log.json').write_text(json.dumps(log,indent=2))
print('Saved 4 layout-only figures; no models trained and no legacy numbers written.')
