# PERIOD RQ1 Reproduction: Parallel vs. Serialized Scheduling

This directory reproduces a scoped part of RQ1 from *Controlled Concurrency Testing via Periodical Scheduling* (ICSE 2022): whether PERIOD's parallel scheduler reduces the explored schedule space compared with its serialized scheduler.

The experiment covers eight SCTBench subjects. It uses the paper's depth bound of 3 and schedule budget of 10,000. Three independent runs are retained, and all reported values are traceable to committed logs.

## Claim and source

The tested claim is:

> For programs with more than two threads, PERIOD's parallel scheduler can substantially reduce the schedule space relative to Serial while still exposing the concurrency bug.

The claim and paper values come from Table 2 and Section 4.2 of the paper:

- Paper: <https://wcventure.github.io/pdf/ICSE2022_PERIOD.pdf>
- Artifact: <https://github.com/wcventure/PERIOD>
- Experimental-results page: <https://sites.google.com/view/period-cct/experimental-results>

Paper reference values used by the analysis are recorded in `evidence/paper_table2_rq1.tsv`.

## Fixed environment

The experiment uses the official PERIOD image pinned by digest:

```text
sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc
```

The container provides Ubuntu 18.04.5, GCC 7.5.0, Clang/LLVM 10.0.0, and Python 3.6.9. See `ENVIRONMENT.md` for the complete host/container snapshot and `evidence/deviations.tsv` for every known difference from the paper.

## Requirements

- Linux x86-64 or Docker Desktop with the Linux/WSL2 backend
- Docker Engine
- Permission to run privileged containers
- Python 3.6 or later for analysis
- Approximately 10–15 minutes per repetition on the documented machine

Obtain and pin the image:

```bash
docker pull wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc
docker image inspect wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc --format '{{json .RepoDigests}}'
```

The final command must include the digest shown above before results are compared. `.Id` is an image config ID; use `RepoDigests` for the pulled manifest digest.

## Run one repetition

From this directory:

```bash
bash run_queue.sh rq1
```

The default output is `results/rq1/`. A successful summary contains 16 rows: Period and Serial for each of eight subjects. Every row should finish with `OK` or `BUGS_OK`.

## Run independent repetitions

The repeat wrapper refuses to overwrite an existing completed run:

```bash
bash scripts/run_rq1_repeats.sh 1 3
```

Generated runs are written to `results/rq1_runs/run_1` through `run_3`. The three reviewed runs used in this submission are retained under `evidence/runs/`.

## Rebuild the analysis

```bash
python3 scripts/analyze_rq1.py
```

The script validates 48 summary rows against 48 raw logs and generates:

- `evidence/rq1_all_runs.tsv`: all per-run observations
- `evidence/rq1_stats.tsv`: mean and sample standard deviation
- `evidence/paper_vs_ours.tsv`: Paper vs. Ours differences
- `evidence/rq1_schedule_reduction.tsv`: Period-vs-Serial reduction
- `evidence/rq1_schedule_counts.svg`: schedule-space visualization

## Metric definitions

- `first_bug_sched`: schedules explored up to and including the first detected buggy schedule
- `schedules`: total schedules explored
- `errors`: explored schedules that exhibited the bug; this corresponds to the paper's "buggy schedules"
- `duration_s`: scheduler invocation wall-clock time, reported for reproducibility but not used as the primary RQ1 comparison

## Expected key results

The deterministic total schedule counts should include:

- `CS_reorder_3`: Period 27, Serial 30
- `CS_reorder_4`: Period 100, Serial 384
- `CS_bluetooth_driver`: Period 205/205/210 across the three runs; Serial 205 in every run
- `CS_wronglock_3`: Period 172, Serial 1320
- `CS_token_ring`: Period 232, Serial 2424

The exact first-bug and buggy-schedule counts may vary between repetitions, so the report uses mean ± sample standard deviation.

## Directory layout

```text
scripts/                 runners, Serial wrapper, repeat and analysis scripts
subjects/                fixed eight-subject manifest
evidence/runs/           three independent summaries and raw logs
evidence/*.tsv           references, aggregate statistics and comparisons
evidence/*.svg           generated figure
ENVIRONMENT.md           reproducibility snapshot
RQ1_REPORT.md            English RQ1 report section
RQ1_GIT_NOTE.md          contribution and Git submission note
```

## Code provenance and modifications

- Upstream project: `wcventure/PERIOD`, MIT License
- PERIOD commit embedded in the official image: `b6f72a7b06d01ffa7114b640312873ec2578a5ea`
- Separately recorded repository reference: `cb8deb9a176e5bb292d70d46557dd61dc0e98069`
- `scripts/run_Serial.py`: based on upstream scheduling code, with the image-compatible `c_uint16` shared-memory ABI and corrected Serial relative-depth semantics
- `scripts/run_rq1_inside.sh`: builds subjects, runs both modes, and counts ordinary and prefix-derived schedules
- `scripts/run_rq1.sh` and `scripts/run_rq1_repeats.sh`: container entry points with non-overwriting output directories
- `scripts/analyze_rq1.py`: validation, statistics, comparison, and SVG generation

## Scope and limitations

This is an eight-program subset of the paper's 36-program SCTBench evaluation and uses three repetitions rather than the paper's ten. It can test the schedule-space claim on the selected subjects, but it cannot reproduce the paper-wide total of 38 bugs for Period versus 30 for Serial. Timing is not compared directly with the paper because the host hardware and kernel differ.
