import csv, json, collections
H = '/workspace/topic2_POC_MAOC/revision_2026-11-25/manuscript_v3/'
used = json.load(open(H + 'derived/used_keys.json'))
parts = collections.defaultdict(set)
for k, p in used: parts[k].add(p)
rows = {r['key']: r for r in csv.DictReader(open(H + 'number_provenance_v3.csv'))}
miss = [k for k in parts if k not in rows]
L = ["# Number provenance for Main text v2 and SI v2 (V3 pipeline)", "",
     "Every number in Main_text_v2 and Supplementary_Information_v2 was filled from `placeholders_v3.json`, written by `build_numbers_v3.py` from script outputs only. Projected values are pooled bootstrap × GCM medians (95% intervals); baseline stocks come from the full-data models. Keys starting `V1_` are the earlier with-bulk-density configuration, used only for the Supplementary Note 7 / Table 10 comparison. Suffixes: none = absolute median for global losses (signed for subsets); `_S` signed; `_CI` signed 95% interval; `_ABSCI` absolute 95% interval.", "",
     f"Keys used: {len(parts)} (of {len(rows)} in the CSV); keys used but missing from the CSV: {len(miss)}. Full table: `number_provenance_v3.csv`.", "",
     "| Key | Text value | Source file | Pointer | Used in |", "|---|---|---|---|---|"]
for k in sorted(parts):
    r = rows.get(k, {})
    L.append(f"| {k} | {r.get('text', '?')} | {r.get('source', '?')} | {r.get('pointer', '?').replace('|', '/')} | {', '.join(sorted(parts[k]))} |")
open(H + 'number_provenance_v3.md', 'w').write("\n".join(L) + "\n")
print('prov rows', len(parts), 'missing', miss)
