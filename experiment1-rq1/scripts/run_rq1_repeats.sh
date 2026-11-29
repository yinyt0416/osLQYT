#!/bin/bash
# Run independent RQ1 repetitions without overwriting an earlier run.
set -euo pipefail

PACK_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FIRST_RUN="${1:-1}"
LAST_RUN="${2:-3}"
RUNS_OUT_DIR="${RUNS_OUT_DIR:-$PACK_ROOT/results/rq1_runs}"
IMAGE_REF="${PERIOD_IMAGE:-wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc}"

if ! [[ "$FIRST_RUN" =~ ^[0-9]+$ && "$LAST_RUN" =~ ^[0-9]+$ ]]; then
  echo "usage: $0 [first_run_number] [last_run_number]" >&2
  exit 2
fi
if [ "$FIRST_RUN" -gt "$LAST_RUN" ]; then
  echo "first run number must not exceed last run number" >&2
  exit 2
fi

for run_number in $(seq "$FIRST_RUN" "$LAST_RUN"); do
  run_id="run_${run_number}"
  run_dir="$RUNS_OUT_DIR/$run_id"
  if [ -e "$run_dir/rq1_summary.tsv" ]; then
    echo "ERROR: refusing to overwrite completed $run_dir" >&2
    exit 1
  fi
  mkdir -p "$run_dir"
  start="$(date -Is)"
  printf '%s\n' \
    "run_id=$run_id" \
    "start=$start" \
    "depth=${DEPTH:-3}" \
    "budget=${BUDGET:-10000}" \
    "timeout_s=${TIMEOUT_S:-480}" \
    "image_ref=$IMAGE_REF" > "$run_dir/run_metadata.txt"

  if RUN_DIR="$run_dir" bash "$PACK_ROOT/scripts/run_rq1.sh" all; then
    rc=0
  else
    rc=$?
  fi

  printf '%s\n' "end=$(date -Is)" "exit_code=$rc" >> "$run_dir/run_metadata.txt"
  if [ "$rc" -ne 0 ]; then
    exit "$rc"
  fi
done
