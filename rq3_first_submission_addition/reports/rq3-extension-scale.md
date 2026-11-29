# RQ3 Extension: scale sensitivity of the reorder family

## Purpose

This experiment extends, but does not replace, the original RQ3 runtime-overhead
reproduction. It introduces a controlled scale axis by running the related
`reorder_n` subjects with `n = 3, 4, 5, 10, 20`. The README examples show that
`n` is also the number of scheduled thread IDs in the generated interleavings.

## Protocol

- PERIOD image: the same local `period:latest` image used by the base RQ3 run.
- Search: `run_PDS.py -y -d 3 -f 10000`.
- Terminal budget: 60 seconds per PERIOD round.
- Repetitions: five paired native/PERIOD rounds per scale.
- Timing: one monotonic wrapper for both native and PERIOD end-to-end wall time.
- Additional observations: peak child RSS, completed schedules, first bug
  schedule, observed error events, exit status, and complete raw logs.
- Timeout policy: timeout rounds remain terminal observations. They are not
  treated as completed runs and are excluded from ordinary slowdown summaries.

## Results

| Subject | Threads | Completed | Native median | PERIOD median | Slowdown median | Schedules median | First bug median |
|---|---:|---:|---:|---:|---:|---:|---:|
| reorder_3 | 3 | 5/5 | 1.035 s | 1.712 s | 1.65x | 27 | 6 |
| reorder_4 | 4 | 5/5 | 1.033 s | 4.864 s | 4.75x | 100 | 9 |
| reorder_5 | 5 | 5/5 | 1.032 s | 11.674 s | 11.31x | 225 | 12 |
| reorder_10 | 10 | 0/5 | 1.038 s | >60 s | censored, >57.8x | 1,428 | 27 |
| reorder_20 | 20 | 0/5 | 1.064 s | >60 s | censored, >56.4x | 135 | 39 |

The peak RSS median stayed close to 30 MB at every scale. Memory was therefore
not the limiting resource in this run; the observed boundary was wall-clock
completion under the fixed budget.

## Interpretation

The controlled family exposes a clear transition. PERIOD completes all rounds
for three to five threads, while median slowdown rises from 1.65x to 11.31x and
the completed search grows from 27 to 225 schedules. At ten and twenty threads,
none of the five rounds completes within 60 seconds. These timeout rounds still
find the target assertion: the median first-bug positions are schedules 27 and
39 respectively. Thus, defect exposure remains possible after full enumeration
has become budget-limited.

`reorder_20` completes fewer schedules than `reorder_10` in the same time budget
(median 135 versus 1,428), showing that per-schedule cost also increases with
the number of threads. This is stronger evidence than a cross-subject slowdown
table because the benchmark family varies a controlled structural parameter.

The supported conclusion is limited and conditional: PERIOD scales adequately
for full exploration through `reorder_5` under this configuration, while the
completion boundary lies between five and ten threads for a 60-second budget.
The experiment does not establish an asymptotic complexity law, and timeout
slowdowns are lower bounds rather than measured completed-run ratios.

## Evidence

- `results/rq3/extension/formal/rq3_scale_rounds.csv`: all 25 paired rounds.
- `results/rq3/extension/formal/rq3_scale_summary.csv`: primary aggregate table.
- `results/rq3/extension/formal/logs/`: build and per-round raw logs.
- `results/rq3/extension/formal/provenance/`: environment and configuration.
- `results/rq3/extension/pilot/`: one-round, 30-second preflight evidence only.

## Reproduction

Copy the measurement wrapper and runner into the existing PERIOD container:

```bash
docker cp scripts/extension/measure_exec.py period-rq3:/tmp/measure_exec.py
docker cp scripts/extension/run_scale_extension_inside.sh period-rq3:/tmp/run_scale_extension_inside.sh
docker exec \
  -e 'SCALES=3 4 5 10 20' \
  -e REPEATS=5 \
  -e TIMEOUT_S=60 \
  -e BUDGET=10000 \
  -e OUT_DIR=/tmp/rq3-scale-formal \
  period-rq3 bash /tmp/run_scale_extension_inside.sh
```

Then copy the directory out and run `summarize_scale_extension.py` against
`rq3_scale_rounds.csv`.
