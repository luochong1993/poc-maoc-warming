# Area accounts (0–30 cm mineral domain)

These identities were checked against `covariates/domain_mask_0p5.parquet` and `summaries/strata_definition_and_capacity.csv` (Stage 7 verification, 2026-12-01). They are properties of the frozen domain, not of the no-BD retrain, and will be restated in the V2 SI.

## Three area totals that appear in the text

1. **Geometric domain area** — 110.000634 Mkm² (47,808 cells at 0.5°). This is the area used for the global stock integral and for climate-zone and HM/LM-allveg integrals: every cell contributes `stock × cell_area`.
2. **Vegetation-weighted area** — 93.073370 Mkm² = Σ (sum of the five land-cover fractions × cell area). Used for area-weighted fPOC and for vegetation-weighted diagnostics.
3. **Five land-cover class area, HM+LM only** — 92.076034 Mkm² (HM 71.117 + LM 20.959). This is the land-use budget denominator in SI Fig. 10b: (land-cover fraction / 100) × cell area, summed over Forest, Shrubland, Grassland, Cropland, and Tundra, and only over cells that have a mineral class (HM or LM).

## Closing the 110 Mkm² identity

- High-MAOC-affinity (HM) geometric area 86.993159 + low-affinity (LM) 21.693529 + **unclassified mineral class 1.313947** = 110.000634 Mkm².
- The 1.314 Mkm² is land that is inside the mineral 0–30 cm domain but lacks an Ito & Wagai mineral-class assignment. It is **not** dropped from the global 110 Mkm² carbon integral.
- Inside classified (HM+LM) cells, the residual land-cover fraction (bare/water/snow and other non-modelled classes) is 15.876 (HM) + 0.734 (LM) = 16.611 Mkm².
- 92.076 (five land-use classes, HM+LM) + 16.611 (residual fraction in classified cells) + 1.314 (unclassified mineral class) = 110.001 Mkm² (rounding).
- 93.073 − 92.076 = 0.997 Mkm² ≈ vegetation in the unclassified-mineral cells, which is included in the vegetation-weighted total but not in the HM+LM land-use rows.

**Nothing in the 1.3 or ~17 Mkm² remainder is silently omitted from the global 110 Mkm² integral.** Global, climate-zone, and HM/LM-allveg stock totals use geometric cell area. Land-use rows use vegetated-fraction area only, which is why they do not sum to 110 Mkm².
