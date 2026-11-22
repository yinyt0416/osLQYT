# PERIOD 论文复现项目

> **仓库现有贡献说明：** 覃蕾霓（1240025809）负责论文主张整理和 RQ3 的 CVE、SCTBench 基线及十轮重复实验（`rq3_1240025809_qinleini`）；殷雨婷（1240017048）负责实验一 RQ1 的脚本修正、三次独立重跑、统计和对照分析（`rq1-yinyuting-1240017048`）；谭鸿清（1240026714）负责实验二 RQ2 的复现脚本、PERIOD 历史结果和六基线实测（`rq2`）；李雨辰（1240016951）负责报告 Introduction，以及 9 个 RQ3 科目的初步结果、图表和日志（`Liyuchen-1240016951`）。

> **当前状态：阶段性 README（2026-11-22）**
> RQ1 已完成所选 8 个对象的三次独立运行；RQ2 已记录 31 个程序的六基线结果；RQ3 已有两套阶段性材料。完整 SCTBench 覆盖、统一指标、最终英文报告和 `v1.0` 标签仍未完成。以下内容只表示当前可核查进度。

## 1. 项目简介

本项目复现论文 **Controlled Concurrency Testing via Periodical Scheduling**（ICSE 2022）及其开源工具 **PERIOD**，检查周期性调度的探索能力、缺陷检测效果和运行开销。

- 原论文代码仓库：[wcventure/PERIOD](https://github.com/wcventure/PERIOD)
- 上游参考提交：`cb8deb9a176e5bb292d70d46557dd61dc0e98069`
- 课程复现仓库：[yinyt0416/osLQYT](https://github.com/yinyt0416/osLQYT)
- 主要运行方式：Linux x86_64 / WSL2 + Docker；旧内核基线使用 Ubuntu 14.04（kernel 3.13）

## 2. 复现问题

- **RQ1：探索能力。** 比较 Period 与 Serial 所探索的调度空间和错误交错。
- **RQ2：缺陷检测。** 检查 PERIOD 对已知并发缺陷的检测能力，并与 IPB、IDB、DFS、PCT、Random、Maple 比较。
- **RQ3：运行开销。** 在可比工作量下比较 PERIOD 与 native 及其他方法的运行时间。

## 3. 当前仓库结构

| 分支 | 负责人及主要内容 | 当前状态 |
| --- | --- | --- |
| `main` | 仓库统一入口 README | 只保存项目总览 |
| [`rq1-yinyuting-1240017048`](https://github.com/yinyt0416/osLQYT/tree/rq1-yinyuting-1240017048) | 殷雨婷：`experiment1-rq1/` 脚本、48 份日志、统计表和英文 RQ1 报告 | 8 个对象已完成 3 次独立运行 |
| [`rq2`](https://github.com/yinyt0416/osLQYT/tree/rq2) | 谭鸿清：RQ2 脚本、PERIOD 历史结果、31 个程序的六基线结果 | 六基线为阶段性实测，指标口径仍需统一 |
| [`rq3_1240025809_qinleini`](https://github.com/yinyt0416/osLQYT/tree/rq3_1240025809_qinleini) | 覃蕾霓：`rq3_first_submission_addition/` 脚本、CVE 十轮结果和 SCTBench 基线 | 已有正式重复实验；不是全部科目的最终开销结论 |
| [`Liyuchen-1240016951`](https://github.com/yinyt0416/osLQYT/tree/Liyuchen-1240016951) | 李雨辰：Introduction PDF、RQ3 框架和 `RQ3-GitHub-results-20261120/` | 9 个科目有初步结果；协议仍待核对论文 |

`OK`、`BUGS_OK`、`BUGS_TIMEOUT`、`TIMEOUT`、`INCOMPLETE` 和 `NOT_RUN` 含义不同。超时或未运行的项目不能写成成功复现。

## 4. 当前复现进度

### RQ1：探索能力

- 已对 8 个 SCTBench 对象完成 3 次 Period/Serial 独立运行，共 48 份原始日志。
- 已修正 Serial 相对 bug depth 和 `test NNNN for prefix ...:` 漏计，汇总与日志一致。
- 已生成 mean ± sample standard deviation、Paper vs. Ours、偏差表和调度空间图。
- 6 个线程数大于 2 的对象均显示 Period 调度空间小于 Serial，支持所选子集上的 RQ1 主张。

### RQ2：缺陷检测

- 已保留 PERIOD smoke、CVE、SCTBench 的脚本、历史汇总和部分原始日志。
- 六基线已从 18 个程序扩展到 31 个程序，环境为 Ubuntu 14.04（kernel 3.13），参数为调度上限 10000、墙钟上限 300 秒。
- 结果位于 `results/baselines/`，部分组合为 `BUGS_TIMEOUT`、`TIMEOUT` 或 `FAIL`。

### RQ3：运行开销

- 覃蕾霓分支包含 11 个 benchmark 的 Period/native 材料、CVE 手工记录，以及 CVE-2017-6346 的 10 轮正式实验；SCTBench 的 race、IPB、IDB、PCT 基线也已运行，其中多项超时。
- 李雨辰分支包含 9 个程序的初步结果：400 次成功运行和 50 次 300 秒超时，并附数据、图表、原始日志和校验文件。
- `doubleFree` 与 `CB_stringbuffer` 的 IPB/IDB 因 Pin/ASan 兼容问题暂缓。

## 5. 周进展

### 上周（2026-11-09 至 2026-11-15）

- RQ1 修正 Serial 搜索范围和 prefix 计数，并完成一次统一参数重跑。
- RQ2 新增 18 个程序 × 6 种基线的阶段性实测结果。
- 新增个人分支，提交 Introduction 和 RQ3 初步框架。
- 上传 11 个 RQ3 科目的阶段性结果；当时材料位于 `claims_1240025809_qinleini`。

### 本周（2026-11-16 至 2026-11-22）

- RQ1 增至 3 次独立运行，并补充统计、Paper vs. Ours、环境快照和英文报告。
- RQ2 六基线实测由 18 个程序扩展到 31 个程序。
- RQ3 材料整理到 `rq3_1240025809_qinleini`，新增十轮重复脚本、CVE-2017-6346 十轮结果和 SCTBench 基线结果。
- 上传 9 个科目的初步 RQ3 数据、统计、图表和原始日志，并记录 50 次超时及两项暂缓基线。

## 6. 快速开始

```bash
git clone https://github.com/yinyt0416/osLQYT.git
cd osLQYT
docker pull wcventure/period:stable
```

RQ1：

```bash
git switch rq1-yinyuting-1240017048
cd experiment1-rq1
bash run_queue.sh rq1
```

RQ2：

```bash
git switch rq2
cd PERIOD_实验二_RQ2_git提交_2026-11-08
bash run_queue.sh smoke
```

六基线依赖 Ubuntu 14.04 旧内核，不能在现代内核容器中直接替代运行。

RQ3 分别查看：

```bash
git switch rq3_1240025809_qinleini
git switch Liyuchen-1240016951
```

运行前先阅读对应目录中的 README，不要把阶段性 CSV 直接当作最终论文数字。

## 7. 结果记录与提交规范

- 保存命令、run ID、起止时间、硬件、系统与内核、编译器、镜像 digest、参数、退出码和原始日志。
- 每次重复实验使用独立目录，不覆盖已有日志。
- 报告中的每个数字都必须能追溯到对应脚本、配置和原始日志。
- 正式配置至少独立运行 3 次，并报告 mean ± standard deviation。
- 每条 commit message 必须包含实际提交人的学号和全名。
- 最终检查通过后打标签 `v1.0`。

## 8. 下一步工作

1. 统一 RQ2 中 PERIOD 与六基线的指标和超时口径。
2. 核对两套 RQ3 的工作量定义，并明确哪些结果可以进入 Paper vs. Ours。
3. 补齐 CVE、SCTBench 和基线的缺失原始日志。
4. 完成单因素 Extension、英文最终报告、贡献声明和 AI 使用声明。
5. 核查 README 的可复现性后打 `v1.0`。

## 9. 来源与说明

本项目基于 [wcventure/PERIOD](https://github.com/wcventure/PERIOD) 开展课程复现，上游代码采用 **MIT License**。新增脚本、配置和结果说明应记录作者、日期及相对上游的修改。
