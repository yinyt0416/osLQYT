#!/usr/bin/env python3
"""Validate and aggregate the three RQ1 runs using only the Python standard library."""

import csv
import argparse
import math
import re
import statistics
from collections import defaultdict
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence"
RUN_IDS = ("run_1", "run_2", "run_3")
METRICS = ("errors", "schedules", "first_bug_sched", "duration_s")
TEST_RE = re.compile(r"test [0-9]+(?::| for prefix .*:)")


def read_summary(path):
    lines = [
        line
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line and not line.startswith("====")
    ]
    return list(csv.DictReader(lines, delimiter="\t"))


def write_tsv(path, fieldnames, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=fieldnames, delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def as_number(value):
    if value in ("", "NA", None):
        return None
    return float(value)


def fmt(value):
    return f"{value:.3f}"


def mean_sd(values):
    usable = [value for value in values if value is not None]
    if not usable:
        return None, None
    return statistics.mean(usable), statistics.stdev(usable) if len(usable) > 1 else 0.0


def validate_and_collect(runs_dir):
    all_rows = []
    for run_id in RUN_IDS:
        run_dir = runs_dir / run_id
        rows = read_summary(run_dir / "rq1_summary.tsv")
        if len(rows) != 16:
            raise ValueError(f"{run_id}: expected 16 result rows, found {len(rows)}")
        seen = set()
        for row in rows:
            key = (row["subject"], row["mode"])
            if key in seen:
                raise ValueError(f"{run_id}: duplicate result {key}")
            seen.add(key)
            if row["status"] not in ("OK", "BUGS_OK"):
                raise ValueError(f"{run_id} {key}: non-complete status {row['status']}")
            log_path = run_dir / "logs" / f"{row['subject']}_{row['mode']}.log"
            log_text = log_path.read_text(encoding="utf-8", errors="replace")
            log_schedules = sum(1 for line in log_text.splitlines() if TEST_RE.search(line))
            if int(row["schedules"]) != log_schedules:
                raise ValueError(
                    f"{run_id} {key}: summary schedules={row['schedules']}, "
                    f"log schedules={log_schedules}"
                )
            log_lines = log_text.splitlines()
            error_totals = re.findall(r"Total Error Interleavings: ([0-9]+)", log_text)
            log_errors = error_totals[-1] if error_totals else "0"
            first_error_line = next(
                (index for index, line in enumerate(log_lines) if "[Error Found]" in line),
                None,
            )
            log_first = "NA" if first_error_line is None else str(
                sum(1 for line in log_lines[:first_error_line] if TEST_RE.search(line))
            )
            if row["errors"] != log_errors:
                raise ValueError(
                    f"{run_id} {key}: summary errors={row['errors']}, log errors={log_errors}"
                )
            if row["first_bug_sched"] != log_first:
                raise ValueError(
                    f"{run_id} {key}: summary first_bug_sched={row['first_bug_sched']}, "
                    f"log first_bug_sched={log_first}"
                )
            if "End Testing!" not in log_text:
                raise ValueError(f"{run_id} {key}: log has no End Testing marker")
            all_rows.append({"run_id": run_id, **row, "log_schedules": log_schedules})
        if len(seen) != 16:
            raise ValueError(f"{run_id}: expected 16 unique subject/mode pairs, found {len(seen)}")
    return all_rows


def aggregate(all_rows):
    grouped = defaultdict(list)
    for row in all_rows:
        grouped[(row["subject"], row["mode"])].append(row)

    stats = []
    for subject, mode in sorted(grouped):
        rows = grouped[(subject, mode)]
        output = {"subject": subject, "mode": mode, "runs": len(rows)}
        for metric in METRICS:
            mean, sd = mean_sd([as_number(row[metric]) for row in rows])
            output[f"{metric}_mean"] = fmt(mean) if mean is not None else "NA"
            output[f"{metric}_sd"] = fmt(sd) if sd is not None else "NA"
        stats.append(output)
    return stats


def load_paper():
    with (EVIDENCE / "paper_table2_rq1.tsv").open(
        encoding="utf-8-sig", newline=""
    ) as stream:
        return {
            (row["subject"], row["mode"]): row
            for row in csv.DictReader(stream, delimiter="\t")
        }


def compare_with_paper(stats):
    paper = load_paper()
    compared = []
    for row in stats:
        key = (row["subject"], row["mode"])
        reference = paper[key]
        output = {"subject": key[0], "mode": key[1]}
        for paper_name, ours_name in (
            ("paper_first_bug_sched", "first_bug_sched"),
            ("paper_schedules", "schedules"),
            ("paper_buggy_schedules", "errors"),
        ):
            paper_value = float(reference[paper_name])
            ours_mean = float(row[f"{ours_name}_mean"])
            ours_sd = float(row[f"{ours_name}_sd"])
            difference = ours_mean - paper_value
            output[paper_name] = f"{paper_value:.0f}"
            output[f"ours_{ours_name}_mean"] = fmt(ours_mean)
            output[f"ours_{ours_name}_sd"] = fmt(ours_sd)
            output[f"{ours_name}_abs_diff"] = fmt(difference)
            output[f"{ours_name}_relative_diff_pct"] = fmt(
                difference / paper_value * 100.0
            )
        compared.append(output)
    return compared


def calculate_reductions(stats):
    by_subject = defaultdict(dict)
    for row in stats:
        by_subject[row["subject"]][row["mode"]] = row
    paper = load_paper()
    rows = []
    for subject in sorted(by_subject):
        ours_period = float(by_subject[subject]["Period"]["schedules_mean"])
        ours_serial = float(by_subject[subject]["Serial"]["schedules_mean"])
        paper_period = float(paper[(subject, "Period")]["paper_schedules"])
        paper_serial = float(paper[(subject, "Serial")]["paper_schedules"])
        rows.append(
            {
                "subject": subject,
                "paper_period_schedules": f"{paper_period:.0f}",
                "paper_serial_schedules": f"{paper_serial:.0f}",
                "paper_reduction_pct": fmt((1.0 - paper_period / paper_serial) * 100),
                "ours_period_schedules_mean": fmt(ours_period),
                "ours_serial_schedules_mean": fmt(ours_serial),
                "ours_reduction_pct": fmt((1.0 - ours_period / ours_serial) * 100),
            }
        )
    return rows


def make_svg(stats, path):
    values = []
    for row in stats:
        values.append(
            {
                "label": f"{row['subject'].replace('CS_', '')} {row['mode'][0]}",
                "value": float(row["schedules_mean"]),
                "sd": float(row["schedules_sd"]),
                "mode": row["mode"],
            }
        )
    width, height = 1200, 620
    left, top, bottom, right = 85, 55, 165, 30
    chart_w, chart_h = width - left - right, height - top - bottom
    max_log = math.ceil(max(math.log10(item["value"]) for item in values))
    bar_slot = chart_w / len(values)
    bar_w = bar_slot * 0.62

    def y(value):
        return top + chart_h * (1.0 - math.log10(max(value, 1.0)) / max_log)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="600" y="28" text-anchor="middle" font-family="sans-serif" '
        'font-size="20">RQ1 explored schedules, mean of three runs (log scale)</text>',
    ]
    for exponent in range(max_log + 1):
        value = 10**exponent
        y_pos = y(value)
        parts.append(
            f'<line x1="{left}" y1="{y_pos:.1f}" x2="{width-right}" '
            f'y2="{y_pos:.1f}" stroke="#cccccc"/>'
        )
        parts.append(
            f'<text x="{left-10}" y="{y_pos+4:.1f}" text-anchor="end" '
            f'font-family="sans-serif" font-size="12">{value}</text>'
        )
    for index, item in enumerate(values):
        x = left + index * bar_slot + (bar_slot - bar_w) / 2
        y_pos = y(item["value"])
        color = "#2f6f9f" if item["mode"] == "Period" else "#d47a2c"
        parts.append(
            f'<rect x="{x:.1f}" y="{y_pos:.1f}" width="{bar_w:.1f}" '
            f'height="{top+chart_h-y_pos:.1f}" fill="{color}"/>'
        )
        parts.append(
            f'<text x="{x+bar_w/2:.1f}" y="{y_pos-5:.1f}" text-anchor="middle" '
            f'font-family="sans-serif" font-size="10">{item["value"]:.0f}</text>'
        )
        parts.append(
            f'<text transform="translate({x+bar_w/2:.1f},{top+chart_h+10}) rotate(55)" '
            f'text-anchor="start" font-family="sans-serif" font-size="11">'
            f'{escape(item["label"])}</text>'
        )
    parts.extend(
        [
            f'<rect x="{width-260}" y="48" width="14" height="14" fill="#2f6f9f"/>',
            f'<text x="{width-240}" y="60" font-family="sans-serif" font-size="12">Period</text>',
            f'<rect x="{width-170}" y="48" width="14" height="14" fill="#d47a2c"/>',
            f'<text x="{width-150}" y="60" font-family="sans-serif" font-size="12">Serial</text>',
            "</svg>",
        ]
    )
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Validate and aggregate retained RQ1 runs")
    parser.add_argument(
        "--runs-dir",
        type=Path,
        default=ROOT / "evidence" / "runs",
        help="directory containing run_1, run_2 and run_3 (default: evidence/runs)",
    )
    args = parser.parse_args()
    all_rows = validate_and_collect(args.runs_dir)
    all_fields = [
        "run_id",
        "subject",
        "mode",
        "runner",
        "depth",
        "budget",
        "errors",
        "schedules",
        "first_bug_sched",
        "duration_s",
        "status",
        "notes",
        "log_schedules",
    ]
    write_tsv(EVIDENCE / "rq1_all_runs.tsv", all_fields, all_rows)

    stats = aggregate(all_rows)
    stats_fields = ["subject", "mode", "runs"] + [
        f"{metric}_{suffix}" for metric in METRICS for suffix in ("mean", "sd")
    ]
    write_tsv(EVIDENCE / "rq1_stats.tsv", stats_fields, stats)

    compared = compare_with_paper(stats)
    comparison_fields = [
        "subject",
        "mode",
        "paper_first_bug_sched",
        "ours_first_bug_sched_mean",
        "ours_first_bug_sched_sd",
        "first_bug_sched_abs_diff",
        "first_bug_sched_relative_diff_pct",
        "paper_schedules",
        "ours_schedules_mean",
        "ours_schedules_sd",
        "schedules_abs_diff",
        "schedules_relative_diff_pct",
        "paper_buggy_schedules",
        "ours_errors_mean",
        "ours_errors_sd",
        "errors_abs_diff",
        "errors_relative_diff_pct",
    ]
    write_tsv(EVIDENCE / "paper_vs_ours.tsv", comparison_fields, compared)

    reductions = calculate_reductions(stats)
    reduction_fields = list(reductions[0])
    write_tsv(EVIDENCE / "rq1_schedule_reduction.tsv", reduction_fields, reductions)
    make_svg(stats, EVIDENCE / "rq1_schedule_counts.svg")
    print("Validated 3 runs x 16 rows and generated RQ1 analysis artifacts.")


if __name__ == "__main__":
    main()
