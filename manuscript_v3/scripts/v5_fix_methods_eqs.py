#!/usr/bin/env python3
from pathlib import Path
import re, json

R = Path('/workspace/topic2_POC_MAOC/revision_2026-11-25')
eqs = json.loads((R/'manuscript_v3/derived/v5_diff/recovered_eqs.json').read_text())
text = (R/'manuscript_v3/parts/methods.md').read_text()
# strip existing $$ blocks
text = re.sub(r'\$\$.*?\$\$\n*', '', text, flags=re.S)
text = re.sub(r'Mkm\[@[^\]]+\]', 'Mkm^{2}', text)
text = re.sub(r'(?<!\{)Mkm²', 'Mkm^{2}', text)
text = re.sub(r'(kg\^\{−1\})\[@[^\]]+\]', r'\1', text)
text = re.sub(r'(m\^\{−2\})\[@[^\]]+\]', r'\1', text)
text = re.sub(r'(yr\^\{−1\})\[@[^\]]+\]', r'\1', text)

def block(label):
    return f"$$eq:{label}\n{eqs[label]}\n$$"

sections = re.split(r'(?=^### )', text, flags=re.M)
out = []
for part in sections:
    if not part.strip():
        continue
    if part.startswith('## Methods'):
        out.append(part.strip()); continue
    title = part.split('\n',1)[0]
    body = part[len(title):].strip()
    paras = [p for p in re.split(r'\n\n+', body) if p.strip()]

    def insert_after(i, labels):
        eqs_txt = '\n\n'.join(block(l) for l in labels)
        paras.insert(i, eqs_txt)

    if title.startswith('### Grid'):
        insert_after(1, ['method','stock','pg'])
        body = '\n\n'.join(paras)
        body = body.replace('equation (2)', 'equation ({{EQ:stock}})')
        body = re.sub(r'convert concentrations to stocks \(equation(?! \()', 'convert concentrations to stocks (equation ({{EQ:stock}})', body, count=1)
    elif title.startswith('### POC fraction'):
        insert_after(min(1,len(paras)), ['fpoc_area','fpoc_stock'])
        body = '\n\n'.join(paras)
    elif title.startswith('### Statistical'):
        insert_after(min(1,len(paras)), ['smear'])
        body = '\n\n'.join(paras)
    elif title.startswith('### Uncertainty'):
        # place boot after the sentence mentioning paired change / For member
        placed=False
        new=[]
        for p in paras:
            new.append(p)
            if not placed and ('paired change' in p or 'For member' in p or 'bootstrap replicate' in p.lower()):
                new.append(block('boot')); placed=True
        if not placed:
            new.insert(1, block('boot'))
        body='\n\n'.join(new)
    elif title.startswith('### Area of applicability'):
        insert_after(min(1,len(paras)), ['di','aoa'])
        body='\n\n'.join(paras)
    elif title.startswith('### Mineral capacity'):
        insert_after(min(1,len(paras)), ['cap','deficit','ddef'])
        body='\n\n'.join(paras)
        body = body.replace('equation (2)', 'equation ({{EQ:stock}})')
    elif title.startswith('### Radiocarbon'):
        new=[]; placed_c14=False; placed_hier=False
        for p in paras:
            new.append(p)
            if (not placed_c14) and ('follows' in p or "F′" in p or "F'" in p or 'modern-fraction' in p):
                new.append(block('c14')); placed_c14=True
            if (not placed_hier) and ('hierarch' in p.lower() or p.strip().startswith('with λ') or 'pooled' in p.lower() and 'turnover' in p.lower()):
                new.append(block('hier')); placed_hier=True
        if not placed_c14:
            new.insert(1, block('c14'))
        if not placed_hier:
            new.append(block('hier'))
        body='\n\n'.join(new)
        body = re.sub(r'1–105 years|1–10\^5\^ years', '1–10⁵ years', body)
    elif title.startswith('### Conditional'):
        body='\n\n'.join(paras)
        if 'eq:relax' not in body:
            body = re.sub(r'(as\n|as )', r'\1\n\n'+block('relax')+'\n\n', body, count=1) if False else body
            # insert after first paragraph
            paras2=body.split('\n\n')
            paras2.insert(1, block('relax'))
            # find frac / q10
            new=[]
            for p in paras2:
                new.append(p)
                if 'realized fraction' in p.lower() and 'eq:frac' not in '\n'.join(new):
                    new.append(block('frac'))
                if ('Q₁₀' in p or 'Q10' in p or 'accelerate' in p.lower()) and 'eq:q10' not in '\n'.join(new):
                    new.append(block('q10'))
            body='\n\n'.join(new)
            if 'eq:frac' not in body:
                body += '\n\n'+block('frac')
            if 'eq:q10' not in body:
                body += '\n\n'+block('q10')
        body = body.replace('equation (15)', 'equation ({{EQ:relax}})')
        body = body.replace('equation (17)', 'equation ({{EQ:q10}})')
        # ensure EQ placeholders mentioned
        if '{{EQ:relax}}' not in body:
            body = re.sub(r'(integrator of )', r'\1equation ({{EQ:relax}}) ', body, count=1)
        if '{{EQ:q10}}' not in body:
            body = re.sub(r'(accelerate with warming)', r'\1 (equation ({{EQ:q10}}))', body, count=1)
    else:
        body='\n\n'.join(paras)

    out.append(title + '\n\n' + body.strip())

methods = '\n\n'.join(out) + '\n'
# typography Q10
methods = re.sub(r'(?<!\*)Q₁₀(?!\*)', '*Q₁₀*', methods)
methods = methods.replace('~0.5 °C', '≈0.5 °C')
(R/'manuscript_v3/parts/methods.md').write_text(methods)
labels=re.findall(r'\$\$eq:(\w+)', methods)
print('labels', labels)
print('n', len(labels))
for need in ['method','stock','pg','smear','boot','di','aoa','cap','c14','hier','relax','frac','q10']:
    if need not in labels:
        print('MISSING', need)
print('EQ refs', 'relax', '{{EQ:relax}}' in methods, 'q10', '{{EQ:q10}}' in methods, 'stock', '{{EQ:stock}}' in methods)
print('Mkm bad', re.findall(r'Mkm\[@.{0,20}\]', methods))
