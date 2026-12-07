#!/bin/bash
set -euo pipefail
ROOT=/workspace/topic2_POC_MAOC/revision_2026-11-25
source "$ROOT/pipeline/env.sh"
LOG="$ROOT/logs/stage7_figures.log"
cd "$ROOT/pipeline/stage7/figures"
{
  echo "START $(date '+%Y-%m-%d %H:%M:%S %Z')"
  for s in 90_fig1.py 91_fig2.py 92_fig3.py 93_fig4.py 94_fig5.py 95_si_figs_a.py 96_si_figs_b.py; do
    echo "===== $s $(date '+%H:%M:%S') ====="
    $PY "$s"
  done
  echo "DONE $(date '+%Y-%m-%d %H:%M:%S %Z')"
  ls -lh "$ROOT/figures_v3/main" "$ROOT/figures_v3/si"
} >> "$LOG" 2>&1
