# 实验一 RQ1 Git 提交说明

- 提交人：殷雨婷
- 学号：1240017048
- 对应论文问题：RQ1，比较 PERIOD 的 Period 与 Serial 调度方式
- 本次性质：阶段性 Git 提交，不是项目主 README 或最终实验报告

## 本次提交内容

- `scripts/`：RQ1 运行脚本及 Serial 调度器
- `subjects/rq1_subjects.tsv`：8 个已运行实验对象及参数
- `evidence/runs/`：3 次独立运行的 48 份 Period / Serial 原始日志及逐轮汇总
- `evidence/rq1_stats.tsv`：3 次运行的均值与样本标准差
- `evidence/paper_vs_ours.tsv`：论文 Table 2 与本次结果的逐项比较
- `evidence/rq1_schedule_counts.svg`：关键调度空间结果图
- `README.md`、`ENVIRONMENT.md`、`RQ1_REPORT.md`：运行说明、环境快照和英文 RQ1 报告

## 运行方法

准备 PERIOD 官方 Docker 镜像：

```bash
docker pull wcventure/period:stable
```

在本目录运行：

```bash
bash run_queue.sh rq1
```

默认设置为 depth=3、预算 10000、单项超时 480 秒，结果写入 `results/rq1/`。

## 当前说明

已修正两处运行脚本问题：

1. Serial 现在按 `iterPeriod - N + 1` 计算相对 bug depth，不再把 N=4、depth=3 的第 5、6 周期错误跳过。纯生成器回归中，`reorder_3` 固定切片为 30 个候选，`reorder_4` 为 384 个候选。
2. 汇总脚本现在同时统计 `test NNNN:` 和 `test NNNN for prefix ...:`。3 次运行中，`CS_bluetooth_driver` Serial 均为 205，Period 为 205、205、210；每次汇总均与对应日志一致。

2026-11-15 至 2026-11-22 已在固定 Docker 镜像上完成 3 次独立运行，共 48 项，全部正常结束。分析脚本逐一核对了汇总与原始日志，并生成 mean ± sample standard deviation、Paper vs. Ours 和图表。

在所选 8 个 SCTBench 对象中，6 个线程数大于 2 的对象均显示 Period 比 Serial 探索更少的调度，支持论文 RQ1 主张。该结论仅适用于本次子集，不能替代论文对全部 36 个 SCTBench 对象的整体结论。

## 代码来源

- 原项目：<https://github.com/wcventure/PERIOD>
- 官方镜像内 PERIOD commit：`b6f72a7b06d01ffa7114b640312873ec2578a5ea`
- 前期记录的仓库参考 commit：`cb8deb9a176e5bb292d70d46557dd61dc0e98069`
- 原项目许可证：MIT
- `scripts/run_Serial.py` 基于 PERIOD 的 `run_PDS.py` 调整，用于 RQ1 的 Serial 对照。
