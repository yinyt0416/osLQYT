# PERIOD: Controlled Concurrency Testing 论文复现

**CS340 Research Paper Replication · 2026–2027**

本项目复现 Wen 等人在 ICSE 2022 发表的 [Controlled Concurrency Testing via Periodical Scheduling](https://wcventure.github.io/pdf/ICSE2022_PERIOD.pdf)。我们围绕并发程序的**调度空间、缺陷检出和运行开销**组织实验，并进一步研究线程规模与搜索深度对 PERIOD 的影响。本文档只管理代码、脚本、实验数据和运行入口。

## 复现内容与主要结果

| 部分 | 实验内容 | 主要结果与入口 |
| --- | --- | --- |
| **RQ1 · 调度空间** | 8 个 SCTBench 程序，Period 与 Serial 各独立运行 3 次 | 共 48 份原始日志；16 组总调度数中 15 组与论文 Table 2 一致。[英文报告](https://github.com/yinyt0416/osLQYT/blob/rq1-yinyuting-1240017048/experiment1-rq1/RQ1_REPORT.md) · [统计与日志](https://github.com/yinyt0416/osLQYT/tree/rq1-yinyuting-1240017048/experiment1-rq1/evidence) |
| **RQ2 · 缺陷检出** | PERIOD 的 CVE、SCTBench 测量，以及 IPB、IDB、DFS、PCT、Random、Maple 六种基线 | 保存 PERIOD 汇总、运行脚本和 31 个已构建程序的六基线结果。[六基线结果表](https://github.com/yinyt0416/osLQYT/blob/rq2/PERIOD_%E5%AE%9E%E9%AA%8C%E4%BA%8C_RQ2_git%E6%8F%90%E4%BA%A4_2026-11-08/results/baselines/%E7%BB%93%E6%9E%9C%E8%A1%A8.md) |
| **RQ3 · 运行开销** | Period/native 测量、CVE 十轮配对、SCTBench 基线和九程序多次测量 | CVE-2017-6346 的有效配对样本得到 53.66 ± 17.89 倍单次调用 slowdown；两套 RQ3 协议分别记录。[RQ3 总览](https://github.com/yinyt0416/osLQYT/blob/rq3_1240025809_qinleini/rq3_first_submission_addition/reports/rq3-summary.md) |
| **Extension · 线程规模与搜索深度** | `reorder_n` 五个规模各 5 轮；3 个程序 × 4 个深度 × 3 轮 | 规模实验记录完整的 25 组配对与逐轮日志；深度实验提供 36 轮原始记录、统计和分析脚本。[规模实验](https://github.com/yinyt0416/osLQYT/blob/rq3_1240025809_qinleini/rq3_first_submission_addition/reports/rq3-extension-scale.md) |

RQ1 的 `token_ring` 总调度数为 Period **232**、Serial **2424**；`wronglock_3` 为 **172**、**1320**。这两个例子直观展示了并行调度对所测多线程程序的搜索空间缩减。各对象的均值、样本标准差、绝对差异和相对差异见 [Paper vs. Ours 数据表](https://github.com/yinyt0416/osLQYT/blob/rq1-yinyuting-1240017048/experiment1-rq1/evidence/paper_vs_ours.tsv)。

## 仓库目录

最终汇总版按实验保留独立目录，原始个人分支和提交历史也继续保留：

```text
.
├── README.md                                  项目入口与运行说明
├── experiment1-rq1/                          RQ1 脚本、环境、三轮日志及分析
├── PERIOD_实验二_RQ2_git提交_2026-11-08/        RQ2 脚本、汇总和六基线结果
├── rq3_first_submission_addition/            RQ3 CVE、SCTBench 与规模实验
├── RQ3-GitHub-results-20261120/              九程序 RQ3 原始测量包
├── 01-RQ3-Depth-Extension-Submission/       搜索深度实验脚本、统计和报告
├── 02-Raw-CS_*/                              搜索深度逐轮原始记录
├── RQ3-1129/                                 搜索深度报告、数据和图
└── .gitignore                                本地缓存与构建产物规则
```

每个实验目录均提供详细的 README、脚本、参数和结果文件。论文主张与小组结果以英文最终报告的指标定义为准。

## 环境准备

RQ1 使用官方 PERIOD Docker 镜像，镜像 digest 固定为：

```text
wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc
```

运行主实验需要 Linux x86-64 或 Docker Desktop 的 Linux/WSL2 后端、Docker Engine、可使用 `--privileged` 的容器权限，以及 Python 3.6 或以上版本。镜像内为 Ubuntu 18.04.5、GCC 7.5.0、Clang/LLVM 10.0.0 和 Python 3.6.9。完整硬件、系统、内核与容器快照见 [`experiment1-rq1/ENVIRONMENT.md`](https://github.com/yinyt0416/osLQYT/blob/rq1-yinyuting-1240017048/experiment1-rq1/ENVIRONMENT.md)。

```bash
git clone https://github.com/yinyt0416/osLQYT.git
cd osLQYT
docker pull wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc
docker image inspect wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc --format '{{json .RepoDigests}}'
```

RQ2 的 Intel Pin 2.12 基线环境使用 Ubuntu 14.04、kernel 3.13；构建依赖和各模式的命令见 [`HOW_TO_RUN_BASELINES.md`](https://github.com/yinyt0416/osLQYT/blob/rq2/PERIOD_%E5%AE%9E%E9%AA%8C%E4%BA%8C_RQ2_git%E6%8F%90%E4%BA%A4_2026-11-08/notes/HOW_TO_RUN_BASELINES.md)。RQ3 的正式环境与命令分别记录在对应实验目录中。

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
cd PERIOD_实验二_RQ2_git提交_2026-11-08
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

线程规模实验的运行命令、逐轮数据和汇总脚本见 [`reports/rq3-extension-scale.md`](https://github.com/yinyt0416/osLQYT/blob/rq3_1240025809_qinleini/rq3_first_submission_addition/reports/rq3-extension-scale.md)。`RQ3-1129/` 提供九程序历史测量与深度实验的英文报告、CSV 和图表。

## 数据与结果索引

| 结果 | 原始记录 | 统计与图表 |
| --- | --- | --- |
| RQ1 三次独立运行 | `experiment1-rq1/evidence/runs/run_1..3/logs/` | `experiment1-rq1/evidence/rq1_stats.tsv`、`paper_vs_ours.tsv`、`rq1_schedule_counts.svg` |
| RQ2 PERIOD 与六基线 | `PERIOD_实验二_RQ2_git提交_2026-11-08/prior_results/`、`results/baselines/` | `summary_full_final.tsv`、六种基线 TSV、`结果表.md` |
| RQ3 CVE 十轮配对 | `rq3_first_submission_addition/results/rq3/repeat10/` | `rq3_repeat10_rounds.csv`、`rq3_repeat10_summary.json` |
| RQ3 线程规模扩展 | `rq3_first_submission_addition/results/rq3/extension/formal/logs/` | `rq3_scale_rounds.csv`、`rq3_scale_summary.csv` |
| RQ3 九程序与深度实验 | `RQ3-GitHub-results-20261120/raw/`、`02-Raw-CS_*/`、`RQ3-1129/data/` | `01-RQ3-Depth-Extension-Submission/scripts/`、`RQ3-1129/scripts/`、`figures/` |

## 来源与贡献

- 上游代码：[wcventure/PERIOD](https://github.com/wcventure/PERIOD)，[MIT License](https://github.com/wcventure/PERIOD/blob/main/LICENSE)。准备实验时记录的上游参考提交：`cb8deb9a176e5bb292d70d46557dd61dc0e98069`；RQ1 官方镜像内实际代码提交：`b6f72a7b06d01ffa7114b640312873ec2578a5ea`。
- **殷雨婷（1240017048）：** RQ1 Serial 脚本修正、三次独立运行、统计及 Paper vs. Ours 对照。
- **谭鸿清（1240026714）：** RQ2 复现脚本、PERIOD 结果整理及六基线测量。
- **覃蕾霓（1240025809）：** 论文主张整理，RQ3 CVE、SCTBench 基线与线程规模扩展。
- **李雨辰（1240016951）：** Introduction、九程序 RQ3 测量、搜索深度扩展及英文 RQ3 报告。

上游许可证、实验环境、代码改动和结果生成方式分别记录在各实验目录及英文最终报告中。正式报告含完整参考文献、贡献声明与 AI 使用声明。
