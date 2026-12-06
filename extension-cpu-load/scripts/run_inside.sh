#!/usr/bin/env bash
set -euo pipefail
test "$(nproc)" = 4 || { echo 'Expected a four-CPU Linux backend'; exit 2; }
cp /package/scripts/experiment.py /tmp/experiment.py
cp /package/scripts/rq3_worker.py /tmp/rq3_worker.py
cp /package/scripts/rq3_timing.py /tmp/rq3_timing.py
python3 -m py_compile /tmp/experiment.py /tmp/rq3_worker.py /tmp/rq3_timing.py
python3 -u /tmp/experiment.py 2>&1 | tee -a /evidence/console.log
