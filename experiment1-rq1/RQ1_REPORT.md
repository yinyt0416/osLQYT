# RQ1: Improvement of the Parallel Scheduler

## Introduction and claim

PERIOD models concurrent executions as bounded sequences of periods. Its serialized scheduler must include every relevant thread in a serialized schedule, while the parallel scheduler serializes only selected threads and leaves others to run in parallel. The tested claim, corresponding to RQ1 and Table 2 of the paper, is:

> For programs with more than two threads, PERIOD's parallel scheduler substantially reduces the explored schedule space relative to Serial while retaining bug-finding ability.

This reproduction evaluates that claim on eight SCTBench subjects: account, lazy01, reorder_3, twostage, reorder_4, bluetooth_driver, wronglock_3, and token_ring.

## Reproduction setup

Each subject was tested in Period and Serial mode with bug-depth bound 3, schedule budget 10,000, and per-invocation timeout 480 seconds. Three independent repetitions were performed. The metrics follow Table 2:

- schedules to first bug;
- total schedules explored;
- buggy schedules, represented by `errors` in the generated summaries.

The official PERIOD container supplies Ubuntu 18.04.5, GCC 7.5.0, and Clang/LLVM 10.0.0, matching the paper's software versions. The image is pinned to digest `sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc`.

The host uses an AMD Ryzen 9 8945HS and a WSL2 kernel rather than the paper's Intel Xeon Silver 4214 native-Linux host. The complete snapshot is in `ENVIRONMENT.md`; all deviations and their likely effects are in `evidence/deviations.tsv`.

## Results

All 48 subject-mode invocations completed with `BUGS_OK`, and every summary schedule count was independently matched against its raw log.

The complete mean ± sample-standard-deviation results are in `evidence/rq1_stats.tsv`. The paper comparison, including absolute and relative differences, is in `evidence/paper_vs_ours.tsv`.

### Total schedule space

Total schedule counts reproduced the paper exactly for 15 of 16 subject-mode combinations:

| Subject | Paper Period | Paper Serial | Ours Period (mean ± SD) | Ours Serial (mean ± SD) | Ours reduction |
|---|---:|---:|---:|---:|---:|
| account | 65 | 136 | 65.000 ± 0.000 | 136.000 ± 0.000 | 52.206% |
| bluetooth_driver | 205 | 205 | 206.667 ± 2.887 | 205.000 ± 0.000 | -0.813% |
| lazy01 | 39 | 60 | 39.000 ± 0.000 | 60.000 ± 0.000 | 35.000% |
| reorder_3 | 27 | 30 | 27.000 ± 0.000 | 30.000 ± 0.000 | 10.000% |
| reorder_4 | 100 | 384 | 100.000 ± 0.000 | 384.000 ± 0.000 | 73.958% |
| token_ring | 232 | 2424 | 232.000 ± 0.000 | 2424.000 ± 0.000 | 90.429% |
| twostage | 33 | 33 | 33.000 ± 0.000 | 33.000 ± 0.000 | 0.000% |
| wronglock_3 | 172 | 1320 | 172.000 ± 0.000 | 1320.000 ± 0.000 | 86.970% |

For bluetooth_driver Period, the result was 206.667 ± 2.887 rather than the paper's 205 because one repetition explored 210 schedules while the other two explored 205.

For the six selected programs with more than two threads, the measured Period reductions relative to Serial were:

- account: 52.206%;
- lazy01: 35.000%;
- reorder_3: 10.000%;
- reorder_4: 73.958%;
- wronglock_3: 86.970%;
- token_ring: 90.429%.

These percentages match the reductions calculated from the paper's Table 2 values. The two-thread twostage subject showed no reduction, also matching the paper. The generated visualization is `evidence/rq1_schedule_counts.svg`.

![Mean explored schedules](evidence/rq1_schedule_counts.svg)

### First bug and buggy schedules

Most first-bug positions matched Table 2 exactly. Three first-bug differences were observed:

- account: 10.000 ± 0.000 versus the paper's 2;
- lazy01: 6.000 ± 1.732 versus 3;
- reorder_4 Serial: 47.000 ± 0.000 versus 37.

The largest buggy-schedule discrepancy was wronglock_3 Serial: 468.000 ± 0.000 versus the paper's 265, a 76.604% increase. Nevertheless, its total schedule count (1320) and first-bug position (26) both matched the paper. Smaller discrepancies occurred for bluetooth_driver, token_ring, twostage, and lazy01. These differences show that buggy-schedule frequency and first discovery order are more environment-sensitive than the bounded total schedule space.

## Discrepancy analysis

The strongest reproduced evidence is the total explored schedule count. It is deterministic for nearly all selected configurations and reproduces the paper's large reductions on four-thread subjects.

The available evidence does not establish a single cause for the first-bug and buggy-schedule differences. Plausible factors include the different CPU/kernel environment and the fact that the runnable official image contains PERIOD commit `b6f72a7...`, while the separately recorded repository reference is `cb8deb9...`. Because no controlled run changes only one of these factors, attributing the discrepancies to either factor would be speculation.

The first-bug metric gives a narrower result than the total schedule metric. Among the six selected subjects with more than two threads, Period found the first bug earlier than Serial for `reorder_3`, `reorder_4`, `token_ring`, and `wronglock_3`, but later for `account` (10 versus 4) and `lazy01` (6.000 ± 1.732 versus 4). Thus, the paper's stronger statement that Period always reaches the first bug in fewer schedules is not reproduced on this subset, even though the schedule-space reduction is reproduced. These values are recomputed and checked against the per-run logs by `scripts/analyze_rq1.py`.

The bluetooth_driver Period run that explored 210 schedules is retained rather than discarded. Its summary count equals the raw log count, so it is treated as observed run-to-run variation.

## Claim judgment

**Judgment: supported for the selected subset.**

All six selected subjects with more than two threads required fewer Period schedules than Serial schedules. The largest reproduced reductions were 90.429% for token_ring, 86.970% for wronglock_3, and 73.958% for reorder_4. The total schedule counts and reduction percentages match Table 2 except for the small bluetooth_driver Period variation.

This is not a complete reproduction of the paper-wide result. Only 8 of the paper's 36 SCTBench programs were tested, and three repetitions were used instead of ten. Therefore, this experiment cannot validate the paper's aggregate result that Period reports 38 bugs while Serial reports 30.

## Conclusion

On the selected eight-program subset, RQ1 is reproduced: PERIOD's parallel scheduler substantially reduces schedule space for programs with more than two threads, while two-thread cases show little or no reduction.

## Traceability

- Per-run summaries and logs: `evidence/runs/run_1` through `run_3`
- All 48 observations: `evidence/rq1_all_runs.tsv`
- Mean ± sample standard deviation: `evidence/rq1_stats.tsv`
- Paper vs. Ours calculations: `evidence/paper_vs_ours.tsv`
- Reduction calculations: `evidence/rq1_schedule_reduction.tsv`
- Paper values: `evidence/paper_table2_rq1.tsv`
- Rebuild command: `python3 scripts/analyze_rq1.py`

## Contribution and tool-use statement

Yuting Yin (1240017048) prepared the RQ1 runner corrections, executed the three-run experiment, validated the logs, and organized the RQ1 evidence and analysis. Automated tools were used to assist code review, data aggregation, visualization, and drafting; all commands, generated values, and conclusions were checked against the committed raw logs and the cited paper.

## References

1. Cheng Wen, Mengda He, Bohao Wu, et al. "Controlled Concurrency Testing via Periodical Scheduling." ICSE 2022.
2. PERIOD artifact: <https://github.com/wcventure/PERIOD>
3. PERIOD experimental results: <https://sites.google.com/view/period-cct/experimental-results>
