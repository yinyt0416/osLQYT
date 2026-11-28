#!/bin/bash
set -u

ROOT_DIR=${ROOT_DIR:-/workdir/PERIOD}
OUT_DIR=${OUT_DIR:-/tmp/rq3-scale-extension}
SCALES=${SCALES:-"3 4 5 10 20"}
REPEATS=${REPEATS:-5}
TIMEOUT_S=${TIMEOUT_S:-60}
BUDGET=${BUDGET:-10000}
DEPTH=${DEPTH:-3}
MEASURE_PY=${MEASURE_PY:-/tmp/measure_exec.py}

mkdir -p "$OUT_DIR/logs" "$OUT_DIR/provenance"
CSV="$OUT_DIR/rq3_scale_rounds.csv"
echo "subject,scale,repeat,native_wall_s,native_max_rss_kb,period_wall_s,period_max_rss_kb,slowdown_wall,schedules_completed,first_bug_schedule,errors,status,period_exit_code,timeout_s,budget,depth" > "$CSV"

date -Is > "$OUT_DIR/provenance/run_started_at.txt"
uname -a > "$OUT_DIR/provenance/uname.txt"
python3 --version > "$OUT_DIR/provenance/python.txt" 2>&1 || true
printf 'SCALES=%s\nREPEATS=%s\nTIMEOUT_S=%s\nBUDGET=%s\nDEPTH=%s\n' \
  "$SCALES" "$REPEATS" "$TIMEOUT_S" "$BUDGET" "$DEPTH" \
  > "$OUT_DIR/provenance/config.txt"

field_value() {
  local key=$1 file=$2
  awk -F= -v key="$key" '$1 == key { print $2 }' "$file" 2>/dev/null | tail -1
}

first_bug_schedule() {
  awk '
    /test [0-9]+:/ {
      if (match($0, /test [0-9]+:/)) {
        value=substr($0, RSTART+5, RLENGTH-6)
      }
    }
    /\[Error Found\]/ { print value; exit }
  ' "$1"
}

for scale in $SCALES; do
  subject="reorder_${scale}"
  dir="$ROOT_DIR/evaluation/CS/$subject"
  bin="${subject}_bad"
  build_log="$OUT_DIR/logs/${subject}--build.log"

  if [ ! -d "$dir" ]; then
    for repeat in $(seq 1 "$REPEATS"); do
      echo "$subject,$scale,$repeat,NA,NA,NA,NA,NA,0,NA,0,MISSING_SUBJECT,NA,$TIMEOUT_S,$BUDGET,$DEPTH" >> "$CSV"
    done
    continue
  fi

  (
    cd "$dir"
    ./cleanDIR.sh || true
    ./build.sh
  ) > "$build_log" 2>&1
  build_rc=$?
  if [ "$build_rc" -ne 0 ] || [ ! -x "$dir/$bin" ]; then
    for repeat in $(seq 1 "$REPEATS"); do
      echo "$subject,$scale,$repeat,NA,NA,NA,NA,NA,0,NA,0,FAIL_BUILD,$build_rc,$TIMEOUT_S,$BUDGET,$DEPTH" >> "$CSV"
    done
    continue
  fi

  for repeat in $(seq 1 "$REPEATS"); do
    native_log="$OUT_DIR/logs/${subject}--r${repeat}--native.log"
    native_time="$OUT_DIR/logs/${subject}--r${repeat}--native.time"
    period_log="$OUT_DIR/logs/${subject}--r${repeat}--period.log"
    period_time="$OUT_DIR/logs/${subject}--r${repeat}--period.time"

    cd "$dir"
    rm -rf out_* >/dev/null 2>&1 || true
    ipcrm -M 1111 >/dev/null 2>&1 || true

    python3 "$MEASURE_PY" --output "$native_time" -- \
      timeout -k 2 30 "./$bin" > "$native_log" 2>&1 || true
    native_wall=$(field_value wall_s "$native_time")
    native_rss=$(field_value max_rss_kb "$native_time")
    native_wall=${native_wall:-NA}
    native_rss=${native_rss:-NA}

    rm -rf out_* >/dev/null 2>&1 || true
    ipcrm -M 1111 >/dev/null 2>&1 || true
    python3 "$MEASURE_PY" --output "$period_time" -- \
      timeout -k 10 "$TIMEOUT_S" python3 -u "$ROOT_DIR/tool/DBDS/run_PDS.py" \
        -y -d "$DEPTH" -f "$BUDGET" "./$bin" > "$period_log" 2>&1
    period_rc=$?

    period_wall=$(field_value wall_s "$period_time")
    period_rss=$(field_value max_rss_kb "$period_time")
    period_wall=${period_wall:-NA}
    period_rss=${period_rss:-NA}
    schedules=$(grep -cE 'test [0-9]+:' "$period_log" 2>/dev/null || true)
    schedules=${schedules:-0}
    first_bug=$(first_bug_schedule "$period_log")
    first_bug=${first_bug:-NA}
    errors=$(grep -oE 'Total Error Interleavings: [0-9]+' "$period_log" 2>/dev/null | tail -1 | grep -oE '[0-9]+$' || true)
    if [ -z "$errors" ]; then
      errors=$(grep -c '\[Error Found\]' "$period_log" 2>/dev/null || true)
    fi
    errors=${errors:-0}

    status=OK
    if [ "$period_rc" -eq 124 ]; then
      status=TIMEOUT
    elif [ "$period_rc" -ne 0 ]; then
      status=ERROR
    elif ! grep -q 'End Testing!' "$period_log"; then
      status=INCOMPLETE
    fi

    slowdown=NA
    if awk -v n="$native_wall" -v p="$period_wall" 'BEGIN { exit !(n+0 > 0 && p+0 >= 0) }'; then
      slowdown=$(awk -v n="$native_wall" -v p="$period_wall" 'BEGIN { printf "%.4f", p/n }')
    fi

    echo "$subject,$scale,$repeat,$native_wall,$native_rss,$period_wall,$period_rss,$slowdown,$schedules,$first_bug,$errors,$status,$period_rc,$TIMEOUT_S,$BUDGET,$DEPTH" | tee -a "$CSV"
  done
done

date -Is > "$OUT_DIR/provenance/run_finished_at.txt"
echo "RQ3 scale extension complete: $CSV"
