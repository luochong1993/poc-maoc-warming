# Global POC / MAOC warming commitment — analysis code

Scripts for a global study of particulate organic carbon (POC) and mineral-associated organic carbon (MAOC) stock changes in 0–30 cm mineral soils under 1.5 / 2 / 3 / 4 °C of warming (SSP5-8.5 CMIP6 ensemble), including committed versus realized loss and the apparent mineral-carbon deficit.

**This repository contains analysis, figure, and manuscript-build code plus small curated tables. It does not include raw climate rasters, SoilGrids layers, CMIP6 monthly fields, projection ensembles, or binary manuscript/figure packages.** Those must be obtained from the original providers or regenerated locally. Manuscript Word files (V10) are stored separately (Google Drive), not here.

Default paths in the scripts point at `/workspace/topic2_POC_MAOC/revision_2026-11-25/`. On another machine, set that root (see `pipeline/revutil.py` and `pipeline/stage7/s7_config.py`) or symlink your data layout to match.

## Layout

| Path | Contents |
|------|----------|
| `pipeline/` | End-to-end Stage 4–7 scripts (training, bootstrap, projection streaming, budgets, radiocarbon τ, relaxation, AOA, figures). `stage7/` is the final no-bulk-density chain. |
| `manuscript_v3/` | Markdown parts, build scripts (`build_docs_v3.py`, `md2docx_v3.py`, …), number provenance. No `output_docs/` Word binaries. |
| `models_v3/` | Final full-sample XGBoost JSON models (POC / MAOC). |
| `observations/` | Curated Sun et al. high-quality mineral 0–30 cm tables and Gate-B summaries. |
| `covariates/` | Frozen training tables, predictor schema, and 0.5° grid/domain parquet used by the pipeline. |
| `summaries_v3/` | Compiled Bootstrap × GCM headline numbers and strata aggregates. |
| `validation_v3/` | Cross-validation metrics, fold assignments, GAM / joint-climate checks (no PNGs). |
| `design/`, `audit/`, `cleanups/` | Design notes, readonly audits, text cleanups. |
| `env/` | Locked package list (`requirements.lock.txt`) and environment probe JSON. |
| `STAGE*_REPORT.md`, `CHANGELOG.md` | Revision history for this working tree. |

Excluded on purpose: `sources/` (~800 MB raw downloads), `ensembles_v3/`, `proj_revision_v3/`, `figures_v3/`, Drive upload folders, virtualenvs.

## Environment

Python 3.13 recommended. Locked pins:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` matches `env/requirements.lock.txt` except the optional CUDA NCCL pin. System libraries for `rasterio` / `cartopy` (GDAL, GEOS, PROJ) may be required. Docx build needs `python-docx` (already pinned).

## Typical run order (Stage 7 final chain)

1. Freeze covariates / training table (`pipeline/40_*.py`, …) if rebuilding from raw providers.
2. Train + profile-grouped CV without SoilGrids bulk density: `pipeline/stage7/61_train_cv_gam_nobd.py`, `62_paired_bootstrap_nobd.py`.
3. Stream projections and aggregate: `63_stream_project_nobd.py` → `65_post_aggregate_v3.py` → `64_compile_numbers_v3.py`.
4. Strata, radiocarbon, relaxation, AOA / robustness: `69_*`, `71*`, `72*`, `74_*`, `80_*`, …
5. Figures: `pipeline/stage7/figures/run_all.sh` (writes under a local `figures_v3/` you create).
6. Manuscript numbers → docx: `manuscript_v3/build_numbers_v3.py`, `build_docs_v3.py`.

Cross-validation is **profile-grouped random folds**, not spatial block CV (per study design). Headline statistics are Bootstrap × GCM medians.

## Data you must supply yourself

- Paired POC/MAOC observations: Sun et al. (2026) *Nat Commun* compilation (and Liu et al. 2025 where used for SI robustness).
- Fraction radiocarbon: ISRaD (official release; see audit notes).
- Climate: WorldClim 2.1 baselines; CMIP6 bioclim / GWL timing (Hauser et al.) as used in the pipeline.
- Soil properties: SoilGrids 2.0; land-cover fractions (EarthEnv); clay mineralogy (Ito & Wagai) if regenerating capacity layers.

Derived ensemble member budgets and full projection grids are **not** in this repo; regenerate with the Stage-7 scripts or obtain the authors’ deposit after publication. Do not treat any placeholder in `manuscript_v3/parts/availability.md` as a live DOI.

## Licence / citation

Code is provided for research reproducibility by the study authors. Cite the eventual peer-reviewed article when available. Do not invent a repository DOI for manuscript Data availability until one is minted.
