# RQ3 Extension: reorder scale sensitivity

Dataset version: `v1.0` (2026-11-29)

This directory is separate from the original RQ3 evidence. It evaluates how
PERIOD wall-clock time, slowdown, schedules, first-bug position, and peak RSS
change across `reorder_3`, `reorder_4`, `reorder_5`, `reorder_10`, and
`reorder_20`.

The base RQ3 protocol and conclusions remain unchanged. The extension uses the
same PERIOD image and `run_PDS.py`, depth 3, and a fixed schedule budget. Every
row is a paired native/PERIOD round measured by the same monotonic Python
wrapper; peak RSS is obtained from `RUSAGE_CHILDREN`.

Primary files after a run:

- `rq3_scale_rounds.csv`: all rounds, including timeouts and failures.
- `rq3_scale_summary.csv`: per-scale medians and completion counts.
- `logs/`: one native and one PERIOD log per round.
- `provenance/`: environment and exact run configuration.

Timeouts are retained as terminal observations and are not silently converted
to numeric slowdown values.
