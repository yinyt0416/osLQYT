# CHECKLIST · 实验三 RQ3 v1.0

- [x] Docker + `period:latest` 就绪（见 MACHINE_SETUP.md）
- [x] 基础 RQ3 结果位于 `results/rq3/rq3_overhead.csv`
- [x] CVE-2017-6346 十轮配对实验保留全部有效与异常轮
- [x] 在旧内核虚拟机完成 race、IPB、IDB、PCT（40/40 组合有终态记录）
- [x] 提交 `results/rq3/sctbench/` 原始输出、日志、状态表和环境信息
- [x] 提交 `scripts/baselines/` 正式运行与预检脚本
- [x] 完成 reorder 规模敏感性扩展（5 个规模 × 5 轮）
- [x] 提交 extension 正式 CSV、日志、provenance、脚本和报告
- [x] 超时轮次保留原始状态，未伪装为完整成功
- [x] 本包无 `run_Serial` / RQ1 路径（Serial 见实验一）
- [x] 无 Docker 镜像、虚拟机、凭据或超过 50 MB 的文件
- [x] `.gitignore` 排除缓存、编译产物和本地凭据
- [ ] RQ1、RQ2、RQ3 与最终报告完成集成后，在最终提交创建 Git 标签 `v1.0`
