# PERIOD RQ3 Runtime Overhead and Search Depth Extension

Yuchen Li / 李雨辰 / 1240016951 · 29 November 2026

## Overview

This submission combines the previously committed nine-program RQ3 study with a new controlled search-depth extension. The extension completed all 36 planned searches without wall-clock timeouts, target timeouts, tool errors or schedule-budget exhaustion. Increasing depth raised total search cost and the number of reported error interleavings. For reorder_4, depth 1 found no error in any of three runs, while depth 2 found an error in all three. These observations support a cost-versus-exposure tradeoff for this subset; they do not establish that deeper searches always discover additional distinct defects.

## Relation to the paper

Wen et al. evaluate runtime overhead in Section 4.4 and Figure 7 by comparing execution under controlled scheduling with native execution [1]. Our local measurement includes target process startup and launcher costs. We therefore report a partial, descriptive comparison rather than an exact reproduction of Figure 7. The depth experiment is an additional sensitivity study and is not presented as a result from the original paper.

| Item | Paper RQ3 | This submission |
| --- | --- | --- |
| Question | Runtime overhead of CCT | Local invocation overhead plus depth sensitivity |
| Methods | PERIOD, IPB, IDB, PCT | Prior PERIOD/IPB/IDB; extension PERIOD only |
| Targets | Selected SCTBench and CVEs | Prior 9 primary programs; extension 3 |
| Normalization | Execution relative to native | Mean invocation latency / paired native |
| Execution environment | Paper evaluation environment | Docker/WSL2 and legacy guest for prior baselines |
| Interpretation | Figure 7 comparison | Descriptive partial reproduction and extension |

## Existing RQ3 experiment

The historical study contains nine primary programs, each with ten PERIOD, ten IPB and ten IDB searches. Each backend also has ten native measurements per program, giving 450 configuration rounds: 400 OK and 50 TIMEOUT. The per-search wall limit is 300 s. The tool latency is the mean latency of completed target invocations within a search. The native latency is the mean of 20 calls from the same program, backend and repetition. Slowdown is computed per repetition before its mean and sample standard deviation are taken. Timeout slowdowns remain missing; zeros are never substituted. The 450-row primary CSV and its saved slowdown summaries were rechecked during this delivery; historical raw logs were retained without claiming a new complete raw-log audit.

| Program | PERIOD slowdown (n) | IPB slowdown (n) | IDB slowdown (n) |
| --- | --- | --- | --- |
| account | 27.82 +/- 5.16 (10) | 381.63 +/- 23.44 (10) | 371.47 +/- 22.89 (10) |
| lazy01 | 22.20 +/- 3.58 (10) | 345.79 +/- 94.07 (10) | 342.56 +/- 92.75 (10) |
| twostage | 20.89 +/- 4.24 (10) | 352.68 +/- 38.45 (10) | 349.68 +/- 37.06 (10) |
| reorder_3 | 18.81 +/- 5.19 (10) | NA (0) | 348.96 +/- 26.14 (10) |
| circular_buffer | 22.41 +/- 3.92 (10) | 374.36 +/- 36.06 (10) | 367.79 +/- 36.01 (10) |
| reorder_4 | 21.65 +/- 6.33 (10) | NA (0) | 322.70 +/- 44.62 (10) |
| token_ring | 17.19 +/- 7.38 (10) | NA (0) | 382.35 +/- 81.28 (10) |
| bluetooth_driver | 18.66 +/- 2.65 (10) | 325.14 +/- 52.50 (10) | 326.04 +/- 53.45 (10) |
| wronglock_3 | 15.15 +/- 6.00 (10) | NA (0) | NA (0) |

Values are mean +/- sample SD; n is the number of completed search rounds. NA means no completed search in the configuration.

The original two backends use different kernels, compilers and virtualization layers. Backend-specific native normalization does not remove all confounding. Means over completed searches can also favor configurations that finish before the cap. Report the effective sample count beside every mean, and do not infer algorithm-only speedups from these data. Historical files retain their original metadata and deferred labels for traceability.

## Teammate results and deferred scope

A teammate subsequently ran the matched SCTBench stringbuffer-jdk1.4 benchmark in a Linux 3.2 guest: IPB and IDB terminated with OK classifications, with recorded search wall times of 75 s and 58 s; PCT timed out [4]. These are separate protocol results, not replacement invocation slowdowns for the historical CB_stringbuffer rows. Source equivalence for merging has not been established here. The teammate explicitly excludes doubleFree from SCTBench comparisons because it is a PERIOD smoke example without a matched same-implementation SCTBench target. The historical 40 unsupported IPB/IDB positions for the two deferred programs remain missing observations in this submission, not zero detections.

## Extension protocol

The only varying factor in the formal extension is the maximum bug depth. The existing RQ3 instrumented targets and native binaries are reused; source and binary hashes are archived. Each round starts a fresh scheduler process in a separate directory. Three repetitions rotate depth and program order to reduce temporal ordering effects; this is not a fully randomized or completely balanced design. Depth is cumulative: a run explores shallower levels before proceeding to its maximum depth.

| Factor | Setting |
| --- | --- |
| Programs | account, reorder_4, token_ring |
| Independent variable | Maximum bug depth 1, 2, 3, 4 |
| Fixed search mode | PERIOD -z full-deep-run; prefix guidance retained |
| Budget and caps | 10000 schedules; 300 s search; 5 s target call |
| Repetitions | 3 per program and depth; 36 formal searches |
| Native reference | 20 calls paired with each search; 720 calls |
| Order | Serial; cyclic rotation across repeats |
| Statistics | Arithmetic mean and sample SD; effective n reported |

A pilot revealed that the upstream default skips stage-1 exploration when the depth reaches four unless full-deep-run is enabled. Consequently, -z is fixed at every formal depth. This retains the tool's prefix guidance and does not claim exhaustive enumeration of all program interleavings. The pilot data are stored separately and excluded from all formal statistics. Only observation hooks were added to a separate runner copy: target-call latency, the tool's error-report events and its final budget state. Scheduling decisions and return values were not intentionally changed; the unmodified runner and measured copy are both archived.

## Metric definitions

Search wall time and time to first reported error start immediately before launching the Python scheduler, so they include imports, initialization, dry runs and launcher overhead. Invocation slowdown is a separate secondary metric. Schedule counts are parsed from executed numbered schedule lines, while invocation counts may include initialization and retests. The tool-reported error-interleaving count is the number of saved error records under its own policy; it is not a count of distinct defects or a proof of globally unique interleavings. A missing first-error value means no error was observed in that run.

## Extension results

All 36 formal searches completed. The audit matched 6099 completed controlled target invocations, 720 paired native calls and 1291 saved error-interleaving records to their raw evidence. Each of the 12 configurations has three observations. Schedule counts were identical across repetitions; error counts and timing could vary because parallel executions remain sensitive to the OS.

| Program | Depth | Search wall s | Schedules | Error records | Runs detecting error |
| --- | --- | --- | --- | --- | --- |
| account | 1 | 0.317 +/- 0.001 | 3 | 0.67 +/- 0.58 | 2/3 |
| account | 2 | 0.651 +/- 0.058 | 19 | 8.00 +/- 1.00 | 3/3 |
| account | 3 | 1.973 +/- 0.150 | 65 | 27.33 +/- 1.15 | 3/3 |
| account | 4 | 5.721 +/- 0.756 | 171 | 72.33 +/- 1.53 | 3/3 |
| reorder_4 | 1 | 0.266 +/- 0.050 | 4 | 0.00 +/- 0.00 | 0/3 |
| reorder_4 | 2 | 0.701 +/- 0.209 | 25 | 3.00 +/- 0.00 | 3/3 |
| reorder_4 | 3 | 2.712 +/- 0.610 | 100 | 12.00 +/- 0.00 | 3/3 |
| reorder_4 | 4 | 8.364 +/- 1.373 | 274 | 48.00 +/- 0.00 | 3/3 |
| token_ring | 1 | 0.333 +/- 0.028 | 4 | 1.67 +/- 0.58 | 3/3 |
| token_ring | 2 | 0.987 +/- 0.371 | 40 | 9.33 +/- 1.15 | 3/3 |
| token_ring | 3 | 7.715 +/- 1.241 | 232 | 51.33 +/- 3.21 | 3/3 |
| token_ring | 4 | 33.081 +/- 17.708 | 1096 | 196.67 +/- 4.04 | 3/3 |

All values with +/- are mean and sample SD. Each search-time and error-record mean uses n=3. First-error means use detecting runs only.

![Search cost and error exposure](extension/figures/depth_cost_and_errors.png)

From depth 1 to depth 4, mean search time increased by 18.03x for account, 31.42x for reorder_4 and 99.31x for token_ring. At depth 4, token_ring explored 1096 schedules and took 33.081 +/- 17.708 s. Its large variation is retained rather than discarded. These factors describe this workload and environment; three repetitions do not support a general performance law.

| Program | Depth 4 / depth 1 time | Depth 4 / depth 1 schedules |
| --- | --- | --- |
| account | 18.03x | 57.00x |
| reorder_4 | 31.42x | 68.50x |
| token_ring | 99.31x | 274.00x |

For reorder_4, all depth-1 searches reported zero error interleavings; depths 2, 3 and 4 each found an error in all three runs at schedule 9. Mean error-record counts grew from 3 at depth 2 to 12 at depth 3 and 48 at depth 4. For account, the depth-1 configuration exposed an error in two of three runs, whereas depths 2-4 did so in all three. token_ring exposed an error in all configurations. Higher maximum depth did not show a consistent reduction in first-error wall time. Because the traversal starts at shallow depths, later extra exploration mostly increases exposure after an early error has already been found.

![First error discovery and invocation overhead](extension/figures/depth_first_bug_and_slowdown.png)

Across the extension, mean invocation slowdowns range from 8.17x to 20.79x. This is not the growth factor of total search time: deeper searches execute more schedules and may also execute different distributions of target work. The historical and new slowdowns are not pooled, because they come from different measurement sessions. A practical observation for these three programs is that depth 2 exposed an error in every repetition; depth 4 added many error records at a higher search cost. This does not justify choosing depth 2 for arbitrary programs or claiming that no additional defects exist.

## Threats to validity

This study covers three small known-bug programs and only three repetitions per configuration. It cannot establish statistical significance, generalize to large applications, or count newly discovered distinct bugs. Timing depends on normal desktop activity, CPU scheduling, process creation, virtualization and startup costs; these factors are particularly visible on short calls. The cyclic execution order reduces but does not eliminate drift. Saved assertion records are checked against runner logs, but error interleavings are not globally deduplicated across runs. No formal configuration was censored; the scripts nevertheless preserve separate budget, timeout and tool-failure states for future reruns.

## Environment and provenance

The new experiment ran on an Intel Core i7-14650HX with 24 logical CPUs visible to Docker, WSL2 kernel 6.18.58.1-microsoft-standard-WSL2, Ubuntu 18.04.6, Clang 10.0.0, GCC 7.5.0 and Python 3.6.9. The existing privileged period-env container is locally provisioned from Ubuntu 18.04, not the official wcventure/period image. Its base-image digest does not pin the installed toolchain, and upstream Git metadata are absent. We archive the actual scheduler sources, measured runner, target sources, compiled binaries and hashes instead of assigning an unverified upstream commit to this environment.

## Reproduction and evidence

The package includes protocol.json, 36 per-round raw directories, compressed artifacts containing saved assertion evidence, paired native logs, sources, environment information, CSV tables and figures in PNG/PDF/SVG. Run scripts/analyze_depth.py to independently verify raw counts and rebuild all extension summaries and figures. Measurement replay requires a compatible configured PERIOD Linux x86_64 container and scheduling permissions. The setup script restores the archived compiled targets; the package is not a complete Docker image. See README.md for commands, dependency details and submission guidance.

## Contribution and AI use

This is the RQ3 submission for Yuchen Li (1240016951). Historical measurements were taken from his committed branch without relabeling them as new runs. The depth experiment design, implementation, execution, automated audits, charts and report drafting were completed with Codex assistance in this session at the student's request. Teammate results are identified separately and are not claimed as his independent implementation. The student should review and understand the material before submitting and retain this tool-use disclosure in accordance with the course requirements.

## References

[1] Cheng Wen, Mengda He, Bohao Wu, Zhiwu Xu, and Shengchao Qin. Controlled Concurrency Testing via Periodical Scheduling. ICSE 2022. DOI: 10.1145/3510003.3510178. https://wcventure.github.io/pdf/ICSE2022_PERIOD.pdf

[2] PERIOD artifact. https://github.com/wcventure/PERIOD . Actual locally measured sources are archived under extension/sources/.

[3] Yuchen Li RQ3 source package. Branch Liyuchen-1240016951, commit 0b2699471dd96f7e805d52ce40e05e6a57cadafd, directory RQ3-GitHub-results-20261120. https://github.com/yinyt0416/osLQYT/tree/0b2699471dd96f7e805d52ce40e05e6a57cadafd/RQ3-GitHub-results-20261120

[4] Teammate SCTBench report and baseline scope. Branch rq3_1240025809_qinleini, commit f27652c62590d0cd4ff561b1518b65f83d794887. Local snapshots: teammate_reference/. https://github.com/yinyt0416/osLQYT/tree/f27652c62590d0cd4ff561b1518b65f83d794887/rq3_first_submission_addition
