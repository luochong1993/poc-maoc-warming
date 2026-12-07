# Gate D smoke-test plan (written, not executed in Stage 2)

Status: NOT RUN. Stage 2 stops at diagnostic reports.

Reasons not to start even a 2-fold / 2-boot / 1-GCM timing test this round:

1. Primary high-quality set (preset 1e-3 ambiguity-aware identity) is 2829 mineral 0–30 rows, versus 3272 under an exact 1e-6 assignment. That choice is a parent/user scientific decision, not something a smoke test should freeze.
2. True 15–30 cm interval support is 5 rows / 5 sites / 1 publication. A mid-point 0–30 model would hide this. The interval-weighted covariate path is started but not a frozen training table.
3. ISRaD boreal paired light+heavy 14C: 4 studies. Independent regional tau must not be fitted. Realized-fraction timing is not ready for even a toy GCM projection that could be mistaken for a result.
4. Allowed smoke test must not write to legacy `figures/` or `numbers.json`. A new pipeline that respects that contract is not yet implemented.

If later authorized, the smoke test must:

- Use only `/workspace/topic2_POC_MAOC/revision_2026-11-25/env/.venv`.
- Read HQ tables from `observations/`, covariates from `covariates/`.
- Write exclusively under `revision_2026-11-25/pipeline/smoke/`.
- Caps: ≤2 site-grouped folds, ≤2 paired site bootstraps, ≤1 GCM, no full spatial-block CV, no 16-member projection, no realized-fraction claim.
- Log wall time per step only.
- Delete or clearly mark any model JSON so it cannot be reused as a result.

