#!/usr/bin/env bash
# Wait for 63, then compile V3 numbers. Never writes to V1 summaries/, models/, proj_revision/.
set -euo pipefail
REV=/workspace/topic2_POC_MAOC/revision_2026-11-25
cd "$REV"
source pipeline/env.sh
export PYTHONUNBUFFERED=1
LOG=$REV/logs/stage7_after63.log
PID63=$(cat "$REV/logs/stage7_63.pid")
echo "WAIT 63 pid=$PID63 $(date)" | tee -a "$LOG"
# If 63 is still running, wait. If already gone, check log.
if kill -0 "$PID63" 2>/dev/null; then
  while kill -0 "$PID63" 2>/dev/null; do sleep 60; done
fi
# 63 may have been a child; also wait any leftover
sleep 2
if pgrep -f '63_stream_project_nobd.py' >/dev/null; then
  echo "63 still listed in pgrep, waiting" | tee -a "$LOG"
  while pgrep -f '63_stream_project_nobd.py' >/dev/null; do sleep 60; done
fi
echo "63 process ended $(date)" | tee -a "$LOG"
if ! grep -q 'wrote projection_summary\|DONE\|wall' "$REV/logs/stage7_63.log"; then
  # accept several possible end markers; inspect tail
  echo "WARNING: no obvious success marker; tail follows" | tee -a "$LOG"
  tail -30 "$REV/logs/stage7_63.log" | tee -a "$LOG"
  # proceed only if member_budgets exist
fi
if [[ ! -s "$REV/summaries_v3/member_budgets.csv" && ! -s "$REV/summaries_v3/member_budgets_partial.csv" ]]; then
  echo "FAIL: no member_budgets in summaries_v3; not starting compilers" | tee -a "$LOG"
  exit 1
fi
run() {
  echo "=== START $* $(date) ===" | tee -a "$LOG"
  $PY "$@" >> "$LOG" 2>&1
  echo "=== DONE $* $(date) ===" | tee -a "$LOG"
}
run pipeline/stage7/65_post_aggregate_v3.py
run pipeline/stage7/70_fix_zone_budgets_v3.py
run pipeline/stage7/76_bcc_15v16_v3.py
run pipeline/stage7/80_derived_numbers_v3.py
run pipeline/stage7/72_relaxation_v3.py
run pipeline/stage7/64_compile_numbers_v3.py
run pipeline/stage7/69_strata_boot_v3.py
run pipeline/stage7/74_strata_aggregate_v3.py
echo "ALL AFTER-63 DONE $(date)" | tee -a "$LOG"
echo "- $(date '+%F %H:%M %Z') after-63 chain finished (65,70,76,80,72,64,69,74)." >> "$REV/logs/stage7_progress.md"
