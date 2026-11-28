# 交作业清单 · 实验三 RQ3 v1.0（Period vs native 开销）

日期戳：2026-11-29 Asia/Shanghai

本文件描述 RQ3 子包 `v1.0`。全项目 Git 标签 `v1.0` 仅在 RQ1、RQ2、
RQ3 与最终报告合并后的集成提交上创建。

## 必须提交（已完成）

- [x] README / SUBMIT / .gitignore / MACHINE_SETUP / CHECKLIST
- [x] `run_queue.sh` + `scripts/`（`run_rq3.sh`、`run_rq3_inside.sh`）
- [x] `subjects/rq3_subjects.tsv` `manifests/`
- [x] `results/rq3/` 的基础、repeat10、SCTBench 与 extension 正式结果

## 正式结果与证据

| 文件 | 说明 |
|------|------|
| `results/rq3/rq3_overhead.csv` | Period vs native |
| `results/rq3/repeat10/` | CVE-2017-6346 十轮配对正式结果 |
| `results/rq3/archive/five_round_legacy/` | 早期五轮历史记录，不作为主结论 |
| `scripts/repeat10/` | 十轮配对实验的实际运行、计时与汇总脚本 |
| `results/rq3/sctbench/` | SCTBench race/IPB/IDB/PCT 的完整状态、日志、原始输出与环境信息 |
| `scripts/baselines/` | SCTBench 预检、对象清单和可断点续跑驱动 |
| `reports/rq3-summary.md` | RQ3 基础、重复实验、基线与扩展的总览 |
| `reports/rq3-sctbench-final.md` | SCTBench 最终结果与解释边界 |
| `scripts/extension/` | 统一计时、规模实验和统计汇总脚本 |
| `results/rq3/extension/formal/` | 5 个规模 × 5 轮的 CSV、日志与 provenance |
| `reports/rq3-extension-scale.md` | 规模敏感性扩展结果与解释边界 |

## 禁止提交

- `__pycache__/`、`*.pyc`、Docker 镜像和未纳入正式证据的临时日志
- `run_Serial.py` / RQ1 内容（属实验一）
- 把超时行改写成成功或发现 bug；必须保留 `TIMEOUT_OR_ERROR` 原始分类
- `.vagrant/`、VirtualBox 镜像、SSH 私钥或完整虚拟机目录
- 与解压结果重复的 ZIP/TAR 包
- `results/rq3/extension/pilot/`（仅预检，不作为正式结论）

```bash
git add .gitignore README.md SUBMIT.md CHECKLIST.md
git add reports/rq3-summary.md
git add scripts/extension/
git add results/rq3/extension/README.md
git add results/rq3/extension/formal/
git add reports/rq3-extension-scale.md
```
