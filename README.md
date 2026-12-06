# PERIOD: Controlled Concurrency Testing 论文复现

**CS340 Research Paper Replication 2026–2027**

本项目复现 Wen 等人在 ICSE 2022 发表的 [Controlled Concurrency Testing via Periodical Scheduling](https://wcventure.github.io/pdf/ICSE2022_PERIOD.pdf)。我们围绕并发程序的**调度空间、缺陷检出和运行开销**组织实验，并进一步研究线程规模、搜索深度和后台 CPU 负载对 PERIOD 的影响。本文档提供代码与证据入口、运行步骤，以及可以从原始日志核查的结果。

## 小组贡献

- **殷雨婷（1240017048）：** RQ1 Serial 脚本修正、三次独立运行、统计及 Paper vs. Ours 对照，仓库管理；设计并运行 CPU 负载扩展的 18 组配对实验。
- **谭鸿清（1240026714）：** RQ2 复现脚本、PERIOD 结果整理及六基线测量；核验 CPU 负载扩展日志，完成结果统计与绘图。
- **覃蕾霓（1240025809）：** 论文主张整理，RQ3 CVE、SCTBench 基线，以及 RQ3 线程规模扩展（5 个规模 × 5 轮）。
- **李雨辰（1240016951）：** Introduction、九程序 RQ3 测量、RQ3 搜索深度扩展（3 个程序 × 4 个深度 × 3 轮）及英文 RQ3 报告。

## 复现内容与主要结果

| 部分 | 实验内容 | 主要结果与入口 |
| --- | --- | --- |
| **RQ1 调度空间** | 8 个 SCTBench 程序，Period 与 Serial 各独立运行 3 次 | 48 份原始日志；16 组总调度数中 15 组与论文 Table 2 一致。[英文报告](experiment1-rq1/RQ1_REPORT.md) · [统计与日志](experiment1-rq1/evidence/) |
| **RQ2 缺陷检出** | PERIOD 的 CVE、SCTBench 测量，以及 IPB、IDB、DFS、PCT、Random、Maple 六种基线 | 31 个已构建程序的六基线结果；超时和失败保留原状态。[六基线结果表](PERIOD_实验二_RQ2/results/baselines/结果表.md) |
| **RQ3 运行开销** | CVE 十轮配对、SCTBench 基线和九程序测量 | CVE-2017-6346 的 7 组有效配对：单次调用 slowdown **53.66 ± 17.89 倍**。[RQ3 总览](rq3_first_submission_addition/reports/rq3-summary.md) |
| **扩展：规模与深度** | `reorder_n` 五个规模各 5 轮；3 个程序 × 4 个深度 × 3 轮 | 规模实验共 25 组配对；深度实验共 36 轮。[规模实验](rq3_first_submission_addition/reports/rq3-extension-scale.md) · [深度实验](01-RQ3-Depth-Extension-Submission/RQ3_Report_EN.md) |
| **扩展：后台 CPU 负载** | 固定 `CS_reorder_4`，仅改变 0/2/4 个后台进程；各 6 组配对 | 18/18 轮完成搜索并检出目标断言；4 进程档首次检出均值比空闲档增加 **409.38%**。[实验说明与原始证据](extension-cpu-load/README.md) |


### RQ1：论文 Table 2 与复现结果

下表使用与论文相同的**总调度数**指标。复现值为 3 次独立运行的均值 ± 样本标准差；这里展示四个代表性程序。完整 8 程序 × 2 模式对照及首次检出、错误调度数差异见 [Paper vs. Ours 数据表](experiment1-rq1/evidence/paper_vs_ours.tsv)。

| 程序 | 模式 | 论文总调度数 | 复现总调度数（3 次） |
| --- | --- | ---: | ---: |
| `token_ring` | Period / Serial | 232 / 2424 | 232 ± 0 / 2424 ± 0 |
| `wronglock_3` | Period / Serial | 172 / 1320 | 172 ± 0 / 1320 ± 0 |
| `reorder_4` | Period / Serial | 100 / 384 | 100 ± 0 / 384 ± 0 |
| `bluetooth_driver` | Period / Serial | 205 / 205 | 206.667 ± 2.887 / 205 ± 0 |

16 组中 15 组的总调度数与论文一致；`bluetooth_driver` 的 Period 组平均多 **1.667 条（0.813%）**。`token_ring` 和 `wronglock_3` 展示了所测程序中 Period 相对 Serial 的调度空间缩减。其他指标仍存在差异：例如 `wronglock_3` 的 Serial 错误调度数为论文 265、复现 468；这里的“错误调度数”也不等于不同缺陷的数量。完整逐轮结果、图和日志分别见 [统计表](experiment1-rq1/evidence/rq1_stats.tsv)、[调度数图](experiment1-rq1/evidence/rq1_schedule_counts.svg) 与 [三轮原始记录](experiment1-rq1/evidence/runs/)。

### RQ2 与 RQ3：结果和统计边界

RQ2 的六基线在 31 个已构建程序上的“检出程序数”分别为 **IPB 20、IDB 23、DFS 15、PCT 23、Random 23、Maple 9**；Random 另有 **2 个失败**。单元格中的 `*` 表示碰到 300 秒上限，不能按完整搜索解释。完整逐程序结果与运行环境见 [结果表](PERIOD_实验二_RQ2/results/baselines/结果表.md)；[PERIOD 汇总](PERIOD_实验二_RQ2/prior_results/summary_full_final.tsv) 和基线采用不同执行记录，应先核对同一程序、预算与状态再做论文级优劣判断。这批基线结果没有三次独立重复的均值与标准差。

RQ3 的 `CVE-2017-6346` 做了 10 轮 Native/PERIOD 配对，其中 **7 轮有效、3 轮因超时或无完成调用排除**。有效轮的单次调用 slowdown 为 **53.66 ± 17.89 倍**，中位数 **58.22 倍**；逐轮状态与绝对延迟见 [十轮记录](rq3_first_submission_addition/results/rq3/repeat10/rq3_repeat10_rounds.csv) 和 [统计说明](rq3_first_submission_addition/results/rq3/repeat10/README.md)。SCTBench 基线另记录**整轮搜索墙钟时间**，与这里的单次调用 slowdown 口径不同，见 [RQ3 总览](rq3_first_submission_addition/reports/rq3-summary.md)。

规模扩展中，`reorder_3/4/5` 各 **5/5** 轮完成，完成轮的 slowdown 中位数依次为 **1.65/4.75/11.31 倍**；`reorder_10/20` 各 **0/5** 轮在 60 秒内完成，虽在超时前检出目标断言，不能把超时轮当成完成搜索的 slowdown。[规模实验报告](rq3_first_submission_addition/reports/rq3-extension-scale.md) 与 [深度实验报告](01-RQ3-Depth-Extension-Submission/RQ3_Report_EN.md) 分别解释两个扩展的参数和证据。

### 新增扩展：后台 CPU 负载

固定 `CS_reorder_4`、二进制、深度 3 与搜索预算 10,000，仅改变后台 `yes` 进程数。WSL2/Docker 后端临时限制为 **4 个 CPU**；每档做 **6 次独立配对**，每组包含一次 PERIOD 搜索和 20 次 Native 调用。以下为均值 ± 样本标准差；首次检出时间从搜索启动前计时，包含启动与准备阶段。

| 后台进程 | 热身 CPU 忙碌率 | 完成并检出 | 首次检出时间 | 同负载单次调用 slowdown |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0.075% | 6/6 | 0.594 ± 0.045 s | 33.808 ± 1.244 倍 |
| 2 | 51.309% | 6/6 | 0.916 ± 0.422 s | 30.121 ± 2.364 倍 |
| 4 | 99.788% | 6/6 | 3.025 ± 1.690 s | 13.047 ± 1.925 倍 |

4 进程档相对空闲档，**首次检出时间增加 409.38%**。slowdown 比值反而下降，需结合两侧绝对延迟理解：Native 单次调用均值从 **0.001898 s** 增至 **0.007851 s**，PERIOD 从 **0.064175 s** 增至 **0.102512 s**。18/18 轮均完成 100 条调度并检出目标断言；空闲档首次检出均为第 9 条调度，负载档出现第 52、57 条等位置。这是一个程序、一次实验会话和指定 WSL2 环境下的结果；它衡量含进程启动和 launcher 的单次调用时间，不能直接当作论文 Figure 7 的同设置数值。

![六轮首次检出时间与样本标准差](extension-cpu-load/evidence/2026-12-06/first_bug_time.png)

![同负载条件下的单次调用 slowdown](extension-cpu-load/evidence/2026-12-06/slowdown.png)

[18 组逐轮数据](extension-cpu-load/evidence/2026-12-06/pairs.csv) 、 [三档统计](extension-cpu-load/evidence/2026-12-06/summary.csv) 、 [18 组原始日志核验](extension-cpu-load/evidence/2026-12-06/audit.json) 、 [中文结果说明](extension-cpu-load/evidence/2026-12-06/结果说明.txt) 、 [环境与复跑步骤](extension-cpu-load/README.md)

## 仓库目录

最终汇总版按实验保留独立目录，原始个人分支和提交历史也继续保留：

```text
.
├── README.md                                  项目入口与运行说明
├── experiment1-rq1/                          RQ1 脚本、环境、三轮日志及分析
├── PERIOD_实验二_RQ2/                      RQ2 脚本、汇总和六基线结果
├── rq3_first_submission_addition/            RQ3 CVE、SCTBench 与规模实验
├── RQ3-GitHub-results-20261120/              九程序 RQ3 原始测量包
├── 01-RQ3-Depth-Extension-Submission/       搜索深度实验脚本、统计和报告
├── 02-Raw-CS_*/                              搜索深度逐轮原始记录
├── extension-cpu-load/                       后台 CPU 负载实验、18 组原始记录及图表
└── .gitignore                                本地缓存与构建产物规则
```

各实验目录提供对应的说明、脚本、参数和结果文件；上表按研究问题与扩展实验给出入口。

## 环境准备

RQ1 使用官方 PERIOD Docker 镜像，镜像 digest 固定为：

```text
wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc
```

运行主实验需要 Linux x86-64 或 Docker Desktop 的 Linux/WSL2 后端、Docker Engine、可使用 `--privileged` 的容器权限，以及 Python 3.6 或以上版本。镜像内为 Ubuntu 18.04.5、GCC 7.5.0、Clang/LLVM 10.0.0 和 Python 3.6.9。RQ1 的硬件、系统、内核与容器快照见 [环境记录](experiment1-rq1/ENVIRONMENT.md)，相对论文的改动及原因见 [偏差表](experiment1-rq1/evidence/deviations.tsv)。

```bash
git clone https://github.com/yinyt0416/osLQYT.git
cd osLQYT
docker pull wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc
docker image inspect wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc --format '{{json .RepoDigests}}'
```

RQ2 的 Intel Pin 2.12 基线环境使用 Ubuntu 14.04、kernel 3.13；构建依赖和各模式的命令见 [六基线运行说明](PERIOD_实验二_RQ2/notes/HOW_TO_RUN_BASELINES.md)。RQ3 的正式环境与命令分别记录在对应实验目录中。后台负载扩展使用同一镜像，但记录于 [扩展实验环境与流程](extension-cpu-load/README.md) 的 WSL2 四 CPU 设置、配对方法和时间指标与其他 RQ3 数据不同。

## 运行主实验

### RQ1：Period 与 Serial

在仓库根目录执行：

```bash
cd experiment1-rq1
bash scripts/run_rq1_repeats.sh 1 3
python3 scripts/analyze_rq1.py
```

重复实验会在 `results/rq1_runs/run_1` 至 `run_3` 创建互不覆盖的运行目录。每轮有 8 个程序 × 2 种模式，共 16 条汇总；三轮为 48 条。一次重跑在记录机器上约需 10–15 分钟。`analyze_rq1.py` 会检查已提交的 `evidence/runs/` 日志，并生成：

- `evidence/rq1_all_runs.tsv`：48 条逐轮记录；
- `evidence/rq1_stats.tsv`：均值与样本标准差；
- `evidence/paper_vs_ours.tsv`：与论文 Table 2 的对照；
- `evidence/rq1_schedule_counts.svg`：调度空间图。

若要对**新生成**的 `results/rq1_runs/` 重算统计，应先按实验 README 将其整理为 `evidence/runs/` 所需结构；仓库中已提交的三轮证据可直接由上述分析命令核验。

### RQ2：PERIOD 测试队列

```bash
cd PERIOD_实验二_RQ2
docker tag wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc period:latest
bash run_queue.sh smoke
bash run_queue.sh period
```

`smoke` 阶段产出运行日志和汇总；`period` 阶段按 smoke、CVE、SCTBench、CB fixed 的顺序运行。基线使用上节所列的旧内核虚拟机流程，结果汇总在 `results/baselines/`。

### RQ3：CVE 十轮配对与线程规模实验

进入 `rq3_first_submission_addition/` 后，根据该目录 README 准备 PERIOD 容器。十轮 CVE 实验入口为：

```bash
docker cp scripts/repeat10/. period-rq3-local:/tmp/rq3-repeat10/
docker exec -it period-rq3-local bash /tmp/rq3-repeat10/run_rq3_repeat10.sh
```

线程规模实验的运行命令、逐轮数据和汇总脚本见 [规模实验说明](rq3_first_submission_addition/reports/rq3-extension-scale.md)。[九程序测量包](RQ3-GitHub-results-20261120/README.md) 与 [深度扩展报告](01-RQ3-Depth-Extension-Submission/RQ3_Report_EN.md) 分别保留各自的协议、数据和图表。

### 后台 CPU 负载扩展

已提交的结果可以单独重算，无需重跑 Docker。以下命令要求分析机使用 Python 3.10 或以上版本；从仓库根目录执行：

```bash
cd extension-cpu-load
python -m pip install -r requirements-analysis.txt
python scripts/analyze.py evidence/2026-12-06
```

预期得到 18 行 `pairs.csv`、3 行 `summary.csv`、`audit.json` 和两张 PNG/PDF 图。重新采集实验前，应按 [扩展实验 README](extension-cpu-load/README.md) 配置四 CPU 后端并检查容器权限；该目录提供 Bash 与 PowerShell 启动命令。记录机器上的成功采集约需 6 分钟，较慢机器可能更久。

## 数据与结果索引

| 结果 | 原始记录 | 统计与图表 |
| --- | --- | --- |
| RQ1 三次独立运行 | [逐轮日志](experiment1-rq1/evidence/runs/) | [统计](experiment1-rq1/evidence/rq1_stats.tsv)、[论文对照](experiment1-rq1/evidence/paper_vs_ours.tsv)、[图](experiment1-rq1/evidence/rq1_schedule_counts.svg) |
| RQ2 PERIOD 与六基线 | [PERIOD 原始材料](PERIOD_实验二_RQ2/prior_results/)、[六基线记录](PERIOD_实验二_RQ2/results/baselines/) | [PERIOD 汇总](PERIOD_实验二_RQ2/prior_results/summary_full_final.tsv)、[六基线结果表](PERIOD_实验二_RQ2/results/baselines/结果表.md) |
| RQ3 CVE 十轮配对 | [十轮结果目录](rq3_first_submission_addition/results/rq3/repeat10/) | [逐轮 CSV](rq3_first_submission_addition/results/rq3/repeat10/rq3_repeat10_rounds.csv)、[统计 JSON](rq3_first_submission_addition/results/rq3/repeat10/rq3_repeat10_summary.json) |
| RQ3 线程规模扩展 | [正式轮次与日志](rq3_first_submission_addition/results/rq3/extension/formal/) | [规模实验报告](rq3_first_submission_addition/reports/rq3-extension-scale.md) |
| RQ3 九程序与深度实验 | [九程序测量包](RQ3-GitHub-results-20261120/)、[搜索深度原始记录](02-Raw-CS_account/) | [深度实验报告、数据和图](01-RQ3-Depth-Extension-Submission/) |
| 后台 CPU 负载扩展 | [18 组正式原始记录](extension-cpu-load/evidence/2026-12-06/formal/) | [逐轮 CSV](extension-cpu-load/evidence/2026-12-06/pairs.csv)、[统计 CSV](extension-cpu-load/evidence/2026-12-06/summary.csv)、[核验结果](extension-cpu-load/evidence/2026-12-06/audit.json) |

## 来源与代码改动

- 上游代码：[wcventure/PERIOD](https://github.com/wcventure/PERIOD)，[MIT License](https://github.com/wcventure/PERIOD/blob/main/LICENSE)。准备实验时记录的上游参考提交：`cb8deb9a176e5bb292d70d46557dd61dc0e98069`；RQ1 官方镜像内实际代码提交：`b6f72a7b06d01ffa7114b640312873ec2578a5ea`。

相对上游的主要代码与流程改动包括 [RQ1 Serial 兼容修正及统计](experiment1-rq1/RQ1_GIT_NOTE.md)、[RQ2 队列与六基线流程](PERIOD_实验二_RQ2/README.md)、[RQ3 计时和规模实验脚本](rq3_first_submission_addition/README.md)，以及 [CPU 负载生成、计时、复算和启动脚本](extension-cpu-load/scripts/)。每部分的原始证据、运行参数和所用代码版本见对应目录；后台负载包另提供 [执行脚本快照](extension-cpu-load/evidence/2026-12-06/executed_scripts/) 与 [逐文件哈希](extension-cpu-load/SHA256SUMS.json)。

