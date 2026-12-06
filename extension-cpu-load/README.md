# PERIOD extension under background CPU load

**提交人 / Submitted by 殷雨婷（1240017048）与谭鸿请（1240026714）**

**Yuting Yin (1240017048) and Hongqing Tan (1240026714)**

This extension asks whether PERIOD still finds the same concurrency assertion, and how long a tester waits, when other processes compete for CPU time. It fixes `CS_reorder_4`, the binaries, inputs and search settings and changes only the number of background CPU processes. The recorded experiment ran on 6 December 2026.

The design, results, comparison with the paper, limitations and submission statement are documented below. The [Chinese result explanation](evidence/2026-12-06/结果说明.txt) records the same observations.

## Recorded results

Each of the 0, 2 and 4 process conditions has six independent paired rounds. Every round completed the search, explored 100 schedules and exposed the target assertion. All 18 first-assertion identifiers were checked against their raw search logs. No target timeouts or tool errors were recorded.

First-assertion elapsed time was **0.593923 ± 0.044998 s**, **0.915669 ± 0.421817 s** and **3.025354 ± 1.689523 s** for 0, 2 and 4 background processes respectively. Values are means ± sample standard deviations across six independent rounds per condition.

Under four background processes, waiting time increased by 409.38% relative to the idle condition. The same-load PERIOD/native invocation-time ratio decreased from **33.808 ± 1.244** to **13.047 ± 1.925**, while native latency increased more than PERIOD latency. Both absolute invocation latencies are provided in the CSVs. First-trigger schedule positions varied under load, including 52 and 57, while all idle runs first triggered at schedule 9.

![First-assertion time across six independent rounds](evidence/2026-12-06/first_bug_time.png)

![Same-condition invocation-time ratios](evidence/2026-12-06/slowdown.png)

## Environment and experimental protocol

- Host hardware was AMD Ryzen 9 8945HS, with 8 physical cores and 16 logical processors. The WSL2 backend was temporarily configured with four virtual CPUs shared by the target and all background processes.
- Linux kernel was `6.18.40.1-microsoft-standard-WSL2`. The official image contains Ubuntu 18.04.5, Clang/LLVM 10.0.0 and Python 3.6.9.
- The image is pinned to `wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc`. Its PERIOD commit is `b6f72a7b06d01ffa7114b640312873ec2578a5ea`.
- Depth was 3, schedule budget was 10,000, whole-search cap was 300 seconds and per-invocation timeout was 5 seconds. Each pair includes one PERIOD search and a batch of 20 native invocations.
- Each condition warms up for 10 seconds. Six round orders are `024`, `240`, `402`, `420`, `204`, `042`. Odd rounds run native first and even rounds run PERIOD first. Background processes remain active throughout each pair.
- Background processes run `yes` with output discarded. CPU counters are sampled once per second with phase labels. Measured warmup utilization means were 0.075%, 51.309% and 99.788%.
- The invocation metric includes process startup and launcher time. It uses the first invocation for each schedule identifier and excludes repeated invocations from the main ratio. Raw repeats remain in JSONL files. Compute each pair's PERIOD/native ratio first, then summarize the six ratios.
- The first-assertion clock starts immediately before launching the search. It includes search startup and preparation. Its endpoint is the returned invocation containing the target assertion, checked against the error-schedule filename in `search.log`.

The paper's Figure 7 concerns execution slowdown. These measurements use an explicit launcher-inclusive definition, a different host and a new background-load configuration. The figures provide an extension of that question under these conditions. All pairs belong to one session and one benchmark. CPU samples that cross phase boundaries are labeled at sample end, and short native phases sometimes have no dedicated one-second sample.

## Inspect and recompute the submitted evidence

From this directory, using Python 3.10 or newer on the analysis machine

```bash
python -m pip install -r requirements-analysis.txt
python scripts/analyze.py evidence/2026-12-06
```

Expected output includes `pairs.csv` with 18 pairs, `summary.csv` and `summary.json` with three conditions, `audit.json` with 18 successful raw-evidence checks, two PNG/PDF figures and the Chinese explanation. Reanalysis normally takes seconds. These files can be regenerated from committed raw logs without rerunning Docker.

Each `evidence/2026-12-06/formal/round_XX_loadY/` contains `condition.json`, `pair.json`, the native and PERIOD records, first-error schedule files, `cpu_samples.csv` and `cleanup.json`. Both pilot pairs are under `pilot/` and do not contribute to the formal statistics.

The three [result screenshots](evidence/2026-12-06/screenshots/) are Chrome captures of text derived from actual measurements after collection ended. Their HTML and text sources are included. `executed_scripts/` preserves exactly the scripts used during collection. `provenance/original-local-manifest.json` describes the original local archive, including excluded build products. `SHA256SUMS.json` covers this submitted package. The copy verification records hash matches for copied evidence.

## Run a new experiment

Use an x86-64 Linux Docker engine exposing exactly four CPUs, or Docker Desktop with a four-CPU WSL2 backend, and permission to run a privileged container. Keep unrelated workloads outside the test backend. Ensure Docker can execute the Linux image before starting.

On Windows/WSL2, back up the existing `%USERPROFILE%\.wslconfig` and set `processors=4` under its `[wsl2]` section. Stop active work before restarting WSL2 and Docker Desktop for this setting to take effect. Check `docker info --format '{{.NCPU}}'` returns `4`. Restore the previous configuration after collection. The recorded run used this approach because restricting a 16-CPU backend to CPU 0–3 caused `sched_setattr` to fail with `Operation not permitted`; those diagnostic records are included.

Fetch the pinned image, then use the script for your host

```bash
docker pull wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc
# Linux / Bash
bash scripts/run.sh
```

```powershell
# Windows PowerShell, from this directory
powershell -NoProfile -File scripts/run.ps1
# An alternative output location
powershell -NoProfile -File scripts/run.ps1 -OutputDirectory C:\experiment-output\cpu-load-run
```

The wrappers resolve paths from their own location and create a fresh timestamped `results/run_.../` directory by default. Inside the pinned image, `/workdir/PERIOD` is the upstream checkout, `/package` is the read-only submission and `/evidence` is the chosen writable output. The workflow builds the same benchmark, runs two feasibility pairs and then 18 formal pairs. On the recorded machine the successful session took approximately 6 minutes. Slower machines may need longer; each search has a 300-second cap. Expected completion is `COMPLETE 18 formal pairs and 2 pilot pairs` in `progress.log`.

Pilot failures stop formal collection and leave diagnostics in the output directory. The current orchestration script can reuse completed pairs when resuming the same container workspace. The foreground Docker invocation uses `--rm`, so container-local prepared state is discarded on exit; start a fresh output directory after such an exit. The launcher scripts were syntax-checked for this submission; the experimental workflow itself is supported by the preserved executed-script snapshots and complete recorded run. A second full run of the new host wrappers has not been performed.

After a run, recompute its output with `python scripts/analyze.py <output-directory>`. Reproduce plots and statistics from the newly generated records before comparing sessions.

## Sources and changes

- PERIOD by Cheng Wen and collaborators, [paper](https://wcventure.github.io/pdf/ICSE2022_PERIOD.pdf), [upstream repository](https://github.com/wcventure/PERIOD), MIT license reproduced in [LICENSE-UPSTREAM](LICENSE-UPSTREAM). Benchmark source is retained with its build log, source hash and the original image commit in the evidence.
- `scripts/rq3_worker.py` derives from this team's [historical RQ3 worker](https://github.com/yinyt0416/osLQYT/blob/94d1f1c0d4eef5022b3a72082c33880475fec2f5/RQ3-GitHub-results-20261120/scripts/rq3_worker.py). It supplies isolated preparation, native sampling and the per-call timing attachment.
- `scripts/rq3_timing.py` adds absolute monotonic timestamps, a search-launch reference clock and target-assertion/tool-error classification. `scripts/experiment.py` adds load generation, CPU sampling, counterbalanced paired rounds, cleanup and record preservation.
- `scripts/analyze.py` checks raw records, reconstructs all statistics and creates figures. The host launch scripts provide relocatable entry points for a new run.
- `diagnostics/` preserves the initial ASCII-locale failure and failed restricted-affinity attempt. They are excluded from the formal statistics. The successful run uses `LC_ALL=C.UTF-8` and `LANG=C.UTF-8`.

## Submission and assistance statement

This extension submission is jointly credited to **殷雨婷（1240017048）** and **谭鸿请（1240026714）**, following the submitter names provided for this upload. Existing RQ3 worker code remains credited to its original team source. The records do not establish a separate task allocation between the two named submitters.

AI assistance was used to prepare orchestration and analysis code, check the records and draft this supplementary documentation. Raw measurements were executed locally and are committed for inspection. The Git commit uses the submitting account's identity and includes both requested names and student IDs in its message.
