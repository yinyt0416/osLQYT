#!/usr/bin/env python3
"""在已跑完的六基线表上做检出互补和首次发现开销。不新跑实验。

输入：
  results/baselines/compare_summary.tsv
  prior_results/compare_summary.tsv 里 tool=Period 的行（只做有没有检出的对照）

输出：
  results/baselines/extension_2026-11-29/
"""

import csv
import re
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "results" / "baselines" / "compare_summary.tsv"
PERIOD = ROOT / "prior_results" / "compare_summary.tsv"
OUT = ROOT / "results" / "baselines" / "extension_2026-11-29"

TOOLS = ["IPB", "IDB", "DFS", "PCT", "Random", "Maple"]
# 和 results/baselines/结果表.md 的汇总对齐，用来确认读表没读错。
EXPECTED_FOUND = {
    "IPB": 20,
    "IDB": 23,
    "DFS": 15,
    "PCT": 23,
    "Random": 23,
    "Maple": 9,
}
EXPECTED_FAIL = {"Random": 2}


def load_tsv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def as_int(text):
    text = (text or "").strip()
    if text in ("", "NA", "None") or not text.lstrip("-").isdigit():
        return None
    return int(text)


def period_state(bugs_text):
    text = (bugs_text or "").strip()
    if text.startswith("partial"):
        return "partial"
    n = as_int(text)
    if n is None:
        return "no_number"
    return "found" if n > 0 else "none"


def first_bug_at(notes):
    m = re.search(r"first_bug_at=(\d+)", notes or "")
    return int(m.group(1)) if m else None


def hit_wall(row):
    if row["status"] in ("TIMEOUT", "BUGS_TIMEOUT", "FAIL"):
        return True
    return "wall_cap" in (row["notes"] or "")


def main():
    rows = [r for r in load_tsv(BASELINE) if r["tool"] in TOOLS]
    by_tool = defaultdict(list)
    by_subject = defaultdict(dict)
    for row in rows:
        by_tool[row["tool"]].append(row)
        by_subject[row["subject"]][row["tool"]] = row

    subjects = sorted(by_subject)
    if len(subjects) != 31 or any(len(by_tool[t]) != 31 for t in TOOLS):
        raise SystemExit("基线表不是 6 工具 x 31 程序")

    found = {}
    failed = {}
    for tool in TOOLS:
        found[tool] = {}
        failed[tool] = set()
        for row in by_tool[tool]:
            bugs = as_int(row["bugs_found"]) or 0
            if row["status"] == "FAIL":
                failed[tool].add(row["subject"])
                found[tool][row["subject"]] = False
            else:
                found[tool][row["subject"]] = bugs > 0
        if sum(found[tool].values()) != EXPECTED_FOUND[tool]:
            raise SystemExit("检出数和结果表对不上: %s" % tool)
        if len(failed[tool]) != EXPECTED_FAIL.get(tool, 0):
            raise SystemExit("失败数和结果表对不上: %s" % tool)

    OUT.mkdir(parents=True, exist_ok=True)
    write_tool_summary(by_tool, found, failed)
    write_subject_matrix(subjects, found, failed, by_subject)
    gaps = write_gaps(subjects, found, failed)
    period_note = write_period_compare(subjects, found)
    write_markdown(subjects, found, failed, by_tool, by_subject, gaps, period_note)
    print("wrote", OUT)


def write_tool_summary(by_tool, found, failed):
    path = OUT / "tool_summary.tsv"
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow([
            "tool", "programs", "found", "missed", "failed", "wall_capped",
            "median_first_bug_schedule", "first_bug_n", "median_time_s",
        ])
        for tool in TOOLS:
            rows = by_tool[tool]
            n_found = sum(found[tool].values())
            n_fail = len(failed[tool])
            n_wall = sum(1 for r in rows if hit_wall(r))
            firsts = []
            for r in rows:
                if not found[tool][r["subject"]]:
                    continue
                n = first_bug_at(r["notes"])
                if n is not None:
                    firsts.append(n)
            times = [as_int(r["time_s"]) for r in rows]
            times = [t for t in times if t is not None]
            w.writerow([
                tool, 31, n_found, 31 - n_found - n_fail, n_fail, n_wall,
                statistics.median(firsts) if firsts else "",
                len(firsts),
                statistics.median(times) if times else "",
            ])


def write_subject_matrix(subjects, found, failed, by_subject):
    path = OUT / "subject_matrix.tsv"
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["subject"] + TOOLS + ["n_tools_found", "only_tool"])
        for subject in subjects:
            flags = []
            finders = []
            for tool in TOOLS:
                if subject in failed[tool]:
                    flags.append("FAIL")
                elif found[tool][subject]:
                    flags.append("1")
                    finders.append(tool)
                else:
                    flags.append("0")
            only = finders[0] if len(finders) == 1 else ""
            w.writerow([subject] + flags + [len(finders), only])


def write_gaps(subjects, found, failed):
    any_found = []
    none_found = []
    only = []
    for subject in subjects:
        finders = [t for t in TOOLS if found[t][subject]]
        if not finders:
            none_found.append(subject)
        else:
            any_found.append(subject)
        if len(finders) == 1:
            only.append((subject, finders[0]))

    path = OUT / "gaps.tsv"
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["kind", "subject", "tool"])
        for subject, tool in only:
            w.writerow(["only_one_tool", subject, tool])
        for subject in none_found:
            w.writerow(["no_tool", subject, ""])
        for tool in TOOLS:
            missed = [
                s for s in subjects
                if (not found[tool][s]) and any(found[t][s] for t in TOOLS)
            ]
            for subject in missed:
                w.writerow(["missed_but_others_found", subject, tool])
    return {"any_found": any_found, "none_found": none_found, "only": only}


def write_period_compare(subjects, found):
    period_rows = [r for r in load_tsv(PERIOD) if r["tool"] == "Period"]
    period = {row["subject"]: period_state(row["bugs_found"]) for row in period_rows}

    path = OUT / "period_vs_baselines.tsv"
    both = period_only = baseline_only = neither = unmatched = 0
    partial = []
    no_number = []
    lines = []
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["subject", "period_prior", "any_baseline_found", "baseline_tools"])
        for subject in subjects:
            tools = [t for t in TOOLS if found[t][subject]]
            b_found = bool(tools)
            state = period.get(subject)
            if state is None:
                unmatched += 1
                w.writerow([subject, "NO_PRIOR_ROW", int(b_found), ",".join(tools)])
                continue
            w.writerow([subject, state, int(b_found), ",".join(tools)])
            if state == "partial":
                partial.append((subject, tools))
                continue
            if state == "no_number":
                no_number.append((subject, tools))
                continue
            p_found = state == "found"
            if p_found and b_found:
                both += 1
            elif p_found:
                period_only += 1
            elif b_found:
                baseline_only += 1
            else:
                neither += 1
            if p_found != b_found:
                lines.append((subject, p_found, tools))
    return {
        "both": both,
        "period_only": period_only,
        "baseline_only": baseline_only,
        "neither": neither,
        "unmatched": unmatched,
        "partial": partial,
        "no_number": no_number,
        "differ": lines,
    }


def fmt_num(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(out)


def write_markdown(subjects, found, failed, by_tool, by_subject, gaps, period_note):
    tool_rows = []
    for tool in TOOLS:
        rows = by_tool[tool]
        firsts = []
        for r in rows:
            if found[tool][r["subject"]]:
                n = first_bug_at(r["notes"])
                if n is not None:
                    firsts.append(n)
        n_found = sum(found[tool].values())
        times = [as_int(r["time_s"]) for r in rows]
        times = [t for t in times if t is not None]
        tool_rows.append([
            tool,
            n_found,
            31 - n_found - len(failed[tool]),
            len(failed[tool]),
            sum(1 for r in rows if hit_wall(r)),
            fmt_num(statistics.median(firsts)) if firsts else "无记录",
            fmt_num(statistics.median(times)) if times else "",
        ])

    only_rows = [[s, t] for s, t in gaps["only"]]
    differ_rows = []
    for subject, p_found, tools in period_note["differ"]:
        differ_rows.append([
            subject,
            "有" if p_found else "无",
            "、".join(tools) if tools else "无",
        ])
    partial_rows = [
        [subject, "、".join(tools) if tools else "无"]
        for subject, tools in period_note["partial"]
    ]
    no_number_rows = [
        [subject, "、".join(tools) if tools else "无"]
        for subject, tools in period_note["no_number"]
    ]

    text = """# 六基线拓展：检出互补和首次发现开销

日期：2026-11-29。没有新跑实验。数字从 `results/baselines/compare_summary.tsv` 汇总，和 `结果表.md` 的检出数核对过（IPB 20、IDB 23、DFS 15、PCT 23、Random 23、Maple 9，Random 失败 2）。

协议仍是原来的：调度上限 10000，深度不超过 3，墙钟 300 秒。碰到上限的行只是部分结果。

## 这 31 个程序里，六个工具合在一起

- 至少一个工具检出错误调度：{n_any} 个
- 六个工具都没有检出：{n_none} 个（{none_list}）
- 只有一个工具检出：{n_only} 个

`CB_aget-bug2` 和 `CB_pbzip2-0.9.4` 的 Random 是 `FAIL`，没有完成一次调度。都没检出的程序不能据此说里面没有 bug，只能说这套上限下六个工具都没报出来。

## 各工具

检出 = `bugs_found > 0` 且不是 `FAIL`。首次发现调度取 notes 里的 `first_bug_at`，只统计检出的程序。Maple 的表没有这个字段。

{tool_table}

撞墙列是状态为 `TIMEOUT`、`BUGS_TIMEOUT`、`FAIL` 或 notes 里带 `wall_cap` 的程序数。IPB、IDB、DFS、PCT、Random 的耗时中位数都是 322 秒，多数程序碰到 300 秒上限。Maple 的耗时中位数是 6 秒，31 个里只有 5 个撞墙，它经常很快结束，检出也最少。

## 只有一个工具报出来的程序

{only_table}

值得单独看的两个：

- `Chess_WSQ` 只有 Maple 报了（1/11）。IPB、IDB、DFS、PCT、Random 在这套上限里都是 0。
- `CS_reorder_20` 只有 PCT 报了（2/788，首次在第 219 条，并且撞了 300 秒）。系统搜索三条（IPB、IDB、DFS）在同样上限里是 0。

所以 Maple 检出数最少，但不是被另外五个完全覆盖。PCT 也盖住了一个系统搜索没碰到的程序。

## 和 PERIOD 先验结果对照

PERIOD 用的是 `prior_results/compare_summary.tsv` 里的 PRIOR_REF，跑法是容器里的原实验，不是这套 Pin、10000 条、300 秒。这里只比“有没有报出错误调度”，不比调度条数，也不把两边的时间放在一起。

只在先验数字是完整整数时才放进下面这组：两边都报出 {both} 个，只有 PERIOD 先验报出 {period_only} 个，只有基线报出 {baseline_only} 个，两边都没报出 {neither} 个。基线里有、先验表里没有同名行的：{unmatched} 个。

不一致的程序：

{differ_table}

先验跑法没有跑完（`bugs_found` 以 partial 开头，状态是超时或跳过）的，不放进上面的计数：

{partial_table}

先验 `bugs_found` 不是整数的。`CS_twostage_100` 是时间预算跳过，其余是未完成的失败跑，不能当成“先验确认没有 bug”：

{no_number_table}

## 文件

- `tool_summary.tsv`：上表的底数
- `subject_matrix.tsv`：31 个程序 × 6 个工具
- `gaps.tsv`：单独检出、都没检出、某工具漏掉但别人检出
- `period_vs_baselines.tsv`：和 PERIOD 先验的有无对照

重算：`python scripts/analyze_rq2_extension.py`
""".format(
        n_any=len(gaps["any_found"]),
        n_none=len(gaps["none_found"]),
        none_list="、".join(gaps["none_found"]),
        n_only=len(gaps["only"]),
        tool_table=md_table(
            ["工具", "检出", "未检出", "失败", "撞墙", "首次发现调度中位数", "耗时中位数（秒）"],
            tool_rows,
        ),
        only_table=md_table(["程序", "仅此工具"], only_rows) if only_rows else "（无）",
        both=period_note["both"],
        period_only=period_note["period_only"],
        baseline_only=period_note["baseline_only"],
        neither=period_note["neither"],
        unmatched=period_note["unmatched"],
        differ_table=md_table(
            ["程序", "PERIOD 先验", "基线里报出的工具"],
            differ_rows,
        ) if differ_rows else "（无）",
        partial_table=md_table(
            ["程序", "基线里报出的工具"],
            partial_rows,
        ) if partial_rows else "（无）",
        no_number_table=md_table(
            ["程序", "基线里报出的工具"],
            no_number_rows,
        ) if no_number_rows else "（无）",
    )
    (OUT / "拓展说明.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
