# 李雨辰 RQ3 提交包

李雨辰 · 1240016951 · 2026-11-29

本包包含原有 RQ3 资料与新增深度扩展，可用于提交个人分支或整合小组报告。
它是 RQ3 部分的交付，不代替小组 RQ1、RQ2 及整篇论文报告。

## 建议先看

1. `RQ3_Report_EN.pdf`：6 页完整英文 RQ3 报告，含原有结果、扩展实验、图表、限制和引用。
2. `RQ3_Report_EN.md`：对应可编辑文本，图链接指向包内 extension/figures/。
3. `中文讲解与答辩.md`：实验思路、主要发现及答辩回答。
4. `extension/EXTENSION_REPORT_EN.md`：只提取新增扩展章节。

## 已完成

- 原有 RQ3：保留 GitHub 已提交的完整结果包；重算核对 450 条主集 CSV 的均值和样本标准差。
- 新增扩展：3 程序 × 4 深度 × 3 次 = 36 轮，全部 COMPLETE。
- 新增 720 次配对 native 测量、6099 次完成的受控调用、1291 份保存错误交错记录。
- 正式原始日志、源码与实测二进制、参数、环境快照、逐轮数据、统计、图表及脚本。
- 新扩展逐条自动核对通过；报告 PDF 已渲染检查。
- 在独立容器目录恢复归档目标，并完成 reorder_4 depth=2 的重放检查。

## 目录与来源

| 路径 | 内容 | 来源 |
| --- | --- | --- |
| `original_RQ3_20261120/` | 原有 9 程序主集及 2 个 deferred 程序资料 | `Liyuchen-1240016951` 的原始提交 |
| `extension/` | 本次深度扩展全部材料 | 2026-11-29 新运行 |
| `teammate_reference/` | 队友 SCTBench 报告、状态表和范围说明快照 | `rq3_1240025809_qinleini` |
| `original_csv_recheck.json` | 历史 CSV 统计复核范围 | 本次重新计算 |
| `scripts/build_report.py` | 重建英文 PDF 与 Markdown | 本次生成 |
| `SHA256SUMS.txt` | 提交包文件哈希 | 打包时生成 |

历史包按原样保留，所以其 README 中仍有当时的暂缓描述。
当前解释以本包报告及队友引用说明为准：stringbuffer 基线已有另一协议下的实测，
但其搜索总时间不能直接填到你的平均调用 slowdown 表。doubleFree 不参与无匹配
实现的 SCTBench 对照。队友贡献单独署名，本包没有代替队友做新贡献认领。

## 运行与重建

实验重放、恢复依赖和只重画图的命令见 `extension/README.md`。
报告重建需要 `reportlab`，并先具备 extension/ 下已生成的统计和图：

```powershell
python -m pip install reportlab
python scripts/build_report.py
```

原始资料各自包含其历史脚本与限制；不要在新电脑直接运行其中写死旧路径的主控脚本。
新扩展的恢复脚本采用归档二进制，需要兼容且已配置的 PERIOD Linux x86_64 环境。

## 上传到个人分支

推荐将整个目录放在 `rq3/Liyuchen-1240016951/2026-11-29/`，再提交到
`Liyuchen-1240016951`。本次交付没有推送或修改远端分支。

建议提交说明：

```text
1240016951 李雨辰：新增 RQ3 搜索深度扩展、36 轮证据、图表和英文报告
```

若小组只需要新增部分，提交 extension/，并将 EXTENSION_REPORT_EN.md 与两张图
合入总报告。若需英文课程模板，再将本包英文报告内容按模板排版。
提交前阅读中文讲解，保留实验范围、原始异常数据、贡献和 AI 使用声明。
